"""FastAPI entry point: authentication, roles, tenant scope, routes and OpenAPI metadata."""

import hmac
import logging
from contextlib import asynccontextmanager
from dataclasses import asdict
from pathlib import Path
from typing import Annotated
from uuid import uuid4

from fastapi import Depends, FastAPI, Header, Query, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.security import APIKeyHeader
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest
from sqlalchemy.exc import SQLAlchemyError

from .config import Settings
from .contracts import (
    CONTRACT_VERSION,
    QUESTIONNAIRE_VERSION,
    AssessmentIn,
    AssessmentSummary,
    AssessmentView,
    DomainError,
    DomainView,
    ErrorResponse,
    Principal,
    QuestionnaireView,
)
from .db import create_engine_for, initialize_schema
from .domains import DOMAINS
from .model import GATE_THRESHOLD, LEVEL_ANCHORS, TARGET_LEVEL
from .repository import AssessmentRepository, MemoryRepository
from .scoring import SCORING_VERSION
from .service import create_assessment, export_plan, sample_payloads, to_view
from .store import SqlRepository
from .telemetry import configure_tracing

logger = logging.getLogger("p49")
api_key = APIKeyHeader(name="X-API-Key", auto_error=False)
APP_ROOT = Path(__file__).resolve().parent
VERSION = "1.0.0"
# Allowlist for Code Explained. Nothing outside this map is readable through the API.
CODE_MODULES: dict[str, str] = {
    "model": "model.py",
    "scoring": "scoring.py",
    "gaps": "gaps.py",
    "plan": "plan.py",
    "evaluate": "evaluate.py",
    "service": "service.py",
    "governance": "domains/governance.py",
    "security": "domains/security.py",
    "data": "domains/data.py",
    "operations": "domains/operations.py",
    "people": "domains/people.py",
    "repository": "repository.py",
    "store": "store.py",
    "contracts": "contracts.py",
    "api": "main.py",
}
OptionalIdempotencyKey = Annotated[
    str | None,
    Header(alias="Idempotency-Key", min_length=1, max_length=128, pattern=r"^[\w.-]+$",
           description="Client-chosen key. Retrying a write with the same key never creates a second assessment."),
]
RESPONSES = {code: {"model": ErrorResponse} for code in (400, 401, 403, 404, 409, 422, 503, 504)}


async def authenticate(request: Request, key: Annotated[str | None, Depends(api_key)]) -> Principal:
    if key:
        for configured, principal in request.app.state.settings.auth_keys.items():
            if hmac.compare_digest(key, configured):
                return principal
    raise DomainError(401, "AUTHENTICATION_REQUIRED", "Provide a valid X-API-Key")


Identity = Annotated[Principal, Depends(authenticate)]


def require_assessor(principal: Principal) -> None:
    if principal.role != "assessor":
        raise DomainError(403, "ROLE_REQUIRED", "This action requires the assessor role")


def create_app(settings: Settings | None = None, repository: AssessmentRepository | None = None) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        configured = settings or Settings.from_env()
        app.state.settings = configured
        engine = None
        if repository is None:
            engine = create_engine_for(configured.database_url)
            app.state.repo = SqlRepository(engine)
            await initialize_schema(engine)
        tracing = configure_tracing()
        try:
            yield
        finally:
            if engine is not None:
                await engine.dispose()
            if tracing:
                tracing.shutdown()

    app = FastAPI(
        title="P49 | Enterprise Adoption Playbook",
        version=VERSION,
        description=(
            "Assess AI adoption readiness across governance, security, data, operations and people. Answers are "
            "scored by a deterministic, documented engine. Gaps are generated from the playbook, and the adoption plan "
            "can be exported as Markdown or JSON. Every request requires X-API-Key, and the tenant comes from the "
            "credential, never from the request. Sample data is illustrative and is not customer data."
        ),
        lifespan=lifespan,
        responses=RESPONSES,
        openapi_tags=[
            {"name": "Assessments", "description": "Create, read and list readiness assessments for one tenant."},
            {"name": "Plan", "description": "Export the adoption plan that an assessment produced."},
            {"name": "Questionnaire", "description": "Versioned questions, weights and scoring rules."},
            {"name": "Samples", "description": "Labelled illustrative assessments for demonstration."},
            {"name": "Operations", "description": "Health, readiness and metrics."},
            {"name": "Learning", "description": "Allowlisted source for Code Explained."},
            {"name": "Session", "description": "Identity and configuration of the caller."},
        ],
        swagger_ui_parameters={"persistAuthorization": False},
    )
    if repository is not None:
        app.state.repo = repository
    elif not hasattr(app.state, "repo"):
        app.state.repo = MemoryRepository()

    @app.middleware("http")
    async def correlation(request: Request, call_next):
        request.state.request_id = str(uuid4())
        response = await call_next(request)
        response.headers["X-Request-ID"] = request.state.request_id
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Cache-Control"] = "no-store"
        return response

    def error_response(request: Request, status: int, code: str, message: str):
        return JSONResponse(
            status_code=status,
            content={
                "error": {"code": code, "message": message},
                "request_id": getattr(request.state, "request_id", str(uuid4())),
            },
        )

    @app.exception_handler(DomainError)
    async def domain_error(request: Request, exc: DomainError):
        logger.warning("request_rejected code=%s request_id=%s", exc.code, request.state.request_id)
        return error_response(request, exc.status, exc.code, exc.message)

    @app.exception_handler(RequestValidationError)
    async def validation_error(request: Request, exc: RequestValidationError):
        # Never echo request values: they can contain personal data.
        fields = ", ".join(".".join(map(str, error["loc"])) for error in exc.errors())
        logger.warning("validation_rejected request_id=%s", request.state.request_id)
        return error_response(request, 422, "VALIDATION_FAILED", f"Invalid fields: {fields}")

    @app.exception_handler(Exception)
    async def internal_error(request: Request, exc: Exception):
        logger.error("request_failed type=%s request_id=%s", type(exc).__name__, request.state.request_id)
        return error_response(request, 500, "INTERNAL_FAILURE", "See server logs using request_id")

    @app.get("/health/live", tags=["Operations"], summary="Process liveness")
    async def live() -> dict[str, str]:
        return {"status": "alive", "version": VERSION, "contract": CONTRACT_VERSION}

    @app.get("/health/ready", tags=["Operations"], summary="Database readiness")
    async def ready(request: Request) -> dict[str, str]:
        try:
            await request.app.state.repo.ping()
        except (SQLAlchemyError, OSError, TimeoutError) as exc:
            logger.error("readiness_failed type=%s", type(exc).__name__)
            raise DomainError(503, "DATABASE_UNAVAILABLE", "Database is not ready") from exc
        return {"status": "ready"}

    @app.get("/metrics", tags=["Operations"], summary="Prometheus metrics", response_class=Response)
    async def metrics() -> Response:
        return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)

    @app.get("/api/v1/session", tags=["Session"], summary="Authenticated identity and role")
    async def session(principal: Identity) -> dict:
        return {**principal.model_dump(), "questionnaire_version": QUESTIONNAIRE_VERSION,
                "scoring_version": SCORING_VERSION, "contract": CONTRACT_VERSION}

    @app.get("/api/v1/questionnaire", tags=["Questionnaire"], summary="Questions, weights and scoring rules",
             response_model=QuestionnaireView,
             description="Returns every domain and question with its weight, gate flag, evidence and playbook action.")
    async def questionnaire(_: Identity) -> QuestionnaireView:
        return QuestionnaireView(
            questionnaire_version=QUESTIONNAIRE_VERSION,
            scoring_version=SCORING_VERSION,
            level_anchors=LEVEL_ANCHORS,
            target_level=TARGET_LEVEL,
            gate_threshold=GATE_THRESHOLD,
            domains=[
                DomainView(key=d.key, title=d.title, weight=d.weight, owner=d.owner, purpose=d.purpose,
                           questions=[asdict(q) for q in d.questions])
                for d in DOMAINS
            ],
        )

    @app.post("/api/v1/assessments", tags=["Assessments"], status_code=201, response_model=AssessmentView,
              summary="Score an assessment and store it",
              description=("Scores every answer, generates gaps and the adoption plan, and stores the result. "
                           "Send an Idempotency-Key: a retry with the same key and payload returns the stored result "
                           "with outcome 'replayed' and status 200. A 504 UNKNOWN_OUTCOME response means retry with "
                           "the same key."),
              responses={200: {"model": AssessmentView, "description": "Replayed: same key and payload"}})
    async def create(request: Request, response: Response, body: AssessmentIn, principal: Identity,
                     idempotency_key: OptionalIdempotencyKey = None) -> AssessmentView:
        require_assessor(principal)
        record, outcome = await create_assessment(request.app.state.repo, request.app.state.settings, principal,
                                                  body, idempotency_key, request.state.request_id)
        if outcome == "replayed":
            response.status_code = 200
        return to_view(record, outcome)

    @app.post("/api/v1/assessments/samples", tags=["Samples"], status_code=201,
              response_model=list[AssessmentView], summary="Load the illustrative sample assessments",
              description="Loads fixtures/sample_assessments.json. Labelled illustrative. Repeat calls replay.")
    async def load_samples(request: Request, principal: Identity) -> list[AssessmentView]:
        require_assessor(principal)
        views = []
        for index, payload in enumerate(sample_payloads(request.app.state.settings)):
            record, outcome = await create_assessment(request.app.state.repo, request.app.state.settings, principal,
                                                      payload, f"illustrative-sample-{index + 1}-v1",
                                                      request.state.request_id)
            views.append(to_view(record, outcome))
        return views

    @app.get("/api/v1/assessments", tags=["Assessments"], summary="List this tenant's assessments",
             response_model=list[AssessmentSummary])
    async def list_assessments(request: Request, principal: Identity,
                               limit: Annotated[int, Query(ge=1, le=100)] = 25) -> list[AssessmentSummary]:
        rows = await request.app.state.repo.list_for_tenant(principal.tenant_id, limit)
        return [
            AssessmentSummary(id=r.id, name=r.name, overall_score=r.result["scorecard"]["overall_score"],
                              band=r.result["scorecard"]["band"], readiness=r.result["scorecard"]["readiness"],
                              created_at=r.created_at)
            for r in rows
        ]

    async def _owned(request: Request, principal: Principal, assessment_id: str):
        record = await request.app.state.repo.get(principal.tenant_id, assessment_id)
        if record is None:
            # 404 for both missing and other-tenant ids, so ids cannot be probed across tenants.
            raise DomainError(404, "NOT_FOUND", "No assessment with this id in your tenant")
        return record

    @app.get("/api/v1/assessments/{assessment_id}", tags=["Assessments"], summary="Read one assessment",
             response_model=AssessmentView)
    async def get_assessment(request: Request, assessment_id: str, principal: Identity) -> AssessmentView:
        record = await _owned(request, principal, assessment_id)
        return to_view(record, "created")

    @app.get("/api/v1/assessments/{assessment_id}/plan/export", tags=["Plan"], summary="Export the adoption plan",
             description="Returns the plan as an attachment. format=markdown or format=json.")
    async def export(request: Request, assessment_id: str, principal: Identity,
                     format: Annotated[str, Query(pattern=r"^(markdown|json)$")] = "markdown") -> Response:
        record = await _owned(request, principal, assessment_id)
        media_type, filename, body = export_plan(record, "json" if format == "json" else "markdown")
        return Response(body, media_type=media_type,
                        headers={"Content-Disposition": f'attachment; filename="{filename}"'})

    @app.get("/api/v1/learning/source", tags=["Learning"], summary="Source of one allowlisted module")
    async def learning_source(module: Annotated[str, Query(min_length=1, max_length=32)], _: Identity) -> dict:
        relative = CODE_MODULES.get(module)
        if relative is None:
            raise DomainError(404, "MODULE_NOT_ALLOWED", "Only allowlisted modules can be read")
        return {"module": module, "path": f"backend/app/{relative}",
                "source": (APP_ROOT / relative).read_text(encoding="utf-8")}

    return app


# Uvicorn imports this. Settings are read from the environment in the lifespan, not at import time.
app = create_app()
