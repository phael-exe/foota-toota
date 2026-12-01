# Como contribuir

## Fluxo

Dois branches de vida longa (ADR 0005): a `dev` recebe o trabalho do dia a dia, e a `main` é o que
está em produção.

1. Crie um branch a partir da `dev`, com o nome `tipo/descricao-curta` (ex.: `feat/api-base`,
   `fix/login-expirado`).
2. Faça commits pequenos e coesos (veja abaixo).
3. Antes de abrir o PR, rode o gate: `pnpm lint && pnpm typecheck && pnpm test`.
4. Abra o PR para a `dev` (`gh pr create --base dev`; o branch padrão é a `main`). O template já vem
   preenchido com as seções.
5. O CI (lint, tipos, testes, cliente gerado em dia, imagens e E2E) precisa ficar verde para o
   merge. O merge é sempre `merge`, nunca squash.

**Publicar:** um PR da `dev` para a `main`. O CI roda de novo, e o merge publica no Cloud Run
(imagens, migration, API e web). A `main` só aceita PR da `dev` ou de `hotfix/*`.

**Correção urgente:** um branch `hotfix/descricao` a partir da `main`, PR para a `main` e, depois do
merge, a `main` mergeada de volta na `dev`.

## Commits

Padrão: `tipo(escopo): descrição`, em português, com o título de até ~72 caracteres.

| Tipo       | Quando usar                                                   |
| ---------- | ------------------------------------------------------------- |
| `feat`     | funcionalidade nova                                           |
| `fix`      | correção de bug                                               |
| `refactor` | mudança de código sem mudar o comportamento                   |
| `test`     | só testes                                                     |
| `docs`     | só documentação (incluindo ADRs)                              |
| `ci`       | GitHub Actions                                                |
| `chore`    | ferramentas, configuração e dependências, sem mudar o produto |

Escopo é o app ou pacote tocado (`web`, `api`, `domain`, `config`, `api-client`, `design-system`) ou a área
(`claude`, `devcontainer`, `adr`, `ci`, `infra`). Sem escopo quando a mudança é do repositório inteiro.

Exemplos:

```
feat(api): configuração validada na subida
fix(web): cabeçalho sem o usuário depois do logout
docs(adr): login pela API com sessão no banco
```

O corpo é opcional e curto: só o que o título não diz. A explicação longa vai no PR.

Para o git abrir o editor já com o guia do padrão, ative o template uma vez por clone (o
devcontainer já faz isso):

```bash
git config commit.template .gitmessage
```

## Pull requests

- Um PR por entrega coesa, com o título no mesmo padrão dos commits.
- Preencha o template (`.github/pull_request_template.md`): o que muda, por quê, como verificar.
- Mudança estrutural vem com um ADR em [`docs/adr/`](docs/adr/README.md).
