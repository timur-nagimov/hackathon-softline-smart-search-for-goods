"""Regenerate the marked README block from evaluator JSON, never estimates."""

import argparse
import hashlib
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
START = "<!-- metrics:start -->"
END = "<!-- metrics:end -->"
PENDING = (
    "Итоговый отчёт evaluator недоступен: качество и сравнение с сайтом не подтверждены.\n"
    "Отсутствие наблюдения не означает нулевое качество сайта."
)
METRICS = (
    ("hit_at_1", "Hit@1"),
    ("recall_at_4", "Recall@4 (success@4)"),
    ("ndcg_at_10", "nDCG@10"),
    ("mrr", "MRR"),
    ("empty_rate", "Пустая выдача"),
    ("four_card_rate", "≥4 карточек"),
    ("intent_accuracy", "Точность намерения"),
)


def number(value):
    if value is None:
        return "недоступно"
    if isinstance(value, bool) or not isinstance(value, (float, int)):
        raise ValueError("metric must be numeric or null")
    if not math.isfinite(value) or not 0 <= value <= 1:
        raise ValueError("metric must be finite and in [0, 1]")
    return format(value, ".6f")


def count(value):
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError("count must be a nonnegative integer")
    return str(value)


def quality_digest(quality):
    # Match search.eval's pinned schema-v1 serialization, including JSON spaces.
    return hashlib.sha256(json.dumps(
        quality, sort_keys=True, ensure_ascii=False, allow_nan=False
    ).encode()).hexdigest()


def render(report):
    if report is None:
        return PENDING
    if report["schema_version"] != 1:
        raise ValueError("unsupported evaluator schema")
    quality = report["quality"]
    digest = quality_digest(quality)
    if "quality_sha256" in report and report["quality_sha256"] != digest:
        raise ValueError("evaluator quality_sha256 does not match quality")
    split = quality["datasets"]["v1"]["splits"]["test"]
    systems = split["systems"]
    catalogue = quality["catalogue"]
    lines = [
        "Источник: [metrics.json](reports/metrics.json), [metrics.md](reports/metrics.md).",
        "Область: замороженный v1/test; каталог и код закреплены в quality.artifacts.",
        f"Каталог: {count(catalogue['products'])} продуктов, "
        f"{count(catalogue['variants'])} SKU. "
        "Область каталога (scope): `"
        + str(catalogue["scope"]).replace("`", "").replace("\n", " ") + "`.",
        "Challenge и dev не смешиваются с test. Значения — доли; n — знаменатель метрики.",
        "",
        "| Метрика | Наш поиск | Подстрока | Сайт |",
        "| --- | ---: | ---: | ---: |",
    ]
    for key, label in METRICS:
        cells = []
        for system in ("engine", "naive", "website"):
            aggregate = systems[system]["aggregate"]
            value = number(aggregate[key])
            denominator = aggregate["denominators"][key]
            count(denominator)
            if denominator == 0 and aggregate[key] is not None:
                raise ValueError("metric without observations must be null")
            cells.append(f"{value} (n={denominator})")
        lines.append(f"| {label} | " + " | ".join(cells) + " |")
    lines.extend([
        "",
        "Recall@4 — хотя бы один допустимый ответ, не полнота множества.",
        "Карточки relevant:false исключены из качества, но учитываются в ≥4 карточек.",
        "Отсутствующие снимки сайта исключены из знаменателей. Превосходство над сайтом",
        "нельзя заявлять без достаточного покрытия и подтверждения comparisons.website.",
        "Задержки измерены отдельно: см. latency в JSON; качество не доказывает скорость HTTP.",
        "",
        "SHA256 quality (канонический JSON): `"
        + digest
        + "`.",
    ])
    return "\n".join(lines)


def update(text, block):
    if text.count(START) != 1 or text.count(END) != 1:
        raise ValueError("README must contain exactly one metrics marker pair")
    before, tail = text.split(START)
    _, after = tail.split(END)
    return before + START + "\n" + block + "\n" + END + after


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", type=Path, default=ROOT / "reports/metrics.json")
    parser.add_argument("--readme", type=Path, default=ROOT / "README.md")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    report = json.loads(args.report.read_text()) if args.report.exists() else None
    original = args.readme.read_text(encoding="utf-8")
    generated = update(original, render(report))
    if args.check:
        if generated != original:
            parser.exit(1, "README metrics stale; run scripts/update_readme_metrics.py\n")
    else:
        args.readme.write_text(generated, encoding="utf-8")


if __name__ == "__main__":
    main()
