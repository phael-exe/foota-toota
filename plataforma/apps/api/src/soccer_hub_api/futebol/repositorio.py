"""A porta de dados de futebol da API.

As rotas só conhecem este contrato. Hoje quem o cumpre é o repositório em memória, carregado da
amostra; quando os dados de verdade entrarem, outra implementação o cumpre, e a suíte de contrato
(`tests/futebol/test_contrato.py`) garante que ela responde igual. É assíncrono porque a
implementação com banco vai ser.
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Protocol

from soccer_hub_domain.futebol import (
    CartaoPartida,
    Classificacao,
    Confronto,
    DetalhePartida,
    DetalheTime,
    Liga,
    Noticia,
    Partida,
    StatusPartida,
    Time,
    VersaoDados,
)


@dataclass(frozen=True)
class FiltroPartidas:
    """Os filtros da busca de partidas; o intervalo de início é [de, ate)."""

    liga_id: str | None = None
    time_id: str | None = None
    temporada: int | None = None
    rodada: int | None = None
    status: StatusPartida | None = None
    de: datetime | None = None
    ate: datetime | None = None
    limite: int | None = None
    mais_recentes_primeiro: bool = False


class RepositorioFutebol(Protocol):
    async def versao(self) -> VersaoDados: ...

    async def ligas(self) -> list[Liga]: ...

    async def liga(self, liga_id: str) -> Liga | None: ...

    async def classificacao(
        self, liga_id: str, temporada: int | None = None
    ) -> Classificacao | None:
        """A oficial, se a fonte tiver; senão, calculada dos jogos. Sem temporada, a atual."""
        ...

    async def partidas(self, filtro: FiltroPartidas) -> list[Partida]:
        """As partidas que passam no filtro, na ordem do início (ou a inversa)."""
        ...

    async def cartoes(self, filtro: FiltroPartidas) -> list[CartaoPartida]:
        """As mesmas partidas de `partidas`, com os últimos 5 resultados de cada time antes dela."""
        ...

    async def partida(self, partida_id: str) -> DetalhePartida | None: ...

    async def time(self, time_id: str) -> DetalheTime | None: ...

    async def times(self, liga_id: str) -> list[Time]:
        """Os times que jogaram a temporada atual da liga, em ordem de nome."""
        ...

    async def confronto(self, time_a: str, time_b: str, limite: int = 5) -> Confronto | None:
        """Os últimos confrontos encerrados entre os dois, do mais recente ao mais antigo."""
        ...

    async def buscar_times(self, busca: str, limite: int = 10) -> list[Time]:
        """Os times pelo nome, o nome curto, a sigla ou um apelido, sem acento e sem diferenciar
        maiúsculas; o mais parecido primeiro. A liga é a do jogo mais recente do time."""
        ...

    async def noticias_do_time(self, time_id: str, limite: int = 20) -> list[Noticia] | None:
        """As de futebol que citam o time, pelo nome ou apelido; `None` se ele não existe."""
        ...

    async def noticias(
        self, idioma: str | None = None, limite: int = 20, *, futebol: bool | None = None
    ) -> list[Noticia]: ...

    async def noticias_ticker(self, time_id: str | None = None, limite: int = 10) -> list[Noticia]:
        """As de futebol da faixa de notícias, até `limite` e sem repetir. Com o time, as que o
        citam (as de `noticias_do_time`) vêm antes, e as gerais completam; um time que não
        existe só não tem as dele. Em cada grupo as que têm `resumo_ticker` têm a preferência,
        e a mais recente vem primeiro."""
        ...
