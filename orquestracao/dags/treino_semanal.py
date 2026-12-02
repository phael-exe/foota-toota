"""Retreino dos modelos: toda segunda às 10:00 UTC, depois do batch_diario, e
quando o `monitoramento_modelo` vê um campeão degradar (só as ligas dele, no
parâmetro `ligas`). Também roda à mão, com as ligas que se quiser.

1. `gold_do_dia`: espera o bucket público ter a exportação de hoje (até 3 h).
   O treino lê a gold pública, e treinar sobre a de ontem repetiria o modelo
   de ontem;
2. `argumentos`: as ligas pedidas, validadas (vazio é todas);
3. `retreino`: o Cloud Run Job `foota-toota-treino` (modelo/treinar.py): para
   cada liga, escolhe features e hiperparâmetros em EVAL, mede em TEST e só
   troca o campeão no Vertex AI Model Registry se a versão nova bater o
   "sempre mandante", as frequências do treino e o campeão atual, com e sem
   as odds. Aprovada ou não, cada liga vira um run no Vertex AI Experiments;
4. `api_recarregou` e `repredizer`: 11 min depois, a API já serve o campeão
   novo no próximo pedido, e o Job do batch prevê de novo os jogos dos
   próximos 7 dias e exporta as predições. Sem promoção, a repredição só
   refaz as mesmas: mais barato que perguntar ao Registry o que mudou.
"""

from __future__ import annotations

from airflow.providers.google.cloud.operators.cloud_run import (
    CloudRunExecuteJobOperator,
)
from airflow.sdk import Param, PokeReturnValue, dag, task
from airflow.sdk.exceptions import AirflowFailException
from foota.config import (
    ESPERA_GOLD,
    GOLD_PARA_TREINO,
    JOB_TREINO,
    LIGAS_AO_VIVO,
    PROJETO,
    REGIAO,
)
from foota.padrao import INICIO, PADRAO
from foota.tarefas import api_recarregou, repredizer


@dag(
    schedule="0 10 * * 1",
    start_date=INICIO,
    catchup=False,
    max_active_runs=1,
    default_args=PADRAO,
    tags=["modelo", "mlops"],
    doc_md=__doc__,
    params={
        "ligas": Param(
            [],
            type="array",
            items={"type": "string", "enum": list(LIGAS_AO_VIVO)},
            description="vazio retreina todas as ligas com modelo",
        ),
        "motivo": Param("agendado", type="string"),
    },
)
def treino_semanal():
    @task.sensor(
        poke_interval=600,
        timeout=ESPERA_GOLD.total_seconds(),
        mode="reschedule",
    )
    def gold_do_dia() -> PokeReturnValue:
        from datetime import UTC, datetime

        from foota.modelo import gold_fresca
        from foota.publicacao import ler_manifesto

        manifesto = ler_manifesto()
        exportada = datetime.fromisoformat(manifesto["exported_at"])
        pronta = gold_fresca(exportada, datetime.now(UTC), GOLD_PARA_TREINO)
        return PokeReturnValue(is_done=pronta, xcom_value=manifesto["version"])

    @task(retries=0)
    def argumentos(params=None) -> dict | None:
        from foota.modelo import argumentos_treino, ligas_validas, overrides

        try:
            ligas = ligas_validas(params.get("ligas"))
        except ValueError as erro:
            raise AirflowFailException(str(erro)) from erro
        print(
            f"retreino ({params.get('motivo')}): "
            f"{', '.join(ligas) if ligas else 'todas as ligas'}"
        )
        return overrides(argumentos_treino(ligas))

    retreino = CloudRunExecuteJobOperator(
        task_id="retreino",
        project_id=PROJETO,
        region=REGIAO,
        job_name=JOB_TREINO,
        overrides=argumentos(),
        timeout_seconds=1800,
        # Repetir não muda o resultado: os dados são os mesmos até o batch
        retries=0,
    )

    @task
    def fim_do_retreino() -> str:
        from datetime import UTC, datetime

        return datetime.now(UTC).isoformat()

    fim = fim_do_retreino()
    gold_do_dia() >> retreino >> fim
    api_recarregou(fim) >> repredizer()


treino_semanal()
