"""O repositório da versão atual dos dados, trocado quando o time de dados exporta outra.

O time de dados exporta uma vez por dia. Vencido o intervalo, a próxima requisição dispara a
conferência do `_manifest.json` em segundo plano; se a versão mudou, o repositório novo é montado
fora do laço e entra no lugar do antigo de uma vez. Quem pergunta nesse meio tempo recebe o retrato
antigo, e uma recarga que falhe também o mantém. A amostra não recarrega.

Uma exportação pela metade não substitui a anterior: a versão nova sem ligas, ou com menos da
metade dos jogos, é recusada, e a versão recusada não é montada de novo. Na reserva (a API subiu com
a amostra porque o bucket falhou), a conferência começa a cada minuto e dobra a espera a cada falha,
até o intervalo normal; a mesma versão da amostra no bucket também tira da reserva, e só o "sem
ligas" recusa.
"""

import asyncio
import time
from collections.abc import Callable
from datetime import timedelta

import structlog

from soccer_hub_api.futebol.fonte import ler_manifesto
from soccer_hub_api.futebol.repositorio import FiltroPartidas, RepositorioFutebol

logger = structlog.get_logger("soccer_hub_api.futebol")

INTERVALO_NA_RESERVA = timedelta(minutes=1)
PISO_DE_JOGOS = 0.5


class CargaDoFutebol:
    def __init__(  # noqa: PLR0913
        self,
        fonte: str,
        montar: Callable[[], RepositorioFutebol],
        repositorio: RepositorioFutebol,
        versao: str,
        intervalo: timedelta | None,
        *,
        reserva: bool = False,
    ) -> None:
        self._fonte = fonte
        self._montar = montar
        self._repositorio = repositorio
        self._versao = versao
        self._intervalo = intervalo.total_seconds() if intervalo is not None else None
        self._reserva = reserva
        self._espera_na_reserva = INTERVALO_NA_RESERVA.total_seconds()
        self._recusada: str | None = None
        self._conferido = time.monotonic()
        self._tarefa: asyncio.Task[None] | None = None

    @property
    def versao(self) -> str:
        return self._versao

    @property
    def reserva(self) -> bool:
        return self._reserva

    def atual(self) -> RepositorioFutebol:
        """O repositório de agora; se o intervalo venceu, confere a versão sem esperar por ela."""
        intervalo = self._espera_na_reserva if self._reserva else self._intervalo
        vencido = (
            intervalo is not None
            and time.monotonic() - self._conferido >= intervalo
            and self._tarefa is None
        )
        if vencido:
            self._conferido = time.monotonic()
            self._tarefa = asyncio.get_running_loop().create_task(self.recarregar())
        return self._repositorio

    async def recarregar(self) -> None:
        try:
            versao = (await asyncio.to_thread(ler_manifesto, self._fonte))["version"]
            # Na reserva, a versão em mãos é a da amostra, que copia a do bucket: a mesma versão
            # no bucket ainda é a volta para ele.
            if versao == self._recusada or (versao == self._versao and not self._reserva):
                return
            novo = await asyncio.to_thread(self._montar)
            motivo = await _motivo_da_recusa(self._repositorio, novo, piso=not self._reserva)
            if motivo:
                self._recusada = versao
                logger.warning("recarga recusada", versao=versao, motivo=motivo)
                self._adiar()
                return
            self._repositorio = novo
            logger.info("dados de futebol recarregados", de=self._versao, para=versao)
            self._versao = versao
            self._reserva = False
        except Exception as erro:  # noqa: BLE001 (o retrato antigo continua servindo)
            logger.warning(
                "recarga dos dados de futebol falhou",
                erro=type(erro).__name__,
                detalhe=str(erro)[:300],
            )
            self._adiar()
        finally:
            self._tarefa = None

    def _adiar(self) -> None:
        """Na reserva, cada falha dobra a espera até o intervalo normal: uma exportação que não
        monta não é baixada e processada de novo a cada minuto."""
        if self._reserva:
            teto = self._intervalo or self._espera_na_reserva
            self._espera_na_reserva = min(self._espera_na_reserva * 2, teto)


async def _motivo_da_recusa(
    antigo: RepositorioFutebol, novo: RepositorioFutebol, *, piso: bool
) -> str | None:
    if not await novo.ligas():
        return "sem ligas"
    if not piso:
        return None
    antes = len(await antigo.partidas(FiltroPartidas()))
    depois = len(await novo.partidas(FiltroPartidas()))
    if depois < antes * PISO_DE_JOGOS:
        return f"{depois} jogos, menos da metade dos {antes} da versão atual"
    return None
