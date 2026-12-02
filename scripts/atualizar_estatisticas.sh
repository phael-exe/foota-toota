#!/usr/bin/env bash
# Atualiza estatísticas de times e jogadores no batch (Cloud Run Job foota-toota-stats-job):
#   1. baixa do bucket o acumulado incremental do Big Balls Data (se existir);
#   2. faz backup do bronze atual dessas fontes em gs://$GCS_BUCKET_BRONZE/backup/<timestamp>/bronze/;
#   3. executa scripts/fetch_stats.py (Big Balls Data incremental Top-5 + Football-Data.org
#      /teams e /scorers das 10 ligas + FPL temporada atual);
#   4. sobe os novos arquivos para gs://$GCS_BUCKET_BRONZE/bronze/;
#   5. reconstrói as tabelas bronze, silver e gold de estatísticas com as checagens;
#   6. reexporta o bucket público (_manifest.json por último).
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
BQ="${BQ_BIN:-bq}"
GCLOUD="${GCLOUD_BIN:-gcloud}"
read -r -a python <<< "${PYTHON_BIN:-uv run python}"

sources=(bbd_matches_recent bbd_player_match_stats fdorg_squads fdorg_scorers fpl_season_players)
stamp="$(date -u +%Y%m%dT%H%M%SZ)"

mkdir -p "$root/data/bronze/bbd_player_match_stats"
if "$GCLOUD" storage ls "gs://$GCS_BUCKET_BRONZE/bronze/bbd_player_match_stats/" \
    --project="$GCP_PROJECT_ID" >/dev/null 2>&1; then
    echo "=== baixando incremental atual de bbd_player_match_stats"
    "$GCLOUD" storage cp -r "gs://$GCS_BUCKET_BRONZE/bronze/bbd_player_match_stats" \
        "$root/data/bronze/" --project="$GCP_PROJECT_ID"
fi

echo "=== backup do bronze de estatísticas em gs://$GCS_BUCKET_BRONZE/backup/$stamp/"
for dir in "${sources[@]}"; do
    if ! "$GCLOUD" storage ls "gs://$GCS_BUCKET_BRONZE/bronze/$dir/" \
        --project="$GCP_PROJECT_ID" >/dev/null 2>&1; then
        continue
    fi
    "$GCLOUD" storage cp -r "gs://$GCS_BUCKET_BRONZE/bronze/$dir" \
        "gs://$GCS_BUCKET_BRONZE/backup/$stamp/bronze/" --project="$GCP_PROJECT_ID"
done

seen_file="$(mktemp)"
trap 'rm -f "$seen_file"' EXIT
"$BQ" --project_id="$GCP_PROJECT_ID" --format=csv query --use_legacy_sql=false -n=10000 \
    "SELECT DISTINCT match_id FROM \`$GCP_PROJECT_ID.bronze.stored_matches_stats_players\`" \
    2>/dev/null | tail -n +2 > "$seen_file" || true

echo "=== coleta"
cd "$root"
"${python[@]}" "$root/scripts/fetch_stats.py" \
    --seen-ids-file "$seen_file" \
    --max-bbd-stats "${MAX_BBD_STATS:-600}" \
    --data-dir "$root/data/bronze"

echo "=== upload para gs://$GCS_BUCKET_BRONZE/bronze/"
for dir in "${sources[@]}"; do
    "$GCLOUD" storage cp -r "$root/data/bronze/$dir" \
        "gs://$GCS_BUCKET_BRONZE/bronze/" --project="$GCP_PROJECT_ID"
done

echo "=== bronze -> silver -> gold (estatísticas)"
cd "$root/sql"
./run.sh \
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
    02_silver/03_create_table_players.sql \
    02_silver/09_create_table_position_map.sql \
    02_silver/10_create_table_player_match_stats.sql \
    02_silver/22_create_table_player_season_stats.sql \
    03_silver_checks/12_assert_s15_position_map_complete.sql \
    03_silver_checks/16_quarantine_s14_invalid_stats_json.sql \
    03_silver_checks/29_assert_s25_player_stats_valid.sql \
    04_gold/04_create_table_team_summary.sql \
    04_gold/08_create_table_team_season_stats.sql \
    04_gold/09_create_table_player_season_stats.sql \
    05_gold_checks/11_assert_g10_stats_tables_populated.sql

echo "=== exportação pública"
"$root/scripts/exportar_tabelas_publicas.sh"
