# Os resumos do letreiro de notícias (scripts/resumir_noticias.py) como Cloud Run Job. O contexto do
# build é montado por resumos/contexto.sh só com o que o job roda (scripts/, config/ e este arquivo).
FROM python:3.12-slim

WORKDIR /app

ENV PYTHONUNBUFFERED=1

# O Claude pelo Vertex AI (a mesma versão do SDK dos agentes da plataforma) e o BigQuery
RUN pip install --no-cache-dir "anthropic[vertex]==1.17.0" google-cloud-bigquery

COPY scripts/ scripts/
COPY config/ config/

CMD ["python", "scripts/resumir_noticias.py"]
