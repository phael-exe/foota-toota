"""A captura da resposta do chat (ADR 0015): puro, sem banco, só os eventos do stream."""

import json
import uuid

import pytest

from soccer_hub_api.chat import _Captura, _Registro, _video_do_resultado
from soccer_hub_api.conversas import TAMANHO_MAXIMO_DO_TEXTO

VIDEO = '{"video": {"video_id": "dQw4w9WgXcQ", "titulo": "Flamengo: notícias", "canal": "Canal"}}'


def _texto(id_: str, *deltas: str) -> list[dict]:
    return [
        {"type": "TEXT_MESSAGE_START", "messageId": id_, "role": "assistant"},
        *({"type": "TEXT_MESSAGE_CONTENT", "messageId": id_, "delta": d} for d in deltas),
        {"type": "TEXT_MESSAGE_END", "messageId": id_},
    ]


def _ver(*eventos: dict) -> _Captura:
    captura = _Captura()
    for evento in eventos:
        captura.ver(evento)
    return captura


def test_o_texto_e_a_soma_dos_trechos() -> None:
    resposta = _ver(*_texto("m1", "O **Arsenal** ", "lidera.")).resposta()
    assert resposta is not None
    assert (resposta.id, resposta.role, resposta.texto) == (
        "m1",
        "assistant",
        "O **Arsenal** lidera.",
    )
    assert resposta.video is None


def test_o_texto_antes_e_depois_da_ferramenta_vira_dois_paragrafos() -> None:
    captura = _ver(
        *_texto("m1", "Vou consultar."),
        {"type": "TOOL_CALL_RESULT", "toolCallId": "t1", "content": "concluída"},
        *_texto("m2", "O Arsenal lidera."),
    )
    resposta = captura.resposta()
    assert resposta is not None
    # O id é o da primeira mensagem do run.
    assert (resposta.id, resposta.texto) == ("m1", "Vou consultar.\n\nO Arsenal lidera.")


def test_o_video_vem_do_resultado_da_busca() -> None:
    captura = _ver(
        {"type": "TOOL_CALL_RESULT", "toolCallId": "t1", "content": VIDEO},
        *_texto("m1", "Achei."),
    )
    resposta = captura.resposta()
    assert resposta is not None
    assert resposta.video is not None
    assert (resposta.video.video_id, resposta.video.canal) == ("dQw4w9WgXcQ", "Canal")


def test_resposta_so_com_video_ganha_um_id_proprio() -> None:
    resposta = _ver({"type": "TOOL_CALL_RESULT", "content": VIDEO}).resposta()
    assert resposta is not None
    assert resposta.texto == ""
    assert uuid.UUID(resposta.id)


@pytest.mark.parametrize("conteudo", ["concluída", "falhou", "", "[1]", '{"video": null}'])
def test_resultado_comum_nao_e_video(conteudo: str) -> None:
    assert _video_do_resultado(conteudo) is None
    assert _ver({"type": "TOOL_CALL_RESULT", "content": conteudo}).resposta() is None


def _video_json(**campos: object) -> str:
    base = {"video_id": "dQw4w9WgXcQ", "titulo": "T", "canal": "C"}
    return json.dumps({"video": {**base, **campos}})


@pytest.mark.parametrize(
    "video_id",
    ["curto", "dQw4w9WgXcQ0", 'dQw4w9WgXc"', "<script>aa", "../../etc/p", "", None, 12345678901],
)
def test_id_de_video_fora_do_padrao_nao_e_guardado(video_id: object) -> None:
    assert _video_do_resultado(_video_json(video_id=video_id)) is None


@pytest.mark.parametrize("campo", ["titulo", "canal"])
@pytest.mark.parametrize("valor", ["", None, 7, "x" * 500])
def test_video_sem_titulo_ou_canal_ou_grande_demais_nao_e_guardado(
    campo: str, valor: object
) -> None:
    assert _video_do_resultado(_video_json(**{campo: valor})) is None
    assert _video_do_resultado(_video_json()) is not None


def test_sem_texto_nem_video_nao_ha_resposta_para_guardar() -> None:
    assert _Captura().resposta() is None
    assert _ver(*_texto("m1", "   ")).resposta() is None


def test_o_texto_e_cortado_no_limite() -> None:
    resposta = _ver(*_texto("m1", "x" * (TAMANHO_MAXIMO_DO_TEXTO + 500))).resposta()
    assert resposta is not None
    assert len(resposta.texto) == TAMANHO_MAXIMO_DO_TEXTO


def test_eventos_estranhos_nao_quebram_a_captura() -> None:
    captura = _ver(
        {},
        {"type": "TEXT_MESSAGE_CONTENT", "delta": "sem start"},
        {"type": "TEXT_MESSAGE_START", "messageId": 5},
        {"type": "TEXT_MESSAGE_CONTENT", "messageId": "m", "delta": 7},
        {"type": "TOOL_CALL_RESULT", "content": 7},
        {"type": "RUN_STARTED"},
    )
    assert captura.resposta() is None


@pytest.mark.anyio
async def test_um_evento_fora_do_formato_nao_derruba_a_gravacao() -> None:
    # messageId acima de 100 caracteres: montar a MensagemGuardada falha, e isso não pode sair da
    # gravação (derrubaria o stream antes do RUN_FINISHED).
    captura = _ver(*_texto("m" * 101, "Resposta."))
    with pytest.raises(ValueError):
        captura.resposta()
    registro = _Registro(None, uuid.uuid4(), uuid.uuid4(), None)  # pyright: ignore[reportArgumentType]
    await registro.gravar(captura)
