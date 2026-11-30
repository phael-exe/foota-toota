"""Rotas HTTP da API do modelo."""

from __future__ import annotations

import logging
import time
from collections import Counter
from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel, Field

from .config import LIGAS, Config, Liga, agora
from .features import Features
from .modelos import Modelos, SemCampeaoError, SemModeloError, fonte_padrao
from .predicao import predicao
from .registro import solicitante, trace


log = logging.getLogger("modelo")

# Pedidos por chamada do /predict/lote
LOTE_MAXIMO = 100


class FalhaError(Exception):
    """Um pedido que não vira predição. `motivo` é o que o Dataflow lê para
    decidir se re-tenta (503) ou registra e segue (404, 409, 422)."""

    def __init__(self, status: int, motivo: str, mensagem: str) -> None:
        super().__init__(mensagem)
        self.status = status
        self.motivo = motivo
        self.mensagem = mensagem

    def http(self) -> HTTPException:
        detalhe = {"motivo": self.motivo, "mensagem": self.mensagem}
        return HTTPException(self.status, detalhe)


class Pedido(BaseModel):
    match_id: str
    league_id: str | None = None
    # Com o evento que originou o pedido, o prediction_id é sempre o mesmo
    event_id: str | None = None
    # Código do Football-Data.org (BSA, PL...), quando não vem league_id
    competition: str | None = None
    # Para achar a partida pelo confronto quando a gold a guarda com o id de
    # outra fonte (o replay traz ids fdorg_)
    season: int | None = None
    home_team_id: str | None = None
    away_team_id: str | None = None
    # Features diretas, para simular uma partida: as que faltam viram NaN
    features: dict[str, float | None] | None = None


class Lote(BaseModel):
    pedidos: list[Pedido] = Field(min_length=1, max_length=LOTE_MAXIMO)


def criar_app(
    cfg: Config | None = None,
    *,
    features: dict[str, Features] | None = None,
    modelos: Modelos | None = None,
    relogio: Callable[[], str] = agora,
    aquecer: bool = False,
) -> FastAPI:
    cfg = cfg or Config.do_ambiente()
    if features is None:
        features = {
            liga.league_id: Features(liga, cfg.dados_url, cfg.recarregar_s)
            for liga in LIGAS.values()
        }
    lojas = features
    modelos_ = modelos or Modelos(fonte_padrao(cfg), cfg.recarregar_s)

    def aquecer_tudo() -> None:
        """Lê features e modelos antes de aceitar pedidos; o que falhar é
        lido de novo no primeiro uso, sem impedir o serviço de subir."""
        for loja in lojas.values():
            try:
                loja.buscar("")
                modelos_.obter(loja.liga)
            except Exception as erro:
                log.warning("%s: aquecimento: %s", loja.liga.league_id, erro)

    @asynccontextmanager
    async def ciclo(_: FastAPI) -> AsyncIterator[None]:
        # Na inicialização, não numa thread: o Cloud Run só dá CPU durante
        # pedidos, e uma thread em segundo plano ficava parada até o
        # primeiro /predict. O uvicorn só abre a porta depois disto, então
        # o Cloud Run segura o primeiro pedido até tudo estar carregado.
        if aquecer:
            await run_in_threadpool(aquecer_tudo)
        yield

    app = FastAPI(title="Foota Toota: modelo", lifespan=ciclo)

    @app.get("/health")
    def saude() -> dict:
        return {
            "ligas": {
                liga_id: {
                    "modelo": loja.liga.modelo,
                    "versao": modelos_.versao(loja.liga),
                    "motivo": "sem_campeao"
                    if modelos_.sem_campeao(loja.liga)
                    else None,
                    "partidas": len(loja),
                    "features_lidas_em": loja.lido_em,
                }
                for liga_id, loja in lojas.items()
            },
        }

    def localizar(pedido: Pedido) -> tuple[Liga, dict]:
        if pedido.league_id is not None and pedido.league_id not in lojas:
            raise FalhaError(
                422,
                "pedido_invalido",
                f"league_id desconhecido; use um de {sorted(lojas)}",
            )
        if pedido.features is not None:
            if pedido.league_id is None:
                raise FalhaError(
                    422, "pedido_invalido", "features diretas pedem league_id"
                )
            return lojas[pedido.league_id].liga, pedido.features
        evento = {
            "season": pedido.season,
            "home_team_id": pedido.home_team_id,
            "away_team_id": pedido.away_team_id,
        }
        for loja in candidatas(pedido):
            try:
                linha = loja.buscar(pedido.match_id, evento)
            except Exception as erro:
                log.exception("%s: gold", loja.liga.league_id)
                raise FalhaError(
                    503, "indisponivel", "gold indisponível"
                ) from erro
            if linha is not None:
                return loja.liga, linha
        raise FalhaError(
            404, "fora_da_gold", f"{pedido.match_id} não está na gold"
        )

    def candidatas(pedido: Pedido) -> list[Features]:
        """As lojas onde procurar: a do league_id, a da competição ou todas.
        Competição sem liga aqui é competição sem modelo."""
        if pedido.league_id:
            return [lojas[pedido.league_id]]
        if pedido.competition:
            achadas = [
                loja
                for loja in lojas.values()
                if loja.liga.competicao == pedido.competition
            ]
            if not achadas:
                raise FalhaError(
                    409,
                    "sem_campeao",
                    f"competição {pedido.competition} sem modelo",
                )
            return achadas
        return list(lojas.values())

    def modelo_da(liga: Liga) -> Any:
        try:
            return modelos_.obter(liga)
        except SemCampeaoError as erro:
            raise FalhaError(409, "sem_campeao", str(erro)) from erro
        except SemModeloError as erro:
            raise FalhaError(503, "indisponivel", str(erro)) from erro

    def contexto(request: Request) -> dict:
        """Quem pediu (o e-mail do token), a origem que o chamador declara
        (X-Origem: dataflow, repredicao_diaria...) e o trace da requisição."""
        cabecalhos = request.headers
        return {
            "solicitante": solicitante(
                cabecalhos.get("authorization")
                or cabecalhos.get("x-serverless-authorization")
            ),
            "origem": cabecalhos.get("x-origem"),
            **trace(cabecalhos.get("x-cloud-trace-context"), cfg.projeto),
        }

    def registrar(p: dict, ctx: dict) -> None:
        log.info(
            "predição %s %s: casa %.2f, empate %.2f, fora %.2f (%s v%s)",
            p["league_id"],
            p["match_id"],
            p["prob_home"],
            p["prob_draw"],
            p["prob_away"],
            p["model_name"],
            p["model_version"],
            extra={
                "campos": {
                    "evento": "predicao",
                    "liga": p["league_id"],
                    "match_id": p["match_id"],
                    "event_id": p["event_id"],
                    "prediction_id": p["prediction_id"],
                    "modelo": p["model_name"],
                    "versao": p["model_version"],
                    "prob_home": p["prob_home"],
                    "prob_draw": p["prob_draw"],
                    "prob_away": p["prob_away"],
                    "resultado_previsto": p["predicted_outcome"],
                    "features_ate": p["features_ate"],
                    **ctx,
                }
            },
        )

    def registrar_falha(pedido: Pedido, falha: FalhaError, ctx: dict) -> None:
        log.warning(
            "sem predição %s: %s (%s)",
            pedido.match_id,
            falha.motivo,
            falha.mensagem,
            extra={
                "campos": {
                    "evento": "predicao_falhou",
                    "liga": pedido.league_id,
                    "match_id": pedido.match_id,
                    "event_id": pedido.event_id,
                    "motivo": falha.motivo,
                    "status": falha.status,
                    **ctx,
                }
            },
        )

    def prever(pedido: Pedido) -> dict:
        """A predição do pedido, ou FalhaError."""
        liga, linha = localizar(pedido)
        modelo = modelo_da(liga)
        if pedido.features is not None:
            sobra = sorted(set(pedido.features) - set(modelo.features))
            if sobra:
                raise FalhaError(
                    422, "pedido_invalido", f"features desconhecidas: {sobra}"
                )
        else:
            colunas = lojas[liga.league_id].colunas
            faltam = sorted(set(modelo.features) - colunas)
            if faltam:
                # 409: a versão não casa com a gold até alguém agir;
                # re-tentar não resolve
                raise FalhaError(
                    409, "features_ausentes", f"a gold não tem {faltam}"
                )
        return predicao(
            liga, modelo, linha, pedido.match_id, pedido.event_id, relogio()
        )

    @app.post("/predict")
    def predict(pedido: Pedido, request: Request) -> dict:
        ctx = contexto(request)
        try:
            resposta = prever(pedido)
        except FalhaError as falha:
            registrar_falha(pedido, falha, ctx)
            raise falha.http() from falha
        registrar(resposta, ctx)
        return resposta

    @app.post("/predict/lote")
    def predict_lote(lote: Lote, request: Request) -> dict:
        """Um resultado por pedido, na ordem; a resposta é sempre 200 e cada
        item traz o status que o /predict daria."""
        inicio = time.monotonic()
        ctx = contexto(request)
        resultados = []
        por_liga: Counter[str] = Counter()
        falhas: Counter[str] = Counter()
        for pedido in lote.pedidos:
            item = {"match_id": pedido.match_id, "event_id": pedido.event_id}
            try:
                resposta = prever(pedido)
                registrar(resposta, ctx)
                por_liga[resposta["league_id"]] += 1
                item |= {"status": 200, "predicao": resposta, "motivo": None}
            except FalhaError as falha:
                registrar_falha(pedido, falha, ctx)
                falhas[falha.motivo] += 1
                item |= {
                    "status": falha.status,
                    "predicao": None,
                    "motivo": falha.motivo,
                }
            except Exception:
                # Um pedido quebrado não derruba o lote inteiro
                log.exception("%s: erro inesperado", pedido.match_id)
                falhas["erro_interno"] += 1
                item |= {
                    "status": 500,
                    "predicao": None,
                    "motivo": "erro_interno",
                }
            resultados.append(item)
        log.info(
            "lote: %d pedidos, %d predições",
            len(lote.pedidos),
            sum(por_liga.values()),
            extra={
                "campos": {
                    "evento": "lote",
                    "pedidos": len(lote.pedidos),
                    "predicoes": sum(por_liga.values()),
                    "por_liga": dict(por_liga),
                    "falhas": dict(falhas),
                    "duracao_ms": round((time.monotonic() - inicio) * 1000),
                    **ctx,
                }
            },
        )
        return {"resultados": resultados}

    return app
