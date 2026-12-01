# ADR 0003: Cliente da API gerado do OpenAPI e mesma origem entre web e API

- **Status:** Aceito
- **Data:** 2026-10-15

## Contexto

O web (Next.js) precisa chamar a API (FastAPI) com tipos certos, e a API vai mudar o tempo todo.
Com o servidor em Python (ADR 0002), o tRPC, que dava os tipos de graça entre dois lados
TypeScript, não serve.

## Decisão

- **O cliente é gerado do OpenAPI da API** pelo `@hey-api/openapi-ts` (versão exata), no pacote
  `packages/api-client`:
  - funções (`getHealth`) e hooks do TanStack Query (`getHealthOptions`);
  - o `operationId` de cada rota é o nome da função Python;
  - o código gerado é commitado, e o `pnpm generate` o refaz a partir de
    `apps/api/scripts/export_openapi.py`.
- **Mesma origem:** o navegador só fala com o web, e o Next repassa `/api/*` para a API
  (`rewrites`, com destino em `API_INTERNAL_URL`). O cliente gerado faz chamadas relativas
  (`/api/...`), sem CORS e sem cookie entre domínios.

## Alternativas consideradas

- **openapi-typescript + openapi-fetch:** mais enxuto, mas sem os hooks do TanStack Query.
- **orval:** equivalente; o hey-api é o recomendado pela documentação do FastAPI.
- **Tipos escritos à mão:** divergem da API sem ninguém perceber.
- **Web chamando a API direto, em outro domínio:** exige CORS e complica o cookie de sessão do login.

## Consequências

- Mudar uma rota exige `pnpm generate` no mesmo commit; o web para de compilar se usar o nome
  antigo, e o CI confere se o gerado está em dia.
- O destino do rewrite é lido no build: a imagem do web é construída para o endereço da API do
  ambiente (`--build-arg API_INTERNAL_URL`).
- O `@hey-api/openapi-ts` ainda é 0.x: atualizar é uma mudança deliberada, com o diff do gerado
  revisado.
