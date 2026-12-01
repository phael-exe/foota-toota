"""As conversas do chat por pessoa (ADR 0015): rotas, gravação e limites, contra o Postgres."""

import asyncio
import json
import uuid
from collections.abc import AsyncIterator, Iterator
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy import create_engine, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from soccer_hub_api import conversas
from soccer_hub_api.conversas import (
    LIMITE_DE_CONVERSAS,
    MAX_DE_MENSAGENS,
    MensagemGuardada,
    VideoGuardado,
    registrar_troca,
    titulo_da,
)
from soccer_hub_api.db import create_engine as create_async_engine

from .conftest import APP_URL, sign_in
from .fake_google import FakeGoogle

pytestmark = pytest.mark.anyio

MESMA_ORIGEM = {"origin": APP_URL}
ROTA = "/api/conversas"


def executar(url: str, sql: str, **params: Any) -> list[Any]:
    """Escreve (ou lê) direto no banco de teste, fora da API: monta cenários que a API não monta."""
    engine = create_engine(url)
    try:
        with engine.begin() as conexao:
            resultado = conexao.execute(text(sql), params)
            return list(resultado.all()) if resultado.returns_rows else []
    finally:
        engine.dispose()


def _pessoa(url: str, email: str = "torcedor@example.com") -> uuid.UUID:
    linhas = executar(
        url,
        "INSERT INTO users (google_sub, email, name) VALUES (:sub, :email, 'Pessoa') RETURNING id",
        sub=f"google-{uuid.uuid4()}",
        email=email,
    )
    return linhas[0][0]


def _conversa_antiga(url: str, user_id: uuid.UUID, dias: int, titulo: str = "Antiga") -> uuid.UUID:
    """Uma conversa com a data no passado: o INSERT não passa pelo gatilho do `updated_at`."""
    thread_id = uuid.uuid4()
    executar(
        url,
        "INSERT INTO conversas (user_id, thread_id, titulo, mensagens, updated_at)"
        " VALUES (:u, :t, :titulo, '[]'::jsonb, now() - make_interval(days => :dias))",
        u=user_id,
        t=thread_id,
        titulo=titulo,
        dias=dias,
    )
    return thread_id


def _troca(n: int = 0, *, video: VideoGuardado | None = None) -> tuple[Any, Any]:
    pergunta = MensagemGuardada(id=f"u{n}", role="user", texto=f"pergunta {n}")
    resposta = MensagemGuardada(id=f"a{n}", role="assistant", texto=f"resposta {n}", video=video)
    return pergunta, resposta


@pytest.fixture
def limpo(migrated_database: str) -> Iterator[str]:
    executar(migrated_database, "TRUNCATE users CASCADE")
    yield migrated_database


@pytest.fixture
async def sessionmaker(limpo: str) -> AsyncIterator[async_sessionmaker[AsyncSession]]:
    engine = create_async_engine(limpo)
    yield async_sessionmaker(engine, expire_on_commit=False)
    await engine.dispose()


def _mensagens(url: str, user_id: uuid.UUID, thread_id: uuid.UUID) -> list[dict[str, Any]]:
    linhas = executar(
        url,
        "SELECT mensagens FROM conversas WHERE user_id = :u AND thread_id = :t",
        u=user_id,
        t=thread_id,
    )
    return linhas[0][0] if linhas else []


def _quantas(url: str, user_id: uuid.UUID) -> int:
    return executar(url, "SELECT count(*) FROM conversas WHERE user_id = :u", u=user_id)[0][0]


# --- o título --------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("pergunta", "titulo"),
    [
        ("Quem lidera o Brasileirão?", "Quem lidera o Brasileirão?"),
        ("  Quem   lidera\n o  Brasileirão?  ", "Quem lidera o Brasileirão?"),
        ("   ", "Conversa"),
        ("a" * 80, "a" * 59 + "…"),
    ],
)
def test_o_titulo_e_a_primeira_pergunta_enxuta(pergunta: str, titulo: str) -> None:
    assert titulo_da(pergunta) == titulo
    assert len(titulo_da(pergunta)) <= conversas.TAMANHO_DO_TITULO


# --- a gravação ------------------------------------------------------------------------------


async def test_a_primeira_troca_cria_a_conversa(
    limpo: str, sessionmaker: async_sessionmaker[AsyncSession]
) -> None:
    pessoa, thread = _pessoa(limpo), uuid.uuid4()
    video = VideoGuardado(video_id="dQw4w9WgXcQ", titulo="Melhores momentos", canal="ge tv")
    await registrar_troca(sessionmaker, pessoa, thread, *_troca(0, video=video))

    assert _mensagens(limpo, pessoa, thread) == [
        {"id": "u0", "role": "user", "texto": "pergunta 0"},
        {
            "id": "a0",
            "role": "assistant",
            "texto": "resposta 0",
            "video": {"video_id": "dQw4w9WgXcQ", "titulo": "Melhores momentos", "canal": "ge tv"},
        },
    ]
    titulo = executar(limpo, "SELECT titulo FROM conversas")[0][0]
    assert titulo == "pergunta 0"


async def test_as_trocas_seguintes_entram_na_mesma_conversa_sem_duplicar(
    limpo: str, sessionmaker: async_sessionmaker[AsyncSession]
) -> None:
    pessoa, thread = _pessoa(limpo), uuid.uuid4()
    await registrar_troca(sessionmaker, pessoa, thread, *_troca(0))
    await registrar_troca(sessionmaker, pessoa, thread, *_troca(1))
    # O mesmo pedido outra vez (uma repetição) não dobra as mensagens.
    await registrar_troca(sessionmaker, pessoa, thread, *_troca(1))

    assert [m["id"] for m in _mensagens(limpo, pessoa, thread)] == ["u0", "a0", "u1", "a1"]
    assert _quantas(limpo, pessoa) == 1
    # O título é o da primeira pergunta, e não muda.
    assert executar(limpo, "SELECT titulo FROM conversas")[0][0] == "pergunta 0"


async def test_duas_abas_na_mesma_conversa_nao_perdem_mensagem(
    limpo: str, sessionmaker: async_sessionmaker[AsyncSession]
) -> None:
    pessoa, thread = _pessoa(limpo), uuid.uuid4()
    await asyncio.gather(
        *(registrar_troca(sessionmaker, pessoa, thread, *_troca(n)) for n in range(6))
    )
    ids = {m["id"] for m in _mensagens(limpo, pessoa, thread)}
    assert ids == {f"{p}{n}" for n in range(6) for p in "ua"}
    assert _quantas(limpo, pessoa) == 1


async def test_a_conversa_guarda_so_as_ultimas_100_mensagens(
    limpo: str, sessionmaker: async_sessionmaker[AsyncSession]
) -> None:
    pessoa, thread = _pessoa(limpo), uuid.uuid4()
    for n in range(MAX_DE_MENSAGENS // 2 + 10):
        await registrar_troca(sessionmaker, pessoa, thread, *_troca(n))

    guardadas = _mensagens(limpo, pessoa, thread)
    assert len(guardadas) == MAX_DE_MENSAGENS
    assert guardadas[-1]["id"] == f"a{MAX_DE_MENSAGENS // 2 + 9}"
    # As mais antigas saíram, e a conversa continua começando por uma pergunta inteira.
    assert guardadas[0]["id"] == "u10"


async def test_passando_de_50_conversas_as_mais_antigas_saem(
    limpo: str, sessionmaker: async_sessionmaker[AsyncSession]
) -> None:
    pessoa, outra = _pessoa(limpo), _pessoa(limpo, "outra@example.com")
    threads = [uuid.uuid4() for _ in range(LIMITE_DE_CONVERSAS + 3)]
    await registrar_troca(sessionmaker, outra, uuid.uuid4(), *_troca(0))
    for n, thread in enumerate(threads):
        await registrar_troca(sessionmaker, pessoa, thread, *_troca(n))

    assert _quantas(limpo, pessoa) == LIMITE_DE_CONVERSAS
    ficaram = {
        t
        for (t,) in executar(limpo, "SELECT thread_id FROM conversas WHERE user_id = :u", u=pessoa)
    }
    assert ficaram == set(threads[3:])
    # O limite é por pessoa: a conversa da outra não é tocada.
    assert _quantas(limpo, outra) == 1


async def test_conversa_com_mais_de_90_dias_e_apagada_na_proxima_gravacao(
    limpo: str, sessionmaker: async_sessionmaker[AsyncSession]
) -> None:
    pessoa, outra = _pessoa(limpo), _pessoa(limpo, "outra@example.com")
    velha = _conversa_antiga(limpo, pessoa, dias=100)
    recente = _conversa_antiga(limpo, pessoa, dias=80)
    da_outra = _conversa_antiga(limpo, outra, dias=100)

    await registrar_troca(sessionmaker, pessoa, uuid.uuid4(), *_troca(0))

    ficaram = {
        t
        for (t,) in executar(limpo, "SELECT thread_id FROM conversas WHERE user_id = :u", u=pessoa)
    }
    assert velha not in ficaram
    assert recente in ficaram
    # A limpeza é da pessoa que gravou: a conversa velha da outra espera a vez dela.
    assert _quantas(limpo, outra) == 1
    assert da_outra


async def test_conversa_velha_que_recebe_uma_troca_nao_e_apagada(
    limpo: str, sessionmaker: async_sessionmaker[AsyncSession]
) -> None:
    pessoa = _pessoa(limpo)
    velha = _conversa_antiga(limpo, pessoa, dias=100)
    await registrar_troca(sessionmaker, pessoa, velha, *_troca(0))
    assert [m["id"] for m in _mensagens(limpo, pessoa, velha)] == ["u0", "a0"]


async def test_duas_abas_gravando_perto_do_limite_nao_perdem_a_troca_nova(
    limpo: str, sessionmaker: async_sessionmaker[AsyncSession]
) -> None:
    # 50 conversas: a mais antiga recebe uma troca enquanto outra aba abre a 51ª. Sem uma gravação
    # por pessoa de cada vez, a limpeza da 51ª apagava a antiga logo depois de ela ser gravada.
    for _ in range(5):
        executar(limpo, "DELETE FROM conversas")
        pessoa = _pessoa(limpo, f"{uuid.uuid4()}@example.com")
        antigas = [_conversa_antiga(limpo, pessoa, dias=60 - n) for n in range(LIMITE_DE_CONVERSAS)]
        mais_antiga, nova = antigas[0], uuid.uuid4()
        await asyncio.gather(
            registrar_troca(sessionmaker, pessoa, mais_antiga, *_troca(1)),
            registrar_troca(sessionmaker, pessoa, nova, *_troca(2)),
        )
        assert _quantas(limpo, pessoa) == LIMITE_DE_CONVERSAS
        assert [m["id"] for m in _mensagens(limpo, pessoa, nova)] == ["u2", "a2"]
        # A antiga recebeu a troca: ou ficou (e outra saiu), ou voltou com ela; nunca some.
        assert ["u1", "a1"] == [m["id"] for m in _mensagens(limpo, pessoa, mais_antiga)][-2:]


# --- as rotas --------------------------------------------------------------------------------


async def _entrar(api: AsyncClient, google: FakeGoogle, email: str, url: str) -> uuid.UUID:
    google.reset(email=email)
    await sign_in(api)
    return executar(url, "SELECT id FROM users WHERE email = :e", e=email)[0][0]


async def test_lista_vazia(api: AsyncClient) -> None:
    await sign_in(api)
    resposta = await api.get(ROTA)
    assert (resposta.status_code, resposta.json()) == (200, [])


async def test_a_lista_traz_as_mais_recentes_primeiro_com_a_contagem(
    api: AsyncClient, google: FakeGoogle, migrated_database: str
) -> None:
    pessoa = await _entrar(api, google, "torcedor@example.com", migrated_database)
    antiga = _conversa_antiga(migrated_database, pessoa, dias=5, titulo="Mais antiga")
    nova = _conversa_antiga(migrated_database, pessoa, dias=1, titulo="Mais nova")

    lista = (await api.get(ROTA)).json()

    assert [c["titulo"] for c in lista] == ["Mais nova", "Mais antiga"]
    assert [c["thread_id"] for c in lista] == [str(nova), str(antiga)]
    assert lista[0]["mensagens"] == 0
    assert "atualizada_em" in lista[0]
    # A lista não traz o texto das conversas: só o resumo.
    assert "texto" not in json.dumps(lista)


async def test_abrir_devolve_as_mensagens_com_o_video(
    api: AsyncClient,
    google: FakeGoogle,
    migrated_database: str,
    sessionmaker: async_sessionmaker[AsyncSession],
) -> None:
    pessoa = await _entrar(api, google, "torcedor@example.com", migrated_database)
    thread = uuid.uuid4()
    video = VideoGuardado(video_id="dQw4w9WgXcQ", titulo="Melhores momentos", canal="ge tv")
    await registrar_troca(sessionmaker, pessoa, thread, *_troca(0, video=video))

    resposta = await api.get(f"{ROTA}/{thread}")

    assert resposta.status_code == 200
    corpo = resposta.json()
    assert corpo["thread_id"] == str(thread)
    assert corpo["titulo"] == "pergunta 0"
    assert [m["role"] for m in corpo["mensagens"]] == ["user", "assistant"]
    assert corpo["mensagens"][1]["video"] == {
        "video_id": "dQw4w9WgXcQ",
        "titulo": "Melhores momentos",
        "canal": "ge tv",
    }


async def test_conversa_que_nao_existe_e_404(api: AsyncClient) -> None:
    await sign_in(api)
    assert (await api.get(f"{ROTA}/{uuid.uuid4()}")).status_code == 404
    assert (await api.delete(f"{ROTA}/{uuid.uuid4()}", headers=MESMA_ORIGEM)).status_code == 404
    assert (await api.get(f"{ROTA}/nao-e-uuid")).status_code == 422


async def test_a_conversa_de_outra_pessoa_e_404_e_nao_e_apagada(
    api: AsyncClient,
    google: FakeGoogle,
    migrated_database: str,
    sessionmaker: async_sessionmaker[AsyncSession],
) -> None:
    dona = await _entrar(api, google, "dona@example.com", migrated_database)
    thread = uuid.uuid4()
    await registrar_troca(sessionmaker, dona, thread, *_troca(0))

    await _entrar(api, google, "intrusa@example.com", migrated_database)
    assert (await api.get(f"{ROTA}/{thread}")).status_code == 404
    assert (await api.delete(f"{ROTA}/{thread}", headers=MESMA_ORIGEM)).status_code == 404
    assert (await api.get(ROTA)).json() == []
    # Apagar tudo, para a intrusa, não alcança as da dona.
    assert (await api.delete(ROTA, headers=MESMA_ORIGEM)).status_code == 204

    assert _quantas(migrated_database, dona) == 1


async def test_apagar_uma_e_apagar_todas(
    api: AsyncClient,
    google: FakeGoogle,
    migrated_database: str,
    sessionmaker: async_sessionmaker[AsyncSession],
) -> None:
    pessoa = await _entrar(api, google, "torcedor@example.com", migrated_database)
    primeira, segunda, terceira = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
    for thread in (primeira, segunda, terceira):
        await registrar_troca(sessionmaker, pessoa, thread, *_troca(0))

    assert (await api.delete(f"{ROTA}/{primeira}", headers=MESMA_ORIGEM)).status_code == 204
    assert (await api.get(f"{ROTA}/{primeira}")).status_code == 404
    assert len((await api.get(ROTA)).json()) == 2

    assert (await api.delete(ROTA, headers=MESMA_ORIGEM)).status_code == 204
    assert (await api.get(ROTA)).json() == []


async def test_sem_login_e_401(api: AsyncClient) -> None:
    thread = uuid.uuid4()
    assert (await api.get(ROTA)).status_code == 401
    assert (await api.get(f"{ROTA}/{thread}")).status_code == 401
    assert (await api.delete(f"{ROTA}/{thread}")).status_code == 401
    assert (await api.delete(ROTA)).status_code == 401


async def test_outra_origem_e_403_e_nao_apaga(
    api: AsyncClient,
    google: FakeGoogle,
    migrated_database: str,
    sessionmaker: async_sessionmaker[AsyncSession],
) -> None:
    pessoa = await _entrar(api, google, "torcedor@example.com", migrated_database)
    thread = uuid.uuid4()
    await registrar_troca(sessionmaker, pessoa, thread, *_troca(0))
    de_fora = {"origin": "https://outro-site.example"}

    assert (await api.delete(f"{ROTA}/{thread}", headers=de_fora)).status_code == 403
    assert (await api.delete(ROTA, headers=de_fora)).status_code == 403
    assert _quantas(migrated_database, pessoa) == 1


async def test_remover_a_conta_apaga_as_conversas(
    limpo: str, sessionmaker: async_sessionmaker[AsyncSession]
) -> None:
    pessoa = _pessoa(limpo)
    await registrar_troca(sessionmaker, pessoa, uuid.uuid4(), *_troca(0))
    executar(limpo, "DELETE FROM users WHERE id = :u", u=pessoa)
    assert executar(limpo, "SELECT count(*) FROM conversas")[0][0] == 0


async def test_conversa_vencida_nao_aparece_nem_abre(
    api: AsyncClient, google: FakeGoogle, migrated_database: str
) -> None:
    # A limpeza só roda ao gravar: quem não voltou a conversar ainda tem a vencida no banco.
    pessoa = await _entrar(api, google, "torcedor@example.com", migrated_database)
    vencida = _conversa_antiga(migrated_database, pessoa, dias=100, titulo="Vencida")
    valida = _conversa_antiga(migrated_database, pessoa, dias=80, titulo="Valida")

    lista = (await api.get(ROTA)).json()
    assert [c["thread_id"] for c in lista] == [str(valida)]
    assert (await api.get(f"{ROTA}/{vencida}")).status_code == 404
    assert (await api.get(f"{ROTA}/{valida}")).status_code == 200
