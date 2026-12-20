"""HTTP surface for the support workflow, plus local-only demo helpers."""

from __future__ import annotations

import re
import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, Header, HTTPException, Request
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select

from app.api.auth import InvalidToken, issue_token, verify_token
from app.devtools.knowledge_admin import (
    DocumentNotFound, InvalidDocument, JobAlreadyRunning,
)
from app.devtools.presets import PRESETS, PresetUnavailable, apply_preset, is_available
from app.domain.models.customer import Customer
from app.tools.base import CallerContext
from app.workflow.support import InboundMessage, InvalidSupportMessage

router = APIRouter()
dev_router = APIRouter()

_CORRELATION = re.compile(r"[A-Za-z0-9_\-]{1,64}\Z")
DEMO_PAGE = Path(__file__).with_name("demo.html")
KNOWLEDGE_PAGE = Path(__file__).with_name("knowledge.html")


class MessageBody(BaseModel):
    model_config = ConfigDict(extra="forbid")

    conversation_id: str = Field(min_length=1, max_length=64)
    message_id: str = Field(min_length=1, max_length=64)
    text: str = Field(default="", max_length=10000)
    confirmation_token: str | None = Field(default=None, max_length=200)


def get_caller(
    request: Request,
    authorization: str | None = Header(default=None),
    x_correlation_id: str | None = Header(default=None),
) -> CallerContext:
    secret = request.app.state.settings.auth_secret
    if not secret:
        raise HTTPException(status_code=503, detail="Authentication is not configured.")
    scheme, _, token = (authorization or "").partition(" ")
    if scheme.lower() != "bearer" or not token:
        raise HTTPException(status_code=401, detail="Missing bearer token.", headers={"WWW-Authenticate": "Bearer"})
    try:
        customer_id = verify_token(token.strip(), secret)
    except InvalidToken:
        raise HTTPException(status_code=401, detail="Invalid or expired token.", headers={"WWW-Authenticate": "Bearer"}) from None
    correlation = x_correlation_id if x_correlation_id and _CORRELATION.fullmatch(x_correlation_id) else uuid.uuid4().hex
    return CallerContext(customer_id=customer_id, correlation_id=correlation)


@router.post("/v1/support/messages")
async def post_message(
    body: MessageBody, request: Request, caller: CallerContext = Depends(get_caller)
):
    workflow = getattr(request.app.state, "support_workflow", None)
    if workflow is None:
        raise HTTPException(status_code=503, detail="Support workflow is unavailable.")
    try:
        reply = await workflow.handle(
            InboundMessage(
                conversation_id=body.conversation_id,
                message_id=body.message_id,
                caller=caller,
                text=body.text,
                confirmation_token=body.confirmation_token,
            )
        )
    except InvalidSupportMessage as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from None
    return reply.to_dict()


class DevTokenBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    email: str = Field(min_length=3, max_length=255)


@dev_router.post("/v1/dev/token")
def dev_token(body: DevTokenBody, request: Request):
    """LOCAL ONLY: mint a token for an existing customer (no password)."""

    settings = request.app.state.settings
    if not settings.auth_secret:
        raise HTTPException(status_code=503, detail="Authentication is not configured.")
    with request.app.state.session_factory() as session:
        customer = session.execute(
            select(Customer).where(Customer.email == body.email)
        ).scalar_one_or_none()
    if customer is None:
        raise HTTPException(status_code=404, detail="Unknown customer.")
    return {
        "token": issue_token(customer.id, settings.auth_secret, settings.auth_token_ttl_seconds),
        "customer_id": customer.id,
        "name": customer.name,
    }


@dev_router.get("/demo", response_class=HTMLResponse)
def demo_page():
    return HTMLResponse(DEMO_PAGE.read_text(encoding="utf-8"))


def _model_state(request: Request) -> dict:
    settings = request.app.state.settings
    return {
        "active_preset": getattr(request.app.state, "active_preset", None),
        "provider": getattr(request.app.state, "active_provider", settings.llm_provider),
        "model": getattr(request.app.state, "active_model", settings.llm_model),
        "presets": [
            {"name": p.name, "description": p.description, "available": is_available(settings, p)}
            for p in PRESETS.values()
        ],
    }


@dev_router.get("/v1/dev/model")
def get_model(request: Request):
    """LOCAL ONLY: show the active model and the selectable presets."""

    return _model_state(request)


class ModelBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    preset: str = Field(min_length=1, max_length=40)


@dev_router.post("/v1/dev/model")
def set_model(body: ModelBody, request: Request):
    """LOCAL ONLY: rebuild the assistant with another provider/model preset."""

    state = request.app.state
    try:
        runtime = apply_preset(state.settings, body.preset)
    except KeyError:
        raise HTTPException(status_code=404, detail="Unknown preset.") from None
    except PresetUnavailable as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from None
    builder = getattr(state, "workflow_builder", None)
    if builder is None:
        raise HTTPException(status_code=503, detail="Model switching is unavailable.")
    state.support_workflow = builder(runtime)
    state.active_preset = body.preset
    state.active_provider = runtime.llm_provider
    state.active_model = runtime.llm_model
    return _model_state(request)


# ---- local-only knowledge management (upload, replace, index with progress) ----

@dev_router.get("/knowledge", response_class=HTMLResponse)
def knowledge_page():
    return HTMLResponse(KNOWLEDGE_PAGE.read_text(encoding="utf-8"))


def _knowledge(request: Request):
    admin = getattr(request.app.state, "knowledge_admin", None)
    jobs = getattr(request.app.state, "index_jobs", None)
    if admin is None or jobs is None:
        raise HTTPException(status_code=503, detail="Knowledge management is unavailable.")
    return admin, jobs


class DocumentBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    filename: str = Field(min_length=1, max_length=120)
    content: str = Field(max_length=2_000_000)


@dev_router.get("/v1/dev/knowledge")
def list_knowledge(request: Request):
    admin, jobs = _knowledge(request)
    return {"documents": admin.list(), **jobs.snapshot()}


@dev_router.put("/v1/dev/knowledge/documents")
def put_document(body: DocumentBody, request: Request):
    """Create or replace one ``.md``/``.txt`` document. Does not index."""

    admin, jobs = _knowledge(request)
    try:
        outcome = admin.save(body.filename, body.content)
    except InvalidDocument as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from None
    jobs.mark_dirty()
    return {"name": body.filename, "outcome": outcome}


@dev_router.delete("/v1/dev/knowledge/documents/{name}")
def delete_document(name: str, request: Request):
    admin, jobs = _knowledge(request)
    try:
        admin.delete(name)
    except InvalidDocument as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from None
    except DocumentNotFound:
        raise HTTPException(status_code=404, detail="Unknown document.") from None
    jobs.mark_dirty()
    return {"name": name, "deleted": True}


@dev_router.post("/v1/dev/knowledge/index", status_code=202)
def start_indexing(request: Request):
    _, jobs = _knowledge(request)
    try:
        return jobs.start()
    except JobAlreadyRunning as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from None
