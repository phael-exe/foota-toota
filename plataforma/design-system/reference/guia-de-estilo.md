# Guia de estilo do Smart Soccer Hub V2

Um sistema escuro e denso, feito para sessões longas com dados operacionais: preto quase puro, um único acento verde-limão, linhas finas no lugar de sombras e números grandes. Ele tem duas faces, como a referência: as **páginas de apresentação** (títulos enormes, números em limão, cards de pesquisa, linha do tempo em gantt) e as **telas de produto** (navegação lateral, KPIs, tabela, formulário em etapas). O sabor **Smart Soccer Hub V2** acrescenta a camada de **Futebol**.

## Conteúdo

- **Idioma:** português do Brasil. Frases curtas, voz ativa, sem ponto de exclamação e sem emoji.
- **Tratamento:** "você". Em dado de pessoa, o nome e o papel, nunca adjetivos.
- **Caixa:** caixa de frase em títulos, botões, abas e rótulos de seção ("Visão geral do projeto"). **Caixa alta** só em quatro lugares: o título de abertura (`display-xl`), o título de capítulo (`display`), o `kicker` e os rótulos `label` e `tag`. Os estilos `label`, `kicker` e `tag` já viram caixa alta pelo CSS: escreva o texto em caixa de frase.
- **Números:** vírgula decimal e ponto de milhar ("1,62", "4.939"); porcentagem sem espaço ("44%"); intervalo e placar com meia-risca e espaços ("2 – 1"); datas `dd/mm` ou `dd/mm/aaaa`. Índices com dois dígitos ("01", "02").
- **Mudanças de estado** se escrevem "Campo: de → para" ("Status: ativo → suspenso"), como no feed de atividade.
- **Rótulos de botão:** verbo primeiro ("Adicionar funcionário", "Ver partida"). O botão de chamada final leva seta.

## Cor

- **O escuro é o tema principal**, o da referência; o claro é derivado e mantém a mesma hierarquia.
- Fundo em `canvas`. Cards em `surface`; card em destaque e trilho (persona, barras de fase, trilhas do gantt) em `surface-2`; campos, selects e o que flutua em `surface-raised`; painel que segura um diagrama em `surface-sunken`.
- A estrutura é feita de **linhas de 1px** em `line` (bordas, divisores verticais, réguas de lista) e `line-strong` (contorno de tag, nó filho). Quase nada de sombra.
- Texto em `ink`; parágrafo de apoio longo em `ink-soft`; secundário em `ink-muted`; numeração e rótulos em caixa alta em `ink-faint`.
- **Um acento só.** `accent` (o limão `#DFFF03` da prancha) preenche: botão primário, blocos do gantt, pontos de lista, barras, o card de insight, o item ativo. Como texto e ícone, use `accent-ink` (no claro ele vira oliva escuro). Texto sobre o limão é sempre `on-accent` (preto fixo).
- **A escada do limão** substitui as cores de estado: `accent` (cheio), `accent-700` e `accent-900` (barras em ordem de valor), `accent-soft` (fundo do avatar), `accent-wash` (fundo de selo, chip e item ativo), `accent-line` e `accent-line-strong` (bordas e conectores oliva).
- Todo preenchimento limão leva o contorno `accent-edge`: no escuro é o fio preto entre blocos do gantt; no claro é a borda que o fundo branco não dá.
- **Não há verde de estado.** O status é a palavra num chip (`StatusChip`): oliva para o normal, contorno para o pendente, limão cheio para o que acontece agora, cinza para o que saiu de cena.
- **Um vermelho só: forte no erro, leve na derrota.** `danger` (o vermelho neon `#FF3B5C`) marca falha: API fora, login recusado, dado que não carregou. Texto e ícone em `danger-ink` (no claro, `#C4001F`); o aviso (`Alert`) e o chip de erro têm fundo `danger-wash` e borda `danger-line`. O erro leva fundo, ícone e frase; a derrota, só contorno e letra em `danger-ink`. Nunca em placar, time ou decoração.
- Foco: `focus-ring`, contorno de 2px com 2px de folga.
- Contraste: todo par de texto passa de 4.5:1 nos dois temas. `danger-ink` passa de 4.5:1 em todas as superfícies (o menor é 4,7:1, sobre `surface-raised` no escuro). O cinza de rótulo da referência (`#71716F`, 4,2:1) foi clareado para `ink-faint`. `accent-900` é só preenchimento: no escuro fica em 2,3:1, como na referência, e o valor sempre vai impresso ao lado.

## Tipografia

- **Plus Jakarta Sans**, variável (200 a 800), em tudo. A prancha mostra Light, Regular, Medium, SemiBold e Bold.
- Títulos: `display-xl` (abertura em caixa alta, gigante), `display` (capítulo em caixa alta bold), `title-xl` (título de seção em caixa de frase, **muito apertado**, em duas linhas), `title-lg`, `title` e `title-sm`.
- Rótulos: `eyebrow` (o rótulo limão antes do título de seção, em caixa de frase), `kicker` (caixa alta limão com tracking largo), `label` (caixa alta cinza de metadado), `tag` e `index` ("01").
- Texto: `quote` (citação grande), `statement` (afirmação com **tracking largo**), `body-lg`, `body`, `body-sm`, `caption` e `button`.
- Números: `number-xl` e `number-lg` em limão nas páginas; `number` em `ink` regular nos KPIs.
- Números em tabela e comparação usam `font-variant-numeric: tabular-nums`.

## Espaço, forma e profundidade

- Espaçamento de `space-1` (4px) a `space-24` (96px). Card de tela com `space-5`; card de página com `space-8` a `space-10`; entre o título de seção e o conteúdo, `space-12`; entre seções, `space-16`.
- Raios: `radius-sm` no botão de tela, `radius-md` em campo, selo e item de navegação, `radius-lg` em barra de fase, nó, KPI e bloco do gantt, `radius-xl` nas trilhas, `radius-2xl` nos cards de página, `radius-pill` em tags, chips, botão de chamada e avatar.
- Profundidade pela superfície e pela linha, não pela sombra. `shadow-float` só nas notas que flutuam sobre imagem.

## Layout

- **Páginas de apresentação:** cada seção abre com `SectionHeader` (título à esquerda, parágrafo estreito à direita alinhado à base) e segue com um bloco: `StatBand`, `PrincipleList`, `ProblemGrid` com `Statement` e `InsightBars`, `PersonaCard` com `ListCard` e `InsightCard`, `HierarchyTree`, `FeatureCard` em fila, `ResultList` com `ReflectionCard`. Abre com `HeroTitle` e `MetaStrip`; fecha com `ClosingHero`.
- **Telas de produto:** `Sidebar` fixa à esquerda; `PageHeader` no topo; KPIs em fila de quatro; conteúdo em `surface` com `StatusPanel` numa coluna à direita; tabelas com `FilterBar` em cima; formulários com `StepTabs`, `Field` em duas colunas e `Notice` para a regra.
- Densidade alta nas telas, respiro largo nas páginas. Os dois convivem: não leve o respiro da página para a tabela.

## Imagem e ilustração

- A ilustração do sistema são as **faixas curvas**: tubos escuros concêntricos que atravessam a cena, refeitos em vetor a partir da ideia do fundo de encerramento da referência (`assets/Illustrations/faixas-noite.svg` no escuro, `faixas-dia.svg` no claro). Vai atrás do `ClosingHero` e como imagem do `MediaStatement`.
- Foto de produto entra no `MediaStatement` sempre com o véu de `canvas`. As fotos de notebook, as pedras e o logotipo da referência são de terceiros e não entram no produto.

## Iconografia

- Duas famílias na grade de 24px. O **traço** de 1.5px, pontas arredondadas, é o das telas (navegação, KPIs, selos). A **Baseline**, de formas cheias (nomes terminados em `Fill`), é a da prancha de iconografia e serve a peças de apresentação (`IconStrip`) e a ícones de ação muito pequenos.
- Ícone sozinho com sentido vai no **selo oliva** (`IconTile`), o detalhe que mais se repete na referência.
- Sem emoji e sem ícone colorido fora do limão.

## Movimento e estados

- Transições curtas (150ms), sem quique. Só o ponto do chip "ao vivo" pulsa, e para com movimento reduzido.
- Hover: superfícies sobem para `surface-raised`; o primário clareia um pouco.
- Ativo e selecionado: `accent-wash` com borda `accent-line` e texto `accent-ink` (o item da sidebar, a linha destacada da tabela, a aba atual com o número no círculo limão).
- Desabilitado: opacidade reduzida e cursor bloqueado.

## Futebol

Só no sabor **Smart Soccer Hub V2**. O produto é uma plataforma pública de dados de futebol (Brasileirão, Premier League, La Liga e Escócia) com um assistente de IA que responde sobre partidas, times e predições.

- **Os dados:** cada liga traz blocos diferentes (gols, estatísticas do jogo, odds, escalação, clima, atributos pré-jogo), e todo bloco é opcional: sem o dado, ele não aparece, nunca vazio. O evento de partida é só o **gol**: não desenhe cartão nem substituição, que a fonte não traz (`GoalTimeline` só tem gols).
- **A predição mostra sempre mandante, empate e visitante** (`PredictionBar`), na ordem fixa. O empate nunca é o mais provável no modelo, mas fica entre 20% e 29%: escondê-lo engana.
- `ExpectedGoals` mostra o λ de cada lado e o placar mais provável; `ScoreMatrix`, a chance de cada placar de 0 a 4, com o mais provável no bloco limão; `FactorList` explica a predição com atributos pré-jogo; `HeadToHead` traz só jogos anteriores.
- Clubes aparecem com `TeamBadge`: o escudo do clube, quando a fonte traz; senão, o selo genérico na cor do clube, com a sigla em branco.
- A camada de futebol fala a língua da referência: trilhas cinza com blocos limão (gantt, linha do tempo de gols, grade de placares), barras em intensidade descendente (predição), faixa de números (gols esperados, confronto) e a tabela do produto (classificação). Vitória é limão cheio; empate, cinza; derrota, contorno e letra em `danger-ink`; a letra aparece sempre.

## Marca

- O símbolo e o wordmark do Smart Soccer Hub estão no grupo **Logos**: o círculo central do campo sobre um quadrado dividido entre a tinta escura e o `accent`. É a marca do produto, desenhada para ele; nada vem da referência.
- O wordmark vai no topo da navegação; o símbolo sozinho, no ícone de app e no favicon. Respiro mínimo de um quarto da largura do símbolo. Sobre fundo escuro, use as versões `-inverse`.
