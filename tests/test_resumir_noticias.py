"""Resumos do letreiro de notícias (scripts/resumir_noticias.py), sem rede."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest


RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "scripts"))
_spec = importlib.util.spec_from_file_location(
    "resumir_noticias", RAIZ / "scripts" / "resumir_noticias.py"
)
assert _spec is not None and _spec.loader is not None
rn = importlib.util.module_from_spec(_spec)
# O @dataclass procura o módulo em sys.modules ao montar a classe
sys.modules[_spec.name] = rn
_spec.loader.exec_module(rn)


NOTICIA = rn.Noticia(
    article_id=42,
    titulo="Flamengo vence o Palmeiras no Maracanã",
    descricao="Gol no fim decide o clássico",
    corpo="O Flamengo venceu o Palmeiras por 2 a 1...",
    idioma="pt-BR",
)


def _resposta(texto: str, stop_reason: str = "end_turn"):
    return SimpleNamespace(
        content=[SimpleNamespace(type="text", text=texto)],
        stop_reason=stop_reason,
    )


def test_a_frase_do_claude_vira_o_resumo():
    resposta = _resposta(" Flamengo bate o Palmeiras por 2 a 1 no Maracanã. ")
    resumo = rn.resumo_da_resposta(NOTICIA, resposta)
    assert resumo == rn.Resumo(
        42, "Flamengo bate o Palmeiras por 2 a 1 no Maracanã.", "claude"
    )


def test_o_comentario_do_modelo_no_lugar_da_frase_cai_no_titulo():
    # Os dois casos que apareceram na primeira execução com o teto de 128
    em_tres_linhas = _resposta(
        "Ex-Premier League star, 46, appointed boss of OH Leuven.\n\n"
        "Ajuste: a frase correta, no idioma da notícia:\n\n"
        "Former Premier League star appointed boss of OH Leuven"
    )
    comentario = _resposta(
        "A notícia é um texto sem fato concreto, apenas um título sobre um "
        "jogo antigo do United na Champions League numa quinta-feira, sem "
        "placar nem detalhes."
    )
    for resposta in (em_tres_linhas, comentario):
        assert rn.resumo_da_resposta(NOTICIA, resposta).origem == "titulo"


def test_a_tag_repetida_pelo_modelo_sai_da_frase():
    resposta = _resposta("<noticia>Flamengo bate o Palmeiras no Maracanã.")
    assert rn.resumo_da_resposta(NOTICIA, resposta) == rn.Resumo(
        42, "Flamengo bate o Palmeiras no Maracanã.", "claude"
    )


def test_a_frase_cortada_no_limite_de_tokens_cai_no_titulo():
    resumo = rn.resumo_da_resposta(
        NOTICIA, _resposta("Flamengo bate o", "max_tokens")
    )
    assert resumo == rn.Resumo(42, NOTICIA.titulo, "titulo")


def test_a_recusa_e_a_resposta_vazia_caem_no_titulo():
    assert (
        rn.resumo_da_resposta(NOTICIA, _resposta("", "refusal")).origem
        == "titulo"
    )
    assert rn.resumo_da_resposta(NOTICIA, _resposta("   ")).origem == "titulo"


def test_a_noticia_vai_delimitada_como_dado():
    texto = rn.mensagem(NOTICIA)
    assert texto.startswith("<noticia>\n") and texto.endswith("\n</noticia>")
    assert NOTICIA.titulo in texto and NOTICIA.corpo in texto
    # O sistema manda ignorar instruções de dentro da notícia: o texto vem
    # de feeds de terceiros
    assert "ignore" in rn.SISTEMA


def test_a_mensagem_sem_linha_fina_nem_corpo_leva_so_o_titulo():
    so_titulo = rn.Noticia(1, "Título", "", "", "en")
    assert rn.mensagem(so_titulo) == "<noticia>\nTítulo: Título\n</noticia>"


def test_a_chamada_que_falha_fica_para_a_proxima_execucao():
    def chamar(noticia):
        return (
            None
            if noticia.article_id == 2
            else rn.Resumo(noticia.article_id, "ok", "claude")
        )

    noticias = [rn.Noticia(i, f"t{i}", "", "", "pt") for i in (1, 2, 3)]
    assert [r.article_id for r in rn.resumir(noticias, chamar)] == [1, 3]


def test_as_linhas_gravam_o_modelo_so_dos_resumos_do_claude():
    linhas = rn.linhas(
        [rn.Resumo(1, "frase", "claude"), rn.Resumo(2, "título", "titulo")],
        "claude-haiku-5-5",
    )
    assert [(x["article_id"], x["origem"], x["modelo"]) for x in linhas] == [
        (1, "claude", "claude-haiku-5-5"),
        (2, "titulo", ""),
    ]
    assert linhas[0]["criado_em"] == linhas[1]["criado_em"]


def test_a_consulta_pula_o_que_ja_tem_resumo_e_usa_o_id_do_silver():
    sql = rn.consulta_pendentes("p", limite=7)
    # O mesmo article_id do silver.news_articles, para o JOIN da coluna
    # ticker_summary
    assert "FARM_FINGERPRINT(COALESCE(link, guid)) AS article_id" in sql
    assert "LEFT JOIN `p.bronze.news_summaries` AS s USING (article_id)" in sql
    assert "WHERE s.article_id IS NULL" in sql
    assert "LIMIT 7" in sql
    # QUALIFY no BigQuery exige um WHERE na mesma consulta
    assert sql.index("WHERE NULLIF") < sql.index("QUALIFY")


def test_o_teto_de_tokens_e_o_modelo_combinados():
    assert rn.MAX_TOKENS == 128
    assert rn.MODELO == "claude-haiku-5-5"


def test_o_silver_leva_o_resumo_e_o_batch_cria_a_tabela_antes():
    silver = (
        RAIZ / "sql/02_silver/18_create_table_news_articles.sql"
    ).read_text(encoding="utf-8")
    assert "ticker.ticker_summary" in silver
    assert "LEFT JOIN ticker USING (article_id)" in silver
    ddl = (RAIZ / "sql/01_bronze/56_create_table_news_summaries.sql").read_text(
        encoding="utf-8"
    )
    assert "CREATE TABLE IF NOT EXISTS `PROJECT.bronze.news_summaries`" in ddl
    batch = (RAIZ / "scripts/atualizar_partidas.sh").read_text(encoding="utf-8")
    assert batch.index("56_create_table_news_summaries.sql") < batch.index(
        "02_silver"
    )


class _Cliente:
    def __init__(self, **kw):
        self.kw = kw


@pytest.fixture
def sdk(monkeypatch):
    """Um `anthropic` falso: o SDK só vai na imagem do job, não nos testes."""
    falso = SimpleNamespace(
        Anthropic=type("Anthropic", (_Cliente,), {}),
        AnthropicVertex=type("AnthropicVertex", (_Cliente,), {}),
    )
    monkeypatch.setitem(sys.modules, "anthropic", falso)
    return falso


def test_o_provedor_padrao_e_a_api_da_anthropic_com_a_chave(sdk):
    cliente = rn.cliente_do_claude({"ANTHROPIC_API_KEY": "chave-de-teste"})
    assert isinstance(cliente, sdk.Anthropic)
    assert cliente.kw == {"api_key": "chave-de-teste"}


def test_sem_chave_o_job_para_antes_de_chamar(sdk):
    with pytest.raises(SystemExit, match="ANTHROPIC_API_KEY"):
        rn.cliente_do_claude({})


def test_o_vertex_usa_o_projeto_do_job_sem_chave(sdk):
    cliente = rn.cliente_do_claude(
        {"RESUMOS_PROVEDOR": "vertex", "GCP_PROJECT_ID": "p"}
    )
    assert isinstance(cliente, sdk.AnthropicVertex)
    assert cliente.kw == {"project_id": "p", "region": "global"}


def test_um_provedor_desconhecido_para_o_job(sdk):
    with pytest.raises(SystemExit, match="RESUMOS_PROVEDOR"):
        rn.cliente_do_claude({"RESUMOS_PROVEDOR": "openai"})
