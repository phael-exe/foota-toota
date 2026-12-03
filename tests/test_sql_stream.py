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
    # poria o projeto e o bq de verdade por cima dos falsos daqui. Vai junto o
    # scripts/ambiente.sh, que o run.sh carrega
    sql = tmp_path / "sql"
    sql.mkdir()
    shutil.copy2(RAIZ / "sql" / "run.sh", sql / "run.sh")
    (tmp_path / "scripts").mkdir()
    shutil.copy2(
        RAIZ / "scripts" / "ambiente.sh", tmp_path / "scripts" / "ambiente.sh"
    )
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
        "GCS_BUCKET_BRONZE": "b",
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


def test_batch_tem_modo_so_dados_e_modo_so_repredicao():
    texto = (RAIZ / "scripts" / "atualizar_partidas.sh").read_text()
    assert "tudo | dados | repredizer) ;;" in texto
    repredizer = texto.index('if [ "$modo" = repredizer ]; then')
    coleta = texto.index('echo "=== coleta"')
    # a repredição sozinha sai antes da coleta e não refaz os dados
    assert repredizer < coleta
    trecho = texto[repredizer:coleta]
    assert (
        '"$root/scripts/exportar_tabelas_publicas.sh" --so-predicoes' in trecho
    )
    assert "exit 0" in trecho
    # sem argumento (o Scheduler de reserva), a repredição da véspera fica
    assert 'if [ "$modo" = tudo ]; then' in texto


def _bloco_do_manifesto() -> str:
    texto = (RAIZ / "scripts" / "exportar_tabelas_publicas.sh").read_text()
    inicio = texto.index("<<'PY'\n") + len("<<'PY'\n")
    return texto[inicio : texto.index("\nPY\n", inicio)]


def _manifesto(tmp_path, anterior: dict | None, exportados: list[str]) -> dict:
    import json
    import subprocess
    import sys

    script = tmp_path / "manifesto.py"
    script.write_text(_bloco_do_manifesto(), encoding="utf-8")
    arquivo = tmp_path / "anterior.json"
    arquivo.write_text(
        json.dumps(anterior) if anterior else "", encoding="utf-8"
    )
    counts = json.dumps(
        [
            {"t": "silver.matches", "row_count": "12"},
            {"t": "stream.predicoes_exportacao", "row_count": "7"},
        ]
    )
    saida = subprocess.run(
        [
            sys.executable,
            str(script),
            counts,
            "abc123",
            str(arquivo),
            *exportados,
        ],
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    return json.loads(saida)


def test_manifesto_completo_lista_so_o_que_foi_exportado(tmp_path):
    novo = _manifesto(
        tmp_path,
        None,
        [
            "silver.matches|silver/matches.parquet",
            "stream.predicoes_exportacao|gold/predictions.parquet",
        ],
    )
    assert novo["commit"] == "abc123"
    assert [f["path"] for f in novo["files"]] == [
        "silver/matches.parquet",
        "gold/predictions.parquet",
    ]


def test_manifesto_so_das_predicoes_mantem_os_outros_arquivos(tmp_path):
    anterior = {
        "version": "20261202T092400Z",
        "files": [
            {
                "path": "silver/matches.parquet",
                "table": "silver.matches",
                "rows": 10,
            },
            {
                "path": "gold/team_summary.parquet",
                "table": "gold.team_summary",
                "rows": 3,
            },
            {
                "path": "gold/predictions.parquet",
                "table": "stream.predicoes_exportacao",
                "rows": 5,
            },
        ],
    }
    novo = _manifesto(
        tmp_path,
        anterior,
        ["stream.predicoes_exportacao|gold/predictions.parquet"],
    )
    linhas = {f["path"]: f["rows"] for f in novo["files"]}
    # o que a plataforma lê continua no manifesto; predições com as linhas novas
    assert linhas == {
        "silver/matches.parquet": 12,
        "gold/team_summary.parquet": 3,
        "gold/predictions.parquet": 7,
    }
    assert novo["version"] > anterior["version"]


def test_ao_vivo_sai_no_id_da_silver_e_o_batch_recria_a_view():
    nomes = sorted(p.name for p in SQL.glob("*.sql"))
    ao_vivo = nomes.index("13_create_view_partidas_ao_vivo.sql")
    assert nomes.index("07_create_view_partidas_atual.sql") < ao_vivo
    assert nomes.index("08_create_view_partidas_ids.sql") < ao_vivo
    texto = (SQL / "13_create_view_partidas_ao_vivo.sql").read_text()
    # o id que a plataforma cruza é o da silver, e só o que o stream ganhou
    assert "gold.partidas_ids`" in texto
    assert "i.match_id" in texto
    assert "origem = 'stream'" in texto
    # um jogo por linha
    assert "PARTITION BY i.match_id" in texto
    batch = (RAIZ / "scripts" / "atualizar_partidas.sh").read_text()
    ids = batch.index("10_stream/08_create_view_partidas_ids.sql")
    assert ids < batch.index("10_stream/13_create_view_partidas_ao_vivo.sql")
