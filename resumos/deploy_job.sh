#!/usr/bin/env bash
# Publica os resumos do letreiro de notícias (scripts/resumir_noticias.py, imagem de
# resumos/Dockerfile) como o Cloud Run Job foota-toota-resumos, que o DAG coleta_noticias executa
# logo depois da coleta. Cria também um Cloud Scheduler de reserva às 06:30 UTC, para quando o
# Airflow não está no ar: com ele no ar, pause a reserva (resumir de novo não custa nada, mas é
# uma execução a mais).
#
#   resumos/deploy_job.sh             # build e deploy
#   resumos/deploy_job.sh habilitar   # só para RESUMOS_PROVEDOR=vertex: o Vertex AI para o job
#   resumos/deploy_job.sh pausar      # pausa o agendamento de reserva
#   resumos/deploy_job.sh retomar     # retoma o agendamento de reserva
#   resumos/deploy_job.sh rodar       # executa o job agora
#
# O job chama o Claude pela API da Anthropic com a mesma chave dos agentes da plataforma: o segredo
# anthropic-api-key do projeto smart-soccer-hub. Quem administra esse projeto dá uma vez à conta
# dos jobs a leitura dele:
#   gcloud secrets add-iam-policy-binding anthropic-api-key --project=smart-soccer-hub \
#       --member="serviceAccount:<número>-compute@developer.gserviceaccount.com" \
#       --role=roles/secretmanager.secretAccessor
# Sem essa permissão, o job não consegue ler a chave.
# O Vertex AI fica de reserva (RESUMOS_PROVEDOR=vertex, posto à mão no job): pede `habilitar`, o
# Claude habilitado no Model Garden e cota do modelo, que um projeto novo começa com 0. O CD só faz
# o deploy: a conta dele não tem papel para mexer em IAM.
set -euo pipefail

root="$(cd "$(dirname "$0")/.." && pwd)"

# shellcheck source=scripts/ambiente.sh
. "$root/scripts/ambiente.sh"

: "${GCP_PROJECT_ID:?defina GCP_PROJECT_ID em config/gcp.env}"
GCLOUD="${GCLOUD_BIN:-gcloud}"
# GCP_REGION do .env é a localização do BigQuery (US), não uma região do Cloud Run
REGIAO=us-central1
JOB=foota-toota-resumos
AGENDA=foota-toota-resumos-reserva
IMAGEM="$REGIAO-docker.pkg.dev/$GCP_PROJECT_ID/foota-toota/$JOB:latest"
project="--project=$GCP_PROJECT_ID"
location="--location=$REGIAO"
numero="$("$GCLOUD" projects describe "$GCP_PROJECT_ID" --format='value(projectNumber)')"
conta="$numero-compute@developer.gserviceaccount.com"

case "${1:-deploy}" in
    habilitar)
        "$GCLOUD" services enable aiplatform.googleapis.com "$project"
        "$GCLOUD" projects add-iam-policy-binding "$GCP_PROJECT_ID" \
            --member="serviceAccount:$conta" --role=roles/aiplatform.user --condition=None >/dev/null
        echo "o Vertex AI está ligado para $conta; falta habilitar o Claude Haiku 5.5 no Model Garden"
        exit 0
        ;;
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
        echo "uso: $0 [deploy|habilitar|pausar|retomar|rodar]" >&2
        exit 2
        ;;
esac

contexto="$(mktemp -d)"
trap 'rm -rf "$contexto"' EXIT
"$root/resumos/contexto.sh" "$contexto"

echo "=== imagem $IMAGEM"
"$GCLOUD" builds submit "$contexto" --tag="$IMAGEM" "$project"

# A chave é a dos agentes da plataforma, no Secret Manager do projeto dela (smart-soccer-hub,
# número 259292887756): o job lê o segredo de lá, sem cópia, e uma chave nova vale na próxima
# execução. RESUMOS_SEGREDO troca por outro segredo (o nome, para um deste projeto).
segredo="${RESUMOS_SEGREDO:-projects/259292887756/secrets/anthropic-api-key}"

echo "=== Cloud Run Job $JOB"
# --update-env-vars mantém o que já estava no job e só troca estes. O RESUMOS_PROVEDOR, o
# RESUMOS_MODELO, o RESUMOS_VERTEX_PROJETO e o RESUMOS_VERTEX_REGIAO têm padrão no script e podem
# ser postos à mão.
"$GCLOUD" run jobs deploy "$JOB" \
    --image="$IMAGEM" \
    --region="$REGIAO" \
    --update-env-vars="GCP_PROJECT_ID=$GCP_PROJECT_ID" \
    --memory=512Mi \
    --cpu=1 \
    --max-retries=1 \
    --task-timeout=900s \
    --update-secrets="ANTHROPIC_API_KEY=$segredo:latest" \
    "$project"

echo "=== agendamento de reserva $AGENDA (06:30 UTC, depois da coleta das 06:00)"
uri="https://$REGIAO-run.googleapis.com/apis/run.googleapis.com/v1/namespaces/$GCP_PROJECT_ID/jobs/$JOB:run"
if "$GCLOUD" scheduler jobs describe "$AGENDA" "$location" "$project" >/dev/null 2>&1; then
    acao=update
else
    acao=create
fi
"$GCLOUD" scheduler jobs "$acao" http "$AGENDA" "$location" "$project" \
    --schedule="30 6 * * *" \
    --time-zone=UTC \
    --uri="$uri" \
    --http-method=POST \
    --oauth-service-account-email="$conta"

echo "com o Airflow no ar: $0 pausar"
echo "para rodar agora: $0 rodar"
