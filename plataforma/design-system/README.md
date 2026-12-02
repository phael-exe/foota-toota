# Design system

A identidade visual do Smart Soccer Hub: escura e densa, preto quase puro com um único acento
verde-limão, linhas finas no lugar de sombras, números grandes e Plus Jakarta Sans. O contrato e a
fonte da verdade dos tokens é o [`DESIGN.md`](../DESIGN.md) da raiz; esta pasta é o resto do
sistema. A decisão está no [ADR 0008](../docs/adr/0008-design-system-na-raiz.md).

## De onde veio

|                                |                                                                                                                                                           |
| ------------------------------ | --------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Design system no Claude Design | [Smart Soccer Hub V2](https://claude.ai/artifact/N16s3TQF5VETSYcAXixZx6) (escolhido entre três versões)                                                   |
| Protótipo feito com ele        | [Smart Soccer Hub · Protótipo](https://claude.ai/artifact/1RU8BSFx8s1uKTKouwQxyw)                                                                         |
| Referência visual              | [HR Employee Dashboard](https://www.behance.net/gallery/256947931/HR-Employee-Dashboard-SaaS-UIUX-Design) (Behance); o moodboard fica fora do repositório |

Os dois links do Claude Design são privados: abrem só para quem recebeu acesso.

## Mapa

```
src/
  index.ts           o ponto de entrada da biblioteca: tudo o que as telas importam
  components/        os componentes em React + Tailwind (Button, Alert, MatchCard...) e os testes
  lib/               cn (junta classes conhecendo os nomes do sistema), formato e escalas (gerado)
eslint/
  aderencia.mjs      as regras de aderência (valor solto, escala padrão do Tailwind, fronteira)
tokens/
  tokens.css         variáveis --ds-* dos temas escuro (padrão) e claro; gerado do DESIGN.md
  theme.css          ponte com o Tailwind v4, com as escalas padrão zeradas; gerado do DESIGN.md
scripts/
  gerar-tokens.mjs   gera os arquivos acima e o src/lib/escalas.ts; com --check, falha se divergirem
assets/
  logo/              símbolo, wordmark (claro e inverso) e ícone de app
  ilustracoes/       as faixas curvas de dia e de noite
fonts/               Plus Jakarta Sans, a mesma para o web (next/font/local) e para as prévias
reference/           o sistema como veio do Claude Design, só para consulta (ver o README dela)
```

## Como usar

- **Componentes:** `import { Button, MatchCard } from "@soccer-hub/design-system"`. Os que vieram da
  referência seguem a prévia de mesmo nome em `reference/previas/` e o guia em
  `reference/componentes/` no visual. **As props são as do pacote** (os tipos exportados por
  `src/index.ts`): o `reference/` documenta a API do protótipo do Claude Design, que às vezes é
  outra. Por exemplo, o guia do `StandingsTable` fala em `{p, w, d, l, gd, pts}`, e o pacote usa
  `played`, `won`, `drawn`, `lost`, `goalDiff` e `points`.
- **No web:** o `globals.css` importa `@soccer-hub/design-system/tokens.css` e `theme.css` e
  registra `src/` no `@source`. Os utilitários do sistema são `bg-canvas`, `bg-surface`,
  `text-ink-muted`, `border-line`, `bg-accent`, `text-accent-ink`, os estilos de texto
  (`text-display-xl`, `text-title`, `text-body-sm`...) e os raios (`rounded-md`, `rounded-pill`). As
  escalas padrão do Tailwind (`text-sm`, `bg-gray-100`, `shadow-md`) não existem. As regras estão no
  [`eslint/aderencia.mjs`](eslint/aderencia.mjs), que o `pnpm lint` aplica à biblioteca e ao web.
- **Mudar um token:** edite o `DESIGN.md`, rode `pnpm generate` e commite os três juntos. O
  `pnpm lint` passa o `DESIGN.md` no linter oficial (`@google/design.md`) e falha se os tokens
  estiverem fora de sincronia.
- **Ver o sistema:** a rota `/design-system` do web mostra a biblioteca nos dois temas; a referência
  abre direto em `reference/previas/index.html`, sem servidor.
- **Fidelidade:** o E2E `e2e/design-system.spec.ts` mede cada componente da vitrine (cor, fundo,
  borda, raio, fonte, espaçamento, tamanho) contra a prévia de referência, nos dois temas.

## O que vem depois

A biblioteca tem 34 componentes: 29 que vieram da referência e 5 próprios do chat.

- **Fundamentos e ações:** `Button`, `IconButton`, `Icon`, `IconTile`, `Tag`, `StatusChip`,
  `Avatar`, `Cell` e `Select`.
- **Produto:** `Sidebar`, `PageHeader`, `Alert`, `Notice`, `InfoList`, `KpiCard`, `MiniStat` e
  `DataTable`.
- **Apresentação:** `SectionHeader`, `StatBand`, `InsightCard` e `InsightBars`.
- **Futebol:** `TeamBadge`, `FormGuide`, `PredictionBar`, `MatchCard`, `StandingsTable`,
  `FactorList`, `HeadToHead` e `GoalTimeline`.
- **Chat (sem par na referência):** `ChatMessage`, `ChatComposer`, `ToolActivity`, `VideoCard` e
  `ConversationList`.

Os outros da referência entram quando uma tela precisar deles, cada um com a amostra na vitrine e o
caso no teste de fidelidade.
