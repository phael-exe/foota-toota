# Smart Soccer Hub

Plataforma de futebol com um chat de IA: mostra ligas, partidas, times e predições de resultado, e
um agente responde perguntas sobre esses dados.

É o produto da disciplina PDM_BIA (Graduação em Inteligência Artificial). O pipeline de dados e os
modelos ficam com o time de dados do grupo; este repositório é a plataforma, que lê o que eles
entregam.

> Esta pasta é uma cópia da plataforma trazida do repositório próprio dela para dentro do
> foota-toota. O CI dela aqui é o [`.github/workflows/plataforma.yml`](../.github/workflows/plataforma.yml)
> da raiz: verifica (lint, tipos, testes, cliente gerado e Terraform) e, num push para a `main`,
> publica no Cloud Run pelo provedor `foota-toota` da Workload Identity (`infra/github.tf`). O
> repositório original ainda tem o próprio provedor; com os dois ligados, vale o último deploy.
> O devcontainer, o template de PR e os `CLAUDE.md` de lá não vieram para cá.

## Stack

Monorepo (pnpm + Turborepo para TypeScript, uv workspace para Python):

- **web:** Next.js, assistant-ui (AG-UI) e TanStack Query, com um cliente gerado do OpenAPI da API.
- **api:** FastAPI.
- **agents:** LangGraph com Claude (API da Anthropic) e a OpenAI de reserva quando o Claude falha
  (no código; desligada em produção, ver o ADR 0012).
- **mcp:** servidor MCP com as ferramentas de consulta aos dados.
- **Logs:** structlog (`packages/logs`), em JSON no stdout fora de local, com o campo `severity`
  que o Cloud Logging lê; a API tem um log de acesso próprio que grava só o método, o template da
  rota, o status e a duração. Não há tracing nem serviço de observabilidade de LLM: os agentes
  recusam as variáveis `LANGSMITH_*` e `LANGCHAIN_*`.

A identidade visual está no [`DESIGN.md`](DESIGN.md) e em [`design-system/`](design-system/README.md).

## Como rodar

Você precisa de Node na versão do `.nvmrc` (24), pnpm 12 (`corepack enable pnpm` usa a versão do
`packageManager` do `package.json`), uv 0.13.1 ou mais novo e Docker. Rode tudo de dentro de
`plataforma/`. Os scripts dos apps usam sintaxe de shell POSIX (`${APP_ENV:-local}`, `&&`): no
Windows, rode-os pelo Git Bash ou pelo WSL.

```bash
pnpm install
uv sync --locked --all-packages
pnpm infra:up          # docker compose up -d postgres (sem porta publicada; ver abaixo)
pnpm --filter @soccer-hub/api db:migrate
pnpm lint && pnpm typecheck && pnpm test
pnpm dev               # web em http://localhost:3000, API em http://localhost:8000
pnpm test:e2e          # Playwright (rode pnpm test:e2e:install uma vez)
```

Duas diferenças desta cópia para o repositório original:

- **O Postgres do `compose.yaml` não publica a porta:** ele serve aos outros serviços do compose,
  e não ao `localhost:5432`. Os testes da API esperam `soccer_hub_test` em `localhost:5432`
  (`apps/api/tests/conftest.py`, ou `DATABASE_URL_TEST`), e a migration e o `pnpm dev` precisam
  de um banco no `DATABASE_URL`. Até o compose publicar a porta, suba um Postgres 18 à parte, como
  o do CI, e aponte o `DATABASE_URL` para ele:
  `docker run -d -p 127.0.0.1:5432:5432 -e POSTGRES_USER=soccer_hub -e POSTGRES_PASSWORD=soccer_hub -e POSTGRES_DB=soccer_hub_test postgres:18-alpine`.
- **O `env/<APP_ENV>.env` não veio:** os scripts `dev`, `start` e `db:migrate` leem o `.env` desta
  pasta e o `env/local.env`, que não existe aqui. Ponha no `.env` as variáveis de cada serviço (a
  API precisa ao menos de `DATABASE_URL`, `APP_URL`, `AUTH_SECRET`, `GOOGLE_CLIENT_ID` e
  `GOOGLE_CLIENT_SECRET`; o web, de `API_INTERNAL_URL`). O `compose.yaml` mostra os valores de
  desenvolvimento de cada serviço.

Para ver a plataforma como ela roda na nuvem, pelas imagens Docker: `docker compose up --build`.

**Login com Google:** a API precisa das credenciais do cliente OAuth `smart-soccer-hub-local`
(projeto `smart-soccer-hub` no GCP). Ponha no `.env` desta pasta, que não vai para o Git:

```
GOOGLE_CLIENT_ID=...apps.googleusercontent.com
GOOGLE_CLIENT_SECRET=...
```

Enquanto o app estiver em modo de teste no Google, só os e-mails cadastrados como usuários de teste
conseguem entrar.

As decisões de arquitetura estão em [`docs/adr/`](docs/adr/README.md). O padrão de branch, commit e
PR está em [`CONTRIBUTING.md`](CONTRIBUTING.md).

## Estado

No ar no Cloud Run, com quatro serviços (web, API, MCP e agentes) e o job de migration. O site
mostra as ligas do bucket do time de dados, com partidas, times, classificação, notícias e as
predições do modelo (9 ligas com modelo na exportação de 30/11/2026). Tem login com Google, o time
do coração e o chat "Perguntar", com guardrails, vídeos do YouTube e as conversas guardadas por
conta. As decisões de cada parte estão nos ADRs 0009 a 0017.

## Banco

Em produção, o Postgres roda hoje numa VM (`infra/database.tf`). A ida para o Cloud SQL está pronta
em `infra/cloudsql.tf` e espera a janela: o ADR [0018](docs/adr/0018-banco-no-cloud-sql.md) traz o
passo a passo, da cópia à virada (`local.banco`) e à volta.
