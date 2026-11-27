"""Composable HTTP views over the offline business report; paths are app configuration."""

import json
from html import escape
from pathlib import Path

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, JSONResponse
from yaml import YAMLError

from search import project_path
from search.agent.business import build_report, render_html

_GUIDANCE = (
    "Record local schema-v1 JSONL with search.events.build_event and "
    "search.events.append_event, then configure events_path in build_business_router. "
    "Use context.source='observed_demo' for manual demo observations; label synthetic "
    "records 'fixture' or 'mock'. These observations are not measured customer demand."
)


def build_business_router(
    *, events_path: str | Path | None = None, knowledge_dir: str | Path = "knowledge"
) -> APIRouter:
    """Read the configured log and request.app.state.products afresh on every GET.

    Relative paths use search.project_path. No request parameter selects a file.
    The host application owns catalogue initialization and router registration.
    """
    events = project_path(events_path) if events_path is not None else None
    knowledge = project_path(knowledge_dir)
    router = APIRouter(prefix="/agent/business", tags=["business agents"])

    def unavailable(reason):
        return {"status": "unavailable", "reason": reason, "guidance": _GUIDANCE}, 503

    def report_for(request):
        if events is None:
            return unavailable("No events log configured.")
        products = getattr(request.app.state, "products", None)
        if products is None:
            return unavailable(
                "Application catalogue is unavailable; initialize app.state.products."
            )
        try:
            if not events.is_file():
                return unavailable("Configured events log is missing or is not a regular file.")
            report = build_report(events, products, knowledge_dir=knowledge)
        except (OSError, ValueError, TypeError, YAMLError) as exc:
            # Do not expose local paths, raw log data or parser exception text.
            return unavailable(
                f"Cannot build report from configured inputs ({type(exc).__name__})."
            )
        try:
            # Knowledge evidence is copied verbatim, so YAML can contribute values
            # such as unquoted dates. Both views need strict JSON, as JSONResponse does.
            json.dumps(report, ensure_ascii=False, allow_nan=False)
        except (TypeError, ValueError) as exc:
            return unavailable(
                f"Report from configured inputs is not valid JSON ({type(exc).__name__}); "
                "quote dates and other non-JSON values in knowledge YAML."
            )
        if report["status"] == "available":
            return report, 200
        report["guidance"] = _GUIDANCE
        diagnostics = report["diagnostics"]
        invalid = any(diagnostics[key] for key in (
            "malformed_lines", "duplicate_events", "conflicting_event_ids"
        ))
        return report, 422 if invalid else 503

    @router.get("/report", response_class=JSONResponse)
    def business_report(request: Request):
        report, status = report_for(request)
        return JSONResponse(report, status_code=status)

    @router.get("", response_class=HTMLResponse)
    def business_page(request: Request):
        report, status = report_for(request)
        if "analyst" in report:
            page = render_html(report)
            if "guidance" in report:
                page = page.replace("</body>", f"<p>{escape(report['guidance'])}</p></body>")
        else:
            page = (
                '<!doctype html><html lang="en"><head><meta charset="utf-8">'
                '<meta name="viewport" content="width=device-width,initial-scale=1">'
                '<title>Business agents unavailable</title></head><body>'
                '<h1>Business agents unavailable</h1>'
                f"<p>{escape(report['reason'])}</p><p>{escape(report['guidance'])}</p>"
                '</body></html>'
            )
        return HTMLResponse(page, status_code=status)

    return router
