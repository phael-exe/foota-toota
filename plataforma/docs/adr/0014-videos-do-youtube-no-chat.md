# ADR 0014: Vídeos de futebol do YouTube dentro do chat

- **Status:** Aceito
- **Data:** 2026-11-16

## Contexto

O chat responde em texto. A pessoa quer, ao pedir "os melhores momentos do último jogo do
Corinthians" ou "notícias do Flamengo em vídeo", assistir ao vídeo na própria conversa. O vídeo pode
ser de um jogo da plataforma ou de qualquer time, inclusive fora das quatro ligas. Já valiam:

- a API é a dona das chamadas externas e dos dados; o MCP só lê rotas dela, e o agente só enxerga o
  MCP (ADR 0009 e 0011);
- a tela não recebe o resultado das ferramentas, só que a consulta terminou (ADR 0011);
- o chat tem guardrails: só dados de futebol, nada de criar conteúdo.

A YouTube Data API v3 dá 10.000 unidades grátis por dia: uma busca custa 100, e conferir os
candidatos custa 1.

## Decisão

1. **A API faz a busca.** `GET /api/futebol/videos` (`videos.py`) chama o YouTube por um cliente
   próprio (`youtube.py`), como o cliente dos agentes: `httpx2`, sem proxy do ambiente, transporte
   trocável nos testes. O MCP ganha a ferramenta `buscar_video`, que lê essa rota.
2. **A busca é por assunto, com o jogo como atalho.** A ferramenta recebe `busca` ("Corinthians
   melhores momentos", "Bayern notícias") e, opcionalmente, o `jogo_id` de um jogo **encerrado** da
   plataforma e `recentes`. Com o jogo, a consulta leva os dois times e a janela de datas dele; sem
   ele, vale qualquer time.
3. **O YouTube só devolve o que serve.** A busca pede a categoria Esportes e vídeos que permitem
   incorporar, e uma segunda chamada confere que o vídeo é público, incorporável, não está ao vivo e
   dura de 1 a 60 minutos (tira Short e transmissão inteira). **O melhor título é escolhido por
   regra:** com o jogo, os dois times precisam estar nele; sem o jogo, 60% das palavras da busca.
   "Melhores momentos" e "gols" somam; "react", "ao vivo" e "coletiva" tiram, a não ser que a busca
   peça. Um assunto sem relação com futebol não acha nada.
4. **Só o melhor resultado**, em um cartão. Sem vídeo, a resposta traz o `motivo`
   (`nao_encontrado`, `jogo_nao_encerrado` ou `indisponivel`), e o chat o conta à pessoa.
5. **A chave vai no cabeçalho `X-Goog-Api-Key`, nunca na URL**, e fica no Secret Manager
   (`youtube-api-key`), lida só pela conta da API. O texto da busca vem da pergunta de alguém e não
   vai para o log.
6. **Cache e orçamento protegem a cota.** O mesmo pedido vem do cache (6 h com jogo, 1 h sem, 30 min
   quando não achou), e a instância faz no máximo `YOUTUBE_BUSCAS_POR_DIA` buscas por dia (padrão 45,
   máximo 49, no horário de Brasília). Cota estourada ou chave recusada (403 e 429) viram
   `indisponivel` e a busca descansa uma hora.
7. **O vídeo chega à tela como dado estruturado (a opção B).** O resultado de `buscar_video` é a
   **única exceção** à regra de que a tela só vê "concluída" ou "falhou". O agente (`agent/tela.py`)
   monta `{video_id, titulo, canal}` a partir do resultado da ferramenta, que a API validou no
   YouTube, e **nunca do texto do modelo**, e só envia se o ID casa com `[A-Za-z0-9_-]{11}`. O
   evento é o `TOOL_CALL_RESULT` que já existe: o assistant-ui entrega o JSON como objeto no
   `result` da ferramenta, e não há tipo de evento novo. O site confere o ID de novo (o `VideoCard`
   do design system): um ID adulterado não vira iframe nem endereço de imagem.
8. **O cartão toca só depois do clique.** O `VideoCard` mostra a miniatura (`i.ytimg.com`, sem
   referrer) e só carrega o player em `youtube-nocookie.com` quando a pessoa toca. Título e canal
   entram como texto. O iframe leva `referrerPolicy="strict-origin-when-cross-origin"`, porque o
   YouTube recusa player sem referrer.

## Alternativas consideradas

- **O modelo escreve o link, e o site o transforma em player:** é mais simples e não muda o fluxo, mas
  o ID passaria a vir do texto do modelo, que pode errar ou inventar, e a tela abriria o que ele
  mandasse.
- **Um evento AG-UI novo (`CUSTOM`) para o vídeo:** mais explícito, mas é um tipo novo para o site, o
  tradutor e os testes. O `TOOL_CALL_RESULT` já carrega o dado.
- **Só os vídeos de canais oficiais, numa lista:** resultado mais confiável, mas os jogos sem vídeo
  neles ficam sem resposta, e a lista pede manutenção. Fica como passo seguinte se a qualidade
  incomodar.
- **O agente ou o MCP chamam o YouTube:** quebra a regra de que a API é a dona das chamadas
  externas, e a chave iria para mais um serviço.
- **Carregar o player já na mensagem:** cada vídeo traria scripts e cookies do Google para a
  conversa antes de a pessoa querer assistir.
- **Guardar o vídeo achado num banco:** o cache na memória basta para a cota; persistir fica para
  quando o histórico do chat sobreviver à aba.

## Consequências

- **A rota é pública**, como as de `/api/futebol`, e aceita texto livre. Cache, orçamento e a categoria
  Esportes limitam o dano: o pior caso é gastar a cota do dia e desligar o vídeo até o dia seguinte
  (não gera cobrança). Um token entre o MCP e a API endureceria isso.
- **O orçamento é por instância.** Com várias instâncias, a soma pode passar das 10.000 unidades; o
  efeito é o vídeo ficar indisponível, não um custo.
- **O vídeo volta quando a pessoa sai do chat e volta, ou recarrega a aba.** O histórico da aba (o
  `sessionStorage`, ADR 0011) guarda o vídeo junto do texto da resposta, e `historico.ts` o devolve
  como a consulta já terminada. O que vem do `sessionStorage` passa pela mesma validação do ID. O
  agente continua recebendo só o texto da conversa, nunca o vídeo.
- **Um vídeo precisa existir no YouTube.** A plataforma pode ter o jogo, e o vídeo dele ainda não ter
  sido publicado ou ter a incorporação desligada.
- **Se um CSP entrar no site,** ele precisa de `frame-src https://www.youtube-nocookie.com` e
  `img-src https://i.ytimg.com`.
- Mais um segredo, e a versão 1 dele precisa existir antes do `apply` do Terraform.
