"""A subida com os dados de futebol: o bucket fora do ar não impede a API de subir."""

import shutil
from collections.abc import AsyncIterator
from pathlib import Path

import pyarrow.parquet as pq
import pytest
from httpx import AsyncClient

from soccer_hub_api.futebol.repositorio import FiltroPartidas
from soccer_hub_api.main import create_app
from tests.conftest import running, settings_for
from tests.futebol.conftest import AMOSTRA
from tests.futebol.test_rotas import SEM_BANCO

pytestmark = pytest.mark.anyio

FORA_DO_AR = "/caminho/que/nao/existe"


@pytest.fixture
async def na_reserva() -> AsyncIterator[AsyncClient]:
    app = create_app(settings_for(SEM_BANCO, FUTEBOL_FONTE=FORA_DO_AR))
    async with running(app) as http:
        assert app.state.futebol.reserva
        yield http


async def test_sem_o_bucket_a_api_sobe_com_a_reserva_e_avisa(na_reserva: AsyncClient) -> None:
    versao = (await na_reserva.get("/api/futebol/versao")).json()
    assert versao["amostra"] is True
    assert len((await na_reserva.get("/api/futebol/ligas")).json()) == 12


async def test_na_reserva_a_recarga_segue_ligada_para_voltar_ao_bucket() -> None:
    app = create_app(settings_for(SEM_BANCO, FUTEBOL_FONTE=FORA_DO_AR))
    async with running(app):
        # Depois de sair da reserva, a carga segue conferindo no intervalo normal.
        assert app.state.futebol._intervalo == 30 * 60  # noqa: SLF001


async def test_o_bucket_sem_nenhuma_liga_tambem_cai_para_a_reserva(tmp_path: Path) -> None:
    vazio = tmp_path / AMOSTRA.name
    shutil.copytree(AMOSTRA, vazio)
    jogos = vazio / "silver/matches.parquet"
    pq.write_table(pq.read_table(jogos).slice(0, 0), jogos)
    app = create_app(settings_for(SEM_BANCO, FUTEBOL_FONTE=str(vazio)))
    async with running(app) as http:
        assert app.state.futebol.reserva
        assert len((await http.get("/api/futebol/ligas")).json()) == 12


async def test_sem_o_bucket_e_sem_a_reserva_a_api_nao_sobe() -> None:
    settings = settings_for(SEM_BANCO, FUTEBOL_FONTE=FORA_DO_AR, FUTEBOL_RESERVA=FORA_DO_AR)
    with pytest.raises(FileNotFoundError):
        async with running(create_app(settings)):
            pass


async def test_a_liga_oculta_sai_do_ar() -> None:
    settings = settings_for(SEM_BANCO, FUTEBOL_LIGAS_OCULTAS=" la_liga, epl ")
    app = create_app(settings)
    async with running(app) as http:
        ligas = (await http.get("/api/futebol/ligas")).json()
        assert len(ligas) == 10
        assert not {liga["id"] for liga in ligas} & {"la_liga", "epl"}
        assert (await http.get("/api/futebol/ligas/epl")).status_code == 404
        jogos = await app.state.futebol.atual().partidas(FiltroPartidas())
        assert not {j.liga_id for j in jogos} & {"la_liga", "epl"}
