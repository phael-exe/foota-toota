#!/usr/bin/env bash
# Monta em <pasta> o contexto do build da imagem do Job de retreino:
# treino/Dockerfile, o treinar.py, o pacote da API e os requirements do modelo.
#
#   treino/contexto.sh <pasta>
set -euo pipefail

root="$(cd "$(dirname "$0")/.." && pwd)"
destino="${1:?uso: $0 <pasta>}"

mkdir -p "$destino"
cp "$root/treino/Dockerfile" "$destino/"
cp "$root/modelo/treinar.py" "$root/modelo/requirements.txt" \
    "$root/modelo/requirements-treino.txt" "$destino/"
cp -r "$root/modelo/api" "$destino/"
find "$destino" -name __pycache__ -type d -prune -exec rm -rf {} +
