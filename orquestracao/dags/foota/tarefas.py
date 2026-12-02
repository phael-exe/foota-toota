"""Tasks que mais de um DAG usa: esperar a API reler o que mudou e prever de
novo os próximos jogos. Só os DAGs importam este módulo (ele importa o
Airflow); as regras ficam em foota/modelo.py."""

from __future__ import annotations

from airflow.providers.google.cloud.operators.cloud_run import (
    CloudRunExecuteJobOperator,
)
from airflow.sdk import PokeReturnValue, task

from foota.config import JOB_BATCH, PROJETO, RECARGA_API, REGIAO
from foota.modelo import overrides


@task.sensor(
    poke_interval=60,
    timeout=3 * RECARGA_API.total_seconds(),
    mode="reschedule",
)
def api_recarregou(desde: str) -> PokeReturnValue:
    """Espera a API poder reler o que mudou em `desde` (ISO 8601): a gold
    exportada ou o alias `campeao` movido. Ela relê no primeiro pedido depois
    do prazo, que é o da repredição logo em seguida."""
    from datetime import UTC, datetime

    from foota.modelo import recarga_concluida

    pronta = recarga_concluida(
        datetime.fromisoformat(desde), datetime.now(UTC), RECARGA_API
    )
    return PokeReturnValue(is_done=pronta, xcom_value=desde)


def repredizer(task_id: str = "repredizer") -> CloudRunExecuteJobOperator:
    """O Job do batch no modo repredizer (scripts/atualizar_partidas.sh):
    prevê de novo os jogos dos próximos 7 dias com a gold e o campeão que a
    API serve agora e exporta só gold/predictions.parquet e o manifesto. Não
    gasta a cota do Football-Data.org, então pode repetir."""
    return CloudRunExecuteJobOperator(
        task_id=task_id,
        project_id=PROJETO,
        region=REGIAO,
        job_name=JOB_BATCH,
        overrides=overrides(["repredizer"]),
        timeout_seconds=1800,
        retries=1,
    )
