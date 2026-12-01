"""O chat na API: quem pode perguntar, o que vai aos agentes e o stream que volta."""

import asyncio
import json
import uuid
from collections.abc import AsyncIterator, Iterator
from datetime import date
from typing import Any
from urllib.parse import parse_qs, urlsplit

import httpx
import pytest
from httpx import AsyncClient

from soccer_hub_api import chat
from soccer_hub_api.main import create_app

from .conftest import APP_URL, running, settings_for, sign_in
from .fake_agentes import FakeAgentes, serve
from .fake_google import FakeGoogle

pytestmark = pytest.mark.anyio

MESMA_ORIGEM = {"origin": APP_URL}
SEGREDO = "pergunta-que-nao-pode-ir-para-o-log"


@pytest.fixture(scope="session")
def fake_agentes() -> Iterator[FakeAgentes]:
    fake = FakeAgentes()
    server = serve(fake)
    yield fake
    server.should_exit = True


@pytest.fixture
def agentes(fake_agentes: FakeAgentes) -> FakeAgentes:
    fake_agentes.reset()
    return fake_agentes


def _app(google: FakeGoogle, database: str, **extra: str) -> Any:
    return create_app(
        settings_for(
            database,
            APP_URL=APP_URL,
            GOOGLE_DISCOVERY_URL=google.discovery_url,
            AGENTS_TOKEN_INTERNO="token-interno",
            **extra,
        )
    )


@pytest.fixture
async def api(
    google: FakeGoogle, migrated_database: str, agentes: FakeAgentes
) -> AsyncIterator[AsyncClient]:
    app = _app(
        google,
        migrated_database,
        CHAT_AGENTES_URL=agentes.base_url,
        CHAT_EMAILS_PERMITIDOS=" outra@example.com , Torcedor@Example.com",
    )
    async with running(app) as http:
        yield http


def _run(*mensagens: tuple[str, str], **extra: Any) -> dict[str, Any]:
    return {
        "threadId": str(uuid.uuid4()),
        "runId": str(uuid.uuid4()),
        "state": {},
        "messages": [
            {"id": f"m{i}", "role": papel, "content": texto}
            for i, (papel, texto) in enumerate(mensagens)
        ],
        "tools": [{"name": "do_navegador", "description": "x", "parameters": {}}],
        "context": [],
        "forwardedProps": {"usuario": {"nome": "Outra Pessoa"}},
        **extra,
    }


def _eventos(sse: str) -> list[dict[str, Any]]:
    return [json.loads(linha[6:]) for linha in sse.splitlines() if linha.startswith("data: ")]


async def _perguntar(api: AsyncClient, *mensagens: tuple[str, str], **extra: Any) -> Any:
    return await api.post("/api/chat", json=_run(*mensagens, **extra), headers=MESMA_ORIGEM)


async def test_sem_login_e_401(api: AsyncClient) -> None:
    assert (await _perguntar(api, ("user", "oi"))).status_code == 401


async def test_de_outro_site_e_403(api: AsyncClient) -> None:
    await sign_in(api)
    resposta = await api.post(
        "/api/chat", json=_run(("user", "oi")), headers={"origin": "https://outro.site"}
    )
    assert resposta.status_code == 403


async def test_a_pergunta_vai_aos_agentes_e_o_stream_volta(
    api: AsyncClient, agentes: FakeAgentes
) -> None:
    await sign_in(api)
    assert (await api.get("/api/auth/me")).json()["chat_liberado"] is True
    await api.put("/api/conta/time-do-coracao", json={"time_id": "flamengo"}, headers=MESMA_ORIGEM)
    historico = [("user", f"pergunta {i}") for i in range(12)]
    resposta = await _perguntar(
        api,
        *historico,
        ("tool", "resultado bruto"),
        ("assistant", ""),
        ("user", "Quem lidera?"),
    )

    assert resposta.status_code == 200
    assert resposta.headers["content-type"].startswith("text/event-stream")
    assert ": ping" in resposta.text
    tipos = [e["type"] for e in _eventos(resposta.text)]
    assert tipos[0] == "RUN_STARTED" and tipos[-1] == "RUN_FINISHED"

    corpo = agentes.pedidos[-1]
    mensagens = corpo["messages"]
    # Só o texto das últimas trocas: nada de ferramenta, de vazio ou do que o navegador mandou.
    assert len(mensagens) == chat.JANELA
    assert {m["role"] for m in mensagens} == {"user"}
    assert mensagens[-1]["content"] == "Quem lidera?"
    assert (corpo["tools"], corpo["context"], corpo["state"]) == ([], [], None)
    # Quem pergunta é a API que diz, pela sessão: só o primeiro nome.
    usuario = corpo["forwardedProps"]["usuario"]
    assert usuario == {"nome": "Torcedor", "time_do_coracao": {"nome_curto": "Flamengo"}}
    assert corpo["forwardedProps"]["agora"]
    assert agentes.cabecalhos[-1]["x-token-interno"] == "token-interno"


async def test_email_fora_da_lista_e_403(
    google: FakeGoogle,
    migrated_database: str,
    agentes: FakeAgentes,
    capsys: pytest.CaptureFixture[str],
) -> None:
    app = _app(
        google,
        migrated_database,
        CHAT_AGENTES_URL=agentes.base_url,
        CHAT_EMAILS_PERMITIDOS="outra@example.com",
        LOG_LEVEL="info",
    )
    async with running(app) as http:
        await sign_in(http)
        assert (await http.get("/api/auth/me")).json()["chat_liberado"] is False
        resposta = await _perguntar(http, ("user", "oi"))
    assert (resposta.status_code, resposta.json()) == (403, {"error": "chat_nao_liberado"})
    assert agentes.pedidos == []
    saida = capsys.readouterr().out
    # O log da recusa diz quem pelo id, nunca pelo e-mail (nem o da lista).
    assert "chat negado" in saida
    assert "@example.com" not in saida


async def test_lista_vazia_nao_libera_ninguem(
    google: FakeGoogle, migrated_database: str, agentes: FakeAgentes
) -> None:
    app = _app(google, migrated_database, CHAT_AGENTES_URL=agentes.base_url)
    async with running(app) as http:
        await sign_in(http)
        assert (await http.get("/api/auth/me")).json()["chat_liberado"] is False
        assert (await _perguntar(http, ("user", "oi"))).status_code == 403


@pytest.mark.parametrize(
    ("mensagens", "extra", "codigo"),
    [
        ([("user", "oi"), ("assistant", "olá")], {}, "entrada_invalida"),
        ([], {}, "entrada_invalida"),
        ([("user", "x" * (chat.TAMANHO_MAXIMO + 1))], {}, "pergunta_longa"),
        ([("user", "oi")], {"threadId": "não-é-uuid"}, "entrada_invalida"),
        ([("user", "oi")], {"runId": "com espaço"}, "entrada_invalida"),
    ],
)
async def test_entrada_invalida_e_400(
    api: AsyncClient,
    agentes: FakeAgentes,
    mensagens: list[tuple[str, str]],
    extra: dict[str, Any],
    codigo: str,
) -> None:
    await sign_in(api)
    resposta = await _perguntar(api, *mensagens, **extra)
    assert (resposta.status_code, resposta.json()) == (400, {"error": codigo})
    assert agentes.pedidos == []


async def test_agentes_fora_do_ar_e_503(
    google: FakeGoogle, migrated_database: str, api: AsyncClient
) -> None:
    await sign_in(api)
    assert (await _perguntar(api, ("user", "oi [503]"))).status_code == 503

    sem_agentes = _app(google, migrated_database, CHAT_EMAILS_PERMITIDOS="torcedor@example.com")
    async with running(sem_agentes) as http:
        await sign_in(http)
        resposta = await _perguntar(http, ("user", "oi"))
    assert (resposta.status_code, resposta.json()) == (503, {"error": "chat_indisponivel"})


async def test_agente_que_corta_ganha_o_evento_final(api: AsyncClient) -> None:
    await sign_in(api)
    fim = _eventos((await _perguntar(api, ("user", "oi [corta]"))).text)[-1]
    assert (fim["type"], fim["code"]) == ("RUN_ERROR", "agente_interrompido")


async def test_o_teto_encerra_e_derruba_o_run_nos_agentes(
    api: AsyncClient, agentes: FakeAgentes, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(chat, "TETO_SEGUNDOS", 0.5)
    await sign_in(api)
    fim = _eventos((await _perguntar(api, ("user", "oi [trava]"))).text)[-1]
    assert (fim["type"], fim["code"]) == ("RUN_ERROR", "tempo_esgotado")
    # A API fechou a conexão, e o run do outro lado foi cancelado.
    for _ in range(50):
        if agentes.cancelados:
            break
        await asyncio.sleep(0.05)
    assert agentes.cancelados == 1


async def test_a_cota_do_dia(
    google: FakeGoogle, migrated_database: str, agentes: FakeAgentes
) -> None:
    app = _app(
        google,
        migrated_database,
        CHAT_AGENTES_URL=agentes.base_url,
        CHAT_EMAILS_PERMITIDOS="torcedor@example.com",
        CHAT_PERGUNTAS_POR_DIA="1",
    )
    async with running(app) as http:
        await sign_in(http)
        assert (await _perguntar(http, ("user", "oi"))).status_code == 200
        resposta = await _perguntar(http, ("user", "de novo"))
    assert (resposta.status_code, resposta.json()) == (429, {"error": "cota_do_dia"})


def test_a_cota_zera_no_dia_seguinte_e_zero_e_sem_limite() -> None:
    dia = [date(2026, 11, 13)]
    cota = chat.CotaDoDia(2, hoje=lambda: dia[0])
    pessoa = uuid.uuid4()
    assert [cota.consumir(pessoa) for _ in range(3)] == [True, True, False]
    assert cota.consumir(uuid.uuid4()) is True
    dia[0] = date(2026, 11, 14)
    assert cota.consumir(pessoa) is True
    sem_limite = chat.CotaDoDia(0)
    assert all(sem_limite.consumir(pessoa) for _ in range(100))


async def test_o_log_nao_leva_a_pergunta_nem_o_email(
    google: FakeGoogle,
    migrated_database: str,
    agentes: FakeAgentes,
    capsys: pytest.CaptureFixture[str],
) -> None:
    app = _app(
        google,
        migrated_database,
        CHAT_AGENTES_URL=agentes.base_url,
        CHAT_EMAILS_PERMITIDOS="torcedor@example.com",
        LOG_LEVEL="info",
        APP_ENV="local",
    )
    async with running(app) as http:
        await sign_in(http)
        await _perguntar(http, ("user", f"oi {SEGREDO}"))
        await _perguntar(http, ("user", f"[corta] {SEGREDO}"))
    saida = capsys.readouterr().out
    assert "desfecho=concluido" in saida
    assert "desfecho=agente_interrompido" in saida
    assert SEGREDO not in saida
    assert "torcedor@example.com" not in saida


@pytest.mark.parametrize(
    ("voltar", "destino"),
    [
        ("/perguntar", "/perguntar"),
        ("/times/flamengo", "/times/flamengo"),
        ("//outro.site", "/"),
        ("/\\outro.site", "/"),
        ("https://outro.site", "/"),
        ("", "/"),
    ],
)
async def test_o_login_volta_so_para_um_caminho_do_site(
    api: AsyncClient, google: FakeGoogle, voltar: str, destino: str
) -> None:
    inicio = await api.get("/api/auth/login", params={"voltar": voltar})
    async with httpx.AsyncClient() as navegador:
        aprovado = await navegador.get(inicio.headers["location"])
    callback = urlsplit(aprovado.headers["location"])
    params = {k: v[0] for k, v in parse_qs(callback.query).items()}
    resposta = await api.get("/api/auth/callback", params=params)
    assert resposta.headers["location"] == f"{APP_URL}{destino}"


class _RespostaFalsa:
    def __init__(self) -> None:
        self.fechada = False

    async def aiter_lines(self) -> AsyncIterator[str]:
        yield 'data: {"type": "RUN_STARTED"}'
        await asyncio.sleep(60)

    async def aclose(self) -> None:
        self.fechada = True


async def test_navegador_que_sai_fecha_a_conexao_com_os_agentes() -> None:
    resposta = _RespostaFalsa()
    stream = chat._repassar(resposta, uuid.uuid4())  # pyright: ignore[reportArgumentType]
    assert "RUN_STARTED" in await anext(stream)
    # O Starlette fecha o gerador quando a conexão do navegador cai.
    await stream.aclose()
    assert resposta.fechada


async def test_no_cloud_run_a_api_manda_o_id_token_e_nao_o_token_interno(
    migrated_database: str, agentes: FakeAgentes
) -> None:
    settings = settings_for(
        migrated_database,
        APP_ENV="qa",
        CHAT_AGENTES_URL=agentes.base_url,
        AGENTS_TOKEN_INTERNO="token-interno",
    )

    async def id_token() -> str:
        return "id-token-de-teste"

    cliente = chat.ClienteDosAgentes(settings, id_token=id_token)
    resposta = await cliente.abrir(_run(("user", "oi")))
    await resposta.aread()
    await resposta.aclose()
    await cliente.fechar()
    assert agentes.cabecalhos[-1]["authorization"] == "Bearer id-token-de-teste"
    assert "x-token-interno" not in agentes.cabecalhos[-1]


# --- as conversas guardadas (ADR 0015) --------------------------------------------------------


def _com_ids(corpo: dict[str, Any], *ids: str) -> dict[str, Any]:
    """Ids únicos nas mensagens, como os do site (o `_run` numera de m0, e dois runs colidiriam)."""
    for mensagem, id_ in zip(corpo["messages"], ids, strict=True):
        mensagem["id"] = id_
    return corpo


async def test_a_troca_fica_guardada_e_aparece_na_lista(api: AsyncClient) -> None:
    await sign_in(api)
    thread = str(uuid.uuid4())

    resposta = await _perguntar(api, ("user", "Quem lidera?"), threadId=thread)

    assert _eventos(resposta.text)[-1]["type"] == "RUN_FINISHED"
    lista = (await api.get("/api/conversas")).json()
    assert [(c["titulo"], c["thread_id"], c["mensagens"]) for c in lista] == [
        ("Quem lidera?", thread, 2)
    ]
    conversa = (await api.get(f"/api/conversas/{thread}")).json()
    assert [(m["role"], m["texto"]) for m in conversa["mensagens"]] == [
        ("user", "Quem lidera?"),
        ("assistant", "Oi!"),
    ]
    # Sem busca de vídeo, a resposta vem sem vídeo.
    assert all(m["video"] is None for m in conversa["mensagens"])


async def test_o_video_da_resposta_fica_guardado(api: AsyncClient) -> None:
    await sign_in(api)
    thread = str(uuid.uuid4())
    await _perguntar(api, ("user", "Me mostra notícias do Flamengo [video]"), threadId=thread)

    resposta = (await api.get(f"/api/conversas/{thread}")).json()["mensagens"][1]

    assert resposta["texto"] == "Oi!"
    assert resposta["video"] == {
        "video_id": "dQw4w9WgXcQ",
        "titulo": "Flamengo: notícias de hoje",
        "canal": "Canal",
    }


async def test_as_perguntas_seguintes_entram_na_mesma_conversa(api: AsyncClient) -> None:
    await sign_in(api)
    thread = str(uuid.uuid4())
    primeiro = _com_ids(_run(("user", "primeira"), threadId=thread), "u1")
    segundo = _com_ids(
        _run(("user", "primeira"), ("assistant", "Oi!"), ("user", "segunda"), threadId=thread),
        "u1",
        "a1",
        "u2",
    )
    for corpo in (primeiro, segundo):
        await api.post("/api/chat", json=corpo, headers=MESMA_ORIGEM)

    lista = (await api.get("/api/conversas")).json()
    assert [(c["titulo"], c["mensagens"]) for c in lista] == [("primeira", 4)]
    mensagens = (await api.get(f"/api/conversas/{thread}")).json()["mensagens"]
    assert [m["texto"] for m in mensagens] == ["primeira", "Oi!", "segunda", "Oi!"]


async def test_run_que_nao_termina_bem_nao_grava_nada(api: AsyncClient) -> None:
    await sign_in(api)
    await _perguntar(api, ("user", "oi [corta]"))
    await _perguntar(api, ("user", "oi [503]"))
    assert (await api.get("/api/conversas")).json() == []


async def test_falha_ao_gravar_nao_derruba_o_chat_nem_vai_para_o_log(
    google: FakeGoogle,
    migrated_database: str,
    agentes: FakeAgentes,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    async def quebra(*_args: Any) -> None:
        raise RuntimeError(f"banco fora do ar: {SEGREDO}")

    monkeypatch.setattr(chat, "registrar_troca", quebra)
    app = _app(
        google,
        migrated_database,
        CHAT_AGENTES_URL=agentes.base_url,
        CHAT_EMAILS_PERMITIDOS="torcedor@example.com",
        LOG_LEVEL="info",
    )
    async with running(app) as http:
        await sign_in(http)
        resposta = await _perguntar(http, ("user", f"oi {SEGREDO}"))

    assert resposta.status_code == 200
    assert _eventos(resposta.text)[-1]["type"] == "RUN_FINISHED"
    saida = capsys.readouterr().out
    assert "conversa não gravada" in saida
    assert "RuntimeError" in saida
    # Só o tipo do erro: a mensagem dele pode trazer o texto da conversa.
    assert SEGREDO not in saida


async def test_banco_lento_nao_segura_o_fim_da_resposta(
    api: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    async def demora(*_args: Any) -> None:
        await asyncio.sleep(30)

    monkeypatch.setattr(chat, "registrar_troca", demora)
    monkeypatch.setattr(chat, "TEMPO_PARA_GRAVAR_SEGUNDOS", 0.2)
    await sign_in(api)

    resposta = await asyncio.wait_for(_perguntar(api, ("user", "oi")), timeout=10)

    assert _eventos(resposta.text)[-1]["type"] == "RUN_FINISHED"


async def test_o_log_da_gravacao_nao_leva_o_texto_da_conversa(
    google: FakeGoogle,
    migrated_database: str,
    agentes: FakeAgentes,
    capsys: pytest.CaptureFixture[str],
) -> None:
    app = _app(
        google,
        migrated_database,
        CHAT_AGENTES_URL=agentes.base_url,
        CHAT_EMAILS_PERMITIDOS="torcedor@example.com",
        LOG_LEVEL="info",
    )
    async with running(app) as http:
        await sign_in(http)
        thread = str(uuid.uuid4())
        await _perguntar(http, ("user", f"oi {SEGREDO}"), threadId=thread)
        titulo = (await http.get(f"/api/conversas/{thread}")).json()["titulo"]
    saida = capsys.readouterr().out
    # Está no banco (é o que se guarda), mas nunca no log.
    assert SEGREDO in titulo
    assert "conversa gravada" in saida
    assert SEGREDO not in saida
