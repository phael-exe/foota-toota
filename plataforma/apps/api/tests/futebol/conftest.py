from pathlib import Path

import pytest

from soccer_hub_api.futebol.fonte import ler, resolver
from soccer_hub_api.futebol.normalizar import DadosFutebol, normalizar

AMOSTRA = Path(resolver(str(Path(__file__).resolve().parents[2] / "amostra")))  # a mais recente


@pytest.fixture(scope="session")
def dados() -> DadosFutebol:
    """A amostra normalizada, carregada uma vez por sessão (leva uns segundos)."""
    return normalizar(ler(str(AMOSTRA)))
