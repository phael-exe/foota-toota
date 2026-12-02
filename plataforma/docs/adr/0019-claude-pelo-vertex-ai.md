# ADR 0019: O Claude dos agentes pelo Vertex AI, sem a chave da Anthropic

- **Status:** Proposto
- **Data:** 2026-12-02

## Contexto

Os agentes do chat (ADR 0011) e o classificador dos guardrails (ADR 0013) chamam o Claude pela API
da Anthropic, com a `ANTHROPIC_API_KEY` guardada no Secret Manager. Isso pede uma conta e um
faturamento à parte, fora do projeto `smart-soccer-hub`, e um segredo a mais para criar, girar e
proteger. O resto da plataforma já roda e é cobrado no GCP, onde estão os créditos do projeto.

O Vertex AI serve os modelos da Anthropic (o Model Garden) com a mesma Messages API: o mesmo corpo
de pedido, o cache de prompt com os mesmos `cache_control`, o raciocínio e o `effort`. A
autenticação é a do IAM: a conta de serviço do Cloud Run pede o token ao metadata server, como já
faz para chamar o MCP.

## Decisão

1. **O provedor do Claude vira configuração**: `AGENTS_LLM_PROVEDOR` = `anthropic` (o padrão, o
   comportamento de antes) ou `vertex`. Com `vertex`, entram `AGENTS_VERTEX_PROJETO` (obrigatória)
   e `AGENTS_VERTEX_REGIAO` (padrão `global`, a localização recomendada para o Claude; aceita
   também `us`, `eu` ou uma região, como `us-east5`). A validação junta os erros numa mensagem só,
   como as outras, e recusa a `ANTHROPIC_API_KEY` junto com o Vertex: ela ficaria sem uso, e quem
   lesse o ambiente acharia que é ela que paga.
2. **O cliente é o `AnthropicVertex` do próprio SDK da Anthropic** (`anthropic[vertex]`, que só
   traz o `google-auth`), dentro de uma subclasse do `ChatAnthropic` (`ClaudeNoVertex`, em
   `agent/llm.py`) que troca só o cliente. O modelo continua sendo um `ChatAnthropic`: o
   middleware do cache de prompt continua marcando o pedido (o prefixo fixo do `SISTEMA`), e o
   `effort`, as ferramentas e o streaming não mudam. Valem para o agente e para o classificador.
3. **Os ids dos modelos são os mesmos** (`claude-haiku-5-5`, `claude-sonnet-5-5`): no Vertex AI,
   os modelos atuais usam o id da API da Anthropic, sem a data depois do `@` dos modelos antigos.
4. **O fallback do lado do servidor do Sonnet 5.5 sai no Vertex**, que não o tem: lá, uma recusa
   do classificador de segurança do modelo vira erro na tela (o Haiku, o modelo em produção, já
   era assim).
5. **O LLM falso serve também o formato do Vertex** (`/v1/projects/.../models/{modelo}:rawPredict`
   e `:streamRawPredict`, sem o `model` no corpo e com a `anthropic_version` do Vertex), com um
   token fixo: os testes passam pelo cliente do Vertex sem as credenciais do Google.
6. **No Terraform**, `local.claude_pelo_vertex` liga o provedor no serviço dos agentes, dá à conta
   `soccer-hub-agents` o `roles/aiplatform.user` e tira a `ANTHROPIC_API_KEY` do serviço. O
   segredo `anthropic-api-key` e a leitura dele ficam, para o rollback.

## O que o dono do projeto precisa fazer para ligar

O `claude_pelo_vertex` vem `false`: o primeiro `apply` só liga a API `aiplatform.googleapis.com`
(está no `infra/project.tf`) e não muda os agentes. Para ligar:

1. Aplicar o Terraform como está, para a API do Vertex AI ficar ligada.
2. Habilitar os modelos no Model Garden (Claude Haiku 5.5 e, para as avaliações, Claude Sonnet
   5.5): no console, abrir o card de cada modelo e clicar em habilitar, o que pede aceitar os termos
   da Anthropic. Só uma pessoa faz isso, pelo console. Conferir no card o id do modelo e as
   localizações em que ele está.
3. Conferir a cota do Claude em IAM e administrador > Cotas (as de "Anthropic" do Vertex AI, por
   modelo e localização, em pedidos e tokens por minuto) e pedir aumento se o padrão for pouco.
4. Pôr `claude_pelo_vertex = true` no `infra/locals.tf`, aplicar e conferir no log do serviço um `run encerrado` com `desfecho: concluido` e
   `cache_lido_tokens` acima de zero numa segunda pergunta.

## Alternativas consideradas

- **O `ChatAnthropicVertex` do `langchain-google-vertexai`:** não é um `ChatAnthropic`, então o
  middleware do cache de prompt o ignoraria (o prefixo deixaria de ir para o cache), e traz o
  `google-cloud-aiplatform` e as dependências dele para duas chamadas.
- **Chamar o `AnthropicVertex` direto, sem o LangChain:** o agente é o `create_agent` do LangChain
  (ADR 0011); trocar o modelo por fora dele refaria o laço, o cache e a reserva da OpenAI.
- **O Claude Platform no Google Cloud (`AnthropicGoogleCloud`, o operado pela Anthropic):** pede um
  workspace da Anthropic, e o cliente ainda é provisório no SDK. Fica para quando o Vertex não
  servir.
- **Trocar a chave por um token do metadata server feito à mão, sem o `google-auth`:** economiza
  uma dependência pequena, mas reimplementa a renovação de credenciais que o SDK já faz, e o mesmo
  código não rodaria em local com `gcloud auth application-default login`.

## Consequências

- Um segredo a menos no caminho do chat e o custo do Claude nos créditos do GCP. Quem pode chamar
  o modelo passa a ser uma permissão do IAM, auditada no projeto.
- O Claude fica preso ao que o Vertex AI tem: modelos e recursos novos podem chegar depois da API
  da Anthropic, e os que não existem lá (como o fallback do servidor) ficam de fora.
- As cotas são as do Vertex AI, por modelo e localização, e podem começar baixas; o `global` tem a
  sua. Um 429 vira `llm_ocupado`, como antes. Fora do `global`, o modelo precisa estar na região
  escolhida.
- A latência pode mudar (o caminho passa pelo Google), e o primeiro pedido de cada instância busca
  o token no metadata server. As perguntas de referência (`pnpm eval`) medem isso; os preços do
  relatório continuam os da API da Anthropic, e os do Vertex são os da tabela do GCP.
- Em local, `AGENTS_LLM_PROVEDOR=vertex` pede as credenciais padrão do Google
  (`gcloud auth application-default login`) e acesso ao projeto.
- **Rollback:** `claude_pelo_vertex = false` no `infra/locals.tf` e aplicar (a chave volta do
  segredo, que não foi apagado), ou só `AGENTS_LLM_PROVEDOR=anthropic` com a chave no ambiente.
