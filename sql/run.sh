#!/usr/bin/env bash
# Roda scripts SQL no BigQuery, um comando por arquivo, na ordem dada.
#
#   ./run.sh 00_setup 01_bronze          # pastas inteiras, arquivos em ordem de nome
#   ./run.sh 02_silver/04_create_table_matches.sql
#   ./run.sh [0-9]*                      # o pipeline inteiro (00 a 09)
#
# Antes da primeira vez, ./ingest.sh põe no bucket privado os CSVs que o 01_bronze lê.
# Cada script é um modelo: PROJECT vira o GCP_PROJECT_ID e BUCKET, o GCS_BUCKET_BRONZE (o bucket
# privado do bronze; só o 01_bronze usa BUCKET). A saída vai também para out/<pasta>__<script>.txt.
# Qualquer falha para a execução: um ASSERT que falha detém o pipeline, em vez de deixar a camada
# seguinte crescer sobre dados ruins.
set -euo pipefail

here="$(cd "$(dirname "$0")" && pwd)"
root="$(dirname "$here")"

# shellcheck source=scripts/ambiente.sh
. "$root/scripts/ambiente.sh"

: "${GCP_PROJECT_ID:?defina GCP_PROJECT_ID em config/gcp.env}"
: "${GCS_BUCKET_BRONZE:?defina GCS_BUCKET_BRONZE em config/gcp.env}"
BQ="${BQ_BIN:-bq}"
if [[ "$BQ" == /* ]]; then
    PATH="$(dirname "$BQ"):$PATH"
    export PATH
fi

if [ "$#" -eq 0 ]; then
    echo "uso: $0 <script.sql|pasta> ..." >&2
    exit 2
fi

# Cada pasta vira os .sql dela, em ordem de nome byte a byte (LC_ALL=C: outros locales ignoram o
# sublinhado, e o 03a_ rodaria antes do 03_)
scripts=()
for arg in "$@"; do
    if [ -d "$arg" ]; then
        while IFS= read -r file; do
            scripts+=("$file")
        done < <(find "$arg" -maxdepth 1 -name '*.sql' | LC_ALL=C sort)
    else
        scripts+=("$arg")
    fi
done

mkdir -p "$here/out"

for file in "${scripts[@]}"; do
    name="${file#"$here/"}"
    name="${name%.sql}"
    name="${name//\//__}"
    echo "=== $name"
    sed -e "s/\bPROJECT\b/${GCP_PROJECT_ID}/g" \
        -e "s/\bBUCKET\b/${GCS_BUCKET_BRONZE}/g" "$file" \
      | "$BQ" query \
            --use_legacy_sql=false \
            --nouse_cache \
            --format=pretty \
            --project_id="$GCP_PROJECT_ID" 2>&1 \
      | tee "$here/out/$name.txt"
done
