#!/usr/bin/env python3
"""Treina o modelo de cada liga e o registra no Vertex AI Model Registry.

Para cada liga de api.LIGAS, sobre a gold pública que a API também lê:

  1. separa por `split_set` as partidas com histórico completo e resultado;
  2. escolhe profundidade, taxa de aprendizado e número de árvores de um
     HistGradientBoostingClassifier pela log loss em EVAL;
  3. retreina em TRAIN + EVAL com o que venceu: a temporada de EVAL é a mais
     próxima das partidas que vamos prever;
  4. mede em TEST, que não entra em nenhuma escolha, contra os baselines
     sempre mandante (acurácia) e frequências do treino (log loss), e contra o
     modelo que a API serve hoje, reavaliado no mesmo TEST;
  5. aprovado nos três, sobe o artefato, registra uma versão nova e move o
     alias `campeao` para ela. A API troca de versão em até 10 minutos;
  6. grava um run no Vertex AI Experiments (EXPERIMENTO) com hiperparâmetros,
     métricas de TEST, baselines e a decisão, aprovado ou não.

  uv run --no-project --with-requirements modelo/requirements-treino.txt \\
      python modelo/treinar.py
  ... python modelo/treinar.py --ligas epl --sem-registrar --saida modelos/

Lê MODELO_PROJECT_ID (ou GCP_PROJECT_ID) e MODELOS_BUCKET do ambiente ou do
.env da raiz. Com --saida, grava <saida>/<modelo>/model.joblib, que a API usa
com MODELOS_DIR=<saida>.
"""

from __future__ import annotations

import argparse
import io
import itertools
import json
import math
import sys
import time
from collections import Counter
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import api


ALIAS = "campeao"
EXPERIMENTO = "foota-toota-resultado"
# Só metadado: a API serve do Cloud Run. É o contêiner do Vertex para o
# scikit-learn de requirements.txt, caso alguém queira um endpoint.
SERVING = "us-docker.pkg.dev/vertex-ai/prediction/sklearn-cpu.1-6:latest"
GRADE = {"max_depth": (2, 3, 4), "learning_rate": (0.03, 0.1)}
MAX_ARVORES = 300
# Força de longo prazo dos clubes antes do jogo
# (sql/04_gold/02a_create_table_match_elo.sql)
ELO = ("elo_home", "elo_away", "elo_diff", "elo_p_home")
# As probabilidades do mercado, sem a margem da casa (as odds de fechamento nos
# jogos passados, as de antes do jogo nos próximos; vazias sem odds ainda)
ODDS = ("odds_p_home", "odds_p_draw", "odds_p_away")
_ELO_DESCANSO = ("elo_diff", "elo_p_home", "home_rest_days", "away_rest_days")
# Os conjuntos de features que disputam cada liga, pela log loss em EVAL (nunca
# TEST): a forma recente da versão 1, ela com o Elo, o Elo com o descanso (a
# versão 2) e ele com o mercado. O mercado nunca vai sozinho: a API prevê jogos
# semanas antes de haver odds, e aí só sobraria a média dos resultados; com o
# Elo junto, as árvores seguem por ele quando as odds faltam (o treino tem os
# dois casos)
CANDIDATAS: dict[str, tuple[str, ...]] = {
    "forma": api.FEATURES,
    "forma+elo": (*api.FEATURES, *ELO),
    "elo+descanso": _ELO_DESCANSO,
    "elo+descanso+odds": (*_ELO_DESCANSO, *ODDS),
}


@dataclass
class Conjunto:
    x: list[list[float]] = field(default_factory=list)
    y: list[str] = field(default_factory=list)
    # As linhas da gold, para avaliar um campeão com as features dele
    linhas: list[dict] = field(default_factory=list)


def separar(
    linhas: list[dict], nomes: Sequence[str] = api.FEATURES
) -> dict[str, Conjunto]:
    """TRAIN, EVAL e TEST só com partidas que têm histórico e resultado: sem
    os cinco jogos anteriores as janelas da gold ficam vazias."""
    conjuntos = {nome: Conjunto() for nome in ("TRAIN", "EVAL", "TEST")}
    for linha in linhas:
        conjunto = conjuntos.get(linha["split_set"])
        if (
            conjunto is None
            or not linha["has_full_history"]
            or linha["label_outcome"] not in api.CLASSES
        ):
            continue
        conjunto.x.append(api.vetor(linha, nomes))
        conjunto.y.append(linha["label_outcome"])
        conjunto.linhas.append(linha)
    return conjuntos


def metricas(y: list[str], probs: list[dict]) -> dict:
    """Acurácia, log loss e Brier multiclasse."""
    n = len(y)
    acertos = sum(
        max(api.CLASSES, key=p.__getitem__) == real
        for real, p in zip(y, probs, strict=True)
    )
    log_loss = -sum(
        math.log(max(p[real], 1e-15)) for real, p in zip(y, probs, strict=True)
    )
    brier = sum(
        sum((p[c] - (c == real)) ** 2 for c in api.CLASSES)
        for real, p in zip(y, probs, strict=True)
    )
    return {
        "n": n,
        "acuracia": acertos / n,
        "log_loss": log_loss / n,
        "brier": brier / n,
    }


def frequencias(y: list[str]) -> dict[str, float]:
    contagem = Counter(y)
    return {c: contagem[c] / len(y) for c in api.CLASSES}


def classificador(**params: Any) -> Any:
    from sklearn.ensemble import HistGradientBoostingClassifier

    # Sem early_stopping: ele separaria uma validação aleatória, misturando
    # temporadas. A parada é escolhida em EVAL, por data.
    return HistGradientBoostingClassifier(
        early_stopping=False, random_state=0, **params
    )


def escolher(
    treino: Conjunto,
    avaliacao: Conjunto,
    grade: dict = GRADE,
    maximo: int = MAX_ARVORES,
) -> tuple[dict, float]:
    """Os hiperparâmetros com a menor log loss em EVAL. Um ajuste por
    combinação: staged_predict_proba dá a predição depois de cada rodada de
    árvores, e daí sai o número de árvores."""
    melhor: dict = {}
    melhor_perda = math.inf
    for profundidade, taxa in itertools.product(
        grade["max_depth"], grade["learning_rate"]
    ):
        modelo = classificador(
            max_depth=profundidade, learning_rate=taxa, max_iter=maximo
        ).fit(treino.x, treino.y)
        classes = [str(c) for c in modelo.classes_]
        estagios = modelo.staged_predict_proba(avaliacao.x)
        for arvores, proba in enumerate(estagios, start=1):
            probs = [dict(zip(classes, linha, strict=True)) for linha in proba]
            perda = metricas(avaliacao.y, probs)["log_loss"]
            if perda < melhor_perda:
                melhor_perda = perda
                melhor = {
                    "max_depth": profundidade,
                    "learning_rate": taxa,
                    "max_iter": arvores,
                }
    return melhor, melhor_perda


def _sem_odds(linhas: list[dict]) -> list[dict]:
    """Cópia das linhas sem odds, para medir o modelo antes de elas saírem."""
    return [
        {k: (None if k in ODDS else v) for k, v in linha.items()}
        for linha in linhas
    ]


def _avaliar(
    estimador: Any,
    linhas: list[dict],
    y: list[str],
    nomes: Sequence[str],
) -> dict:
    x = [api.vetor(linha, nomes) for linha in linhas]
    return metricas(y, api.probabilidades(estimador, x))


def decidir(
    modelo: dict,
    mandante: float,
    freq: dict,
    campeao: dict | None,
    modelo_sem_odds: dict | None = None,
    campeao_sem_odds: dict | None = None,
) -> list[str]:
    """Motivos para reprovar; vazio = aprovado."""
    motivos = []
    if modelo["acuracia"] <= mandante:
        motivos.append(
            f"acurácia {modelo['acuracia']:.4f} não passa sempre mandante "
            f"({mandante:.4f})"
        )
    if modelo["log_loss"] >= freq["log_loss"]:
        motivos.append(
            f"log loss {modelo['log_loss']:.4f} não passa as frequências "
            f"({freq['log_loss']:.4f})"
        )
    if (
        modelo_sem_odds is not None
        and modelo_sem_odds["log_loss"] >= freq["log_loss"]
    ):
        motivos.append(
            f"log loss sem odds {modelo_sem_odds['log_loss']:.4f} não passa "
            f"as frequências ({freq['log_loss']:.4f})"
        )
    if campeao is not None:
        if modelo_sem_odds is not None and campeao_sem_odds is not None:
            pior_com = modelo["log_loss"] > campeao["log_loss"]
            pior_sem = (
                modelo_sem_odds["log_loss"] > campeao_sem_odds["log_loss"]
            )
            if pior_com:
                motivos.append(
                    f"log loss {modelo['log_loss']:.4f} não passa o campeão "
                    f"({campeao['log_loss']:.4f})"
                )
            if pior_sem:
                motivos.append(
                    f"log loss sem odds {modelo_sem_odds['log_loss']:.4f} "
                    f"não passa o campeão ({campeao_sem_odds['log_loss']:.4f})"
                )
            melhor_em_um = (
                modelo["log_loss"] < campeao["log_loss"]
                or modelo_sem_odds["log_loss"] < campeao_sem_odds["log_loss"]
            )
            if not pior_com and not pior_sem and not melhor_em_um:
                motivos.append(
                    f"empata com o campeão ({campeao['log_loss']:.4f} / "
                    f"sem odds {campeao_sem_odds['log_loss']:.4f})"
                )
        elif modelo["log_loss"] >= campeao["log_loss"]:
            motivos.append(
                f"log loss {modelo['log_loss']:.4f} não passa o campeão "
                f"({campeao['log_loss']:.4f})"
            )
    return motivos


def treinar_liga(
    liga: api.Liga,
    linhas: list[dict],
    atual: Callable[[api.Liga], tuple[str, Any, Sequence[str]] | None],
    features: Sequence[str] = api.FEATURES,
    candidatas: dict[str, Sequence[str]] | None = None,
    **busca: Any,
) -> tuple[Any, dict]:
    """(estimador, relatório). `atual` devolve (versão, estimador, features)
    do modelo que a API serve hoje, ou None. Com `candidatas`, cada conjunto
    de features passa pela mesma busca em EVAL e fica o de menor log loss;
    sem, `features`. Quando o vencedor usa odds e um conjunto sem odds é
    melhor em EVAL sem elas, combina os dois em `api.Composto`."""
    opcoes = candidatas or {"fixas": features}
    perdas: dict[str, float] = {}
    avaliacoes: dict[
        str, tuple[float, list[str], dict[str, Conjunto], dict]
    ] = {}
    for nome, nomes in opcoes.items():
        conjuntos = separar(linhas, nomes)
        params, perda_eval = escolher(
            conjuntos["TRAIN"], conjuntos["EVAL"], **busca
        )
        perdas[nome] = perda_eval
        avaliacoes[nome] = (perda_eval, list(nomes), conjuntos, params)
    conjunto = min(avaliacoes, key=lambda n: avaliacoes[n][0])
    perda_eval, features, conjuntos, params = avaliacoes[conjunto]
    treino, avaliacao, teste = (
        conjuntos["TRAIN"],
        conjuntos["EVAL"],
        conjuntos["TEST"],
    )
    final = Conjunto(treino.x + avaliacao.x, treino.y + avaliacao.y)
    estimador: Any = classificador(**params).fit(final.x, final.y)
    params_sem_odds: dict | None = None

    sem_odds_opcoes = [
        n for n, cols in opcoes.items() if not (set(ODDS) & set(cols))
    ]
    if set(ODDS) & set(features) and sem_odds_opcoes:
        nome_sem = min(sem_odds_opcoes, key=lambda n: avaliacoes[n][0])
        perda_sem, nomes_sem, conj_sem, params_sem = avaliacoes[nome_sem]
        em_treino = classificador(**params).fit(treino.x, treino.y)
        perda_com_sem = _avaliar(
            em_treino, _sem_odds(avaliacao.linhas), avaliacao.y, features
        )["log_loss"]
        if perda_sem < perda_com_sem:
            final_sem = Conjunto(
                conj_sem["TRAIN"].x + conj_sem["EVAL"].x,
                conj_sem["TRAIN"].y + conj_sem["EVAL"].y,
            )
            estimador_sem = classificador(**params_sem).fit(
                final_sem.x, final_sem.y
            )
            estimador = api.Composto(
                estimador,
                features,
                estimador_sem,
                nomes_sem,
                obrigatorias=ODDS,
            )
            features = list(estimador.features)
            conjunto = f"{conjunto} + {nome_sem}"
            params_sem_odds = params_sem

    api.validar(estimador, features)

    # Pelas linhas, na lista do estimador final: um composto recebe a união
    # das features dos dois ramos, e o teste.x tem só as do vencedor
    modelo = _avaliar(estimador, teste.linhas, teste.y, features)
    mandante = sum(r == "home" for r in teste.y) / len(teste.y)
    priori = frequencias(final.y)
    freq = metricas(teste.y, [priori] * len(teste.y))
    campeao = None
    campeao_sem_odds = None
    modelo_sem_odds = None
    versao_atual = atual(liga)
    usa_odds = bool(set(ODDS) & set(features)) or (
        versao_atual is not None and bool(set(ODDS) & set(versao_atual[2]))
    )
    linhas_sem = _sem_odds(teste.linhas) if usa_odds else None
    if linhas_sem is not None:
        modelo_sem_odds = _avaliar(estimador, linhas_sem, teste.y, features)
    if versao_atual is not None:
        versao, estimador_atual, nomes_atual = versao_atual
        campeao = {
            "versao": versao,
            **_avaliar(estimador_atual, teste.linhas, teste.y, nomes_atual),
        }
        if linhas_sem is not None:
            campeao_sem_odds = {
                "versao": versao,
                **_avaliar(estimador_atual, linhas_sem, teste.y, nomes_atual),
            }
    motivos = decidir(
        modelo, mandante, freq, campeao, modelo_sem_odds, campeao_sem_odds
    )

    from sklearn import __version__ as sklearn

    relatorio = {
        "liga": liga.league_id,
        "modelo": liga.modelo,
        "scikit_learn": sklearn,
        "features": list(features),
        "conjunto": conjunto,
        "candidatas": perdas,
        "partidas": {nome: len(c.y) for nome, c in conjuntos.items()},
        "hiperparametros": params,
        "hiperparametros_sem_odds": params_sem_odds,
        "log_loss_eval": perda_eval,
        "teste": {
            "modelo": modelo,
            "sem_odds": modelo_sem_odds,
            "sempre_mandante": {"acuracia": mandante},
            "frequencias": freq,
            "campeao": campeao,
            "campeao_sem_odds": campeao_sem_odds,
        },
        "aprovado": not motivos,
        "motivos": motivos,
    }
    return estimador, relatorio


def imprimir(relatorio: dict) -> None:
    p = relatorio["partidas"]
    h = relatorio["hiperparametros"]
    t = relatorio["teste"]
    print(f"\n== {relatorio['modelo']} ({relatorio['liga']})")
    print(f"partidas: TRAIN {p['TRAIN']}, EVAL {p['EVAL']}, TEST {p['TEST']}")
    perdas = ", ".join(
        f"{nome} {perda:.4f}" for nome, perda in relatorio["candidatas"].items()
    )
    print(f"features em EVAL: {perdas}; fica {relatorio['conjunto']}")
    print(
        f"escolhido em EVAL (log loss {relatorio['log_loss_eval']:.4f}): "
        f"max_depth={h['max_depth']}, learning_rate={h['learning_rate']}, "
        f"max_iter={h['max_iter']}; retreinado em TRAIN+EVAL"
    )
    if relatorio.get("hiperparametros_sem_odds"):
        hs = relatorio["hiperparametros_sem_odds"]
        print(
            f"reserva sem odds: max_depth={hs['max_depth']}, "
            f"learning_rate={hs['learning_rate']}, max_iter={hs['max_iter']}"
        )
    print(f"{'TEST':<24}{'acurácia':>10}{'log loss':>10}{'brier':>8}")
    linhas = [("modelo", t["modelo"])]
    if t.get("sem_odds"):
        linhas.append(("modelo (sem odds)", t["sem_odds"]))
    linhas.extend(
        [
            ("sempre mandante", t["sempre_mandante"]),
            ("frequências", t["frequencias"]),
        ]
    )
    if t["campeao"]:
        linhas.append(
            (f"campeão atual (v{t['campeao']['versao']})", t["campeao"])
        )
    if t.get("campeao_sem_odds"):
        linhas.append(
            (
                f"campeão (v{t['campeao_sem_odds']['versao']} sem odds)",
                t["campeao_sem_odds"],
            )
        )
    for nome, m in linhas:
        valores = [m.get(k) for k in ("acuracia", "log_loss", "brier")]
        celulas = ["-" if v is None else f"{v:.4f}" for v in valores]
        print(f"  {nome:<22}{celulas[0]:>10}{celulas[1]:>10}{celulas[2]:>8}")
    if relatorio["aprovado"]:
        print("decisão: aprovado")
    else:
        print("decisão: reprovado; " + "; ".join(relatorio["motivos"]))


def artefatos(estimador: Any, relatorio: dict) -> dict[str, bytes]:
    """Os arquivos do diretório da versão: o estimador, a lista das features
    que ele recebe (em ordem, a API lê daqui) e o relatório."""
    import joblib

    artefato = io.BytesIO()
    joblib.dump(estimador, artefato)
    return {
        "model.joblib": artefato.getvalue(),
        "features.json": json.dumps(relatorio["features"]).encode(),
        "metricas.json": json.dumps(
            relatorio, indent=2, ensure_ascii=False
        ).encode(),
    }


# --- Registry ---------------------------------------------------------------


def subir(
    projeto: str, bucket: str, regiao: str, pasta: str, arquivos: dict
) -> str:
    """Grava os arquivos em gs://<bucket>/<pasta>/ (cria o bucket na região
    do Registry se faltar) e devolve a URI do diretório."""
    from google.cloud import storage

    cliente = storage.Client(project=projeto)
    destino = cliente.bucket(bucket)
    if not destino.exists():
        destino.iam_configuration.uniform_bucket_level_access_enabled = True
        destino.iam_configuration.public_access_prevention = "enforced"
        destino = cliente.create_bucket(destino, location=regiao)
    for nome, conteudo in arquivos.items():
        destino.blob(f"{pasta}/{nome}").upload_from_string(conteudo)
    return f"gs://{bucket}/{pasta}/"


def registrar(
    registry: api.Registry,
    nome: str,
    uri: str,
    descricao: str,
    rotulos: dict[str, str],
) -> tuple[str, str]:
    """Registra o diretório como versão nova do modelo (ou cria o modelo).
    Devolve (resource name do modelo, versão)."""
    pai = registry.modelo_pai(nome)
    corpo: dict[str, Any] = {
        "model": {
            "displayName": nome,
            "artifactUri": uri,
            "containerSpec": {"imageUri": SERVING},
            "versionDescription": descricao[:1000],
            "labels": rotulos,
        }
    }
    if pai:
        corpo["parentModel"] = pai
    http = registry.http()
    resp = http.post(
        f"{registry.api}/{registry.local}/models:upload", json=corpo
    )
    resp.raise_for_status()
    operacao = resp.json()
    while not operacao.get("done"):
        time.sleep(2)
        resp = http.get(
            f"{registry.api}/{operacao['name']}",
            timeout=api.REGISTRY_TIMEOUT_S,
        )
        resp.raise_for_status()
        operacao = resp.json()
    if "error" in operacao:
        raise RuntimeError(f"upload de {nome}: {operacao['error']}")
    resposta = operacao["response"]
    return resposta["model"], str(resposta["modelVersionId"])


def promover(
    registry: api.Registry, pai: str, versao: str, alias: str = ALIAS
) -> str | None:
    """Move o alias para a versão (um alias é único por modelo). Devolve a
    versão que tinha o alias antes, ou None."""
    atual = registry.com_alias(pai, alias)
    anterior = str(atual["versionId"]) if atual else None
    if anterior == versao:
        return anterior
    if anterior is not None:
        _aliases(registry, pai, anterior, [f"-{alias}"])
    _aliases(registry, pai, versao, [alias])
    return anterior


def _aliases(
    registry: api.Registry, pai: str, versao: str, aliases: list[str]
) -> None:
    resp = registry.http().post(
        f"{registry.api}/{pai}@{versao}:mergeVersionAliases",
        json={"versionAliases": aliases},
    )
    resp.raise_for_status()


def modelo_atual(
    registry: api.Registry | None, tolerar: bool = False
) -> Callable[[api.Liga], tuple[str, Any, tuple[str, ...]] | None]:
    """(versão, estimador, features) que a API serve hoje para a liga, ou
    None. Com `tolerar`, uma falha no Registry só pula a comparação (o
    --sem-registrar roda sem credenciais); registrando, ela para o treino,
    para nunca promover sem comparar com o campeão."""

    def atual(liga: api.Liga) -> tuple[str, Any, tuple[str, ...]] | None:
        if registry is None:
            return None
        try:
            versao, uri = registry.versao(liga.modelo)
            estimador, nomes = registry.carregar(uri)
            return versao, estimador, nomes
        except api.SemCampeaoError:
            return None
        except Exception as erro:
            if not tolerar:
                raise
            print(f"aviso: campeão de {liga.modelo} não lido: {erro}")
            return None

    return atual


# --- Experiments ------------------------------------------------------------


def nome_run(relatorio: dict) -> str:
    """Um run por liga e execução: brasileirao-serie-a-20261019t051751z."""
    nome = f"{relatorio['liga']}-{relatorio['execucao']}"
    return nome.replace("_", "-").lower()


def run_do_experimento(
    relatorio: dict, versao: str | None, uri: str | None
) -> tuple[dict, dict]:
    """(parâmetros, métricas) do run: o que foi treinado, como se saiu em
    TEST e a decisão. O reprovado também fica, como evidência da decisão."""
    h = relatorio["hiperparametros"]
    p = relatorio["partidas"]
    t = relatorio["teste"]
    parametros = {
        "liga": relatorio["liga"],
        "modelo": relatorio["modelo"],
        "conjunto": relatorio["conjunto"],
        "algoritmo": "HistGradientBoostingClassifier",
        "scikit_learn": relatorio["scikit_learn"],
        "max_depth": h["max_depth"],
        "learning_rate": h["learning_rate"],
        "max_iter": h["max_iter"],
        "partidas_train": p["TRAIN"],
        "partidas_eval": p["EVAL"],
        "partidas_test": p["TEST"],
        "decisao": "aprovado" if relatorio["aprovado"] else "reprovado",
        "motivos": "; ".join(relatorio["motivos"])[:500] or "-",
        "campeao_comparado": t["campeao"]["versao"] if t["campeao"] else "-",
        "versao_registry": versao or "-",
        "artefato": uri or "-",
    }
    metricas_run = {
        "log_loss_eval": relatorio["log_loss_eval"],
        "test_acuracia": t["modelo"]["acuracia"],
        "test_log_loss": t["modelo"]["log_loss"],
        "test_brier": t["modelo"]["brier"],
        "mandante_acuracia": t["sempre_mandante"]["acuracia"],
        "frequencias_log_loss": t["frequencias"]["log_loss"],
        "frequencias_brier": t["frequencias"]["brier"],
    }
    if t.get("sem_odds"):
        metricas_run["test_sem_odds_acuracia"] = t["sem_odds"]["acuracia"]
        metricas_run["test_sem_odds_log_loss"] = t["sem_odds"]["log_loss"]
    if t["campeao"]:
        metricas_run["campeao_acuracia"] = t["campeao"]["acuracia"]
        metricas_run["campeao_log_loss"] = t["campeao"]["log_loss"]
    if t.get("campeao_sem_odds"):
        metricas_run["campeao_sem_odds_log_loss"] = t["campeao_sem_odds"][
            "log_loss"
        ]
    return parametros, metricas_run


def experimento(
    projeto: str,
    regiao: str,
    relatorio: dict,
    versao: str | None,
    uri: str | None,
) -> str:
    """Grava o run no Vertex AI Experiments e devolve o nome dele. Sem
    TensorBoard: com ele o SDK cria sozinho uma instância paga."""
    from google.cloud import aiplatform

    parametros, metricas_run = run_do_experimento(relatorio, versao, uri)
    aiplatform.init(
        project=projeto,
        location=regiao,
        experiment=EXPERIMENTO,
        experiment_tensorboard=False,
    )
    run = nome_run(relatorio)
    try:
        aiplatform.start_run(run)
    except Exception:  # reexecução com o mesmo carimbo: o run já existe
        aiplatform.start_run(run, resume=True)
    aiplatform.log_params(parametros)
    aiplatform.log_metrics(metricas_run)
    aiplatform.end_run()
    return run


def codigo_de_saida(reprovadas: int, reprovar_e_erro: bool) -> int:
    return 1 if reprovadas and reprovar_e_erro else 0


def main(argv: list[str] | None = None) -> int:
    cfg = api.Config.do_ambiente()
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument(
        "--ligas", nargs="+", choices=sorted(api.LIGAS), default=list(api.LIGAS)
    )
    parser.add_argument(
        "--sem-registrar",
        action="store_true",
        help="treina e avalia, sem subir nem registrar nada",
    )
    parser.add_argument("--saida", type=Path, help="grava o model.joblib aqui")
    parser.add_argument(
        "--reprovacao-nao-falha",
        action="store_true",
        help="sai com 0 mesmo com liga reprovada (o retreino agendado)",
    )
    parser.add_argument(
        "--bucket",
        default=api.ambiente().get("MODELOS_BUCKET")
        or (f"{cfg.projeto}-modelos" if cfg.projeto else None),
    )
    args = parser.parse_args(argv)

    if not args.sem_registrar and not (cfg.projeto and args.bucket):
        parser.error("MODELO_PROJECT_ID ausente (ou use --sem-registrar)")
    registry = (
        api.Registry(cfg.projeto, cfg.regiao, ALIAS) if cfg.projeto else None
    )
    carimbo = datetime.now(UTC).strftime("%Y%m%dt%H%M%Sz")
    reprovadas = 0
    for liga_id in args.ligas:
        liga = api.LIGAS[liga_id]
        url = f"{cfg.dados_url.rstrip('/')}/{liga.gold}"
        linhas = api.ler_parquet(api.baixar_publico(url), None)
        estimador, relatorio = treinar_liga(
            liga,
            linhas,
            modelo_atual(registry, tolerar=args.sem_registrar),
            candidatas=CANDIDATAS,
        )
        relatorio["execucao"] = carimbo
        imprimir(relatorio)

        arquivos = artefatos(estimador, relatorio)
        if args.saida:
            pasta = args.saida / liga.modelo
            pasta.mkdir(parents=True, exist_ok=True)
            for nome, conteudo in arquivos.items():
                (pasta / nome).write_bytes(conteudo)
            print(f"gravado em {pasta}")

        if not relatorio["aprovado"]:
            reprovadas += 1
        if args.sem_registrar or registry is None:
            continue
        versao = uri = None
        if relatorio["aprovado"]:
            uri = subir(
                cfg.projeto or "",
                args.bucket,
                cfg.regiao,
                f"{liga.modelo}/{carimbo}",
                arquivos,
            )
            m = relatorio["teste"]["modelo"]
            descricao = (
                f"{carimbo} | TEST n={m['n']} acurácia {m['acuracia']:.4f} "
                f"log loss {m['log_loss']:.4f} | {relatorio['hiperparametros']}"
            )
            rotulos = {
                "liga": liga.league_id,
                "execucao": carimbo,
                "origem": "treinar_py",
            }
            pai, versao = registrar(
                registry, liga.modelo, uri, descricao, rotulos
            )
            anterior = promover(registry, pai, versao)
            print(
                f"registrado: {liga.modelo} versão {versao} ({uri}); "
                f"alias {ALIAS}: {anterior or 'nenhuma'} -> {versao}"
            )
        try:
            run = experimento(
                cfg.projeto or "", cfg.regiao, relatorio, versao, uri
            )
            print(f"Experiments: {EXPERIMENTO} / {run}")
        except Exception as erro:
            # O registro (se houve) já valeu; só o histórico ficou sem o run
            print(f"aviso: run do Experiments não gravado: {erro}")
    print(f"{len(args.ligas) - reprovadas} aprovadas, {reprovadas} reprovadas")
    return codigo_de_saida(reprovadas, not args.reprovacao_nao_falha)


if __name__ == "__main__":
    sys.exit(main())
