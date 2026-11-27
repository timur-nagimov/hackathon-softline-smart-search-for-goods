"""Offline HTTP integration for a single immutable catalogue snapshot."""

import hashlib
import html
import json
import logging
import os
import sqlite3
from contextlib import asynccontextmanager, closing
from copy import deepcopy
from pathlib import Path
from threading import Lock
from time import perf_counter
from typing import Annotated, Literal

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse, HTMLResponse

from search import project_path
from search.badges import load_badges, selected_feed_badges
from search.baseline import SiteIdentityResolver
from search.baseline_cache import validate_cached_record
from search.build import load_products
from search.catalogue_scope import catalogue_scope
from search.context import apply_context
from search.events import SOURCES, append_event, build_event
from search.feed import parse_feed
from search.models import Product
from search.recommend import recommend
from search.understand import is_excluded

QueryText = Annotated[str, Query(max_length=1000, pattern=r"^[^\x00-\x08\x0b\x0c\x0e-\x1f]*$")]

_RECENT_QUERY_LIMIT = 128
_LOGGER = logging.getLogger(__name__)


def _validate_fts_index(path: Path) -> None:
    """Probe the pinned retrieval schema once, without creating or repairing files."""
    try:
        if path.is_dir():
            raise IsADirectoryError("expected a SQLite file, found a directory")
        with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as db:
            db.execute(
                "SELECT product_key,name,vendor,aliases,category,description "
                "FROM products_fts LIMIT 1"
            ).fetchone()
            db.execute(
                "SELECT product_key,bm25(products_fts,0,10,5,3,2,1) "
                "FROM products_fts WHERE products_fts MATCH ? LIMIT 1",
                ('"startup"',),
            ).fetchone()
    except (OSError, sqlite3.Error) as error:
        raise ValueError(f"Invalid FTS index {path}: {error}") from error


def _site_response(query: str, root: Path, identities: SiteIdentityResolver) -> dict:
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
        target = paths[0]
        folder = root.resolve() / target.parent.name
        if not target.resolve().is_relative_to(folder):
            raise ValueError("Cached record must stay within its dated cache folder")
        record = json.loads(target.read_text(encoding="utf-8"))
        if isinstance(record, dict):
            baseline.update(
                source=record.get("source_url"),
                date=record.get("fetched_at"),
                original_status=record.get("status"),
            )
        validate_cached_record(record, query=query, day=target.parent.name, folder=folder)
        status = record.get("status")
        if status != "ok":
            baseline.update(
                status=status,
                reason=record.get("reason") or "Сохранённая выдача сайта недоступна",
            )
            return result
        # Preserve observations, including unmapped identities. No SKU/price invention.
        result["results"] = [
            {
                "product_key": identities.resolve(row["name"], row["url"]),
                "name": row["name"],
                "url": row["url"],
                "section": "Выдача сайта",
                "explanation": "Сохранённое наблюдение выдачи сайта",
            }
            for row in record["results"]
        ]
        baseline.update(status="available", reason="Сохранённая выдача сайта")
    except (OSError, UnicodeError, ValueError, RuntimeError) as error:
        baseline.update(
            status="unavailable_provenance", reason=f"Недостоверный снимок: {error}"
        )
    return result


def create_app(
    *,
    products: list[Product] | None = None,
    index_dir: str | Path | None = None,
    knowledge_dir: str | Path = "knowledge",
    baseline_dir: str | Path | None = None,
    web_root: str | Path = "web",
    event_log: str | Path | None = None,
    event_source: str = "observed_demo",
    context_profiles_path: str | Path = "data/demo_context_profiles.json",
) -> FastAPI:
    """Load once; explicit broken index choices fail instead of silently falling back."""
    knowledge = project_path(knowledge_dir)
    web = project_path(web_root).resolve()
    baseline = project_path(baseline_dir or os.environ.get("SEARCH_BASELINE_DIR", "data/baseline"))
    profiles_path = project_path(context_profiles_path)
    event_setting = event_log if event_log is not None else os.environ.get("SEARCH_EVENT_LOG")
    event_target = project_path(event_setting) if event_setting else None
    if event_source not in SOURCES:
        raise ValueError("Unknown search event source")

    @asynccontextmanager
    async def lifespan(app):
        from search.rank import search
        from search.suggest import suggest

        chosen = index_dir if index_dir is not None else os.environ.get("SEARCH_INDEX_DIR")
        default = project_path("data/index")
        if products is not None:
            snapshot = deepcopy(products)
            index = None
            scope, fixture = catalogue_scope(snapshot), False
        elif chosen is not None or (default / "products.json").exists():
            path = project_path(chosen) if chosen is not None else default
            # Pin before loading JSON: the public directory's .current pointer
            # can move during startup or between subsequent FTS reads.
            product_file = (path / "products.json" if path.is_dir() else path).resolve(strict=True)
            snapshot = load_products(product_file)
            index = product_file.parent
            # A JSON export is a supported snapshot; FTS is optional for in-memory rank.
            fts_path = index / "search.sqlite3"
            if fts_path.exists() or fts_path.is_symlink():
                _validate_fts_index(fts_path)
            else:
                index = None
            scope, fixture = catalogue_scope(snapshot, product_file=product_file), False
        else:
            snapshot = parse_feed(project_path("tests/fixtures/feed_sample.xml"))
            index = None
            scope, fixture = catalogue_scope(snapshot, fallback=True), True
        app.state.products = snapshot
        app.state.site_identities = SiteIdentityResolver(snapshot)
        app.state.catalog = {**scope, "fixture": fixture, "count": len(snapshot)}
        app.state.by_key = {p.product_key: p for p in snapshot}
        # Reuse the original interpretation when a shopper chooses another licence.
        app.state.query_constraints = {}
        app.state.constraints_lock = Lock()
        app.state.search = search
        app.state.suggest = suggest
        app.state.index = index
        # Pin optional fictional scenarios without changing no-profile requests.
        app.state.context_profiles = {}
        app.state.context_profiles_error = False
        try:
            profiles = json.loads(profiles_path.read_text(encoding="utf-8"))
            if not isinstance(profiles, list) or not profiles:
                raise ValueError("Expected a nonempty profile array")
            for profile in profiles:
                profile_id = profile.get("id") if isinstance(profile, dict) else None
                if (
                    not isinstance(profile_id, str) or not profile_id.strip()
                    or profile_id in app.state.context_profiles
                ):
                    raise ValueError("Expected unique nonempty profile IDs")
                app.state.context_profiles[profile_id] = profile
        except (OSError, UnicodeError, ValueError):
            app.state.context_profiles_error = True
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
    def search_endpoint(
        q: QueryText = "",
        mode: Literal["smart", "site"] = "smart",
        context: QueryText | None = None,
    ):
        profile = None
        if context is not None:
            if mode != "smart":
                raise HTTPException(400, "Демонстрационный профиль доступен только в умном поиске")
            if app.state.context_profiles_error:
                raise HTTPException(503, "Демонстрационные профили недоступны: ошибка файла данных")
            profile = app.state.context_profiles.get(context)
            if profile is None:
                raise HTTPException(404, "Неизвестный демонстрационный профиль")
        if mode == "site":
            return _site_response(q, baseline, app.state.site_identities)
        started = perf_counter()
        response = app.state.search(
            q, app.state.products, index_dir=app.state.index, knowledge_dir=knowledge
        )
        exclusions = response["understanding"]["constraints"].get("excluded_entities", [])

        def filter_exclusions():
            # Check both engine output and recommendations assembled below.
            if exclusions:
                for field in ("results", "recommendations"):
                    response[field] = [
                        card for card in response.get(field, [])
                        if (product := app.state.by_key.get(card.get("product_key"))) is not None
                        and not is_excluded(product, exclusions)
                    ]

        filter_exclusions()
        recent = app.state.query_constraints
        with app.state.constraints_lock:
            recent.pop(q, None)
            recent[q] = deepcopy(response["understanding"]["constraints"])
            if len(recent) > _RECENT_QUERY_LIMIT:
                del recent[next(iter(recent))]
        matched = [card["product_key"] for card in response["results"] if card.get("relevant")]
        if not response.get("recommendations"):
            response["recommendations"] = recommend(
                q, app.state.products, matched, knowledge,
                selected_sources={
                    card["product_key"]: card.get("selected_sku")
                    for card in response["results"] if card.get("relevant")
                },
            )
        filter_exclusions()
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
        if profile is not None:
            try:
                response = apply_context(response, app.state.products, profile)
            except ValueError as error:
                raise HTTPException(
                    503, "Демонстрационный профиль недоступен: некорректные синтетические данные"
                ) from error
            response["context"]["notice"] = "Демонстрационный профиль, синтетические данные"
        if event_target is not None:
            elapsed_ms = (perf_counter() - started) * 1000
            try:
                event_context = {"source": event_source}
                if "context" in response:
                    event_context["synthetic_profile"] = response["context"]
                event = build_event(q, response, elapsed_ms, context=event_context)
                append_event(event_target, event)
            except Exception as error:
                _LOGGER.warning(json.dumps({
                    "event": "search_event_write_failed",
                    "event_log": str(event_target),
                    "error_type": type(error).__name__,
                    "recording_status": "unconfirmed",
                }))
        return response

    @app.get("/suggest")
    def suggest_endpoint(q: QueryText = ""):
        return app.state.suggest(q, app.state.products, knowledge_dir=knowledge)

    @app.get("/variant-badges")
    def variant_badges_endpoint(product_key: QueryText, sku: QueryText, q: QueryText | None = None):
        product = app.state.by_key.get(product_key)
        variant = next((v for v in product.variants if v.sku == sku), None) if product else None
        if variant is None:
            raise HTTPException(404, "Product or SKU not found")
        result = {
            "product_key": product_key,
            "sku": sku,
            "badges": selected_feed_badges(product, variant),
        }
        if q is not None:
            from search.rank import _constraint_status
            from search.understand import understand

            with app.state.constraints_lock:
                constraints = app.state.query_constraints.get(q)
            if constraints is None:
                # Direct links and evicted queries use the same interpreter as search.
                constraints = understand(q, app.state.products, knowledge).constraints
            if is_excluded(product, constraints.get("excluded_entities", [])):
                raise HTTPException(404, "Product excluded by query")
            sku_constraints = {
                key: value for key, value in constraints.items()
                if key not in {"unavailable_identity", "excluded_entities"}
            }
            result.update(query=q, constraint_status=_constraint_status(variant, sku_constraints))
        return result

    return app


app = create_app()
