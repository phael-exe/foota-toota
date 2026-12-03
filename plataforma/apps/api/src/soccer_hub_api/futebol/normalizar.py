"""As linhas cruas do bucket viram o domínio da plataforma.

Todas as armadilhas dos dados do time de dados são tratadas aqui, e só aqui. Assim, o repositório
em memória de hoje e o que ler os dados de verdade amanhã recebem a mesma coisa:
- o id do time tem uma origem por liga (UUID, número ou nome): a plataforma usa um slug próprio;
- o `match_id` muda no fim do jogo: a partida é identificada pela chave com a data;
- o placar do intervalo vem como "0-2" ou como lista ("[2]", que é só o placar final);
- a rodada vem como "7" ou "Regular Season - 7", ou não vem;
- o gol identifica o time por um apelido ("Wolves", "Brighton"), não pelo nome do jogo;
- a lista de gols às vezes contradiz o placar (gol repetido, placar 0 x 0 com gols): o bloco de
  gols só aparece quando os gols somam o placar.

Dado ruim nunca derruba a carga inteira: a linha que não dá para ler sai sozinha, a liga que não
fecha sai com os jogos dela, e `DadosFutebol.descartes` conta o que ficou de fora.
"""

import re
import tomllib
from collections import Counter, defaultdict
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from soccer_hub_api.futebol.fonte import PREFIXO_DOS_FATORES, DadosCrus, Linha, Recorte
from soccer_hub_domain.futebol import (
    Classificacao,
    Clima,
    Cobertura,
    Escalacao,
    Estatisticas,
    Fator,
    Gol,
    Lado,
    LadoEstatisticas,
    Liga,
    LinhaClassificacao,
    Mercado,
    Noticia,
    Partida,
    Placar,
    Predicao,
    Probabilidades,
    StatusPartida,
    Temporada,
    Time,
    TimeResumo,
    Zona,
    chave_partida,
    slug,
)

LIGAS_TOML = Path(__file__).with_name("ligas.toml")
# Depois disso, um jogo "agendado" ou "ao vivo" sem resultado na fonte aparece como "a confirmar".
DURACAO_MAXIMA = timedelta(hours=3)
DOIS_TEMPOS = 2
# O que um dado fora do formato levanta: campo ausente, tipo errado, valor recusado pelo domínio
# (o ValidationError do Pydantic é um ValueError) ou nulo onde não devia.
ERROS_DE_DADO = (KeyError, TypeError, ValueError, AttributeError, IndexError)

STATUS: dict[str, StatusPartida] = {
    "scheduled": "agendada",
    "in_play": "ao_vivo",
    "finished": "encerrada",
    "postponed": "adiada",
    "cancelled": "cancelada",
}
TIPOS_DE_GOL = {"Normal Goal": "normal", "Penalty": "penalti", "Own Goal": "contra"}
# As casas, na ordem de preferência: a Pinnacle é a referência de mercado eficiente.
CASAS = (("pinnacle", "Pinnacle"), ("market_avg", "Média do mercado"), ("bet365", "Bet365"))
FATORES = (
    ("avg_points_last_5", "Pontos por jogo nos últimos 5"),
    ("avg_goals_for_last_5", "Gols marcados por jogo nos últimos 5"),
    ("avg_goals_against_last_5", "Gols sofridos por jogo nos últimos 5"),
    ("avg_points_season", "Pontos por jogo na temporada"),
    ("rest_days", "Dias de descanso"),
)


@dataclass(frozen=True)
class DadosFutebol:
    """O retrato normalizado, pronto para o repositório consultar."""

    ligas: dict[str, Liga]
    times: dict[str, Time]
    partidas: list[Partida]
    classificacoes_oficiais: dict[tuple[str, int], Classificacao]
    estatisticas: dict[str, Estatisticas]
    mercados: dict[str, Mercado]
    gols: dict[str, list[Gol]]
    escalacoes: dict[str, Escalacao]
    estadios: dict[str, str]
    climas: dict[str, Clima]
    fatores: dict[str, list[Fator]]
    noticias: list[Noticia]
    agora: datetime
    zonas: dict[str, list[Zona]] = field(default_factory=dict)
    # Como a imprensa chama cada time, além do nome (do ligas.toml), pelo id.
    apelidos: dict[str, list[str]] = field(default_factory=dict)
    # O que ficou de fora por dado ruim: "tabela" ou "tabela:liga" → quantas linhas.
    descartes: dict[str, int] = field(default_factory=dict)


Descartar = Callable[[str], None]


def ligas_a_montar(jogos: list[Linha], recorte: Recorte) -> dict[str, dict[str, Any]]:
    """As ligas da plataforma e o que o `ligas.toml` diz de cada uma: as que têm jogos na fonte e
    as do `ligas.toml` (a que sumiu da fonte fica no log), dentro do recorte. A ordem é a do
    `ligas.toml`, e as que ele não conhece vêm depois, pelo id."""
    toml = tomllib.loads(LIGAS_TOML.read_text(encoding="utf-8"))
    da_fonte = {j["league_id"] for j in jogos if isinstance(j.get("league_id"), str)}
    candidatas = [*toml, *sorted(da_fonte - toml.keys())]
    return {
        liga: toml.get(liga, {})
        for liga in candidatas
        if (not recorte.ligas or liga in recorte.ligas) and liga not in recorte.ocultas
    }


def normalizar(
    crus: DadosCrus, *, agora: datetime | None = None, recorte: Recorte | None = None
) -> DadosFutebol:
    config = ligas_a_montar(crus.tabelas["silver/matches"], recorte or Recorte())
    agora = agora or (
        instante(crus.manifesto["exported_at"]) if crus.amostra else datetime.now(UTC)
    )
    t = crus.tabelas
    descartes: Counter[str] = Counter({f"{nome} (ausente)": 1 for nome in crus.ausentes})

    def descartar(onde: str) -> None:
        descartes[onde] += 1

    linhas_de_jogos = [j for j in t["silver/matches"] if j.get("league_id") in config]
    nomes = {id_: n for c in config.values() for id_, n in c.get("nomes", {}).items()}
    times = _times(t["silver/teams"], linhas_de_jogos, nomes, descartar, ordem=list(config))
    resumo = {raw: resumo_do_time(time) for raw, time in times.items()}

    ids: dict[str, str] = {}  # match_id da fonte → chave da partida
    linhas_por_partida: dict[str, Linha] = {}
    sem_predicao: dict[str, Partida] = {}
    for linha in linhas_de_jogos:
        try:
            chave = chave_partida(
                linha["league_id"],
                _utc(linha["kickoff_utc"]).date(),
                resumo[linha["home_team_id"]].id,
                resumo[linha["away_team_id"]].id,
            )
            sem_predicao[chave] = _partida(chave, linha, resumo, None, agora)
        except ERROS_DE_DADO:
            descartar(f"silver/matches:{linha['league_id']}")
            continue
        ids[linha["match_id"]] = chave
        linhas_por_partida[chave] = linha

    predicoes = _predicoes(t["gold/predictions"], ids, descartar)
    partidas = sorted(
        (
            p.model_copy(update={"predicao": predicoes[p.id]}) if p.id in predicoes else p
            for p in sem_predicao.values()
        ),
        key=lambda p: (p.inicio, p.id),
    )

    def por_partida(tabela: str) -> dict[str, Linha]:
        return {ids[j["match_id"]]: j for j in t[tabela] if j.get("match_id") in ids}

    def cada[V](tabela: str, fazer: Callable[[Linha], V | None]) -> dict[str, V]:
        return _cada(por_partida(tabela), fazer, lambda: descartar(tabela))

    taticas = por_partida("silver/match_tactics")
    features: dict[str, Linha] = {}
    for tabela in sorted(n for n in t if n.startswith(PREFIXO_DOS_FATORES)):
        features |= por_partida(tabela)
    nomes_dos_times = {
        n
        for time in times.values()
        for n in (time.nome, time.nome_curto)
        if len(n) >= NOME_MINIMO_NA_NOTICIA
    }
    dados = DadosFutebol(
        ligas={},
        times={time.id: time for time in times.values()},
        partidas=partidas,
        classificacoes_oficiais={},
        estatisticas=cada("silver/match_stats", _estatisticas),
        mercados=cada("silver/match_odds", _mercado),
        gols=_gols(t["silver/match_goals"], ids, linhas_por_partida, times, descartar),
        escalacoes=_cada(taticas, _escalacao, lambda: descartar("silver/match_tactics")),
        estadios=_cada(
            taticas, lambda v: v["stadium_name"] or None, lambda: descartar("silver/match_tactics")
        ),
        climas=cada("silver/match_weather", _clima),
        fatores=_cada(features, _fatores, lambda: descartar("gold/match_features")),
        noticias=sorted(
            _cada(
                {str(i): n for i, n in enumerate(t["silver/news_articles"])},
                lambda n: _noticia(n, nomes_dos_times),
                lambda: descartar("silver/news_articles"),
            ).values(),
            key=lambda n: n.publicada_em,
            reverse=True,
        ),
        agora=agora,
        zonas={liga: [Zona(**z) for z in c.get("zonas", [])] for liga, c in config.items()},
        apelidos={id_: a for c in config.values() for id_, a in c.get("apelidos", {}).items()},
    )
    ligas: dict[str, Liga] = {}
    for liga_id, c in config.items():
        try:
            ligas[liga_id] = _liga(liga_id, c, dados, t["silver/standings"])
        except ERROS_DE_DADO:
            descartar(f"liga:{liga_id}")
    oficiais = _classificacoes_oficiais(
        t["silver/standings"], resumo, ligas, dados.zonas, descartar
    )
    # A cobertura diz "oficial" só se a oficial passou: a que não fechou cai para a calculada.
    ligas = {
        liga_id: liga.model_copy(
            update={
                "cobertura": liga.cobertura.model_copy(
                    update={"classificacao_oficial": any(k[0] == liga_id for k in oficiais)}
                )
            }
        )
        for liga_id, liga in ligas.items()
    }
    # A liga que não fechou sai com os jogos e os times que só jogavam nela.
    partidas = [p for p in partidas if p.liga_id in ligas]
    nos_jogos = {time.id for p in partidas for time in (p.mandante, p.visitante)}
    return DadosFutebol(
        **{
            **dados.__dict__,
            "ligas": ligas,
            "partidas": partidas,
            "times": {k: v for k, v in dados.times.items() if k in nos_jogos},
            "classificacoes_oficiais": oficiais,
            "descartes": dict(descartes),
        }
    )


def _cada[V](
    linhas: dict[str, Linha], fazer: Callable[[Linha], V | None], descartar: Callable[[], None]
) -> dict[str, V]:
    """`fazer` em cada linha; a que levanta um erro de dado sai sozinha, e `None` é "não tem"."""
    resultado: dict[str, V] = {}
    for chave, linha in linhas.items():
        try:
            valor = fazer(linha)
        except ERROS_DE_DADO:
            descartar()
            continue
        if valor is not None:
            resultado[chave] = valor
    return resultado


def formato_da_temporada(partidas: list[Partida]) -> str:
    """Sem o `ligas.toml`: a temporada que tem jogo no ano seguinte é escrita "2026/27"."""
    return "ano_e_seguinte" if any(p.inicio.year > p.temporada for p in partidas) else "ano"


def nome_da_liga(liga_id: str, standings: list[Linha]) -> str:
    """Sem o `ligas.toml`: o nome da competição na classificação, ou o id legível."""
    da_fonte = next(
        (
            s["competition_name"]
            for s in standings
            if s.get("league_id") == liga_id and isinstance(s.get("competition_name"), str)
        ),
        None,
    )
    return da_fonte or liga_id.replace("_", " ").title()


def rotulo_temporada(ano: int, formato: str) -> str:
    return f"{ano}/{(ano + 1) % 100:02d}" if formato == "ano_e_seguinte" else str(ano)


def rodada(bruta: str | None) -> int | None:
    """ "7" e "Regular Season - 7" são a rodada 7; o resto (vazio, fase de grupos) não tem."""
    if not bruta:
        return None
    achado = re.search(r"(\d+)\s*$", bruta)
    return int(achado.group(1)) if achado else None


def intervalo(linescore_mandante: str | None, linescore_visitante: str | None) -> Placar | None:
    """O placar do intervalo, nos dois formatos da fonte.

    "1-0" (Football-Data.co.uk): o placar do intervalo do ponto de vista do mandante.
    "[1, 2]" (Big Balls): os gols de cada tempo. "[2]" tem um tempo só, o jogo inteiro: não diz
    o intervalo.
    """
    if not linescore_mandante or not linescore_visitante:
        return None
    if achado := re.fullmatch(r"\s*(\d+)\s*-\s*(\d+)\s*", linescore_mandante):
        return Placar(mandante=int(achado.group(1)), visitante=int(achado.group(2)))
    mandante = _lista(linescore_mandante)
    visitante = _lista(linescore_visitante)
    if len(mandante) >= DOIS_TEMPOS and len(visitante) >= DOIS_TEMPOS:
        return Placar(mandante=mandante[0], visitante=visitante[0])
    return None


def status(bruto: str, inicio: datetime, agora: datetime) -> StatusPartida:
    normalizado = STATUS.get(bruto, "agendada")
    # O ao vivo que a fonte esqueceu (o arquivo ao vivo parou) não fica "ao vivo" para sempre.
    if normalizado in {"agendada", "ao_vivo"} and inicio + DURACAO_MAXIMA < agora:
        return "a_confirmar"
    return normalizado


def lado_do_gol(nome: str, mandante: Time, visitante: Time) -> Lado | None:
    """O gol traz o apelido do time ("Wolves", "Brighton"). Casa pelo nome, pelo nome curto ou
    pelo começo do nome. Fica de fora o que não casar com nenhum dos dois ou casar com os dois
    ("Atlético" num Atlético-MG x Atlético-GO)."""
    alvo = slug(nome)
    lados: tuple[tuple[Lado, Time], ...] = (("mandante", mandante), ("visitante", visitante))

    def nomes(time: Time) -> set[str]:
        return {slug(time.nome), slug(time.nome_curto)}

    # Do critério mais estrito ao mais solto; vale o primeiro que apontar um lado só. "Wolves" não é
    # começo de "Wolverhampton Wanderers", e por isso o último compara as quatro primeiras letras.
    criterios = (
        lambda t: alvo in nomes(t),
        lambda t: any(n.startswith(alvo) or alvo.startswith(n) for n in nomes(t)),
        lambda t: slug(t.nome)[:4] == alvo[:4],
    )
    for criterio in criterios:
        candidatos: list[Lado] = [lado for lado, t in lados if criterio(t)]
        if candidatos:
            return candidatos[0] if len(candidatos) == 1 else None
    return None


def _times(  # noqa: PLR0913
    linhas: list[Linha],
    jogos: list[Linha],
    nomes: dict[str, dict[str, str]] | None = None,
    descartar: Descartar | None = None,
    *,
    ordem: list[str] | None = None,
) -> dict[str, Time]:
    """Os times dos jogos, com um slug único: o nome, e a liga junto se o nome se repetir.

    No nome repetido, o slug puro fica com o time da liga que vem antes em `ordem` (a do
    `ligas.toml`, depois as outras): uma liga nova no bucket nunca muda o id de um time que já
    existia, e o time do coração salvo continua valendo.

    `nomes` corrige o nome que a fonte escreve sem acento ou pelo apelido ("Atletico-MG",
    "Mineiro"), pelo id; o id continua o do nome da fonte, para os endereços não mudarem.
    """
    nomes = nomes or {}
    usados = {j.get("home_team_id") for j in jogos} | {j.get("away_team_id") for j in jogos}
    linhas = [linha for linha in linhas if linha.get("team_id") in usados]
    ids = _ids_dos_times(linhas, ordem or [])
    times: dict[str, Time] = {}
    for linha in linhas:
        try:
            id_ = ids[linha["team_id"]]
            correcao = nomes.get(id_, {})
            nome: str = correcao.get("nome") or linha["team_name"]
            times[linha["team_id"]] = Time(
                id=id_,
                nome=nome,
                nome_curto=correcao.get("curto") or linha["short_name"] or nome,
                sigla=linha["tla"],
                escudo_url=linha["crest_url"],
                liga_id=linha["league_id"],
                pais=linha["country"],
            )
        except ERROS_DE_DADO:
            if descartar:
                descartar("silver/teams")
    return times


def _ids_dos_times(linhas: list[Linha], ordem: list[str]) -> dict[str, str]:
    """team_id → slug. No nome repetido, o slug puro é do único time da liga mais à frente em
    `ordem`; os outros (e todos, se houver empate) ganham a liga junto."""
    prioridade = {liga: i for i, liga in enumerate(ordem)}
    grupos: dict[str, list[Linha]] = defaultdict(list)
    for linha in linhas:
        if isinstance(linha.get("team_name"), str):
            grupos[slug(linha["team_name"])].append(linha)
    ids: dict[str, str] = {}
    for base, grupo in grupos.items():
        posicao = [prioridade.get(str(linha.get("league_id")), len(ordem)) for linha in grupo]
        primeiro = posicao.index(min(posicao)) if posicao.count(min(posicao)) == 1 else None
        for i, linha in enumerate(grupo):
            sufixo = "" if i == primeiro or len(grupo) == 1 else f"-{slug(str(linha['league_id']))}"
            ids[linha["team_id"]] = base + sufixo
    return ids


def resumo_do_time(time: TimeResumo) -> TimeResumo:
    """Só o que a tela precisa para mostrar o time num jogo ou numa tabela."""
    return TimeResumo(
        id=time.id,
        nome=time.nome,
        nome_curto=time.nome_curto,
        sigla=time.sigla,
        escudo_url=time.escudo_url,
    )


def _partida(
    chave: str,
    linha: Linha,
    resumo: dict[str, TimeResumo],
    predicao: Predicao | None,
    agora: datetime,
) -> Partida:
    inicio = _utc(linha["kickoff_utc"])
    situacao = status(linha["status"], inicio, agora)
    gols_mandante, gols_visitante = linha["score_home"], linha["score_away"]
    # O ao vivo traz o placar parcial: quem conta resultados olha o status, não o placar.
    placar = (
        Placar(mandante=gols_mandante, visitante=gols_visitante)
        if situacao in {"encerrada", "ao_vivo"}
        and gols_mandante is not None
        and gols_visitante is not None
        else None
    )
    return Partida(
        id=chave,
        liga_id=linha["league_id"],
        temporada=int(linha["season"]),
        rodada=rodada(linha["round"]),
        inicio=inicio,
        status=situacao,
        mandante=resumo[linha["home_team_id"]],
        visitante=resumo[linha["away_team_id"]],
        placar=placar,
        intervalo=(
            intervalo(linha["linescore_home"], linha["linescore_away"])
            if situacao == "encerrada" and placar
            else None
        ),
        publico=linha["attendance"],
        predicao=predicao,
    )


def _predicoes(
    linhas: list[Linha], ids: dict[str, str], descartar: Descartar | None = None
) -> dict[str, Predicao]:
    """As predições do modelo, só com a prova de que vieram antes do jogo: o replay da demo
    prevê jogos já jogados, e sem a prova a predição pode ter visto o resultado."""
    resultado: dict[str, Predicao] = {}
    for linha in linhas:
        antes = linha.get("prevista_antes_do_jogo") or linha.get("features_antes_do_jogo")
        if not antes or linha.get("match_id") not in ids:
            continue
        try:
            predicao = Predicao(
                id=linha.get("prediction_id") or None,
                probabilidades=Probabilidades(
                    mandante=linha["prob_home"],
                    empate=linha["prob_draw"],
                    visitante=linha["prob_away"],
                ),
                modelo=linha["model_name"],
                versao=linha["model_version"],
                feita_em=_utc(linha["predicted_at"]),
            )
        except ERROS_DE_DADO:
            if descartar:
                descartar("gold/predictions")
            continue
        resultado[ids[linha["match_id"]]] = predicao
    return resultado


def _estatisticas(linha: Linha) -> Estatisticas:
    def lado(prefixo: str) -> LadoEstatisticas:
        return LadoEstatisticas(
            chutes=linha[f"{prefixo}_shots"],
            chutes_no_alvo=linha[f"{prefixo}_shots_on_target"],
            faltas=linha[f"{prefixo}_fouls"],
            escanteios=linha[f"{prefixo}_corners"],
            amarelos=linha[f"{prefixo}_yellow_cards"],
            vermelhos=linha[f"{prefixo}_red_cards"],
        )

    return Estatisticas(
        mandante=lado("home"), visitante=lado("away"), arbitro=linha["referee"] or None
    )


def _mercado(linha: Linha) -> Mercado | None:
    for prefixo, nome in CASAS:
        odds = [linha[f"{prefixo}_{r}"] for r in ("home_win", "draw", "away_win")]
        if all(o and o > 1 for o in odds):
            inversos = [1 / o for o in odds]
            total = sum(inversos)
            mandante, empate, visitante = (i / total for i in inversos)
            return Mercado(
                fonte=nome,
                probabilidades=Probabilidades(
                    mandante=mandante, empate=empate, visitante=visitante
                ),
            )
    return None


def _gols(
    linhas: list[Linha],
    ids: dict[str, str],
    partidas: dict[str, Linha],
    times: dict[str, Time],
    descartar: Descartar | None = None,
) -> dict[str, list[Gol]]:
    gols: dict[str, list[Gol]] = defaultdict(list)
    for linha in linhas:
        tipo = TIPOS_DE_GOL.get(linha.get("goal_type"))  # pyright: ignore[reportArgumentType]
        if tipo is None or linha.get("match_id") not in ids:  # o pênalti perdido não é gol
            continue
        chave = ids[linha["match_id"]]
        jogo = partidas[chave]
        try:
            lado = lado_do_gol(
                linha["team_name"], times[jogo["home_team_id"]], times[jogo["away_team_id"]]
            )
            if lado is None:
                continue
            gol = Gol(
                minuto=linha["elapsed"],
                acrescimo=linha["elapsed_extra"] or None,
                lado=lado,
                autor=linha["player_name"],
                assistencia=linha["assist_name"],
                tipo=tipo,  # pyright: ignore[reportArgumentType]
            )
        except ERROS_DE_DADO:
            if descartar:
                descartar("silver/match_goals")
            continue
        gols[chave].append(gol)
    return {
        chave: sorted(lista, key=lambda g: (g.minuto, g.acrescimo or 0))
        for chave, lista in gols.items()
        if _somam_o_placar(lista, partidas[chave])
    }


def _somam_o_placar(gols: list[Gol], jogo: Linha) -> bool:
    mandante = sum(g.lado == "mandante" for g in gols)
    return (mandante, len(gols) - mandante) == (jogo["score_home"], jogo["score_away"])


def _escalacao(linha: Linha) -> Escalacao:
    return Escalacao(
        formacao_mandante=linha["home_formation"],
        formacao_visitante=linha["away_formation"],
        tecnico_mandante=linha["home_coach"],
        tecnico_visitante=linha["away_coach"],
    )


def _clima(linha: Linha) -> Clima:
    return Clima(
        temperatura_c=linha["temperature_c"],
        sensacao_c=linha["apparent_temperature_c"],
        umidade_pct=linha["relative_humidity_pct"],
        chuva_mm=linha["precipitation_mm"],
        condicao=linha["condition"],
    )


def _fatores(linha: Linha) -> list[Fator]:
    fatores = [
        Fator(
            chave=chave,
            rotulo=rotulo,
            mandante=linha[f"home_{chave}"],
            visitante=linha[f"away_{chave}"],
        )
        for chave, rotulo in FATORES
    ]
    fatores.append(
        Fator(
            chave="h2h_avg_points_last_5",
            rotulo="Pontos por jogo do mandante nos últimos 5 confrontos",
            mandante=linha["h2h_avg_points_last_5"],
            visitante=None,
        )
    )
    return [f for f in fatores if f.mandante is not None or f.visitante is not None]


# Os feeds só de futebol entram direto. Nos gerais (Sky, BBC, ge, Gazeta, Metrópoles), conta a
# seção de futebol do site; sem ela, o título que cita um time da plataforma ou um termo de futebol.
FEEDS_DE_FUTEBOL = ("guardian_football", "trivela", "as_primera", "gnews_")
SECOES_DE_FUTEBOL = re.compile(r"/(futebol|football)(-[a-z]+)?/|gazetaesportiva\.com/times/")
TERMOS_DE_FUTEBOL = (
    "futebol",
    "football",
    "soccer",
    "brasileirão",
    "libertadores",
    "sul-americana",
    "copa do brasil",
    "champions league",
    "liga dos campeões",
    "premier league",
    "la liga",
    "laliga",
    "goleia",
    "goleada",
)
# Nomes curtos demais ("Sport", "Remo") casariam com qualquer texto.
NOME_MINIMO_NA_NOTICIA = 6
OUTROS_ESPORTES = re.compile(r"futebol (americano|de areia)|futsal|\bnfl\b", re.IGNORECASE)


def e_futebol(feed: str | None, url: str, titulo: str = "", times: Iterable[str] = ()) -> bool:
    """O feed, a seção do endereço e o título dizem se a notícia é de futebol."""
    if feed and feed.startswith(FEEDS_DE_FUTEBOL):
        return True
    if OUTROS_ESPORTES.search(titulo):
        return False
    if SECOES_DE_FUTEBOL.search(url):
        return True
    termos = [*TERMOS_DE_FUTEBOL, *times]
    return any(re.search(rf"\b{re.escape(termo)}\b", titulo, re.IGNORECASE) for termo in termos)


def _noticia(linha: Linha, times: Iterable[str]) -> Noticia:
    return Noticia(
        id=str(linha["article_id"]),
        titulo=linha["title"],
        resumo=linha["summary"] or None,
        # A coluna é nova no bucket: sem ela, a notícia só não tem o resumo da faixa.
        resumo_ticker=linha.get("ticker_summary") or None,
        url=linha["article_url"],
        fonte=linha["source"],
        publicada_em=_utc(linha["published_at"]),
        idioma=linha["language"],
        futebol=e_futebol(linha["feed_topic"], linha["article_url"], linha["title"], times),
    )


def _liga(
    liga_id: str, config: dict[str, Any], dados: DadosFutebol, standings: list[Linha]
) -> Liga:
    partidas = [p for p in dados.partidas if p.liga_id == liga_id]
    anos = sorted({p.temporada for p in partidas})
    formato = config.get("temporada") or formato_da_temporada(partidas)
    temporadas = [Temporada(ano=a, rotulo=rotulo_temporada(a, formato)) for a in anos]
    if not temporadas:
        raise ValueError(f"a liga {liga_id} não tem jogos na fonte")
    ids = {p.id for p in partidas}
    return Liga(
        id=liga_id,
        nome=config.get("nome") or nome_da_liga(liga_id, standings),
        pais=config.get("pais"),
        temporada_atual=temporadas[-1],
        temporadas=temporadas,
        zonas=dados.zonas[liga_id],
        cobertura=Cobertura(
            classificacao_oficial=False,  # acertada depois, com as oficiais que passaram
            estatisticas=bool(ids & dados.estatisticas.keys()),
            odds=bool(ids & dados.mercados.keys()),
            gols=bool(ids & dados.gols.keys()),
            escalacao=bool(ids & dados.escalacoes.keys()),
            clima=bool(ids & dados.climas.keys()),
            fatores=bool(ids & dados.fatores.keys()),
            predicoes=any(p.predicao for p in partidas),
        ),
    )


def _classificacoes_oficiais(
    linhas: list[Linha],
    resumo: dict[str, TimeResumo],
    ligas: dict[str, Liga],
    zonas: dict[str, list[Zona]],
    descartar: Descartar | None = None,
) -> dict[tuple[str, int], Classificacao]:
    """As oficiais por liga e temporada; a que não fecha sai, e a tela usa a calculada."""
    por_temporada: dict[tuple[str, int], list[Linha]] = defaultdict(list)
    for linha in linhas:
        if linha.get("league_id") in ligas and linha.get("team_id") in resumo:
            por_temporada[(linha["league_id"], linha.get("season"))].append(linha)  # pyright: ignore[reportArgumentType]
    resultado = {}
    for (liga_id, ano), grupo in por_temporada.items():
        try:
            resultado[(liga_id, ano)] = _classificacao_oficial(
                ligas[liga_id], ano, grupo, resumo, zonas[liga_id]
            )
        except ERROS_DE_DADO:
            if descartar:
                descartar(f"silver/standings:{liga_id}")
    return resultado


def _classificacao_oficial(
    liga: Liga, ano: int, grupo: list[Linha], resumo: dict[str, TimeResumo], zonas: list[Zona]
) -> Classificacao:
    temporada = next((t for t in liga.temporadas if t.ano == ano), None)
    if temporada is None:
        raise ValueError(f"a classificação de {liga.id} {ano} não tem jogos na fonte")
    return Classificacao(
        liga_id=liga.id,
        temporada=temporada,
        oficial=True,
        linhas=[
            LinhaClassificacao(
                posicao=s["rank"],
                time=resumo[s["team_id"]],
                jogos=s["played"],
                vitorias=s["won"],
                empates=s["draw"],
                derrotas=s["lost"],
                gols_pro=s["goals_for"],
                gols_contra=s["goals_against"],
                saldo=s["goal_difference"],
                pontos=s["points"],
                forma=[],
                zona=zona_da_posicao(s["rank"], zonas),
            )
            for s in sorted(grupo, key=lambda s: s["rank"])
        ],
    )


def zona_da_posicao(posicao: int, zonas: list[Zona]) -> Zona | None:
    return next((z for z in zonas if z.de <= posicao <= z.ate), None)


def _lista(texto: str) -> list[int]:
    return [int(n) for n in re.findall(r"\d+", texto)]


def _utc(valor: datetime | str) -> datetime:
    """A fonte grava o horário em UTC sem fuso; a plataforma trabalha com o fuso explícito."""
    momento = instante(valor) if isinstance(valor, str) else valor
    return momento.replace(tzinfo=UTC) if momento.tzinfo is None else momento.astimezone(UTC)


def instante(texto: str) -> datetime:
    return datetime.fromisoformat(texto.replace("Z", "+00:00"))
