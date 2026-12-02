"""config/gcp.env é a fonte dos nomes do projeto e dos buckets.

Os scripts de shell (scripts/ambiente.sh) e as coletas (scripts/comum.py) leem o
arquivo; a API do modelo, os DAGs, o produtor do streaming e o compose do
Airflow rodam em imagens sem ele e repetem os valores como padrão. Estes testes
falham quando uma dessas cópias diverge do arquivo.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest


RAIZ = Path(__file__).resolve().parent.parent


def _gcp_env() -> dict[str, str]:
    valores: dict[str, str] = {}
    texto = (RAIZ / "config" / "gcp.env").read_text(encoding="utf-8")
    for linha in texto.splitlines():
        linha = linha.strip()
        if linha and not linha.startswith("#") and "=" in linha:
            chave, valor = linha.split("=", 1)
            valores[chave.strip()] = valor.strip()
    return valores


GCP = _gcp_env()

# (arquivo, variável de ambiente): cada `os.environ.get("VAR") or "padrão"`
PADROES = [
    ("modelo/api/config.py", "GCP_PROJECT_ID"),
    ("modelo/api/config.py", "GCS_BUCKET"),
    ("orquestracao/dags/foota/config.py", "GCP_PROJECT_ID"),
    ("orquestracao/dags/foota/config.py", "GCS_BUCKET"),
    ("orquestracao/dags/foota/config.py", "GCS_BUCKET_BRONZE"),
    ("orquestracao/dags/foota/config.py", "STREAM_BUCKET"),
    ("streaming/producer.py", "GCS_BUCKET_BRONZE"),
]


def test_gcp_env_define_os_quatro_nomes():
    assert set(GCP) >= {
        "GCP_PROJECT_ID",
        "GCS_BUCKET",
        "GCS_BUCKET_BRONZE",
        "STREAM_BUCKET",
    }


@pytest.mark.parametrize(("arquivo", "variavel"), PADROES)
def test_padrao_igual_ao_gcp_env(arquivo, variavel):
    texto = (RAIZ / arquivo).read_text(encoding="utf-8")
    padrao = rf'os\.environ\.get\("{variavel}"\) or "([^"]+)"'
    achados = re.findall(padrao, texto)
    assert achados, f"{arquivo} não lê {variavel} do ambiente"
    assert set(achados) == {GCP[variavel]}


def test_stream_bucket_do_produtor():
    texto = (RAIZ / "streaming/producer.py").read_text(encoding="utf-8")
    assert f'BUCKET_STREAM = "{GCP["STREAM_BUCKET"]}"' in texto


@pytest.mark.parametrize(
    "arquivo",
    [
        "orquestracao/docker-compose.yaml",
        "orquestracao/docker-compose.local.yaml",
    ],
)
def test_compose_usa_o_projeto_do_gcp_env(arquivo):
    texto = (RAIZ / arquivo).read_text(encoding="utf-8")
    projetos = set(re.findall(r"pdm-[a-z]+-\d+", texto))
    assert projetos == {GCP["GCP_PROJECT_ID"]}
