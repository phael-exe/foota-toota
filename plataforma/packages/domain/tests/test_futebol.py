from datetime import UTC, date, datetime

import pytest

from soccer_hub_domain.futebol import ResultadoVideo, Video, chave_partida, slug


@pytest.mark.parametrize(
    ("nome", "esperado"),
    [
        ("Atlético-MG", "atletico-mg"),
        ("Club Atlético de Madrid", "club-atletico-de-madrid"),
        ("Brighton & Hove Albion", "brighton-hove-albion"),
        ("  São Paulo  ", "sao-paulo"),
        ("St Johnstone", "st-johnstone"),
    ],
)
def test_slug_tira_acento_e_simbolo(nome: str, esperado: str) -> None:
    assert slug(nome) == esperado


def test_a_chave_da_partida_leva_a_data() -> None:
    chave = chave_partida("scottish_premiership", date(2026, 4, 25), "celtic", "rangers")
    assert chave == "scottish_premiership/2026-04-25/celtic-x-rangers"


def test_o_mesmo_confronto_em_datas_diferentes_tem_chaves_diferentes() -> None:
    primeira = chave_partida("scottish_premiership", date(2025, 9, 1), "celtic", "rangers")
    segunda = chave_partida("scottish_premiership", date(2026, 4, 25), "celtic", "rangers")
    assert primeira != segunda


def test_o_resultado_do_video_aceita_o_video_ou_o_motivo() -> None:
    video = Video(
        id="dQw4w9WgXcQ",
        titulo="Corinthians x Bahia | melhores momentos",
        canal="Canal",
        publicado_em=datetime(2026, 10, 19, 3, 0, tzinfo=UTC),
        duracao_s=510,
        url="https://www.youtube.com/watch?v=dQw4w9WgXcQ",
    )
    assert ResultadoVideo(video=video, motivo=None).video == video
    assert ResultadoVideo(video=None, motivo="nao_encontrado").motivo == "nao_encontrado"


def test_o_motivo_de_nao_haver_video_e_de_uma_lista_fechada() -> None:
    with pytest.raises(ValueError, match="motivo"):
        ResultadoVideo(video=None, motivo="porque_sim")  # pyright: ignore[reportArgumentType]
