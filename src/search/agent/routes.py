"""Composable agent demo routes; the host owns catalogue loading and configuration."""

import os
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, Request
from fastapi.responses import FileResponse
from pydantic import BaseModel, ConfigDict, Field, StrictInt, StrictStr

from search import project_path
from search.agent import llm, loop, parse
from search.agent.business_routes import build_business_router
from search.agent.contracts import LLMError
from search.agent.profiles import load_profiles
from search.agent.telemetry import AgentTelemetry

QueryText = Annotated[str, Query(max_length=1000, pattern=r"^[^\x00-\x08\x0b\x0c\x0e-\x1f]*$")]


class Clarification(BaseModel):
    model_config = ConfigDict(extra="forbid")

    q: str = Field(default="", max_length=1000, pattern=r"^[^\x00-\x08\x0b\x0c\x0e-\x1f]*$")
    profile: str | None = Field(default=None, max_length=1000)
    answers: dict[str, StrictStr | StrictInt] | None = None


def build_agent_router(*, knowledge_dir: str | Path = "knowledge") -> APIRouter:
    """Include once after the host lifespan initializes state.products and state.index.

    Pass the host's knowledge_dir when it is customized. Provider initialization,
    vocabulary preparation and telemetry are per application, before serving requests.
    Business reports read only SEARCH_BUSINESS_EVENTS; searches do not fabricate logs.
    """
    knowledge = project_path(knowledge_dir)
    web = project_path("web/agent").resolve()

    @asynccontextmanager
    async def lifespan(app):
        parse.prepare_catalogue(app.state.products)
        app.state.agent_telemetry = AgentTelemetry()
        app.state.agent_provider_error = False
        try:
            app.state.agent_provider = llm.get_provider()
        except LLMError:
            # Bad optional configuration must preserve the offline search entry point.
            app.state.agent_provider = None
            app.state.agent_provider_error = True
        yield

    router = APIRouter(prefix="/agent", lifespan=lifespan)

    def asset(name: str) -> FileResponse:
        target = (web / name).resolve()
        if not target.is_relative_to(web) or not target.is_file():
            raise HTTPException(404)
        return FileResponse(target)

    @router.get("")
    def landing():
        return asset("index.html")

    @router.get("/assets/{name:path}")
    def assets(name: str):
        return asset(name)

    @router.get("/profiles")
    def profiles():
        return load_profiles()

    @router.get("/stats")
    def stats(request: Request):
        return request.app.state.agent_telemetry.snapshot()

    def run(request: Request, q: str, profile: str | None, answers: dict | None):
        state = request.app.state
        try:
            result = loop.agent_search(
                q,
                state.products,
                index_dir=state.index,
                knowledge_dir=knowledge,
                provider=state.agent_provider,
                profile=profile,
                answers=answers,
            )
        except ValueError as error:
            raise HTTPException(422, str(error)) from error
        provider = state.agent_provider
        mode = "правила / offline"
        if isinstance(provider, llm.ReplayProvider):
            mode = "record + provider" if provider.record else "replay / кэш"
            if provider.inner is not None and not provider.record:
                mode = "replay / кэш + provider при промахе"
        elif provider is not None:
            mode = f"provider: {provider.name}"
        result.trace.notes.append(f"Режим провайдера: {mode}.")
        result.trace.notes.append(
            "Стоимость в trace.cost_rub — инкрементальная стоимость вызовов по настроенному "
            "тарифу, не фактический счёт. Кэш/replay = 0 ₽ даже с токенами; "
            "это не означает бесплатный live inference."
        )
        if state.agent_provider_error:
            result.trace.notes.append("Настройка LLM недоступна: использован разбор правилами.")
        payload = result.to_dict()
        state.agent_telemetry.observe(payload["trace"])
        return payload

    @router.get("/search")
    def search(request: Request, q: QueryText = "", profile: QueryText | None = None):
        # Ordinary search is immediate; only the explicit task flow asks questions.
        return run(request, q, profile, {})

    @router.post("/clarify")
    def clarify(request: Request, body: Clarification):
        return run(request, body.q, body.profile, body.answers)

    # This factory has its own full prefix; including under /agent would double it.
    outer = APIRouter()
    outer.include_router(router)
    outer.include_router(
        build_business_router(
            events_path=os.environ.get("SEARCH_BUSINESS_EVENTS") or None,
            knowledge_dir=knowledge,
        )
    )
    return outer
