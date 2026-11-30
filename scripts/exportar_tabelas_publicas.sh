#!/usr/bin/env bash
# Exporta as tabelas silver e gold que o time usa (modelo e front) para o bucket público, para o time
# puxar sem conta no GCP:
#
#   https://storage.googleapis.com/$GCS_BUCKET/silver/<tabela>.parquet   (e .csv)
#   https://storage.googleapis.com/$GCS_BUCKET/gold/<tabela>.parquet
#   https://storage.googleapis.com/$GCS_BUCKET/gold/predictions.parquet  (gold.predicoes_publicas)
#   https://storage.googleapis.com/$GCS_BUCKET/_manifest.json            (data, versão e linhas por arquivo)
#
# Gold sai só em Parquet: as colunas *_history_match_ids são ARRAY, que o CSV não suporta.
# Rode de novo sempre que silver/gold forem reconstruídas; os arquivos são sobrescritos.
set -euo pipefail

root="$(cd "$(dirname "$0")/.." && pwd)"

if [ -f "$root/.env" ]; then
    set -a
    # shellcheck disable=SC1091
    . "$root/.env"
    set +a
fi

: "${GCP_PROJECT_ID:?set GCP_PROJECT_ID in .env}"
: "${GCS_BUCKET:?set GCS_BUCKET in .env}"
BQ="${BQ_BIN:-bq}"
GCLOUD="${GCLOUD_BIN:-gcloud}"

silver=(teams matches matches_brasileirao matches_epl matches_serie_a
        standings match_stats match_goals match_odds
        match_tactics match_weather news_articles transfers player_valuations
        players player_match_stats player_season_stats)
# As fatias por liga são o que a API do modelo e o treino leem (modelo/api/config.py)
ligas=(brasileirao epl serie_a la_liga bundesliga ligue_1 eredivisie primeira_liga championship)
gold=()
for liga in "${ligas[@]}"; do
    gold+=("match_features_$liga" "match_training_$liga")
done
gold+=(team_summary team_season_stats player_season_stats league_catalog)

exported=()

# extract <dataset.tabela> <formato> <extensão> [caminho no bucket, sem extensão]
extract() {
    local table="$1" format="$2" ext="$3" path="${4:-${1%%.*}/${1#*.}}"
    local uri="gs://$GCS_BUCKET/$path.$ext"
    echo "=== $table -> $uri"
    "$BQ" --project_id="$GCP_PROJECT_ID" extract --destination_format="$format" \
        "$GCP_PROJECT_ID:$table" "$uri"
    exported+=("$table|$path.$ext")
}

for t in "${silver[@]}"; do
    extract "silver.$t" PARQUET parquet
    extract "silver.$t" CSV csv
done
for t in "${gold[@]}"; do
    extract "gold.$t" PARQUET parquet
done
# As predições (gold.predicoes_publicas: uma por jogo, no match_id da silver, que é o que a
# plataforma cruza, e com a prova de "antes do jogo").
# O bq extract não lê view: a consulta vai antes para uma tabela de passagem, que expira.
echo "=== gold.predicoes_publicas -> stream.predicoes_exportacao"
"$BQ" --project_id="$GCP_PROJECT_ID" query --use_legacy_sql=false --replace \
    --destination_table="$GCP_PROJECT_ID:stream.predicoes_exportacao" \
    "SELECT * FROM \`$GCP_PROJECT_ID.gold.predicoes_publicas\`" >/dev/null
"$BQ" --project_id="$GCP_PROJECT_ID" update --expiration=86400 \
    "$GCP_PROJECT_ID:stream.predicoes_exportacao" >/dev/null
extract stream.predicoes_exportacao PARQUET parquet gold/predictions

# Sem cache no CDN público, para uma reexportação aparecer na hora
echo "=== cache-control: no-cache"
"$GCLOUD" storage objects update "gs://$GCS_BUCKET/silver/**" "gs://$GCS_BUCKET/gold/**" \
    --cache-control=no-cache --project="$GCP_PROJECT_ID"
# O bq extract grava application/octet-stream; text/csv deixa o fetch() do front tratar como texto
"$GCLOUD" storage objects update "gs://$GCS_BUCKET/silver/*.csv" \
    --content-type=text/csv --project="$GCP_PROJECT_ID"

# Manifesto, por último: a plataforma sincroniza uma vez por dia e só baixa de novo quando a
# versão muda, então ele só aparece com todos os arquivos já no lugar
echo "=== _manifest.json"
counts="$("$BQ" --project_id="$GCP_PROJECT_ID" --format=json query --use_legacy_sql=false \
    "SELECT CONCAT(dataset_id, '.', table_id) AS t, row_count
     FROM \`$GCP_PROJECT_ID.silver.__TABLES__\`
     UNION ALL SELECT CONCAT(dataset_id, '.', table_id), row_count FROM \`$GCP_PROJECT_ID.gold.__TABLES__\`
     UNION ALL SELECT CONCAT(dataset_id, '.', table_id), row_count FROM \`$GCP_PROJECT_ID.stream.__TABLES__\`")"
manifest="$(mktemp)"
# COMMIT vem do deploy no Cloud Run Job, onde não há .git
commit="${COMMIT:-$(git -C "$root" rev-parse --short HEAD 2>/dev/null || echo unknown)}"
python3 - "$counts" "$commit" \
    "${exported[@]}" > "$manifest" <<'PY'
import json
import sys
from datetime import datetime, timezone

counts = {r["t"]: int(r["row_count"]) for r in json.loads(sys.argv[1])}
now = datetime.now(timezone.utc)
files = []
for item in sys.argv[3:]:
    table, path = item.split("|", 1)
    files.append({"path": path, "table": table, "rows": counts.get(table)})
print(json.dumps({
    "version": now.strftime("%Y%m%dT%H%M%SZ"),
    "exported_at": now.isoformat(timespec="seconds"),
    "commit": sys.argv[2],
    "files": files,
}, ensure_ascii=False, indent=2))
PY
"$GCLOUD" storage cp "$manifest" "gs://$GCS_BUCKET/_manifest.json" --project="$GCP_PROJECT_ID" \
    --content-type=application/json --cache-control=no-cache
rm -f "$manifest"
