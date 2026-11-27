"""Save a bounded, source-backed search observation as standalone offline HTML."""

import argparse
import hashlib
import html
import json
import os
import sqlite3
import tempfile
from collections import Counter
from collections.abc import Sequence
from copy import deepcopy
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path
from urllib.parse import urlsplit

from search import project_path
from search.badges import load_badges
from search.build import load_products
from search.models import Product
from search.rank import search
from search.recommend import recommend

MAX_QUERIES = 8
_INDEX_NAMES = ("products.json", "search.sqlite3", "metadata.json")
_KNOWLEDGE_NAMES = ("aliases.yaml", "intents.yaml", "relations.yaml", "promos.json", "prices.json")
_SCOPE = (
    "Сохранённое наблюдение на закреплённых входных данных. "
    "Это не текущее предложение магазина. Цены и наличие могли измениться. "
    "Размер каталога указан ниже; полный каталог не подразумевается. "
    "«Популярное» — резервная выдача, а не измеренные продажи."
)
_MISSING_QUANTITY_NOTES = {
    "", "-", "–", "—", "n/a", "другое или отсутствует", "не определено",
    "не определен", "не определена", "не указано",
}


def _json(value) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False)


def _digest(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def _catalog_hash(products) -> str:
    return hashlib.sha256(_json([p.to_dict() for p in products]).encode()).hexdigest()


def _files(index: Path | None, knowledge: Path) -> dict:
    paths = [(knowledge / name).resolve() for name in _KNOWLEDGE_NAMES
             if (knowledge / name).is_file()]
    if index is not None:
        paths.extend((index / name).resolve() for name in _INDEX_NAMES
                     if (index / name).is_file())
    return {str(path): _digest(path) for path in paths}


def _pin_index(path: str | Path) -> Path:
    directory = Path(path).resolve(strict=True)
    if not directory.is_dir():
        raise ValueError("--index must name a built index directory")
    if (directory / ".current").is_symlink():
        directory = (directory / ".current").resolve(strict=True)
    for name in ("products.json", "search.sqlite3"):
        if not (directory / name).is_file():
            raise ValueError(f"index is missing {name}: {directory}")
    return directory


def _validate_index(index: Path, products) -> None:
    if _catalog_hash(load_products(index)) != _catalog_hash(products):
        raise ValueError("supplied catalogue does not match index products.json")
    with sqlite3.connect((index / "search.sqlite3").as_uri() + "?mode=ro", uri=True) as db:
        keys = [row[0] for row in db.execute(
            "SELECT product_key,name,vendor,aliases,category,description FROM products_fts")]
    if Counter(keys) != Counter(p.product_key for p in products):
        raise ValueError("SQLite product population does not match supplied catalogue")


def _load_catalog(index: Path) -> list[Product]:
    try:
        return load_products(index)
    except (AttributeError, TypeError, KeyError) as error:
        raise ValueError(f"invalid products.json catalogue: {error}") from error


def build_session(
    queries: Sequence[str],
    products: Sequence[Product],
    index_dir: str | Path | None = None,
    knowledge_dir: str | Path = "knowledge",
) -> dict:
    """Build without writing or fetching, using the same assembly rules as the API.

    Hashes identify inputs; they do not independently authenticate the source feed.
    The observation clock is separate from source dates, which remain unchanged.
    """
    queries = list(queries)
    if not 1 <= len(queries) <= MAX_QUERIES:
        raise ValueError(f"provide between 1 and {MAX_QUERIES} queries")
    if any(not isinstance(q, str) or not q.strip() or "\x00" in q for q in queries):
        raise ValueError("each query must be nonempty text without NUL characters")
    products = deepcopy(list(products))
    keys = [p.product_key for p in products]
    if len(keys) != len(set(keys)):
        raise ValueError("catalogue product keys must be unique")
    knowledge = project_path(knowledge_dir).resolve(strict=True)
    if not knowledge.is_dir():
        raise ValueError("knowledge path must be a directory")
    index = _pin_index(index_dir) if index_dir is not None else None
    before = _files(index, knowledge)
    catalog_hash = _catalog_hash(products)
    if index is not None:
        _validate_index(index, products)
    by_key = {p.product_key: p for p in products}
    observations = []
    for query in queries:
        response = search(query, products, index_dir=index, knowledge_dir=knowledge)
        if not response.get("recommendations"):
            matched = [c["product_key"] for c in response["results"] if c.get("relevant")]
            response["recommendations"] = recommend(query, products, matched, knowledge)
        for card in response["results"]:
            product = by_key.get(card["product_key"])
            variant = next((v for v in product.variants if v.sku == card.get("selected_sku")),
                           None) if product else None
            if variant is not None and not card.get("badges"):
                card["badges"] = load_badges(product, variant, knowledge_dir=knowledge)
        observations.append({"query": query, "response": deepcopy(response)})
    metadata = {}
    if index is not None and (index / "metadata.json").is_file():
        metadata = json.loads((index / "metadata.json").read_text(encoding="utf-8"))
        if not isinstance(metadata, dict):
            raise ValueError("index metadata.json must be an object")
    if before != _files(index, knowledge) or catalog_hash != _catalog_hash(products):
        raise ValueError("inputs changed during export; retry with fixed inputs")
    return {
        "schema_version": 1,
        "created_at": datetime.now(UTC).isoformat(),
        "observation_scope": _SCOPE,
        "source": {
            "catalog_sha256": catalog_hash,
            "catalog_hash_format": "UTF-8 sorted-key JSON array of supplied Product.to_dict()",
            "population": {"products": len(products),
                           "variants": sum(len(p.variants) for p in products)},
            "catalog_dates": sorted({str(p.raw_fields["catalog_date"]) for p in products
                                     if p.raw_fields.get("catalog_date")}),
            "index_dir": str(index) if index else None,
            "file_sha256": before,
            "build_metadata": metadata,
        },
        "queries": observations,
    }


def _text(value) -> str:
    return html.escape(str(value), quote=True)


def _link(url, label) -> str:
    if isinstance(url, str) and not any(c.isspace() or ord(c) < 32 for c in url):
        try:
            parsed = urlsplit(url)
            safe = (parsed.scheme.lower() in {"http", "https"} and parsed.hostname
                    and not parsed.username and not parsed.password and "\\" not in url)
        except ValueError:
            safe = False
        if safe:
            return f'<a href="{_text(url)}" rel="noreferrer noopener">{_text(label)}</a>'
    return _text(label)


def _evidence(row) -> str:
    source = row.get("source") or row.get("source_url")
    date = row.get("date") or row.get("verified_on") or "дата не указана"
    return (f'<p class="evidence">Источник: {_link(source, source or "не указан")} · '
            f'{_text(date)}</p>')


def _stock_status(variant) -> str:
    """Stock text from the raw feed attribute; absence is not evidence of no stock."""
    raw = (variant.get("raw_fields") or {}).get("attributes", {}).get("available")
    source = raw.strip().lower() if isinstance(raw, str) else ""
    if source == "true":
        return "В наличии (по данным фида)"
    if source == "false":
        return "Нет в наличии по данным фида"
    return "Наличие уточняется"


def _card(card) -> str:
    variant = next((v for v in card.get("variants", [])
                    if v.get("sku") == card.get("selected_sku")), {})
    price = card.get("price")
    currency = variant.get("currency", "RUR")
    if price is None:
        price_text = "Цена по запросу"
    else:
        # Expand the response's decimal value without significant-digit rounding.
        amount = format(Decimal(str(price)), "f")
        if "." in amount:
            amount = amount.rstrip("0").rstrip(".")
        price_text = f"{amount} {currency}"
    parts = [f'<article class="card"><p class="section">{_text(card.get("section", ""))}</p>',
             f'<h4>{_text(card.get("name", ""))}</h4>',
             f'<p>{_text(card.get("explanation") or card.get("reason") or "")}</p>',
             f'<p>{_text(variant.get("name", ""))}</p>',
             f'<p>Выбранный SKU: {_text(card.get("selected_sku") or "не выбран")}</p>',
             f'<p class="price">{_text(price_text)}</p>']
    notes = variant.get("raw_fields", {}).get("fields", {}).get("sales_notes", [])
    if isinstance(notes, list):
        for note in notes:
            if isinstance(note, str) and note.strip().casefold() not in _MISSING_QUANTITY_NOTES:
                parts.append('<p class="quantity-condition">Условия количества из фида: '
                             f'<span>{_text(note)}</span></p>')
    parts.append(f'<p>{_link(card.get("url"), "Страница варианта в магазине")}</p>')
    if variant:
        parts.append(f"<p>{_stock_status(variant)}</p>")
    for badge in card.get("badges", []):
        parts.append(f'<p class="badge">{_text(badge.get("label", ""))}</p>')
        if isinstance(badge.get("conditions"), str):
            parts.append(f'<p>{_text(badge["conditions"])}</p>')
        parts.append(_evidence(badge))
    for source in card.get("sources", []):
        parts.append(_evidence(source))
    if card.get("source"):
        parts.append(_evidence(card))
    parts.append("</article>")
    return "".join(parts)


_CONSTRAINTS = {
    "version": "Версия", "year": "Год", "edition": "Редакция",
    "duration_months": "Срок, месяцев", "users": "Пользователей", "devices": "Устройств",
    "os": "Операционная система", "os_edition": "Редакция ОС", "license_type": "Лицензия",
}


def render_session(session: dict) -> str:
    """Render escaped text and HTTP(S) anchors, without scripts or remote assets."""
    source = session["source"]
    population = source["population"]
    parts = ['<!doctype html><html lang="ru"><head><meta charset="utf-8">',
             '<meta name="viewport" content="width=device-width, initial-scale=1">',
             '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; '
             'style-src \'unsafe-inline\'; base-uri \'none\'; form-action \'none\'">',
             '<title>Сохранённая поисковая сессия</title><style>',
             'body{margin:0;background:#f3f5fa;color:#18243b;font:16px/1.55 system-ui}'
             'main{max-width:1150px;margin:auto;padding:24px;overflow-wrap:anywhere}'
             '.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,300px),1fr));'
             'gap:16px}.card,header,details{background:white;padding:20px;border-radius:12px;'
             'margin-bottom:16px;min-width:0}h1,h2,h3,h4{line-height:1.25}'
             'h4{font-size:1.15rem;margin:8px 0}.section,.badge{color:#354cb0;font-weight:650}'
             '.price{font-size:1.2rem;font-weight:700}.evidence{font-size:.9rem;color:#43516b}'
             '.quantity-condition span{white-space:pre-wrap}'
             'a{color:#2546a0}li{margin-bottom:8px}'
             '@media(max-width:480px){main{padding:12px}.card,header,details{padding:16px}}',
             '</style></head><body><main><header><h1>Сохранённая поисковая сессия</h1>',
             f'<p>{_text(session["observation_scope"])}</p>',
             f'<p>Время экспорта (UTC): {_text(session["created_at"])}</p>',
             f'<p>Каталог: {_text(population["products"])} продуктов, '
             f'{_text(population["variants"])} SKU.</p>',
             '<p>Дата каталога: ' + _text(", ".join(source.get("catalog_dates", [])) or
                                        "не указана") + '</p></header>']
    for entry in session["queries"]:
        response = entry["response"]
        understanding = response.get("understanding", {})
        parts.append(f'<section><h2>Запрос: {_text(entry["query"])}</h2>')
        constraints = understanding.get("constraints", {})
        visible = []
        for key, label in _CONSTRAINTS.items():
            if key not in constraints:
                continue
            value = constraints[key]
            if isinstance(value, list):
                value = ", ".join(map(str, value))
            if key == "license_type":
                value = {"new": "Новая лицензия", "renewal": "Продление"}.get(value, value)
            visible.append(f'<li>{label}: {_text(value)}</li>')
        if visible:
            parts.append('<h3>Условия запроса</h3><ul>' + ''.join(visible) + '</ul>')
        for evidence in understanding.get("sources", []):
            parts.append(_evidence(evidence))
        cards = response.get("results", [])
        parts.append(f'<h3>Результаты: {len(cards)}</h3><div class="grid">')
        parts.extend(_card(card) for card in cards)
        parts.append('</div>')
        if not cards:
            parts.append('<p>В переданном каталоге результатов нет.</p>')
        if response.get("recommendations"):
            parts.append('<h3>Рекомендации</h3><div class="grid">')
            parts.extend(_card(card) for card in response["recommendations"])
            parts.append('</div>')
        parts.append('</section>')
    parts.append('<details><summary>Входные данные и SHA-256</summary><ul>')
    parts.append(f'<li>Каталог (канонический JSON): {_text(source["catalog_sha256"])}</li>')
    for path, digest in source["file_sha256"].items():
        parts.append(f'<li>{_text(path)}: {_text(digest)}</li>')
    metadata = source.get("build_metadata", {})
    if metadata.get("source_sha256"):
        parts.append('<li>SHA-256 исходного фида по метаданным сборки '
                     '(заявлен сборщиком): ' + _text(metadata["source_sha256"]) + '</li>')
    parts.append('</ul></details></main></body></html>')
    return ''.join(parts)


def _save_outputs(outputs: list[tuple[Path, str]], protected: set[Path]) -> None:
    targets = [path.resolve() for path, _ in outputs]
    if len(set(targets)) != len(targets):
        raise ValueError("HTML and JSON outputs must be different files")
    for target in targets:
        if target in protected:
            raise ValueError(f"output would overwrite an input: {target}")
        if not target.parent.is_dir() or (target.exists() and not target.is_file()):
            raise ValueError(f"output needs an existing parent directory and file path: {target}")
    staged = []
    try:
        for target, (_, content) in zip(targets, outputs, strict=True):
            with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=target.parent,
                                             delete=False) as stream:
                staged.append((Path(stream.name), target))
                stream.write(content)
        for temporary, target in staged:
            os.replace(temporary, target)
    finally:
        for temporary, _ in staged:
            temporary.unlink(missing_ok=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--index", type=Path, required=True)
    parser.add_argument("--query", action="append", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--json-output", type=Path)
    parser.add_argument("--knowledge", type=Path, default=project_path("knowledge"))
    args = parser.parse_args()
    try:
        index = _pin_index(args.index)
        session = build_session(args.query, _load_catalog(index), index, args.knowledge)
        outputs = [(args.output, render_session(session))]
        if args.json_output is not None:
            outputs.append((args.json_output, _json(session) + "\n"))
        protected = {Path(p) for p in session["source"]["file_sha256"]}
        protected.update((project_path(args.knowledge) / name).resolve()
                         for name in _KNOWLEDGE_NAMES)
        _save_outputs(outputs, protected)
    except (OSError, ValueError, TypeError, KeyError, sqlite3.Error) as error:
        parser.exit(2, f"export_session: {error}\n")
    print(f"Saved {len(session['queries'])} queries to {args.output}")


if __name__ == "__main__":
    main()
