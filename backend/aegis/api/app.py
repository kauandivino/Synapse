"""Aplicação FastAPI do AEGIS.

Rotas:
  GET  /api/health                  estado do serviço (sem dados pessoais)
  GET  /api/help                    canais oficiais e serviços verificados (independe da IA)
  GET  /api/rede                    rede de apoio: conteúdo estático e serviços verificados (D20)
  GET  /api/mitos                   mitos e verdades (D22): conteúdo estático, sem sessão
  *    /api/demo/roda/...            laboratório da fase 2 (grupos fechados com mediação), só demonstração (D21)
  POST /api/session/start           inicia sessão efêmera
  POST /api/session/turn            um turno da jornada da mulher
  /api/demo/*, /api/manager/*, /api/lab/*   modo demonstrativo (somente dados sintéticos)
"""

from __future__ import annotations

import logging
from typing import Any

from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from .. import __version__
from ..contracts.api import TurnRequest, TurnResponse
from ..contracts.common import FactStatus
from ..demo import DemoService
from ..fortress.middleware import SecurityMiddleware
from ..fortress.ratelimit import RateLimiter
from ..panorama.schema import panorama_schema
from ..roda.lab import RodaError, RodaLab
from ..runtime import Runtime, get_runtime
from ..safegraph.planner import service_view
from ..safegraph.schedule import now_brt

logger = logging.getLogger("aegis.api")


class AssessRequest(BaseModel):
    case_id: str | None = Field(default=None, max_length=16)
    facts: dict[str, FactStatus] | None = None


class ExtractRequest(BaseModel):
    text: str = Field(min_length=1, max_length=6000)


class RodaInviteRequest(BaseModel):
    service_id: str = Field(min_length=1, max_length=80)


class RodaJoinRequest(BaseModel):
    code: str = Field(min_length=1, max_length=40)


class RodaPostRequest(BaseModel):
    token: str = Field(min_length=1, max_length=80)
    text: str = Field(max_length=2000)


class RodaTokenRequest(BaseModel):
    token: str = Field(min_length=1, max_length=80)


class RodaMediatorRequest(BaseModel):
    online: bool


class RodaModerateRequest(BaseModel):
    message_id: str = Field(min_length=1, max_length=40)
    approve: bool


class SimulateRequest(BaseModel):
    scenario_ids: list[str] = Field(min_length=1, max_length=5)
    replications: int = Field(default=20, ge=2, le=60)


def _client_id(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for", "")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "anon"


def create_app(runtime: Runtime | None = None) -> FastAPI:
    rt = runtime or get_runtime()
    settings = rt.settings
    show_docs = not settings.is_production
    app = FastAPI(
        title="AEGIS API",
        version=__version__,
        description="Protótipo de pesquisa — Desafio PROTEGE. Somente dados sintéticos.",
        docs_url="/api/docs" if show_docs else None,
        openapi_url="/api/openapi.json" if show_docs else None,
        redoc_url=None,
    )
    app.add_middleware(SecurityMiddleware, max_body_bytes=settings.max_body_bytes)
    limiter = RateLimiter()
    demo = DemoService(rt)
    roda = RodaLab(rt.kb, rt.affect)  # D21: laboratório da fase 2, só em memória, só no modo demonstrativo

    # -------------------------------------------------------------- erros sem eco de conteúdo

    @app.exception_handler(RequestValidationError)
    async def _validation_error(_: Request, exc: RequestValidationError) -> JSONResponse:
        fields = sorted({".".join(str(p) for p in e.get("loc", ())) for e in exc.errors()})
        return JSONResponse(status_code=422, content={"error": "entrada_invalida", "fields": fields})

    @app.exception_handler(Exception)
    async def _unexpected(_: Request, exc: Exception) -> JSONResponse:
        logger.error("erro_inesperado tipo=%s", type(exc).__name__)
        return JSONResponse(status_code=500, content={"error": "erro_interno"})

    # -------------------------------------------------------------- dependências

    def limit(group: str, per_minute: int):
        def dependency(request: Request) -> None:
            if not limiter.allow(_client_id(request), group, per_minute):
                raise HTTPException(status_code=429, detail="muitas_requisicoes")

        return dependency

    def require_demo(x_demo_key: str | None = Header(default=None)) -> None:
        if not settings.demo_enabled:
            raise HTTPException(status_code=404, detail="nao_encontrado")
        if settings.demo_access_code and x_demo_key != settings.demo_access_code:
            raise HTTPException(status_code=401, detail="codigo_de_acesso_invalido")

    session_limit = limit("sessao", settings.rate_limit_per_minute)

    # -------------------------------------------------------------- jornada da mulher

    @app.get("/api/health")
    def health() -> dict[str, Any]:
        return {
            "status": "ok",
            "version": __version__,
            "knowledge_version": rt.kb.version,
            "knowledge_hash": rt.kb.content_hash,
            "llm_configured": settings.llm_configured,
            "demo_enabled": settings.demo_enabled,
            "demo_requires_code": bool(settings.demo_access_code),
            "session_secret_ephemeral": settings.session_secret_is_ephemeral,
        }

    @app.get("/api/help")
    def help_channels() -> dict[str, Any]:
        now = now_brt()  # selos "aberto agora" / "abre às…" também no diretório de ajuda
        services = [service_view(s, now=now) for s in rt.kb.services.values() if s.displayable]
        return {
            "channels": [c.model_dump() for c in rt.orchestrator.help_channels],
            "services": [s.model_dump(mode="json") for s in services],
            "catalog_version": rt.kb.catalog.catalog_version,
        }

    @app.get("/api/rede")
    def community_endpoint() -> dict[str, Any]:
        # REDE (D20): conteúdo estático e serviços verificados. Sem sessão, nada guardado, igual para todas.
        now = now_brt()
        wanted = set(rt.kb.community.groups.capabilities)
        services = [
            service_view(s, now=now) for s in rt.kb.services.values() if s.displayable and wanted & set(s.capabilities)
        ]
        return {
            "community": rt.kb.community.model_dump(mode="json", exclude={"source_ids"}),
            "services": [s.model_dump(mode="json") for s in services],
        }

    @app.get("/api/mitos")
    def myths_endpoint() -> dict[str, Any]:
        # Mitos e verdades (D22): conteúdo estático, sem sessão. As fontes seguem só a referência legível.
        return rt.kb.myths.model_dump(mode="json", exclude={"items": {"__all__": {"source_ids"}}})

    @app.get("/api/panorama/schema")
    def panorama_schema_endpoint() -> dict[str, Any]:
        # Perguntas do aprofundamento (estáticas, verificadas na carga). Nada da sessão.
        return panorama_schema(rt.kb)

    @app.post("/api/session/start", response_model=TurnResponse, dependencies=[Depends(session_limit)])
    def session_start() -> TurnResponse:
        try:
            return rt.orchestrator.start()
        except Exception as exc:  # falha segura: canais oficiais sempre
            logger.error("falha_inicio tipo=%s", type(exc).__name__)
            return rt.orchestrator.fallback_response()

    @app.post("/api/session/turn", response_model=TurnResponse, dependencies=[Depends(session_limit)])
    def session_turn(body: TurnRequest, request: Request) -> TurnResponse:
        if body.input.type == "free_text" and not limiter.allow(_client_id(request), "texto_livre", 10):
            raise HTTPException(status_code=429, detail="muitas_requisicoes")
        try:
            return rt.orchestrator.turn(body.state_token, body.input)
        except Exception as exc:
            logger.error("falha_turno tipo=%s", type(exc).__name__)
            return rt.orchestrator.fallback_response(body.state_token)

    # -------------------------------------------------------------- modo demonstrativo

    demo_deps = [Depends(require_demo), Depends(limit("demo", 120))]

    @app.get("/api/demo/cases", dependencies=demo_deps)
    def demo_cases() -> dict[str, Any]:
        return {"cases": demo.list_cases(), "demo_only": True}

    @app.post("/api/demo/assess", dependencies=demo_deps)
    def demo_assess(body: AssessRequest) -> dict[str, Any]:
        if body.case_id:
            result = demo.assess_case(body.case_id)
            if result is None:
                raise HTTPException(status_code=404, detail="caso_inexistente")
            return result
        if body.facts is None:
            raise HTTPException(status_code=422, detail="informe_case_id_ou_facts")
        try:
            return demo.assess(dict(body.facts))
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc

    @app.post("/api/demo/extract", dependencies=[*demo_deps, Depends(limit("demo_llm", 15))])
    def demo_extract(body: ExtractRequest) -> dict[str, Any]:
        return demo.extract(body.text)

    @app.get("/api/demo/trajectories", dependencies=demo_deps)
    def demo_trajectories() -> dict[str, Any]:
        return {"trajectories": demo.list_trajectories(), "demo_only": True}

    @app.get("/api/demo/trajectories/{trajectory_id}", dependencies=demo_deps)
    def demo_trajectory(trajectory_id: str) -> dict[str, Any]:
        result = demo.run_trajectory(trajectory_id)
        if result is None:
            raise HTTPException(status_code=404, detail="trajetoria_inexistente")
        return result

    @app.get("/api/demo/knowledge", dependencies=demo_deps)
    def demo_knowledge() -> dict[str, Any]:
        return demo.knowledge_summary()

    # -------------------------------------------------------------- RODA (fase 2 da rede de apoio, laboratório)

    roda_deps = [*demo_deps, Depends(limit("roda", 60))]
    roda_status = {
        "participante_desconhecida": 401,
        "convite_invalido": 403,
        "servico_nao_habilitado": 403,
        "roda_cheia": 409,
        "limite_de_convites": 429,
        "mensagem_inexistente": 404,
    }

    def roda_call(fn, *args):
        try:
            return fn(*args)
        except RodaError as exc:
            raise HTTPException(status_code=roda_status.get(str(exc), 400), detail=str(exc)) from exc

    @app.get("/api/demo/roda", dependencies=roda_deps)
    def roda_view() -> dict[str, Any]:
        return roda.view()

    @app.post("/api/demo/roda/convite", dependencies=roda_deps)
    def roda_invite(body: RodaInviteRequest) -> dict[str, Any]:
        return roda_call(roda.issue_invite, body.service_id)

    @app.post("/api/demo/roda/entrar", dependencies=roda_deps)
    def roda_join(body: RodaJoinRequest) -> dict[str, Any]:
        return roda_call(roda.join, body.code)

    @app.post("/api/demo/roda/mensagem", dependencies=roda_deps)
    def roda_post(body: RodaPostRequest) -> dict[str, Any]:
        return roda_call(roda.post, body.token, body.text)

    @app.post("/api/demo/roda/sair", dependencies=roda_deps)
    def roda_leave(body: RodaTokenRequest) -> dict[str, Any]:
        return roda_call(roda.leave, body.token)

    @app.post("/api/demo/roda/mediadora", dependencies=roda_deps)
    def roda_mediator(body: RodaMediatorRequest) -> dict[str, Any]:
        roda.set_mediator(body.online)
        return roda.view()

    @app.post("/api/demo/roda/moderar", dependencies=roda_deps)
    def roda_moderate(body: RodaModerateRequest) -> dict[str, Any]:
        roda_call(roda.moderate, body.message_id, body.approve)
        return roda.view()

    @app.post("/api/demo/roda/simular", dependencies=roda_deps)
    def roda_simulate() -> dict[str, Any]:
        return roda_call(roda.simulate)

    @app.post("/api/demo/roda/reiniciar", dependencies=roda_deps)
    def roda_reset() -> dict[str, Any]:
        roda.reset()
        return roda.view()

    @app.get("/api/manager/scenarios", dependencies=demo_deps)
    def manager_scenarios() -> dict[str, Any]:
        return demo.list_scenarios()

    @app.post("/api/manager/simulate", dependencies=[*demo_deps, Depends(limit("simulacao", 10))])
    def manager_simulate(body: SimulateRequest) -> dict[str, Any]:
        try:
            return {"results": demo.simulate(body.scenario_ids, body.replications), "demo_only": True}
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc

    @app.get("/api/lab/report", dependencies=demo_deps)
    def lab_report() -> dict[str, Any]:
        report = demo.lab_report()
        if report is None:
            raise HTTPException(status_code=404, detail="relatorio_ainda_nao_gerado")
        return report

    return app
