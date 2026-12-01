# ADR 0002: Todo o servidor em Python; o contrato com o web é o OpenAPI

- **Status:** Aceito
- **Data:** 2026-10-15

## Contexto

O servidor da plataforma tem três partes: a API que o navegador chama, o serviço de agentes (LLM) e
o servidor MCP que dá aos agentes acesso de leitura aos dados de futebol. O ecossistema de agentes,
de LLM e de dados (BigQuery, Pydantic) é mais maduro em Python. O web é Next.js e precisa de um
contrato tipado com a API.

## Decisão

- **API, agentes e MCP em Python 3.12.** A API é FastAPI e é a única dona do banco da plataforma.
- **Um pacote compartilhado, `packages/domain`,** guarda os modelos Pydantic usados por mais de um
  app.
- **O contrato entre web e API é o OpenAPI que o FastAPI gera.** O web consome um cliente TypeScript
  gerado a partir dele, e o CI regenera o cliente e falha se houver diferença.
- **Fronteiras de import guardadas pelo ruff (`TID251`):** só a camada de agentes importa o
  framework de agentes. Novas fronteiras entram na mesma regra.

## Alternativas consideradas

- **API em TypeScript com tRPC** (o desenho de outros projetos de referência): o tRPC só funciona
  com TypeScript nos dois lados, e o servidor teria duas linguagens.
- **Tipos escritos à mão no web:** divergem da API sem ninguém perceber.
- **GraphQL:** resolve o contrato, mas traz um servidor e um cliente a mais sem necessidade.

## Consequências

- Uma linguagem no servidor inteiro, com o mesmo lint, os mesmos tipos e as mesmas bibliotecas.
- Mudar uma rota exige regenerar o cliente no mesmo commit; o CI garante.
- O web não importa nada do servidor: tudo passa pelo contrato.
