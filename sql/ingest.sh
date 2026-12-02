#!/usr/bin/env bash
# Ingestão: copia os CSVs capturados da API Big Balls Data para o bucket privado que a camada bronze
# lê (cada 01_bronze/*_create_external_table_*.sql aponta para gs://BUCKET/<arquivo>.csv, e o
# run.sh troca BUCKET pelo GCS_BUCKET_BRONZE).
#
#   ./ingest.sh                       # a captura de 2026-09-08: data/epl, se estiver no disco; se
#                                     # não, a cópia em gs://GCS_BUCKET_BRONZE/captura/bigballs_20260908/epl
#   ./ingest.sh /caminho/da/captura   # outra pasta com os mesmos nomes de arquivo
#   ./ingest.sh gs://bucket/caminho   # uma captura já no Cloud Storage (copiada no servidor)
#
# GCP_PROJECT_ID e GCS_BUCKET_BRONZE vêm de config/gcp.env, e GCP_REGION do .env da raiz. O bucket
# é criado, privado, se ainda não existe; a localização dele precisa ser a dos datasets do BigQuery
# (US). A cópia é idempotente: um objeto que já existe é sobrescrito pelo arquivo de mesmo nome.
# Depois, carregue os arquivos com ./run.sh 00_setup 01_bronze.
set -euo pipefail

here="$(cd "$(dirname "$0")" && pwd)"
root="$(dirname "$here")"

# shellcheck source=scripts/ambiente.sh
. "$root/scripts/ambiente.sh"

: "${GCP_PROJECT_ID:?defina GCP_PROJECT_ID em config/gcp.env}"
: "${GCS_BUCKET_BRONZE:?defina GCS_BUCKET_BRONZE em config/gcp.env}"
GCP_REGION="${GCP_REGION:-US}"
GCLOUD="${GCLOUD_BIN:-gcloud}"
if [[ "$GCLOUD" == /* ]]; then
    PATH="$(dirname "$GCLOUD"):$PATH"
    export PATH
fi

if [ -n "${1:-}" ]; then
    src="${1%/}"
elif [ -d "$root/data/epl" ]; then
    src="$root/data/epl"
else
    src="gs://$GCS_BUCKET_BRONZE/captura/bigballs_20260908/epl"
fi

# Os oito arquivos que a camada bronze lê. Os outros CSVs da captura também são copiados, como
# registro do que a API devolveu, mas nada depende deles.
required=(stored_matches teams leagues players stored_matches_h2h matches_weather matches_events
          stored_matches_stats_players)

if [[ "$src" == gs://* ]]; then
    if ! present="$("$GCLOUD" storage ls "$src/*.csv" --project="$GCP_PROJECT_ID")"; then
        echo "nenhum CSV em $src" >&2
        exit 2
    fi
    for name in "${required[@]}"; do
        if ! grep -qx "$src/$name.csv" <<<"$present"; then
            echo "falta $src/$name.csv (o 01_bronze precisa dele)" >&2
            exit 2
        fi
    done
    files=("$src/*.csv")
else
    if [ ! -d "$src" ]; then
        echo "pasta inexistente: $src" >&2
        exit 2
    fi
    for name in "${required[@]}"; do
        if [ ! -f "$src/$name.csv" ]; then
            echo "falta $src/$name.csv (o 01_bronze precisa dele)" >&2
            exit 2
        fi
    done
    files=("$src"/*.csv)
fi

if ! "$GCLOUD" storage buckets describe "gs://$GCS_BUCKET_BRONZE" --project="$GCP_PROJECT_ID" >/dev/null 2>&1; then
    echo "=== criando gs://$GCS_BUCKET_BRONZE em $GCP_REGION (privado)"
    "$GCLOUD" storage buckets create "gs://$GCS_BUCKET_BRONZE" \
        --project="$GCP_PROJECT_ID" \
        --location="$GCP_REGION" \
        --uniform-bucket-level-access \
        --public-access-prevention
fi

echo "=== copiando os CSVs de $src para gs://$GCS_BUCKET_BRONZE/"
"$GCLOUD" storage cp "${files[@]}" "gs://$GCS_BUCKET_BRONZE/" --project="$GCP_PROJECT_ID"

echo "=== gs://$GCS_BUCKET_BRONZE/ agora tem"
"$GCLOUD" storage ls -l "gs://$GCS_BUCKET_BRONZE/*.csv" --project="$GCP_PROJECT_ID"

echo
echo "próximo passo: ./run.sh 00_setup 01_bronze   (carrega os arquivos como tabelas do bronze, com batch_id/ingested_at)"
