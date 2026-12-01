# Smart Soccer Hub

Plataforma de futebol com um chat de IA: mostra ligas, partidas, times e predições de resultado, e
um agente responde perguntas sobre esses dados.

É o produto da disciplina PDM_BIA (Graduação em Inteligência Artificial). O pipeline de dados e os
modelos ficam com o time de dados do grupo; este repositório é a plataforma, que lê o que eles
entregam.

## Stack

Monorepo (pnpm + Turborepo para TypeScript, uv workspace para Python):

- **web:** Next.js, assistant-ui (AG-UI) e TanStack Query, com um cliente gerado do OpenAPI da API.
- **api:** FastAPI.
- **agents:** LangGraph com Claude (API da Anthropic) e a OpenAI de reserva quando o Claude falha.
- **mcp:** servidor MCP com as ferramentas de consulta aos dados.
- **Observabilidade:** OpenTelemetry, Grafana e Langfuse.

A identidade visual está no [`DESIGN.md`](DESIGN.md) e em [`design-system/`](design-system/README.md).

## Como rodar

O caminho mais curto é o **devcontainer** (VS Code: "Reopen in Container"). Ele traz Node, pnpm, uv e
o Postgres 18 nas versões do projeto e instala as dependências.

Fora dele, você precisa de Node 24 (`.nvmrc`), pnpm 12 (`corepack enable pnpm` usa a versão do
`package.json`), uv 0.13 ou mais novo e Docker:

```bash
pnpm install
uv sync --locked --all-packages
pnpm infra:up          # Postgres em localhost:5432
pnpm --filter @soccer-hub/api db:migrate
pnpm lint && pnpm typecheck && pnpm test
pnpm dev               # web em http://localhost:3000, API em http://localhost:8000
pnpm test:e2e          # Playwright (rode pnpm test:e2e:install uma vez)
```

Para ver a plataforma como ela roda na nuvem, pelas imagens Docker: `docker compose up --build`.

**Login com Google:** a API precisa das credenciais do cliente OAuth `smart-soccer-hub-local`
(projeto `smart-soccer-hub` no GCP). Ponha no `.env` da raiz, que não vai para o Git:

```
GOOGLE_CLIENT_ID=...apps.googleusercontent.com
GOOGLE_CLIENT_SECRET=...
```

Enquanto o app estiver em modo de teste no Google, só os e-mails cadastrados como usuários de teste
conseguem entrar.

As decisões de arquitetura estão em [`docs/adr/`](docs/adr/README.md). O padrão de branch, commit e
PR está em [`CONTRIBUTING.md`](CONTRIBUTING.md).

## Estado

Em construção: a base do monorepo, a API (`/api/health`, banco com migrations) e o web (Next.js com
o cliente gerado da API) estão prontos. O CI roda em todo PR, e o login com Google funciona. A fundação está completa.
