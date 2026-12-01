"""Liga e desliga o streaming sozinho, na janela dos jogos.

A cada 15 minutos, lê em `gold.partidas_atual` o início dos jogos ainda não
encerrados das ligas com modelo e decide (`foota.janela`):

- janela aberta (um jogo começa em até 1 h ou começou há menos de 3 h) e
  nenhum job ativo: sobe o Dataflow pelo Flex Template, com o rótulo
  `ligado_por=janela`, e deixa uma instância quente na API do modelo;
- janela fechada e o job ativo é da janela: drena o job (os eventos novos
  esperam na assinatura) e volta a API para zero instâncias;
- o resto: nada. Um job ligado à mão (`dataflow_liga_desliga`) fica como está.
"""

from __future__ import annotations

from datetime import UTC, datetime

from airflow.sdk import dag, task
from foota.config import LIGAS_AO_VIVO
from foota.padrao import INICIO, PADRAO


@dag(
    schedule="*/15 * * * *",
    start_date=INICIO,
    catchup=False,
    max_active_runs=1,
    default_args={**PADRAO, "retries": 0},
    tags=["streaming", "custo"],
    doc_md=__doc__,
)
def streaming_janela():
    @task.branch
    def decidir() -> str | None:
        from foota import janela
        from foota.gcp import cliente_bigquery, job_dataflow_ativo
        from google.cloud import bigquery

        config = bigquery.QueryJobConfig(
            query_parameters=[
                bigquery.ArrayQueryParameter(
                    "ligas", "STRING", list(LIGAS_AO_VIVO)
                )
            ]
        )
        consulta = cliente_bigquery().query(
            janela.consulta_inicios(), job_config=config
        )
        inicios = [linha["kickoff_utc"] for linha in consulta.result()]
        ativo = job_dataflow_ativo()
        quem = janela.ligado_por(dict(ativo.labels)) if ativo else None
        aberta = janela.aberta(inicios, datetime.now(UTC))
        acao = janela.acao(aberta, quem)
        estado = "aberta" if aberta else "fechada"
        print(
            f"{len(inicios)} jogos nas 6 h em volta de agora; janela {estado}"
            f"; job ativo: {quem or 'nenhum'}; ação: {acao}"
        )
        # None pula as duas tasks: nada a fazer
        return {"ligar": "ligar", "desligar": "desligar"}.get(acao)

    @task
    def ligar() -> str:
        from foota.gcp import api_min_instancias, ligar_dataflow

        job = ligar_dataflow("janela")
        api_min_instancias(1)
        return job

    @task
    def desligar() -> str | None:
        from foota.gcp import api_min_instancias, drenar_dataflow

        job = drenar_dataflow()
        api_min_instancias(0)
        return job

    decidir() >> [ligar(), desligar()]


streaming_janela()
