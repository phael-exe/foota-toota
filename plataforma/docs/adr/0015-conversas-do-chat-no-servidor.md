# ADR 0015: As conversas do chat guardadas no servidor, por conta

- **Status:** Aceito
- **Data:** 2026-11-17
- **Substitui em parte:** ADR 0011 (a conversa só na aba do navegador)

## Contexto

A conversa do chat vive só na aba do navegador (`sessionStorage`, ADR 0011): o "Nova conversa" a
apaga, e fechar a aba também. A pessoa quer **abrir as conversas antigas**, inclusive de outro
dispositivo com a mesma conta. Valiam:

- a API é a única dona do banco, e o site fala com ela pelo cliente gerado (ADR 0002 e 0003);
- o agente não tem estado: cada pergunta leva as últimas 10 mensagens, só o texto (ADR 0011);
- o log não leva conteúdo de usuário.

Guardar a conversa muda a política de dados: **a plataforma passa a guardar o que as pessoas
escrevem**.

## Decisão

1. **A conversa fica no Postgres, ligada à conta.** Tabela `conversas`, com `user_id` (apagada junto
   com a conta, `ON DELETE CASCADE`), `thread_id` (o `threadId` que o site já manda, um por aba),
   `titulo` e `mensagens` em `jsonb`. É única por `(user_id, thread_id)`. A conversa sempre é lida e
   escrita inteira, então um `jsonb` basta, sem tabela de mensagens.
2. **Quem grava é a API, no mesmo pedido do chat.** O `chat.py` já lê todos os eventos do stream; uma
   captura monta a troca (a pergunta, o texto da resposta e o vídeo, se houver) e a grava ao ver o
   `RUN_FINISHED`, **antes de repassar essa linha**, para a lista já estar em dia quando o site a
   recarregar. Não há rota de "salvar", e nada do que o navegador manda como conversa é confiado.
   `RUN_ERROR` e cancelamento não gravam.
3. **Falha ou demora ao gravar nunca atrapalha o chat:** a gravação tem o teto de 5 s, o erro vai para
   o log só com o tipo, e o stream segue.
4. **O que se guarda é só texto e o vídeo da resposta** (id, título e canal, com o id conferido por
   `[A-Za-z0-9_-]{11}`). Nunca o resultado das ferramentas.
5. **Limites por pessoa:** 50 conversas, 100 mensagens por conversa e 90 dias. O que passa deles sai,
   as mais antigas primeiro. A limpeza acontece **na gravação, na mesma transação**: o Cloud Run não
   tem relógio entre as requisições, e um cron seria um serviço a mais.
6. **Concorrência:** a gravação faz o `INSERT ... ON CONFLICT DO NOTHING` e depois `SELECT ... FOR
UPDATE`, então duas abas na mesma conversa não perdem mensagem, e a mesma mensagem (pelo id) não
   duplica.
7. **As rotas** (`/api/conversas`): listar, abrir, apagar uma e apagar todas, todas com `CurrentUser`
   e a mesma origem. **A conversa de outra pessoa é 404**, e não 403, para não revelar que existe.
8. **O site.** Abrir uma conversa a põe na aba (`historico.ts`, com o vídeo revalidado) e remonta o
   chat: o `threadId` dela volta a ser o da aba, e as próximas perguntas entram nela. A lista se
   recarrega quando uma resposta termina.
9. **Privacidade:** a página `/privacidade` diz que as conversas ficam guardadas, por quanto tempo e
   como apagar. O log leva só o `user_id` e contagens, nunca texto nem título.

## Alternativas consideradas

- **Só no navegador (`localStorage`):** não mexe na API nem no banco, mas a conversa fica só naquele
  computador e some ao limpar os dados do site. Não atende "em qualquer dispositivo".
- **O site grava, com uma rota de "salvar":** mais uma rota, debounce no navegador e a API
  confiando em conteúdo que o cliente mandou. A API já vê tudo o que é preciso.
- **Uma tabela de mensagens:** permitiria consultar mensagem a mensagem, que ninguém precisa. A
  conversa é lida e escrita de uma vez, e o `jsonb` evita juntar linhas.
- **Um cron para expirar conversas:** um serviço a agendar para uma limpeza que a escrita já faz.
- **O título por um modelo:** uma chamada a mais por conversa. O título é a primeira pergunta, cortada.

## Consequências

- **Quem administra o banco consegue ler as conversas.** A página de privacidade avisa, e o botão de
  apagar existe por isso.
- A conversa só é gravada quando a resposta termina bem: se a pessoa fechar a aba no meio, essa
  troca se perde, e as anteriores ficam.
- A limpeza só roda quando a própria pessoa grava: quem para de usar o chat mantém as conversas até
  voltar (ou até a conta ser removida).
- Cada resposta custa uma gravação a mais no banco (alguns milissegundos), dentro do pedido do chat.
- A tabela cresce no máximo 50 conversas de até 100 mensagens por pessoa.
- Os testes de banco não rodam no Windows de desenvolvimento (o driver do Postgres): rodam no CI e,
  localmente, num contêiner Linux.
