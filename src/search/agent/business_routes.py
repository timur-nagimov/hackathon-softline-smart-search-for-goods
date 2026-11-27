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

_STYLE = (
    "body{margin:0;font-family:Arial,Helvetica,sans-serif;color:#182c3d;background:#f4f6f7;"
    "line-height:1.5}header{padding:1.1rem 1rem;background:#fff;border-bottom:1px solid #dbe2e7}"
    ".brand{color:#bb2039;font-weight:800;font-size:1.65rem;text-decoration:none}"
    "main{max-width:860px;margin:auto;padding:1.5rem 1rem 3rem}a{color:#126177}"
    "h1{font-size:clamp(1.8rem,5vw,2.6rem);line-height:1.15;margin:.6rem 0 1rem}"
    "section{background:#fff;border:1px solid #dbe2e7;border-radius:12px;padding:1.2rem;"
    "margin:1rem 0}h2{font-size:1.2rem;margin-top:0}pre,code{background:#f4f6f7;border-radius:6px}"
    "pre{padding:1rem;white-space:pre-wrap;overflow-wrap:anywhere}code{padding:.1rem .3rem}"
    "li{overflow-wrap:anywhere}"
)


def _unavailable_page(report, *, configured):
    if configured:
        why = (
            "<p>Отчёт сейчас построить нельзя: журнал событий настроен, но не читается "
            "или некорректен. Техническая причина:</p>"
            f"<pre>{escape(report['reason'])}\n{escape(report['guidance'])}</pre>"
        )
    else:
        why = (
            "<p>Отчёт строится только по журналу событий поиска, а он не подключён: "
            "переменная окружения <code>SEARCH_BUSINESS_EVENTS</code> не задана. "
            "Мы не подставляем выдуманные данные, поэтому вместо отчёта показана "
            "эта страница.</p>"
        )
    return (
        '<!doctype html><html lang="ru"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        f"<title>Агенты для бизнеса: нет данных</title><style>{_STYLE}</style></head><body>"
        '<header><a class="brand" href="/agent">Софтлайн · Агент</a></header><main>'
        "<h1>Агенты для бизнеса: пока нет данных</h1>"
        "<section><h2>Что делают бизнес-агенты</h2><ul>"
        "<li><b>Аналитик</b> — считает долю запросов без результата и спрос по категориям.</li>"
        "<li><b>Контент-менеджер</b> — находит неполные карточки и предлагает синонимы "
        "для поиска.</li>"
        "<li><b>Продакт-менеджер</b> — показывает, какие товары и аналоги ищут чаще всего.</li>"
        "<li><b>Интернет-магазин</b> — оценивает допродажи по журналу.</li></ul></section>"
        f"<section><h2>Почему страница пустая</h2>{why}</section>"
        "<section><h2>Как включить</h2>"
        "<p>Укажите путь к локальному журналу событий (JSONL) и перезапустите сервер:</p>"
        "<pre>SEARCH_BUSINESS_EVENTS=path/to/events.jsonl bash scripts/demo.sh</pre>"
        "<p>Журнал записывают функции <code>search.events.build_event</code> и "
        "<code>search.events.append_event</code>. Демонстрационные записи помечайте в "
        "<code>context.source</code> значением <code>observed_demo</code>, синтетические — "
        "<code>fixture</code> или <code>mock</code>. Это не данные реального спроса "
        "клиентов.</p></section>"
        '<p><a href="/agent">← Вернуться на страницу агента</a></p>'
        "</main></body></html>"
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
            page = _unavailable_page(report, configured=events is not None)
        return HTMLResponse(page, status_code=status)

    return router
