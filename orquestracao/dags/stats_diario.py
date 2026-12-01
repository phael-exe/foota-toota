"""Coleta diária de estatísticas de times e jogadores para bronze, silver e
gold (Cloud Run Job `foota-toota-stats-job`), às 07:00 UTC (antes do
`batch_diario` das 09:00 UTC).

Usa Big Balls Data incremental nas Top-5 europeias, `/teams` e `/scorers` do
Football-Data.org nas 10 competições e o acumulado atual da FPL, reconstruindo
as tabelas de estatísticas e reexportando o bucket público. Sem retry
automático para proteger as cotas das APIs.
"""

from __future__ import annotations

from airflow.providers.google.cloud.operators.cloud_run import (
    CloudRunExecuteJobOperator,
)
from airflow.sdk import dag
from foota.config import JOB_STATS, PROJETO, REGIAO
from foota.padrao import INICIO, PADRAO


@dag(
    schedule="0 7 * * *",
    start_date=INICIO,
    catchup=False,
    max_active_runs=1,
    default_args=PADRAO,
    tags=["coleta", "estatisticas", "batch"],
    doc_md=__doc__,
)
def stats_diario():
    CloudRunExecuteJobOperator(
        task_id="estatisticas",
        project_id=PROJETO,
        region=REGIAO,
        job_name=JOB_STATS,
        timeout_seconds=3600,
        # A coleta consome cota diária do Big Balls Data e do FDOrg
        retries=0,
    )


stats_diario()
