"""O repositório em memória: responde sobre o retrato normalizado, carregado na subida da API."""

import re
import unicodedata
from collections import defaultdict
from datetime import datetime
from functools import cache

import structlog

from soccer_hub_api.futebol.fonte import DadosCrus, Linha, Recorte, ler, sobrepor_ao_vivo
from soccer_hub_api.futebol.normalizar import (
    DadosFutebol,
    instante,
    normalizar,
    resumo_do_time,
    zona_da_posicao,
)
from soccer_hub_api.futebol.repositorio import FiltroPartidas, RepositorioFutebol
from soccer_hub_domain.futebol import (
    CartaoPartida,
    Classificacao,
    Confronto,
    Desempenho,
    DetalhePartida,
    DetalheTime,
    Liga,
    LinhaClassificacao,
    Noticia,
    Partida,
    Resultado,
    ResultadoForma,
    Time,
    TimeResumo,
    VersaoDados,
)

logger = structlog.get_logger("soccer_hub_api.futebol")

FORMA = 5
FORMA_DO_TIME = 10
PROXIMAS = 5


class RepositorioMemoria:
    def __init__(
        self,
        dados: DadosFutebol,
        versao: VersaoDados,
        *,
        crus: DadosCrus | None = None,
        recorte: Recorte | None = None,
        agora: datetime | None = None,
    ) -> None:
        self._dados = dados
        self._versao = versao
        # As linhas cruas da exportação, sem o ao vivo: o placar ao vivo remonta o repositório a
        # partir delas, sem baixar os parquets de novo.
        self._crus = crus
        self._recorte = recorte or Recorte()
        self._agora = agora
        self._por_id = {p.id: p for p in dados.partidas}
        self._por_time: dict[str, list[Partida]] = defaultdict(list)
        for partida in dados.partidas:  # já em ordem de início
            self._por_time[partida.mandante.id].append(partida)
            self._por_time[partida.visitante.id].append(partida)

    @classmethod
    def carregar(
        cls, fonte: str, recorte: Recorte, *, agora: datetime | None = None
    ) -> "RepositorioMemoria":
        return _carregar(fonte, recorte, agora)

    async def versao(self) -> VersaoDados:
        return self._versao

    def com_ao_vivo(self, partidas: list[Linha]) -> "RepositorioMemoria":
        """Um repositório novo, da mesma exportação, com o status e o placar do arquivo ao vivo."""
        if self._crus is None:
            raise ValueError("o repositório não guardou os dados crus")
        crus, aplicadas = sobrepor_ao_vivo(self._crus, partidas)
        logger.info("placar ao vivo aplicado", partidas=len(partidas), aplicadas=aplicadas)
        return _de_crus(crus, self._recorte, self._agora, base=self._crus)

    async def ligas(self) -> list[Liga]:
        return list(self._dados.ligas.values())

    async def liga(self, liga_id: str) -> Liga | None:
        return self._dados.ligas.get(liga_id)

    async def classificacao(
        self, liga_id: str, temporada: int | None = None
    ) -> Classificacao | None:
        liga = self._dados.ligas.get(liga_id)
        if liga is None:
            return None
        ano = temporada or liga.temporada_atual.ano
        alvo = next((t for t in liga.temporadas if t.ano == ano), None)
        if alvo is None:
            return None
        oficial = self._dados.classificacoes_oficiais.get((liga_id, ano))
        if oficial is not None:
            linhas = [
                linha.model_copy(
                    update={"forma": self._forma_na_temporada(linha.time, liga_id, ano)}
                )
                for linha in oficial.linhas
            ]
            return oficial.model_copy(update={"linhas": linhas})
        return Classificacao(
            liga_id=liga_id,
            temporada=alvo,
            oficial=False,
            linhas=self.calcular_classificacao(liga_id, ano),
        )

    def calcular_classificacao(self, liga_id: str, ano: int) -> list[LinhaClassificacao]:
        """3 pontos por vitória e 1 por empate; desempata por saldo, gols pró e nome.

        Os critérios oficiais variam por liga (vitórias no Brasileirão, confronto direto na La
        Liga); a calculada serve às temporadas e ligas sem a oficial, e a tela diz que é calculada.
        """
        jogos = [
            p
            for p in self._dados.partidas
            if p.liga_id == liga_id and p.temporada == ano and _encerrada(p)
        ]
        times: dict[str, TimeResumo] = {}
        # Por time: jogos, vitórias, empates, derrotas e gols pró.
        soma: dict[str, list[int]] = defaultdict(lambda: [0, 0, 0, 0, 0])
        gols_contra: dict[str, int] = defaultdict(int)
        for p in jogos:
            placar = p.placar
            if placar is None:
                continue
            for time, pro, contra in (
                (p.mandante, placar.mandante, placar.visitante),
                (p.visitante, placar.visitante, placar.mandante),
            ):
                times[time.id] = time
                s = soma[time.id]
                s[0] += 1
                s[1 if pro > contra else 2 if pro == contra else 3] += 1
                s[4] += pro
                gols_contra[time.id] += contra
        ordem = sorted(
            times,
            key=lambda t: (
                -(soma[t][1] * 3 + soma[t][2]),
                -(soma[t][4] - gols_contra[t]),
                -soma[t][4],
                times[t].nome,
            ),
        )
        zonas = self._dados.zonas[liga_id]
        return [
            LinhaClassificacao(
                posicao=posicao,
                time=times[t],
                jogos=soma[t][0],
                vitorias=soma[t][1],
                empates=soma[t][2],
                derrotas=soma[t][3],
                gols_pro=soma[t][4],
                gols_contra=gols_contra[t],
                saldo=soma[t][4] - gols_contra[t],
                pontos=soma[t][1] * 3 + soma[t][2],
                forma=self._forma_na_temporada(times[t], liga_id, ano),
                zona=zona_da_posicao(posicao, zonas),
            )
            for posicao, t in enumerate(ordem, start=1)
        ]

    async def partidas(self, filtro: FiltroPartidas) -> list[Partida]:
        f = filtro
        base = self._por_time.get(f.time_id, []) if f.time_id else self._dados.partidas
        resultado = [
            p
            for p in base
            if (f.liga_id is None or p.liga_id == f.liga_id)
            and (f.temporada is None or p.temporada == f.temporada)
            and (f.rodada is None or p.rodada == f.rodada)
            and (f.status is None or p.status == f.status)
            and (f.de is None or p.inicio >= f.de)
            and (f.ate is None or p.inicio < f.ate)
        ]
        if f.mais_recentes_primeiro:
            resultado.reverse()
        return resultado[: f.limite] if f.limite is not None else resultado

    async def cartoes(self, filtro: FiltroPartidas) -> list[CartaoPartida]:
        return [
            CartaoPartida(
                partida=p,
                forma_mandante=[
                    f.resultado for f in self._forma(p.mandante, antes_de=p.inicio, limite=FORMA)
                ],
                forma_visitante=[
                    f.resultado for f in self._forma(p.visitante, antes_de=p.inicio, limite=FORMA)
                ],
            )
            for p in await self.partidas(filtro)
        ]

    async def partida(self, partida_id: str) -> DetalhePartida | None:
        partida = self._por_id.get(partida_id)
        if partida is None:
            return None
        d = self._dados
        return DetalhePartida(
            partida=partida,
            estadio=d.estadios.get(partida_id),
            estatisticas=d.estatisticas.get(partida_id),
            mercado=d.mercados.get(partida_id),
            gols=d.gols.get(partida_id, []),
            escalacao=d.escalacoes.get(partida_id),
            clima=d.climas.get(partida_id),
            fatores=d.fatores.get(partida_id, []),
            forma_mandante=self._forma(partida.mandante, antes_de=partida.inicio, limite=FORMA),
            forma_visitante=self._forma(partida.visitante, antes_de=partida.inicio, limite=FORMA),
            confronto=self._confronto(partida.mandante, partida.visitante, partida.inicio, FORMA),
        )

    async def time(self, time_id: str) -> DetalheTime | None:
        time = self._dados.times.get(time_id)
        jogos = self._por_time.get(time_id, [])
        if time is None or not jogos:
            return None
        # A liga do time é a do jogo mais recente: a da tabela de times pode ser outra (rebaixado).
        liga = self._dados.ligas[jogos[-1].liga_id]
        ano = liga.temporada_atual.ano
        classificacao = await self.classificacao(liga.id, ano)
        posicao = (
            next(
                (linha.posicao for linha in classificacao.linhas if linha.time.id == time_id),
                None,
            )
            if classificacao
            else None
        )
        agora = self._dados.agora
        da_temporada = [p for p in jogos if p.liga_id == liga.id and p.temporada == ano]
        return DetalheTime(
            time=time.model_copy(update={"liga_id": liga.id}),
            temporada=liga.temporada_atual,
            posicao=posicao,
            forma=self._forma(time, antes_de=agora, limite=FORMA_DO_TIME),
            # Agendada com o horário já passado vira "a confirmar": só as futuras e a em andamento.
            proximas=[p for p in jogos if p.status in {"agendada", "ao_vivo"}][:PROXIMAS],
            em_casa=_desempenho([p for p in da_temporada if p.mandante.id == time_id], time_id),
            fora=_desempenho([p for p in da_temporada if p.visitante.id == time_id], time_id),
        )

    async def times(self, liga_id: str) -> list[Time]:
        liga = self._dados.ligas.get(liga_id)
        if liga is None:
            return []
        ano = liga.temporada_atual.ano
        ids = {
            t.id
            for p in self._dados.partidas
            if p.liga_id == liga_id and p.temporada == ano
            for t in (p.mandante, p.visitante)
        }
        times = [
            self._dados.times[i].model_copy(update={"liga_id": liga_id})
            for i in ids
            if i in self._dados.times
        ]
        return sorted(times, key=lambda t: t.nome)

    async def confronto(self, time_a: str, time_b: str, limite: int = 5) -> Confronto | None:
        a, b = self._dados.times.get(time_a), self._dados.times.get(time_b)
        if a is None or b is None:
            return None
        return self._confronto(resumo_do_time(a), resumo_do_time(b), None, limite)

    async def noticias(
        self, idioma: str | None = None, limite: int = 20, *, futebol: bool | None = None
    ) -> list[Noticia]:
        return [
            n
            for n in self._dados.noticias
            if (idioma is None or n.idioma == idioma) and (futebol is None or n.futebol == futebol)
        ][:limite]

    async def buscar_times(self, busca: str, limite: int = 10) -> list[Time]:
        alvo = _sem_acento(busca)
        if not alvo:
            return []
        achados: list[tuple[int, str, Time]] = []
        for time_id, jogos in self._por_time.items():
            time = self._dados.times[time_id]
            nomes = [time.nome, time.nome_curto, time.sigla or "", time_id]
            nomes += self._dados.apelidos.get(time_id, [])
            normalizados = [_sem_acento(n) for n in nomes if n]
            # O nome igual vem antes do começo de nome, que vem antes do pedaço no meio.
            if alvo in normalizados:
                nota = 0
            elif any(n.startswith(alvo) or f" {alvo}" in f" {n}" for n in normalizados):
                nota = 1
            elif any(alvo in n for n in normalizados):
                nota = 2
            else:
                continue
            liga = jogos[-1].liga_id
            achados.append((nota, time.nome, time.model_copy(update={"liga_id": liga})))
        achados.sort(key=lambda a: (a[0], a[1]))
        return [time for _, _, time in achados[:limite]]

    async def noticias_do_time(self, time_id: str, limite: int = 20) -> list[Noticia] | None:
        do_time = self._noticias_do_time(time_id)
        return None if do_time is None else do_time[:limite]

    async def noticias_ticker(self, time_id: str | None = None, limite: int = 10) -> list[Noticia]:
        do_time = (self._noticias_do_time(time_id) if time_id else None) or []
        primeiras = _para_o_ticker(do_time, limite)
        ja = {n.id for n in primeiras}
        gerais = [n for n in self._dados.noticias if n.futebol and n.id not in ja]
        return primeiras + _para_o_ticker(gerais, limite - len(primeiras))

    def _noticias_do_time(self, time_id: str) -> list[Noticia] | None:
        """As de futebol que citam o time no título, da mais recente à mais antiga."""
        time = self._dados.times.get(time_id)
        if time is None:
            return None
        nomes = {time.nome, time.nome_curto, *self._dados.apelidos.get(time_id, [])}
        # Só o título: o resumo cita times de passagem. Palavra inteira e com a maiúscula do nome,
        # para "Sport", o time, não casar com "sport".
        padrao = re.compile(r"\b(" + "|".join(re.escape(n) for n in sorted(nomes)) + r")\b")
        return [n for n in self._dados.noticias if n.futebol and padrao.search(n.titulo)]

    def _forma(self, time: TimeResumo, *, antes_de: datetime, limite: int) -> list[ResultadoForma]:
        """Os últimos jogos encerrados antes do instante, do mais antigo ao mais recente."""
        encerrados = [
            p for p in self._por_time.get(time.id, []) if _encerrada(p) and p.inicio < antes_de
        ]
        return [_resultado_forma(p, time.id) for p in encerrados[-limite:]]

    def _forma_na_temporada(self, time: TimeResumo, liga_id: str, ano: int) -> list[Resultado]:
        jogos = [
            p
            for p in self._por_time.get(time.id, [])
            if p.liga_id == liga_id and p.temporada == ano and _encerrada(p)
        ]
        return [_resultado_forma(p, time.id).resultado for p in jogos[-FORMA:]]

    def _confronto(
        self, a: TimeResumo, b: TimeResumo, antes_de: datetime | None, limite: int
    ) -> Confronto:
        jogos = [
            p
            for p in self._por_time.get(a.id, [])
            if _encerrada(p)
            and {p.mandante.id, p.visitante.id} == {a.id, b.id}
            and (antes_de is None or p.inicio < antes_de)
        ][-limite:]
        jogos.reverse()
        resultados = [_resultado_forma(p, a.id).resultado for p in jogos]
        return Confronto(
            a=a,
            b=b,
            vitorias_a=resultados.count("V"),
            empates=resultados.count("E"),
            vitorias_b=resultados.count("D"),
            partidas=jogos,
        )


def _encerrada(partida: Partida) -> bool:
    """Um resultado: o ao vivo também tem placar, mas o parcial não conta na tabela nem na forma."""
    return partida.status == "encerrada" and partida.placar is not None


def _resultado_forma(partida: Partida, time_id: str) -> ResultadoForma:
    placar = partida.placar
    if placar is None:
        raise ValueError(f"partida sem placar: {partida.id}")
    em_casa = partida.mandante.id == time_id
    pro, contra = (
        (placar.mandante, placar.visitante) if em_casa else (placar.visitante, placar.mandante)
    )
    resultado: Resultado = "V" if pro > contra else "E" if pro == contra else "D"
    return ResultadoForma(
        resultado=resultado,
        partida_id=partida.id,
        inicio=partida.inicio,
        adversario=partida.visitante if em_casa else partida.mandante,
        em_casa=em_casa,
        placar=placar,
    )


def _para_o_ticker(noticias: list[Noticia], limite: int) -> list[Noticia]:
    """As `limite` que vão para a faixa: as já resumidas têm a preferência, e na faixa a mais
    recente vem primeiro. `noticias` já vem da mais recente à mais antiga, e a ordenação estável
    mantém essa ordem entre as resumidas e entre as sem resumo."""
    if limite <= 0:
        return []
    escolhidas = sorted(noticias, key=lambda n: n.resumo_ticker is None)[:limite]
    return sorted(escolhidas, key=lambda n: n.publicada_em, reverse=True)


def _desempenho(jogos: list[Partida], time_id: str) -> Desempenho:
    formas = [_resultado_forma(p, time_id) for p in jogos if _encerrada(p)]
    return Desempenho(
        jogos=len(formas),
        vitorias=sum(f.resultado == "V" for f in formas),
        empates=sum(f.resultado == "E" for f in formas),
        derrotas=sum(f.resultado == "D" for f in formas),
        gols_pro=sum(f.placar.mandante if f.em_casa else f.placar.visitante for f in formas),
        gols_contra=sum(f.placar.visitante if f.em_casa else f.placar.mandante for f in formas),
    )


@cache
def _carregar(fonte: str, recorte: Recorte, agora: datetime | None) -> RepositorioMemoria:
    """Os dados são imutáveis: cada app da mesma configuração reaproveita a carga (os testes
    criam dezenas de apps)."""
    return montar(fonte, recorte, agora=agora)


def montar(fonte: str, recorte: Recorte, *, agora: datetime | None = None) -> RepositorioMemoria:
    """Uma carga nova, sem o cache: a recarga precisa ler a fonte de novo."""
    return _de_crus(ler(fonte, recorte), recorte, agora)


def aplicar_ao_vivo(repositorio: RepositorioFutebol, partidas: list[Linha]) -> RepositorioFutebol:
    """O que a carga chama a cada arquivo ao vivo novo."""
    if not isinstance(repositorio, RepositorioMemoria):
        raise TypeError("o placar ao vivo só se aplica ao repositório em memória")
    return repositorio.com_ao_vivo(partidas)


def _de_crus(
    crus: DadosCrus, recorte: Recorte, agora: datetime | None, *, base: DadosCrus | None = None
) -> RepositorioMemoria:
    """`base`: as linhas da exportação quando `crus` já tem o ao vivo por cima."""
    dados = normalizar(crus, agora=agora, recorte=recorte)
    if dados.descartes and base is None:  # o ao vivo remonta a cada minuto: o aviso já saiu
        logger.warning(
            "dados de futebol descartados",
            versao=crus.manifesto["version"],
            descartes=dados.descartes,
        )
    return RepositorioMemoria(
        dados, versao_dos_dados(crus, dados), crus=base or crus, recorte=recorte, agora=agora
    )


def versao_dos_dados(crus: DadosCrus, dados: DadosFutebol) -> VersaoDados:
    return VersaoDados(
        versao=crus.manifesto["version"],
        exportada_em=instante(crus.manifesto["exported_at"]),
        commit=crus.manifesto["commit"],
        amostra=crus.amostra,
        agora=dados.agora,
    )


def _sem_acento(texto: str) -> str:
    """Minúsculo, sem acento e com um espaço entre as palavras ("Atlético-MG" → "atletico mg")."""
    sem = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    return " ".join(re.sub(r"[^a-z0-9]+", " ", sem.lower()).split())
