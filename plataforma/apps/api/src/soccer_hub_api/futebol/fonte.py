"""Lê os dados no formato do bucket do time de dados, de uma pasta ou de uma URL.

A amostra congelada no repositório e o bucket de verdade têm o mesmo layout (os mesmos caminhos,
as mesmas colunas e um `_manifest.json` na raiz). Por isso o mesmo código lê os dois.

O bucket inteiro tem 12 ligas e 9 mil notícias com o texto completo: virar objeto Python passaria
de 800 MB. O recorte acontece antes, nas tabelas do Arrow, e só o que a plataforma mostra chega à
normalização.
"""

import json
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, replace
from http.client import HTTPException
from pathlib import Path
from typing import Any
from urllib.request import urlopen

import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq

Linha = dict[str, Any]

JOGOS = "silver/matches"
TIMES = "silver/teams"
CLASSIFICACAO = "silver/standings"
NOTICIAS = "silver/news_articles"
# As tabelas com uma linha por jogo: ficam só as dos jogos do recorte.
POR_JOGO = (
    "silver/match_stats",
    "silver/match_odds",
    "silver/match_goals",
    "silver/match_tactics",
    "silver/match_weather",
    "gold/predictions",
)
TABELAS = (JOGOS, TIMES, CLASSIFICACAO, NOTICIAS, *POR_JOGO)
# Os atributos do modelo, um arquivo por liga com modelo: entram os que o manifesto listar.
PREFIXO_DOS_FATORES = "gold/match_features_"
FATORES_SEM_MANIFESTO = ("gold/match_features_brasileirao", "gold/match_features_epl")
# Sem elas não há o que mostrar. As outras, se faltarem ou mudarem de formato, chegam vazias.
OBRIGATORIAS = frozenset({JOGOS, TIMES})
# O texto completo da notícia: a plataforma mostra o título e o resumo, com o link.
COLUNAS_PESADAS = frozenset({"content_body"})
# O placar ao vivo, ao lado do manifesto: o time de dados regrava a cada ~5 minutos os jogos que o
# stream viu nos últimos 2 dias, com o `match_id` e o status do silver/matches (ADR 0020).
AO_VIVO = "ao_vivo/partidas.json"
STATUS_AO_VIVO = frozenset({"scheduled", "in_play", "finished", "postponed", "cancelled"})


@dataclass(frozen=True)
class Recorte:
    """O que a plataforma mostra. Sem ligas, todas as da fonte, menos as ocultas."""

    ligas: frozenset[str] = frozenset()
    ocultas: frozenset[str] = frozenset()
    temporada_minima: int | None = None
    noticias_por_idioma: int | None = None


@dataclass(frozen=True)
class DadosCrus:
    manifesto: dict[str, Any]
    tabelas: dict[str, list[Linha]]
    # As tabelas opcionais que não deu para ler ou recortar: chegam vazias.
    ausentes: frozenset[str] = frozenset()

    @property
    def amostra(self) -> bool:
        """A amostra grava de onde veio; o manifesto do bucket não tem esse campo."""
        return "sample_of" in self.manifesto


def resolver(raiz: str) -> str:
    """Uma pasta de amostras sem manifesto na raiz aponta para a versão mais recente dentro dela."""
    if _remota(raiz):
        return raiz.rstrip("/")
    pasta = Path(raiz)
    if (pasta / "_manifest.json").exists():
        return str(pasta)
    versoes = sorted(p for p in pasta.iterdir() if (p / "_manifest.json").exists())
    if not versoes:
        raise FileNotFoundError(f"nenhuma amostra com _manifest.json em {pasta}")
    return str(versoes[-1])


def ler_manifesto(raiz: str) -> dict[str, Any]:
    return json.loads(_ler_bytes(resolver(raiz), "_manifest.json"))


def ler(raiz: str, recorte: Recorte | None = None) -> DadosCrus:
    raiz = resolver(raiz)
    recorte = recorte or Recorte()
    manifesto = json.loads(_ler_bytes(raiz, "_manifest.json"))
    todas = (*TABELAS, *tabelas_de_fatores(manifesto))
    # Em paralelo: com o bucket, quase todo o tempo é esperar a rede.
    with ThreadPoolExecutor(max_workers=len(todas)) as executor:
        lidas = executor.map(lambda nome: _ler_tabela(raiz, nome), todas)
        arrow: dict[str, pa.Table | None] = dict(zip(todas, lidas, strict=True))
    tabelas = _recortar(arrow, recorte)
    ausentes = frozenset(nome for nome, linhas in tabelas.items() if linhas is None)
    return DadosCrus(
        manifesto=manifesto,
        tabelas={nome: linhas or [] for nome, linhas in tabelas.items()},
        ausentes=ausentes,
    )


def ler_ao_vivo(raiz: str) -> list[Linha]:
    """As partidas do arquivo ao vivo. O arquivo que falta ou fora do formato levanta o erro."""
    conteudo = json.loads(_ler_bytes(resolver(raiz), AO_VIVO))
    partidas = conteudo.get("partidas") if isinstance(conteudo, dict) else None
    if not isinstance(partidas, list):
        raise ValueError(f"{AO_VIVO} sem a lista de partidas")
    return partidas


def sobrepor_ao_vivo(crus: DadosCrus, partidas: list[Linha]) -> tuple[DadosCrus, int]:
    """O silver/matches com o status e o placar do arquivo ao vivo, pelo `match_id`; e quantas
    partidas do arquivo entraram. A linha fora do formato e o jogo fora do recorte ficam de fora."""
    por_id: dict[str, Linha] = {}
    for p in partidas:
        if (
            isinstance(p, dict)
            and isinstance(p.get("match_id"), str)
            and p.get("status") in STATUS_AO_VIVO
            and all(_gols(p.get(lado)) for lado in ("score_home", "score_away"))
        ):
            por_id[p["match_id"]] = p
    jogos: list[Linha] = []
    for jogo in crus.tabelas[JOGOS]:
        vivo = por_id.get(jogo["match_id"])
        if vivo is None:
            jogos.append(jogo)
            continue
        casa, fora = vivo.get("score_home"), vivo.get("score_away")
        jogos.append(
            {
                **jogo,
                "status": vivo["status"],
                "score_home": casa,
                "score_away": fora,
                "outcome": _resultado(casa, fora) if vivo["status"] == "finished" else None,
            }
        )
    aplicadas = sum(j["match_id"] in por_id for j in crus.tabelas[JOGOS])
    return replace(crus, tabelas={**crus.tabelas, JOGOS: jogos}), aplicadas


def _gols(valor: object) -> bool:
    return valor is None or (isinstance(valor, int) and not isinstance(valor, bool) and valor >= 0)


def _resultado(casa: int | None, fora: int | None) -> str | None:
    """O `outcome` do silver: "home", "draw" ou "away"."""
    if casa is None or fora is None:
        return None
    return "home" if casa > fora else "away" if casa < fora else "draw"


def tabelas_de_fatores(manifesto: dict[str, Any]) -> tuple[str, ...]:
    """Os `gold/match_features_<liga>` do manifesto: uma liga nova com modelo entra sozinha."""
    arquivos = manifesto.get("files")
    if not isinstance(arquivos, list):
        return FATORES_SEM_MANIFESTO
    return tuple(
        sorted(
            caminho.removesuffix(".parquet")
            for f in arquivos
            if isinstance(f, dict)
            and isinstance(caminho := f.get("path"), str)
            and caminho.startswith(PREFIXO_DOS_FATORES)
            and caminho.endswith(".parquet")
        )
    )


def _ler_tabela(raiz: str, nome: str) -> pa.Table | None:
    try:
        return _ler_parquet(raiz, f"{nome}.parquet")
    except (OSError, HTTPException, pa.ArrowException):  # HTTPException: o download cortado
        if nome in OBRIGATORIAS:
            raise
        return None


def _recortar(arrow: dict[str, pa.Table | None], recorte: Recorte) -> dict[str, list[Linha] | None]:
    da_plataforma = pc.scalar(True)
    if recorte.ligas:
        da_plataforma = da_plataforma & pc.field("league_id").isin(sorted(recorte.ligas))
    if recorte.ocultas:
        da_plataforma = da_plataforma & ~pc.field("league_id").isin(sorted(recorte.ocultas))
    if recorte.temporada_minima is not None:
        da_plataforma = da_plataforma & (pc.field("season") >= recorte.temporada_minima)

    jogos = _obrigatoria(arrow, JOGOS).filter(da_plataforma)
    ids = jogos["match_id"].unique()
    times = pa.concat_arrays([jogos["home_team_id"].unique(), jogos["away_team_id"].unique()])
    do_jogo = pc.field("match_id").isin(ids)
    do_time = pc.field("team_id").isin(times)

    def opcional(nome: str, recortar: Callable[[pa.Table], pa.Table]) -> list[Linha] | None:
        tabela = arrow[nome]
        if tabela is None:
            return None
        try:
            return recortar(tabela).to_pylist()
        except (KeyError, pa.ArrowException):  # uma coluna que sumiu ou mudou de tipo
            return None

    resultado: dict[str, list[Linha] | None] = {
        JOGOS: jogos.to_pylist(),
        TIMES: _obrigatoria(arrow, TIMES).filter(do_time).to_pylist(),
        CLASSIFICACAO: opcional(CLASSIFICACAO, lambda t: t.filter(da_plataforma & do_time)),
        NOTICIAS: opcional(NOTICIAS, lambda t: _noticias(t, recorte.noticias_por_idioma)),
    }
    for nome in (*POR_JOGO, *(n for n in arrow if n.startswith(PREFIXO_DOS_FATORES))):
        resultado[nome] = opcional(nome, lambda t: t.filter(do_jogo))
    return resultado


def _obrigatoria(arrow: dict[str, pa.Table | None], nome: str) -> pa.Table:
    tabela = arrow[nome]
    if tabela is None:  # _ler_tabela já levanta o erro; isto só satisfaz o tipo
        raise FileNotFoundError(nome)
    return tabela


def _noticias(noticias: pa.Table, por_idioma: int | None) -> pa.Table:
    noticias = noticias.drop_columns([c for c in noticias.column_names if c in COLUNAS_PESADAS])
    if por_idioma is None:
        return noticias
    noticias = noticias.sort_by([("published_at", "descending")])
    idiomas = noticias["language"].unique().to_pylist()
    if not idiomas:  # sem notícias, a tabela vazia (o concat de nada levanta erro)
        return noticias
    return pa.concat_tables(
        noticias.filter(pc.field("language") == idioma).slice(0, por_idioma) for idioma in idiomas
    )


def _ler_parquet(raiz: str, caminho: str) -> pa.Table:
    if _remota(raiz):
        return pq.read_table(pa.BufferReader(_ler_bytes(raiz, caminho)))
    return pq.read_table(Path(raiz) / caminho)


def _ler_bytes(raiz: str, caminho: str) -> bytes:
    if _remota(raiz):
        with urlopen(f"{raiz}/{caminho}", timeout=60) as resposta:  # noqa: S310 (fonte configurada)
            return resposta.read()
    return (Path(raiz) / caminho).read_bytes()


def _remota(raiz: str) -> bool:
    return raiz.startswith(("https://", "http://"))
