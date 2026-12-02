"""O que as coletas de scripts/ compartilham: o ambiente e o envio ao bronze.

O ambiente segue a mesma ordem do scripts/ambiente.sh dos scripts de shell: o
.env da raiz vale sobre o ambiente do processo, e config/gcp.env completa o que
nenhum dos dois definir. Dentro das imagens dos jobs não há .env, e o deploy
passa as variáveis.
"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path


RAIZ = Path(__file__).resolve().parent.parent
CONFIG_GCP = RAIZ / "config" / "gcp.env"


def _ler_env(caminho: Path) -> dict[str, str]:
    valores: dict[str, str] = {}
    if not caminho.exists():
        return valores
    for linha in caminho.read_text(encoding="utf-8").splitlines():
        linha = linha.strip()
        if not linha or linha.startswith("#") or "=" not in linha:
            continue
        chave, valor = linha.split("=", 1)
        valores[chave.strip()] = valor.strip().strip("'\"")
    return valores


def carregar_ambiente(raiz: Path = RAIZ) -> dict[str, str]:
    """O .env, o ambiente do processo e config/gcp.env, nessa ordem de valor."""
    env = _ler_env(raiz / ".env")
    for chave, valor in os.environ.items():
        env.setdefault(chave, valor)
    for chave, valor in _ler_env(raiz / "config" / "gcp.env").items():
        if not env.get(chave):
            env[chave] = valor
    return env


def ambiente_do_gcloud(env: dict[str, str]) -> dict[str, str]:
    """O ambiente do processo, com a pasta do GCLOUD_BIN absoluto no PATH."""
    os_env = os.environ.copy()
    gcloud = Path(env.get("GCLOUD_BIN", "gcloud"))
    if gcloud.is_absolute():
        os_env["PATH"] = os.pathsep.join(
            [str(gcloud.parent), os_env.get("PATH", "")]
        )
    return os_env


def enviar_para_o_bronze(env: dict[str, str], pasta: Path) -> bool:
    """Copia `pasta` (o data/bronze local) para gs://GCS_BUCKET_BRONZE/.

    O bronze fica no bucket privado; o público, GCS_BUCKET, só recebe silver,
    gold e o manifesto.
    """
    bucket = env.get("GCS_BUCKET_BRONZE")
    projeto = env.get("GCP_PROJECT_ID")
    if not bucket or not projeto:
        print("[warn] GCS_BUCKET_BRONZE ou GCP_PROJECT_ID não definidos.")
        return False

    print(f"\n=== Sincronizando {pasta.name}/ para gs://{bucket}/ ===")
    comando = [
        env.get("GCLOUD_BIN", "gcloud"),
        "storage",
        "cp",
        "-r",
        str(pasta),
        f"gs://{bucket}/",
        f"--project={projeto}",
    ]
    try:
        subprocess.run(
            comando,
            env=ambiente_do_gcloud(env),
            capture_output=True,
            text=True,
            check=True,
        )
    except subprocess.CalledProcessError as erro:
        print(f"  ✗ Erro no upload: {erro.stderr}")
        return False
    print(f"  ✓ Upload para gs://{bucket}/ concluído com sucesso!")
    return True
