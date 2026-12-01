# ADR 0007: A `main` como branch padrão do repositório

- **Status:** Aceito
- **Data:** 2026-10-16
- **Substitui em parte:** ADR 0005 (só o branch padrão)

## Contexto

O ADR 0005 tornou a `dev` o branch padrão, para que todo PR apontasse para ela sem precisar trocar o
destino. Mas o branch padrão também é o que aparece para quem abre o repositório, e quem chega (o
grupo, os professores) deve ver o que está em produção.

## Decisão

A `main` volta a ser o branch padrão. Os PRs do dia a dia continuam indo para a `dev`, com o destino
escolhido explicitamente.

## Alternativas consideradas

- **Manter a `dev` como padrão:** evita PR para a `main` por esquecimento, mas o check `Origem do PR`
  já barra esses PRs; a vantagem não compensa mostrar código ainda não publicado.

## Consequências

- Quem abre o repositório vê a versão em produção.
- Ao abrir um PR, o destino precisa ser a `dev` (`gh pr create --base dev`); se for a `main` por
  engano, o check `Origem do PR` falha.
