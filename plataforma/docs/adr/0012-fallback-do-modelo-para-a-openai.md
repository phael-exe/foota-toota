# ADR 0012: O chat cai para a OpenAI quando o Claude falha

- **Status:** Aceito
- **Data:** 2026-11-16
- **Estado em produção:** desligado. O código existe, mas o `infra/locals.tf` tem
  `com_openai = false`: os agentes sobem sem a `OPENAI_API_KEY`, e o Claude atende sem reserva.

## Contexto

O chat (ADR 0011) depende de uma API só, a da Anthropic. Sem a chave, com crédito esgotado, com a
cota estourada ou com a API fora do ar, a pessoa vê um erro e o chat para. Em desenvolvimento, quem
só tem a chave da OpenAI também não consegue rodar o chat.

## Decisão

1. **O Claude continua o modelo principal; a OpenAI é a reserva.** A API do chat, o MCP e o
   contrato com o navegador não mudam: a troca acontece dentro da camada de agentes.
2. **A troca é o `ModelFallbackMiddleware` do LangChain**, posto depois do cache de prompt da
   Anthropic. Se a chamada ao Claude lança uma exceção, a mesma chamada é refeita no modelo da
   OpenAI. O cache só marca o pedido para o Claude, e o middleware tira essas marcas antes de mandar
   o pedido à OpenAI. A troca vale para cada chamada ao modelo, então um run pode começar no Claude e
   terminar na OpenAI: o histórico, com as chamadas de ferramenta, segue no formato do LangChain.
3. **Quais modelos entram depende das chaves**, validadas na subida:
   - `ANTHROPIC_API_KEY` e `OPENAI_API_KEY`: o Claude na frente, a OpenAI de reserva;
   - só a da Anthropic: como antes, sem reserva;
   - só a da OpenAI: ela atende sozinha, sem reserva;
   - nenhuma (e sem o LLM falso): a subida falha.
4. **O modelo da OpenAI é uma variável livre** (`AGENTS_FALLBACK_MODEL`, padrão `gpt-6-luna`), porque
   os nomes dela mudam mais que os do Claude. O pedido usa a Chat Completions, com `max_tokens`
   explícito e sem `temperature`. Nos `gpt-5*`, o `AGENTS_EFFORT` vira o `reasoning_effort`; os `gpt-6*` recusam ferramentas com
   raciocínio na Chat Completions e vão com `none`.
5. **Com a reserva a postos, o Claude não repete a chamada** (`max_retries=0`). O run tem teto de
   75 s e cada chamada, 30 s: repetir no Claude antes de trocar consumiria o tempo da OpenAI.
6. **Os erros da OpenAI viram os mesmos códigos estáveis** do Claude (`llm_timeout`, `llm_ocupado`,
   `llm_indisponivel`). O log ganha `modelo falhou` (modelo, código e tipo do erro, sem a mensagem)
   e, no fim do run, o modelo que respondeu e `reserva_usada`.
7. **A OpenAI falsa serve aos testes** em `/llm-falso/openai/v1`, no formato da Chat Completions,
   com `AGENTS_FALLBACK_LLM_URL`. Recusada em prod, como o LLM falso do Claude.
8. **A chave vai no Secret Manager** (`openai-api-key`), lida só pela conta dos agentes.

## Alternativas consideradas

- **Escolher o provedor por configuração, sem fallback:** resolve "não tenho a chave", mas não "a API
  caiu agora".
- **Um gateway de LLM (LiteLLM, OpenRouter):** serviço ou conta a mais para duas chamadas; o
  middleware do LangChain, que já está na dependência, faz o mesmo.
- **O `Runnable.with_fallbacks`:** o resultado não tem `bind_tools`, que o `create_agent` exige.
- **Repetir a chamada no Claude antes de trocar:** gasta o tempo curto do run e esconde uma API fora
  do ar atrás de mais espera.

## Consequências

- Uma falha no meio de uma resposta já transmitida não é recuperável: o texto parcial do Claude vai
  para a tela e a OpenAI recomeçaria a resposta. Na prática, os erros de chave, cota e disponibilidade
  chegam antes do primeiro trecho.
- A resposta muda de estilo quando a reserva atende, e o cache de prompt da Anthropic não vale para
  ela (a OpenAI faz o dela, sozinha).
- Quando o Claude está fora do ar, cada pergunta paga a chamada que falha (rápida, em erro de chave,
  cota ou 5xx; até 30 s num timeout) antes da OpenAI.
- Mais uma dependência a manter (`langchain-openai` 1.7.3 e `openai` 3.51.0) e mais um segredo.
- No Terraform, a versão do segredo precisa existir antes do `apply` do serviço dos agentes.
