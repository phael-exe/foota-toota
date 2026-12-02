"""A recarga: a versão nova do bucket troca o repositório; a falha mantém o antigo."""

import asyncio
import json
import time
from datetime import timedelta
from pathlib import Path
from types import SimpleNamespace
from typing import Any, cast

import pytest

from soccer_hub_api.futebol import carga as carga_modulo
from soccer_hub_api.futebol.carga import INTERVALO_NA_RESERVA, CargaDoFutebol
from soccer_hub_api.futebol.repositorio import FiltroPartidas, RepositorioFutebol

pytestmark = pytest.mark.anyio


class Falso:
    """Só o que a recarga consulta: quantas ligas e quantos jogos."""

    def __init__(self, nome: str, *, ligas: int = 4, jogos: int = 100) -> None:
        self.nome, self._ligas, self._jogos = nome, ligas, jogos

    async def ligas(self) -> list[object]:
        return [object()] * self._ligas

    async def partidas(self, filtro: FiltroPartidas) -> list[object]:
        return [object()] * self._jogos


def _fonte(pasta: Path, versao: str) -> str:
    (pasta / "_manifest.json").write_text(json.dumps({"version": versao}), encoding="utf-8")
    return str(pasta)


def _repo(nome: str, **tamanho: int) -> RepositorioFutebol:
    return cast(RepositorioFutebol, Falso(nome, **tamanho))


def _nome(carga: CargaDoFutebol) -> str:
    return cast(Falso, carga.atual()).nome


def _carga(
    fonte: str, montar: Any, intervalo: timedelta | None, *, reserva: bool = False
) -> CargaDoFutebol:
    return CargaDoFutebol(fonte, montar, _repo("antigo"), "v1", intervalo, reserva=reserva)


async def test_a_versao_nova_troca_o_repositorio(tmp_path: Path) -> None:
    carga = _carga(_fonte(tmp_path, "v2"), lambda: _repo("novo"), timedelta(0))
    assert _nome(carga) == "antigo"  # quem pergunta não espera a recarga
    await asyncio.sleep(0.2)
    assert (_nome(carga), carga.versao) == ("novo", "v2")


async def test_a_mesma_versao_nao_monta_de_novo(tmp_path: Path) -> None:
    def montar() -> RepositorioFutebol:
        raise AssertionError("não devia montar")

    carga = _carga(_fonte(tmp_path, "v1"), montar, timedelta(0))
    await carga.recarregar()
    assert (_nome(carga), carga.versao) == ("antigo", "v1")


async def test_a_falha_mantem_o_retrato_antigo(tmp_path: Path) -> None:
    def montar() -> RepositorioFutebol:
        raise ConnectionError

    carga = _carga(_fonte(tmp_path, "v2"), montar, timedelta(0))
    await carga.recarregar()
    assert (_nome(carga), carga.versao) == ("antigo", "v1")


@pytest.mark.parametrize(
    "tamanho",
    [{"ligas": 0}, {"jogos": 49}],
    ids=["sem ligas", "menos da metade dos jogos"],
)
async def test_a_exportacao_pela_metade_e_recusada(tmp_path: Path, tamanho: dict[str, int]) -> None:
    carga = _carga(_fonte(tmp_path, "v2"), lambda: _repo("novo", **tamanho), timedelta(0))
    await carga.recarregar()
    assert (_nome(carga), carga.versao) == ("antigo", "v1")


async def test_a_metade_dos_jogos_ainda_passa(tmp_path: Path) -> None:
    carga = _carga(_fonte(tmp_path, "v2"), lambda: _repo("novo", jogos=50), timedelta(0))
    await carga.recarregar()
    assert (_nome(carga), carga.versao) == ("novo", "v2")


async def test_a_versao_recusada_nao_monta_de_novo(tmp_path: Path) -> None:
    montagens = 0

    def montar() -> RepositorioFutebol:
        nonlocal montagens
        montagens += 1
        return _repo("novo", ligas=0)

    carga = _carga(_fonte(tmp_path, "v2"), montar, timedelta(0))
    await carga.recarregar()
    await carga.recarregar()
    assert montagens == 1


async def test_na_reserva_o_bucket_vale_mesmo_menor(tmp_path: Path) -> None:
    carga = _carga(
        _fonte(tmp_path, "v2"), lambda: _repo("bucket", jogos=10), timedelta(hours=1), reserva=True
    )
    await carga.recarregar()
    assert (_nome(carga), carga.versao, carga.reserva) == ("bucket", "v2", False)


async def test_na_reserva_a_mesma_versao_da_amostra_no_bucket_tambem_tira_da_reserva(
    tmp_path: Path,
) -> None:
    # A amostra copia a versão do bucket: a reserva e o bucket de volta podem ter a mesma.
    carga = _carga(
        _fonte(tmp_path, "v1"), lambda: _repo("bucket"), timedelta(hours=1), reserva=True
    )
    await carga.recarregar()
    assert (_nome(carga), carga.versao, carga.reserva) == ("bucket", "v1", False)


async def test_na_reserva_o_bucket_sem_ligas_e_recusado(tmp_path: Path) -> None:
    carga = _carga(
        _fonte(tmp_path, "v2"), lambda: _repo("vazio", ligas=0), timedelta(hours=1), reserva=True
    )
    await carga.recarregar()
    assert (_nome(carga), carga.versao, carga.reserva) == ("antigo", "v1", True)


async def test_na_reserva_cada_falha_dobra_a_espera(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    montagens = 0

    def montar() -> RepositorioFutebol:
        nonlocal montagens
        montagens += 1
        raise ConnectionError

    carga = _carga(_fonte(tmp_path, "v2"), montar, timedelta(hours=1), reserva=True)
    inicio = time.monotonic()
    await carga.recarregar()  # a 1ª falha: a espera passa de 1 para 2 minutos

    def conferir_em(segundos: float) -> None:
        monkeypatch.setattr(
            carga_modulo, "time", SimpleNamespace(monotonic=lambda: inicio + segundos)
        )
        carga.atual()

    conferir_em(INTERVALO_NA_RESERVA.total_seconds() + 1)
    await asyncio.sleep(0.2)
    assert montagens == 1
    conferir_em(3 * INTERVALO_NA_RESERVA.total_seconds() + 1)
    await asyncio.sleep(0.2)
    assert montagens == 2


async def test_na_reserva_confere_a_cada_minuto(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    carga = _carga(
        _fonte(tmp_path, "v2"), lambda: _repo("bucket"), timedelta(hours=1), reserva=True
    )
    depois = time.monotonic() + INTERVALO_NA_RESERVA.total_seconds()
    monkeypatch.setattr(carga_modulo, "time", SimpleNamespace(monotonic=lambda: depois))
    carga.atual()
    await asyncio.sleep(0.2)
    assert _nome(carga) == "bucket"


async def test_sem_intervalo_nao_confere(tmp_path: Path) -> None:
    carga = _carga(_fonte(tmp_path, "v2"), lambda: _repo("novo"), None)
    carga.atual()
    await asyncio.sleep(0.2)
    assert _nome(carga) == "antigo"


async def test_antes_do_intervalo_nao_confere(tmp_path: Path) -> None:
    carga = _carga(_fonte(tmp_path, "v2"), lambda: _repo("novo"), timedelta(hours=1))
    carga.atual()
    await asyncio.sleep(0.2)
    assert _nome(carga) == "antigo"
