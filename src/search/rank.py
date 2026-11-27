"""Explainable offline product ranking, with honest catalogue fallback cards.

Entity identity dominates retrieval; SKU constraints are evaluated independently of
identity. Fallback never contributes to ``relevant_count`` or claims a relation.
Every product is scored as a light record; full cards are built only for the
returned family representatives (docs/rank-lazy-cards.md).
"""

import re
import sqlite3
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import NamedTuple

from search.families import hardware_family_identity
from search.knowledge import evidence, load_knowledge
from search.models import Product, QueryUnderstanding, Variant
from search.normalize import compact, lemmas, normalize
from search.router_scope import router_evidence
from search.understand import is_excluded, positive_query, understand

_POPULAR = "Популярное в категории"
_EXACT = "Точное совпадение"
_STOP = {"купить", "для", "на", "нужный", "по", "лицензия", "цена"}
_ACCESSORY = re.compile(
    r"шасси|chassis|рейк|направляющ\w*|блок питания|сетевая карта|"
    r"комплект|модуль памяти|оперативная память|памят\w*|процессор|кабель|адаптер|кулер"
)
_SERVER = re.compile(
    r"^(?:(?:rack|tower|стоечный|напольный) )?"
    r"(?:сервер|микросервер|server|microserver|superserver)\b"
)
# Commercial offer roles, not product identities or new/renewal entitlement.
# Explicit title evidence wins over a generic feed label such as «Полная версия».
_SOFTWARE_ADDONS = {
    "connection": r"\b(?:additional (?:concurrent )?connections?|дополнительн\w* подключени\w*)\b",
    "user": r"\b(?:additional users?|дополнительн\w* пользовател\w*)\b",
    "device": r"\b(?:additional (?:managed )?devices?|дополнительн\w* устройств\w*)\b",
    "ip": r"\b(?:additional ip(?: addresses?)?|дополнительн\w* ip(?: адрес\w*)?)\b",
    "seat": r"\b(?:additional seats?|дополнительн\w* рабоч\w* мест\w*)\b",
    "licence": r"\b(?:additional licen[cs]es?|дополнительн\w* лицензи\w*)\b",
    "namespace": r"\b(?:custom namespace|namespace|пространств\w* имен)\b",
    "upgrade": r"\b(?:upgrade(?: only)?|только обновлени\w*)\b",
    "addon": r"\b(?:add on|addon|дополнени[еяй])\b",
}
_MECHANISMS = {
    "exact": "точному названию",
    "alias": "алиасу",
    "slang": "алиасу (жаргон)",
    "normalization": "нормализации / алиасу",
    "morphology": "морфологии",
    "layout": "исправлению раскладки",
    "translit": "транслитерации (транслит)",
    "typo": "исправлению опечатки",
    "former_name": "бывшему названию",
}
# Identity tiers stay apart under constraint penalties.
_TIERS = {
    "exact": 1000,
    "alias": 800,
    "slang": 800,
    "normalization": 800,
    "morphology": 780,
    "layout": 780,
    "translit": 760,
    "former_name": 720,
    "typo": 600,
}
_FALLBACK_REASON = (
    "Резервная подборка каталога; совпадение не подтверждено; данных о продажах нет."
)


def _complete_server(product: Product) -> bool:
    name = normalize(product.name)
    return bool(
        product.product_type == "электроника"
        and _SERVER.search(name)
        and not _ACCESSORY.search(name)
        and not re.search(r"рабочая станция|workstation|опци\w*|\boptions?\b", name)
    )


@lru_cache(maxsize=131072)
def _words(text: str) -> frozenset[str]:
    return frozenset(lemmas(text).split())


def _fts(query: str, index_dir: str | Path | None) -> tuple[dict[str, float], set[str]]:
    """Read built weighted BM25, quoting tokens so input is never FTS syntax."""
    if index_dir is None or not normalize(query):
        return {}, set()
    path = Path(index_dir) / "search.sqlite3"
    if not path.is_file():
        # JSON-only catalogues still support the documented in-memory engine.
        # Never create an empty SQLite file or claim an indexed BM25 contribution.
        return {}, set()
    terms = ['"' + token + '"' for token in normalize(query).split() if token not in _STOP]
    if not terms:
        return {}, set()
    expression = " OR ".join(terms)
    with sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True) as db:
        rows = db.execute(
            "SELECT product_key, bm25(products_fts,0,10,5,3,2,1) "
            "FROM products_fts WHERE products_fts MATCH ? ORDER BY 2 LIMIT 300",
            (expression,),
        ).fetchall()
        # Partial BM25 hits remain score evidence for an entity already identified.
        # Only complete text matches can introduce a candidate by themselves: a
        # shorter indexed alias cannot swallow a missing explicit edition suffix.
        complete = {
            row[0]
            for row in db.execute(
                "SELECT product_key FROM products_fts WHERE products_fts MATCH ? LIMIT 300",
                (" AND ".join(terms),),
            )
        }
    # Bounded BM25 contribution cannot overtake a higher identity tier.
    return {key: 20 * (-score / (1 + abs(score))) for key, score in rows}, complete


@lru_cache(maxsize=4096)
def _field_matches(name: str, pattern: str) -> bool:
    # A few hundred parameter names recur across every SKU of the catalogue.
    return bool(re.search(pattern, normalize(name)))


def _values(variant: Variant, pattern: str) -> str:
    return " ".join([
        normalize(p["value"] + " " + (p.get("unit") or ""))
        for p in variant.params
        if _field_matches(p["name"], pattern)
    ])


def _sku_identity_title(name: str) -> str:
    """Exclude qualified compatibility targets, retaining other identity clauses."""
    platform = (
        r"astra(?:\s+linux)?|астра(?:\s+линукс)?|linux|линукс\w*|"
        r"(?:microsoft\s+)?windows|винд\w*|macos|mac\s+os|android|андроид\w*|ред\s+ос"
    )
    # Work before normalization so clause punctuation can preserve a subsequent
    # repeated product identity. An unqualified OS name is still a product name:
    # e.g. Windows Server 2025 must retain its own year. Ordinary edition phrases
    # such as "для дома и бизнеса" are not compatibility qualifiers.
    name = re.sub(
        rf"\b(?:(?:совместим\w*\s+с|compatible\s+with)\s+|"
        rf"(?:для|под|на|for|on|under)\s+(?:{platform})\b)[^,;()\n]*",
        " ",
        name,
        flags=re.I,
    )
    # Once a title has stated its identity number, a qualified target belongs to
    # the following clause even when that platform is absent from our vocabulary.
    # Preserve all identity numbers before it and all independently separated clauses.
    name = re.sub(
        r"(\b(?:\d+[.,]\d+(?:[.,]\d+)*|20\d{2}|"
        r"(?:версия|версии|version)\s+\d+)\b[^,;()\n]*?)"
        r"\s+(?:для|под|на|for|on|under)\s+[^,;()\n]*",
        r"\1",
        name,
        flags=re.I,
    )
    return normalize(name)


def _edition_status(text: str, requested: str) -> str:
    observed = set(re.findall(r"\b\w+ edition\b", normalize(text)))
    requested = normalize(requested)
    if observed == {requested}:
        return "match"
    if observed and requested not in observed:
        return "conflict"
    # No edition, an abbreviation, or a transition mentioning multiple editions
    # cannot prove that the requested edition is the one being purchased.
    return "unknown"


def _variant_edition(variant: Variant, requested: str) -> str:
    return _edition_status(_values(variant, r"редакц|edition") or variant.name, requested)


def _product_edition(product: Product, requested: str) -> str:
    identity = _edition_status(product.name, requested)
    variants = [_variant_edition(v, requested) for v in product.variants]
    if identity == "conflict" or (variants and all(value == "conflict" for value in variants)):
        return "conflict"
    if identity == "match" or "match" in variants:
        return "match"
    return "unknown"


def _capacity(variant: Variant, key: str) -> tuple[int, int] | None:
    """Intersect independent assertions; only explicit syntax proves a range.

    Preserve raw values until parsing: normalization erases range separators and
    decimal punctuation. Disjoint evidence returns low > high, so the shared
    constraint validator reports conflict for every requested count.
    """
    units = (
        r"пользовател(?:ь|я|ей|и)|users?|человек(?:а)?"
        if key == "users"
        else r"устройств(?:о|а)?|уз(?:ел|ла|лов|лы)|devices?|пк|компьютер(?:а|ов|ы)?|pcs?"
    )
    title_units = (
        r"пользовател\w*|users?|человек\w*"
        if key == "users"
        else r"компьютер\w*|устройств\w*|узл\w*|узел|devices?|пк|pcs?"
    )
    fields = r"пользовател|users?|человек" if key == "users" else (
        r"устройств|узл|devices?|пк|компьютер|\bpcs?\b"
    )
    count = r"(?:(от|до)\s+)?(\d+)(?:\s*(?:[-–—]|до)\s*(\d+))?"
    capacities = []

    def remember(match, upper_bound=False):
        low = int(match[2])
        high = int(match[3]) if match[3] else low
        if low <= 0:
            return
        if not match[3] and (match[1] == "до" or upper_bound):
            low = 1
        capacities.append((low, high))

    for p in variant.params:
        name = normalize(p["name"])
        if not re.search(fields, name):
            continue
        # A mismatched physical unit cannot establish a seat/device count.
        unit = (p.get("unit") or "").casefold().strip()
        if unit and not re.fullmatch(rf"(?:{units}|шт)\.?", unit):
            continue
        match = re.fullmatch(
            rf"{count}(?:\s*(?:{units}|шт)\.?)?", p["value"].casefold().strip()
        )
        if match:
            remember(match, "до" in name.split())

    # Each title statement is independent, including title-versus-param proof.
    for match in re.finditer(
        rf"(?<![\w.,+/\-–—]){count}[\W_]*(?:{title_units})\b", variant.name.casefold()
    ):
        remember(match)

    # Field punctuation separates the characteristic from its explicit range.
    # Keep numeric boundaries raw: normalizing the whole description can erase
    # a negative sign or a leading decimal separator and manufacture a count.
    for low, high in re.findall(
        rf"(?:{title_units})[\W_]+от\s+(\d+)\s+до\s+(\d+)", variant.description.casefold()
    ):
        if int(low) > 0:
            capacities.append((int(low), int(high)))

    if key == "users":
        # A combined licence explicitly covers both users and PCs/devices.
        for number in re.findall(
            r"(?<![\w.])(\d+) пк мобильных устройств пользователей\b", normalize(variant.name)
        ):
            if int(number) > 0:
                capacities.append((int(number), int(number)))
    if not capacities:
        return None
    return max(low for low, _ in capacities), min(high for _, high in capacities)


def _duration_status(variant: Variant, requested: int) -> str:
    # Preserve raw decimal separators: normalization can erase a leading dot or
    # comma. Only a complete integer with a recognized term unit proves months.
    values = [
        p["value"] + " " + (p.get("unit") or "")
        for p in variant.params
        if normalize(p["name"]) == "срок действия"
        and (p["value"] + (p.get("unit") or "")).strip()
    ] or [variant.name]
    observed = set()
    fractional = False
    perpetual = False
    for value in values:
        value = value.casefold()
        perpetual |= "бессроч" in value or "perpetual" in value
        for number, unit in re.findall(
            r"(?<![\w.,+/\-])(\d+(?:[.,]\d+)*|[.,]\d+)\s*"
            r"(мес(?:яц(?:а|ев|ы)?)?|months?|год(?:а|ов)?|лет|years?)\b", value
        ):
            if "." in number or "," in number:
                fractional = True
                continue
            observed.add(int(number) * (1 if unit.startswith(("мес", "month")) else 12))
    if perpetual or observed - {requested}:
        return "conflict"
    if observed and not fractional:
        return "match"
    return "unknown"


def _constraint_status(variant: Variant, constraints: dict) -> dict[str, str]:
    """Three-valued evidence: missing metadata never proves suitability."""
    if not constraints:
        return {}
    status = {}
    name = normalize(variant.name)
    identity_title = (
        _sku_identity_title(variant.name)
        if "version" in constraints or "year" in constraints
        else ""
    )
    text = normalize(" ".join([variant.name, variant.description]))
    for key, requested in constraints.items():
        if key in {"unavailable_identity", "excluded_entities"}:
            continue
        verdict = "unknown"
        if key in {"version", "year"}:
            values = _values(
                variant, r"верси|version" if key == "version" else r"год|year|верси|version"
            )
            if key == "version":
                # Integer versions need explicit evidence: an unrelated seat count
                # in the title must not become a version merely because it is numeric.
                observed = set(re.findall(r"\b\d+(?:\.\d+)*\b", values))
                observed.update(re.findall(r"\b\d+\.\d+(?:\.\d+)*\b", identity_title))
                observed.update(
                    re.findall(
                        r"\b(?:версия|версии|version)\s+(\d+(?:\.\d+)*)\b", identity_title
                    )
                )
            else:
                observed = set(
                    re.findall(r"(?<![\w.])20\d{2}(?![\w.])", values + " " + identity_title)
                )
            # Placeholder parameters must not mask the SKU title. Combine both
            # evidence sources, including repeated params; a matching number cannot
            # erase an explicit contradiction elsewhere. Group names are not proof.
            if observed:
                expected = str(requested)
                matches = observed == {expected}
                if key == "version" and expected.isdecimal() and len(observed) == 1:
                    # A major-only request accepts that major's releases, without
                    # treating 15.x as 5 or inventing a requested minor. Distinct
                    # purchased releases remain contradictory; dotted requests
                    # retain exact equality rather than numeric/string prefixes.
                    matches = int(next(iter(observed)).split(".")[0]) == int(expected)
                verdict = "match" if matches else "conflict"
        elif key == "edition":
            verdict = _variant_edition(variant, requested)
        elif key == "duration_months":
            verdict = _duration_status(variant, requested)
        elif key in {"users", "devices"}:
            capacity = _capacity(variant, key)
            if capacity:
                verdict = "match" if capacity[0] <= requested <= capacity[1] else "conflict"
        elif key == "license_type":
            values = _values(variant, r"тип лиценз") or name
            renewal = bool(re.search(r"продлен|renew", values))
            new = bool(re.search(r"полная|full|новая|new", values))
            other = bool(re.search(r"миграц|обновлен|поддержк|upgrade|cross grade", values))
            if renewal or new or other:
                verdict = (
                    "match"
                    if (
                        (requested == "renewal" and renewal)
                        or (requested == "new" and new and not renewal)
                    )
                    else "conflict"
                )
        elif key == "os":
            values = _values(variant, r"операцион|совместим.*(?:ос|систем)|платформ") or text
            platforms = {
                "Astra Linux": r"astra|астра",
                "Linux": r"linux|линукс|astra|астра",
                "Windows": r"windows|винд",
                "macOS": r"macos|mac os",
                "Android": r"android|андроид",
                "РЕД ОС": r"ред ос",
            }
            known = [os for os, pattern in platforms.items() if re.search(pattern, values)]
            if not known:
                # A platform field may describe architecture (x86-64), not OS.
                # It must not suppress an explicit OS in the SKU's own text.
                known = [os for os, pattern in platforms.items() if re.search(pattern, text)]
            if known:
                verdict = "match" if all(os in known for os in requested) else "conflict"
        status[key] = verdict
    return status


@lru_cache(maxsize=32768)
def _software_offer_evidence(title: str, license_values: str) -> tuple[frozenset[str], bool]:
    """Read only this SKU's title/type fields; missing evidence stays unknown.

    Technical support is deliberately neutral. Neither a sibling nor a product
    name/description can establish what is being purchased in this offer.
    """
    text = normalize(title + " " + license_values)
    addons = frozenset(
        role for role, pattern in _SOFTWARE_ADDONS.items() if re.search(pattern, text)
    )
    base = not addons and bool(re.search(
        r"\b(?:лицензи(?:я|и|ю|й|ей)|licen[cs]e|полная версия|full version)\b",
        text,
    ))
    return addons, base


# Unresolved query modifiers keep their own без/не/кроме scope. Punctuation and
# contrastive conjunctions end that scope; a later modifier cannot negate an earlier one.
_POLARITY_CLAUSES = re.compile(r"[,;\n.!?]|\b(?:но|а|but|однако)\b", re.I)
_POLARITY_NEGATION = re.compile(
    r"\b(?:(?:без|without|no)\b|not\b(?! only\b)|не\b(?! только\b)|"
    r"кроме\b(?! (?:того|этого)\b))"
)


@lru_cache(maxsize=4096)
def _software_query_roles(query: str) -> tuple[frozenset[str], frozenset[str]]:
    """Read polarity of commercial modifiers, independently of product exclusions.

    A resolved excluded identity is already removed by positive_query. Unresolved
    commercial nouns still retain their own без/не/кроме scope. This does not
    interpret licence new/renewal entitlement.
    """
    requested, excluded = set(), set()
    for clause in _POLARITY_CLAUSES.split(query):
        text = normalize(clause)
        for role, pattern in _SOFTWARE_ADDONS.items():
            for mention in re.finditer(pattern, text):
                negative = _POLARITY_NEGATION.search(text[:mention.start()])
                (excluded if negative else requested).add(role)
    return frozenset(requested), frozenset(excluded)


@lru_cache(maxsize=4096)
def _configuration_polarity(query: str) -> tuple[str, str]:
    """Split normalized query text into requested and negated (без/не/кроме) parts."""
    requested, negated = [], []
    for clause in _POLARITY_CLAUSES.split(query):
        text = normalize(clause)
        marker = _POLARITY_NEGATION.search(text)
        requested.append(text[:marker.start()] if marker else text)
        negated.append(text[marker.end():] if marker else "")
    # A separator no normalized value contains keeps a value inside one clause.
    return f" {' | '.join(requested)} ", f" {' | '.join(negated)} "


def _offer_role_matches(requested: frozenset[str], roles: frozenset[str]) -> bool:
    return bool(requested & roles or ("addon" in requested and roles))


def _variant_evidence(
    product: Product, constraints: dict, query: str
) -> tuple[list[tuple[Variant, dict]], Callable[[tuple], tuple]]:
    """Every SKU with its constraint verdicts, and the purchase order over them."""
    evaluated = [(v, _constraint_status(v, constraints)) for v in product.variants]
    offers = {
        v.sku: _software_offer_evidence(v.name, _values(v, r"тип лиценз|license type|тип поставки"))
        for v in product.variants
    } if product.product_type == "софт" else {}
    requested, excluded = _software_query_roles(query)
    prefer_base = (
        not requested
        and any(base for _, base in offers.values())
        and any(roles for roles, _ in offers.values())
    )

    def order(item: tuple) -> tuple:
        variant, status = item
        identity_conflicts = conflicts = unknown = 0
        if status:
            # Version, year and edition define identity; do not trade them for stock or price.
            identity_conflicts = sum(
                {"match": 0, "conflict": 1, "unknown": 2}[status[k]]
                for k in ("version", "year", "edition")
                if k in status
            )
            verdicts = list(status.values())
            conflicts, unknown = verdicts.count("conflict"), verdicts.count("unknown")
        roles, base = offers.get(variant.sku, (frozenset(), False))
        role_order = 0
        if requested and offers:
            role_order = int(not _offer_role_matches(requested, roles))
        elif prefer_base:
            role_order = 0 if base else 2 if roles else 1
        return (
            identity_conflicts,
            conflicts,
            unknown,
            _offer_role_matches(excluded, roles),
            role_order,
            not variant.available,
            variant.price is None,
            variant.price or float("inf"),
            variant.sku,
        )

    return evaluated, order


def _select_variants(
    product: Product, constraints: dict, query: str = ""
) -> tuple[list[Variant], dict]:
    evaluated, order = _variant_evidence(product, constraints, query)
    evaluated.sort(key=order)
    return [v for v, _ in evaluated], evaluated[0][1] if evaluated else {
        k: "unknown" for k in constraints
    }


def _first_variant(product: Product, constraints: dict, query: str) -> tuple[Variant | None, dict]:
    """``_select_variants``'s first SKU and its verdicts, without ordering the others."""
    evaluated, order = _variant_evidence(product, constraints, query)
    if not evaluated:
        return None, {k: "unknown" for k in constraints}
    # min keeps the first of equal keys, exactly like the stable sort.
    return min(evaluated, key=order)


def _entity_match(product: Product, entity: dict) -> bool:
    if entity.get("product_key") and product.product_key != entity["product_key"]:
        return False
    if family := entity.get("family"):
        # Family vocabulary names an identity, not any product mentioning that
        # family as a platform, compatibility target or support dependency.
        name = re.sub(
            r"^(?:(?:операционная система|программа|программное обеспечение|"
            r"облачная платформа|лицензия) )+",
            "",
            normalize(product.name),
        )
        words = name.split()
        if not any("".join(words[:end]) == compact(family) for end in range(1, len(words) + 1)):
            return False
    if entity.get("product_key"):
        return product.product_key == entity["product_key"]
    if entity["kind"] == "vendor":
        return product.vendor == entity.get("vendor")
    if entity["kind"] == "category":
        # An explicitly resolved empty scope stays empty; ancestry cannot widen it.
        return (
            product.product_key in entity.get("product_keys", [])
            and (entity.get("product_type") != "электроника"
                 or not entity.get("vendor") or product.vendor == entity["vendor"])
            and (not entity.get("product_type") or product.product_type == entity["product_type"])
        )
    return False


def _resolved_entities(products: Sequence[Product], entities: list[dict]) -> dict[str, dict]:
    """Resolve once, preserving interpreter priority without rescanning every family."""
    by_key = {p.product_key: p for p in products}
    matched = {}
    for entity in entities:
        if key := entity.get("product_key"):
            product = by_key.get(key)
            if product and _entity_match(product, entity):
                matched.setdefault(key, entity)
        elif entity["kind"] == "category":
            for key in entity.get("product_keys", []):
                if key in by_key and _entity_match(by_key[key], entity):
                    matched.setdefault(key, entity)
        elif entity["kind"] == "vendor":
            for product in products:
                if product.vendor == entity.get("vendor"):
                    matched.setdefault(product.product_key, entity)
    return matched


def _configuration_match(product: Product, sku: str | None, query: str) -> int:
    """Break a proven model's configuration tie using explicitly requested source values.

    This does not establish relevance or a constraint verdict. Numeric values alone
    (RAM sizes, counts) are ambiguous and cannot select a configuration here. A value
    or identifier mentioned under без/не/кроме counts against its configuration.
    """
    variant = next((v for v in product.variants if v.sku == sku), None)
    if variant is None:
        return 0
    identifiers = [value for raw in (variant.sku, variant.vendor_code or "")
                   if (value := normalize(raw))]
    values = [
        value for p in variant.params
        if p["name"] not in {"Тип продукта", "Серия сервера", "Модель", "Модель сервера"}
        and (value := normalize(p["value"])) and re.search(r"[a-zа-я]", value)
    ]

    def mentioned(text: str) -> int:
        return 1000 * any(f" {value} " in text for value in identifiers) + sum(
            len(value.split()) for value in values if f" {value} " in text
        )

    requested, negated = _configuration_polarity(query)
    return mentioned(requested) - mentioned(negated)


def _fallback_order(variant: Variant) -> tuple:
    return (
        not variant.available, variant.price is None, variant.price or float("inf"), variant.sku
    )


def _fallback_score(product: Product) -> float:
    """Availability and known-price score of the first SKU by ``_fallback_order``.

    No SKU list is ordered: the first SKU is in stock exactly when any is, and its
    price is known exactly when its stock class (in-stock SKUs if any) has a price.
    """
    available = priced = False
    for variant in product.variants:
        if variant.available:
            if variant.price:
                return 3.0
            available = True
        elif variant.price:
            priced = True
    return 2.0 if available else 1.0 if priced else 0.0


def _fallback_status(product: Product, constraints: dict) -> dict[str, str]:
    """Fallback SKUs are unverified; only the product's edition evidence is reported."""
    status = {key: "unknown" for key in constraints}
    if "edition" in constraints:
        status["edition"] = _product_edition(product, constraints["edition"])
    return status


@dataclass(frozen=True, slots=True)
class _Request:
    """One query's interpretation, shared by light scoring and card building."""

    query: str
    retrieval_query: str
    understanding: QueryUnderstanding
    curated: dict
    constraints: dict
    entities: list
    accessory: re.Match | None
    unavailable_identity: str | None
    fts: dict[str, float]
    fts_complete: set[str]
    tokens: frozenset[str]
    resolved: dict[str, dict]


class _Match(NamedTuple):
    """A relevant product's score evidence, kept until its card is built."""

    entity: dict | None
    branch: str
    components: dict[str, float]
    status: dict[str, str]
    selected: Variant | None


def _assess(product: Product, entity: dict | None, request: _Request) -> _Match | None:
    """Relevance and score components without card text; None when not relevant."""
    identity = full_text = intent = 0.0
    relevant, branch = False, ""
    if entity and not request.unavailable_identity:
        relevant, branch = True, "entity"
        identity = float(100 * _TIERS.get(entity.get("mechanism", "exact"), 700))
        if entity["kind"] == "successor":
            identity = 40000.0
        elif entity["kind"] == "category":
            intent = 50.0
            if entity.get("semantic_category") == "servers" and not _complete_server(product):
                relevant = False
            if entity.get("semantic_category") == "routers" and not router_evidence(product)[
                "complete"
            ]:
                relevant = False
    elif not request.unavailable_identity and (not request.entities or request.accessory):
        # In-memory retrieval mirrors field priority, with token coverage to avoid
        # incidental single-word matches in multiword unrelated requests.
        tokens = request.tokens
        if tokens:
            fields = (
                product.name,
                product.vendor,
                " ".join(product.category_path),
                product.description,
            )
            coverage = [len(tokens & _words(field)) / len(tokens) for field in fields]
            if max(coverage) >= 0.6 or product.product_key in request.fts_complete:
                # Scoped entity results take precedence; other lexical results are candidates.
                relevant = not request.entities
                if relevant:
                    lexical = max(
                        weight * value
                        for weight, value in zip((40, 20, 8, 4), coverage, strict=True)
                    )
                    full_text = lexical + request.fts.get(product.product_key, 0)
                    branch = "text"
        if request.accessory:
            relevant = bool(
                product.product_type == "электроника"
                and lemmas(request.accessory[0]) in lemmas(product.name)
            )
            if relevant:
                intent = 80.0
                branch = "accessory"
    if not relevant:
        return None
    constraints = request.constraints
    if "edition" in constraints and _product_edition(product, constraints["edition"]) != "match":
        return None
    selected, status = _first_variant(product, constraints, request.retrieval_query)
    components = {
        "identity": identity,
        "full_text": full_text,
        "intent": intent,
        "constraints": 0.0,
        "availability": 0.0,
        "known_price": 0.0,
    }
    if (
        product.product_key in request.curated
        and entity
        and (entity["kind"] in {"vendor", "category"} or entity.get("family"))
        and all(value == "match" for value in status.values())
    ):
        components["catalog_preference"] = 50.0
    components["full_text"] += request.fts.get(product.product_key, 0) if entity else 0
    components["constraints"] = sum(
        {"match": 10, "unknown": -20, "conflict": -150}[value] for value in status.values()
    )
    # The fallback policy also favours purchasable, priced catalogue entries.
    # It is deterministic availability curation, never a sales-popularity score.
    components["availability"] = 2.0 if selected and selected.available else 0.0
    components["known_price"] = 1.0 if selected and selected.price else 0.0
    return _Match(entity, branch, components, status, selected)


def _matched_text(product: Product, match: _Match, request: _Request) -> tuple[str, str]:
    entity = match.entity
    if match.branch == "text":
        return (
            "По тексту",
            "Полнотекстовое совпадение; название важнее вендора, категории и описания.",
        )
    if match.branch == "accessory":
        return (
            "По намерению",
            f"Аксессуар / компонент «{request.accessory[0]}» по запросу; не готовый сервер.",
        )
    mechanism = entity.get("mechanism", "exact")
    section = _EXACT
    reason = (
        f"Найдено по {_MECHANISMS.get(mechanism, mechanism)} "
        f"«{entity.get('matched', request.query)}»."
    )
    if entity.get("evidence_status") == "proposed":
        section = "Поиск по смыслу"
        reason += " Предложенная интерпретация; область: " + entity.get("scope", "название")
    if entity["kind"] == "successor":
        section = "Альтернатива"
        reason = "Преемник продукта; проверьте редакцию и условия перехода."
    elif entity["kind"] == "category":
        section = "По намерению"
        reason += (
            " Серверное оборудование по намерению."
            if (entity.get("semantic_category") == "servers")
            else " Соответствует области категории."
        )
        if entity.get("product_type") == "электроника" and entity.get("vendor"):
            reason += f" Вендор: «{entity['vendor']}»."
    return section, reason


def _relevant_text(product: Product, match: _Match, request: _Request) -> tuple[str, str]:
    section, reason = _matched_text(product, match, request)
    selected, status, constraints = match.selected, match.status, request.constraints
    if selected and product.product_type == "софт":
        roles, _ = _software_offer_evidence(
            selected.name, _values(selected, r"тип лиценз|license type|тип поставки")
        )
        if roles:
            reason += (
                " Выбран дополнительный вариант / переход по данным SKU; "
                "базовая лицензия этим предложением не подтверждена."
            )
        requested, excluded = _software_query_roles(request.retrieval_query)
        if requested and not _offer_role_matches(requested, roles):
            reason += " Запрошенный тип дополнения выбранным SKU не подтвержден."
            section = "Требует проверки ограничений"
        if _offer_role_matches(excluded, roles):
            reason += " Выбранный SKU содержит исключённый тип дополнения."
            section = "Требует проверки ограничений"
    if "catalog_preference" in match.components:
        reason += " Приоритет продукта из проверенного каталожного словаря."
    if status.get("version") == "match" and str(constraints["version"]).isdecimal():
        reason += (
            " Версия SKU соответствует запрошенной основной версии "
            f"«{constraints['version']}»."
        )
    if any(value != "match" for value in status.values()):
        reason += (
            " Ограничения требуют проверки: "
            + ", ".join(f"{key} ({value})" for key, value in status.items() if value != "match")
            + "."
        )
        if "conflict" in status.values():
            section = "Требует проверки ограничений"
    return section, reason


def _card(record: tuple, request: _Request, anchors: set[str]) -> dict:
    """The full public card for one returned representative."""
    _, _, key, product, match = record
    if match is not None:
        entity, components = match.entity, match.components
        # The complete purchase order of SKUs; its first is the scored match.selected.
        variants, status = _select_variants(product, request.constraints, request.retrieval_query)
        selected = variants[0] if variants else None
        section, reason = _relevant_text(product, match, request)
    else:
        entity, constraints = request.resolved.get(key), request.constraints
        section, reason = _POPULAR, _FALLBACK_REASON
        if request.unavailable_identity:
            reason += (
                f" Запрошенный продукт «{request.unavailable_identity}» в каталоге не найден."
            )
        variants = sorted(product.variants, key=_fallback_order)
        status = _fallback_status(product, constraints)
        selected = variants[0] if variants else None
        if "edition" in constraints and status["edition"] != "match":
            reason += f" Запрошенная редакция «{constraints['edition']}» " + (
                "противоречит редакции товара."
                if status["edition"] == "conflict"
                else "для этого товара не подтверждена."
            )
        components = {
            "identity": 0.0,
            "full_text": 0.0,
            "intent": 0.0,
            "constraints": 0.0,
            "availability": 2.0 if selected and selected.available else 0.0,
            "known_price": 1.0 if selected and selected.price else 0.0,
        }
    if re.search(r"рабочая станция|workstation", normalize(product.name)) and any(
        "сервер" in normalize(c) for c in product.category_path
    ):
        reason += " Конфликт категории фида: название указывает рабочую станцию; это не сервер."
    # Raw ancestry of retrieved products informs fallback padding only, never
    # semantic server membership.
    if match is None and anchors and not anchors.isdisjoint(product.category_ids):
        components["category_context"] = 8.0
        reason += " Та же функциональная категория каталога."
    understanding = request.understanding
    card = {
        "product_key": product.product_key,
        "name": product.name,
        "vendor": product.vendor,
        "product_type": product.product_type,
        "category_ids": list(product.category_ids),
        "section": section,
        "explanation": reason,
        "score": sum(components.values()),
        "score_components": components,
        "relevant": match is not None,
        "constraint_status": status,
        "variants": [v.to_dict() for v in variants],
        "selected_sku": selected.sku if selected else None,
        "price": selected.price if selected else None,
        "url": selected.url if selected else None,
        "picture": (selected.picture if selected else None) or product.picture,
        "badges": [],
        "sources": (
            understanding.sources + [request.curated[product.product_key]]
            if components.get("catalog_preference")
            else understanding.sources
            if entity
            else []
        ),
    }
    # Family evidence is rebuilt fresh from the source fields for returned cards only.
    identity = hardware_family_identity(product)
    if identity["proven"]:
        card["family_identity"] = identity
    return card


def _priority(record: tuple, request: _Request, proven: set[str]) -> tuple:
    """Family representative order: relevance and SKU constraints before commerce."""
    not_relevant, negative_score, key, product, match = record
    if match is None:
        identity, status = 0.0, _fallback_status(product, request.constraints)
        selected = min(product.variants, key=_fallback_order) if product.variants else None
    else:
        identity, status, selected = match.components["identity"], match.status, match.selected
    # A source value only breaks ties among configurations of this proven model.
    return (
        not not_relevant,
        identity,
        -sum(v == "conflict" for v in status.values()),
        -sum(v == "unknown" for v in status.values()),
        _configuration_match(product, selected.sku if selected else None, request.retrieval_query)
        if key in proven else 0,
        -negative_score,
    )


def search(
    query: str,
    products: Sequence[Product],
    index_dir: str | Path | None = None,
    knowledge_dir: str | Path = "knowledge",
    limit: int = 10,
) -> dict:
    """Return unique real cards; relevance is established before fallback padding."""
    products = list({p.product_key: p for p in products}.values())
    understanding = understand(query, products, knowledge_dir)
    # The sourced catalogue vocabulary identifies preferred storefront products.
    # Use those documented group identities within broad vendor/family scopes;
    # proposed vocabulary is not evidence of merchandising preference.
    curated = {
        row["target"]: evidence(row)
        for row in load_knowledge(knowledge_dir)
        if row["type"] == "alias"
        and row["target"].startswith("group:")
        and row["evidence_status"] == "catalog_documented"
    }
    exclusions = understanding.constraints.get("excluded_entities", [])
    retrieval_query = positive_query(query, exclusions)
    normalized = normalize(retrieval_query)
    unavailable_identity = understanding.constraints.get("unavailable_identity")
    # Identity metadata gates retrieval; it is not unknown purchased-SKU evidence.
    constraints = {
        key: value for key, value in understanding.constraints.items()
        if key not in {"unavailable_identity", "excluded_entities"}
    }
    entities = understanding.entities
    # A novel parts query must not inherit the generic server entity from its suffix.
    # Software scopes and explicit products take precedence over component words
    # such as processor counts in a server licence.
    accessory = (
        _ACCESSORY.search(normalized)
        if understanding.intent in {"unknown", "hardware_category"}
        and not any(e["kind"] == "product" for e in entities)
        else None
    )
    if accessory:
        entities = []
        understanding.entities = []
        understanding.intent = "hardware_category"
    fts, fts_complete = ({}, set()) if unavailable_identity else _fts(retrieval_query, index_dir)
    resolved = _resolved_entities(products, entities)
    request = _Request(
        query, retrieval_query, understanding, curated, constraints, entities, accessory,
        unavailable_identity, fts, fts_complete, _words(normalized) - _STOP, resolved,
    )
    # Light records only: (not relevant, -score, key, product, match or None).
    # Keys are unique, so records sort exactly like (-relevant, -score, key).
    text_scope = not unavailable_identity and (not entities or accessory)
    records, fallback = [], []
    for product in products:
        if is_excluded(product, exclusions):
            continue
        entity = resolved.get(product.product_key)
        match = (
            _assess(product, entity, request)
            if (entity and not unavailable_identity) or text_scope
            else None
        )
        if match is None:
            fallback.append(product)
        else:
            records.append((False, -sum(match.components.values()), product.product_key,
                            product, match))
    # Prefer the actual functional categories of retrieved products for padding.
    anchors = {category for record in records for category in record[3].category_ids}
    for product in fallback:
        score = _fallback_score(product)
        if anchors and not anchors.isdisjoint(product.category_ids):
            score += 8.0
        records.append((True, -score, product.product_key, product, None))
    records.sort()
    # Relevance and selected-SKU constraints precede configuration and commerce.
    # Unproven identities are their own product key, so priorities are computed
    # only when a second member of a family appears.
    representatives, priorities, proven = {}, {}, set()
    for record in records:
        identity = hardware_family_identity(record[3])
        family = identity["key"]
        if identity["proven"]:
            proven.add(record[2])
        if family not in representatives:
            representatives[family] = record
            continue
        if family not in priorities:
            priorities[family] = _priority(representatives[family], request, proven)
        priority = _priority(record, request, proven)
        if priority > priorities[family]:
            representatives[family], priorities[family] = record, priority
    # Only relevant configurations count: a family with a relevant member keeps a
    # relevant representative, and collapsed fallback filler says nothing about the query.
    suppressed = sum(not record[0] for record in records)
    records = sorted(representatives.values())
    suppressed -= sum(not record[0] for record in records)
    suitable_families = sum(
        not record[0] and all(v == "match" for v in record[4].status.values())
        for record in records
    )
    # Labelled fallback cards still pad the response; they are never counted as
    # suitable families, so the shortage stays visible on the relevant cards.
    shortage = suppressed and understanding.intent == "hardware_category" and suitable_families < 4
    count = max(4, limit) if query else max(0, limit)
    returned, relevant_count = records[:count], sum(not record[0] for record in records)
    # Per-product records are released before any card or SKU list exists.
    del records, representatives, priorities, fallback
    results = [_card(record, request, anchors) for record in returned]
    for card in results:
        if shortage and card["relevant"]:
            card["explanation"] += (
                f" В каталоге подтверждено подходящих семейств: {suitable_families}; "
                "конфигурации одной модели не считаются разными семействами."
            )
    return {
        "query": query,
        "understanding": understanding.to_dict(),
        "results": results,
        "recommendations": [],
        "relevant_count": relevant_count,
        **({"family_diversity": {
            "suppressed_configurations": suppressed,
            "suitable_family_count": suitable_families,
            "shortage": bool(shortage),
        }} if suppressed else {}),
    }
