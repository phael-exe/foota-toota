"""Coleta diária de notícias para o bronze, às 06:00 UTC.

1. `noticias`: o Cloud Run Job `foota-toota-news-job` grava as notícias
   novas no bronze.news_rss;
2. `resumos`: o Cloud Run Job `foota-toota-resumos` resume em uma frase cada
   notícia ainda sem resumo, com o Claude pelo Vertex AI, para o letreiro da
   plataforma (bronze.news_summaries). O batch_diario das 09:00 leva os
   resumos ao silver.news_articles e ao bucket público.
"""

from __future__ import annotations

from airflow.providers.google.cloud.operators.cloud_run import (
    CloudRunExecuteJobOperator,
)
from airflow.sdk import dag
from foota.config import JOB_NOTICIAS, JOB_RESUMOS, PROJETO, REGIAO
from foota.padrao import INICIO, PADRAO


@dag(
    schedule="0 6 * * *",
    start_date=INICIO,
    catchup=False,
    default_args=PADRAO,
    tags=["coleta", "batch"],
    doc_md=__doc__,
)
def coleta_noticias():
    noticias = CloudRunExecuteJobOperator(
        task_id="noticias",
        project_id=PROJETO,
        region=REGIAO,
        job_name=JOB_NOTICIAS,
        timeout_seconds=900,
    )
    resumos = CloudRunExecuteJobOperator(
        task_id="resumos",
        project_id=PROJETO,
        region=REGIAO,
        job_name=JOB_RESUMOS,
        timeout_seconds=1200,
    )
    noticias >> resumos


coleta_noticias()
