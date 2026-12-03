# ADR 0005: Branches `dev` e `main`, com deploy contínuo da `main` pelo GitHub Actions

- **Status:** Substituído em parte por 0007 (o branch padrão)
- **Data:** 2026-10-16

## Contexto

A plataforma roda no Cloud Run (projeto `smart-soccer-hub`), com o Postgres numa VM. Até aqui, cada
versão era publicada à mão: build das imagens numa máquina local, push para o Artifact Registry,
migration e deploy. Isso depende de alguém lembrar e de uma máquina com Docker, e o que está no ar
pode ficar diferente do que está no repositório.

Ao mesmo tempo, nem todo merge deve ir ao ar: o trabalho do dia a dia precisa de um lugar para se
acumular antes de virar produção.

## Decisão

- **Dois branches de vida longa:**
  - `dev`, o branch padrão: recebe os PRs do dia a dia (`feat/*`, `fix/*`...);
  - `main`, o que está em produção: só recebe PR vindo da `dev` (uma publicação) ou de `hotfix/*`
    (correção urgente, que depois volta para a `dev` por merge).
- **Os dois são protegidos pelos mesmos checks do CI.** Na `main`, o check `Origem do PR` recusa PR
  de outro branch.
- **Merge sempre com `merge`, nunca squash:** a `main` não ganha commits que a `dev` não tem.
- **Todo push na `main` publica**, no job `deploy` do `ci.yml`, depois do gate, das imagens e do E2E:
  imagens com a tag do commit (12 caracteres), migration (job `soccer-hub-migrate`), API, web e uma
  checagem de saúde. Um deploy por vez. **Estado atual:** são quatro serviços no Cloud Run
  (`soccer-hub-web`, `soccer-hub-api`, `soccer-hub-mcp` e `soccer-hub-agents`) e o job
  `soccer-hub-migrate` (`infra/run.tf`), e a conta do deploy age como as contas dos quatro
  (`infra/identities.tf`). O `ci.yml` com o job `deploy` e a Workload Identity (`infra/github.tf`
  e `infra/locals.tf`) nasceram no repositório original da plataforma. Desde 03/12/2026 o
  foota-toota também publica: o job `deploy` do `.github/workflows/plataforma.yml` da raiz entra
  pelo provedor `foota-toota` (`infra/github.tf`), com a mesma conta e os mesmos passos. Enquanto
  os dois repositórios publicarem, vale o último deploy.
- **Sem chave guardada no GitHub:** o job se autentica por Workload Identity Federation. O token
  OIDC do GitHub vira uma credencial de 1 hora da conta `soccer-hub-deployer`. O provedor só aceita
  este repositório (pelo id numérico) e a `main`.
- **A conta do deploy tem o mínimo:** envia imagens ao repositório `soccer-hub`, publica no Cloud Run
  (`run.developer`) e age só como as contas da API e do web. Não lê segredos nem mexe na VM.

## Alternativas consideradas

- **Só a `main`, publicando a cada merge:** mais simples, mas todo PR iria direto ao ar.
- **Chave JSON da conta de serviço como segredo do GitHub:** a chave não expira; se vazar, publica
  no projeto até alguém perceber.
- **Cloud Build com gatilho no repositório:** mais uma ferramenta e outro lugar para olhar, com o CI
  já no GitHub Actions.
- **Publicar a `dev` num ambiente de teste:** útil, mas dobra a infraestrutura; fica para quando
  houver necessidade.

## Consequências

- O que está no ar é sempre um commit da `main`, identificável pela tag da imagem.
- Publicar é abrir um PR `dev → main`: ele mostra tudo o que entra na versão.
- Um merge ruim na `main` vai ao ar; os checks seguram antes, e a revisão anterior do Cloud Run
  continua disponível para voltar (`gcloud run services update-traffic`).
- Uma migration que falha interrompe o deploy antes da API nova subir.
- Um hotfix exige o merge da `main` de volta na `dev`.
