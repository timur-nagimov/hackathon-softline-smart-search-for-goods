"""Commercial evidence gates; no acquisition and no trust in importer approval."""

import json
import re
from datetime import UTC, datetime, timedelta
from decimal import Context, Decimal
from math import isfinite
from pathlib import Path
from urllib.parse import urlparse

from search import project_path


def _time(value):
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return parsed.astimezone(UTC) if parsed.tzinfo else None
    except (ValueError, TypeError, AttributeError, OverflowError):
        # An ISO offset may put an otherwise valid local date outside UTC's range.
        return None


def _feed_observation_date(value, now: datetime) -> str | None:
    """Expose the catalogue's calendar date. YML timestamps may have no timezone."""
    if not isinstance(value, str) or not re.fullmatch(
        r"[0-9]{4}-[0-9]{2}-[0-9]{2}"
        r"(?:[ T][0-9]{2}:[0-9]{2}(?::[0-9]{2}(?:\.[0-9]+)?)?"
        r"(?:Z|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])?)?",
        value,
    ):
        return None
    try:
        observed = datetime.fromisoformat(value)
    except ValueError:
        return None
    if observed.tzinfo is not None:
        instant = _time(value)
        if instant is None or instant > now:
            return None
    else:
        try:
            today = now.astimezone(UTC).date()
        except OverflowError:
            return None
        if observed.date() > today:
            # Without an offset we can compare only the reported calendar day.
            return None
    return observed.date().isoformat()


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
        return bool(value.strip()) and value.strip().casefold() not in {
            "unknown",
            "null",
            "none",
            "n/a",
            "неизвестно",
            "not_applicable",
            "?",
        }
    if isinstance(value, dict):
        return bool(value) and all(_known(v) for v in value.values())
    if isinstance(value, list):
        return bool(value) and all(_known(v) for v in value)
    return isinstance(value, (int, float)) and isfinite(value) and value > 0


_CONFIG_PARAMS = {
    "duration_months": ("duration_months", "Срок действия (мес.)", "Срок действия"),
    "devices": ("devices", "К-во узлов"),
    "users": ("users", "К-во пользователей до"),
    "version": ("version", "Версия"),
    "license_type": ("license_type", "Тип лицензии"),
    "edition": ("edition", "Редакция"),
    "os": ("os", "ОС", "Операционная система"),
}
_IDENTITY_FIELDS = ("version", "license_type", "edition", "os")
_DURATION_UNITS = {
    **dict.fromkeys(("мес", "мес.", "месяц", "месяца", "месяцев", "month", "months"), 1),
    **dict.fromkeys(("г", "г.", "год", "года", "лет", "year", "years"), 12),
}


def _duration_months(value, unit=None, *, require_unit=False):
    """Only a complete positive count with explicit/field-defined units is evidence."""
    suffix = None
    if isinstance(value, str):
        match = re.fullmatch(r"([0-9]+)\s*([a-zа-яё]+\.?)?", value.strip().casefold())
        if not match:
            return None
        count, suffix = int(match[1]), match[2]
    elif _positive(value) and value == int(value):
        count = int(value)
    else:
        return None
    factors = []
    for stated_unit in (suffix, unit):
        if stated_unit is None:
            continue
        if not isinstance(stated_unit, str):
            return None
        factor = _DURATION_UNITS.get(stated_unit.strip().casefold())
        if factor is None:
            return None
        factors.append(factor)
    if count <= 0 or (require_unit and not factors) or len(set(factors)) > 1:
        return None
    return count * (factors[0] if factors else 1)


def _parameter_value(field, parameter):
    value = parameter["value"]
    if field != "duration_months" or value == "not_applicable":
        return value
    return _duration_months(
        value,
        parameter.get("unit"),
        require_unit=parameter["name"] == "Срок действия",
    )


def _same_value(field, actual, expected):
    if field == "duration_months":
        months = _duration_months(actual)
        return months is not None and months == _duration_months(expected)
    return actual == expected or str(actual) == str(expected)


def _configuration_matches(offer, variant, row):
    """Every explicit configuration claim needs independent, consistent SKU evidence."""
    catalog = variant.raw_fields.get("commercial_configuration", {})
    bindings = row.get("catalog_bindings", {})
    configuration = offer.get("configuration", {})
    if not all(isinstance(value, dict) for value in (catalog, bindings, configuration)):
        return False
    fields = set(configuration)
    # Omitting identity from both offers must not bypass identity recorded on the SKU.
    fields.update(
        field
        for field in _IDENTITY_FIELDS
        if field in catalog or any(p["name"] in _CONFIG_PARAMS[field] for p in variant.params)
    )
    for field in fields:
        expected = configuration.get(field)
        if not _known(expected):
            return False
        names = (*_CONFIG_PARAMS.get(field, (field,)), bindings.get(field))
        actual = [_parameter_value(field, p) for p in variant.params if p["name"] in names]
        if field in catalog:
            actual.append(catalog[field])
        # No precedence: neither a raw override nor an importer-selected parameter
        # can erase contradictory or unknown canonical SKU evidence.
        if not actual or any(
            not _known(value) or not _same_value(field, value, expected)
            for value in actual
        ):
            return False
    return True


def _catalog_matches(offer, product, variant, row, now):
    # Snapshots must bind to this SKU, not merely agree with each other.
    if not _configuration_matches(offer, variant, row):
        return False
    if "catalog_bindings" in row:
        bindings = row["catalog_bindings"]
        configuration = offer.get("configuration")
        source = offer.get("source")
        if not isinstance(bindings, dict) or not isinstance(configuration, dict):
            return False
        if not isinstance(source, dict):
            return False
        checked = _time(source.get("checked_at"))
        if (
            not checked
            or not timedelta(0) <= now - checked <= timedelta(hours=24)
            or source.get("source_url") != variant.url
            or source.get("status") != "ok"
            or source.get("authorized") is not True
            or offer.get("name") != variant.name
            or not variant.available
            or (
                isinstance(offer["availability"], bool)
                and offer["availability"] != variant.available
            )
        ):
            return False
        for field in (
            "duration_months",
            "devices",
            "users",
            "edition",
            "version",
            "license_type",
            "os",
        ):
            value = configuration.get(field)
            if not _known(value) or not _known(bindings.get(field)):
                return False
            actual = [
                _parameter_value(field, p) for p in variant.params if p["name"] == bindings[field]
            ]
            if len(actual) != 1 or not _same_value(field, actual[0], value):
                return False
            if field == "duration_months":
                if not _same_value(field, offer[field], value):
                    return False
            elif field in {"devices", "users"}:
                if str(offer[field]) != value:
                    return False
        return True
    configuration = variant.raw_fields.get("commercial_configuration", {})
    if not isinstance(configuration, dict):
        return False
    if offer["availability"] == "in_stock" and not variant.available:
        return False
    if isinstance(offer["availability"], bool) and offer["availability"] != variant.available:
        return False
    aliases = {
        **{field: _CONFIG_PARAMS[field] for field in ("duration_months", "devices", "users")},
        "tax": ("tax",),
        "availability": ("availability",),
        "conditions": ("conditions",),
    }
    for field, names in aliases.items():
        # Top-level offer terms need the same agreement as explicit configuration:
        # raw evidence supplements canonical parameters; it cannot override them.
        actual = [_parameter_value(field, p) for p in variant.params if p["name"] in names]
        if field in configuration:
            actual.append(configuration[field])
        expected = offer[field]
        if expected == "not_applicable":
            if (
                field != "duration_months"
                or product.product_type != "электроника"
                or any(value != expected for value in actual)
            ):
                return False
        elif not actual or any(
            (not _known(value) and not (field == "availability" and isinstance(value, bool)))
            or not _same_value(field, value, expected)
            for value in actual
        ):
            return False
    return True


def _complete_conditions(offer):
    """Both evidence paths require the same explicit purchase terms and tax."""
    conditions = offer.get("conditions")
    fields = ("tax", "delivery", "region", "customer", "membership", "quantity", "combinability")
    return (
        isinstance(conditions, dict)
        and all(
            isinstance(conditions.get(field), str) and _known(conditions[field]) for field in fields
        )
        and conditions["tax"] == offer.get("tax")
    )


def badges_for_variant(product, variant, *, promos=(), prices=(), now=None):
    """Validate selected-SKU badges using a timezone-aware injectable clock.

    Comparisons consume importer catalog_bindings and dated own_offer capture,
    or raw_fields.commercial_configuration/exact named SKU parameters binding
    duration_months/devices/users/tax/availability/conditions. Explicit configuration
    fields and top-level terms require all SKU parameters/raw evidence to agree.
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
                "date": _feed_observation_date(product.raw_fields.get("catalog_date"), now),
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
            and timedelta(0) <= now - checked <= timedelta(hours=24)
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
        if not _complete_conditions(own) or not _complete_conditions(competitor):
            continue
        if any(
            own.get(f) != competitor.get(f)
            or not (
                _known(own.get(f))
                or (
                    f == "availability"
                    and isinstance(own.get(f), bool)
                    and type(own.get(f)) is type(competitor.get(f))
                )
                or (
                    f == "duration_months"
                    and own.get(f) == "not_applicable"
                    and product.product_type == "электроника"
                )
            )
            for f in fields
        ):
            continue
        invalid_source = False
        for offer, expected_url in ((own, variant.url), (competitor, row["source_url"])):
            if "source" not in offer:
                continue
            source = offer["source"]
            if not isinstance(source, dict):
                invalid_source = True
                break
            captured = _time(source.get("checked_at"))
            if (
                not captured
                or not timedelta(0) <= now - captured <= timedelta(hours=24)
                or source.get("source_url") != expected_url
                or source.get("status") != "ok"
                or source.get("authorized") is not True
            ):
                invalid_source = True
                break
        if invalid_source:
            continue
        if any(
            (field in own or field in competitor)
            and (own.get(field) != competitor.get(field) or not _known(own.get(field)))
            for field in ("configuration", "name")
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
            or not _catalog_matches(own, product, variant, row, now)
        ):
            continue
        own_decimal = Decimal(str(own["price"]))
        competitor_decimal = Decimal(str(competitor["price"]))
        # Align source decimal places without the ambient context rounding large
        # integer inputs or widely separated exponents during subtraction.
        precision = max(own_decimal.adjusted(), competitor_decimal.adjusted()) - min(
            own_decimal.as_tuple().exponent, competitor_decimal.as_tuple().exponent
        ) + 2
        context = Context(prec=precision)
        savings = context.subtract(competitor_decimal, own_decimal)
        # A float can compare above an integer even when its decimal price does not.
        if savings <= 0:
            continue
        # Preserve JSON numbers; integral savings can retain every digit as int.
        delta = int(savings) if savings == context.to_integral_value(savings) else float(savings)
        if not isfinite(delta) or Decimal(str(delta)) != savings:
            # The public numeric contract cannot carry every exact fraction.
            # Hide unsupported precision rather than contradict the label.
            continue
        amount = format(savings, "f")
        if "." in amount:
            amount = amount.rstrip("0").rstrip(".")
        unit = "₽" if variant.currency in {"RUR", "RUB"} else variant.currency
        badges.append(
            {
                "label": (
                    f"На {checked:%d.%m.%Y} дешевле предложения {row['store']} на {amount} {unit}"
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


def selected_feed_badges(product, variant, *, now=None):
    """At most one dated, available-SKU feed discount; no external evidence work.

    Legacy search badges can preserve a feed price observation with date=None.
    Selection evidence requires usable provenance before making a new display claim.
    """
    if not variant.available or not _public_url(variant.url):
        return []
    return [
        {**badge, "sku": variant.sku}
        for badge in badges_for_variant(product, variant, now=now)
        if badge["evidence_status"] == "feed" and badge["date"] is not None
    ]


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
