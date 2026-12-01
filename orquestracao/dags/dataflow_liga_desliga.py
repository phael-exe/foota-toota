"""Liga ou desliga o streaming à mão (a demo, um replay).

- `ligar`: sobe o job `foota-toota-partidas` a partir do Flex Template (se já
  não estiver rodando) e deixa a API do modelo com uma instância quente
  (min-instances=1), para a primeira predição não esperar o cold start;
- `desligar`: drena o job (termina o que já leu e encerra) e volta a API para
  min-instances=0. Desligado, os eventos esperam na assinatura por até 7 dias.

Fora daqui, o `streaming_janela` liga e desliga sozinho na janela dos jogos.
Um job ligado aqui leva o rótulo `ligado_por=manual`, e a janela não o
desliga: quem ligou à mão desliga à mão.
"""

from __future__ import annotations

from airflow.sdk import Param, dag, task
from foota.padrao import INICIO, PADRAO


@dag(
    schedule=None,
    start_date=INICIO,
    catchup=False,
    max_active_runs=1,
    default_args={**PADRAO, "retries": 0},
    tags=["streaming", "custo"],
    doc_md=__doc__,
    params={"acao": Param("ligar", enum=["ligar", "desligar"])},
)
def dataflow_liga_desliga():
    @task.branch
    def escolher(params=None) -> str:
        if params["acao"] == "ligar":
            return "iniciar_dataflow"
        return "drenar_dataflow"

    @task
    def iniciar_dataflow() -> str:
        from foota.gcp import ligar_dataflow

        return ligar_dataflow("manual")

    @task
    def drenar_dataflow() -> str | None:
        from foota.gcp import drenar_dataflow as drenar

        return drenar()

    @task(trigger_rule="none_failed_min_one_success")
    def api_min_instancias(params=None) -> int:
        from foota.gcp import api_min_instancias as escalar

        return escalar(1 if params["acao"] == "ligar" else 0)

    caminho = escolher()
    ligar, desligar = iniciar_dataflow(), drenar_dataflow()
    caminho >> [ligar, desligar]
    [ligar, desligar] >> api_min_instancias()


dataflow_liga_desliga()
