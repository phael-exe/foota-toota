# ADR 0006: Infraestrutura do GCP em Terraform

- **Status:** Aceito
- **Data:** 2026-10-16

## Contexto

A plataforma roda no GCP: rede privada, uma VM com o Postgres, bucket de backup, segredos, contas de
serviço, Cloud Run e a federação do deploy (ADR 0005). Tudo foi criado à mão com o `gcloud`. Não há
registro versionado do que existe; uma mudança no console passa despercebida, e recriar o ambiente
exigiria repetir dezenas de comandos na ordem certa.

## Decisão

- **A infraestrutura é descrita em Terraform, na pasta `infra/`,** com o Terraform e o provider
  `google` em versão exata e o lockfile versionado.
- **Os recursos existentes foram importados** (blocos `import`), não recriados: o primeiro `plan`
  precisa dizer "No changes" para provar que o código descreve o que está no ar. (Histórico: os
  blocos `import` já cumpriram o papel e não estão mais em `infra/`.)
- **O state fica num bucket próprio** (`smart-soccer-hub-tfstate`), versionado e fechado ao público,
  criado à mão porque precisa existir antes do primeiro state.
- **Recursos com dados** (VM, disco do Postgres, bucket de backup, segredos) têm `prevent_destroy`, e
  a VM tem `deletion_protection`.
- **Valores de segredo ficam fora:** o Terraform cria o segredo e quem o lê; o valor é posto com o
  `gcloud`, para não ficar em texto puro no state.
- **A imagem em produção é do CI:** o Terraform ignora a imagem dos serviços e do job.
- **Permissões só com `*_iam_member`**, que somam sem apagar as permissões que o GCP mantém.
- **O `apply` roda da máquina de quem administra**, com as próprias credenciais. O CI confere
  formato e sintaxe (`fmt` e `validate`).

## Alternativas consideradas

- **Continuar com `gcloud` e documentação:** sem detecção de diferença e sem revisão por PR.
- **OpenTofu:** o fork aberto do Terraform, compatível; o Terraform foi escolhido por ser o mais
  usado nos projetos de referência. A troca, se vier, é simples.
- **Pulumi ou Config Connector:** mais uma linguagem ou um cluster Kubernetes para administrar.
- **`plan` e `apply` pelo CI:** exigiria uma conta com permissão ampla no GitHub; fica para depois.

## Consequências

- Mudança de infraestrutura passa a ser um PR em `infra/`, com o `plan` conferido antes do `apply`.
- Mudanças feitas no console são desfeitas no próximo `apply`.
- O cliente OAuth, a conta de faturamento e o orçamento continuam manuais.
- Quem roda o `apply` precisa de permissão de dono no projeto.
