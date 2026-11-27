"""Source-grounded task plans, with selected-SKU checks and commercial evidence."""

import re
from copy import deepcopy
from dataclasses import replace
from datetime import UTC, date, datetime
from urllib.parse import unquote, urlsplit

import yaml

from search import project_path
from search.agent.contracts import TaskRecord
from search.badges import _feed_observation_date, _public_url, load_badges
from search.normalize import normalize
from search.rank import _constraint_status, _entity_match
from search.recommend import recommend
from search.understand import _constraints, _vendor_forms, _vendor_key, is_excluded, understand

_HINTS = {
    "workplace": r"рабоч\w* мест\w*|\b(?:workplace|astra|астра)\b",
    "signing": r"подпис\w*|криптопро|cryptopro|рутокен|rutoken",
    "remote_access": r"удален\w* (?:доступ\w*|поддерж\w*)|remote access|rudesktop",
    "backup_storage": r"бэкап\w*|backup|резервн\w* коп\w*|хранилищ\w*",
    "vulnerability_protection": r"уязвим\w*|сканер вс|сканер-вс|maxpatrol|endpoint protection",
}
_ROLE_NAMES = {
    "office": "офис", "endpoint_protection": "защита", "backup": "резервное копирование",
    "signature_token": "носитель ключа", "remote_access": "удалённый доступ",
    "storage": "хранилище",
}


def _templates(directory):
    try:
        data = yaml.safe_load((directory / "bundle_templates.yaml").read_text(encoding="utf-8"))
    except (OSError, ValueError, yaml.YAMLError):
        return []
    if not isinstance(data, dict) or data.get("schema_version") != 1:
        return []
    rows = data.get("templates", [])
    return [row for row in rows if isinstance(row, dict)] if isinstance(rows, list) else []


def _evidence(role, today):
    try:
        observed = date.fromisoformat(role.get("date", ""))
    except (ValueError, TypeError):
        return False
    return (
        observed <= today and _public_url(role.get("source"))
        and all(isinstance(role.get(k), str) and role[k].strip()
                for k in ("role", "why_together", "caveat"))
        and role.get("compatibility") in {"check_required", "verified"}
        and isinstance(role.get("product_keys"), list)
        and all(isinstance(key, str) for key in role["product_keys"])
    )


def _vendor_matches(product, names):
    forms = {_vendor_key(form) for form in _vendor_forms(product)}
    # vendorUrl is a catalogue-supplied vendor page. Its Softline slug also
    # supplies the English spelling when the raw vendor name is Cyrillic.
    page = urlsplit(product.vendor_url or "")
    if page.scheme in {"http", "https"} and page.hostname == "store.softline.ru":
        forms.add(_vendor_key(unquote(page.path.strip("/"))))
    return any(_vendor_key(name) in forms for name in names)


def _checks(variant, constraints):
    status = _constraint_status(variant, constraints)
    title = normalize(variant.name)
    windows_title = "windows" in title and not re.search(r"linux|линукс|astra|астра", title)
    if windows_title and constraints.get("os") in (["Astra Linux"], ["Linux"], ["РЕД ОС"]):
        status["os"] = "conflict"
    # Generic Linux evidence does not certify an Astra build, but neither does
    # it contradict Astra. Explicit Windows-only SKUs still conflict.
    if constraints.get("os") == ["Astra Linux"] and status.get("os") == "conflict":
        linux = _constraint_status(variant, {"os": ["Linux"]})
        if linux["os"] == "match" and not windows_title:
            status["os"] = "unknown"
    return status


def _select(product, record, *, identity=False, workplace=False):
    constraints = {
        key: value for key, value in record.constraints.to_dict().items()
        if value is not None and key != "budget_rub"
    }
    if "os" in constraints:
        constraints["os"] = _constraints(normalize(constraints["os"])).get(
            "os", [constraints["os"]]
        )
    # Identity belongs to the requested anchor, never to its other components.
    # Each component also retains its own catalogue version/edition identity.
    own = _constraints(normalize(product.name))
    constraints.update({k: v for k, v in own.items() if k in {"version", "year", "edition"}})
    if identity:
        constraints.update({k: v for k in ("version", "edition")
                            if (v := getattr(record, k)) is not None})
    if record.intent == "task":
        constraints.setdefault("license_type", "new")
    eligible = []
    for variant in product.variants:
        if not variant.available:
            continue
        text = normalize(" ".join([variant.name, variant.description] + [
            p["value"] for p in variant.params if normalize(p["name"]) == "тип лицензии"
        ]))
        # A ready-made component is not distribution media, technical support
        # or an upgrade that requires a separately owned licence.
        if re.search(r"техподдерж|техническ\w* поддерж|сертификат поддержки|"
                     r"дистрибутив|обновлен|upgrade|cross.grade|миграц", text):
            continue
        organization = " ".join(normalize(p["value"]) for p in variant.params
                                if normalize(p["name"]) == "тип организации")
        if (re.search(r"образоват|учебн", organization + " " + text)
                and not re.search(r"образоват|учебн|школ|вуз", normalize(record.query))):
            continue
        if workplace:
            purpose = " ".join(normalize(p["value"]) for p in variant.params
                               if normalize(p["name"]) == "назначение")
            if re.search(r"сервер|server|виртуализац|vmware|hyper v",
                         purpose or normalize(variant.name)):
                continue
        status = _checks(variant, constraints)
        if "conflict" in status.values():
            continue
        if (record.constraints.budget_rub is not None and variant.price is not None
                and variant.price > record.constraints.budget_rub):
            continue
        eligible.append((variant, status))
    eligible.sort(key=lambda item: (
        list(item[1].values()).count("unknown"), item[0].price is None,
        item[0].price if item[0].price is not None else float("inf"), item[0].sku,
    ))
    return eligible[0] if eligible else None


def _relation_roles(cards, template_id):
    """Reuse the core's directed, validated complement edges and their sources."""
    roles = []
    for card in cards:
        if (card["relation"] != "complements" or not any(
                t.get("id") == template_id for t in card["task_templates"])):
            continue
        roles.append({
            "role": _ROLE_NAMES.get(card["category"], card["category"]),
            "product_keys": [card["product_key"]], "why_together": card["reason"],
            "source": card["source"], "date": card["date"],
            "caveat": card["caveat"], "compatibility": "check_required",
        })
    return roles


def build_bundle(record: TaskRecord, anchor_keys: list[str], products,
                 knowledge_dir="knowledge", *, limit=5) -> list[dict]:
    """Return a proposed kit of real, distinct products, at most one per role.

    Cards include nullable numeric ``price``, SKU id, ``checks`` (match/unknown),
    dated source, caveats and badges from ``badges.py``. Unknown metadata remains
    visible; no plan certifies compatibility. Anchors can appear once in the kit
    (the caller's result cards and this separate plan may share an identity).
    No eligible role is padded, and absent templates simply yield no kit.
    """
    if limit <= 0 or record.intent == "nonsense":
        return []
    directory = project_path(knowledge_dir)
    templates = _templates(directory)
    if not templates:
        return []
    products = list(products)
    catalog = {p.product_key: p for p in products}
    now = datetime.now(UTC)
    anchors = list(dict.fromkeys(key for key in anchor_keys if key in catalog))
    interpretation = understand(record.query, products, directory)
    # Direct callers can omit parsed fields; preserve explicit record values.
    extracted = interpretation.constraints
    values = record.constraints.to_dict()
    for key, value in values.items():
        if value is None and key in extracted:
            found = extracted[key]
            values[key] = found[0] if key == "os" and isinstance(found, list) else found
    record = replace(record, constraints=type(record.constraints)(**values))
    if not anchors:
        anchors = [p.product_key for p in products if any(
            entity.get("kind") == "product" and _entity_match(p, entity)
            for entity in interpretation.entities
        )]
    category = normalize((record.category or "").removeprefix("category:"))
    categories = {category}
    if category:
        categories.update(normalize(entity["semantic_category"]) for entity in understand(
            record.category, products, directory
        ).entities if entity.get("semantic_category"))
    query = normalize(record.query)
    if not anchors and record.constraints.os == "Windows" and re.search(
            _HINTS["workplace"], query + " " + category):
        windows = understand("windows", products, directory)
        possible = [p.product_key for p in products if any(
            _entity_match(p, entity) for entity in windows.entities
        ) and _select(p, record, identity=True, workplace=True)]
        linked = recommend("", products, possible, directory, now=now) if possible else []
        sources = {card["provenance"]["source"] for card in linked
                   if card["relation"] == "complements"}
        anchors = [key for key in possible if key in sources][:1]
    candidates = []
    for template in templates:
        roles = template.get("roles", [])
        if not isinstance(roles, list):
            continue
        roles = [r for r in roles if isinstance(r, dict) and _evidence(r, now.date())]
        if not roles:
            continue
        category_match = bool(categories & {
            normalize(c) for c in template.get("trigger_categories", []) if isinstance(c, str)
        })
        anchor_match = any(key in r["product_keys"] for key in anchors for r in roles)
        hint = bool(re.search(_HINTS.get(template.get("id"), r"(?!)"),
                              query + " " + category))
        if template.get("id") == "workplace" and not re.search(r"рабоч\w* мест|workplace", query):
            if any(re.search(pattern, query) for key, pattern in _HINTS.items()
                   if key != "workplace"):
                hint = False
        candidates.append((bool(category_match), anchor_match, hint, template, roles))
    # Explicit task/category beats incidental mentions of supporting components.
    candidates.sort(key=lambda row: row[:3], reverse=True)
    related = recommend("", products, anchors, directory, now=now) if anchors else []
    for category_match, anchor_match, hint, template, roles in candidates:
        template_id = template.get("id")
        relation_roles = _relation_roles(related, template_id)
        if not (category_match or anchor_match or hint or relation_roles):
            continue
        if template_id == "workplace" and re.search(r"сервер|server", query + " " + category):
            continue
        # The curated workplace roles are Astra-specific. A Windows workplace
        # consumes its own directed F4 relations rather than mixing in Astra.
        windows_workplace = template_id == "workplace" and (
            record.constraints.os == "Windows" or any(
                "windows" in normalize(catalog[k].name) for k in anchors
            )
        )
        if windows_workplace:
            if not relation_roles:
                continue
            bases = []
            for key in anchors:
                product = catalog[key]
                if "windows" not in normalize(product.name):
                    continue
                selected = _select(product, record, identity=True, workplace=True)
                if selected:
                    variant, _ = selected
                    bases.append({
                        "role": "основа", "product_keys": [key],
                        "why_together": "Операционная система — основа рабочего места.",
                        "source": variant.url,
                        "date": _feed_observation_date(product.raw_fields.get("catalog_date"), now),
                        "compatibility": "check_required",
                        "caveat": "Проверьте редакцию Windows, права и число устройств.",
                    })
            roles = bases + relation_roles
        elif template_id == "workplace" and record.constraints.os not in {
            None, "Astra Linux", "Linux",
        }:
            continue
        else:
            # Curated roles win; relations may supply missing F4 roles.
            labels = {r["role"] for r in roles}
            roles = roles + [r for r in relation_roles if r["role"] not in labels]
        if not anchors and record.intent == "task":
            # Category-selected first role is the anchor for an anchorless task.
            anchors = [key for key in roles[0]["product_keys"] if key in catalog][:1]
        result, seen, filled_roles = [], set(), set()
        for role in roles:
            if not _evidence(role, now.date()) or role["role"] in filled_roles:
                continue
            # CSP is optional signing crypto, never a general NSD/VPN control.
            if role["role"] == "СЗИ" and re.search(
                    r"\bvpn\b|\bнсд\b|без подпис\w*|подпис\w* не нуж\w*", query):
                continue
            if (template_id == "remote_access" and role["role"] == "защита"
                    and record.constraints.os in {"Astra Linux", "Linux", "РЕД ОС"}):
                continue
            for key in role["product_keys"]:
                product = catalog.get(key)
                if (product is None or key in seen
                        or _vendor_matches(product, record.vendors_exclude)
                        or is_excluded(product, extracted.get("excluded_entities", []))):
                    continue
                # Vendor inclusion scopes the anchor; complements can have their
                # own vendors. Exclusions apply to every component.
                if (key in anchors and record.vendors_include
                        and not _vendor_matches(product, record.vendors_include)):
                    continue
                identity = bool(anchors and key == anchors[0])
                if record.family:
                    identity = _entity_match(product, {"kind": "product", "family": record.family})
                selected = _select(product, record, identity=identity,
                                   workplace=template_id == "workplace")
                if selected is None:
                    continue
                variant, status = selected
                unknown = [k for k, verdict in status.items() if verdict == "unknown"]
                caveat = role["caveat"] + " Совместимость выбранной конфигурации требует проверки."
                if unknown:
                    caveat += " Нет подтверждения условий: " + ", ".join(unknown) + "."
                result.append({
                    "product_key": key, "title": product.name, "role": role["role"],
                    "why_together": role["why_together"], "source": role["source"],
                    "date": role["date"], "selected_sku": variant.sku, "price": variant.price,
                    "url": variant.url, "badges": deepcopy(load_badges(
                        product, variant, directory, now=now)),
                    "checks": status, "compatibility": "check_required", "caveat": caveat,
                    "compatibility_badge_eligible": False, "template_id": template_id,
                    "template_title": "Рабочее место Windows" if windows_workplace
                    else template.get("title", ""),
                    "applicability_limits": "Проверьте права и конфигурацию каждого компонента."
                    if windows_workplace else template.get("applicability_limits", ""),
                    "section": "Может понадобиться для задачи",
                })
                seen.add(key)
                filled_roles.add(role["role"])
                break
            if len(result) >= limit:
                break
        return result
    return []
