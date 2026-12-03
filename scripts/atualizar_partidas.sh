#!/usr/bin/env bash
# Atualiza as partidas recentes no batch: baixa de novo o Football-Data.org (partidas e
# classificação das 10 competições), os CSVs do Football-Data.co.uk (10 ligas europeias e o
# BRA.csv), sobe essas pastas para o bronze no bucket, reconstrói as tabelas bronze dessas fontes
# e silver -> gold com as regras de qualidade, e reexporta as tabelas públicas. Partidas e
# classificação saem da mesma coleta, então a plataforma não vê rodadas diferentes.
#
#   scripts/atualizar_partidas.sh              # repredição com a gold da véspera, depois os dados
#   scripts/atualizar_partidas.sh dados        # só os dados (o DAG batch_diario)
#   scripts/atualizar_partidas.sh repredizer   # só a repredição e a exportação das predições
#
# No Airflow, o batch_diario roda `dados` e, quando a API já releu a gold nova, `repredizer`: a
# predição sai com os resultados da noite, o Elo e as odds de hoje. O treino_semanal roda
# `repredizer` depois do retreino, para um campeão novo valer já nos próximos jogos. Sem
# argumento (o Cloud Scheduler de reserva, sem Airflow) a repredição vem antes da coleta, com a
# gold que a API já tem, e a exportação do fim leva as predições.
#
# Antes de sobrescrever o bronze, a versão anterior dessas pastas vai para
# gs://$GCS_BUCKET_BRONZE/backup/<timestamp>/bronze/. As demais fontes (Big Balls, Transfermarkt, FPL,
# notícias) não são coletadas aqui; as notícias que o job diário (foota-toota-news-job) deixou no
# bucket entram no bronze do BigQuery antes da silver, para a plataforma não parar nelas.
set -euo pipefail

root="$(cd "$(dirname "$0")/.." && pwd)"

# shellcheck source=scripts/ambiente.sh
. "$root/scripts/ambiente.sh"

: "${GCP_PROJECT_ID:?defina GCP_PROJECT_ID em config/gcp.env}"
: "${GCS_BUCKET:?defina GCS_BUCKET em config/gcp.env}"
# O bronze e os backups ficam no bucket privado; o público (GCS_BUCKET) só tem silver, gold e o
# manifesto, que scripts/exportar_tabelas_publicas.sh grava
: "${GCS_BUCKET_BRONZE:?defina GCS_BUCKET_BRONZE em config/gcp.env}"
export GCS_BUCKET_BRONZE
GCLOUD="${GCLOUD_BIN:-gcloud}"
# o Python da coleta: o do projeto (uv) na máquina, o da imagem no Cloud Run Job (PYTHON_BIN)
read -r -a python <<< "${PYTHON_BIN:-uv run python}"

modo="${1:-tudo}"
case "$modo" in
    tudo | dados | repredizer) ;;
    *)
        echo "uso: $0 [dados|repredizer]" >&2
        exit 2
        ;;
esac

if [ "$modo" = repredizer ]; then
    # As views de predição já existem (o modo dados as recria): basta gravar as predições novas
    # em stream.predicoes_lote e exportar gold/predictions.parquet com o manifesto
    echo "=== repredição dos próximos jogos"
    "${python[@]}" "$root/scripts/repredizer.py"
    echo "=== exportação das predições"
    "$root/scripts/exportar_tabelas_publicas.sh" --so-predicoes
    exit 0
fi

if [ "$modo" = tudo ]; then
    echo "=== repredição dos próximos jogos, com a gold da exportação anterior"
    # Antes da coleta: a API já carregou a gold da última exportação, com as odds que saíram desde
    # então, e a exportação do fim leva as predições novas (gold.predicoes lê
    # stream.predicoes_lote). Uma falha aqui não para a atualização dos dados, que a plataforma
    # precisa do mesmo jeito.
    if ! "${python[@]}" "$root/scripts/repredizer.py"; then
        echo "aviso: a repredição falhou; a atualização dos dados segue" >&2
    fi
fi

sources=(football_data_org football_data_org_standings football_data_uk football_data_uk_bra
         football_data_uk_fixtures football_data_uk_epl_historico)
stamp="$(date -u +%Y%m%dT%H%M%SZ)"

echo "=== backup do bronze atual em gs://$GCS_BUCKET_BRONZE/backup/$stamp/"
for dir in "${sources[@]}"; do
    # uma fonte nova ainda não tem pasta no bucket: não há o que guardar
    if ! "$GCLOUD" storage ls "gs://$GCS_BUCKET_BRONZE/bronze/$dir/" --project="$GCP_PROJECT_ID" \
        >/dev/null 2>&1; then
        continue
    fi
    "$GCLOUD" storage cp -r "gs://$GCS_BUCKET_BRONZE/bronze/$dir" "gs://$GCS_BUCKET_BRONZE/backup/$stamp/bronze/" \
        --project="$GCP_PROJECT_ID"
done

echo "=== coleta"
cd "$root"
"${python[@]}" - <<'EOF'
import sys
import time

sys.path.insert(0, "scripts")
import httpx

import fetch_bronze as fb
import fetch_transfers_and_fantasy as ftf
from comum import carregar_ambiente

env = carregar_ambiente()
state = fb.load_checkpoint()
with httpx.Client() as client:
    fb.fetch_football_data_uk(client, state)
    fb.fetch_football_data_uk_brazil(client, state)
    fb.fetch_football_data_uk_fixtures(client, state)
    fb.fetch_football_data_org(client, env.get("FOOTBALLDATA_API_KEY", ""), state)
fb.save_checkpoint(state)
# a API gratuita aceita 10 chamadas por minuto: zera a janela antes da classificação
time.sleep(61)
ftf.fetch_football_data_org_standings(env)
EOF

echo "=== upload para gs://$GCS_BUCKET_BRONZE/bronze/"
for dir in "${sources[@]}"; do
    "$GCLOUD" storage cp -r "data/bronze/$dir" "gs://$GCS_BUCKET_BRONZE/bronze/" --project="$GCP_PROJECT_ID"
done

echo "=== bronze (só as fontes coletadas) -> gold"
cd "$root/sql"
./run.sh \
    01_bronze/20_create_external_table_football_data_uk.sql \
    01_bronze/21_create_table_football_data_uk.sql \
    01_bronze/22_create_external_table_football_data_org.sql \
    01_bronze/23_create_table_football_data_org.sql \
    01_bronze/38_create_external_table_football_data_org_standings.sql \
    01_bronze/39_create_table_football_data_org_standings.sql \
    01_bronze/40_create_external_table_football_data_uk_bra.sql \
    01_bronze/41_create_table_football_data_uk_bra.sql \
    01_bronze/42_create_external_table_football_data_uk_fixtures.sql \
    01_bronze/43_create_table_football_data_uk_fixtures.sql \
    01_bronze/44_create_external_table_football_data_uk_epl_historico.sql \
    01_bronze/45_create_table_football_data_uk_epl_historico.sql \
    01_bronze/24_create_external_table_news_rss.sql \
    01_bronze/25_create_table_news_rss.sql \
    01_bronze/56_create_table_news_summaries.sql \
    01_bronze/46_create_external_table_bbd_matches_recent.sql \
    01_bronze/47_create_table_bbd_matches_recent.sql \
    01_bronze/48_create_external_table_bbd_player_match_stats.sql \
    01_bronze/49_create_table_bbd_player_match_stats.sql \
    01_bronze/50_create_external_table_fdorg_squads.sql \
    01_bronze/51_create_table_fdorg_squads.sql \
    01_bronze/52_create_external_table_fdorg_scorers.sql \
    01_bronze/53_create_table_fdorg_scorers.sql \
    01_bronze/54_create_external_table_fpl_season_players.sql \
    01_bronze/55_create_table_fpl_season_players.sql \
    02_silver 03_silver_checks 04_gold 05_gold_checks \
    10_stream/08_create_view_partidas_ids.sql \
    10_stream/09a_create_table_predicoes_lote.sql \
    10_stream/10_create_view_predicoes.sql \
    10_stream/11_create_view_predicoes_avaliadas.sql \
    10_stream/12_create_view_predicoes_publicas.sql \n    10_stream/13_create_view_partidas_ao_vivo.sql

echo "=== exportação pública"
"$root/scripts/exportar_tabelas_publicas.sh"
