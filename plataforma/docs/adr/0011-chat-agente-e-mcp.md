# ADR 0011: O chat, com os agentes e o MCP atrás da API

- **Status:** Aceito; substituído em parte por 0015 (a conversa na aba do navegador)
- **Data:** 2026-11-13

## Contexto

A plataforma mostra os dados de futebol, e a tela "Perguntar" precisa de um assistente que responda
sobre eles. O objetivo é a conexão ponta a ponta funcionando, e não um agente complexo. Duas regras
já valem no repositório:

- a API é a única dona dos dados (ADR 0009 e 0010), e só a camada de agentes importa LangGraph e
  LangChain;
- o web fala com a API pelo cliente gerado do OpenAPI (ADR 0003).

O chat responde em streaming, chama ferramentas e precisa caber nos créditos de educação do GCP e
num orçamento pequeno de tokens.

## Decisão

1. **A topologia:** navegador → API (`/api/chat`) → agentes (`apps/agents`) → MCP (`apps/mcp`) → as
   rotas públicas de `/api/futebol`.
   - **A API** confere a sessão, a mesma origem e a lista de quem pode usar o chat
     (`CHAT_EMAILS_PERMITIDOS`, vazia é ninguém). Ela também monta o contexto da pessoa (o nome e o
     time do coração) e repassa o stream com o evento final garantido.
   - **Os agentes** não tocam em banco nem em bucket: só enxergam as ferramentas do MCP.
   - **O MCP** é um serviço próprio, sem estado, que lê a API por HTTP. Os dados ficam num lugar só, e
     o mesmo MCP serve a outro cliente (o Claude Desktop numa demonstração).
2. **O agente é o `create_agent` do LangChain** (sobre o LangGraph), com dois middlewares prontos:
   - o teto de 8 chamadas ao modelo por pergunta (`ModelCallLimitMiddleware`);
   - o cache de prompt da Anthropic (`AnthropicPromptCachingMiddleware`).

   Ele não tem roteador nem checkpointer: a conversa vive na aba do navegador e chega a cada pergunta,
   só o texto das últimas 10 mensagens.

   > Substituído em parte pelo ADR 0015: a conversa passou a ser guardada no servidor, por conta.
   > O agente continua sem estado e recebe só o texto das últimas 10 mensagens.

3. **A ponte MCP → LangChain é nossa**, com o `fastmcp.Client`: cada ferramenta do MCP vira um
   `StructuredTool` com o esquema do servidor, e o erro da ferramenta volta ao modelo como texto.
4. **O transporte com o navegador é o AG-UI 1.0** (`ag-ui-protocol` 1.0.0 no Python, `@ag-ui/client`
   1.0.3 no navegador), com um tradutor nosso sobre o `astream_events` do agente. O stream do chat é a
   **exceção registrada à regra do cliente gerado**: o login, a conta e o `/me` continuam pelo
   cliente gerado.
5. **O cache:** o prompt de sistema e as ferramentas são um prefixo fixo, marcado para o cache. O
   "agora" e quem pergunta vão na frente da última mensagem, depois do ponto de cache.
6. **Entre os serviços:** no Cloud Run, os agentes e o MCP são privados, e só a conta da API invoca
   os agentes e só a dos agentes invoca o MCP, com um ID token. Em local, a API manda um segredo
   compartilhado (`AGENTS_TOKEN_INTERNO`).
7. **Os tempos diminuem de fora para dentro:** o proxy do web dá 120 s, a API 90 s, o run do agente
   75 s, e cada chamada ao modelo ou ferramenta 30 s. Um comentário SSE (`: ping`) a cada 15 s mantém
   a conexão viva.
8. **O modelo é uma variável** (`AGENTS_MODEL`): o Claude Haiku 5.5 ou o Claude Sonnet 5.5, escolhido
   por um conjunto de perguntas de referência. Os pedidos não mandam `temperature` nem `tool_choice`
   forçado, que esses modelos recusam, e levam o `max_tokens` explícito. No Sonnet, a recusa do
   classificador cai num modelo de fallback do lado da API.
9. **Os testes não gastam crédito:** um LLM falso no formato da Messages API, servido pelos próprios
   agentes fora de prod, conversa com o `ChatAnthropic` de verdade. Ele é recusado em prod.

As versões, que substituem as que a stack de referência previa (`ag-ui-protocol` 0.1.22 e
`@ag-ui/client` 0.0.59), são estas: `fastmcp` 4.1.4 (`mcp` 2.3.0), `langchain` 1.4.7,
`langchain-core` 1.7.3, `langgraph` 1.2.18, `langchain-anthropic` 1.7.7, `anthropic` 1.17.0,
`ag-ui-protocol` 1.0.0, `@assistant-ui/react` 0.15.32, `@assistant-ui/react-ag-ui` 0.1.1 e
`@ag-ui/client` 1.0.3.

## Alternativas consideradas

- **O agente lendo o repositório da API direto, sem MCP:** é menos um serviço. Mas os agentes
  passariam a carregar os dados (a memória e a recarga do ADR 0010 em dobro), e a fronteira "os
  agentes não acessam dado" viraria convenção em vez de rede.
- **O MCP dentro da API:** economiza um serviço, mas mistura o processo que serve o site com o que o
  modelo chama, e o MCP perde o uso por outro cliente.
- **O `langchain-mcp-adapters`:** trava o `mcp` abaixo da 2, e o FastMCP 4 exige a 2; os dois não
  cabem num `uv.lock` só. O `MCPAdapter` do `langchain[mcp]` está em beta e avisa a cada processo.
- **O `ag-ui-langgraph`:** traduz o grafo inteiro, inclusive o estado e o resultado das ferramentas,
  para o navegador. O tradutor próprio manda só o texto e o nome da ferramenta em uso.
- **O `create_react_agent` do LangGraph:** foi descontinuado em favor do `create_agent`.
- **Um checkpointer com o histórico no banco:** fica para quando o histórico precisar sobreviver à
  aba.

## Consequências

- Dois serviços novos no Cloud Run, com instância mínima 0: a primeira pergunta depois de um tempo
  parado acorda três serviços.
- O web passa a ter um caminho fora do cliente gerado; o `chat-runtime-provider.tsx` é o único
  ponto dele que conhece o AG-UI.
- O custo por pergunta medido na prova, com o cache quente, ficou perto de US$ 0,0001 no Haiku e de
  US$ 0,002 no Sonnet.
- A ponte e o tradutor próprios são código nosso a manter quando o LangChain ou o AG-UI mudarem.
