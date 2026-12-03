"""Coleta ao vivo a cada 5 minutos.

O Cloud Run Job `foota-toota-coletor` consulta o Football-Data.org uma vez e
publica no tópico `eventos` só as partidas que mudaram. Uma execução que
falha não é repetida: a próxima, 5 minutos depois, já é a nova tentativa.

Depois, `publicar_ao_vivo` grava o estado ao vivo dos jogos
(`gold.partidas_ao_vivo`) em `ao_vivo/partidas.json` no bucket público, que a
plataforma põe por cima da exportação diária (`foota.ao_vivo`). Roda mesmo com
o coletor falhando: o Dataflow pode ter processado os eventos da execução
anterior.
"""

from __future__ import annotations

from airflow.providers.google.cloud.operators.cloud_run import (
    CloudRunExecuteJobOperator,
)
from airflow.sdk import dag, task
from foota.config import (
    BUCKET_PUBLICO,
    COMPETICOES_AO_VIVO,
    JOB_COLETOR,
    PROJETO,
    REGIAO,
)
from foota.padrao import INICIO, PADRAO
from foota.replay import overrides


@dag(
    schedule="*/5 * * * *",
    start_date=INICIO,
    catchup=False,
    max_active_runs=1,
    default_args=PADRAO,
    tags=["coleta", "streaming"],
    doc_md=__doc__,
)
def coleta_ao_vivo():
    coletor = CloudRunExecuteJobOperator(
        task_id="coletor",
        project_id=PROJETO,
        region=REGIAO,
        job_name=JOB_COLETOR,
        overrides=overrides(
            [
                "python",
                "producer.py",
                "live",
                "--uma-vez",
                "--competicoes",
                *COMPETICOES_AO_VIVO,
            ]
        ),
        timeout_seconds=600,
        retries=0,
    )

    @task(trigger_rule="all_done", retries=0)
    def publicar_ao_vivo() -> int:
        from datetime import UTC, datetime

        from foota import ao_vivo
        from foota.gcp import cliente_bigquery, credenciais
        from google.cloud import storage

        linhas = list(cliente_bigquery().query(ao_vivo.consulta()).result())
        corpo = ao_vivo.documento(linhas, datetime.now(UTC))
        blob = (
            storage.Client(project=PROJETO, credentials=credenciais())
            .bucket(BUCKET_PUBLICO)
            .blob(ao_vivo.ARQUIVO)
        )
        # Sem cache no CDN público: a plataforma relê a cada minuto
        blob.cache_control = "no-cache"
        blob.upload_from_string(corpo, content_type="application/json")
        print(f"{len(linhas)} jogos em gs://{BUCKET_PUBLICO}/{ao_vivo.ARQUIVO}")
        return len(linhas)

    coletor >> publicar_ao_vivo()


coleta_ao_vivo()
