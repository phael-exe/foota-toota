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
