"""SQL do stream: as colunas que o pipeline grava existem nas tabelas."""

import importlib.util
import re
from pathlib import Path


RAIZ = Path(__file__).resolve().parent.parent
SQL = RAIZ / "sql" / "10_stream"

_spec = importlib.util.spec_from_file_location(
    "pipeline_sql", RAIZ / "streaming" / "pipeline.py"
)
assert _spec is not None and _spec.loader is not None
pipeline = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(pipeline)


def colunas(arquivo: str) -> set[str]:
    texto = (SQL / arquivo).read_text()
    return set(
        re.findall(
            r"^\s+(\w+)\s+(?:STRING|INT64|FLOAT64|TIMESTAMP)", texto, re.M
        )
    )


def test_partidas_tem_as_colunas_de_predicao():
    assert set(pipeline.COLUNAS_PREDICAO) <= colunas(
        "03_create_table_partidas.sql"
    )


def test_alter_acrescenta_as_mesmas_colunas():
    texto = (SQL / "03a_alter_table_partidas_predicao.sql").read_text()
    achadas = set(re.findall(r"ADD COLUMN IF NOT EXISTS (\w+)", texto))
    assert achadas == set(pipeline.COLUNAS_PREDICAO)


def test_falhas_tem_as_colunas_que_o_pipeline_grava():
    linha = pipeline.falha(
        {"event_id": "e", "match_id": "m", "league_id": "l"}, 409, "x", 1, "t"
    )
    assert set(linha) == colunas("09_create_table_predicoes_falhas.sql")


def test_views_criadas_depois_do_que_leem():
    nomes = sorted(p.name for p in SQL.glob("*.sql"))
    alter = nomes.index("03a_alter_table_partidas_predicao.sql")
    predicoes = nomes.index("10_create_view_predicoes.sql")
    assert nomes.index("09a_create_table_predicoes_lote.sql") < predicoes
    avaliadas = nomes.index("11_create_view_predicoes_avaliadas.sql")
    assert alter < predicoes < avaliadas
    assert "08_create_view_predicoes_avaliadas.sql" not in nomes
    texto = (SQL / "10_create_view_predicoes.sql").read_text()
    assert "prevista_antes_do_jogo" in texto
    assert "features_antes_do_jogo" in texto
    avaliadas_sql = (SQL / "11_create_view_predicoes_avaliadas.sql").read_text()
    assert "gold.predicoes`" in avaliadas_sql


def test_run_sh_cria_a_tabela_antes_do_alter_em_qualquer_locale(tmp_path):
    import os
    import shutil
    import subprocess

    # Uma cópia fora do repositório: o run.sh lê o .env da raiz dele, que
    # poria o projeto e o bq de verdade por cima dos falsos daqui
    sql = tmp_path / "sql"
    sql.mkdir()
    shutil.copy2(RAIZ / "sql" / "run.sh", sql / "run.sh")
    shutil.copytree(SQL, sql / "10_stream")
    chamadas = tmp_path / "chamadas"
    bq = tmp_path / "bq"
    bq.write_text(f"#!/bin/sh\ncat >/dev/null\necho bq >> '{chamadas}'\n")
    bq.chmod(0o755)
    env = {
        **os.environ,
        "LANG": "en_US.UTF-8",
        "LC_ALL": "",
        "GCP_PROJECT_ID": "p",
        "GCS_BUCKET": "b",
        "BQ_BIN": str(bq),
    }
    saida = subprocess.run(
        [str(sql / "run.sh"), str(sql / "10_stream")],
        env=env,
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    # cada arquivo foi para o bq falso, nenhum para o BigQuery
    arquivos = len(list(SQL.glob("*.sql")))
    assert chamadas.read_text().splitlines() == ["bq"] * arquivos
    ordem = [
        linha[4:] for linha in saida.splitlines() if linha.startswith("=== ")
    ]
    criar = next(
        i for i, n in enumerate(ordem) if "03_create_table_partidas" in n
    )
    alterar = next(i for i, n in enumerate(ordem) if "03a_alter" in n)
    assert criar < alterar


def test_predicoes_publicas_saem_no_id_da_silver_depois_do_que_leem():
    nomes = sorted(p.name for p in SQL.glob("*.sql"))
    publicas = nomes.index("12_create_view_predicoes_publicas.sql")
    assert nomes.index("08_create_view_partidas_ids.sql") < publicas
    assert nomes.index("10_create_view_predicoes.sql") < publicas
    texto = (SQL / "12_create_view_predicoes_publicas.sql").read_text()
    assert "gold.partidas_ids`" in texto
    assert "stream_match_id" in texto
    # uma linha por jogo: a plataforma indexa as predições pelo match_id
    assert "PARTITION BY COALESCE(i.match_id, p.match_id)" in texto


def test_silver_guarda_o_id_de_cada_fonte_de_cada_jogo():
    # Encerrado, o jogo fica na silver com o id de outra fonte (fduk_E0_ no
    # lugar do fdorg_ da predição); o id antigo precisa continuar em algum
    # lugar para a predição achar o jogo
    arquivo = RAIZ / "sql" / "02_silver" / "04_create_table_matches.sql"
    texto = arquivo.read_text()
    assert "TABLE `PROJECT.silver.match_sources`" in texto
    assert re.search(
        r"FROM `PROJECT\.silver\.match_sources`\s+WHERE kept\b", texto
    )


def test_partidas_ids_leva_o_id_de_qualquer_fonte_ao_da_silver():
    nomes = sorted(p.name for p in SQL.glob("*.sql"))
    ids = nomes.index("08_create_view_partidas_ids.sql")
    assert nomes.index("06_create_view_partidas_unificadas.sql") < ids
    assert ids < nomes.index("11_create_view_predicoes_avaliadas.sql")
    texto = (SQL / "08_create_view_partidas_ids.sql").read_text()
    # os ids de todas as fontes do batch e os do stream (replays)
    assert "silver.match_sources`" in texto
    assert "origem = 'stream'" in texto
    assert "silver.matches`" in texto
    # um id leva a um jogo só
    assert "PARTITION BY o.match_id" in texto


def test_avaliadas_acham_o_resultado_no_id_da_silver():
    texto = (SQL / "11_create_view_predicoes_avaliadas.sql").read_text()
    assert "gold.partidas_ids`" in texto
    assert "COALESCE(i.match_id, p.match_id)" in texto


def test_batch_recria_as_views_de_predicao_depois_da_silver():
    texto = (RAIZ / "scripts" / "atualizar_partidas.sh").read_text()
    ordem = [
        "02_silver",
        "10_stream/08_create_view_partidas_ids.sql",
        "10_stream/10_create_view_predicoes.sql",
        "10_stream/11_create_view_predicoes_avaliadas.sql",
        "10_stream/12_create_view_predicoes_publicas.sql",
    ]
    posicoes = [texto.index(nome) for nome in ordem]
    assert posicoes == sorted(posicoes)


def test_exportacao_publica_le_as_predicoes_publicas():
    texto = (RAIZ / "scripts" / "exportar_tabelas_publicas.sh").read_text()
    publicas = r"FROM \\`\$GCP_PROJECT_ID\.gold\.predicoes_publicas\\`"
    assert re.search(publicas, texto)
    assert not re.search(r"gold\.predicoes\\?`", texto)
