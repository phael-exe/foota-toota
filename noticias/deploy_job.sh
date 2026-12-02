#!/usr/bin/env bash
# Publica a coleta de notícias (scripts/fetch_news.py, imagem de noticias/Dockerfile) como o Cloud Run
# Job foota-toota-news-job, que o DAG coleta_noticias executa às 06:00 UTC. Cria também um Cloud
# Scheduler de reserva no mesmo horário, para quando o Airflow não está no ar: com ele no ar,
# pause a reserva, senão as notícias são coletadas duas vezes.
#
#   noticias/deploy_job.sh            # build e deploy
#   noticias/deploy_job.sh pausar     # pausa o agendamento de reserva
#   noticias/deploy_job.sh retomar    # retoma o agendamento de reserva
#   noticias/deploy_job.sh rodar      # executa o job agora
#
# As APIs (Cloud Run, Scheduler, Cloud Build) e o papel run.invoker da conta padrão do Compute,
# que o agendamento usa, vêm da infraestrutura do projeto, como nos outros jobs.
set -euo pipefail

root="$(cd "$(dirname "$0")/.." && pwd)"

# shellcheck source=scripts/ambiente.sh
. "$root/scripts/ambiente.sh"

: "${GCP_PROJECT_ID:?defina GCP_PROJECT_ID em config/gcp.env}"
: "${GCS_BUCKET:?defina GCS_BUCKET em config/gcp.env}"
# O bronze das notícias vai para o bucket privado
: "${GCS_BUCKET_BRONZE:?defina GCS_BUCKET_BRONZE em config/gcp.env}"
GCLOUD="${GCLOUD_BIN:-gcloud}"
# GCP_REGION do .env é a localização do BigQuery (US), não uma região do Cloud Run
REGIAO=us-central1
JOB=foota-toota-news-job
AGENDA=foota-toota-daily-run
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

contexto="$(mktemp -d)"
trap 'rm -rf "$contexto"' EXIT
"$root/noticias/contexto.sh" "$contexto"

echo "=== imagem $IMAGEM"
"$GCLOUD" builds submit "$contexto" --tag="$IMAGEM" "$project"

echo "=== Cloud Run Job $JOB"
# --update-env-vars mantém o que já estava no job (as chaves) e só troca estes
"$GCLOUD" run jobs deploy "$JOB" \
    --image="$IMAGEM" \
    --region="$REGIAO" \
    --update-env-vars="GCP_PROJECT_ID=$GCP_PROJECT_ID,GCS_BUCKET=$GCS_BUCKET,GCS_BUCKET_BRONZE=$GCS_BUCKET_BRONZE" \
    --memory=512Mi \
    --cpu=1 \
    --max-retries=1 \
    --task-timeout=300s \
    "$project"

echo "=== agendamento de reserva $AGENDA (06:00 UTC, como o DAG coleta_noticias)"
numero="$("$GCLOUD" projects describe "$GCP_PROJECT_ID" --format='value(projectNumber)')"
conta="$numero-compute@developer.gserviceaccount.com"
uri="https://$REGIAO-run.googleapis.com/apis/run.googleapis.com/v1/namespaces/$GCP_PROJECT_ID/jobs/$JOB:run"
if "$GCLOUD" scheduler jobs describe "$AGENDA" "$location" "$project" >/dev/null 2>&1; then
    acao=update
else
    acao=create
fi
"$GCLOUD" scheduler jobs "$acao" http "$AGENDA" "$location" "$project" \
    --schedule="0 6 * * *" \
    --time-zone=UTC \
    --uri="$uri" \
    --http-method=POST \
    --oauth-service-account-email="$conta"

echo "com o Airflow no ar: $0 pausar"
echo "para rodar agora: $0 rodar"
