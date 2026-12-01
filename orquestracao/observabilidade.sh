#!/usr/bin/env bash
# Observabilidade do pipeline no Cloud Monitoring, idempotente:
#   - as métricas de log foota_predicoes e foota_predicoes_falhas, lidas dos logs JSON da API do
#     modelo (modelo/api/registro.py), por liga, versão, origem, conta que pediu e motivo;
#   - o painel "foota-toota: pipeline e modelo": predições por liga e por quem pediu, falhas,
#     requisições e latência da API, eventos na fila do Dataflow, execuções dos Jobs, atraso do
#     streaming e as últimas linhas de log de predição.
#
#   orquestracao/observabilidade.sh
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
aqui="$root/orquestracao/observabilidade"
project="--project=$GCP_PROJECT_ID"

echo "=== métricas de log"
for metrica in predicoes predicoes_falhas; do
    nome="foota_$metrica"
    if "$GCLOUD" logging metrics describe "$nome" "$project" >/dev/null 2>&1; then
        "$GCLOUD" logging metrics update "$nome" \
            --config-from-file="$aqui/$metrica.yaml" "$project" >/dev/null
        echo "atualizada: $nome"
    else
        "$GCLOUD" logging metrics create "$nome" \
            --config-from-file="$aqui/$metrica.yaml" "$project" >/dev/null
        echo "criada: $nome"
    fi
done

echo "=== painel"
painel="$(mktemp)"
trap 'rm -f "$painel"' EXIT
sed "s/\bPROJECT\b/$GCP_PROJECT_ID/g" "$aqui/painel.json" > "$painel"
titulo="$(python3 -c 'import json, sys; print(json.load(open(sys.argv[1]))["displayName"])' "$painel")"
existente="$("$GCLOUD" monitoring dashboards list "$project" \
    --filter="displayName=\"$titulo\"" --format='value(name)' | head -1)"
if [ -z "$existente" ]; then
    existente="$("$GCLOUD" monitoring dashboards create --config-from-file="$painel" \
        "$project" --format='value(name)')"
    echo "criado: $titulo"
else
    # A atualização pede o etag da versão atual, para não pisar em outra edição
    etag="$("$GCLOUD" monitoring dashboards describe "$existente" "$project" \
        --format='value(etag)')"
    python3 - "$painel" "$etag" <<'PY'
import json
import sys

caminho, etag = sys.argv[1], sys.argv[2]
with open(caminho) as arquivo:
    painel = json.load(arquivo)
painel["etag"] = etag
with open(caminho, "w") as arquivo:
    json.dump(painel, arquivo)
PY
    "$GCLOUD" monitoring dashboards update "$existente" --config-from-file="$painel" \
        "$project" >/dev/null
    echo "atualizado: $titulo"
fi

cat <<EOF

painel: https://console.cloud.google.com/monitoring/dashboards/builder/${existente##*/}?project=$GCP_PROJECT_ID
logs:   https://console.cloud.google.com/logs/query?project=$GCP_PROJECT_ID
        resource.type="cloud_run_revision" resource.labels.service_name="modelo-api"
        jsonPayload.evento="predicao" jsonPayload.liga="serie_a"
EOF
