"""Integridade dos DAGs: roda dentro da imagem do Airflow (testar_dags.sh)."""

from __future__ import annotations

from pathlib import Path

import pytest
from airflow.dag_processing.dagbag import DagBag


DAGS = Path(__file__).resolve().parent.parent / "dags"
ESPERADOS = {
    "coleta_ao_vivo",
    "coleta_noticias",
    "stats_diario",
    "disparar_eventos",
    "saude",
    "dataflow_liga_desliga",
    "streaming_janela",
    "batch_diario",
    "treino_semanal",
    "monitoramento_modelo",
}


@pytest.fixture(scope="module")
def bag() -> DagBag:
    return DagBag(dag_folder=str(DAGS))


def test_dags_carregam_sem_erro(bag):
    assert bag.import_errors == {}
    assert set(bag.dag_ids) == ESPERADOS


def test_todo_dag_alerta_na_falha(bag):
    for dag in bag.dags.values():
        for t in dag.tasks:
            assert t.on_failure_callback, f"{dag.dag_id}.{t.task_id}"


def test_saude_checa_o_atraso_depois_do_dataflow(bag):
    dag = bag.dags["saude"]
    assert dag.get_task("atraso_predicao").upstream_task_ids == {"dataflow"}


def test_nenhum_dag_recupera_execucoes_passadas(bag):
    for dag in bag.dags.values():
        assert dag.catchup is False, dag.dag_id


def test_batch_avisa_so_depois_que_a_plataforma_carregou(bag):
    dag = bag.dags["batch_diario"]
    antes = {t: dag.get_task(t).upstream_task_ids for t in dag.task_ids}
    assert antes["atualizar"] == {"versao_anterior"}
    assert "atualizar" in antes["versao_nova"]
    assert antes["plataforma_carregou"] == {"versao_nova"}
    assert "plataforma_carregou" in antes["avisar_time"]
    assert dag.get_task("atualizar").retries == 0


def _args(operador) -> list[str]:
    return operador.overrides["container_overrides"][0]["args"]


def test_batch_repreve_com_a_gold_nova_em_paralelo_ao_aviso(bag):
    dag = bag.dags["batch_diario"]
    antes = {t: dag.get_task(t).upstream_task_ids for t in dag.task_ids}
    assert _args(dag.get_task("atualizar")) == ["dados"]
    assert antes["exportada_em"] == {"versao_nova"}
    assert antes["api_recarregou"] == {"exportada_em"}
    assert antes["repredizer"] == {"api_recarregou"}
    assert _args(dag.get_task("repredizer")) == ["repredizer"]
    # a repredição não segura o aviso dos dados, que já estão no ar
    assert "repredizer" not in dag.get_task("avisar_time").upstream_list
    assert not dag.get_task("repredizer").downstream_task_ids


def test_batch_emite_o_ativo_que_dispara_o_monitoramento(bag):
    emite = {
        a.uri for a in bag.dags["batch_diario"].get_task("versao_nova").outlets
    }
    monitor = bag.dags["monitoramento_modelo"]
    assert emite == {"gs://foota-toota-505511/_manifest.json"}
    assert list(monitor.timetable.asset_condition.objects) == list(
        bag.dags["batch_diario"].get_task("versao_nova").outlets
    )


def test_noticias_sao_resumidas_logo_depois_da_coleta(bag):
    dag = bag.dags["coleta_noticias"]
    assert dag.schedule == "0 6 * * *"
    resumos = dag.get_task("resumos")
    assert resumos.upstream_task_ids == {"noticias"}
    assert resumos.job_name == "foota-toota-resumos"


def test_stats_diario_roda_antes_do_batch_e_sem_retry(bag):
    dag = bag.dags["stats_diario"]
    assert dag.schedule == "0 7 * * *"
    assert dag.get_task("estatisticas").retries == 0


def test_janela_do_streaming_decide_antes_de_ligar_ou_desligar(bag):
    dag = bag.dags["streaming_janela"]
    assert dag.schedule == "*/15 * * * *"
    decidir = dag.get_task("decidir")
    assert decidir.downstream_task_ids == {"ligar", "desligar"}
    assert all(dag.get_task(t).retries == 0 for t in ("ligar", "desligar"))


def test_treino_semanal_roda_depois_do_batch_e_sem_retry(bag):
    dag = bag.dags["treino_semanal"]
    # segunda 10:00 UTC: o batch_diario das 09:00 já atualizou a gold
    assert dag.schedule == "0 10 * * 1"
    assert dag.get_task("retreino").retries == 0


def test_treino_espera_a_gold_do_dia_e_repreve_depois(bag):
    dag = bag.dags["treino_semanal"]
    antes = {t: dag.get_task(t).upstream_task_ids for t in dag.task_ids}
    assert antes["retreino"] == {"gold_do_dia", "argumentos"}
    assert antes["fim_do_retreino"] == {"retreino"}
    assert antes["api_recarregou"] == {"fim_do_retreino"}
    assert antes["repredizer"] == {"api_recarregou"}
    assert _args(dag.get_task("repredizer")) == ["repredizer"]
    assert dag.params["ligas"] == []


def test_monitoramento_dispara_o_treino_so_das_ligas_degradadas(bag):
    dag = bag.dags["monitoramento_modelo"]
    retreinar = dag.get_task("retreinar")
    assert retreinar.trigger_dag_id == "treino_semanal"
    assert retreinar.upstream_task_ids == {"decidir"}
    assert dag.get_task("decidir").upstream_task_ids == {"desempenho"}


def test_monitoramento_agendado_usa_as_regras_de_producao(bag):
    # o ativo dispara sem conf: os padrões são os valores de foota.config
    params = bag.dags["monitoramento_modelo"].params
    assert params["forcar_ligas"] == []
    assert params["minimo"] == 50
    assert params["z_limite"] == 2.33
    assert params["ignorar_intervalo"] is False
