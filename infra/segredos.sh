#!/usr/bin/env bash
# As chaves de API dos jobs no Secret Manager, fora da configuração visível dos Cloud Run Jobs. Os
# deploy_*.sh (via infra/chaves_do_job.sh) passam a usar o segredo assim que ele tem uma versão.
#
#   infra/segredos.sh                        # cria os segredos e dá acesso à conta dos jobs
#   infra/segredos.sh valor footballdata-api-key   # grava uma versão nova, lida sem eco
#
# Criar o segredo e gravar a versão pede roles/editor; a permissão de leitura (secretAccessor) para
# a conta dos jobs pede quem administra o IAM do projeto. O valor nunca passa pela linha de comando
# nem pelo histórico do shell: é lido do terminal (ou de um pipe) e vai pelo stdin do gcloud.
# Depois de gravar, rode o deploy do job (batch/, stats/, streaming/, resumos/) para ele trocar a
# variável literal pelo segredo.
set -euo pipefail

root="$(cd "$(dirname "$0")/.." && pwd)"

# shellcheck source=scripts/ambiente.sh
. "$root/scripts/ambiente.sh"

: "${GCP_PROJECT_ID:?defina GCP_PROJECT_ID em config/gcp.env}"
GCLOUD="${GCLOUD_BIN:-gcloud}"
project="--project=$GCP_PROJECT_ID"
# FOOTBALLDATA_API_KEY (batch, stats, coletor), BIGBALLSDATA_API_KEY (stats) e ANTHROPIC_API_KEY
# (resumos)
SEGREDOS=(footballdata-api-key bigballsdata-api-key anthropic-api-key)

case "${1:-acesso}" in
    valor)
        segredo="${2:?uso: $0 valor <segredo>}"
        if [ -t 0 ]; then
            read -rsp "valor de $segredo: " valor
            echo
        else
            read -r valor
        fi
        if [ -z "$valor" ]; then
            echo "valor vazio" >&2
            exit 1
        fi
        printf '%s' "$valor" | "$GCLOUD" secrets versions add "$segredo" --data-file=- "$project" \
            --format='value(name)'
        unset valor
        exit 0
        ;;
    acesso) ;;
    *)
        echo "uso: $0 [acesso|valor <segredo>]" >&2
        exit 2
        ;;
esac

"$GCLOUD" services enable secretmanager.googleapis.com "$project"

numero="$("$GCLOUD" projects describe "$GCP_PROJECT_ID" --format='value(projectNumber)')"
# A conta padrão do Compute: todos os Cloud Run Jobs do pipeline rodam com ela
conta="serviceAccount:$numero-compute@developer.gserviceaccount.com"

for segredo in "${SEGREDOS[@]}"; do
    if ! "$GCLOUD" secrets describe "$segredo" "$project" >/dev/null 2>&1; then
        echo "=== criando $segredo"
        "$GCLOUD" secrets create "$segredo" --replication-policy=automatic \
            --labels=app=foota-toota "$project"
    fi
    echo "=== $conta lê $segredo"
    "$GCLOUD" secrets add-iam-policy-binding "$segredo" "$project" \
        --member="$conta" --role=roles/secretmanager.secretAccessor >/dev/null
    if [ -z "$("$GCLOUD" secrets versions list "$segredo" "$project" \
        --filter=state=ENABLED --format='value(name)' --limit=1)" ]; then
        echo "    sem versão ativa: $0 valor $segredo"
    fi
done
