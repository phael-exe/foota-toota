#!/usr/bin/env bash
# Ingestion: copies the CSVs captured from the Big Balls Data API into the private raw bucket that the
# bronze layer reads (every 01_bronze/*_create_external_table_*.sql points at gs://BUCKET/<file>.csv,
# and run.sh turns BUCKET into GCS_BUCKET_BRONZE).
#
#   ./ingest.sh                    # the 2026-09-08 capture: data/epl when it is on disk, otherwise the
#                                  # copy kept in gs://GCS_BUCKET_BRONZE/captura/bigballs_20260908/epl
#   ./ingest.sh /path/to/capture   # another folder with the same file names
#   ./ingest.sh gs://bucket/path   # a capture already in Cloud Storage (copied server side)
#
# GCP_PROJECT_ID, GCS_BUCKET and GCP_REGION come from the .env at the repo root; GCS_BUCKET_BRONZE
# defaults to <GCS_BUCKET>-raw. The bucket is created, private, when it does not exist yet; its
# location must match the BigQuery datasets (US). Copying is idempotent: an existing object is
# overwritten by the file of the same name. Once it finishes, land the files with
# ./run.sh 00_setup 01_bronze.
set -euo pipefail

here="$(cd "$(dirname "$0")" && pwd)"
root="$(dirname "$here")"

if [ -f "$root/.env" ]; then
    set -a
    # shellcheck disable=SC1091
    . "$root/.env"
    set +a
fi

: "${GCP_PROJECT_ID:?set GCP_PROJECT_ID in .env}"
: "${GCS_BUCKET:?set GCS_BUCKET in .env}"
: "${GCS_BUCKET_BRONZE:=$GCS_BUCKET-raw}"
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

# The eight files the bronze layer reads. The other CSVs of the capture are copied too, as evidence
# of what the API returned, but nothing downstream depends on them.
required=(stored_matches teams leagues players stored_matches_h2h matches_weather matches_events
          stored_matches_stats_players)

if [[ "$src" == gs://* ]]; then
    if ! present="$("$GCLOUD" storage ls "$src/*.csv" --project="$GCP_PROJECT_ID")"; then
        echo "no CSV files under $src" >&2
        exit 2
    fi
    for name in "${required[@]}"; do
        if ! grep -qx "$src/$name.csv" <<<"$present"; then
            echo "missing $src/$name.csv (needed by 01_bronze)" >&2
            exit 2
        fi
    done
    files=("$src/*.csv")
else
    if [ ! -d "$src" ]; then
        echo "no such folder: $src" >&2
        exit 2
    fi
    for name in "${required[@]}"; do
        if [ ! -f "$src/$name.csv" ]; then
            echo "missing $src/$name.csv (needed by 01_bronze)" >&2
            exit 2
        fi
    done
    files=("$src"/*.csv)
fi

if ! "$GCLOUD" storage buckets describe "gs://$GCS_BUCKET_BRONZE" --project="$GCP_PROJECT_ID" >/dev/null 2>&1; then
    echo "=== creating gs://$GCS_BUCKET_BRONZE in $GCP_REGION (private)"
    "$GCLOUD" storage buckets create "gs://$GCS_BUCKET_BRONZE" \
        --project="$GCP_PROJECT_ID" \
        --location="$GCP_REGION" \
        --uniform-bucket-level-access \
        --public-access-prevention
fi

echo "=== copying the CSV files from $src to gs://$GCS_BUCKET_BRONZE/"
"$GCLOUD" storage cp "${files[@]}" "gs://$GCS_BUCKET_BRONZE/" --project="$GCP_PROJECT_ID"

echo "=== gs://$GCS_BUCKET_BRONZE/ now holds"
"$GCLOUD" storage ls -l "gs://$GCS_BUCKET_BRONZE/*.csv" --project="$GCP_PROJECT_ID"

echo
echo "next: ./run.sh 00_setup 01_bronze   (lands the files as bronze tables with batch_id/ingested_at)"
