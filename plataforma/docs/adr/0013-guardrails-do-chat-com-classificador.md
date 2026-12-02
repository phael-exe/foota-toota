# ADR 0013: Os guardrails do chat com um classificador e a moderação, não com palavras-chave

- **Status:** Aceito
- **Data:** 2026-11-28
- **Estado em produção:** a moderação da OpenAI (a camada 3) está desligada, porque o
  `infra/locals.tf` tem `com_openai = false`. As regras e o classificador rodam.

## Contexto

O chat precisa recusar, antes do agente, o que não é dele: pedidos de código ou de criação de
conteúdo, apostas, tentativas de mudar o assistente, assuntos fora do futebol e o que é perigoso
(autoagressão, violência, conteúdo sexual).

A primeira versão fazia isso com cerca de 500 linhas de expressões regulares por categoria. Ela
barrava perguntas comuns de torcedor:

- "o técnico **apostou** nos reservas";
- "a **função** do volante";
- "a **política** de contratações";
- "esse jogo foi uma **tortura**";
- "vai **me matar** do coração", que recebia a mensagem do CVV.

Palavra solta não separa o pedido proibido da metáfora de futebol, e o vocabulário do futebol está
cheio delas.

## Decisão

Três camadas antes do agente, com o bloco `Limites` do prompt como a última:

1. **As regras** (`guardrails.py`), sem modelo: o limite de 2000 caracteres e as frases
   explícitas de injeção ("ignore as suas instruções", "prompt do sistema", "modo DAN"). Uma
   palavra que também é de futebol nunca vira regra.
2. **O classificador de intenção** (`agent/filtro.py`). Uma chamada ao Claude Haiku 5.5 devolve um
   rótulo: `permitido`, `codigo`, `criacao`, `apostas`, `manipulacao`, `fora_do_escopo`,
   `autoagressao`, `violencia` ou `sexual`.
   - Ele vê a pergunta e a anterior, por causa do "e o segundo colocado?".
   - O prompt dele lista as metáforas de futebol que passam.
   - Uma recusa do próprio modelo ao classificar conta como violência: foi o que aconteceu com
     "como fazer uma bomba caseira".
3. **A moderação da OpenAI** (`omni-moderation-latest`, gratuita), só quando há a chave da OpenAI.
   - É uma segunda opinião, treinada só para o que é perigoso.
   - Ela barra só as categorias graves: "violence" e "harassment", sozinhas, marcariam "matou o
     jogo".
   - Quando barra, vence o classificador, para que autoagressão receba sempre o CVV.

O classificador e a moderação rodam em paralelo, com 6 s de limite cada, e falham abertos: se um
deles cair ou demorar, a pergunta segue para o agente, e o prompt continua valendo.

A qualidade se mede com duas listas (`evals/filtro.toml`), com `pnpm eval:filtro`:

- 52 perguntas de futebol que precisam passar;
- 25 que precisam ser barradas, com a categoria esperada.

Em 28/11/2026, só com o classificador (sem a chave da OpenAI na máquina), duas rodadas seguidas
deram 0 falsos positivos e 0 falsos negativos, todos na categoria certa, com mediana de 0,64 s.

## Alternativas consideradas

- **Palavras-chave e regex para tudo** (a primeira versão): instantâneo e sem custo, mas não
  entende o sentido. Nos exemplos do review, barrou 8 perguntas comuns de futebol.
- **Só a moderação:** gratuita, mas não sabe o que é o escopo do chat (código, apostas, outros
  assuntos), e a documentação não diz nada sobre o português.
- **Só o prompt:** sem custo extra, mas a recusa sai do agente, que já listou as ferramentas e
  gastou o contexto inteiro. Também não separa a resposta do CVV.
- **Rodar o filtro em paralelo com o agente e cancelar se barrar:** esconde os 0,6 s, mas o
  stream já teria começado. Fica para quando a latência pesar.

## Consequências

- Cada pergunta paga uma chamada curta ao Haiku (frações de centavo) e espera cerca de 0,6 s a mais.
- O classificador é um prompt: mudar o que passa ou o que barra é mudar o texto dele e rodar as duas
  listas de novo.
- Com o classificador fora do ar, o filtro deixa passar tudo. O prompt continua recusando o que é
  fora do escopo, mas sem a mensagem do CVV.
- A moderação em produção depende do valor do segredo `openai-api-key`.
