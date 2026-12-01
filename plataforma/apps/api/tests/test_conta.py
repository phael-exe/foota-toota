"""O time do coração: só quem está logado escolhe, e só um time que a plataforma mostra."""

import pytest
from httpx import AsyncClient

from .conftest import APP_URL, query, sign_in

pytestmark = pytest.mark.anyio

ROTA = "/api/conta/time-do-coracao"
MESMA_ORIGEM = {"origin": APP_URL}


async def test_escolher_trocar_e_limpar_o_time(api: AsyncClient) -> None:
    await sign_in(api)
    assert (await api.get("/api/auth/me")).json()["time_do_coracao"] is None

    escolhido = await api.put(ROTA, json={"time_id": "flamengo"}, headers=MESMA_ORIGEM)
    assert escolhido.status_code == 200
    assert escolhido.json()["nome_curto"] == "Flamengo"
    assert (await api.get("/api/auth/me")).json()["time_do_coracao"]["id"] == "flamengo"

    await api.put(ROTA, json={"time_id": "atletico-mg"}, headers=MESMA_ORIGEM)
    time = (await api.get("/api/auth/me")).json()["time_do_coracao"]
    assert (time["id"], time["nome_curto"]) == ("atletico-mg", "Atlético-MG")

    assert (await api.delete(ROTA, headers=MESMA_ORIGEM)).status_code == 204
    assert (await api.get("/api/auth/me")).json()["time_do_coracao"] is None


async def test_time_que_nao_existe_e_404_e_nao_grava(
    api: AsyncClient, migrated_database: str
) -> None:
    await sign_in(api)
    resposta = await api.put(ROTA, json={"time_id": "time-inventado"}, headers=MESMA_ORIGEM)
    assert resposta.status_code == 404
    # No banco, e não só no /me, que já devolve nulo para um time que a fonte não tem.
    assert query(migrated_database, "SELECT time_do_coracao FROM users") == [(None,)]


async def test_sem_login_e_401(api: AsyncClient) -> None:
    assert (await api.put(ROTA, json={"time_id": "flamengo"})).status_code == 401
    assert (await api.delete(ROTA)).status_code == 401


async def test_outra_origem_e_403_e_nao_grava(api: AsyncClient) -> None:
    await sign_in(api)
    de_fora = {"origin": "https://outro-site.example"}
    assert (await api.put(ROTA, json={"time_id": "flamengo"}, headers=de_fora)).status_code == 403
    assert (await api.get("/api/auth/me")).json()["time_do_coracao"] is None


async def test_o_time_fica_gravado_na_pessoa(api: AsyncClient, migrated_database: str) -> None:
    await sign_in(api)
    await api.put(ROTA, json={"time_id": "flamengo"}, headers=MESMA_ORIGEM)
    linhas = query(migrated_database, "SELECT time_do_coracao FROM users")
    assert linhas == [("flamengo",)]
