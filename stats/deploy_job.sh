#!/usr/bin/env bash
# Publica a coleta diária de estatísticas (scripts/atualizar_estatisticas.sh) como o Cloud Run Job
# foota-toota-stats-job: coleta Big Balls Data (Top-5 incremental), Football-Data.org (elencos e
# artilheiros das 10 ligas) e FPL, reconstrói bronze -> silver -> gold de estatísticas e reexporta
# o bucket público.
#
#   stats/deploy_job.sh            # build, deploy e agendamento de reserva
#   stats/deploy_job.sh pausar     # pausa o agendamento de reserva (Airflow assume)
#   stats/deploy_job.sh retomar    # retoma o agendamento de reserva (VM parada)
#   stats/deploy_job.sh rodar      # executa o job imediatamente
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
# O bronze vai para o bucket privado; o público só tem silver, gold e o manifesto
: "${GCS_BUCKET_BRONZE:=$GCS_BUCKET-raw}"
GCLOUD="${GCLOUD_BIN:-gcloud}"
REGIAO=us-central1
JOB=foota-toota-stats-job
AGENDA=foota-toota-stats-diario
# Artifact Registry (o repositório foota-toota, o mesmo da API do modelo): o gcr.io foi descontinuado
IMAGEM="$REGIAO-docker.pkg.dev/$GCP_PROJECT_ID/foota-toota/$JOB:latest"
project="--project=$GCP_PROJECT_ID"
location="--location=$REGIAO"

case "${1:-deploy}" in
    pausar)
        "$GCLOUD" scheduler jobs pause "$AGENDA" "$location" "$project"
        exit 0
        ;;
    retomar)
        "$GCLOUD" scheduler jobs resume "$AGENDA" "$location" "$project"
        exit 0
        ;;
    rodar)
        "$GCLOUD" run jobs execute "$JOB" --region="$REGIAO" "$project"
        exit 0
        ;;
    deploy) ;;
    *)
        echo "uso: $0 [deploy|pausar|retomar|rodar]" >&2
        exit 2
        ;;
esac

# As chaves ficam gravadas no Job no primeiro deploy; o CD preserva o valor existente
chaves=""
if [ -n "${FOOTBALLDATA_API_KEY:-}" ]; then
    chaves="$chaves,FOOTBALLDATA_API_KEY=$FOOTBALLDATA_API_KEY"
elif ! "$GCLOUD" run jobs describe "$JOB" --region="$REGIAO" "$project" >/dev/null 2>&1; then
    echo "o primeiro deploy de $JOB precisa de FOOTBALLDATA_API_KEY no .env" >&2
    exit 1
fi
if [ -n "${BIGBALLSDATA_API_KEY:-}" ]; then
    chaves="$chaves,BIGBALLSDATA_API_KEY=$BIGBALLSDATA_API_KEY"
elif ! "$GCLOUD" run jobs describe "$JOB" --region="$REGIAO" "$project" >/dev/null 2>&1; then
    echo "o primeiro deploy de $JOB precisa de BIGBALLSDATA_API_KEY no .env" >&2
    exit 1
fi

if [ -n "$(git -C "$root" status --porcelain -- scripts sql stats)" ]; then
    echo "aviso: scripts/, sql/ ou stats/ com mudanças fora de commit; a imagem leva o que está no disco" >&2
fi
commit="$(git -C "$root" rev-parse --short HEAD)"

contexto="$(mktemp -d)"
trap 'rm -rf "$contexto"' EXIT
"$root/stats/contexto.sh" "$contexto"

echo "=== imagem $IMAGEM ($commit)"
"$GCLOUD" builds submit "$contexto" --tag="$IMAGEM" "$project"

echo "=== Cloud Run Job $JOB"
"$GCLOUD" run jobs deploy "$JOB" \
    --image="$IMAGEM" \
    --region="$REGIAO" \
    --update-env-vars="GCP_PROJECT_ID=$GCP_PROJECT_ID,GCS_BUCKET=$GCS_BUCKET,COMMIT=$commit$chaves" \
    --memory=2Gi \
    --cpu=1 \
    --max-retries=0 \
    --task-timeout=3600s \
    "$project"

echo "=== agendamento de reserva $AGENDA (07:00 UTC, como o DAG stats_diario)"
numero="$("$GCLOUD" projects describe "$GCP_PROJECT_ID" --format='value(projectNumber)')"
conta="$numero-compute@developer.gserviceaccount.com"
uri="https://$REGIAO-run.googleapis.com/apis/run.googleapis.com/v1/namespaces/$GCP_PROJECT_ID/jobs/$JOB:run"
if "$GCLOUD" scheduler jobs describe "$AGENDA" "$location" "$project" >/dev/null 2>&1; then
    acao=update
else
    acao=create
fi
"$GCLOUD" scheduler jobs "$acao" http "$AGENDA" "$location" "$project" \
    --schedule="0 7 * * *" \
    --time-zone=UTC \
    --uri="$uri" \
    --http-method=POST \
    --oauth-service-account-email="$conta"

echo "com o Airflow no ar: $0 pausar"
echo "para rodar agora: $0 rodar"
