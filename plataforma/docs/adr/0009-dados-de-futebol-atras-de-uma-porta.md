# ADR 0009: Dados de futebol atrás de uma porta, começando por uma amostra congelada

- **Status:** Proposto; substituído em parte por 0016 (as predições simuladas) e por 0017 (o ligas.toml como lista de ligas)
- **Data:** 2026-10-22

## Contexto

A plataforma mostra os dados que o time de dados publica num bucket público do GCS. São tabelas
Parquet com um `_manifest.json`, e a exportação é manual, a cada rodada. Os dados têm armadilhas:

- o id do time tem uma origem por liga;
- o `match_id` muda no fim do jogo;
- o placar do intervalo vem em dois formatos;
- a rodada vem em dois formatos;
- o gol traz o apelido do time;
- algumas listas de gols contradizem o placar.

Como a plataforma vai ler os dados de verdade (importar para o Postgres, ler o bucket direto ou
outro caminho) ainda não foi decidido. Mesmo assim, as telas e a API precisam começar agora, e a
troca futura não pode mexer nelas.

## Decisão

- **Uma amostra congelada da exportação real** fica em `apps/api/amostra/<versão>/`. Ela tem o
  **mesmo formato do bucket**: os mesmos caminhos, as mesmas colunas e um `_manifest.json` próprio.
  É gerada por `apps/api/scripts/gerar_amostra.py`, e um teste de cobertura garante que ela tem os
  casos que as telas precisam testar. As predições simuladas ficam à parte (`simulacao/`) e saem
  marcadas como simuladas.
- **A fonte é configurável** (`FUTEBOL_FONTE`): a pasta da amostra ou a URL do bucket. O mesmo
  código lê as duas (`futebol/fonte.py`).
- **Uma normalização só** (`futebol/normalizar.py`) transforma as linhas cruas no domínio
  (`packages/domain`, em português) e trata todas as armadilhas.
- **O repositório é uma interface** (`RepositorioFutebol`). As rotas só falam com ele. Hoje ele é
  cumprido por uma implementação em memória, carregada na subida. A **suíte de contrato**
  (`tests/futebol/test_contrato.py`) roda contra qualquer implementação. Uma implementação nova só
  substitui a atual se passar nos mesmos testes.
- **Os ids da plataforma não dependem da fonte:**
  - o time tem um slug do nome;
  - a partida tem a chave `liga/data/mandante-x-visitante`, que não muda quando o `match_id` muda.
    A data entra porque, na Escócia e na Bélgica, o mesmo confronto se repete na temporada.
- **O "agora" é injetado** (`FUTEBOL_AGORA`; com a amostra, a hora da exportação). Assim "jogos de
  hoje" e "a confirmar" ficam determinísticos.
- **O que o bucket não traz é configuração da plataforma**, em `futebol/ligas.toml`: o nome, o país,
  como escrever a temporada e as zonas.
- **Em produção, enquanto os dados de verdade não entram,** o site mostra a amostra, com um aviso.

## Alternativas consideradas

- **Decidir já como ler o bucket e só então construir:** atrasaria as telas por uma decisão que
  fica melhor com elas prontas, sabendo o que cada tela consulta.
- **Um mock escrito à mão:** teria o formato que a gente imagina, não o que o time de dados
  entrega. As armadilhas só apareceriam no dia da troca.
- **Ler o bucket direto a cada requisição:** deixaria a API dependente da rede e do bucket estar no
  ar, e cada tela pagaria a leitura dos Parquet.
- **Guardar o `match_id` da fonte como identificador:** ele muda no fim do jogo, e o link de uma
  partida quebraria.

## Consequências

- A troca pelos dados de verdade é outra implementação do repositório, que passa na suíte de
  contrato, e uma mudança de `FUTEBOL_FONTE`. A normalização é reaproveitada.
- A chave da partida muda se o jogo for remarcado para outro dia: o link antigo deixa de valer.
- A API carrega a amostra inteira na subida (1,2 MB em Parquet, cerca de 1 s).
- A amostra só muda quando alguém a gera de novo. Cada versão é uma pasta nova, e a API lê a mais
  recente.
- Os erros da fonte que a normalização esconde (uma lista de gols que contradiz o placar) vão para
  a lista de pedidos ao time de dados.
