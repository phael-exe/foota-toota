"""Monitoramento do modelo em produção, a cada publicação nova do batch (o
ativo do bucket público que o `batch_diario` emite).

1. `desempenho`: por liga, os últimos 100 jogos encerrados que o campeão de
   hoje previu antes do início (gold.predicoes_avaliadas): acurácia, log
   loss, a log loss que o próprio modelo esperava e a das frequências. Cada
   liga vira uma entrada no log `foota-toota-desempenho`, para o painel e o
   histórico;
2. `decidir`: um campeão degradou quando, com pelo menos 50 jogos, a log loss
   ao vivo passa da esperada com z > 2,33 (os resultados surpreendem o modelo
   mais do que ele mesmo previa) ou fica pior que a das frequências
   (foota/modelo.py). Cada liga degradada retreina no máximo uma vez a cada 7
   dias (a Variable `foota_retreino_por_desempenho`): se o retreino reprovar,
   o campeão fica, e retreinar todo dia sobre quase os mesmos dados não
   traria nada novo;
3. `retreinar`: dispara o `treino_semanal` só com as ligas degradadas. O
   portão de promoção dele decide; a repredição vem no fim dele.

Sem liga degradada, `retreinar` é pulada.

Demonstração ao vivo: disparado à mão, os parâmetros trocam as regras só
nessa execução. `forcar_ligas` retreina essas ligas como se tivessem
degradado; `minimo` e `z_limite` baixam a exigência sobre os dados reais;
`ignorar_intervalo` passa por cima dos 7 dias. Nada disso entra na Variable,
então uma demonstração nunca segura o retreino de uma degradação de verdade.
A execução pelo ativo usa sempre os valores de produção (os padrões).
"""

from __future__ import annotations

from airflow.providers.standard.operators.trigger_dagrun import (
    TriggerDagRunOperator,
)
from airflow.sdk import Asset, Param, dag, task
from airflow.sdk.exceptions import AirflowSkipException
from foota.config import (
    ATIVO_PUBLICACAO,
    DESEMPENHO_JOGOS,
    DESEMPENHO_MINIMO,
    DESEMPENHO_Z,
    LIGAS_AO_VIVO,
    LOG_DESEMPENHO,
    PROJETO,
    RETREINO_INTERVALO,
    VARIAVEL_RETREINO,
)
from foota.padrao import INICIO, PADRAO


@dag(
    schedule=[Asset(ATIVO_PUBLICACAO)],
    start_date=INICIO,
    catchup=False,
    max_active_runs=1,
    default_args=PADRAO,
    tags=["modelo", "mlops"],
    doc_md=__doc__,
    params={
        "forcar_ligas": Param(
            [],
            type="array",
            items={"type": "string", "enum": list(LIGAS_AO_VIVO)},
            description="demonstração: retreina estas como se degradassem",
        ),
        "minimo": Param(
            DESEMPENHO_MINIMO,
            type="integer",
            minimum=1,
            description="jogos avaliados para julgar uma liga",
        ),
        "z_limite": Param(
            DESEMPENHO_Z,
            type="number",
            description="z acima do qual o campeão degradou",
        ),
        "ignorar_intervalo": Param(
            False,
            type="boolean",
            description="demonstração: não espera os 7 dias entre retreinos",
        ),
    },
)
def monitoramento_modelo():
    @task
    def desempenho() -> dict:
        from foota.gcp import cliente_bigquery
        from foota.modelo import avaliar_ligas, consulta_desempenho
        from google.cloud import bigquery
        from google.cloud import logging as cloud_logging

        config = bigquery.QueryJobConfig(
            query_parameters=[
                bigquery.ArrayQueryParameter(
                    "ligas", "STRING", list(LIGAS_AO_VIVO)
                ),
                bigquery.ScalarQueryParameter(
                    "jogos", "INT64", DESEMPENHO_JOGOS
                ),
            ]
        )
        consulta = cliente_bigquery().query(
            consulta_desempenho(), job_config=config
        )
        metricas = avaliar_ligas([dict(linha) for linha in consulta.result()])
        logger = cloud_logging.Client(project=PROJETO).logger(LOG_DESEMPENHO)
        for liga in LIGAS_AO_VIVO:
            m = metricas.get(liga, {"n": 0})
            logger.log_struct({"liga": liga, **m}, severity="INFO")
            print(f"{liga}: {m}")
        return metricas

    @task
    def decidir(metricas: dict, params=None) -> dict:
        from datetime import UTC, datetime

        from airflow.sdk import Variable
        from airflow.sdk.exceptions import AirflowFailException
        from foota.modelo import (
            a_registrar,
            com_forcadas,
            decidir_retreino,
            gravar_ultimos_retreinos,
            ler_ultimos_retreinos,
            ligas_validas,
            motivo_degradacao,
        )

        try:
            forcadas = ligas_validas(params.get("forcar_ligas"))
        except ValueError as erro:
            raise AirflowFailException(str(erro)) from erro
        minimo = int(params.get("minimo", DESEMPENHO_MINIMO))
        z_limite = float(params.get("z_limite", DESEMPENHO_Z))
        ignorar = bool(params.get("ignorar_intervalo", False))
        if (
            forcadas
            or ignorar
            or (minimo, z_limite)
            != (
                DESEMPENHO_MINIMO,
                DESEMPENHO_Z,
            )
        ):
            print(
                f"demonstração: forçadas {forcadas or '-'}, mínimo {minimo}, "
                f"z {z_limite}, ignorar intervalo {ignorar}"
            )

        motivos = {}
        for liga, m in metricas.items():
            motivo = motivo_degradacao(m, minimo, z_limite)
            if motivo:
                motivos[liga] = motivo
                print(f"{liga} degradou: {motivo}")
        motivos = com_forcadas(motivos, forcadas)
        agora = datetime.now(UTC)
        ultimos = ler_ultimos_retreinos(
            Variable.get(VARIAVEL_RETREINO, default=None)
        )
        isentas = list(motivos) if ignorar else forcadas
        disparar, esperando = decidir_retreino(
            motivos, ultimos, agora, RETREINO_INTERVALO, isentas
        )
        for liga in esperando:
            print(
                f"{liga}: retreinada por desempenho em "
                f"{ultimos[liga]:%d/%m}, espera o intervalo"
            )
        if not disparar:
            raise AirflowSkipException("nenhuma liga para retreinar agora")
        registrar = a_registrar(disparar, forcadas, ignorar)
        if registrar:
            ultimos.update(dict.fromkeys(registrar, agora))
            Variable.set(VARIAVEL_RETREINO, gravar_ultimos_retreinos(ultimos))
        return {
            "ligas": disparar,
            "motivo": "desempenho: "
            + "; ".join(f"{liga}: {motivos[liga]}" for liga in disparar),
        }

    TriggerDagRunOperator(
        task_id="retreinar",
        trigger_dag_id="treino_semanal",
        conf=decidir(desempenho()),
        wait_for_completion=False,
    )


monitoramento_modelo()
