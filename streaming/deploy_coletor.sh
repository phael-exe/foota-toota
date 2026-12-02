#!/usr/bin/env bash
# Publica o coletor ao vivo (streaming/producer.py live) como Cloud Run Job e agenda uma execução a
# cada 5 minutos no Cloud Scheduler. Cada execução consulta o Football-Data.org uma vez, publica no
# tópico eventos as partidas que mudaram e termina, então o custo fica no free tier.
#
#   streaming/deploy_coletor.sh            # build, deploy e agendamento
#   streaming/deploy_coletor.sh pausar     # para de coletar (o job continua lá)
#   streaming/deploy_coletor.sh retomar
#
# Com o Airflow no ar (orquestracao/), quem agenda é o DAG coleta_ao_vivo e este agendamento fica
# pausado; `retomar` é o plano B com a VM parada.
#
# A chave do Football-Data.org vem do Secret Manager (infra/segredos.sh), fora da configuração
# visível do job; sem o segredo, do .env como variável literal; sem nenhum dos dois, o job mantém a
# que já tem (é assim que o CD publica).
set -euo pipefail

root="$(cd "$(dirname "$0")/.." && pwd)"

# shellcheck source=scripts/ambiente.sh
. "$root/scripts/ambiente.sh"

: "${GCP_PROJECT_ID:?defina GCP_PROJECT_ID em config/gcp.env}"
: "${STREAM_BUCKET:?defina STREAM_BUCKET em config/gcp.env}"
: "${GCS_BUCKET_BRONZE:?defina GCS_BUCKET_BRONZE em config/gcp.env}"
STREAM_REGION="${STREAM_REGION:-us-central1}"
GCLOUD="${GCLOUD_BIN:-gcloud}"
JOB="foota-toota-coletor"
AGENDA="foota-toota-coletor-5min"
# Artifact Registry (o repositório foota-toota, o mesmo da API do modelo): o gcr.io foi descontinuado
IMAGEM="$STREAM_REGION-docker.pkg.dev/$GCP_PROJECT_ID/foota-toota/$JOB:latest"
project="--project=$GCP_PROJECT_ID"
location="--location=$STREAM_REGION"

case "${1:-deploy}" in
    pausar)
        "$GCLOUD" scheduler jobs pause "$AGENDA" "$location" "$project"
        exit 0
        ;;
    retomar)
        "$GCLOUD" scheduler jobs resume "$AGENDA" "$location" "$project"
        exit 0
        ;;
    deploy) ;;
    *)
        echo "uso: $0 [deploy|pausar|retomar]" >&2
        exit 2
        ;;
esac

# shellcheck source=infra/chaves_do_job.sh
. "$root/infra/chaves_do_job.sh"
chave_do_job "$STREAM_REGION" FOOTBALLDATA_API_KEY footballdata-api-key

echo "=== imagem $IMAGEM"
"$GCLOUD" builds submit "$root/streaming" --tag="$IMAGEM" "$project"

echo "=== Cloud Run Job $JOB"
"$GCLOUD" run jobs deploy "$JOB" \
    --image="$IMAGEM" \
    --region="$STREAM_REGION" \
    --update-env-vars="GCP_PROJECT_ID=$GCP_PROJECT_ID,STREAM_BUCKET=$STREAM_BUCKET,GCS_BUCKET_BRONZE=$GCS_BUCKET_BRONZE$CHAVES_LITERAIS" \
    ${CHAVES_SEGREDOS[@]+"${CHAVES_SEGREDOS[@]}"} \
    --memory=512Mi \
    --cpu=1 \
    --max-retries=1 \
    --task-timeout=300s \
    "$project"

echo "=== agendamento $AGENDA (a cada 5 minutos)"
numero="$("$GCLOUD" projects describe "$GCP_PROJECT_ID" --format='value(projectNumber)')"
conta="$numero-compute@developer.gserviceaccount.com"
uri="https://$STREAM_REGION-run.googleapis.com/apis/run.googleapis.com/v1/namespaces/$GCP_PROJECT_ID/jobs/$JOB:run"
if "$GCLOUD" scheduler jobs describe "$AGENDA" "$location" "$project" >/dev/null 2>&1; then
    acao=update
else
    acao=create
fi
"$GCLOUD" scheduler jobs "$acao" http "$AGENDA" "$location" "$project" \
    --schedule="*/5 * * * *" \
    --uri="$uri" \
    --http-method=POST \
    --oauth-service-account-email="$conta"

echo "para rodar agora: $GCLOUD run jobs execute $JOB --region=$STREAM_REGION $project"
