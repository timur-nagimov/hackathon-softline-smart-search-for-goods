"""Inspect runtime recommendation evidence once, without writing to the index."""

import argparse
import hashlib
import json
import sqlite3
import sys
from collections import Counter
from pathlib import Path

from search import project_path
from search.build import load_products
from search.inspect_product import _validate
from search.rank import search
from search.recommend import recommend


def _digest(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def _pin_index(path: Path) -> Path:
    directory = path.resolve(strict=True)
    if not directory.is_dir():
        raise ValueError("--index должен указывать каталог индекса")
    pointer = directory / ".current"
    if pointer.is_symlink():
        directory = pointer.resolve(strict=True)
    for name in ("products.json", "search.sqlite3"):
        file = directory / name
        if not file.is_file() or file.resolve().parent != directory:
            raise ValueError(f"нет файла завершённого поколения: {name}")
    metadata = directory / "metadata.json"
    if metadata.exists() and metadata.resolve().parent != directory:
        raise ValueError("metadata.json должен принадлежать тому же поколению")
    return directory


def explain(query: str, index: Path, knowledge: Path | None = None) -> dict:
    """Keep runtime cards intact; add only the selected variant's actual currency."""
    if not query.strip() or "\x00" in query:
        raise ValueError("запрос должен быть непустым текстом без NUL")
    knowledge = knowledge if knowledge is not None else project_path("knowledge")
    directory = _pin_index(index)
    files = [directory / name for name in ("products.json", "search.sqlite3", "metadata.json")
             if (directory / name).exists()]
    before = {p: _digest(p) for p in files}
    metadata = json.loads((directory / "metadata.json").read_bytes()) if (
        directory / "metadata.json" in before) else {}
    if not isinstance(metadata, dict):
        raise ValueError("metadata.json должен содержать объект")
    document = json.loads((directory / "products.json").read_bytes())
    if not isinstance(document, list) or any(not isinstance(row, dict) for row in document):
        raise ValueError("products.json должен содержать массив продуктов")
    del document
    products = load_products(directory)
    for product in products:
        _validate(product)
    keys = [p.product_key for p in products]
    if len(set(keys)) != len(keys):
        raise ValueError("повторяющиеся product_key")
    with sqlite3.connect((directory / "search.sqlite3").as_uri() + "?mode=ro", uri=True) as db:
        indexed = [r[0] for r in db.execute(
            "SELECT product_key,name,vendor,aliases,category,description FROM products_fts")]
    if Counter(keys) != Counter(indexed):
        raise ValueError("products.json и SQLite содержат разные продукты")
    response = search(query, products, index_dir=directory, knowledge_dir=knowledge)
    cards = response.get("recommendations")
    if not cards:
        matched = [c["product_key"] for c in response["results"] if c.get("relevant")]
        cards = recommend(query, products, matched, knowledge)
    rows = []
    for card in cards:
        selected = next((v for v in card.get("variants", [])
                         if v.get("sku") == card.get("selected_sku")), {})
        rows.append({**card, "currency": selected.get("currency"),
                     "constraint_status": card.get("constraint_status")})
    if any(_digest(p) != digest for p, digest in before.items()):
        raise ValueError("входной индекс изменился во время чтения")
    return {
        "query": query,
        "index_generation": str(directory),
        "build_metadata": metadata,
        "constraints": response["understanding"].get("constraints", {}),
        "recommendations": rows,
    }


def _cell(value) -> str:
    if value is None or value == "":
        return "неизвестно"
    # Quoting keeps newlines, pipes and terminal control characters in data inert.
    return json.dumps(value, ensure_ascii=False, allow_nan=False).replace("|", "\\u007c")


def render(report: dict) -> str:
    lines = [f"Запрос: {_cell(report['query'])}",
             f"Поколение индекса: {_cell(report['index_generation'])}",
             f"Метаданные сборки: {_cell(report['build_metadata'] or None)}",
             f"Ограничения запроса: {_cell(report['constraints'] or None)}",
             "Статусы варианта: match — совпадение; conflict — противоречие; "
             "unknown / неизвестно — нет подтверждения. "
             "Отсутствие статуса не доказывает пригодность."]
    fields = ("product_key", "name", "relation", "reason", "source", "date", "selected_sku",
              "price", "currency", "url", "constraint_status", "caveat", "explanation")
    labels = ("Ключ", "Продукт", "Связь", "Причина", "Источник", "Дата", "Выбранный SKU",
              "Цена", "Валюта", "URL", "Ограничения варианта", "Оговорка", "Объяснение")
    if not report["recommendations"]:
        lines.append("Рекомендаций нет.")
    else:
        lines.extend((" | ".join(labels), " | ".join("---" for _ in labels)))
        lines.extend(" | ".join(_cell(card.get(key)) for key in fields)
                     for card in report["recommendations"])
    return "\n".join(lines) + "\n"


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("query", metavar="QUERY")
    parser.add_argument("--index", required=True, type=Path)
    parser.add_argument("--json", action="store_true", help="JSON вместо таблицы")
    parser.add_argument("--knowledge", type=Path, default=project_path("knowledge"))
    args = parser.parse_args(argv)
    try:
        report = explain(args.query, args.index, args.knowledge)
        output = (json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
                  if args.json else render(report))
    except (OSError, ValueError, TypeError, KeyError, AttributeError,
            RecursionError, sqlite3.Error) as error:
        print(f"explain_recommendations: {_cell(str(error))}", file=sys.stderr)
        return 2
    sys.stdout.write(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
