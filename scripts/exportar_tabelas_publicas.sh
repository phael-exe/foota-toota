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
#
#   scripts/exportar_tabelas_publicas.sh                 # tudo
#   scripts/exportar_tabelas_publicas.sh --so-predicoes  # só gold/predictions.parquet
#
# Com --so-predicoes (a repredição depois do batch ou do retreino), o manifesto novo é o atual com
# a entrada das predições trocada: a plataforma continua achando todos os arquivos nele.
set -euo pipefail

so_predicoes=false
case "${1:-}" in
    "") ;;
    --so-predicoes) so_predicoes=true ;;
    *)
        echo "uso: $0 [--so-predicoes]" >&2
        exit 2
        ;;
esac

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
        players player_match_stats player_season_stats team_map)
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

if ! $so_predicoes; then
    for t in "${silver[@]}"; do
        extract "silver.$t" PARQUET parquet
        extract "silver.$t" CSV csv
    done
    for t in "${gold[@]}"; do
        extract "gold.$t" PARQUET parquet
    done
fi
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
if $so_predicoes; then
    "$GCLOUD" storage objects update "gs://$GCS_BUCKET/gold/predictions.parquet" \
        --cache-control=no-cache --project="$GCP_PROJECT_ID"
else
    "$GCLOUD" storage objects update "gs://$GCS_BUCKET/silver/**" "gs://$GCS_BUCKET/gold/**" \
        --cache-control=no-cache --project="$GCP_PROJECT_ID"
    # O bq extract grava application/octet-stream; text/csv deixa o fetch() do front tratar como
    # texto
    "$GCLOUD" storage objects update "gs://$GCS_BUCKET/silver/*.csv" \
        --content-type=text/csv --project="$GCP_PROJECT_ID"
fi

# Manifesto, por último: a plataforma sincroniza uma vez por dia e só baixa de novo quando a
# versão muda, então ele só aparece com todos os arquivos já no lugar
echo "=== _manifest.json"
counts="$("$BQ" --project_id="$GCP_PROJECT_ID" --format=json query --use_legacy_sql=false \
    "SELECT CONCAT(dataset_id, '.', table_id) AS t, row_count
     FROM \`$GCP_PROJECT_ID.silver.__TABLES__\`
     UNION ALL SELECT CONCAT(dataset_id, '.', table_id), row_count FROM \`$GCP_PROJECT_ID.gold.__TABLES__\`
     UNION ALL SELECT CONCAT(dataset_id, '.', table_id), row_count FROM \`$GCP_PROJECT_ID.stream.__TABLES__\`")"
manifest="$(mktemp)"
anterior="$(mktemp)"
# Só as predições: as outras entradas vêm do manifesto atual, que tem de existir
if $so_predicoes; then
    "$GCLOUD" storage cat "gs://$GCS_BUCKET/_manifest.json" --project="$GCP_PROJECT_ID" \
        > "$anterior"
fi
# COMMIT vem do deploy no Cloud Run Job, onde não há .git
commit="${COMMIT:-$(git -C "$root" rev-parse --short HEAD 2>/dev/null || echo unknown)}"
python3 - "$counts" "$commit" "$anterior" \
    "${exported[@]}" > "$manifest" <<'PY'
import json
import sys
from datetime import datetime, timezone

counts = {r["t"]: int(r["row_count"]) for r in json.loads(sys.argv[1])}
now = datetime.now(timezone.utc)
files = []
for item in sys.argv[4:]:
    table, path = item.split("|", 1)
    files.append({"path": path, "table": table, "rows": counts.get(table)})
# O manifesto atual (só com --so-predicoes): as entradas não reexportadas seguem nele, com as
# linhas de hoje
with open(sys.argv[3], encoding="utf-8") as f:
    texto = f.read().strip()
if texto:
    novos = {f["path"] for f in files}
    files = [
        {**f, "rows": counts.get(f["table"], f.get("rows"))}
        for f in json.loads(texto)["files"]
        if f["path"] not in novos
    ] + files
print(json.dumps({
    "version": now.strftime("%Y%m%dT%H%M%SZ"),
    "exported_at": now.isoformat(timespec="seconds"),
    "commit": sys.argv[2],
    "files": files,
}, ensure_ascii=False, indent=2))
PY
"$GCLOUD" storage cp "$manifest" "gs://$GCS_BUCKET/_manifest.json" --project="$GCP_PROJECT_ID" \
    --content-type=application/json --cache-control=no-cache
rm -f "$manifest" "$anterior"
