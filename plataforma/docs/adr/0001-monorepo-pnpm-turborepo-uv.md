# ADR 0001: Monorepo pnpm + Turborepo com uv workspace para Python

- **Status:** Aceito
- **Data:** 2026-10-15

## Contexto

A plataforma tem partes em duas linguagens: o web em TypeScript e todo o servidor em Python (API,
agentes e MCP, ver ADR 0002). As partes mudam juntas: uma rota nova na API muda o cliente do web no
mesmo commit. Os apps Python precisam das mesmas versões de bibliotecas, e quem trabalha no
repositório precisa de um único jeito de rodar lint, tipos e testes.

## Decisão

- **Um repositório**, com `apps/` (o que roda) e `packages/` (o que é compartilhado).
- **TypeScript: pnpm workspaces + Turborepo.** O Turborepo orquestra `dev`, `lint`, `typecheck` e
  `test` em todos os pacotes. Lint, tipos e testes rodam sem cache (`cache: false`): eles devem
  sempre executar de verdade.
- **Python: um uv workspace** com raiz virtual no `pyproject.toml` da raiz e **um único `uv.lock`**.
  Cada app ou pacote Python é membro do workspace. O ruff é configurado uma vez, na raiz.
- **As duas linguagens se juntam pelo Turborepo:** cada membro Python tem um `package.json` só com
  scripts que chamam `uv run --locked …`. Assim `pnpm lint && pnpm typecheck && pnpm test` cobre
  tudo.
- **Versões exatas** em todo lugar (`-E` no pnpm, `==` no Python) e lockfiles versionados.

## Alternativas consideradas

- **Repositórios separados** (web, API, agentes): o contrato entre eles quebraria sem aviso, e cada
  mudança transversal viraria vários PRs.
- **Só pnpm, sem Turborepo:** daria para rodar scripts com `pnpm -r`, mas sem o paralelismo e a
  saída por pacote; com o Python entrando pelo mesmo caminho, o Turborepo paga o custo.
- **Suporte nativo do Turborepo a Python:** ainda experimental.
- **Um `pyproject.toml` por app, sem workspace:** cada app teria o próprio lock, e a mesma biblioteca
  poderia aparecer em versões diferentes entre a API e os agentes.
- **Nx ou moon:** resolvem o mesmo problema com bem mais configuração.

## Consequências

- Um comando roda o gate do repositório inteiro, nas duas linguagens.
- `uv run --locked` falha se o `pyproject.toml` e o `uv.lock` divergirem: dependência nova exige
  `uv lock` no mesmo commit.
- O `package.json` dos membros Python é só uma fachada de scripts; as dependências Python moram no
  `pyproject.toml`.
- Quem clona precisa de Node, pnpm e uv. O devcontainer entregava os três nas versões certas no
  repositório original; esta cópia não o traz, e as versões ficam no `.nvmrc`, no `packageManager`
  e no `pyproject.toml`.
