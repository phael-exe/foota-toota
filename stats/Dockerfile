# Atualização diária de estatísticas de times e jogadores (scripts/atualizar_estatisticas.sh)
# como Cloud Run Job: o gcloud e o bq vêm da imagem oficial do Cloud SDK.
FROM gcr.io/google.com/cloudsdktool/google-cloud-cli:slim

WORKDIR /app

ENV PYTHONUNBUFFERED=1 \
    PYTHON_BIN=/opt/stats-venv/bin/python

RUN apt-get update \
    && apt-get install -y --no-install-recommends python3 python3-venv \
    && python3 -m venv /opt/stats-venv \
    && /opt/stats-venv/bin/pip install --no-cache-dir "pitchside>=0.1.1" \
    && rm -rf /var/lib/apt/lists/*

COPY scripts/ scripts/
COPY sql/ sql/
COPY config/ config/

ENTRYPOINT ["bash", "scripts/atualizar_estatisticas.sh"]
