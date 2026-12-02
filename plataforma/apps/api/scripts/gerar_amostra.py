"""Gera a amostra congelada do bucket do time de dados, no mesmo formato dele.

Uso: uv run --package soccer-hub-api python scripts/gerar_amostra.py [destino]

Lê a exportação atual do bucket público por HTTPS e grava o recorte em
`amostra/<versão>/`, com os mesmos caminhos, as mesmas colunas e um `_manifest.json`
próprio. Vêm todas as ligas do bucket, como na plataforma.
"""

import json
import sys
from datetime import UTC, datetime
from pathlib import Path
from urllib.request import urlopen

import duckdb

from soccer_hub_api.futebol.fonte import tabelas_de_fatores

BUCKET = "https://storage.googleapis.com/foota-toota-505511"
# Três temporadas: o confronto direto ("últimos 5") pede três, e a escalação do Brasileirão
# só existe até 2024.
TEMPORADAS = (2024, 2025, 2026)
NOTICIAS_POR_IDIOMA = 150
TETO_MB = 10

DETALHES = ("match_stats", "match_odds", "match_goals", "match_tactics", "match_weather")


def main(destino_base: Path) -> None:
    manifesto = json.loads(_ler_url(f"{BUCKET}/_manifest.json"))
    destino = destino_base / manifesto["version"]
    if destino.exists():
        sys.exit(f"{destino} já existe: a amostra desta versão já foi gerada.")
    exportado_em = datetime.fromisoformat(manifesto["exported_at"]).isoformat()

    con = duckdb.connect()
    con.sql("INSTALL httpfs; LOAD httpfs")

    def origem(tabela: str) -> str:
        return f"'{BUCKET}/{tabela}.parquet'"

    temporadas = ", ".join(str(t) for t in TEMPORADAS)
    con.sql(
        f"CREATE TABLE jogos AS SELECT * FROM {origem('silver/matches')} "
        f"WHERE season IN ({temporadas})"
    )
    ligas = [
        str(linha[0])
        for linha in con.sql("SELECT DISTINCT league_id FROM jogos ORDER BY 1").fetchall()
    ]

    recortes: dict[str, str] = {
        "silver/matches": "SELECT * FROM jogos",
        "silver/teams": (
            f"SELECT * FROM {origem('silver/teams')} WHERE team_id IN "
            "(SELECT home_team_id FROM jogos UNION SELECT away_team_id FROM jogos)"
        ),
        "silver/standings": f"SELECT * FROM {origem('silver/standings')}",
        # As mais recentes de cada idioma: o filtro por idioma precisa dos três, e o espanhol
        # do bucket é todo de 2022. O texto completo pesa, por isso o teto por idioma.
        "silver/news_articles": (
            f"SELECT * FROM {origem('silver/news_articles')} QUALIFY row_number() OVER "
            f"(PARTITION BY language ORDER BY published_at DESC) <= {NOTICIAS_POR_IDIOMA}"
        ),
        # Uma por jogo, de todas as ligas: a normalização descarta o que não estiver no recorte.
        "gold/predictions": f"SELECT * FROM {origem('gold/predictions')}",
    }
    for tabela in DETALHES:
        recortes[f"silver/{tabela}"] = (
            f"SELECT * FROM {origem(f'silver/{tabela}')} "
            "WHERE match_id IN (SELECT match_id FROM jogos)"
        )
    # Os atributos de cada liga com modelo, os que o manifesto do bucket listar.
    for tabela in tabelas_de_fatores(manifesto):
        recortes[tabela] = (
            f"SELECT * FROM {origem(tabela)} WHERE match_id IN (SELECT match_id FROM jogos)"
        )

    arquivos = []
    for caminho, consulta in recortes.items():
        linhas = _gravar(con, consulta, destino / f"{caminho}.parquet")
        arquivos.append(
            {"path": f"{caminho}.parquet", "table": caminho.replace("/", "."), "rows": linhas}
        )

    (destino / "_manifest.json").write_text(
        json.dumps(
            {
                "version": manifesto["version"],
                "exported_at": exportado_em,
                "commit": manifesto["commit"],
                "sample_of": BUCKET,
                "sampled_at": datetime.now(UTC).isoformat(timespec="seconds"),
                "leagues": ligas,
                "seasons": list(TEMPORADAS),
                "files": arquivos,
            },
            indent=2,
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )

    tamanho = sum(f.stat().st_size for f in destino.rglob("*") if f.is_file()) / 1024 / 1024
    for arquivo in arquivos:
        print(f"{arquivo['rows']:>6}  {arquivo['path']}")
    print(f"{tamanho:.1f} MB em {destino}")
    if tamanho > TETO_MB:
        sys.exit(f"A amostra passou de {TETO_MB} MB: reveja o recorte.")


def _gravar(con: duckdb.DuckDBPyConnection, consulta: str, arquivo: Path) -> int:
    arquivo.parent.mkdir(parents=True, exist_ok=True)
    con.sql(f"COPY ({consulta}) TO '{arquivo}' (FORMAT parquet, COMPRESSION zstd)")
    linhas = con.sql(f"SELECT count(*) FROM '{arquivo}'").fetchone()
    return linhas[0] if linhas else 0


def _ler_url(url: str) -> str:
    with urlopen(url, timeout=30) as resposta:  # noqa: S310 (URL fixa do bucket público)
        return resposta.read().decode()


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).parent.parent / "amostra")
