"""Ciclo do modelo em produção: quando prever de novo, quando retreinar e com
que argumentos. Sem Airflow: o DAG lê, aqui decide.

O desempenho ao vivo é julgado contra o próprio modelo. Se as probabilidades
estão calibradas, a log loss de um jogo, -ln p(resultado), tem média igual à
entropia H(p) da predição e variância sum p_k (ln p_k)^2 - H(p)^2. Somando os
jogos, z = (log loss observada - esperada) / desvio padrão é ~N(0, 1): um z
alto diz que os resultados surpreendem o modelo mais do que ele mesmo previa,
o sinal de que o mundo mudou desde o treino. Sem precisar do TEST do Registry
nem do mercado, só das predições e dos resultados. A segunda regra pega o
modelo que é calibrado mas não sabe mais nada: pior que prever as frequências
de mandante, empate e visitante dos próprios jogos avaliados, num teste
pareado jogo a jogo com o mesmo limite de z (as frequências saem desses jogos,
então a comparação já favorece o baseline).
"""

from __future__ import annotations

import json
import math
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path

from foota.config import LIGAS_AO_VIVO, PROJETO


SQL = Path(__file__).resolve().parent / "sql"
RESULTADOS = ("home", "draw", "away")
_PISO = 1e-15


# --- espera e argumentos dos jobs --------------------------------------------


def recarga_concluida(
    desde: datetime, agora: datetime, recarga: timedelta
) -> bool:
    """A API já relê no próximo pedido o que mudou em `desde` (a gold
    exportada ou o alias movido)?"""
    return agora >= desde + recarga


def gold_fresca(
    exportada_em: datetime, agora: datetime, maximo: timedelta
) -> bool:
    return agora - exportada_em <= maximo


def ligas_validas(ligas: object) -> list[str]:
    """As ligas pedidas ao retreino, sem repetição e na ordem pedida. Vazio
    é todas. Uma liga sem modelo na API é recusada antes de gastar o Job."""
    if ligas in (None, ""):
        return []
    if isinstance(ligas, str):
        ligas = [ligas]
    if not isinstance(ligas, list | tuple):
        raise ValueError(f"ligas deve ser uma lista, não {ligas!r}")
    desconhecidas = [liga for liga in ligas if liga not in LIGAS_AO_VIVO]
    if desconhecidas:
        raise ValueError(
            f"ligas sem modelo: {', '.join(map(str, desconhecidas))} "
            f"(use {', '.join(LIGAS_AO_VIVO)})"
        )
    return list(dict.fromkeys(ligas))


def argumentos_treino(ligas: list[str]) -> list[str]:
    """Os argumentos do treinar.py depois do ENTRYPOINT da imagem
    (--reprovacao-nao-falha). Sem ligas, o Job treina todas."""
    return ["--ligas", *ligas] if ligas else []


def overrides(args: list[str]) -> dict | None:
    """Os argumentos no formato de RunJobRequest.Overrides do Cloud Run; sem
    argumentos, o Job roda como foi publicado."""
    return {"container_overrides": [{"args": args}]} if args else None


# --- desempenho ao vivo ------------------------------------------------------


def consulta_desempenho() -> str:
    texto = (SQL / "desempenho_modelo.sql").read_text(encoding="utf-8")
    return texto.replace("PROJECT", PROJETO)


def _probabilidades(linha: dict) -> dict[str, float]:
    p = {
        "home": float(linha["prob_home"]),
        "draw": float(linha["prob_draw"]),
        "away": float(linha["prob_away"]),
    }
    total = sum(p.values())
    return {k: max(v / total, _PISO) for k, v in p.items()}


def avaliar(linhas: list[dict]) -> dict:
    """O desempenho de um modelo nos jogos avaliados de uma liga."""
    n = len(linhas)
    if not n:
        return {"n": 0}
    observada = esperada = variancia = 0.0
    acertos = 0
    contagem = Counter(linha["real_outcome"] for linha in linhas)
    # a diferença de log loss jogo a jogo contra as frequências dos mesmos
    # jogos (o teste pareado da segunda regra)
    diferencas = []
    for linha in linhas:
        p = _probabilidades(linha)
        real = linha["real_outcome"]
        perda = -math.log(p[real])
        observada += perda
        h = -sum(v * math.log(v) for v in p.values())
        esperada += h
        variancia += sum(v * math.log(v) ** 2 for v in p.values()) - h * h
        acertos += max(p, key=lambda k: p[k]) == real
        diferencas.append(perda + math.log(contagem[real] / n))
    frequencias = -sum(c * math.log(c / n) for c in contagem.values())
    z = (observada - esperada) / math.sqrt(variancia) if variancia > 0 else 0.0
    return {
        "n": n,
        "versao": linhas[0].get("model_version"),
        "acuracia": acertos / n,
        "log_loss": observada / n,
        "log_loss_esperada": esperada / n,
        "log_loss_frequencias": frequencias / n,
        "z": z,
        "z_frequencias": _z_pareado(diferencas),
    }


def _z_pareado(diferencas: list[float]) -> float:
    """Média das diferenças sobre o erro padrão dela: positivo e grande é o
    modelo pior que as frequências além do acaso."""
    n = len(diferencas)
    if n < 2:
        return 0.0
    media = sum(diferencas) / n
    var = sum((d - media) ** 2 for d in diferencas) / (n - 1)
    if var <= 1e-24:
        return 0.0 if abs(media) < 1e-12 else math.copysign(math.inf, media)
    return media / math.sqrt(var / n)


def avaliar_ligas(linhas: list[dict]) -> dict[str, dict]:
    por_liga: dict[str, list[dict]] = {}
    for linha in linhas:
        por_liga.setdefault(linha["league_id"], []).append(linha)
    return {liga: avaliar(grupo) for liga, grupo in sorted(por_liga.items())}


def motivo_degradacao(
    metricas: dict, minimo: int, z_limite: float
) -> str | None:
    """Por que o campeão de uma liga degradou, ou None. Com poucos jogos não
    há evidência, e o modelo fica."""
    if metricas.get("n", 0) < minimo:
        return None
    if metricas["z"] > z_limite:
        return (
            f"log loss ao vivo {metricas['log_loss']:.4f} acima da esperada "
            f"pelo modelo ({metricas['log_loss_esperada']:.4f}, z "
            f"{metricas['z']:.2f} > {z_limite}) em {metricas['n']} jogos"
        )
    if metricas["z_frequencias"] > z_limite:
        return (
            f"log loss ao vivo {metricas['log_loss']:.4f} pior que a das "
            f"frequências ({metricas['log_loss_frequencias']:.4f}, z "
            f"{metricas['z_frequencias']:.2f} > {z_limite}) em "
            f"{metricas['n']} jogos"
        )
    return None


# --- retreino por desempenho -------------------------------------------------


def ler_ultimos_retreinos(texto: str | None) -> dict[str, datetime]:
    """A Variable do Airflow com o último retreino por desempenho de cada
    liga. Ausente ou ilegível é nenhum: no pior caso, um retreino a mais."""
    try:
        valores = json.loads(texto or "{}")
        return {
            liga: datetime.fromisoformat(quando)
            for liga, quando in valores.items()
        }
    except (ValueError, TypeError, AttributeError):
        return {}


def gravar_ultimos_retreinos(ultimos: dict[str, datetime]) -> str:
    return json.dumps(
        {liga: quando.isoformat() for liga, quando in sorted(ultimos.items())}
    )


FORCADA = "forçada à mão (demonstração)"


def com_forcadas(
    motivos: dict[str, str], forcadas: list[str]
) -> dict[str, str]:
    """As ligas degradadas mais as que a execução manual manda retreinar
    como se tivessem degradado: o ciclo inteiro ao vivo, sem esperar 50 jogos
    ruins. Uma liga que degradou de verdade mantém o motivo dela."""
    saida = dict(motivos)
    for liga in forcadas:
        saida.setdefault(liga, FORCADA)
    return saida


def a_registrar(
    disparar: list[str], forcadas: list[str], ignorar_intervalo: bool
) -> list[str]:
    """As ligas que entram na Variable do intervalo. Uma demonstração
    (liga forçada, ou intervalo ignorado) não conta: senão bloquearia por 7
    dias o retreino de uma degradação de verdade."""
    if ignorar_intervalo:
        return []
    return [liga for liga in disparar if liga not in forcadas]


def decidir_retreino(
    motivos: dict[str, str],
    ultimos: dict[str, datetime],
    agora: datetime,
    intervalo: timedelta,
    isentas: list[str] | tuple[str, ...] = (),
) -> tuple[list[str], list[str]]:
    """(ligas a retreinar agora, ligas degradadas ainda no intervalo desde o
    último retreino por desempenho). As `isentas` não esperam o intervalo."""
    disparar, esperando = [], []
    for liga in sorted(motivos):
        ultimo = ultimos.get(liga)
        if liga in isentas:
            disparar.append(liga)
        elif ultimo is not None and agora - ultimo < intervalo:
            esperando.append(liga)
        else:
            disparar.append(liga)
    return disparar, esperando
