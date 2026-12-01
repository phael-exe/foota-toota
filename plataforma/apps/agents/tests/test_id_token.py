import httpx2
import pytest

from soccer_hub_agents.id_token import RENOVAR_APOS_SEGUNDOS, IdToken

pytestmark = pytest.mark.anyio


async def test_pede_ao_metadata_server_com_o_publico_e_renova_antes_de_vencer() -> None:
    pedidos: list[httpx2.Request] = []

    def metadata(pedido: httpx2.Request) -> httpx2.Response:
        pedidos.append(pedido)
        return httpx2.Response(200, text=f"token-{len(pedidos)}\n")

    agora = [0.0]
    token = IdToken(
        "https://servico.run.app",
        transporte=httpx2.MockTransport(metadata),
        relogio=lambda: agora[0],
    )
    assert await token() == "token-1"
    assert await token() == "token-1"
    assert len(pedidos) == 1
    assert pedidos[0].headers["metadata-flavor"] == "Google"
    assert pedidos[0].url.params["audience"] == "https://servico.run.app"

    agora[0] = RENOVAR_APOS_SEGUNDOS + 1
    assert await token() == "token-2"


async def test_falha_do_metadata_server_sobe() -> None:
    token = IdToken(
        "https://servico.run.app",
        transporte=httpx2.MockTransport(lambda _: httpx2.Response(404)),
    )
    with pytest.raises(httpx2.HTTPStatusError):
        await token()
