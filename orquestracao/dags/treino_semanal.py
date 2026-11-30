"""Retreino semanal dos modelos, às segundas 10:00 UTC (depois do batch_diario).

Executa o Cloud Run Job `foota-toota-treino` (modelo/treinar.py): para cada uma
das 9 ligas com modelo, escolhe features e hiperparâmetros em EVAL, mede em TEST
e só troca o campeão no Vertex AI Model Registry se a versão nova bater o
"sempre mandante", as frequências do treino e o campeão atual, com e sem as
odds. Aprovada ou não, cada liga vira um run no Vertex AI Experiments. A API
do modelo passa a servir o campeão novo em até 10 minutos, sem deploy.
"""

from __future__ import annotations

from airflow.providers.google.cloud.operators.cloud_run import (
    CloudRunExecuteJobOperator,
)
from airflow.sdk import dag
from foota.config import JOB_TREINO, PROJETO, REGIAO
from foota.padrao import INICIO, PADRAO


@dag(
    schedule="0 10 * * 1",
    start_date=INICIO,
    catchup=False,
    max_active_runs=1,
    default_args=PADRAO,
    tags=["modelo", "mlops"],
    doc_md=__doc__,
)
def treino_semanal():
    CloudRunExecuteJobOperator(
        task_id="retreino",
        project_id=PROJETO,
        region=REGIAO,
        job_name=JOB_TREINO,
        timeout_seconds=1800,
        # Repetir não muda o resultado: os dados são os mesmos até o batch
        retries=0,
    )


treino_semanal()
