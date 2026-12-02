#!/usr/bin/env bash
# Publica o retreino dos modelos (modelo/treinar.py) como o Cloud Run Job
# foota-toota-treino, que o DAG treino_semanal executa. Cada liga só troca de modelo se a
# versão nova bater, em TEST, o "sempre mandante", as frequências e o campeão atual.
#
#   treino/deploy_job.sh            # build e deploy
#   treino/deploy_job.sh rodar      # executa o job agora
set -euo pipefail

root="$(cd "$(dirname "$0")/.." && pwd)"

if [ -f "$root/.env" ]; then
    set -a
    # shellcheck disable=SC1091
    . "$root/.env"
    set +a
fi

: "${GCP_PROJECT_ID:?set GCP_PROJECT_ID in .env}"
GCLOUD="${GCLOUD_BIN:-gcloud}"
REGIAO=us-central1
JOB=foota-toota-treino
MODELOS_BUCKET="${MODELOS_BUCKET:-$GCP_PROJECT_ID-modelos}"
# Artifact Registry (o repositório foota-toota, o mesmo da API do modelo): o gcr.io foi descontinuado
IMAGEM="$REGIAO-docker.pkg.dev/$GCP_PROJECT_ID/foota-toota/$JOB:latest"
project="--project=$GCP_PROJECT_ID"

case "${1:-deploy}" in
    rodar)
        "$GCLOUD" run jobs execute "$JOB" --region="$REGIAO" "$project"
        exit 0
        ;;
    deploy) ;;
    *)
        echo "uso: $0 [deploy|rodar]" >&2
        exit 2
        ;;
esac

if [ -n "$(git -C "$root" status --porcelain -- modelo treino)" ]; then
    echo "aviso: modelo/ ou treino/ com mudanças fora de commit; a imagem leva o que está no disco" >&2
fi

contexto="$(mktemp -d)"
trap 'rm -rf "$contexto"' EXIT
"$root/treino/contexto.sh" "$contexto"

echo "=== imagem $IMAGEM"
"$GCLOUD" builds submit "$contexto" --tag="$IMAGEM" "$project"

echo "=== Cloud Run Job $JOB"
# Sem retry: o Registry e o Experiments já guardam o que a execução fez, e o DAG decide
"$GCLOUD" run jobs deploy "$JOB" \
    --image="$IMAGEM" \
    --region="$REGIAO" \
    --update-env-vars="MODELO_PROJECT_ID=$GCP_PROJECT_ID,MODELOS_BUCKET=$MODELOS_BUCKET,GOOGLE_CLOUD_QUOTA_PROJECT=$GCP_PROJECT_ID" \
    --memory=2Gi \
    --cpu=2 \
    --max-retries=0 \
    --task-timeout=1800s \
    "$project"

echo "para rodar agora: $0 rodar"
