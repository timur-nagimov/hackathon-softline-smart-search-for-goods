"""Commercial evidence gates; no acquisition and no trust in importer approval."""

import json
from datetime import UTC, datetime, timedelta
from math import isfinite
from pathlib import Path
from urllib.parse import urlparse

from search import project_path


def _time(value):
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return parsed.astimezone(UTC) if parsed.tzinfo else None
    except (ValueError, TypeError, AttributeError):
        return None


def _public_url(value):
    if not isinstance(value, str):
        return False
    try:
        parsed = urlparse(value)
        return parsed.scheme in {"http", "https"} and bool(parsed.hostname)
    except ValueError:
        return False


def _positive(value):
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and isfinite(value)
        and value > 0
    )


def read_observations(path: str | Path) -> list[dict]:
    """Missing or malformed optional evidence means no external badges."""
    try:
        rows = json.loads(Path(path).read_text(encoding="utf-8"))
        return rows if isinstance(rows, list) else []
    except (OSError, ValueError):
        return []


def _known(value):
    if isinstance(value, bool) or value is None:
        return False
    if isinstance(value, str):
        return bool(value.strip()) and value.casefold() not in {
            "unknown",
            "null",
            "none",
            "n/a",
            "неизвестно",
            "not_applicable",
        }
    if isinstance(value, dict):
        return bool(value) and all(_known(v) for v in value.values())
    if isinstance(value, list):
        return bool(value) and all(_known(v) for v in value)
    return isinstance(value, (int, float)) and isfinite(value) and value > 0


def _catalog_matches(offer, product, variant):
    # Snapshots must bind to this SKU, not merely agree with each other.
    configuration = variant.raw_fields.get("commercial_configuration", {})
    if not isinstance(configuration, dict):
        return False
    if offer["availability"] == "in_stock" and not variant.available:
        return False
    aliases = {
        "duration_months": ("duration_months", "Срок действия (мес.)"),
        "devices": ("devices", "К-во узлов"),
        "users": ("users", "К-во пользователей до"),
        "tax": ("tax",),
        "availability": ("availability",),
        "conditions": ("conditions",),
    }
    for field, names in aliases.items():
        actual = configuration.get(field)
        if actual is None:
            values = [p["value"] for p in variant.params if p["name"] in names]
            actual = values[0] if len(set(values)) == 1 else None
        expected = offer[field]
        if expected == "not_applicable":
            if field != "duration_months" or product.product_type != "электроника":
                return False
        elif actual is None or actual != expected and str(actual) != str(expected):
            return False
    return True


def badges_for_variant(product, variant, *, promos=(), prices=(), now=None):
    """Validate selected-SKU badges using a timezone-aware injectable clock.

    Comparisons require raw_fields.commercial_configuration or exact named SKU
    parameters binding duration_months/devices/users/tax/availability/conditions.
    Unknown configuration suppresses a badge even when both snapshots agree.
    """
    now = now or datetime.now(UTC)
    if now.tzinfo is None:
        raise ValueError("now must be timezone aware")
    if variant not in product.variants:
        return []
    badges = []
    if (
        _positive(variant.price)
        and _positive(variant.oldprice)
        and variant.oldprice > variant.price
    ):
        badges.append(
            {
                "label": "Акция",
                "source": variant.url,
                "date": now.date().isoformat(),
                "conditions": {
                    "sku": variant.sku,
                    "price": variant.price,
                    "oldprice": variant.oldprice,
                },
                "evidence_status": "feed",
            }
        )
    for row in promos:
        if not isinstance(row, dict):
            continue
        checked, start, end = (_time(row.get(k)) for k in ("checked_at", "starts_at", "ends_at"))
        if (
            row.get("product_key") == product.product_key
            and row.get("sku") == variant.sku
            and checked
            and start
            and end
            and checked <= now
            and start <= now <= end
            and _public_url(row.get("source_url"))
            and _known(row.get("title"))
        ):
            badges.append(
                {
                    "label": f"Акция: {row['title']}",
                    "source": row["source_url"],
                    "date": checked.isoformat(),
                    "conditions": dict(row),
                    "evidence_status": "dated_snapshot",
                }
            )
    if len(prices) > 6:
        return badges
    fields = (
        "article",
        "currency",
        "duration_months",
        "devices",
        "users",
        "tax",
        "availability",
        "conditions",
    )
    for row in prices:
        if not isinstance(row, dict):
            continue
        checked = _time(row.get("checked_at"))
        own, competitor = row.get("own_offer"), row.get("competitor_offer")
        if (
            row.get("product_key") != product.product_key
            or row.get("sku") != variant.sku
            or not checked
            or not timedelta(0) <= now - checked <= timedelta(hours=24)
            or not _public_url(row.get("source_url"))
            or not _known(row.get("store"))
            or not isinstance(own, dict)
            or not isinstance(competitor, dict)
        ):
            continue
        if any(
            own.get(f) != competitor.get(f)
            or not (
                _known(own.get(f))
                or (
                    f == "duration_months"
                    and own.get(f) == "not_applicable"
                    and product.product_type == "электроника"
                )
            )
            for f in fields
        ):
            continue
        if (
            not variant.vendor_code
            or own["article"] != variant.vendor_code
            or own["currency"] != variant.currency
            or not _positive(own.get("price"))
            or not _positive(competitor.get("price"))
            or own["price"] != variant.price
            or competitor["price"] <= own["price"]
            or not _catalog_matches(own, product, variant)
        ):
            continue
        delta = competitor["price"] - own["price"]
        unit = "₽" if variant.currency in {"RUR", "RUB"} else variant.currency
        badges.append(
            {
                "label": (
                    f"На {checked:%d.%m.%Y} дешевле предложения {row['store']} на {delta:g} {unit}"
                ),
                "source": row["source_url"],
                "date": checked.isoformat(),
                "store": row["store"],
                "delta": delta,
                "conditions": dict(row),
                "evidence_status": "dated_comparison",
            }
        )
    return badges


def load_badges(product, variant, knowledge_dir="knowledge", *, now=None):
    """File-backed adapter for ranking/UI; pure validation stays above."""
    directory = project_path(knowledge_dir)
    return badges_for_variant(
        product,
        variant,
        promos=read_observations(directory / "promos.json"),
        prices=read_observations(directory / "prices.json"),
        now=now,
    )
