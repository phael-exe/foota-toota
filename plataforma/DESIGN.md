---
version: alpha
name: "Smart Soccer Hub"
description: "Contrato visual do Smart Soccer Hub (design system V2 do Claude Design). Fonte da verdade dos tokens, espelhados em design-system/tokens/tokens.css."
colors:
  # Apelidos do formato DESIGN.md para os papéis de marca
  primary: "{colors.accent}"
  on-primary: "{colors.on-accent}"
  primary-light: "{colors.accent-light}"
  on-primary-light: "{colors.on-accent-light}"
  # Tema escuro (o principal); o claro leva o sufixo -light
  canvas: "#030303"
  canvas-light: "#f3f3ef"
  surface-sunken: "#111111"
  surface-sunken-light: "#e9e9e4"
  surface: "#141414"
  surface-light: "#ffffff"
  surface-2: "#1a1a1a"
  surface-2-light: "#e8e8e2"
  surface-raised: "#1f1f1f"
  surface-raised-light: "#ffffff"
  line: "#2b2b2b"
  line-light: "#e0e0da"
  line-strong: "#3b3b3b"
  line-strong-light: "#c9c9c2"
  ink: "#f4f4f4"
  ink-light: "#0b0b0a"
  ink-soft: "#c5c5c3"
  ink-soft-light: "#2e2e2c"
  ink-muted: "#9e9f9b"
  ink-muted-light: "#5b5b57"
  ink-faint: "#868682"
  ink-faint-light: "#64645f"
  accent: "#dfff03"
  accent-light: "#dfff03"
  # O primário no hover: o limão misturado a 12% de branco.
  accent-hover: "#e3ff21"
  accent-hover-light: "#e3ff21"
  accent-700: "#a7c701"
  accent-700-light: "#7a9400"
  accent-900: "#495702"
  accent-900-light: "#495702"
  accent-edge: "#030303"
  accent-edge-light: "#6f8700"
  accent-ink: "#dfff03"
  accent-ink-light: "#4b5a00"
  accent-wash: "#141704"
  accent-wash-light: "#f2f8d2"
  accent-soft: "#262c0b"
  accent-soft-light: "#e5f1a2"
  accent-line: "#3e4517"
  accent-line-light: "#bccf55"
  accent-line-strong: "#55620f"
  accent-line-strong-light: "#93a824"
  on-accent: "#030303"
  on-accent-light: "#030303"
  on-ink: "#030303"
  on-ink-light: "#ffffff"
  # A sigla do clube sobre a cor dele (TeamBadge): branco, ou preto quando a cor é clara.
  on-team: "#ffffff"
  on-team-light: "#ffffff"
  on-team-dark: "#030303"
  on-team-dark-light: "#030303"
  focus-ring: "{colors.accent-ink}"
  focus-ring-light: "{colors.accent-ink-light}"
  # Vermelho: cheio no erro; na derrota, só contorno e letra
  danger: "#ff3b5c"
  danger-light: "#ff3b5c"
  danger-ink: "#ff3b5c"
  danger-ink-light: "#c4001f"
  on-danger: "#030303"
  on-danger-light: "#030303"
  danger-wash: "#1f0508"
  danger-wash-light: "#fde7ea"
  danger-line: "#5c1420"
  danger-line-light: "#f3a6b2"
typography:
  display-xl:
    fontFamily: "Plus Jakarta Sans"
    fontSize: 88px
    fontWeight: 600
    lineHeight: 96px
    letterSpacing: -0.025em
  display:
    fontFamily: "Plus Jakarta Sans"
    fontSize: 56px
    fontWeight: 700
    lineHeight: 56px
    letterSpacing: -0.03em
  title-xl:
    fontFamily: "Plus Jakarta Sans"
    fontSize: 48px
    fontWeight: 600
    lineHeight: 50px
    letterSpacing: -0.05em
  title-lg:
    fontFamily: "Plus Jakarta Sans"
    fontSize: 32px
    fontWeight: 600
    lineHeight: 36px
    letterSpacing: -0.04em
  title:
    fontFamily: "Plus Jakarta Sans"
    fontSize: 22px
    fontWeight: 600
    lineHeight: 28px
    letterSpacing: -0.02em
  title-sm:
    fontFamily: "Plus Jakarta Sans"
    fontSize: 16px
    fontWeight: 500
    lineHeight: 22px
    letterSpacing: -0.01em
  eyebrow:
    fontFamily: "Plus Jakarta Sans"
    fontSize: 18px
    fontWeight: 600
    lineHeight: 24px
    letterSpacing: -0.01em
  kicker:
    fontFamily: "Plus Jakarta Sans"
    fontSize: 15px
    fontWeight: 700
    lineHeight: 20px
    letterSpacing: 0.14em
  label:
    fontFamily: "Plus Jakarta Sans"
    fontSize: 11px
    fontWeight: 600
    lineHeight: 14px
    letterSpacing: 0.1em
  tag:
    fontFamily: "Plus Jakarta Sans"
    fontSize: 11px
    fontWeight: 500
    lineHeight: 14px
    letterSpacing: 0.08em
  index:
    fontFamily: "Plus Jakarta Sans"
    fontSize: 12px
    fontWeight: 400
    lineHeight: 16px
    letterSpacing: 0.08em
  quote:
    fontFamily: "Plus Jakarta Sans"
    fontSize: 30px
    fontWeight: 400
    lineHeight: 44px
    letterSpacing: -0.01em
  statement:
    fontFamily: "Plus Jakarta Sans"
    fontSize: 22px
    fontWeight: 600
    lineHeight: 36px
    letterSpacing: 0.04em
  body-lg:
    fontFamily: "Plus Jakarta Sans"
    fontSize: 17px
    fontWeight: 400
    lineHeight: 28px
  body:
    fontFamily: "Plus Jakarta Sans"
    fontSize: 14px
    fontWeight: 400
    lineHeight: 22px
  body-sm:
    fontFamily: "Plus Jakarta Sans"
    fontSize: 13px
    fontWeight: 400
    lineHeight: 20px
  caption:
    fontFamily: "Plus Jakarta Sans"
    fontSize: 11px
    fontWeight: 400
    lineHeight: 16px
  button:
    fontFamily: "Plus Jakarta Sans"
    fontSize: 14px
    fontWeight: 600
    lineHeight: 18px
  button-sm:
    fontFamily: "Plus Jakarta Sans"
    fontSize: 12px
    fontWeight: 600
    lineHeight: 18px
  button-lg:
    fontFamily: "Plus Jakarta Sans"
    fontSize: 16px
    fontWeight: 600
    lineHeight: 18px
  micro:
    fontFamily: "Plus Jakarta Sans"
    fontSize: 10px
    fontWeight: 700
    lineHeight: 12px
  number-xl:
    fontFamily: "Plus Jakarta Sans"
    fontSize: 88px
    fontWeight: 600
    lineHeight: 88px
    letterSpacing: -0.04em
  number-lg:
    fontFamily: "Plus Jakarta Sans"
    fontSize: 56px
    fontWeight: 600
    lineHeight: 60px
    letterSpacing: -0.03em
  number:
    fontFamily: "Plus Jakarta Sans"
    fontSize: 32px
    fontWeight: 400
    lineHeight: 36px
    letterSpacing: -0.02em
  score:
    fontFamily: "Plus Jakarta Sans"
    fontSize: 40px
    fontWeight: 600
    lineHeight: 44px
    letterSpacing: -0.03em
rounded:
  xs: 4px
  sm: 8px
  md: 10px
  lg: 14px
  xl: 20px
  2xl: 28px
  pill: 999px
spacing:
  1: 4px
  2: 8px
  3: 12px
  4: 16px
  5: 20px
  6: 24px
  8: 32px
  10: 40px
  12: 48px
  16: 64px
  24: 96px
---

# Smart Soccer Hub: DESIGN.md

O contrato visual da plataforma e a **fonte da verdade dos tokens**. O tema principal é o escuro;
os tokens do claro levam o sufixo `-light`. `design-system/tokens/tokens.css` é gerado deste
arquivo (`pnpm --filter @soccer-hub/design-system generate`) e o lint falha se os dois divergirem.
O livro de marca completo, as prévias e a origem estão em `design-system/` (ver o `README.md` dela).

## Overview

Um sistema escuro e denso, feito para sessões longas com dados operacionais: preto quase puro, um único acento verde-limão, linhas finas no lugar de sombras e números grandes. Ele tem duas faces, como a referência: as **páginas de apresentação** (títulos enormes, números em limão, cards de pesquisa, linha do tempo em gantt) e as **telas de produto** (navegação lateral, KPIs, tabela, formulário em etapas). A camada de **Futebol** é a do produto: partidas, predições e times das ligas da plataforma.

- **Idioma:** português do Brasil. Frases curtas, voz ativa, sem ponto de exclamação e sem emoji.
- **Tratamento:** "você". Em dado de pessoa, o nome e o papel, nunca adjetivos.
- **Caixa:** caixa de frase em títulos, botões, abas e rótulos de seção ("Visão geral do projeto"). **Caixa alta** só em quatro lugares: o título de abertura (`display-xl`), o título de capítulo (`display`), o `kicker` e os rótulos `label` e `tag`. Os estilos `label`, `kicker` e `tag` já viram caixa alta pelo CSS: escreva o texto em caixa de frase.
- **Números:** vírgula decimal e ponto de milhar ("1,62", "4.939"); porcentagem sem espaço ("44%"); intervalo e placar com meia-risca e espaços ("2 – 1"); datas `dd/mm` ou `dd/mm/aaaa`. Índices com dois dígitos ("01", "02").
- **Mudanças de estado** se escrevem "Campo: de → para" ("Status: ativo → suspenso"), como no feed de atividade.
- **Rótulos de botão:** verbo primeiro ("Adicionar funcionário", "Ver partida"). O botão de chamada final leva seta.

## Colors

- **O escuro é o tema principal**, o da referência; o claro é derivado e mantém a mesma hierarquia.
- Fundo em `canvas`. Cards em `surface`; card em destaque e trilho (persona, barras de fase, trilhas do gantt) em `surface-2`; campos, selects e o que flutua em `surface-raised`; painel que segura um diagrama em `surface-sunken`.
- A estrutura é feita de **linhas de 1px** em `line` (bordas, divisores verticais, réguas de lista) e `line-strong` (contorno de tag, nó filho). Quase nada de sombra.
- Texto em `ink`; parágrafo de apoio longo em `ink-soft`; secundário em `ink-muted`; numeração e rótulos em caixa alta em `ink-faint`.
- **Um acento só.** `accent` (o limão `#DFFF03` da prancha) preenche: botão primário, blocos do gantt, pontos de lista, barras, o card de insight, o item ativo. Como texto e ícone, use `accent-ink` (no claro ele vira oliva escuro). Texto sobre o limão é sempre `on-accent` (preto fixo).
- **A escada do limão** substitui as cores de estado: `accent` (cheio), `accent-700` e `accent-900` (barras em ordem de valor), `accent-soft` (fundo do avatar), `accent-wash` (fundo de selo, chip e item ativo), `accent-line` e `accent-line-strong` (bordas e conectores oliva).
- Todo preenchimento limão leva o contorno `accent-edge`: no escuro é o fio preto entre blocos do gantt; no claro é a borda que o fundo branco não dá.
- **O status é a palavra num chip** (`StatusChip`): oliva para o normal, contorno para o pendente, limão cheio para o que acontece agora, cinza para o que saiu de cena. Não há verde de sucesso: o normal é o limão.
- **Um vermelho só: forte no erro, leve na derrota.** `danger` (o vermelho neon `#FF3B5C`, par do limão) marca falha: a API fora do ar, o login recusado, um dado que não carregou. Como texto e ícone, `danger-ink` (no claro, `#C4001F`); sobre o vermelho cheio, `on-danger` (preto fixo); fundo de aviso em `danger-wash` com borda `danger-line`. O erro leva sempre o fundo, o ícone e a frase. Fora do erro, o vermelho só aparece na derrota, e em grau menor: contorno e letra em `danger-ink`, sem fundo e sem ícone. Nunca em placar, time ou decoração.
- Foco: `focus-ring`, contorno de 2px com 2px de folga.
- Contraste: todo par de texto passa de 4.5:1 nos dois temas. O cinza de rótulo da referência (`#71716F`, 4,2:1) foi clareado para `ink-faint`. `accent-900` é só preenchimento: no escuro fica em 2,3:1, como na referência, e o valor sempre vai impresso ao lado. O `danger-ink` passa de 4,5:1 em todas as superfícies dos dois temas (o menor é 4,7:1, sobre `surface-raised` no escuro), e o vermelho difere do limão na luminância, não só no matiz.

## Typography

- **Plus Jakarta Sans**, variável (200 a 800), em tudo. A prancha mostra Light, Regular, Medium, SemiBold e Bold.
- Títulos: `display-xl` (abertura em caixa alta, gigante), `display` (capítulo em caixa alta bold), `title-xl` (título de seção em caixa de frase, **muito apertado**, em duas linhas), `title-lg`, `title` e `title-sm`.
- Rótulos: `eyebrow` (o rótulo limão antes do título de seção, em caixa de frase), `kicker` (caixa alta limão com tracking largo), `label` (caixa alta cinza de metadado), `tag` e `index` ("01").
- Texto: `quote` (citação grande), `statement` (afirmação com **tracking largo**), `body-lg`, `body`, `body-sm`, `caption`, `micro` (a letra da forma pequena) e os botões `button-sm`, `button` e `button-lg`.
- Números: `number-xl` e `number-lg` em limão nas páginas; `number` em `ink` regular nos KPIs; `score` no placar do card de partida.
- Números em tabela e comparação usam `font-variant-numeric: tabular-nums`.

## Layout

- Espaçamento de `space-1` (4px) a `space-24` (96px). Card de tela com `space-5`; card de página com `space-8` a `space-10`; entre o título de seção e o conteúdo, `space-12`; entre seções, `space-16`.
- Raios: `radius-sm` no botão de tela, `radius-md` em campo, selo e item de navegação, `radius-lg` em barra de fase, nó, KPI e bloco do gantt, `radius-xl` nas trilhas, `radius-2xl` nos cards de página, `radius-pill` em tags, chips, botão de chamada e avatar.
- Profundidade pela superfície e pela linha, não pela sombra. `shadow-float` só nas notas que flutuam sobre imagem.

- **Páginas de apresentação:** cada seção abre com `SectionHeader` (título à esquerda, parágrafo estreito à direita alinhado à base) e segue com um bloco: `StatBand`, `PrincipleList`, `ProblemGrid` com `Statement` e `InsightBars`, `PersonaCard` com `ListCard` e `InsightCard`, `HierarchyTree`, `FeatureCard` em fila, `ResultList` com `ReflectionCard`. Abre com `HeroTitle` e `MetaStrip`; fecha com `ClosingHero`.
- **Telas de produto:** `Sidebar` fixa à esquerda; `PageHeader` no topo; KPIs em fila de quatro; conteúdo em `surface` com `StatusPanel` numa coluna à direita; tabelas com `FilterBar` em cima; formulários com `StepTabs`, `Field` em duas colunas e `Notice` para a regra.
- Densidade alta nas telas, respiro largo nas páginas. Os dois convivem: não leve o respiro da página para a tabela.

## Shapes

- A ilustração do sistema são as **faixas curvas**: tubos escuros concêntricos que atravessam a cena, refeitos em vetor a partir da ideia do fundo de encerramento da referência (`assets/Illustrations/faixas-noite.svg` no escuro, `faixas-dia.svg` no claro). Vai atrás do `ClosingHero` e como imagem do `MediaStatement`.
- Foto de produto entra no `MediaStatement` sempre com o véu de `canvas`. As fotos de notebook, as pedras e o logotipo da referência são de terceiros e não entram no produto.

- Duas famílias na grade de 24px. O **traço** de 1.5px, pontas arredondadas, é o das telas (navegação, KPIs, selos). A **Baseline**, de formas cheias (nomes terminados em `Fill`), é a da prancha de iconografia e serve a peças de apresentação (`IconStrip`) e a ícones de ação muito pequenos.
- Ícone sozinho com sentido vai no **selo oliva** (`IconTile`), o detalhe que mais se repete na referência.
- Sem emoji e sem ícone colorido fora do limão.

## Components

- `ActivityFeed`: O feed de atividade: avatar de iniciais, "Nome — mudança: de → para" e o metadado, separados por réguas.
- `Avatar`: O avatar de iniciais: círculo oliva com degradê sutil e iniciais limão; na persona, o ponto de presença.
- `Button`: O botão em dois formatos, como na referência: **pílula** (`md`, `lg`) nas páginas e **retângulo de cantos 8px** (`sm`) dentro do produto.
- `Callout`: As notas que flutuam sobre uma imagem de produto: a pílula escura numerada e a **fita limão inclinada**.
- `Cell`: A célula de duas linhas da tabela: título e sublinha, com avatar opcional.
- `ChatComposer`: A moldura do campo do chat: a caixa `surface-raised` com a borda fina que acende em `accent-line-strong` no foco, o texto em `body` e o botão de enviar na ponta. Sem prévia na referência: o chat nasceu aqui, das peças e dos tokens que já existiam.
- `ChatMessage`: A mensagem do chat: a pergunta à direita, numa bolha `surface-raised` com a borda fina; a resposta à esquerda, com o **selo oliva** do assistente (`IconTile` com o `sparkle`) e o markdown no tipo do sistema (negrito em `ink`, link em `accent-ink`, tabela no padrão da tabela do produto). Sem prévia na referência.
- `ClosingHero`: O encerramento: as **faixas curvas** ao fundo, o rótulo limão, a palavra gigante em caixa alta, o botão-pílula com seta e o rodapé com régua.
- `ColorRing`: O anel da prancha de cores: uma rosca cheia com o furo da cor do fundo.
- `DataTable`: A tabela do produto: cabeçalho em caixa alta pequena, linhas separadas por réguas, células de duas linhas (`Cell`), **chips oliva** de status e o "Ver" no fim.
- `EntityHeader`: O cabeçalho de entidade: selo quadrado com a sigla, nome, sublinha, código e status em chips, e as ações à direita.
- `ExpectedGoals`: Os gols esperados na faixa de números: o λ de cada lado em limão e, na terceira célula **limão cheia**, o placar mais provável.
- `FactorList`: "Por que o modelo acha isso": os atributos pré-jogo lado a lado, mandante à esquerda e visitante à direita, entre réguas.
- `FeatureCard`: O card de decisão: número apagado no topo, selo oliva, muito respiro e, embaixo, título e descrição.
- `Field`: O campo do formulário: rótulo pequeno com **asterisco limão** quando é obrigatório, caixa escura de cantos 10px, dica embaixo.
- `FilterBar`: A barra de filtros sobre a tabela: busca larga e os seletores lado a lado.
- `FormGuide`: A forma nos últimos cinco jogos, do mais antigo ao mais recente.
- `GanttTimeline`: A linha do tempo em gantt: **trilhas verticais cinza** arredondadas, uma por período, e os blocos **limão** que pousam sobre elas e se encaixam em escada.
- `GoalTimeline`: A partida em duas trilhas, uma por time, como as trilhas do gantt deitadas: o gol é o **bloco limão** com o minuto, e o autor vem embaixo.
- `HeadToHead`: O confronto direto: a faixa de números com as vitórias de cada lado em limão e os empates em `ink`, e os últimos jogos em linhas entre réguas. Com `href` no jogo, o placar vira link.
- `HeroTitle`: A abertura: kicker limão em caixa alta, o título **gigante em caixa alta** em duas linhas, a descrição e a fila de tags.
- `HierarchyTree`: A árvore de arquitetura de informação: painel rebaixado, **nó raiz limão**, conectores oliva em ângulo reto, pais com borda oliva e filhos cinza empilhados.
- `HistoryList`: O histórico: o evento em limão, quem fez em cinza e a data à direita, entre réguas.
- `Icon`: Os ícones do sistema em duas famílias, as duas na grade de 24px: o **traço** de 1.5px das telas (navegação, KPIs, selos) e a **Baseline**, formas cheias da prancha de iconografia (os nomes terminados em `Fill`).
- `IconButton`: Botão quadrado só com ícone (o "sair" do rodapé da sidebar). Com `href`, vira link (o "entrar" da sidebar recolhida).
- `IconStrip`: A pílula escura da prancha de iconografia: uma fila de ícones Baseline sobre `surface-raised`, em raio cheio.
- `IconTile`: O selo de ícone oliva, o detalhe que mais se repete na referência: quadrado de cantos 10px em `accent-wash`, borda `accent-line` e ícone de traço em limão.
- `InfoList`: A lista de informação do detalhe: rótulo pequeno cinza e o valor embaixo, empilhados.
- `InsightBars`: As barras do insight de mercado: título com o **sublinhado limão curto**, barras grossas coladas com a **intensidade descendo** (limão, limão escuro, oliva) e o valor logo depois da ponta.
- `InsightCard`: O card **limão cheio**: rótulo preto em caixa alta e uma frase grande, apertada.
- `KpiCard`: O KPI do painel: rótulo pequeno, **selo oliva** no canto, o número em `number` regular e a sublinha.
- `ListCard`: O card de lista da pesquisa: borda fina, título limão em caixa alta com tracking, itens com **ponto limão** e uma régua embaixo de cada.
- `MatchCard`: O card de partida no vocabulário da referência: competição e rodada no rótulo apagado, o chip de status, os dois selos com o nome e a forma, o horário ou o placar no meio, e a predição compacta embaixo de uma régua. Com `href` no time, o nome vira link para a página dele.
- `MediaStatement`: O card de imagem com véu escuro e a manchete por cima: o "problema" contado em uma frase.
- `MetaStrip`: A faixa de metadados: colunas iguais separadas por **divisores verticais**, rótulo em caixa alta apagado e valor embaixo, fechada por uma régua.
- `MiniStat`: A estatística curta do detalhe: selo oliva, o número e o rótulo.
- `Notice`: A nota de regra dentro do formulário: borda e fundo oliva e o **anel limão**.
- `PageHeader`: O topo da tela: trilha com o caminho anterior em limão, a data com calendário à direita, o título com a contagem e as ações.
- `PersonaCard`: O card de persona: avatar grande com presença, tag, nome, papel, a citação com **fio limão** à esquerda e dois números embaixo de uma régua.
- `PhaseList`: As fases do projeto: cada uma é uma **barra escura** com "01 – Título" e, embaixo, a lista com marcadores.
- `PredictionBar`: A predição com as **três probabilidades sempre juntas**, nas barras do insight de mercado: mandante em limão, empate em cinza e visitante no limão escuro, com o valor depois da ponta.
- `PrincipleList`: Os princípios em lista: à esquerda o cabeçalho; à direita, linhas entre **réguas** com o número limão pequeno, título, descrição e a **seta** apagada na ponta.
- `ProblemGrid`: A grade de problemas 2×2, **sem bordas**: número apagado à esquerda e o selo oliva à direita na mesma linha, título e descrição.
- `ProcessSteps`: Os passos do processo: **ponto limão** cheio e a **linha pontilhada oliva** que leva ao próximo, título e descrição.
- `PullQuote`: A citação grande do estudo de caso: aspas limão, texto em `quote` à esquerda e dois parágrafos de apoio à direita.
- `ReflectionCard`: O card de reflexão: rótulo apagado, o texto principal grande, o **traço limão curto** como separador e uma nota menor.
- `ResultList`: A lista de resultados: linhas entre réguas com o **número gigante em limão** e a frase alinhada à base dele, numa segunda coluna.
- `ScoreMatrix`: A probabilidade de cada placar de 0 a 4: cada célula é uma **trilha** escura com a porcentagem no alto e uma barra oliva que sobe com a chance; o placar mais provável é o **bloco limão**, como no gantt.
- `SectionHeader`: O cabeçalho de seção: rótulo limão, título apertado em duas linhas à esquerda e, **alinhado à base do título**, um parágrafo estreito à direita.
- `Select`: O seletor fechado dos filtros e da paginação: fundo `surface-raised`, borda fina e o chevron.
- `Select`: O seletor dos filtros: fundo `surface-raised`, borda fina e o chevron. Por dentro é o `<select>` nativo, com o teclado, o leitor de tela e a lista do sistema no celular.
- `Sidebar`: A navegação lateral das telas: grupos com rótulo pequeno, itens com ícone de traço, o **item ativo em oliva com texto limão** e fio limão à esquerda, contagem em badge limão e o usuário no rodapé. Recolhida (`collapsed`), mostra só os ícones: o nome de cada item vai para o leitor de tela e para a dica do mouse. O `user.team` põe o selo do time do coração ao lado do nome.
- `StandingsTable`: A classificação na tabela do produto: posição (em selo oliva na zona de classificação), clube com o selo, J, V, E, D, SG, Pts e a forma. Com `href` na linha, o clube vira link.
- `StatBand`: A faixa de números: um contêiner de borda fina e cantos grandes, dividido por linhas verticais, com o **número gigante em limão**, o título e a sublinha.
- `Statement`: A afirmação com tracking largo que fecha a grade de problemas.
- `StatusChip`: O chip de status compacto: na referência, todo estado é oliva com texto limão ("Compact lime indicators").
- `StatusPanel`: O painel de status da coluna direita: **borda e fundo oliva** para o que pede atenção, título com contagem e linhas com ponto limão e o papel à direita.
- `StepTabs`: As abas numeradas do formulário em etapas: a atual tem o número num **círculo limão** e o **sublinhado limão**.
- `Tag`: A tag contornada em caixa alta das páginas ("UX RESEARCH", "PRIMARY PERSONA").
- `TeamBadge`: O selo do clube: o escudo dele, quando a fonte traz; senão, o quadrado de cantos 10px do selo de entidade, na cor principal do clube, com a sigla em branco, ou o escudo genérico (`shield`).
- `ToolActivity`: A consulta que o assistente faz aos dados, no `StatusChip`: contornado com o **ponto ao vivo** enquanto roda, neutro com o check quando termina, vermelho só quando a consulta falha. Sem prévia na referência.
- `Toggle`: O interruptor limão: o rótulo fica limão quando ligado.
- `TypeSpecimen`: O espécime da prancha de tipografia: rótulo limão, o nome da família em bold grande e cinco colunas de peso com o alfabeto.
- `VideoCard`: O vídeo que o assistente traz para a conversa: a miniatura com o botão de tocar em limão e, embaixo, o título, o canal e o link "Abrir no YouTube". O player do YouTube (no domínio sem cookies) só carrega quando a pessoa toca. Id fora do padrão do YouTube não renderiza. Sem prévia na referência: o chat nasceu aqui.
- `ConversationList`: As conversas antigas do chat: uma lista com o título, a data e o apagar de cada uma. A aberta fica em **oliva com o fio limão**, como o item ativo da `Sidebar`. Apagar uma é direto; apagar todas pede uma confirmação na própria lista. Sem prévia na referência: o chat nasceu aqui.

## Do's and Don'ts

- Transições curtas (150ms), sem quique. Só o ponto do chip "ao vivo" pulsa, e para com movimento reduzido.
- A faixa de notícias no pé das telas é o único texto que anda: rola devagar e em linha reta, para com o mouse e com o foco e, com movimento reduzido, vira uma lista parada.
- Hover: superfícies sobem para `surface-raised`; o primário clareia um pouco.
- Ativo e selecionado: `accent-wash` com borda `accent-line` e texto `accent-ink` (o item da sidebar, a linha destacada da tabela, a aba atual com o número no círculo limão).
- Desabilitado: opacidade reduzida e cursor bloqueado.

Só no sabor **Smart Soccer Hub V2**. O produto é uma plataforma pública de dados de futebol (Brasileirão, Premier League, La Liga e Escócia) com um assistente de IA que responde sobre partidas, times e predições.

- **Os dados:** cada liga traz blocos diferentes (gols, estatísticas do jogo, odds, escalação, clima, atributos pré-jogo), e todo bloco é opcional: sem o dado, ele não aparece, nunca vazio. O evento de partida é só o **gol**: não desenhe cartão nem substituição, que a fonte não traz (`GoalTimeline` só tem gols).
- **A predição mostra sempre mandante, empate e visitante** (`PredictionBar`), na ordem fixa. O empate nunca é o mais provável no modelo, mas fica entre 20% e 29%: escondê-lo engana.
- `ExpectedGoals` mostra o λ de cada lado e o placar mais provável; `ScoreMatrix`, a chance de cada placar de 0 a 4, com o mais provável no bloco limão; `FactorList` explica a predição com atributos pré-jogo; `HeadToHead` traz só jogos anteriores.
- Clubes aparecem com `TeamBadge`: o selo genérico na cor do clube, com a sigla em branco (`on-team`), ou em preto (`on-team-dark`) quando a cor do clube é clara demais para o branco passar de 4,5:1. A cor do clube é dado, não token: vem com o time; sem ela, o selo fica em `surface-raised` com a sigla em `ink`. Com o escudo do clube (`crest`, que vem com o time), a imagem ocupa o lugar do selo, no mesmo tamanho e sem distorcer; sem ele, fica o selo com a sigla.
- A camada de futebol fala a língua da referência: trilhas cinza com blocos limão (gantt, linha do tempo de gols, grade de placares), barras em intensidade descendente (predição), faixa de números (gols esperados, confronto) e a tabela do produto (classificação). Vitória é limão cheio; empate, cinza; derrota, contorno e letra em `danger-ink` (o vermelho sem fundo); a letra aparece sempre.

- O símbolo e o wordmark do Smart Soccer Hub estão no grupo **Logos**: o círculo central do campo sobre um quadrado dividido entre a tinta escura e o `accent`. É a marca do produto, desenhada para ele; nada vem da referência.
- O wordmark vai no topo da navegação; o símbolo sozinho, no ícone de app e no favicon. Respiro mínimo de um quarto da largura do símbolo. Sobre fundo escuro, use as versões `-inverse`.
