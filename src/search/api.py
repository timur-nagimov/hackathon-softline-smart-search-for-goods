"""Offline HTTP integration for a single immutable catalogue snapshot."""

import hashlib
import html
import json
import os
from contextlib import asynccontextmanager
from copy import deepcopy
from datetime import datetime
from pathlib import Path
from typing import Annotated, Literal
from urllib.parse import parse_qs, urlsplit

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse, HTMLResponse

from search import project_path
from search.badges import load_badges
from search.build import load_products
from search.feed import parse_feed
from search.models import Product
from search.recommend import recommend

QueryText = Annotated[str, Query(max_length=1000, pattern=r"^[^\x00-\x08\x0b\x0c\x0e-\x1f]*$")]


def _site_response(query: str, root: Path) -> dict:
    """Read the latest exact-query capture; never acquire evidence at runtime."""
    result = {"query": query, "understanding": {}, "results": [], "recommendations": []}
    baseline = {
        "status": "unavailable_missing",
        "reason": "Нет сохранённого снимка для этого запроса",
        "source": None,
        "date": None,
        "original_status": None,
    }
    result["baseline"] = baseline
    digest = hashlib.sha256(query.encode()).hexdigest()
    paths = sorted(root.glob(f"????-??-??/{digest}.json"), reverse=True)
    if not paths:
        return result
    try:
        record = json.loads(paths[0].read_text(encoding="utf-8"))
        if not isinstance(record, dict) or record.get("query") != query:
            raise ValueError("query mismatch")
        baseline.update(
            source=record.get("source_url"),
            date=record.get("fetched_at"),
            original_status=record.get("status"),
        )
        stamp = datetime.fromisoformat(record["fetched_at"].replace("Z", "+00:00"))
        source = urlsplit(record["source_url"])
        if (
            stamp.tzinfo is None
            or source.scheme != "https"
            or source.netloc != "store.softline.ru"
            or source.path != "/search/"
            or parse_qs(source.query, keep_blank_values=True).get("query") != [query]
        ):
            raise ValueError("invalid provenance")
        status = record.get("status")
        if status != "ok":
            baseline.update(
                status=status
                if isinstance(status, str) and status.startswith("unavailable_")
                else "unavailable_invalid",
                reason=record.get("reason") or "Сохранённая выдача сайта недоступна",
            )
            return result
        rows = record["results"]
        if not isinstance(rows, list) or any(
            not isinstance(row, dict)
            or not isinstance(row.get("name"), str)
            or not isinstance(row.get("url"), str)
            for row in rows
        ):
            raise ValueError("invalid result rows")
        # Preserve observations, including unmapped identities. No SKU/price invention.
        result["results"] = [
            {
                "product_key": row.get("product_key"),
                "name": row["name"],
                "url": row["url"],
                "section": "Выдача сайта",
                "explanation": "Сохранённое наблюдение выдачи сайта",
            }
            for row in rows
        ]
        baseline.update(status="available", reason="Сохранённая выдача сайта")
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        baseline.update(
            status="unavailable_invalid", reason="Повреждённый снимок или нет даты/источника"
        )
    return result


def create_app(
    *,
    products: list[Product] | None = None,
    index_dir: str | Path | None = None,
    knowledge_dir: str | Path = "knowledge",
    baseline_dir: str | Path | None = None,
    web_root: str | Path = "web",
) -> FastAPI:
    """Load once; explicit broken index choices fail instead of silently falling back."""
    knowledge = project_path(knowledge_dir)
    web = project_path(web_root).resolve()
    baseline = project_path(baseline_dir or os.environ.get("SEARCH_BASELINE_DIR", "data/baseline"))

    @asynccontextmanager
    async def lifespan(app):
        from search.rank import search
        from search.suggest import suggest

        chosen = index_dir if index_dir is not None else os.environ.get("SEARCH_INDEX_DIR")
        default = project_path("data/index")
        if products is not None:
            snapshot = deepcopy(products)
            index = None
            label, fixture = "Переданный снимок каталога", False
        elif chosen is not None or (default / "products.json").exists():
            path = project_path(chosen) if chosen is not None else default
            snapshot = load_products(path)
            index = path if path.is_dir() else path.parent
            # A JSON export is a supported snapshot; FTS is optional for in-memory rank.
            if not (index / "search.sqlite3").is_file():
                index = None
            label, fixture = f"Индекс: {path}", False
        else:
            snapshot = parse_feed(project_path("tests/fixtures/feed_sample.xml"))
            index = None
            label, fixture = "Демонстрационная выборка фида (не полный каталог)", True
        app.state.products = snapshot
        app.state.catalog = {"label": label, "fixture": fixture, "count": len(snapshot)}
        app.state.by_key = {p.product_key: p for p in snapshot}
        app.state.search = search
        app.state.suggest = suggest
        app.state.index = index
        suggest("а", snapshot, knowledge_dir=knowledge)
        yield

    app = FastAPI(title="Умный поиск Softline", lifespan=lifespan)

    def asset_path(name: str) -> Path:
        target = (web / name).resolve()
        if not target.is_relative_to(web) or not target.is_file():
            raise HTTPException(404)
        return target

    @app.get("/", response_class=HTMLResponse)
    def landing():
        page = asset_path("index.html").read_text(encoding="utf-8")
        label = html.escape(app.state.catalog["label"])
        return page.replace("<main>", f'<main><p role="note" class="catalog-note">{label}</p>', 1)

    def asset(name: str):
        return FileResponse(asset_path(name))

    @app.get("/app.js")
    def javascript():
        return asset("app.js")

    @app.get("/style.css")
    def stylesheet():
        return asset("style.css")

    @app.get("/search")
    def search_endpoint(q: QueryText = "", mode: Literal["smart", "site"] = "smart"):
        if mode == "site":
            return _site_response(q, baseline)
        response = app.state.search(
            q, app.state.products, index_dir=app.state.index, knowledge_dir=knowledge
        )
        matched = [card["product_key"] for card in response["results"] if card.get("relevant")]
        if not response.get("recommendations"):
            response["recommendations"] = recommend(q, app.state.products, matched, knowledge)
        for card in response["results"]:
            product = app.state.by_key.get(card["product_key"])
            variant = (
                next((v for v in product.variants if v.sku == card.get("selected_sku")), None)
                if product
                else None
            )
            if variant is not None and not card.get("badges"):
                card["badges"] = load_badges(product, variant, knowledge_dir=knowledge)
        response["catalog"] = app.state.catalog
        return response

    @app.get("/suggest")
    def suggest_endpoint(q: QueryText = ""):
        return app.state.suggest(q, app.state.products, knowledge_dir=knowledge)

    return app


app = create_app()
