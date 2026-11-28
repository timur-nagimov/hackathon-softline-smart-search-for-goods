"""Offline HTTP integration for a single immutable catalogue snapshot."""

import hashlib
import html
import json
import os
import sqlite3
from contextlib import asynccontextmanager, closing
from copy import deepcopy
from pathlib import Path
from threading import Lock
from typing import Annotated, Literal

from fastapi import APIRouter, FastAPI, HTTPException, Query, Request
from fastapi.responses import FileResponse, HTMLResponse
from lxml import etree

from search import project_path
from search.agent.routes import build_agent_router
from search.badges import load_badges, selected_feed_badges
from search.baseline import default_site_response
from search.baseline_cache import PUBLIC_CACHE_ERROR_REASON, validate_cached_record
from search.build import load_products
from search.catalogue_scope import catalogue_scope
from search.context import apply_context
from search.feed import parse_feed
from search.heap import release_long_lived, settle_long_lived
from search.models import Product
from search.recommend import recommend

QueryText = Annotated[str, Query(max_length=1000, pattern=r"^[^\x00-\x08\x0b\x0c\x0e-\x1f]*$")]

_RECENT_QUERY_LIMIT = 128


def _feed_category_parents(stream):
    """Read the source taxonomy preceding the offers, without parsing the full catalogue."""
    parents = {}
    for _, element in etree.iterparse(
        stream, events=("end",), tag=("category", "categories"),
        resolve_entities=False, load_dtd=False, no_network=True,
    ):
        if element.tag == "categories":
            break
        parents[element.attrib["id"]] = element.get("parentId")
        element.clear()
    return parents


def _index_category_parents(generation, input_dir):
    metadata_path = generation / "metadata.json"
    if not metadata_path.is_file():
        return {}
    try:
        metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    if not isinstance(metadata, dict):
        return {}
    parents = metadata.get("category_parents")
    if isinstance(parents, dict):
        return {key: parent for key, parent in parents.items()
                if isinstance(parent, str) or parent is None}
    # Older index generations only pinned their feed's digest. A matching local
    # feed can supply its taxonomy even when the original build directory has moved.
    source_hash = metadata.get("source_sha256")
    if not isinstance(source_hash, str) or len(source_hash) != 64:
        return {}
    paths = [input_dir.parent / "feed.xml", project_path("data/feed.xml"),
             project_path("tests/fixtures/feed_sample.xml")]
    if isinstance(metadata.get("source"), str):
        recorded = Path(metadata["source"])
        if recorded.name.endswith(".xml"):
            paths.insert(0, input_dir.parent / recorded.name)
            # The build recorded where its feed lived; the digest below proves it is the same file.
            if recorded.is_absolute():
                paths.insert(0, recorded)
    for path in dict.fromkeys(paths):
        if path.is_file() and path.stat().st_size == metadata.get("source_bytes"):
            with path.open("rb") as stream:
                if hashlib.file_digest(stream, "sha256").hexdigest() == source_hash:
                    stream.seek(0)
                    return _feed_category_parents(stream)
    return {}


def _category_scopes(products, parents, suggestion_members):
    """Keep catalogue order and include a product once in each of its categories."""
    scopes = {}
    for product in products:
        seen = set()
        leaves = product.category_ids
        group = product.raw_fields.get("group_id")
        if group in parents:
            leaves = [*leaves, group]
        for leaf in leaves:
            category = leaf
            while category and category not in seen:
                seen.add(category)
                scopes.setdefault(category, []).append(product)
                category = parents.get(category)
    # The autocomplete also offers sourced virtual categories, for example complete servers.
    for category, keys in suggestion_members.items():
        if category.startswith("category:") and category not in scopes:
            scopes[category] = [product for product in products if product.product_key in keys]
    return scopes


def _search_products(state, category):
    if category is None:
        return state.products
    if category in state.category_scopes:
        return state.category_scopes[category]
    if category in state.category_parents:
        return []
    raise HTTPException(422, "Неизвестная категория каталога")


def _validate_fts_index(path: Path) -> None:
    """Probe the pinned retrieval schema once, without creating or repairing files."""
    try:
        if path.is_dir():
            raise IsADirectoryError("expected a SQLite file, found a directory")
        with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as db:
            sample = db.execute(
                "SELECT product_key,name,vendor,aliases,category,description,rowid "
                "FROM products_fts LIMIT 1"
            ).fetchone()
            # FTS4 accepts MATCH but cannot provide our FTS5 rank function.
            db.execute("SELECT products_fts,rank FROM products_fts LIMIT 0")
            # These are the backing tables of the default, contentful FTS5
            # schema emitted by build_index. Check even an empty index's schema.
            for table, columns in (
                ("data", "id,block"), ("idx", "segid,term,pgno"),
                ("config", "k,v"), ("docsize", "id,sz"),
                ("content", "id,c0,c1,c2,c3,c4,c5"),
            ):
                db.execute(f"SELECT {columns} FROM products_fts_{table} LIMIT 1").fetchone()
            if sample is not None:
                if db.execute(
                    "SELECT id FROM products_fts_docsize WHERE id=? LIMIT 1", (sample[-1],)
                ).fetchone() is None:
                    raise sqlite3.DatabaseError("FTS5 document size missing for sampled row")
                # Use actual content: a no-match sentinel never evaluates BM25
                # and misses corrupt/missing document-size rows. Quote fields
                # as phrases so catalogue text cannot become FTS query syntax.
                phrases = [
                    '"' + text.replace('"', '""') + '"'
                    for text in sample[1:-1] if text and any(c.isalnum() for c in text)
                ]
                if phrases:
                    ranked = db.execute(
                        "SELECT product_key,bm25(products_fts,0,10,5,3,2,1) "
                        "FROM products_fts WHERE rowid=? AND products_fts MATCH ? LIMIT 1",
                        (sample[-1], " OR ".join(phrases)),
                    ).fetchone()
                    if ranked is None:
                        raise sqlite3.DatabaseError(
                            "FTS5 ranking probe did not match sampled content"
                        )
    except (OSError, sqlite3.Error) as error:
        raise ValueError(f"Invalid FTS index {path}: {error}") from error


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
                "product_key": row.get("product_key"),
                "name": row["name"],
                "url": row["url"],
                "section": "Выдача сайта",
                "explanation": "Сохранённое наблюдение выдачи сайта",
            }
            for row in record["results"]
        ]
        baseline.update(status="available", reason="Сохранённая выдача сайта")
    except (OSError, UnicodeError, ValueError, RuntimeError):
        baseline.update(
            status="unavailable_provenance", reason=PUBLIC_CACHE_ERROR_REASON,
            source=None, date=None, original_status=None,
        )
    return result


def create_app(
    *,
    products: list[Product] | None = None,
    index_dir: str | Path | None = None,
    knowledge_dir: str | Path = "knowledge",
    baseline_dir: str | Path | None = None,
    web_root: str | Path = "web",
    context_profiles_path: str | Path = "data/demo_context_profiles.json",
    category_parents: dict[str, str | None] | None = None,
) -> FastAPI:
    """Load once; explicit broken index choices fail instead of silently falling back."""
    knowledge = project_path(knowledge_dir)
    web = project_path(web_root).resolve()
    explicit_baseline = baseline_dir or os.environ.get("SEARCH_BASELINE_DIR")
    baseline = project_path(explicit_baseline or "data/baseline")
    profiles_path = project_path(context_profiles_path)

    @asynccontextmanager
    async def lifespan(app):
        from search.rank import search
        from search.suggest import _vocabulary, clear_cache, suggest

        chosen = index_dir if index_dir is not None else os.environ.get("SEARCH_INDEX_DIR")
        default = project_path("data/index")
        parents = dict(category_parents or {})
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
            if category_parents is None:
                parents = _index_category_parents(index, path if path.is_dir() else path.parent)
            # A JSON export is a supported snapshot; FTS is optional for in-memory rank.
            fts_path = index / "search.sqlite3"
            if fts_path.exists() or fts_path.is_symlink():
                _validate_fts_index(fts_path)
            else:
                index = None
            scope, fixture = catalogue_scope(snapshot, product_file=product_file), False
        else:
            fixture_path = project_path("tests/fixtures/feed_sample.xml")
            snapshot = parse_feed(fixture_path)
            if category_parents is None:
                with fixture_path.open("rb") as stream:
                    parents = _feed_category_parents(stream)
            index = None
            scope, fixture = catalogue_scope(snapshot, fallback=True), True
        app.state.products = snapshot
        app.state.catalog = {**scope, "fixture": fixture, "count": len(snapshot)}
        app.state.by_key = {p.product_key: p for p in snapshot}
        # Reuse the original interpretation when a shopper chooses another licence.
        app.state.query_constraints = {}
        app.state.constraints_lock = Lock()
        app.state.search = search
        app.state.suggest = suggest
        app.state.index = index
        # Pin the fictional scenarios once, independently of request/query state.
        # Broken optional data must not change searches without a profile.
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
        app.state.category_scopes = _category_scopes(
            snapshot, parents, _vocabulary(snapshot, knowledge).category_members
        )
        app.state.category_parents = parents
        try:
            yield
        finally:
            # The suggestion cache retains its snapshot; this one is discarded.
            clear_cache()

    @asynccontextmanager
    async def settle(app):
        # Runs after the agent router's startup (parse.prepare_catalogue): the
        # snapshot and every warmed vocabulary live until shutdown, so keep them
        # out of cyclic-GC traversal (docs/heap.md), then let them be collected.
        settle_long_lived()
        try:
            yield
        finally:
            release_long_lived()

    app = FastAPI(title="Умный поиск Softline", lifespan=lifespan)
    # Endpoints reach the snapshot through request.app, never by closing over
    # app: FastAPI caches endpoint callables module-wide, which would otherwise
    # keep every discarded app and its catalogue alive (docs/heap.md).

    def asset_path(name: str) -> Path:
        target = (web / name).resolve()
        if not target.is_relative_to(web) or not target.is_file():
            raise HTTPException(404)
        return target

    @app.get("/", response_class=HTMLResponse)
    def landing(request: Request):
        page = asset_path("index.html").read_text(encoding="utf-8")
        label = html.escape(request.app.state.catalog["label"])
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
        request: Request,
        q: QueryText = "",
        mode: Literal["smart", "site"] = "smart",
        context: QueryText | None = None,
        category: QueryText | None = None,
    ):
        state = request.app.state
        profile = None
        if context is not None:
            if mode != "smart":
                raise HTTPException(400, "Демонстрационный профиль доступен только в умном поиске")
            if state.context_profiles_error:
                raise HTTPException(503, "Демонстрационные профили недоступны: ошибка файла данных")
            profile = state.context_profiles.get(context)
            if profile is None:
                raise HTTPException(404, "Неизвестный демонстрационный профиль")
        if mode == "site":
            if category is not None:
                raise HTTPException(400, "Фильтр категории доступен только в умном поиске")
            if explicit_baseline:
                return _site_response(q, baseline)
            return default_site_response(q, state.products)
        candidates = _search_products(state, category)
        response = state.search(q, candidates, index_dir=state.index, knowledge_dir=knowledge)
        if category is not None:
            response["category"] = category
        recent = state.query_constraints
        cache_key = q if category is None else (q, category)
        with state.constraints_lock:
            recent.pop(cache_key, None)
            recent[cache_key] = deepcopy(response["understanding"]["constraints"])
            if len(recent) > _RECENT_QUERY_LIMIT:
                del recent[next(iter(recent))]
        matched = [card["product_key"] for card in response["results"] if card.get("relevant")]
        if not response.get("recommendations"):
            response["recommendations"] = recommend(q, candidates, matched, knowledge)
        for card in response["results"]:
            product = state.by_key.get(card["product_key"])
            variant = (
                next((v for v in product.variants if v.sku == card.get("selected_sku")), None)
                if product
                else None
            )
            if variant is not None and not card.get("badges"):
                card["badges"] = load_badges(product, variant, knowledge_dir=knowledge)
        response["catalog"] = state.catalog
        if profile is not None:
            try:
                response = apply_context(response, candidates, profile)
            except ValueError as error:
                raise HTTPException(
                    503, "Демонстрационный профиль недоступен: некорректные синтетические данные"
                ) from error
            response["context"]["notice"] = "Демонстрационный профиль, синтетические данные"
        return response

    @app.get("/suggest")
    def suggest_endpoint(request: Request, q: QueryText = ""):
        state = request.app.state
        return state.suggest(q, state.products, knowledge_dir=knowledge)

    @app.get("/variant-badges")
    def variant_badges_endpoint(
        request: Request, product_key: QueryText, sku: QueryText, q: QueryText | None = None,
        category: QueryText | None = None,
    ):
        state = request.app.state
        product = state.by_key.get(product_key)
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

            candidates = _search_products(state, category)
            cache_key = q if category is None else (q, category)
            with state.constraints_lock:
                constraints = state.query_constraints.get(cache_key)
            if constraints is None:
                # Direct links and evicted queries use the same interpreter as search.
                constraints = understand(q, candidates, knowledge).constraints
            sku_constraints = {
                key: value for key, value in constraints.items() if key != "unavailable_identity"
            }
            result.update(query=q, constraint_status=_constraint_status(variant, sku_constraints))
        return result

    app.include_router(build_agent_router(knowledge_dir=knowledge))
    # Router lifespans nest in inclusion order: this one starts after the agent router's.
    app.include_router(APIRouter(lifespan=settle))

    return app


app = create_app()
