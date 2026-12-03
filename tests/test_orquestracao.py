"""Regras de decisão dos DAGs (orquestracao/dags/foota/), sem Airflow."""

from __future__ import annotations

import math
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest


DAGS = Path(__file__).resolve().parent.parent / "orquestracao" / "dags"
sys.path.insert(0, str(DAGS))

from foota import alerta, ao_vivo, publicacao, replay, saude  # noqa: E402


AGORA = datetime(2026, 11, 12, 15, 0, tzinfo=UTC)
JANELA = timedelta(minutes=30)


# --- replay -----------------------------------------------------------------


def test_argumentos_do_replay_apontam_o_arquivo_da_competicao():
    assert replay.argumentos_replay("PL", 2026, "10-11", 0.5) == [
        "python",
        "producer.py",
        "replay",
        "--arquivo",
        "gs://foota-toota-505511-raw/bronze/football_data_org/"
        "competition=PL/matches.jsonl",
        "--temporada",
        "2026",
        "--rodadas",
        "10-11",
        "--intervalo",
        "0.5",
    ]


def test_rodadas_validas_saem_sem_espacos():
    assert replay.validar_rodadas(" 28-30,32 ") == "28-30,32"


@pytest.mark.parametrize("texto", ["31;rm", "", "a-b", "31-", "-3", "1,,2"])
def test_rodadas_malformadas_sao_recusadas(texto):
    with pytest.raises(ValueError, match="rodadas"):
        replay.validar_rodadas(texto)


def test_competicao_desconhecida_e_recusada():
    with pytest.raises(ValueError, match="XYZ"):
        replay.consulta_primeira_test("XYZ")
    with pytest.raises(ValueError, match="XYZ"):
        replay.argumentos_replay("XYZ", 2026, "1", 0.5)


def test_consulta_da_primeira_temporada_de_test():
    sql = replay.consulta_primeira_test("BSA")
    assert "`pdm-bia-505511.gold.match_training_brasileirao`" in sql
    assert "split_set = 'TEST'" in sql


def test_temporada_de_treino_e_recusada():
    with pytest.raises(ValueError, match="TEST começa em 2025"):
        replay.checar_fora_da_amostra("BSA", 2024, 2025)
    replay.checar_fora_da_amostra("BSA", 2025, 2025)
    replay.checar_fora_da_amostra("BSA", 2026, 2025)


def test_sem_test_recusa():
    with pytest.raises(ValueError, match="sem TEST"):
        replay.checar_fora_da_amostra("PL", 2026, None)


def test_overrides_no_formato_do_cloud_run():
    assert replay.overrides(["a", "b"]) == {
        "container_overrides": [{"args": ["a", "b"]}]
    }


# --- saúde ------------------------------------------------------------------


def test_api_lenta_mas_ok_nao_e_problema():
    corpo = {
        "ligas": {"BSA": {"motivo": None}, "PL": {"motivo": "sem_campeao"}}
    }
    assert saude.problema_api(200, corpo) is None


def test_api_fora_ou_vazia_e_problema():
    assert saude.problema_api(503, None) == "/health respondeu 503"
    assert saude.problema_api(200, {"ligas": {}}) == (
        "a API não carregou nenhuma liga"
    )
    assert saude.problema_api(200, None) == "a API não carregou nenhuma liga"


def _execucao(nome, minutos_atras, falhou, job="foota-toota-coletor"):
    fim = AGORA - timedelta(minutes=minutos_atras)
    return {"job": job, "nome": nome, "fim": fim, "falhou": falhou}


def test_falha_recente_conta_mesmo_com_sucesso_depois():
    execucoes = [_execucao("c-1", 10, True), _execucao("c-2", 5, False)]
    assert saude.falhas_de_execucao(execucoes, AGORA, JANELA) == [
        "foota-toota-coletor: execução c-1 falhou às 14:50 UTC"
    ]


def test_falha_fora_da_janela_nao_conta():
    execucoes = [_execucao("c-1", 31, True), _execucao("c-2", 5, False)]
    assert saude.falhas_de_execucao(execucoes, AGORA, JANELA) == []


def test_execucao_em_andamento_nao_conta():
    execucoes = [{"job": "j", "nome": "c-3", "fim": None, "falhou": False}]
    assert saude.falhas_de_execucao(execucoes, AGORA, JANELA) == []


def _job(estado, horas_inicio, horas_fim=None):
    fim = None if horas_fim is None else AGORA - timedelta(hours=horas_fim)
    return {
        "estado": estado,
        "inicio": AGORA - timedelta(hours=horas_inicio),
        "fim": fim,
    }


def test_dataflow_drenado_nao_e_problema():
    jobs = [_job("JOB_STATE_DRAINED", 3, 2)]
    assert saude.estado_dataflow(jobs, AGORA, JANELA) == (None, None)
    assert saude.estado_dataflow([], AGORA, JANELA) == (None, None)


def test_dataflow_rodando_devolve_o_inicio():
    jobs = [_job("JOB_STATE_DRAINED", 30, 29), _job("JOB_STATE_RUNNING", 1)]
    inicio = AGORA - timedelta(hours=1)
    assert saude.estado_dataflow(jobs, AGORA, JANELA) == (inicio, None)


def test_dataflow_que_falhou_agora_e_problema():
    jobs = [_job("JOB_STATE_RUNNING", 5), _job("JOB_STATE_FAILED", 1, 0.1)]
    inicio, problema = saude.estado_dataflow(jobs, AGORA, JANELA)
    assert inicio is None
    assert problema == "o job do Dataflow falhou às 14:54 UTC"


def test_dataflow_que_falhou_ha_tempo_nao_e_problema():
    jobs = [_job("JOB_STATE_FAILED", 5, 4)]
    assert saude.estado_dataflow(jobs, AGORA, JANELA) == (None, None)


def test_atraso_so_com_pendentes():
    assert saude.problema_atraso(0, None, 10) is None
    assert saude.problema_atraso(3, AGORA, 10) == (
        "3 eventos de jogo agendado sem predição há mais de 10 min "
        "(o mais antigo publicado às 15:00 UTC)"
    )


def test_consulta_de_atraso_usa_o_projeto():
    sql = saude.consulta_atraso()
    assert "PROJECT" not in sql
    assert "`pdm-bia-505511.stream.eventos_brutos`" in sql
    assert "@desde" in sql
    assert "@limite_min" in sql


# --- alerta -----------------------------------------------------------------


def test_entrada_do_alerta():
    entrada = alerta.entrada_alerta("saude", "api_modelo", "r1", 2, "boom")
    assert entrada == {
        "dag_id": "saude",
        "task_id": "api_modelo",
        "run_id": "r1",
        "tentativa": 2,
        "erro": "boom",
        "mensagem": "saude.api_modelo falhou: boom",
    }


# --- publicação para a plataforma ---------------------------------------------


def manifesto(versao: str, **linhas: int) -> dict:
    return {
        "version": versao,
        "exported_at": "2026-11-14T09:20:00+00:00",
        "files": [
            {"path": f"{caminho.replace('__', '/')}.{ext}", "rows": n}
            for caminho, n in linhas.items()
            for ext in ("parquet", "csv")
        ],
    }


def test_versao_do_manifesto():
    assert publicacao.versao_do_manifesto({"version": "20261114T092000Z"}) == (
        "20261114T092000Z"
    )


@pytest.mark.parametrize("corpo", [{}, {"version": ""}, None, []])
def test_manifesto_sem_versao_e_recusado(corpo):
    with pytest.raises(ValueError, match="version"):
        publicacao.versao_do_manifesto(corpo)


def test_versao_que_a_plataforma_carregou():
    corpo = {"versao": "20261114T092000Z", "exportada_em": "x"}
    corpo["amostra"] = False
    assert publicacao.versao_da_plataforma(corpo) == "20261114T092000Z"


@pytest.mark.parametrize(
    "corpo",
    [None, {}, {"detail": "Not Found"}, {"versao": "v", "amostra": True}],
)
def test_plataforma_sem_versao_ou_na_amostra_nao_conta(corpo):
    assert publicacao.versao_da_plataforma(corpo) is None


def test_exportacao_recente_nao_e_problema():
    exportada = AGORA - timedelta(hours=20)
    assert (
        publicacao.problema_exportacao(exportada, AGORA, timedelta(hours=36))
        is None
    )


def test_exportacao_velha_e_problema_com_a_idade():
    exportada = datetime(2026, 10, 19, 12, 31, tzinfo=UTC)
    problema = publicacao.problema_exportacao(
        exportada, AGORA, timedelta(hours=36)
    )
    assert problema is not None
    assert "24 dias" in problema
    assert "19/10" in problema


def test_aviso_lista_so_o_que_a_plataforma_le_e_mudou():
    antigo = manifesto(
        "20261019T123136Z",
        silver__matches=29655,
        gold__predictions=0,
        silver__news_articles=9020,
        silver__teams=316,
        silver__transfers=175165,
    )
    novo = manifesto(
        "20261114T092000Z",
        silver__matches=29810,
        gold__predictions=51,
        silver__news_articles=12400,
        silver__teams=316,
        silver__transfers=175900,
    )
    texto = publicacao.resumo_aviso(antigo, novo, "https://plataforma")
    assert "14/11/2026 06:20 (Brasília)" in texto
    assert "20261114T092000Z" in texto
    assert "silver/matches: 29.655 → 29.810 (+155)" in texto
    assert "gold/predictions: 0 → 51 (+51)" in texto
    assert "silver/news_articles: 9.020 → 12.400 (+3.380)" in texto
    # sem mudança, ou fora do que a plataforma lê, não entra
    assert "silver/teams" not in texto
    assert "transfers" not in texto
    assert ".csv" not in texto
    assert "https://plataforma" in texto


def test_aviso_sem_versao_anterior_ou_sem_mudanca():
    novo = manifesto("20261114T092000Z", silver__matches=10)
    assert "silver/matches: 10" in publicacao.resumo_aviso(None, novo, "u")
    igual = publicacao.resumo_aviso(novo, novo, "u")
    assert "nenhuma tabela mudou de tamanho" in igual


def test_coletor_e_replay_cobrem_toda_liga_com_modelo_na_api():
    # O coletor ao vivo publica as competições que a API sabe prever, e o
    # replay confere o split do treino na fatia da gold da mesma liga
    from foota.config import COMPETICOES_AO_VIVO, LIGAS_AO_VIVO, TABELA_SPLIT

    sys.path.insert(0, str(DAGS.parent.parent / "modelo"))
    import api

    codigos = {liga.competicao: liga for liga in api.LIGAS.values()}
    assert set(COMPETICOES_AO_VIVO) == set(codigos)
    assert set(TABELA_SPLIT) == set(codigos)
    assert set(LIGAS_AO_VIVO) == set(api.LIGAS)
    for codigo, liga in codigos.items():
        fatia = liga.gold.removeprefix("gold/match_features_")
        fatia = fatia.removesuffix(".parquet")
        assert TABELA_SPLIT[codigo] == f"gold.match_training_{fatia}"


# --- janela do streaming ----------------------------------------------------


def test_janela_abre_uma_hora_antes_e_fecha_tres_horas_depois_do_inicio():
    from foota import janela

    inicio = datetime(2026, 12, 2, 22, 0, tzinfo=UTC)
    antes, depois = timedelta(hours=1), timedelta(hours=3)

    assert not janela.aberta([inicio], inicio - antes - timedelta(minutes=1))
    assert janela.aberta([inicio], inicio - antes)
    assert janela.aberta([inicio], inicio + depois)
    assert not janela.aberta([inicio], inicio + depois + timedelta(minutes=1))
    assert not janela.aberta([], inicio)
    # qualquer jogo basta
    outro = inicio + timedelta(hours=5)
    assert janela.aberta([inicio, outro], outro)


@pytest.mark.parametrize(
    ("aberta", "ligado_por", "acao"),
    [
        (True, None, "ligar"),
        (True, "janela", "nada"),
        (True, "manual", "nada"),
        (False, "janela", "desligar"),
        # quem ligou à mão (a demo, um replay) desliga à mão
        (False, "manual", "nada"),
        (False, None, "nada"),
    ],
)
def test_acao_da_janela(aberta, ligado_por, acao):
    from foota import janela

    assert janela.acao(aberta, ligado_por) == acao


def test_job_sem_rotulo_conta_como_ligado_a_mao():
    from foota import janela

    assert janela.ligado_por({"projeto": "foota-toota"}) == "manual"
    assert janela.ligado_por({"ligado_por": "janela"}) == "janela"


def test_consulta_da_janela_olha_jogos_nao_encerrados_das_ligas_ao_vivo():
    from foota import janela

    sql = janela.consulta_inicios()
    assert "`pdm-bia-505511.gold.partidas_atual`" in sql
    assert "league_id IN UNNEST(@ligas)" in sql
    assert "status IN ('scheduled', 'in_play')" in sql
    # a consulta traz uma folga; a janela exata é a de foota.janela
    folga = timedelta(hours=6)
    assert max(janela.ANTES, janela.DEPOIS) < folga


# --- ciclo do modelo ----------------------------------------------------------


def test_plataforma_em_dia_aceita_a_versao_da_repredicao():
    assert publicacao.plataforma_em_dia("20261202T092400Z", "20261202T092400Z")
    # a repredição reexporta o manifesto logo depois: versão mais nova vale
    assert publicacao.plataforma_em_dia("20261202T094000Z", "20261202T092400Z")
    assert not publicacao.plataforma_em_dia(
        "20261201T092400Z", "20261202T092400Z"
    )
    assert not publicacao.plataforma_em_dia(None, "20261202T092400Z")


def test_recarga_da_api_so_depois_do_prazo():
    from foota import modelo

    prazo = timedelta(minutes=11)
    assert not modelo.recarga_concluida(
        AGORA, AGORA + timedelta(minutes=10), prazo
    )
    assert modelo.recarga_concluida(AGORA, AGORA + prazo, prazo)


def test_recarga_da_api_cobre_o_intervalo_de_releitura_dela():
    from foota.config import RECARGA_API

    sys.path.insert(0, str(DAGS.parent.parent / "modelo"))
    import api

    assert RECARGA_API.total_seconds() > api.Config().recarregar_s


def test_gold_fresca_para_o_treino():
    from foota import modelo

    doze = timedelta(hours=12)
    assert modelo.gold_fresca(AGORA - timedelta(hours=1), AGORA, doze)
    assert not modelo.gold_fresca(AGORA - timedelta(hours=25), AGORA, doze)


def test_ligas_do_retreino_validadas_sem_repeticao():
    from foota import modelo

    assert modelo.ligas_validas(None) == []
    assert modelo.ligas_validas([]) == []
    assert modelo.ligas_validas("epl") == ["epl"]
    assert modelo.ligas_validas(["epl", "serie_a", "epl"]) == ["epl", "serie_a"]
    with pytest.raises(ValueError, match="belgian_pro_league"):
        modelo.ligas_validas(["epl", "belgian_pro_league"])
    with pytest.raises(ValueError, match="lista"):
        modelo.ligas_validas(3)


def test_argumentos_do_treino_no_formato_do_cloud_run():
    from foota import modelo

    assert modelo.overrides(modelo.argumentos_treino([])) is None
    assert modelo.overrides(modelo.argumentos_treino(["epl"])) == {
        "container_overrides": [{"args": ["--ligas", "epl"]}]
    }


def test_ligas_do_retreino_sao_as_do_treinar_py():
    from foota.config import LIGAS_AO_VIVO

    sys.path.insert(0, str(DAGS.parent.parent / "modelo"))
    import api

    assert set(LIGAS_AO_VIVO) == set(api.LIGAS)


def _jogo(p, real, liga="epl", versao="4"):
    return {
        "league_id": liga,
        "model_version": versao,
        "prob_home": p[0],
        "prob_draw": p[1],
        "prob_away": p[2],
        "real_outcome": real,
    }


def test_modelo_calibrado_tem_z_perto_de_zero():
    from foota import modelo

    # 100 jogos com p = (0.5, 0.3, 0.2) e resultados exatamente nessa proporção
    jogos = (
        [_jogo((0.5, 0.3, 0.2), "home")] * 50
        + [_jogo((0.5, 0.3, 0.2), "draw")] * 30
        + [_jogo((0.5, 0.3, 0.2), "away")] * 20
    )
    m = modelo.avaliar(jogos)
    assert m["n"] == 100
    assert m["versao"] == "4"
    assert m["log_loss"] == pytest.approx(m["log_loss_esperada"])
    assert abs(m["z"]) < 1e-9
    assert m["acuracia"] == 0.5
    assert modelo.motivo_degradacao(m, 50, 2.33) is None


def test_modelo_confiante_e_errado_degrada_pelo_z():
    from foota import modelo

    # o modelo dá 70% ao mandante, e o mandante ganha só um terço
    jogos = (
        [_jogo((0.7, 0.2, 0.1), "home")] * 20
        + [_jogo((0.7, 0.2, 0.1), "draw")] * 20
        + [_jogo((0.7, 0.2, 0.1), "away")] * 20
    )
    m = modelo.avaliar(jogos)
    assert m["z"] > 2.33
    motivo = modelo.motivo_degradacao(m, 50, 2.33)
    assert motivo is not None and "z" in motivo


def test_modelo_pior_que_as_frequencias_degrada():
    from foota import modelo

    # calibrado contra si mesmo (z baixo), mas sem informação: 1/3 em tudo
    # quando o mandante ganha metade dos jogos. Em 100 jogos a diferença ainda
    # cabe no acaso; em 400, não
    proporcao = [("home", 2), ("draw", 1), ("away", 1)]

    def jogos(vezes):
        return [
            _jogo((0.34, 0.33, 0.33), real)
            for real, peso in proporcao
            for _ in range(peso * vezes)
        ]

    poucos = modelo.avaliar(jogos(25))
    assert poucos["log_loss"] > poucos["log_loss_frequencias"]
    assert modelo.motivo_degradacao(poucos, 50, 2.33) is None
    muitos = modelo.avaliar(jogos(100))
    assert muitos["z"] < 2.33
    assert muitos["z_frequencias"] > 2.33
    motivo = modelo.motivo_degradacao(muitos, 50, 2.33)
    assert motivo is not None
    assert "frequências" in motivo


def test_poucos_jogos_nao_julgam_o_modelo():
    from foota import modelo

    jogos = [_jogo((0.9, 0.05, 0.05), "away")] * 10
    m = modelo.avaliar(jogos)
    assert m["z"] > 2.33
    assert modelo.motivo_degradacao(m, 50, 2.33) is None
    assert modelo.avaliar([]) == {"n": 0}
    assert modelo.motivo_degradacao({"n": 0}, 50, 2.33) is None


def test_probabilidades_sao_normalizadas_e_sem_zero():
    from foota import modelo

    # arredondamento da API e um zero exato não quebram o log
    m = modelo.avaliar([_jogo((0.6, 0.4, 0.0), "away")] * 3)
    assert math.isfinite(m["log_loss"])


def test_avaliacao_separa_as_ligas():
    from foota import modelo

    jogos = [_jogo((0.5, 0.3, 0.2), "home", "epl")] * 2 + [
        _jogo((0.5, 0.3, 0.2), "draw", "serie_a")
    ]
    metricas = modelo.avaliar_ligas(jogos)
    assert {liga: m["n"] for liga, m in metricas.items()} == {
        "epl": 2,
        "serie_a": 1,
    }


def test_retreino_por_desempenho_respeita_o_intervalo():
    from foota import modelo

    semana = timedelta(days=7)
    motivos = {"epl": "z", "serie_a": "z", "la_liga": "z"}
    ultimos = {
        "epl": AGORA - timedelta(days=2),
        "serie_a": AGORA - timedelta(days=8),
    }
    assert modelo.decidir_retreino(motivos, ultimos, AGORA, semana) == (
        ["la_liga", "serie_a"],
        ["epl"],
    )
    assert modelo.decidir_retreino({}, ultimos, AGORA, semana) == ([], [])


def test_variable_dos_retreinos_ida_e_volta():
    from foota import modelo

    ultimos = {"epl": AGORA, "serie_a": AGORA - timedelta(days=1)}
    texto = modelo.gravar_ultimos_retreinos(ultimos)
    assert modelo.ler_ultimos_retreinos(texto) == ultimos
    # ausente ou estragada: nenhum retreino conhecido
    assert modelo.ler_ultimos_retreinos(None) == {}
    assert modelo.ler_ultimos_retreinos("não é json") == {}
    assert modelo.ler_ultimos_retreinos('{"epl": 3}') == {}


def test_consulta_de_desempenho_julga_so_o_campeao_antes_do_jogo():
    from foota import modelo

    sql = modelo.consulta_desempenho()
    assert "`pdm-bia-505511.gold.predicoes_avaliadas`" in sql
    assert "prevista_antes_do_jogo" in sql
    assert "real_outcome IS NOT NULL" in sql
    assert "mode IN ('live', 'lote')" in sql
    assert "c.versao = u.model_version" in sql
    assert "<= @jogos" in sql
    assert "league_id IN UNNEST(@ligas)" in sql


def test_ligas_forcadas_entram_sem_trocar_o_motivo_real():
    from foota import modelo

    motivos = modelo.com_forcadas({"epl": "z alto"}, ["epl", "serie_a"])
    assert motivos == {"epl": "z alto", "serie_a": modelo.FORCADA}
    assert modelo.com_forcadas({}, []) == {}


def test_ligas_isentas_nao_esperam_o_intervalo():
    from foota import modelo

    semana = timedelta(days=7)
    ultimos = {"epl": AGORA - timedelta(days=1)}
    motivos = {"epl": modelo.FORCADA}
    assert modelo.decidir_retreino(motivos, ultimos, AGORA, semana) == (
        [],
        ["epl"],
    )
    assert modelo.decidir_retreino(
        motivos, ultimos, AGORA, semana, ["epl"]
    ) == (["epl"], [])


def test_demonstracao_nao_entra_na_variable_do_intervalo():
    from foota import modelo

    disparar = ["epl", "serie_a"]
    # só a degradação de verdade segura o próximo retreino da liga
    assert modelo.a_registrar(disparar, ["serie_a"], False) == ["epl"]
    assert modelo.a_registrar(disparar, [], True) == []
    assert modelo.a_registrar(disparar, [], False) == disparar


# --- ao vivo ------------------------------------------------------------------


def test_ao_vivo_vira_o_json_que_a_plataforma_le():
    import json

    linhas = [
        {
            "match_id": "fduk_E0_1",
            "league_id": "epl",
            "status": "in_play",
            "score_home": 1,
            "score_away": 0,
            "atualizado_em": AGORA - timedelta(minutes=3),
        },
        {
            "match_id": "fdorg_2",
            "league_id": "epl",
            "status": "scheduled",
            "score_home": None,
            "score_away": None,
            "atualizado_em": AGORA - timedelta(hours=1),
        },
        # um status que a silver não conhece fica de fora
        {
            "match_id": "fdorg_3",
            "league_id": "epl",
            "status": "suspended",
            "score_home": None,
            "score_away": None,
            "atualizado_em": AGORA,
        },
    ]
    doc = json.loads(ao_vivo.documento(linhas, AGORA))
    assert doc["gerado_em"] == "2026-11-12T15:00:00+00:00"
    assert [p["match_id"] for p in doc["partidas"]] == ["fduk_E0_1", "fdorg_2"]
    assert doc["partidas"][0] == {
        "match_id": "fduk_E0_1",
        "league_id": "epl",
        "status": "in_play",
        "score_home": 1,
        "score_away": 0,
        "atualizado_em": "2026-11-12T14:57:00+00:00",
    }
    assert doc["partidas"][1]["score_home"] is None


def test_ao_vivo_le_a_view_no_projeto_e_grava_ao_lado_do_manifesto():
    assert "`p.gold.partidas_ao_vivo`" in ao_vivo.consulta("p")
    assert ao_vivo.ARQUIVO == "ao_vivo/partidas.json"
