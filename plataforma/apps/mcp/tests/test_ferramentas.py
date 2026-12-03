"""As ferramentas do MCP contra a API de verdade, com a amostra congelada."""

import httpx2
import pytest
from fastmcp import Client
from fastmcp.exceptions import ToolError

from soccer_hub_api.main import create_app as create_api
from soccer_hub_api.settings import Settings as ApiSettings
from soccer_hub_mcp.api import ClienteDaApi
from soccer_hub_mcp.servidor import criar_servidor, enxuto, resumo_do_time

from .conftest import AMOSTRA, SEM_BANCO

pytestmark = pytest.mark.anyio


async def chamar(mcp: Client, ferramenta: str, argumentos: dict | None = None) -> dict:
    resultado = await mcp.call_tool(ferramenta, argumentos or {})
    assert resultado.structured_content is not None
    return resultado.structured_content


FERRAMENTAS = {
    "buscar_time",
    "ligas",
    "classificacao",
    "jogos",
    "jogo",
    "time",
    "confronto",
    "buscar_video",
    "noticias",
    "versao_dos_dados",
}


async def test_as_ferramentas_e_as_descricoes(mcp: Client) -> None:
    ferramentas = {t.name: t for t in await mcp.list_tools()}
    assert set(ferramentas) == FERRAMENTAS
    assert all(t.description for t in ferramentas.values())
    assert (
        "buscar_time" in (ferramentas["time"].input_schema["properties"]["time_id"]["description"])
    )


async def test_buscar_time_pelo_apelido(mcp: Client) -> None:
    resultado = await chamar(mcp, "buscar_time", {"nome": "Galo"})
    assert resultado["times"][0]["id"] == "atletico-mg"


async def test_classificacao_enxuta(mcp: Client) -> None:
    tabela = await chamar(mcp, "classificacao", {"liga_id": "epl"})
    assert tabela["linhas"][0]["posicao"] == 1
    # Sem o escudo, que só serve à tela.
    assert "escudo_url" not in tabela["linhas"][0]["time"]


async def test_jogos_de_um_time_e_o_detalhe(mcp: Client) -> None:
    lista = await chamar(
        mcp, "jogos", {"time_id": "arsenal", "status": "encerrada", "recentes": True, "limite": 3}
    )
    jogos = lista["jogos"]
    assert len(jogos) == 3
    assert all("arsenal" in (j["mandante"]["id"], j["visitante"]["id"]) for j in jogos)
    assert lista["resumo"]["jogos"] == 3
    detalhe = await chamar(mcp, "jogo", {"jogo_id": jogos[0]["id"]})
    assert detalhe["partida"]["id"] == jogos[0]["id"]


async def test_time_confronto_noticias_e_versao(mcp: Client) -> None:
    assert (await chamar(mcp, "time", {"time_id": "flamengo"}))["time"]["id"] == "flamengo"
    confronto = await chamar(mcp, "confronto", {"time_a": "celtic", "time_b": "rangers"})
    assert confronto["partidas"]
    noticias = (await chamar(mcp, "noticias", {"limite": 3}))["noticias"]
    assert 0 < len(noticias) <= 3
    versao = await chamar(mcp, "versao_dos_dados", {})
    assert versao["amostra"] is True


async def test_buscar_video_acha_o_video_e_deixa_so_o_que_importa(mcp: Client) -> None:
    resultado = await chamar(mcp, "buscar_video", {"busca": "Flamengo notícias", "recentes": True})
    assert resultado["video"]["id"] == "dQw4w9WgXcQ"
    assert resultado["video"]["canal"] == "Canal de Teste"
    # Sem o motivo nulo: o `enxuto` tira o que não ajuda o modelo.
    assert "motivo" not in resultado


async def test_buscar_video_de_um_jogo_agendado_e_de_um_encerrado(mcp: Client) -> None:
    lista = await chamar(mcp, "jogos", {"time_id": "arsenal", "status": "agendada"})
    resultado = await chamar(
        mcp, "buscar_video", {"busca": "melhores momentos", "jogo_id": lista["jogos"][0]["id"]}
    )
    assert resultado == {"motivo": "jogo_nao_encerrado"}

    lista = await chamar(mcp, "jogos", {"status": "encerrada", "limite": 1})
    achou = await chamar(
        mcp, "buscar_video", {"busca": "melhores momentos", "jogo_id": lista["jogos"][0]["id"]}
    )
    # O YouTube falso só tem um vídeo de notícias do Flamengo: o título não casa com o jogo.
    assert achou == {"motivo": "nao_encontrado"}


async def test_buscar_video_sem_a_chave_diz_que_esta_indisponivel() -> None:
    sem_chave = create_api(
        ApiSettings.model_validate(
            {
                "APP_ENV": "local",
                "LOG_LEVEL": "warning",
                "DATABASE_URL": SEM_BANCO,
                "APP_URL": "http://localhost:3000",
                "AUTH_SECRET": "teste-" + "x" * 32,
                "GOOGLE_CLIENT_ID": "cliente",
                "GOOGLE_CLIENT_SECRET": "segredo",
                "FUTEBOL_FONTE": str(AMOSTRA),
            }
        )
    )
    async with sem_chave.router.lifespan_context(sem_chave):
        api = ClienteDaApi("http://api", httpx2.ASGITransport(app=sem_chave))
        async with Client(criar_servidor(api)) as client:
            resultado = await chamar(client, "buscar_video", {"busca": "Flamengo notícias"})
        await api.fechar()
    assert resultado == {"motivo": "indisponivel"}


@pytest.mark.parametrize(
    ("ferramenta", "argumentos", "mensagem"),
    [
        ("time", {"time_id": "time-inventado"}, "não encontrado"),
        ("jogo", {"jogo_id": "isso nao e um id"}, "id de jogo inválido"),
        ("buscar_video", {"busca": "Flamengo", "jogo_id": "nao e id"}, "id de jogo inválido"),
        ("buscar_video", {"busca": "ab"}, "at least 3"),
        (
            "buscar_video",
            {"busca": "Flamengo", "jogo_id": "epl/2020-01-01/a-x-b"},
            "não encontrado",
        ),
        ("classificacao", {"liga_id": "liga-inventada"}, "não encontrad"),
    ],
)
async def test_erro_vira_mensagem_que_o_modelo_entende(
    mcp: Client, ferramenta: str, argumentos: dict, mensagem: str
) -> None:
    with pytest.raises(ToolError, match=mensagem):
        await mcp.call_tool(ferramenta, argumentos)


def test_enxuto_tira_nulos_e_escudo() -> None:
    assert enxuto({"a": None, "b": [{"escudo_url": "x", "c": 1}], "d": 0}) == {
        "b": [{"c": 1}],
        "d": 0,
    }


async def test_o_resumo_da_campanha_soma_pelo_lado_do_time(mcp: Client) -> None:
    lista = await chamar(
        mcp, "jogos", {"time_id": "flamengo", "status": "encerrada", "recentes": True, "limite": 5}
    )
    # Coritiba 2x2, Palmeiras 1x1, Flamengo 2x1 e 3x1, Vasco 1x4, na amostra de 30/11/2026.
    assert lista["resumo"] == {
        "jogos": 5,
        "vitorias": 3,
        "empates": 2,
        "derrotas": 0,
        "gols_pro": 12,
        "gols_contra": 6,
    }


async def test_sem_time_ou_sem_placar_nao_ha_resumo(mcp: Client) -> None:
    sem_time = await chamar(mcp, "jogos", {"liga_id": "epl", "limite": 2})
    assert "resumo" not in sem_time
    proximos = await chamar(mcp, "jogos", {"time_id": "arsenal", "status": "agendada"})
    assert "resumo" not in proximos


def test_o_jogo_ao_vivo_nao_entra_no_resumo() -> None:
    def jogo(status: str, mandante: int, visitante: int) -> dict:
        return {
            "status": status,
            "mandante": {"id": "a"},
            "placar": {"mandante": mandante, "visitante": visitante},
        }

    resumo = resumo_do_time("a", [jogo("encerrada", 2, 0), jogo("ao_vivo", 0, 1)])
    assert resumo is not None
    assert (resumo["jogos"], resumo["vitorias"], resumo["derrotas"]) == (1, 1, 0)


async def test_buscar_video_mede_a_busca_sem_os_espacos(mcp: Client) -> None:
    # " FC " tem 4 caracteres, mas 2 de busca: o MCP recusa antes, como a API recusaria.
    with pytest.raises(ToolError):
        await mcp.call_tool("buscar_video", {"busca": " FC "})
