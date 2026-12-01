"""O que a tela recebe de cada ferramenta: "concluída", "falhou" ou o vídeo validado (ADR 0014)."""

import json

import pytest
from langchain_core.messages import ToolMessage

from soccer_hub_agents.agent.tela import (
    TAMANHO_MAXIMO_DO_CANAL,
    TAMANHO_MAXIMO_DO_TITULO,
    resultado_para_a_tela,
)

ID = "dQw4w9WgXcQ"


def _saida(conteudo: object, status: str = "success") -> ToolMessage:
    texto = conteudo if isinstance(conteudo, str) else json.dumps(conteudo)
    return ToolMessage(content=texto, tool_call_id="c1", status=status)  # pyright: ignore[reportArgumentType]


def _video(**extra: object) -> dict:
    return {"video": {"id": ID, "titulo": "Flamengo: notícias", "canal": "Canal", **extra}}


def test_o_video_vai_a_tela_so_com_os_tres_campos() -> None:
    saida = _saida(_video(url="https://www.youtube.com/watch?v=x", duracao_s=510))
    resultado = json.loads(resultado_para_a_tela("buscar_video", saida))
    assert resultado == {
        "video": {"video_id": ID, "titulo": "Flamengo: notícias", "canal": "Canal"}
    }


@pytest.mark.parametrize(
    "id_ruim",
    [
        "curto",
        "dQw4w9WgXcQ0",
        'dQw4w9WgXc"',
        "dQw4w9Wg Xc",
        "<script>aa",
        "../../etc/p",
        "dQw4w9WgXc/",
        "",
        None,
        12345678901,
    ],
)
def test_id_fora_do_padrao_nao_chega_a_tela(id_ruim: object) -> None:
    saida = _saida({"video": {"id": id_ruim, "titulo": "T", "canal": "C"}})
    assert resultado_para_a_tela("buscar_video", saida) == "concluída"


@pytest.mark.parametrize(
    "conteudo",
    [
        {"motivo": "nao_encontrado"},
        {"video": None},
        {"video": "dQw4w9WgXcQ"},
        {"video": {"id": ID, "titulo": "", "canal": "C"}},
        {"video": {"id": ID, "titulo": "T", "canal": "   "}},
        {"video": {"id": ID, "titulo": 7, "canal": "C"}},
        "isso nao e json",
        "[1, 2]",
        '"texto"',
    ],
)
def test_sem_video_valido_so_concluida(conteudo: object) -> None:
    assert resultado_para_a_tela("buscar_video", _saida(conteudo)) == "concluída"


def test_titulo_e_canal_gigantes_sao_cortados() -> None:
    saida = _saida(_video(titulo="t" * 5000, canal="c" * 5000))
    video = json.loads(resultado_para_a_tela("buscar_video", saida))["video"]
    assert len(video["titulo"]) == TAMANHO_MAXIMO_DO_TITULO
    assert len(video["canal"]) == TAMANHO_MAXIMO_DO_CANAL


def test_o_titulo_vai_como_texto_e_nao_e_interpretado() -> None:
    saida = _saida(_video(titulo='<img src=x onerror="alert(1)">'))
    video = json.loads(resultado_para_a_tela("buscar_video", saida))["video"]
    # Texto puro: quem exibe (o React) escapa. O agente não tira nem troca nada além do tamanho.
    assert video["titulo"] == '<img src=x onerror="alert(1)">'


def test_qualquer_outra_ferramenta_continua_so_concluida() -> None:
    dados = _saida({"exportada_em": "2026-10-19", **_video()})
    assert resultado_para_a_tela("versao_dos_dados", dados) == "concluída"
    # Nem a ferramenta de vídeo nomeada diferente vaza o dado.
    assert resultado_para_a_tela("jogos", _saida(_video())) == "concluída"


def test_falha_da_ferramenta_e_falhou_mesmo_na_de_video() -> None:
    assert resultado_para_a_tela("buscar_video", _saida(_video(), status="error")) == "falhou"
    assert resultado_para_a_tela("time", _saida("boom", status="error")) == "falhou"


def test_saida_sem_conteudo_nao_quebra() -> None:
    assert resultado_para_a_tela("buscar_video", None) == "concluída"
    assert resultado_para_a_tela("buscar_video", object()) == "concluída"
