#!/usr/bin/env bash
# Monta em <pasta> o contexto do build da imagem do Job de estatísticas:
# stats/Dockerfile, scripts/, sql/ e config/, sem saídas do run.sh nem caches.
#
#   stats/contexto.sh <pasta>
set -euo pipefail

root="$(cd "$(dirname "$0")/.." && pwd)"
destino="${1:?uso: $0 <pasta>}"

mkdir -p "$destino"
cp "$root/stats/Dockerfile" "$destino/"
cp -r "$root/scripts" "$root/sql" "$root/config" "$destino/"
rm -rf "$destino/sql/out"
find "$destino" -name __pycache__ -type d -prune -exec rm -rf {} +
