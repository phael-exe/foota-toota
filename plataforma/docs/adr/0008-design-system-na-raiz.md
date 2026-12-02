# ADR 0008: Design system na raiz, com o DESIGN.md como fonte da verdade

- **Status:** Aceito
- **Data:** 2026-10-18

## Contexto

O web usava o tema neutro que vem com o shadcn: cinzas, Geist, nenhuma identidade. A identidade da
plataforma foi desenhada fora do repositório, no Claude Design, a partir de uma referência do
Behance. Foram feitas três versões, cada uma com uma base genérica e uma adaptada ao produto, e a
escolhida foi a V2:

- design system: [Smart Soccer Hub V2](https://claude.ai/artifact/N16s3TQF5VETSYcAXixZx6);
- protótipo feito com ele: [Smart Soccer Hub · Protótipo](https://claude.ai/artifact/1RU8BSFx8s1uKTKouwQxyw);
- referência visual: [HR Employee Dashboard](https://www.behance.net/gallery/256947931/HR-Employee-Dashboard-SaaS-UIUX-Design).

Os links do Claude Design são privados. O design system precisa entrar no repositório de um jeito
que os agentes leiam antes de mexer na interface, que o código não possa divergir dos tokens sem
alguém perceber e que tenha componentes próprios, fiéis ao que foi desenhado.

## Decisão

- **O `DESIGN.md` na raiz é o contrato visual e a fonte da verdade dos tokens**, no formato aberto
  DESIGN.md (Google Labs): tokens no front matter, regras em prosa. O tema escuro é o principal; o
  claro leva o sufixo `-light`.
- **O resto do sistema mora em `design-system/`, na raiz**, como pacote do workspace
  (`@soccer-hub/design-system`): os tokens em CSS, a ponte com o Tailwind, a biblioteca de
  componentes, as regras de aderência, a marca, as ilustrações, a fonte e a referência vinda do
  Claude Design.
- **Os tokens em CSS são gerados do `DESIGN.md`** (`pnpm generate`), e o `pnpm lint` do pacote roda
  o linter oficial (`@google/design.md`) e falha se o CSS estiver fora de sincronia.
- **O web importa o pacote no `globals.css`** e os componentes pela raiz do pacote
  (`@soccer-hub/design-system`). A biblioteca é React + Tailwind, publicada como TypeScript dentro
  do monorepo, e substitui o shadcn: os componentes dele saem do web.
- **As escalas padrão do Tailwind são zeradas** (cor, tamanho de texto, raio, sombra, fonte), e o
  ESLint aponta valor solto e escala padrão no web e na biblioteca.
- **A fidelidade é medida:** a vitrine `/design-system` mostra cada componente nos dois temas, e um
  E2E compara os estilos calculados com a prévia de referência.
- **O escuro é o tema padrão** (`data-theme="dark"`), e o `dark:` do Tailwind segue o `data-theme`.
- **A referência do Claude Design entra como consulta** (`design-system/reference/`): prévias em
  HTML que abrem sem servidor, o guia de estilo e o guia de cada componente. O moodboard do Behance
  fica fora, por ser arte de terceiros.

## Alternativas consideradas

- **`packages/ui`:** o lugar comum de uma biblioteca num monorepo. O design system aqui é mais do
  que componentes (contrato, marca, referência) e é lido por agentes de qualquer pasta; na raiz, ao
  lado do `DESIGN.md`, ele fica onde se procura primeiro.
- **Dentro de `apps/web`:** prende a identidade a um app. Uma segunda interface (o painel do time
  de dados, por exemplo) teria de copiar.
- **Pasta solta, sem ser pacote:** o web importaria por caminho relativo (`../../design-system/...`)
  e o build e a imagem Docker não enxergariam a dependência.
- **O `tokens.json` do Claude Design como fonte da verdade:** é um formato da ferramenta; o
  DESIGN.md é aberto, tem linter e é o que os agentes leem.
- **Tokens em CSS escritos à mão, espelhando o DESIGN.md:** é o que um projeto anterior fez, com
  uma checagem de sincronia; gerar elimina a cópia e mantém a checagem.
- **Manter o shadcn e só repintar:** os componentes dele usam a escala padrão do Tailwind e outra
  semântica (`accent` é hover lá, limão aqui), e não têm o vocabulário do sistema (forma, predição,
  partida). Os primitivos do Radix continuam disponíveis se um componente precisar de acessibilidade
  pronta (diálogo, menu).
- **Usar o `bundle.js` da referência no web:** é React empacotado por uma ferramenta, sem tipos de
  verdade e com CSS próprio fora dos tokens; serve como especificação, não como código.

## Consequências

- Os agentes têm um lugar só para ler a identidade, e a regra está nos `CLAUDE.md` (do repositório
  original; esta cópia não os traz, e a regra fica no `DESIGN.md` e no lint de aderência).
- Mudar uma cor é mudar o `DESIGN.md` e rodar `pnpm generate`; esquecer o segundo passo quebra o
  lint e o CI.
- O pacote entra na imagem do web (`apps/web/Dockerfile`).
- O V2 não tinha cor de erro; o sistema ganhou uma, o `danger` (vermelho neon `#FF3B5C`), só para
  falha; na derrota, em grau menor (contorno e letra, sem fundo).
- Classe da escala padrão do Tailwind não gera CSS; o ESLint mostra o erro no editor.
- Componente novo custa um pouco mais: o arquivo, o teste, a amostra na vitrine e o caso de
  fidelidade. Em troca, "igual ao design system" é verificado em todo PR.
- A biblioteca começou pelos componentes das primeiras telas; os outros da referência entram
  quando uma tela precisar deles.
