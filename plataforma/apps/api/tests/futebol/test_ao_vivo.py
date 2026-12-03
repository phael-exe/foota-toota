"""O placar ao vivo: o arquivo ao lado do manifesto, por cima da exportação do dia."""

import asyncio
import json
from datetime import datetime, timedelta
from functools import cache
from pathlib import Path
from typing import Any, cast

import pytest

from soccer_hub_api.futebol import fonte as fonte_modulo
from soccer_hub_api.futebol.carga import CargaDoFutebol
from soccer_hub_api.futebol.fonte import AO_VIVO, DadosCrus, Linha, ler, sobrepor_ao_vivo
from soccer_hub_api.futebol.memoria import RepositorioMemoria, aplicar_ao_vivo, versao_dos_dados
from soccer_hub_api.futebol.normalizar import _utc, normalizar
from soccer_hub_api.futebol.repositorio import FiltroPartidas, RepositorioFutebol
from soccer_hub_domain.futebol import Partida, Placar
from tests.futebol.conftest import AMOSTRA

pytestmark = pytest.mark.anyio


@cache
def _crus() -> DadosCrus:
    return ler(str(AMOSTRA))


@cache
def _agendado() -> Linha:
    """O primeiro jogo agendado da Premier League na amostra."""
    return min(
        (
            j
            for j in _crus().tabelas["silver/matches"]
            if j["league_id"] == "epl" and j["status"] == "scheduled"
        ),
        key=lambda j: j["kickoff_utc"],
    )


def _meia_hora_depois() -> datetime:
    return _utc(_agendado()["kickoff_utc"]) + timedelta(minutes=30)


@cache
def _base() -> RepositorioMemoria:
    """A amostra meia hora depois do começo do jogo, com as linhas cruas guardadas."""
    agora = _meia_hora_depois()
    dados = normalizar(_crus(), agora=agora)
    return RepositorioMemoria(dados, versao_dos_dados(_crus(), dados), crus=_crus(), agora=agora)


def _vivo(status: str = "in_play", casa: int | None = 1, fora: int | None = 0) -> Linha:
    return {
        "match_id": _agendado()["match_id"],
        "league_id": "epl",
        "status": status,
        "score_home": casa,
        "score_away": fora,
        "atualizado_em": "2026-11-30T18:00:00+00:00",
    }


async def _ao_vivo(repo: RepositorioFutebol) -> list[Partida]:
    return await repo.partidas(FiltroPartidas(status="ao_vivo"))


def test_o_arquivo_troca_status_placar_e_resultado_pelo_match_id() -> None:
    crus, aplicadas = sobrepor_ao_vivo(
        _crus(), [_vivo("finished", 2, 2), {"match_id": "nao-existe", "status": "in_play"}]
    )
    assert aplicadas == 1
    (linha,) = [j for j in crus.tabelas["silver/matches"] if j["match_id"] == _vivo()["match_id"]]
    assert (linha["status"], linha["score_home"], linha["score_away"], linha["outcome"]) == (
        "finished",
        2,
        2,
        "draw",
    )
    # A exportação continua como estava: o ao vivo é sempre aplicado sobre ela.
    assert _agendado()["status"] == "scheduled"


@pytest.mark.parametrize(
    "linha",
    [
        {"match_id": "ID", "status": "half_time", "score_home": 1, "score_away": 0},
        {"status": "in_play", "score_home": 1, "score_away": 0},
        {"match_id": "ID", "status": "in_play", "score_home": "1", "score_away": 0},
        "nem um objeto",
    ],
    ids=["status desconhecido", "sem match_id", "placar em texto", "fora do formato"],
)
def test_a_linha_fora_do_formato_fica_de_fora(linha: Any) -> None:
    if isinstance(linha, dict) and linha.get("match_id") == "ID":
        linha = {**linha, "match_id": _agendado()["match_id"]}
    _, aplicadas = sobrepor_ao_vivo(_crus(), [linha])
    assert aplicadas == 0


async def test_o_jogo_ao_vivo_tem_o_placar_parcial_e_nao_conta_como_resultado() -> None:
    base = _base()
    assert await _ao_vivo(base) == []
    repo = base.com_ao_vivo([_vivo()])
    (partida,) = await _ao_vivo(repo)
    assert (partida.placar, partida.intervalo) == (Placar(mandante=1, visitante=0), None)

    ano = partida.temporada
    assert repo.calcular_classificacao("epl", ano) == base.calcular_classificacao("epl", ano)
    assert await repo.classificacao("epl", ano) == await base.classificacao("epl", ano)
    for time_id in (partida.mandante.id, partida.visitante.id):
        antes, depois = await base.time(time_id), await repo.time(time_id)
        assert antes is not None and depois is not None
        campanha = ("posicao", "forma", "em_casa", "fora")
        assert [getattr(depois, c) for c in campanha] == [getattr(antes, c) for c in campanha]
        # O jogo em andamento continua entre os próximos do time.
        assert partida in depois.proximas
    a, b = partida.mandante.id, partida.visitante.id
    assert await repo.confronto(a, b) == await base.confronto(a, b)


async def test_o_jogo_encerrado_no_arquivo_conta_na_tabela() -> None:
    base = _base()
    repo = base.com_ao_vivo([_vivo("finished", 1, 0)])
    ano = _agendado()["season"]

    def jogos(linhas: list[Any]) -> int:
        return sum(linha.jogos for linha in linhas)

    antes = jogos(base.calcular_classificacao("epl", ano))
    assert jogos(repo.calcular_classificacao("epl", ano)) == antes + 2


class Falso:
    def __init__(self, nome: str) -> None:
        self.nome = nome

    async def ligas(self) -> list[object]:
        return [object()]

    async def partidas(self, filtro: FiltroPartidas) -> list[object]:
        return [object()] * 100


def _nome(carga: CargaDoFutebol) -> str:
    return cast(Falso, carga.atual()).nome


def _manifesto(pasta: Path, versao: str = "v1") -> str:
    (pasta / "_manifest.json").write_text(json.dumps({"version": versao}), encoding="utf-8")
    return str(pasta)


def _arquivo(pasta: Path, partidas: Any, gerado_em: str = "2026-11-30T18:00:00+00:00") -> None:
    caminho = pasta / AO_VIVO
    caminho.parent.mkdir(exist_ok=True)
    caminho.write_text(json.dumps({"gerado_em": gerado_em, "partidas": partidas}), "utf-8")


class Sobrepor:
    """Conta as remontagens; o nome do repositório diz o placar que entrou."""

    def __init__(self) -> None:
        self.vezes = 0

    def __call__(self, repo: RepositorioFutebol, partidas: list[Linha]) -> RepositorioFutebol:
        self.vezes += 1
        placar = "".join(f"{p['score_home']}x{p['score_away']}" for p in partidas)
        return cast(RepositorioFutebol, Falso(f"{cast(Falso, repo).nome}+{placar}"))


def _carga(
    fonte: str,
    sobrepor: Any,
    *,
    ao_vivo: timedelta | None = timedelta(minutes=1),
    reserva: bool = False,
) -> CargaDoFutebol:
    return CargaDoFutebol(
        fonte,
        lambda: cast(RepositorioFutebol, Falso("novo")),
        cast(RepositorioFutebol, Falso("antigo")),
        "v1",
        None,
        reserva=reserva,
        ao_vivo=ao_vivo,
        sobrepor=sobrepor,
    )


async def test_so_a_lista_nova_remonta_o_repositorio(tmp_path: Path) -> None:
    sobrepor = Sobrepor()
    carga = _carga(_manifesto(tmp_path), sobrepor)
    _arquivo(tmp_path, [_linha(1, 0)])
    await carga.sobrepor_ao_vivo()
    assert (_nome(carga), sobrepor.vezes) == ("antigo+1x0", 1)
    # Regravado sem mudança (só o gerado_em): não remonta.
    _arquivo(tmp_path, [_linha(1, 0)], gerado_em="2026-11-30T18:05:00+00:00")
    await carga.sobrepor_ao_vivo()
    assert sobrepor.vezes == 1
    _arquivo(tmp_path, [_linha(2, 0)])
    await carga.sobrepor_ao_vivo()
    assert (_nome(carga), sobrepor.vezes) == ("antigo+1x0+2x0", 2)


def _linha(casa: int, fora: int) -> Linha:
    return {"match_id": "m1", "status": "in_play", "score_home": casa, "score_away": fora}


@pytest.mark.parametrize(
    "conteudo",
    [None, "{nao e json", json.dumps({"partidas": "nenhuma"}), json.dumps([1, 2])],
    ids=["sem o arquivo", "json quebrado", "partidas fora do formato", "sem o objeto"],
)
async def test_o_arquivo_que_falta_ou_nao_se_le_mantem_o_repositorio(
    tmp_path: Path, conteudo: str | None
) -> None:
    sobrepor = Sobrepor()
    carga = _carga(_manifesto(tmp_path), sobrepor)
    if conteudo is not None:
        (tmp_path / "ao_vivo").mkdir()
        (tmp_path / AO_VIVO).write_text(conteudo, encoding="utf-8")
    await carga.sobrepor_ao_vivo()
    assert (_nome(carga), sobrepor.vezes) == ("antigo", 0)


async def test_a_remontagem_que_falha_mantem_o_repositorio(tmp_path: Path) -> None:
    def sobrepor(repo: RepositorioFutebol, partidas: list[Linha]) -> RepositorioFutebol:
        raise ValueError("dado ruim")

    carga = _carga(_manifesto(tmp_path), sobrepor)
    _arquivo(tmp_path, [_linha(1, 0)])
    await carga.sobrepor_ao_vivo()
    assert _nome(carga) == "antigo"


async def test_vencido_o_intervalo_a_requisicao_confere_o_ao_vivo(tmp_path: Path) -> None:
    carga = _carga(_manifesto(tmp_path), Sobrepor(), ao_vivo=timedelta(0))
    _arquivo(tmp_path, [_linha(1, 0)])
    assert _nome(carga) == "antigo"  # quem pergunta não espera
    await asyncio.sleep(0.2)
    assert _nome(carga) == "antigo+1x0"


@pytest.mark.parametrize(("ao_vivo", "reserva"), [(None, False), (timedelta(0), True)])
async def test_desligado_ou_na_reserva_nao_confere(
    tmp_path: Path, ao_vivo: timedelta | None, *, reserva: bool
) -> None:
    carga = _carga(_manifesto(tmp_path), Sobrepor(), ao_vivo=ao_vivo, reserva=reserva)
    _arquivo(tmp_path, [_linha(1, 0)])
    carga.atual()
    await asyncio.sleep(0.2)
    assert _nome(carga) == "antigo"


async def test_a_versao_nova_recebe_o_arquivo_de_novo(tmp_path: Path) -> None:
    sobrepor = Sobrepor()
    carga = _carga(_manifesto(tmp_path), sobrepor)
    _arquivo(tmp_path, [_linha(1, 0)])
    await carga.sobrepor_ao_vivo()
    _manifesto(tmp_path, "v2")
    await carga.recarregar()
    assert (_nome(carga), carga.versao, sobrepor.vezes) == ("novo+1x0", "v2", 2)


async def test_o_ao_vivo_remonta_sem_baixar_os_parquets(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def sem_parquet(*_: object) -> RepositorioFutebol:
        raise AssertionError("não devia ler os parquets")

    monkeypatch.setattr(fonte_modulo, "_ler_parquet", sem_parquet)
    carga = CargaDoFutebol(
        _manifesto(tmp_path),
        sem_parquet,
        _base(),
        "v1",
        None,
        ao_vivo=timedelta(minutes=1),
        sobrepor=aplicar_ao_vivo,
    )
    _arquivo(tmp_path, [_vivo(casa=0, fora=3)])
    await carga.sobrepor_ao_vivo()
    (partida,) = await _ao_vivo(carga.atual())
    assert partida.placar == Placar(mandante=0, visitante=3)
    assert (await carga.atual().versao()).versao == AMOSTRA.name
