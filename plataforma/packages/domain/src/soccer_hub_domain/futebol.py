"""O futebol como a plataforma o vê, já normalizado e independente da fonte dos dados.

Os nomes estão em português, a língua do produto; os do bucket do time de dados ficam em inglês.
O que chega em inglês ainda não passou pela normalização.
"""

import re
import unicodedata
from datetime import date
from typing import Literal

from pydantic import AwareDatetime, Field

from soccer_hub_domain.base import DomainModel

Resultado = Literal["V", "E", "D"]
Lado = Literal["mandante", "visitante"]
# "a_confirmar": agendada com o horário já no passado, sem resultado na fonte.
# "ao_vivo": em andamento, com o placar parcial; só "encerrada" conta como resultado.
StatusPartida = Literal["agendada", "a_confirmar", "ao_vivo", "encerrada", "adiada", "cancelada"]
TipoZona = Literal["continental", "continental_secundaria", "rebaixamento"]


def slug(texto: str) -> str:
    """Identificador de URL: sem acento, minúsculo, com hífens ("Atlético-MG" → "atletico-mg")."""
    sem_acento = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", sem_acento.lower()).strip("-")


def chave_partida(liga_id: str, dia: date, mandante: str, visitante: str) -> str:
    """A identidade da partida: não muda quando a fonte troca o id no fim do jogo.

    A data entra porque o mesmo confronto se repete na temporada em ligas com segunda fase
    (Escócia, Bélgica).
    """
    return f"{liga_id}/{dia.isoformat()}/{mandante}-x-{visitante}"


class Temporada(DomainModel):
    ano: int
    rotulo: str = Field(description='Como a temporada aparece na tela: "2026" ou "2026/27".')


class Zona(DomainModel):
    nome: str
    de: int
    ate: int
    tipo: TipoZona


class Cobertura(DomainModel):
    """O que a liga tem: a tela mostra só os blocos que existem."""

    classificacao_oficial: bool
    estatisticas: bool
    odds: bool
    gols: bool
    escalacao: bool
    clima: bool
    fatores: bool
    predicoes: bool


class Liga(DomainModel):
    id: str
    nome: str
    # A liga que entra sozinha pelo bucket, sem o ligas.toml, não tem país.
    pais: str | None
    temporada_atual: Temporada
    temporadas: list[Temporada]
    zonas: list[Zona]
    cobertura: Cobertura


class TimeResumo(DomainModel):
    id: str
    nome: str
    nome_curto: str
    sigla: str | None
    escudo_url: str | None


class Time(TimeResumo):
    liga_id: str
    pais: str | None


class Placar(DomainModel):
    mandante: int
    visitante: int


class Probabilidades(DomainModel):
    mandante: float
    empate: float
    visitante: float


class Predicao(DomainModel):
    # O prediction_id do time de dados: o mesmo do log da API do modelo no Cloud Logging.
    id: str | None
    probabilidades: Probabilidades
    modelo: str
    versao: str
    feita_em: AwareDatetime


class Partida(DomainModel):
    id: str = Field(description="A chave da partida (chave_partida).")
    liga_id: str
    temporada: int
    rodada: int | None
    inicio: AwareDatetime
    status: StatusPartida
    mandante: TimeResumo
    visitante: TimeResumo
    placar: Placar | None
    intervalo: Placar | None
    publico: int | None
    predicao: Predicao | None


class LadoEstatisticas(DomainModel):
    chutes: int | None
    chutes_no_alvo: int | None
    faltas: int | None
    escanteios: int | None
    amarelos: int | None
    vermelhos: int | None


class Estatisticas(DomainModel):
    mandante: LadoEstatisticas
    visitante: LadoEstatisticas
    arbitro: str | None


class Mercado(DomainModel):
    """A probabilidade implícita nas odds de fechamento (1/odd, normalizada)."""

    fonte: str
    probabilidades: Probabilidades


class Gol(DomainModel):
    minuto: int
    acrescimo: int | None
    lado: Lado
    autor: str | None
    assistencia: str | None
    tipo: Literal["normal", "penalti", "contra"]


class Escalacao(DomainModel):
    formacao_mandante: str | None
    formacao_visitante: str | None
    tecnico_mandante: str | None
    tecnico_visitante: str | None


class Clima(DomainModel):
    temperatura_c: float | None
    sensacao_c: float | None
    umidade_pct: float | None
    chuva_mm: float | None
    condicao: str | None


class Fator(DomainModel):
    chave: str
    rotulo: str
    mandante: float | None
    visitante: float | None


class CartaoPartida(DomainModel):
    """A partida com a forma dos dois times antes dela: o que o card de partida mostra."""

    partida: Partida
    forma_mandante: list[Resultado]
    forma_visitante: list[Resultado]


class ResultadoForma(DomainModel):
    resultado: Resultado
    partida_id: str
    inicio: AwareDatetime
    adversario: TimeResumo
    em_casa: bool
    placar: Placar


class Confronto(DomainModel):
    a: TimeResumo
    b: TimeResumo
    vitorias_a: int
    empates: int
    vitorias_b: int
    partidas: list[Partida]


class DetalhePartida(DomainModel):
    partida: Partida
    estadio: str | None
    estatisticas: Estatisticas | None
    mercado: Mercado | None
    gols: list[Gol]
    escalacao: Escalacao | None
    clima: Clima | None
    fatores: list[Fator]
    forma_mandante: list[ResultadoForma]
    forma_visitante: list[ResultadoForma]
    confronto: Confronto


class LinhaClassificacao(DomainModel):
    posicao: int
    time: TimeResumo
    jogos: int
    vitorias: int
    empates: int
    derrotas: int
    gols_pro: int
    gols_contra: int
    saldo: int
    pontos: int
    forma: list[Resultado]
    zona: Zona | None


class Classificacao(DomainModel):
    liga_id: str
    temporada: Temporada
    oficial: bool = Field(description="A da fonte; senão, calculada dos jogos pela plataforma.")
    linhas: list[LinhaClassificacao]


class Desempenho(DomainModel):
    jogos: int
    vitorias: int
    empates: int
    derrotas: int
    gols_pro: int
    gols_contra: int


class DetalheTime(DomainModel):
    time: Time
    temporada: Temporada
    posicao: int | None
    forma: list[ResultadoForma]
    proximas: list[Partida]
    em_casa: Desempenho
    fora: Desempenho


class Noticia(DomainModel):
    id: str
    titulo: str
    resumo: str | None
    # Uma frase curta para a faixa de notícias, escrita pelo Claude no pipeline; nula enquanto a
    # notícia não foi resumida (e com o bucket que ainda não tem a coluna).
    resumo_ticker: str | None
    url: str
    fonte: str
    publicada_em: AwareDatetime
    idioma: str
    # Os feeds gerais também trazem NBA, boxe e F1: a notícia diz se é de futebol.
    futebol: bool


MotivoSemVideo = Literal["nao_encontrado", "jogo_nao_encerrado", "indisponivel"]


class Video(DomainModel):
    """Um vídeo do YouTube que o site pode incorporar."""

    id: str = Field(description="O id do vídeo no YouTube (11 caracteres).")
    titulo: str
    canal: str
    publicado_em: AwareDatetime
    duracao_s: int
    url: str = Field(description="O endereço do vídeo no YouTube.")


class ResultadoVideo(DomainModel):
    """O melhor vídeo para a busca, ou o motivo de não haver (nunca um erro: o chat explica)."""

    video: Video | None
    motivo: MotivoSemVideo | None


class VersaoDados(DomainModel):
    versao: str
    exportada_em: AwareDatetime
    commit: str
    amostra: bool = Field(description="A cópia congelada no repositório, não o bucket ao vivo.")
    agora: AwareDatetime = Field(
        description='O "agora" da plataforma: com a amostra, a exportação.'
    )
