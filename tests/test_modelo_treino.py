"""Treino e registro dos modelos (modelo/treinar.py)."""

from __future__ import annotations

import importlib.util
import json
import math
import random
import sys
from pathlib import Path

import pytest


MODELO = Path(__file__).resolve().parent.parent / "modelo"


def _modulo(nome: str):
    spec = importlib.util.spec_from_file_location(nome, MODELO / f"{nome}.py")
    assert spec is not None and spec.loader is not None
    modulo = importlib.util.module_from_spec(spec)
    sys.modules[nome] = modulo
    spec.loader.exec_module(modulo)
    return modulo


sys.path.insert(0, str(MODELO))
import api  # noqa: E402


treinar = _modulo("treinar")

BSA = api.LIGAS["brasileirao_serie_a"]
PAI = "projects/p/locations/us-central1/models/9"
BUSCA = {"grade": {"max_depth": (2,), "learning_rate": (0.1,)}, "maximo": 30}


def linha(split="TRAIN", resultado="home", historico=True, forca=0.0):
    features = dict.fromkeys(api.FEATURES, 1.0)
    features["diff_avg_points_season"] = forca
    return {
        "split_set": split,
        "label_outcome": resultado,
        "has_full_history": historico,
        **features,
    }


def temporada(split: str, n: int, semente: int) -> list[dict]:
    """Partidas em que a diferença de pontos decide quase sempre."""
    sorteio = random.Random(semente)
    linhas = []
    for _ in range(n):
        forca = sorteio.uniform(-2, 2)
        if abs(forca) < 0.3:
            resultado = "draw"
        else:
            resultado = "home" if forca > 0 else "away"
        if sorteio.random() < 0.1:
            resultado = sorteio.choice(api.CLASSES)
        linhas.append(linha(split, resultado, forca=forca))
    return linhas


GOLD = (
    temporada("TRAIN", 600, 1)
    + temporada("EVAL", 150, 2)
    + temporada("TEST", 150, 3)
)


class Uniforme:
    """Um campeão que não sabe nada: 1/3 para cada resultado."""

    classes_ = ("away", "draw", "home")

    def predict_proba(self, x):
        return [[1 / 3] * 3 for _ in x]


# --- treino -----------------------------------------------------------------


def test_separar_deixa_so_historico_completo_e_resultado():
    conjuntos = treinar.separar(
        [
            linha("TRAIN", "home"),
            linha("TRAIN", "away", historico=False),
            linha("TEST", None),
            linha("PREDICT", None),
            linha("EVAL", "draw", forca=0.5),
        ]
    )

    assert [len(c.y) for c in conjuntos.values()] == [1, 1, 0]
    indice = api.FEATURES.index("diff_avg_points_season")
    assert conjuntos["EVAL"].x[0][indice] == 0.5


def test_metricas():
    m = treinar.metricas(
        ["home", "away"],
        [
            {"home": 0.5, "draw": 0.3, "away": 0.2},
            {"home": 0.2, "draw": 0.3, "away": 0.5},
        ],
    )

    assert m["n"] == 2
    assert m["acuracia"] == 1.0
    assert m["log_loss"] == pytest.approx(-math.log(0.5))
    assert m["brier"] == pytest.approx(0.38)


@pytest.mark.parametrize(
    ("modelo", "campeao", "reprovacoes"),
    [
        ({"acuracia": 0.50, "log_loss": 1.00}, None, 0),
        ({"acuracia": 0.40, "log_loss": 1.00}, None, 1),
        ({"acuracia": 0.50, "log_loss": 1.10}, None, 1),
        ({"acuracia": 0.50, "log_loss": 1.00}, {"log_loss": 0.99}, 1),
        ({"acuracia": 0.50, "log_loss": 1.00}, {"log_loss": 1.01}, 0),
    ],
)
def test_decidir(modelo, campeao, reprovacoes):
    motivos = treinar.decidir(modelo, 0.45, {"log_loss": 1.05}, campeao)

    assert len(motivos) == reprovacoes


def test_treinar_liga_aprova_modelo_que_bate_baselines_e_campeao():
    estimador, relatorio = treinar.treinar_liga(
        BSA, GOLD, lambda liga: ("1", Uniforme(), api.FEATURES), **BUSCA
    )

    assert api.validar(estimador) is estimador
    assert relatorio["partidas"] == {"TRAIN": 600, "EVAL": 150, "TEST": 150}
    assert 1 <= relatorio["hiperparametros"]["max_iter"] <= 30
    teste = relatorio["teste"]
    assert teste["campeao"]["versao"] == "1"
    assert teste["modelo"]["log_loss"] < teste["campeao"]["log_loss"]
    assert relatorio["aprovado"], relatorio["motivos"]


def test_treinar_liga_reprova_quem_nao_bate_o_campeao():
    campeao, _ = treinar.treinar_liga(BSA, GOLD, lambda liga: None, **BUSCA)

    _, relatorio = treinar.treinar_liga(
        BSA, GOLD, lambda liga: ("4", campeao, api.FEATURES), **BUSCA
    )

    # O mesmo modelo empata com o campeão: empate não promove
    assert not relatorio["aprovado"]
    assert "campeão" in relatorio["motivos"][0]


def test_campeao_e_avaliado_com_as_features_dele():
    class DuasFeatures(Uniforme):
        def __init__(self) -> None:
            self.larguras: list = []

        def predict_proba(self, x):
            self.larguras += [len(linha) for linha in x]
            return super().predict_proba(x)

    campeao = DuasFeatures()
    nomes = ("home_rest_days", "away_rest_days")

    treinar.treinar_liga(BSA, GOLD, lambda liga: ("1", campeao, nomes), **BUSCA)

    assert campeao.larguras and set(campeao.larguras) == {2}


def test_escolhe_as_features_pela_log_loss_em_eval():
    # Nas linhas de teste, só diff_avg_points_season decide o resultado; o
    # descanso é constante e não ensina nada
    candidatas = {
        "descanso": ("home_rest_days", "away_rest_days"),
        "forca": ("diff_avg_points_season", "home_rest_days"),
    }

    estimador, relatorio = treinar.treinar_liga(
        BSA, GOLD, lambda liga: None, candidatas=candidatas, **BUSCA
    )

    assert relatorio["conjunto"] == "forca"
    assert relatorio["features"] == list(candidatas["forca"])
    perdas = relatorio["candidatas"]
    assert set(perdas) == {"descanso", "forca"}
    assert perdas["forca"] < perdas["descanso"]
    assert relatorio["log_loss_eval"] == perdas["forca"]
    assert api.validar(estimador, candidatas["forca"]) is estimador


def test_candidatas_de_producao_incluem_o_modelo_atual_e_o_elo():
    assert treinar.CANDIDATAS["forma"] == api.FEATURES
    assert set(treinar.ELO) <= set(treinar.CANDIDATAS["forma+elo"])


def test_mercado_so_entra_junto_com_o_elo():
    com_odds = [
        nomes
        for nomes in treinar.CANDIDATAS.values()
        if set(treinar.ODDS) & set(nomes)
    ]
    assert com_odds
    assert all("elo_diff" in nomes for nomes in com_odds)


def test_artefatos_levam_a_lista_de_features():
    estimador, relatorio = treinar.treinar_liga(
        BSA, GOLD, lambda liga: None, **BUSCA
    )

    arquivos = treinar.artefatos(estimador, relatorio)

    assert json.loads(arquivos["features.json"]) == list(api.FEATURES)
    assert {"model.joblib", "metricas.json"} <= set(arquivos)


# --- Registry ---------------------------------------------------------------


class Resposta:
    def __init__(self, dados=None, status: int = 200) -> None:
        self.dados = dados or {}
        self.status_code = status

    def json(self):
        return self.dados

    def raise_for_status(self) -> None:
        if self.status_code >= 400:
            raise RuntimeError(f"HTTP {self.status_code}")


class Sessao:
    """Responde pela primeira rota cujo trecho aparece na URL."""

    def __init__(self, rotas: dict) -> None:
        self.rotas = rotas
        self.chamadas: list = []

    def _responder(self, url: str) -> Resposta:
        for trecho, resposta in self.rotas.items():
            if trecho in url:
                return resposta() if callable(resposta) else resposta
        return Resposta(status=404)

    def get(self, url, params=None, timeout=None):
        assert timeout is not None, f"GET sem timeout: {url}"
        self.chamadas.append(("GET", url, params))
        return self._responder(url)

    def post(self, url, json=None):
        self.chamadas.append(("POST", url, json))
        return self._responder(url)


def registry(rotas: dict):
    sessao = Sessao(rotas)
    return api.Registry("p", "us-central1", "campeao", sessao=sessao), sessao


def _aliases(sessao: Sessao) -> list:
    return [
        (url.rsplit("@", 1)[1], corpo["versionAliases"])
        for metodo, url, corpo in sessao.chamadas
        if metodo == "POST" and url.endswith(":mergeVersionAliases")
    ]


def test_promover_tira_o_alias_do_anterior_e_poe_no_novo():
    reg, sessao = registry(
        {"@campeao": Resposta({"versionId": "1"}), "mergeVersion": Resposta()}
    )

    anterior = treinar.promover(reg, PAI, "2")

    assert anterior == "1"
    assert _aliases(sessao) == [
        ("1:mergeVersionAliases", ["-campeao"]),
        ("2:mergeVersionAliases", ["campeao"]),
    ]


def test_promover_primeira_versao_so_poe_o_alias():
    reg, sessao = registry({"mergeVersion": Resposta()})

    assert treinar.promover(reg, PAI, "1") is None
    assert _aliases(sessao) == [("1:mergeVersionAliases", ["campeao"])]


def test_registrar_cria_versao_do_modelo_existente(monkeypatch):
    monkeypatch.setattr(treinar.time, "sleep", lambda s: None)
    operacoes = iter(
        [
            Resposta({"name": "op/1", "done": False}),
            Resposta(
                {
                    "name": "op/1",
                    "done": True,
                    "response": {"model": PAI, "modelVersionId": "2"},
                }
            ),
        ]
    )
    reg, sessao = registry(
        {
            "models:upload": Resposta({"name": "op/1"}),
            "op/1": lambda: next(operacoes),
            "/models": Resposta({"models": [{"name": PAI}]}),
        }
    )

    pai, versao = treinar.registrar(
        reg, "boosted_tree_brasileirao", "gs://b/x/", "desc", {"liga": "bsa"}
    )

    assert (pai, versao) == (PAI, "2")
    corpo = next(c for m, u, c in sessao.chamadas if u.endswith(":upload"))
    assert corpo["parentModel"] == PAI
    assert corpo["model"]["artifactUri"] == "gs://b/x/"
    assert corpo["model"]["containerSpec"]["imageUri"] == treinar.SERVING


def test_registrar_falha_se_a_operacao_falhar():
    reg, _ = registry(
        {
            "models:upload": Resposta(
                {"name": "op/1", "done": True, "error": {"message": "x"}}
            ),
            "/models": Resposta({"models": []}),
        }
    )

    with pytest.raises(RuntimeError, match="upload"):
        treinar.registrar(reg, "boosted_tree_epl", "gs://b/x/", "d", {})


def test_modelo_atual_so_tolera_falha_no_modo_sem_registrar():
    class Quebrado:
        def versao(self, nome):
            raise RuntimeError("sem credenciais")

    assert treinar.modelo_atual(Quebrado(), tolerar=True)(BSA) is None
    with pytest.raises(RuntimeError):
        treinar.modelo_atual(Quebrado())(BSA)


def test_registry_sem_alias_campeao_nao_cai_no_default():
    reg, _ = registry(
        {
            "@campeao": Resposta(status=404),
            "@default": Resposta({"versionId": "1", "artifactUri": "gs://b/"}),
            "/models": Resposta({"models": [{"name": PAI}]}),
        }
    )

    with pytest.raises(api.SemCampeaoError):
        reg.versao("boosted_tree_epl")


def test_registry_sem_o_modelo_nao_tem_campeao():
    reg, _ = registry({"/models": Resposta({"models": []})})

    with pytest.raises(api.SemCampeaoError):
        reg.versao("boosted_tree_epl")


def test_modelo_atual_nao_ignora_campeao_com_features_json_quebrado():
    class Quebrado:
        def versao(self, nome):
            return "1", "gs://b/x/"

        def carregar(self, uri):
            raise api.SemModeloError("features.json precisa ser uma lista")

    with pytest.raises(api.SemModeloError):
        treinar.modelo_atual(Quebrado())(BSA)


def test_modelo_atual_sem_campeao_compara_so_com_os_baselines():
    class Vazio:
        def versao(self, nome):
            raise api.SemCampeaoError("sem alias")

    assert treinar.modelo_atual(Vazio())(BSA) is None


# --- Experiments ------------------------------------------------------------


def _relatorio(campeao: bool = True) -> dict:
    _, relatorio = treinar.treinar_liga(
        BSA,
        GOLD,
        (lambda liga: ("1", Uniforme(), api.FEATURES))
        if campeao
        else (lambda liga: None),
        **BUSCA,
    )
    relatorio["execucao"] = "20261019t051751z"
    return relatorio


def test_nome_run_segue_o_formato_do_vertex():
    assert treinar.nome_run(_relatorio()) == (
        "brasileirao-serie-a-20261019t051751z"
    )


def test_run_do_experimento_aprovado_leva_versao_e_campeao():
    parametros, metricas = treinar.run_do_experimento(
        _relatorio(), "2", "gs://b/x/"
    )

    assert parametros["decisao"] == "aprovado"
    assert parametros["versao_registry"] == "2"
    assert parametros["campeao_comparado"] == "1"
    assert {"test_log_loss", "mandante_acuracia", "campeao_log_loss"} <= set(
        metricas
    )
    valores = [*parametros.values(), *metricas.values()]
    assert all(isinstance(v, str | int | float) for v in valores)


def test_run_do_experimento_reprovado_nao_tem_versao():
    relatorio = _relatorio(campeao=False)
    relatorio["aprovado"] = False
    relatorio["motivos"] = ["log loss não passa o campeão"]

    parametros, metricas = treinar.run_do_experimento(relatorio, None, None)

    assert parametros["decisao"] == "reprovado"
    assert parametros["versao_registry"] == "-"
    assert parametros["motivos"] == "log loss não passa o campeão"
    assert "campeao_log_loss" not in metricas


def test_experimento_grava_o_run_sem_tensorboard(monkeypatch):
    chamadas: list = []

    class SDK:
        def init(self, **kwargs):
            chamadas.append(("init", kwargs))

        def start_run(self, run, resume=False):
            chamadas.append(("start_run", run, resume))
            if not resume:
                raise RuntimeError("run já existe")

        def log_params(self, parametros):
            chamadas.append(("log_params", parametros["decisao"]))

        def log_metrics(self, metricas):
            chamadas.append(("log_metrics", sorted(metricas)[0]))

        def end_run(self):
            chamadas.append(("end_run",))

    monkeypatch.setitem(sys.modules, "google.cloud.aiplatform", SDK())

    run = treinar.experimento("p", "us-central1", _relatorio(), "2", "gs://b/")

    assert run == "brasileirao-serie-a-20261019t051751z"
    init = chamadas[0][1]
    assert init["experiment"] == treinar.EXPERIMENTO
    assert init["experiment_tensorboard"] is False
    assert [c[0] for c in chamadas] == [
        "init",
        "start_run",
        "start_run",
        "log_params",
        "log_metrics",
        "end_run",
    ]
    assert chamadas[2] == ("start_run", run, True)


# --- composto e regime sem odds ---------------------------------------------


@pytest.mark.parametrize(
    ("modelo_sem", "campeao_sem", "modelo_com", "campeao_com", "aprovado"),
    [
        (1.00, 1.00, 0.98, 0.98, False),  # empata nos dois regimes
        (1.00, 1.01, 0.98, 0.98, True),  # empata com odds e melhora sem odds
        (1.00, 1.01, 0.99, 0.98, False),  # piora com odds
        (1.02, 1.01, 0.97, 0.98, False),  # piora sem odds
    ],
)
def test_decidir_com_regime_sem_odds(
    modelo_sem, campeao_sem, modelo_com, campeao_com, aprovado
):
    motivos = treinar.decidir(
        {"acuracia": 0.50, "log_loss": modelo_com},
        0.45,
        {"log_loss": 1.05},
        {"log_loss": campeao_com},
        {"acuracia": 0.48, "log_loss": modelo_sem},
        {"log_loss": campeao_sem},
    )

    assert (not motivos) is aprovado


def _temporada_com_odds(split: str, n: int, semente: int) -> list[dict]:
    sorteio = random.Random(semente)
    linhas = []
    for _ in range(n):
        forca = sorteio.uniform(-2, 2)
        if abs(forca) < 0.3:
            resultado = "draw"
        else:
            resultado = "home" if forca > 0 else "away"
        if sorteio.random() < 0.15:
            resultado = sorteio.choice(api.CLASSES)
        p_home = 0.7 if resultado == "home" else 0.15
        p_draw = 0.7 if resultado == "draw" else 0.15
        p_away = 0.7 if resultado == "away" else 0.15
        item = linha(split, resultado, forca=forca)
        item.update(
            {
                "elo_diff": forca * 100.0,
                "elo_p_home": 0.5 + forca * 0.15,
                "odds_p_home": p_home,
                "odds_p_draw": p_draw,
                "odds_p_away": p_away,
            }
        )
        linhas.append(item)
    return linhas


def test_treinar_liga_monta_composto_e_bate_campeao_so_com_odds():
    import io

    import joblib

    linhas = (
        _temporada_com_odds("TRAIN", 300, 10)
        + _temporada_com_odds("EVAL", 100, 20)
        + _temporada_com_odds("TEST", 100, 30)
    )
    candidatas = {
        "sem_odds": ("elo_diff", "elo_p_home"),
        "com_odds": (
            "elo_diff",
            "elo_p_home",
            "odds_p_home",
            "odds_p_draw",
            "odds_p_away",
        ),
    }

    # Treina um campeão antigo só com o ramo de odds (v3)
    campeao_v3, _ = treinar.treinar_liga(
        BSA,
        linhas,
        lambda liga: None,
        candidatas={"com_odds": candidatas["com_odds"]},
        **BUSCA,
    )

    estimador, relatorio = treinar.treinar_liga(
        BSA,
        linhas,
        lambda liga: ("3", campeao_v3, candidatas["com_odds"]),
        candidatas=candidatas,
        **BUSCA,
    )

    assert isinstance(estimador, api.Composto)
    assert relatorio["conjunto"] == "com_odds + sem_odds"
    assert relatorio["features"] == list(candidatas["com_odds"])
    assert relatorio["teste"]["sem_odds"] is not None
    assert relatorio["teste"]["campeao_sem_odds"] is not None
    assert (
        relatorio["teste"]["sem_odds"]["log_loss"]
        < relatorio["teste"]["campeao_sem_odds"]["log_loss"]
    )
    assert relatorio["aprovado"], relatorio["motivos"]

    arquivos = treinar.artefatos(estimador, relatorio)
    carregado = joblib.load(io.BytesIO(arquivos["model.joblib"]))
    assert isinstance(carregado, api.Composto)
    assert api.validar(carregado, json.loads(arquivos["features.json"]))

    relatorio["execucao"] = "20261116t110000z"
    parametros, metricas = treinar.run_do_experimento(relatorio, "4", "gs://b/")
    assert parametros["conjunto"] == "com_odds + sem_odds"
    assert "test_sem_odds_log_loss" in metricas
    assert "campeao_sem_odds_log_loss" in metricas
    valores = [*parametros.values(), *metricas.values()]
    assert all(isinstance(v, str | int | float) for v in valores)


def test_composto_com_reserva_de_outras_features_mede_test_na_uniao():
    # Na Bundesliga o reserva sem odds foi forma+elo, que tem features fora do
    # vencedor com odds: o TEST precisa sair na lista do composto (a união)
    linhas = (
        _temporada_com_odds("TRAIN", 300, 11)
        + _temporada_com_odds("EVAL", 100, 21)
        + _temporada_com_odds("TEST", 100, 31)
    )
    candidatas = {
        "sem_odds": ("elo_diff", "elo_p_home", "home_avg_points_last_5"),
        "com_odds": ("odds_p_home", "odds_p_draw", "odds_p_away"),
    }

    estimador, relatorio = treinar.treinar_liga(
        BSA, linhas, lambda liga: None, candidatas=candidatas, **BUSCA
    )

    assert isinstance(estimador, api.Composto)
    uniao = [*candidatas["com_odds"], *candidatas["sem_odds"]]
    assert relatorio["features"] == uniao
    assert relatorio["teste"]["modelo"]["n"] == 100
    assert relatorio["teste"]["sem_odds"]["n"] == 100


def test_reprovar_so_e_erro_quando_pedido():
    # À mão, uma liga reprovada sai com erro, para chamar atenção; no retreino
    # agendado é um resultado esperado (fica no Experiments) e não um defeito
    assert treinar.codigo_de_saida(reprovadas=1, reprovar_e_erro=True) == 1
    assert treinar.codigo_de_saida(reprovadas=0, reprovar_e_erro=True) == 0
    assert treinar.codigo_de_saida(reprovadas=2, reprovar_e_erro=False) == 0
