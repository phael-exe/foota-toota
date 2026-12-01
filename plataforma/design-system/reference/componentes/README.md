# Componentes do Smart Soccer Hub V2

Cada um tem a prévia em `../previas/<Nome>.html` e as props em `../previas/_lib/index.d.ts`. O código do pacote é referência de comportamento: no projeto, os componentes são reescritos no padrão dele.

| Componente | Resumo |
| --- | --- |
| [ActivityFeed](ActivityFeed.md) | O feed de atividade: avatar de iniciais, "Nome — mudança: de → para" e o metadado, separados por réguas. |
| [Avatar](Avatar.md) | O avatar de iniciais: círculo oliva com degradê sutil e iniciais limão; na persona, o ponto de presença. |
| [Button](Button.md) | O botão em dois formatos, como na referência: **pílula** (`md`, `lg`) nas páginas e **retângulo de cantos 8px** (`sm`) dentro do produto. |
| [Callout](Callout.md) | As notas que flutuam sobre uma imagem de produto: a pílula escura numerada e a **fita limão inclinada**. |
| [Cell](Cell.md) | A célula de duas linhas da tabela: título e sublinha, com avatar opcional. |
| [ClosingHero](ClosingHero.md) | O encerramento: as **faixas curvas** ao fundo, o rótulo limão, a palavra gigante em caixa alta, o botão-pílula com seta e o rodapé com régua. |
| [ColorRing](ColorRing.md) | O anel da prancha de cores: uma rosca cheia com o furo da cor do fundo. |
| [DataTable](DataTable.md) | A tabela do produto: cabeçalho em caixa alta pequena, linhas separadas por réguas, células de duas linhas (`Cell`), **chips oliva** de status e o "Ver" no fim. |
| [EntityHeader](EntityHeader.md) | O cabeçalho de entidade: selo quadrado com a sigla, nome, sublinha, código e status em chips, e as ações à direita. |
| [ExpectedGoals](ExpectedGoals.md) | Os gols esperados na faixa de números: o λ de cada lado em limão e, na terceira célula **limão cheia**, o placar mais provável. |
| [FactorList](FactorList.md) | "Por que o modelo acha isso": os atributos pré-jogo lado a lado, mandante à esquerda e visitante à direita, entre réguas. |
| [FeatureCard](FeatureCard.md) | O card de decisão: número apagado no topo, selo oliva, muito respiro e, embaixo, título e descrição. |
| [Field](Field.md) | O campo do formulário: rótulo pequeno com **asterisco limão** quando é obrigatório, caixa escura de cantos 10px, dica embaixo. |
| [FilterBar](FilterBar.md) | A barra de filtros sobre a tabela: busca larga e os seletores lado a lado. |
| [FormGuide](FormGuide.md) | A forma nos últimos cinco jogos, do mais antigo ao mais recente. |
| [GanttTimeline](GanttTimeline.md) | A linha do tempo em gantt: **trilhas verticais cinza** arredondadas, uma por período, e os blocos **limão** que pousam sobre elas e se encaixam em escada. |
| [GoalTimeline](GoalTimeline.md) | A partida em duas trilhas, uma por time, como as trilhas do gantt deitadas: o gol é o **bloco limão** com o minuto, e o autor vem embaixo. |
| [HeadToHead](HeadToHead.md) | O confronto direto: a faixa de números com as vitórias de cada lado em limão e os empates em `ink`, e os últimos jogos em linhas entre réguas. |
| [HeroTitle](HeroTitle.md) | A abertura: kicker limão em caixa alta, o título **gigante em caixa alta** em duas linhas, a descrição e a fila de tags. |
| [HierarchyTree](HierarchyTree.md) | A árvore de arquitetura de informação: painel rebaixado, **nó raiz limão**, conectores oliva em ângulo reto, pais com borda oliva e filhos cinza empilhados. |
| [HistoryList](HistoryList.md) | O histórico: o evento em limão, quem fez em cinza e a data à direita, entre réguas. |
| [Icon](Icon.md) | Os ícones do sistema em duas famílias, as duas na grade de 24px: o **traço** de 1.5px das telas (navegação, KPIs, selos) e a **Baseline**, formas cheias da prancha de iconografia (os nomes terminados em `Fill`). |
| [IconButton](IconButton.md) | Botão quadrado só com ícone (o "sair" do rodapé da sidebar). |
| [IconStrip](IconStrip.md) | A pílula escura da prancha de iconografia: uma fila de ícones Baseline sobre `surface-raised`, em raio cheio. |
| [IconTile](IconTile.md) | O selo de ícone oliva, o detalhe que mais se repete na referência: quadrado de cantos 10px em `accent-wash`, borda `accent-line` e ícone de traço em limão. |
| [InfoList](InfoList.md) | A lista de informação do detalhe: rótulo pequeno cinza e o valor embaixo, empilhados. |
| [InsightBars](InsightBars.md) | As barras do insight de mercado: título com o **sublinhado limão curto**, barras grossas coladas com a **intensidade descendo** (limão, limão escuro, oliva) e o valor logo depois da ponta. |
| [InsightCard](InsightCard.md) | O card **limão cheio**: rótulo preto em caixa alta e uma frase grande, apertada. |
| [KpiCard](KpiCard.md) | O KPI do painel: rótulo pequeno, **selo oliva** no canto, o número em `number` regular e a sublinha. |
| [ListCard](ListCard.md) | O card de lista da pesquisa: borda fina, título limão em caixa alta com tracking, itens com **ponto limão** e uma régua embaixo de cada. |
| [MatchCard](MatchCard.md) | O card de partida no vocabulário da referência: competição e rodada no rótulo apagado, o chip de status, os dois selos com o nome e a forma, o horário ou o placar no meio, e a predição compacta embaixo de uma régua. |
| [MediaStatement](MediaStatement.md) | O card de imagem com véu escuro e a manchete por cima: o "problema" contado em uma frase. |
| [MetaStrip](MetaStrip.md) | A faixa de metadados: colunas iguais separadas por **divisores verticais**, rótulo em caixa alta apagado e valor embaixo, fechada por uma régua. |
| [MiniStat](MiniStat.md) | A estatística curta do detalhe: selo oliva, o número e o rótulo. |
| [Alert](Alert.md) | O aviso de erro: fundo `danger-wash`, borda `danger-line`, o ícone `alert` e o título em `danger-ink`. |
| [Notice](Notice.md) | A nota de regra dentro do formulário: borda e fundo oliva e o **anel limão**. |
| [PageHeader](PageHeader.md) | O topo da tela: trilha com o caminho anterior em limão, a data com calendário à direita, o título com a contagem e as ações. |
| [PersonaCard](PersonaCard.md) | O card de persona: avatar grande com presença, tag, nome, papel, a citação com **fio limão** à esquerda e dois números embaixo de uma régua. |
| [PhaseList](PhaseList.md) | As fases do projeto: cada uma é uma **barra escura** com "01 – Título" e, embaixo, a lista com marcadores. |
| [PredictionBar](PredictionBar.md) | A predição com as **três probabilidades sempre juntas**, nas barras do insight de mercado: mandante em limão, empate em cinza e visitante no limão escuro, com o valor depois da ponta. |
| [PrincipleList](PrincipleList.md) | Os princípios em lista: à esquerda o cabeçalho; à direita, linhas entre **réguas** com o número limão pequeno, título, descrição e a **seta** apagada na ponta. |
| [ProblemGrid](ProblemGrid.md) | A grade de problemas 2×2, **sem bordas**: número apagado à esquerda e o selo oliva à direita na mesma linha, título e descrição. |
| [ProcessSteps](ProcessSteps.md) | Os passos do processo: **ponto limão** cheio e a **linha pontilhada oliva** que leva ao próximo, título e descrição. |
| [PullQuote](PullQuote.md) | A citação grande do estudo de caso: aspas limão, texto em `quote` à esquerda e dois parágrafos de apoio à direita. |
| [ReflectionCard](ReflectionCard.md) | O card de reflexão: rótulo apagado, o texto principal grande, o **traço limão curto** como separador e uma nota menor. |
| [ResultList](ResultList.md) | A lista de resultados: linhas entre réguas com o **número gigante em limão** e a frase alinhada à base dele, numa segunda coluna. |
| [ScoreMatrix](ScoreMatrix.md) | A probabilidade de cada placar de 0 a 4: cada célula é uma **trilha** escura com a porcentagem no alto e uma barra oliva que sobe com a chance; o placar mais provável é o **bloco limão**, como no gantt. |
| [SectionHeader](SectionHeader.md) | O cabeçalho de seção: rótulo limão, título apertado em duas linhas à esquerda e, **alinhado à base do título**, um parágrafo estreito à direita. |
| [Select](Select.md) | O seletor fechado dos filtros e da paginação: fundo `surface-raised`, borda fina e o chevron. |
| [Sidebar](Sidebar.md) | A navegação lateral das telas: grupos com rótulo pequeno, itens com ícone de traço, o **item ativo em oliva com texto limão** e fio limão à esquerda, contagem em badge limão e o usuário no rodapé. |
| [StandingsTable](StandingsTable.md) | A classificação na tabela do produto: posição (em selo oliva na zona de classificação), clube com o selo, J, V, E, D, SG, Pts e a forma. |
| [StatBand](StatBand.md) | A faixa de números: um contêiner de borda fina e cantos grandes, dividido por linhas verticais, com o **número gigante em limão**, o título e a sublinha. |
| [Statement](Statement.md) | A afirmação com tracking largo que fecha a grade de problemas. |
| [StatusChip](StatusChip.md) | O chip de status compacto: na referência, todo estado é oliva com texto limão ("Compact lime indicators"). |
| [StatusPanel](StatusPanel.md) | O painel de status da coluna direita: **borda e fundo oliva** para o que pede atenção, título com contagem e linhas com ponto limão e o papel à direita. |
| [StepTabs](StepTabs.md) | As abas numeradas do formulário em etapas: a atual tem o número num **círculo limão** e o **sublinhado limão**. |
| [Tag](Tag.md) | A tag contornada em caixa alta das páginas ("UX RESEARCH", "PRIMARY PERSONA"). |
| [TeamBadge](TeamBadge.md) | O selo genérico do clube: o quadrado de cantos 10px do selo de entidade, na cor principal do clube, com a sigla em branco; ou o escudo genérico (`shield`). |
| [Toggle](Toggle.md) | O interruptor limão: o rótulo fica limão quando ligado. |
| [TypeSpecimen](TypeSpecimen.md) | O espécime da prancha de tipografia: rótulo limão, o nome da família em bold grande e cinco colunas de peso com o alfabeto. |
