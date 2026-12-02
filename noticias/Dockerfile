# A coleta diária de notícias (scripts/fetch_news.py) como Cloud Run Job. O contexto do build é
# montado por noticias/contexto.sh só com o que o job roda (scripts/, config/ e este arquivo).
FROM python:3.12-slim

WORKDIR /app

ENV PYTHONUNBUFFERED=1

# O upload para o bucket e a tabela do bronze vão pelas bibliotecas do Google: a imagem não tem o
# gcloud nem o bq
RUN pip install --no-cache-dir httpx google-cloud-storage google-cloud-bigquery

COPY scripts/ scripts/
COPY config/ config/

CMD ["python", "scripts/fetch_news.py"]
