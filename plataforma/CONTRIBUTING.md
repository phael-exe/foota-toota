# Como contribuir

## Fluxo

Esta pasta vive dentro do repositório foota-toota, cujo branch padrão é a `main` (não há `dev`).

1. Crie um branch a partir da `main`, com o nome `tipo/descricao-curta` (ex.: `feat/api-base`,
   `fix/login-expirado`).
2. Faça commits pequenos e coesos (veja abaixo).
3. Antes de abrir o PR, rode o gate de dentro de `plataforma/`:
   `pnpm lint && pnpm typecheck && pnpm test`.
4. Abra o PR para a `main`.
5. O CI da plataforma (`.github/workflows/plataforma.yml` da raiz: lint, tipos, testes, cliente
   gerado em dia e Terraform `fmt`/`validate`) precisa ficar verde para o merge.

**Publicar:** o merge aqui não publica nada. O deploy no Cloud Run continua saindo do repositório
original da plataforma, com o fluxo `dev` → `main` dos ADRs 0005 e 0007: a Workload Identity do
`infra/github.tf` só aceita aquele repositório.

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
(`claude`, `adr`, `ci`, `infra`). Sem escopo quando a mudança é do repositório inteiro.

Exemplos:

```
feat(api): configuração validada na subida
fix(web): cabeçalho sem o usuário depois do logout
docs(adr): login pela API com sessão no banco
```

O corpo é opcional e curto: só o que o título não diz. A explicação longa vai no PR.

Para o git abrir o editor já com o guia do padrão, ative o template uma vez por clone (o caminho é
relativo à raiz do repositório):

```bash
git config commit.template plataforma/.gitmessage
```

## Pull requests

- Um PR por entrega coesa, com o título no mesmo padrão dos commits.
- Descreva no PR o que muda, por quê e como verificar (não há template de PR neste repositório).
- Mudança estrutural vem com um ADR em [`docs/adr/`](docs/adr/README.md).
