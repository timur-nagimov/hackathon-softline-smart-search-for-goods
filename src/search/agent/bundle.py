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
from search.normalize import lemmas, normalize
from search.rank import _constraint_status, _entity_match
from search.recommend import recommend
from search.understand import (
    _constraints,
    _semantic_member,
    _vendor_forms,
    _vendor_key,
    is_excluded,
    understand,
)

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
# Semantic role vocabulary, independent of catalogue brands and identities.
_ROLE_ALIASES = {
    "хранилище": ("storage",),
    "носитель ключа": ("токен", "token", "tokens", "key carrier"),
    "криптопровайдер": ("csp", "crypto provider"),
    "СЗИ": ("криптопровайдер", "csp", "электронная подпись", "подпись"),
    "защита": ("антивирус", "antivirus", "protection"),
}
_WORKPLACE_TASK = r"рабоч\w* мест\w*|\bworkplace\b"
_CATEGORY_HINTS = {
    "workplace": r"операционн\w* систем\w*|офисн\w* (?:по|программ\w*)",
    "backup_storage": _HINTS["backup_storage"],
    "remote_access": _HINTS["remote_access"],
    "signing": _HINTS["signing"],
    "vulnerability_protection": _HINTS["vulnerability_protection"],
}


def _primary_task(query):
    """The leading task noun/action takes priority over retrieved companion keys."""
    matches = []
    for key, pattern in _HINTS.items():
        match = re.search(_WORKPLACE_TASK if key == "workplace" else pattern, query)
        if match:
            matches.append((match.start(), key))
    return min(matches)[1] if matches else None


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
    return any(_vendor_key(name) in forms or (
        "kaspersky" in forms and re.fullmatch(r"касперск(?:ий|ого|ая)", normalize(name))
    ) for name in names)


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


def _declined_roles(query, roles, catalog):
    """Keep the template base; interpret explicit companion ownership/refusal locally.

    Templates currently order the required base first, as in anchor selection below.
    Do not let a refusal in a neighbouring clause apply to an unrelated role.
    Ambiguous or explicitly missing components remain candidates.
    """
    aliases = {}
    for role in roles:
        name = role["role"]
        words = [name, *_ROLE_ALIASES.get(name, ())]
        words += [key.replace("_", " ") for key, label in _ROLE_NAMES.items() if label == name]
        for key in role["product_keys"]:
            if key not in catalog:
                continue
            title = normalize(catalog[key].name)
            words.append(title)
            # A buyer may name the product without its edition suffix. Shared
            # vendor prefixes match several roles and are kept as ambiguous.
            prefix = title.split()[0] if title else ""
            if len(prefix) >= 4:
                words.append(prefix)
        aliases[name] = {lemmas(word) for word in words}
    declined, requested = set(), set()
    # An ownership question is not evidence of ownership. Retain sentence
    # punctuation until questions have been excluded, then interpret clauses.
    clauses = [clause for sentence in re.findall(r"[^.!?;\n]+[.!?;\n]?", query.casefold())
               if not sentence.rstrip().endswith("?")
               for clause in re.split(
                   r"[,.;\n]|\b(?:но|а|but|and|и)\b|(?=\b(?:без|without)\b)", sentence)]
    previous = set()
    for clause in clauses:
        text = " " + lemmas(clause) + " "
        mentioned = {name for name, words in aliases.items()
                     if any(" " + word + " " in text for word in words)}
        if not mentioned and re.search(
                r"\b(?:нужно|нужный|need|want) (?:новый|new|another)\b", text):
            requested.update(previous)
        if mentioned:
            previous = mentioned
        if len(mentioned) != 1:
            continue
        # Absence is a request to fill a gap, not a reason to omit a component.
        if re.search(r"\b(?:нет|не хватать|не иметь|не быть|еще не|пока не)\b|"
                     r"\b(?:don t|do not|not) (?:already )?(?:have|own)\b|"
                     r"\b(?:no|without) .*(?:yet|available)\b", text):
            requested.update(mentioned)
            continue
        name = next(iter(mentioned))
        role_words = "(?:" + "|".join(re.escape(word) for word in aliases[name]) + ")"
        # Refusal must govern the role itself. "Don't want to overpay for
        # storage" describes a price preference, not a refusal of storage.
        modifiers = r"(?:(?:a|an|the|new|another|additional|новый|еще|один|подходящий) )*"
        object_words = modifiers + role_words
        refusal = (
            rf"\b(?:не (?:хотеть|нужно|нужный|требоваться)|"
            rf"(?:don t|do not) (?:need|want)) "
            rf"(?:(?:купить|покупать|(?:to )?buy) )?{object_words}\b|"
            rf"\b{role_words} (?:is |are )?(?:не (?:нужно|нужный|требоваться)|"
            rf"not (?:needed|required))\b|"
            rf"\b{role_words} (?:покупать )?не надо\b|"
            rf"\bне надо (?:покупать )?{object_words}\b|"
            rf"\bno {object_words} (?:is )?(?:needed|required)\b"
        )
        # Bare "without storage" declines a component. A longer clause can
        # instead explain why it is indispensable ("without it ... useless").
        bare_without = re.fullmatch(
            rf"\s*(?:без|without) {object_words}(?: please)?\s*", text
        )
        ownership = (
            rf"\b(?:уже )?(?:есть|иметься) {object_words}\b|"
            rf"\b{role_words} (?:уже )?(?:есть|иметься|располагать)\b|"
            rf"\b{role_words} (?:is )?already in place\b|"
            r"\bуже (?:купить|приобрести)\b|\balready (?:have|own)\b"
        )
        if bare_without or re.search(refusal, text) or re.search(ownership, text):
            declined.update(mentioned)
        elif re.search(r"\b(?:нужно|нужный|требоваться|купить|need|want|buy)\b", text):
            requested.update(mentioned)
    return [role["role"] for role in roles[1:]
            if role["role"] in declined - requested and role.get("required") is not True]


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
    query = normalize(record.query)
    primary_task = _primary_task(query)
    windows_anchors = [k for k in anchors if catalog[k].product_type == "софт"
                       and _semantic_member("windows-os", catalog[k])]
    wants_windows = record.constraints.os == "Windows" or (
        record.constraints.os is None and bool(windows_anchors)
    )
    if wants_windows:
        # Use the core's OS identity semantics, never a substring in an app name.
        anchors = windows_anchors or [p.product_key for p in products
                                     if p.product_type == "софт"
                                     and _semantic_member("windows-os", p)]
    candidates = []
    for template in templates:
        roles = template.get("roles", [])
        if not isinstance(roles, list):
            continue
        roles = [r for r in roles if isinstance(r, dict) and _evidence(r, now.date())]
        if not roles:
            continue
        category_match = category in {
            normalize(c) for c in template.get("trigger_categories", []) if isinstance(c, str)
        } or bool(re.search(_CATEGORY_HINTS.get(template.get("id"), r"(?!)"), category))
        anchor_match = any(key in r["product_keys"] for key in anchors for r in roles)
        hint = bool(re.search(_HINTS.get(template.get("id"), r"(?!)"),
                              query + " " + category))
        if template.get("id") == "workplace" and not re.search(r"рабоч\w* мест|workplace", query):
            if any(re.search(pattern, query) for key, pattern in _HINTS.items()
                   if key != "workplace"):
                hint = False
        candidates.append((template.get("id") == primary_task, bool(category_match),
                           anchor_match, hint, template, roles))
    # Explicit task/category beats incidental mentions of supporting components.
    candidates.sort(key=lambda row: row[:4], reverse=True)
    related = recommend("", products, anchors, directory, now=now) if anchors else []
    for task_match, category_match, anchor_match, hint, template, roles in candidates:
        template_id = template.get("id")
        relation_roles = _relation_roles(related, template_id)
        if not (task_match or category_match or anchor_match or hint or relation_roles):
            continue
        if template_id == "workplace" and re.search(r"сервер|server", query + " " + category):
            continue
        # The curated workplace roles are Astra-specific. A Windows workplace
        # consumes its own directed F4 relations rather than mixing in Astra.
        windows_workplace = template_id == "workplace" and wants_windows
        if windows_workplace:
            if not relation_roles:
                continue
            bases = []
            sources = {c["provenance"]["source"] for c in related
                       if c["relation"] == "complements"}
            for key in anchors:
                product = catalog[key]
                if key not in sources or not _semantic_member("windows-os", product):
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
        elif template_id == "workplace" and re.search(
                r"\b(?:альт|alt linux|ред ос|ubuntu|убунту)\b", query):
            # This plan has an Astra base, not a licence for another named OS.
            return []
        else:
            # Curated roles win; relations may supply missing F4 roles.
            labels = {r["role"] for r in roles}
            roles = roles + [r for r in relation_roles if r["role"] not in labels]
        if record.intent == "task":
            # Category-selected first role is the anchor for an anchorless task.
            bases = [key for key in roles[0]["product_keys"] if key in catalog]
            anchors = [key for key in anchors if key in bases] or bases[:1]
        component_record = record
        if template_id == "workplace":
            component_record = replace(record, constraints=replace(
                record.constraints, os="Windows" if windows_workplace else "Astra Linux"
            ))
        workstation = template_id == "workplace" or bool(re.search(
            r"рабоч\w* станц\w*|\bworkstations?\b|\bпк\b", query
        ))
        remaining = record.constraints.budget_rub
        result, seen, filled_roles = [], set(), set()
        omitted = _declined_roles(record.query, roles, catalog)
        for role in roles:
            if not _evidence(role, now.date()) or role["role"] in filled_roles:
                continue
            if role["role"] in omitted:
                continue
            # CSP is optional signing crypto, never a general NSD/VPN control.
            if role["role"] == "СЗИ" and re.search(
                    r"\bvpn\b|\bнсд\b|без подпис\w*|подпис\w* не нуж\w*", query):
                continue
            if (template_id == "remote_access" and role["role"] == "защита"
                    and record.constraints.os in {"Astra Linux", "Linux", "РЕД ОС"}):
                continue
            keys = sorted(role["product_keys"], key=lambda k: not (
                k in catalog and _vendor_matches(catalog[k], record.vendors_include)
            ))
            for key in keys:
                product = catalog.get(key)
                if (product is None or key in seen
                        or _vendor_matches(product, record.vendors_exclude)
                        or is_excluded(product, extracted.get("excluded_entities", []))):
                    continue
                # Preferred vendors order alternatives within a role; a mixed
                # kit still needs its OS/base from another vendor. Exclusions
                # remain hard constraints for every component.
                identity = bool(anchors and key == anchors[0])
                if record.family:
                    identity = _entity_match(product, {"kind": "product", "family": record.family})
                bounded = replace(component_record, constraints=replace(
                    component_record.constraints, budget_rub=remaining
                ))
                selected = _select(product, bounded, identity=identity, workplace=workstation)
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
                if remaining is not None and variant.price is not None:
                    remaining -= variant.price
                break
            if len(result) >= limit:
                break
        if record.constraints.budget_rub is not None and any(c["price"] is None for c in result):
            for card in result:
                card["caveat"] += " Бюджет комплекта не подтверждён: есть цена по запросу."
        if result and omitted:
            result[0]["applicability_limits"] += (
                " Не добавлены роли: " + ", ".join(dict.fromkeys(omitted))
                + " — по запросу уже есть или не нужны."
            )
        return result
    return []
