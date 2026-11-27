"""Directed, sourced recommendations resolved exclusively against the catalogue."""

import re
from copy import deepcopy
from datetime import UTC, date, datetime

import yaml

from search import project_path
from search.badges import _feed_observation_date, _public_url, load_badges
from search.families import hardware_family_identity
from search.normalize import normalize
from search.understand import _constraints, _entity_text, _purchase_text, is_excluded, understand


def _normalize(value):
    return " ".join(re.findall(r"\w+", value.casefold().replace("ё", "е")))


def _office_suite(product):
    """Recognize suite identities, not apps/add-ons mentioning Office in their names."""
    name = _normalize(product.name)
    family = re.match(
        r"^(?:(?:облачная платформа )?microsoft (?:office|365)|мойофис|р7 офис|"
        r"wps office|libreoffice|"
        r"openoffice|apache openoffice|onlyoffice|softmaker office)(?: |$)",
        name,
    )
    if family is None:
        return False
    # A broad catalogue category includes Word, Project, Visio and management
    # tools too. Only edition/platform/audience qualifiers preserve suite identity.
    qualifiers = {
        "standard", "professional", "plus", "home", "business", "student", "and",
        "for", "mac", "windows", "linux", "apps", "enterprise", "premium", "basic",
        "family", "personal", "open", "value", "e3", "e5", "f3", "ltsc",
        "стандартный", "стандартная", "профессиональный", "профессиональная",
        "сертифицированный", "для", "дома", "домашний", "и", "бизнеса", "учебы",
        "семьи", "персональный", "юридических", "лиц", "образовательных", "учреждений",
        "высших", "настольная", "версия", "корпоративная", "корпоративный",
        "бизнес", "стандарт", "базовый", "премиум",
    }
    return all(token.isdecimal() or token in qualifiers for token in name[family.end():].split())


def _family_context(fragment):
    # The query parser recognizes “for 10 users” and “on Windows”. Treat
    # “for Windows” the same way; unrelated words still have to pass the family guard.
    return _entity_text(re.sub(r"\bfor\b", "on", _purchase_text(fragment)))


def _family_request(query, family):
    """Allow purchase clauses around an explicit family, preserving its name and qualifiers."""
    qualifiers = {
        "pdf",
        "ocr",
        "standard",
        "corporate",
        "business",
        "professional",
        "enterprise",
        "версия",
        "лицензия",
        "для",
        "распознавания",
        "сканирования",
        "редактирования",
        "документов",
        "документы",
        "текста",
        "и",
        "windows",
        "mac",
        "linux",
    }
    for name in (family, family.split(" ", 1)[-1]):
        if not name:
            continue
        before, found, after = f" {query} ".partition(f" {name} ")
        if not found or _family_context(before) not in {
            "", "купить", "нужен", "нужна", "нужно", "ищу", "лицензия на",
        }:
            continue
        suffix = _family_context(after).split()
        if all(token.isdecimal() or token in qualifiers for token in suffix):
            return True
    return False


def _load(directory):
    try:
        data = yaml.safe_load((directory / "relations.yaml").read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError, yaml.YAMLError):
        return {}


def _evidence(row, today):
    try:
        verified = date.fromisoformat(row.get("verified_on", ""))
    except (TypeError, ValueError):
        return False
    return (
        verified <= today
        and _public_url(row.get("source_url"))
        and all(
            isinstance(row.get(k), str) and row[k].strip()
            for k in ("reason", "caveat", "verified_by")
        )
        and row.get("direction") == "source_to_target"
    )


def _variant(product):
    return min(
        product.variants,
        key=lambda v: (
            not v.available,
            v.price is None,
            v.price if v.price is not None else float("inf"),
            v.sku,
        ),
        default=None,
    )


def _compatible(row, source, target, today):
    # Generic platform mentions cannot certify an entire product family. Require
    # selected-SKU bindings and explicit version/platform values on both sides.
    if (
        row.get("compatibility_badge_eligible") is not True
        or row.get("evidence_status") != "verified_matrix"
        or not _public_url(row.get("matrix_url"))
    ):
        return False
    try:
        if date.fromisoformat(row.get("valid_until", "")) < today:
            return False
    except (ValueError, TypeError):
        return False
    for prefix, product in (("source", source), ("target", target)):
        variant = _variant(product)
        if variant is None or row.get(f"{prefix}_sku") != variant.sku:
            return False
        for field, parameter in (
            ("version", "Версия"),
            ("platform", "ОС"),
            ("edition", "Редакция"),
            ("architecture", "Архитектура"),
        ):
            value = row.get(f"{prefix}_{field}")
            actual = [p["value"] for p in variant.params if p["name"] == parameter]
            if not value or actual != [value]:
                return False
    return True


def _catalog_observation(product, now, *, variant=None):
    """Snapshot a product's feed observation, independently of the request date."""
    variant = variant or _variant(product)
    raw_date = product.raw_fields.get("catalog_date")
    return {
        "product_key": product.product_key,
        "sku": variant.sku,
        "url": variant.url,
        "catalog_date": deepcopy(raw_date),
        "date": _feed_observation_date(raw_date, now),
    }


def _card(product, row, templates, directory, now, constraints):
    status = {}
    if row["type"] == "alternative" and constraints:
        # Defer the shared selector import to avoid module import cycles.
        from search.rank import _select_variants

        # Preserve the replacement's own identity, never the source identity.
        identity = {
            key: value for key, value in _constraints(normalize(product.name)).items()
            if key in {"version", "year", "edition", "os"}
        }
        variants, selected_status = _select_variants(product, {**identity, **constraints})
        status = {key: selected_status[key] for key in constraints}
        variant = variants[0] if variants else None
    else:
        variant = _variant(product)
    if variant is None:
        return None
    relation = row["type"]
    reason = row["reason"]
    if row.get("source_status") == "not_in_feed":
        reason = f"{row['source_name']} отсутствует в каталоге. {reason}"
    caveat = row["caveat"]
    if relation == "alternative" and "проверьте" not in caveat.casefold():
        caveat += " Проверьте функции, платформу и лицензию; эквивалентность не подтверждена."
    explanation = f"{reason} {caveat}"
    if status:
        labels = {
            "duration_months": "Срок действия",
            "users": "Число пользователей",
            "devices": "Число устройств",
            "license_type": "Новая лицензия или продление",
        }
        verdicts = {
            "match": "соответствует запросу",
            "conflict": "не соответствует запросу",
            "unknown": "нет подтверждения в данных выбранного варианта",
        }
        explanation += " " + " ".join(
            f"{labels[key]}: {verdicts[value]}." for key, value in status.items()
        )
    provenance = deepcopy(row)
    if row.get("evidence_status") == "catalog_category":
        provenance["catalog_observations"]["target"] = _catalog_observation(
            product, now, variant=variant
        )
    badges = load_badges(product, variant, directory, now=now)
    if relation == "compatible_with":
        badges.append(
            {
                "label": "Совместимость подтверждена для выбранной конфигурации",
                "source": row["matrix_url"],
                "date": row["verified_on"],
                "conditions": dict(row),
            }
        )
    return {
        "product_key": product.product_key,
        "name": product.name,
        "section": "Альтернатива"
        if relation == "alternative"
        else "Совместимо / может понадобиться",
        "explanation": explanation,
        "reason": reason,
        "caveat": caveat,
        "relation": relation,
        "source": row["source_url"],
        "date": row["verified_on"],
        "verified_by": row["verified_by"],
        "evidence_status": row["evidence_status"],
        "compatibility_badge_eligible": relation == "compatible_with",
        "category": deepcopy(row.get("category")),
        "category_ids": list(product.category_ids),
        "score": 1.0,
        "score_components": {"sourced_relation": 1.0},
        "variants": [v.to_dict() for v in product.variants],
        "selected_sku": variant.sku,
        "price": variant.price,
        "url": variant.url,
        "picture": variant.picture or product.picture,
        # Each card owns its evidence, including nested containers shared by
        # loaded relationship rows, templates or badge snapshots.
        "badges": deepcopy(badges),
        "provenance": provenance,
        **({"constraint_status": status} if status else {}),
        "task_templates": deepcopy(templates),
    }


def recommend(query, products, matched_keys, knowledge_dir="knowledge", *, now=None):
    """Return deduplicated related cards, never inventing unavailable source products.

    matched_keys are semantic identities selected by the caller, not its unrelated
    fallback result keys. Templates describe planning workflows, not certification.
    """
    now = now or datetime.now(UTC)
    if now.tzinfo is None:
        raise ValueError("now must be timezone aware")
    directory = project_path(knowledge_dir)
    data = _load(directory)
    catalog = {p.product_key: p for p in products}
    matched = set(matched_keys) & catalog.keys()
    normalized = _normalize(query)
    # Purchase terms can transfer between functional alternatives; identity and
    # platform constraints describe the requested source, not its replacement.
    requested = understand(query, products, directory).constraints
    constraints = {
        key: value for key, value in requested.items()
        if key in {"duration_months", "users", "devices", "license_type"}
    }
    # Only explicit leading product names establish identities here. Understanding
    # owns aliases/typos and passes those identities through matched_keys.
    if not matched and normalized:
        matched = {
            p.product_key
            for p in products
            if _normalize(p.name) == normalized or _normalize(p.name).startswith(normalized + " ")
        }
    rows = []
    for row in data.get("entries", []):
        if not isinstance(row, dict):
            continue
        source, target = row.get("source"), row.get("target")
        if source in matched and source in catalog and target in catalog and target != source:
            rows.append(row)
    for row in data.get("unavailable_source_alternatives", []):
        if not isinstance(row, dict) or row.get("source_status") != "not_in_feed":
            continue
        family = _normalize(row.get("source_name", ""))
        # Keep explicit editions and task qualifiers without accepting incidental
        # compatibility descriptions such as 'plugin for FineReader'.
        family_short = family.split(" ", 1)[-1]
        if _family_request(normalized, family) and row.get("target") in catalog:
            if not any(
                _normalize(p.name) == name or _normalize(p.name).startswith(name + " ")
                for p in products
                for name in (family, family_short)
                if name
            ):
                rows.append(row)
    cards, seen = [], set(matched)
    seen_families = {hardware_family_identity(catalog[key])["key"] for key in matched}
    for row in rows:
        target = row["target"]
        relation = row.get("type")
        identity = hardware_family_identity(catalog[target])
        if (target in seen or identity["key"] in seen_families
                or is_excluded(catalog[target], requested.get("excluded_entities", []))
                or not _evidence(row, now.date())):
            continue
        if relation in {"alternative", "complements"}:
            expected = {"alternative": "functional_alternative", "complements": "task_template"}
            if row.get("evidence_status") != expected[relation]:
                continue
        elif relation == "compatible_with":
            if not _compatible(row, catalog[row["source"]], catalog[target], now.date()):
                continue
        else:
            continue
        templates = [
            dict(t)
            for t in data.get("task_templates", [])
            if isinstance(t, dict) and row.get("id") in t.get("entry_ids", [])
        ]
        card = _card(catalog[target], row, templates, directory, now, constraints)
        if card:
            if identity["proven"]:
                card["family_identity"] = identity
            cards.append(card)
            seen.add(target)
    # Honest category alternatives for a real, unavailable product without a
    # curated replacement. Functional category IDs are kept separate from names.
    # Office categories mix suites, individual apps and administrative add-ons.
    # Guard every source in those categories, including names that are not suites.
    # Resolve IDs from this catalogue rather than depending on fixed feed IDs.
    office_categories = {
        category
        for product in products
        if _office_suite(product) or any(
            "офисные пакеты" in _normalize(label) for label in product.category_path
        )
        for category in product.category_ids
    }
    # Broad Office searches can also match Outlook in a separate mail category.
    # Those incidental sources must not bypass the requested suite scope either.
    office_request = any(set(catalog[key].category_ids) & office_categories for key in matched)
    for key in sorted(matched):
        source = catalog[key]
        if source.available or _variant(source) is None:
            continue
        for product in products:
            identity = hardware_family_identity(product)
            if (
                product.product_key in seen
                or identity["key"] in seen_families
                or is_excluded(product, requested.get("excluded_entities", []))
                or not product.available
                or product.product_type != source.product_type
                or not set(product.category_ids) & set(source.category_ids)
                or _variant(product) is None
                or (office_request and not _office_suite(product))
            ):
                continue
            observations = {
                "source": _catalog_observation(source, now),
                "target": _catalog_observation(product, now),
            }
            observed = observations["source"]["date"]
            # A shared calendar date is supported only when both observations
            # agree. Keep partial/differing evidence without inventing a date.
            if observed != observations["target"]["date"]:
                observed = None
            row = {
                "type": "alternative",
                "source": key,
                "target": product.product_key,
                "source_url": observations["source"]["url"],
                "verified_on": observed,
                "catalog_observations": observations,
                "verified_by": "catalog",
                "evidence_status": "catalog_category",
                "category": source.category_ids,
                "reason": f"{source.name} недоступен; вариант из той же бизнес-категории.",
                "caveat": (
                    "Проверьте функции, платформу и лицензию; эквивалентность не подтверждена."
                ),
            }
            if observed is None:
                row["caveat"] += " Дата общего наблюдения каталога неизвестна."
            card = _card(product, row, [], directory, now, constraints)
            if card:
                if identity["proven"]:
                    card["family_identity"] = identity
                cards.append(card)
                seen.add(product.product_key)
    # Validate each candidate first. An earlier conflicting configuration must
    # not consume the family slot ahead of a later matching selected SKU.
    from search.rank import _configuration_match

    families = {}
    for card in cards:
        key = card.get("family_identity", {}).get("key", card["product_key"])
        status = card.get("constraint_status", {})
        priority = (
            -sum(v == "conflict" for v in status.values()),
            -sum(v == "unknown" for v in status.values()),
            _configuration_match(catalog[card["product_key"]], card["selected_sku"], query)
            if "family_identity" in card else 0,
        )
        if key not in families or priority > families[key][0]:
            families[key] = (priority, card)
    return [card for _, card in families.values()]
