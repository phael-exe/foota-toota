#!/usr/bin/env bash
# Monta em <pasta> o contexto do build da imagem do Job das notícias: noticias/Dockerfile, scripts/
# e config/, sem caches. O deploy (noticias/deploy_job.sh) e o CI usam este script, como nos outros
# jobs.
#
#   noticias/contexto.sh <pasta>
set -euo pipefail

root="$(cd "$(dirname "$0")/.." && pwd)"
destino="${1:?uso: $0 <pasta>}"

mkdir -p "$destino"
cp "$root/noticias/Dockerfile" "$destino/"
cp -r "$root/scripts" "$root/config" "$destino/"
find "$destino" -name __pycache__ -type d -prune -exec rm -rf {} +
