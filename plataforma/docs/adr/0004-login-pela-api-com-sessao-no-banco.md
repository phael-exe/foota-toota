# ADR 0004: Login com Google feito pela API, com sessão no banco

- **Status:** Aceito
- **Data:** 2026-10-15

## Contexto

A plataforma precisa saber quem está usando, a começar pelo chat. O público é aberto, e quase todo
mundo tem conta Google. A API é a única dona do banco e a única que o navegador chama (ADR 0002 e
0003).

## Decisão

- **Google como provedor, por OIDC (Authorization Code com PKCE), conduzido pela API** com o
  Authlib:
  - `/api/auth/login` manda ao Google, e `/api/auth/callback` recebe o `code`, troca pelo ID token
    (servidor a servidor, com o client secret) e valida a assinatura, o emissor, a audiência, a
    validade e o `nonce`;
  - só e-mail verificado entra.
- **O state, o nonce e o PKCE** ficam num cookie temporário assinado (`SessionMiddleware`), restrito
  a `/api/auth`, que vale 10 minutos.
- **Sessão no banco:** a tabela `sessions` guarda só o **hash** de um token aleatório. O token vai
  num cookie `HttpOnly` e `SameSite=Lax`, `Secure` quando o site é https. Sair apaga a linha.
- **Usuários** na tabela `users`, identificados pelo `sub` do Google (o e-mail pode mudar).
- **Fora de local, o provedor é sempre o Google** e o site é sempre https: as configurações recusam
  outra coisa na subida.
- **Testes e E2E** usam um provedor OIDC falso, por HTTP, com o mesmo protocolo. O código de login
  da API roda inteiro; só muda o endereço do provedor.

## Alternativas consideradas

- **Auth.js no Next:** o login ficaria no web, mas a dona do banco e das regras é a API; seriam dois
  sistemas de identidade.
- **JWT sem estado:** não dá para encerrar uma sessão antes de vencer.
- **Firebase Auth ou Identity Platform:** mais um serviço e mais dependência de fornecedor para o
  que o OIDC resolve direto.
- **Provedor falso no produto (`AUTH_PROVIDER=mock`):** descartado; o falso existe só nos testes.

## Consequências

- O cliente OAuth vive no projeto `smart-soccer-hub` do GCP. Em modo de teste, só os usuários
  cadastrados lá entram (até 100).
- Cada ambiente precisa do próprio endereço de retorno cadastrado no cliente OAuth e do secret
  injetado (Secret Manager no deploy).
- Cada requisição autenticada faz uma consulta ao banco para validar a sessão.
