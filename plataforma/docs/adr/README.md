# Architecture Decision Records (ADRs)

Os ADRs registram **por que** a plataforma é como é. Cada um descreve uma decisão estrutural, as
alternativas consideradas e as consequências aceitas.

## Quando escrever um ADR

Quando a decisão:

- muda a estrutura do sistema ou a forma como as partes se comunicam;
- é difícil ou cara de reverter;
- afeta quem consome a plataforma (por exemplo, o time de dados).

Convenções de código e detalhes de implementação não viram ADR: eles vão para o README ou para os
comentários da pasta correspondente. (No repositório original, iam para o `CLAUDE.md` da pasta; esta
cópia não traz esses arquivos.)

## Regras

- Um arquivo por decisão: `NNNN-titulo-curto.md`, com numeração sequencial.
- **ADRs aceitos não são editados.** Se a decisão mudar, escreva um novo ADR e marque o antigo como
  `Substituído por NNNN`.
- Status possíveis: `Proposto`, `Aceito`, `Substituído por NNNN`, `Substituído em parte por NNNN`,
  `Descartado`.

## Modelo

```markdown
# ADR NNNN: Título

- **Status:** Proposto
- **Data:** AAAA-MM-DD

## Contexto

O problema e as forças em jogo.

## Decisão

O que foi decidido, de forma direta.

## Alternativas consideradas

Cada alternativa e por que não foi escolhida.

## Consequências

O que melhora, o que piora e quais riscos ficam.
```

## Índice

| ADR                                                   | Decisão                                                                  | Status                               |
| ----------------------------------------------------- | ------------------------------------------------------------------------ | ------------------------------------ |
| [0001](0001-monorepo-pnpm-turborepo-uv.md)            | Monorepo pnpm + Turborepo com uv workspace para Python                   | Aceito                               |
| [0002](0002-servidor-python-contrato-openapi.md)      | Todo o servidor em Python; o contrato com o web é o OpenAPI              | Aceito                               |
| [0003](0003-cliente-gerado-e-mesma-origem.md)         | Cliente da API gerado do OpenAPI e mesma origem entre web e API          | Aceito                               |
| [0004](0004-login-pela-api-com-sessao-no-banco.md)    | Login com Google feito pela API, com sessão no banco                     | Aceito                               |
| [0005](0005-dev-main-e-deploy-continuo.md)            | Branches `dev` e `main`, com deploy contínuo da `main`                   | Substituído em parte por 0007        |
| [0006](0006-infraestrutura-em-terraform.md)           | Infraestrutura do GCP em Terraform                                       | Aceito                               |
| [0007](0007-main-como-branch-padrao.md)               | A `main` como branch padrão do repositório                               | Aceito                               |
| [0008](0008-design-system-na-raiz.md)                 | Design system na raiz, com o DESIGN.md como fonte da verdade             | Aceito                               |
| [0009](0009-dados-de-futebol-atras-de-uma-porta.md)   | Dados de futebol atrás de uma porta, começando por uma amostra congelada | Substituído em parte por 0016 e 0017 |
| [0010](0010-api-le-o-bucket-com-recorte-e-recarga.md) | A API lê o bucket do time de dados direto, com recorte e recarga         | Substituído em parte por 0016 e 0017 |
| [0011](0011-chat-agente-e-mcp.md)                     | O chat, com os agentes e o MCP atrás da API                              | Substituído em parte por 0015        |
| [0012](0012-fallback-do-modelo-para-a-openai.md)      | O chat cai para a OpenAI quando o Claude falha                           | Aceito                               |
| [0013](0013-guardrails-do-chat-com-classificador.md)  | Os guardrails do chat com um classificador e a moderação                 | Aceito                               |
| [0014](0014-videos-do-youtube-no-chat.md)             | Vídeos de futebol do YouTube dentro do chat                              | Aceito                               |
| [0015](0015-conversas-do-chat-no-servidor.md)         | As conversas do chat guardadas no servidor, por conta                    | Aceito                               |
| [0016](0016-so-as-predicoes-do-modelo.md)             | Só as predições do modelo, com a prova de que vieram antes do jogo       | Aceito                               |
| [0017](0017-todas-as-ligas-do-bucket-sem-cair.md)     | Todas as ligas do bucket, sem um dado ruim derrubar a plataforma         | Aceito                               |
| [0018](0018-banco-no-cloud-sql.md)                    | O Postgres no Cloud SQL, com PITR, e a VM só até a virada                | Proposto                             |
| [0019](0019-claude-pelo-vertex-ai.md)                 | O Claude dos agentes pelo Vertex AI, sem a chave da Anthropic            | Proposto                             |
| [0020](0020-placar-ao-vivo-pelo-bucket.md)            | O placar ao vivo por um arquivo pequeno no mesmo bucket                  | Proposto                             |
