"""Explainable offline product ranking, with honest catalogue fallback cards.

Entity identity dominates retrieval; SKU constraints are evaluated independently of
identity. Fallback never contributes to ``relevant_count`` or claims a relation.
"""

import re
import sqlite3
from collections.abc import Sequence
from functools import lru_cache
from pathlib import Path

from search.buyer_eligibility import (
    ELIGIBLE,
    ORDER,
    PREFERRED,
    RESTRICTED,
    BuyerRequest,
    assess,
    buyer_request,
    edition_name,
    eligibility,
    sku_evidence,
)
from search.families import hardware_family_identity
from search.knowledge import evidence, load_knowledge
from search.models import Product, QueryUnderstanding, Variant
from search.normalize import compact, correct_layout, lemmas, normalize, transliterate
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
    "upgrade": r"\b(?:upgrade(?: only)?|обновлени\w*|переход с)\b",
    "crossgrade": r"\b(?:cross ?grade|competitive upgrade|конкурентн\w* обновлени\w*|миграци\w*)\b",
    "servicecamp": r"\bservicecamp\b",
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


def _values(variant: Variant, pattern: str) -> str:
    return " ".join(
        normalize(p["value"] + " " + (p.get("unit") or ""))
        for p in variant.params
        if re.search(pattern, normalize(p["name"]))
    )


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
    renewal = re.search(r"\b(?:продлен\w*|renewal|renew)\b", text)
    base = not addons and not renewal and bool(re.search(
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


def _select_variants(
    product: Product, constraints: dict, query: str = "", buyer: BuyerRequest | None = None
) -> tuple[list[Variant], dict]:
    """Order SKUs; with a buyer, licences that buyer may use precede restricted editions."""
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
        # Version, year and edition define identity; do not trade them for stock or price.
        identity_conflicts = sum(
            {"match": 0, "conflict": 1, "unknown": 2}[status[k]]
            for k in ("version", "year", "edition")
            if k in status
        )
        conflicts = list(status.values()).count("conflict")
        unknown = list(status.values()).count("unknown")
        roles, base = offers.get(variant.sku, (frozenset(), False))
        role_order = 0
        if requested and offers:
            role_order = int(not _offer_role_matches(requested, roles))
        elif prefer_base:
            role_order = 0 if base else 2 if roles else 1
        # Who may buy the licence outranks seat, term and commerce, never the identity.
        buyer_order = ORDER[eligibility(sku_evidence(variant, product), buyer)] if buyer else 1
        return (
            identity_conflicts,
            buyer_order,
            conflicts,
            unknown,
            _offer_role_matches(excluded, roles),
            role_order,
            not variant.available,
            variant.price is None,
            variant.price or float("inf"),
            variant.sku,
        )

    evaluated.sort(key=order)
    return [v for v, _ in evaluated], evaluated[0][1] if evaluated else {
        k: "unknown" for k in constraints
    }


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


def _software_reading(
    query: str, products: Sequence[Product], knowledge_dir: str | Path,
    understanding: QueryUnderstanding,
) -> QueryUnderstanding:
    """Retry unresolved identities without bounded commercial licence modifiers.

    Only a resolved software product/vendor is accepted. Unknown edition words
    remain in the residual, and original version/platform/term constraints survive.
    The full query still drives offer-role selection and negation.
    """
    if understanding.entities and not understanding.constraints.get("unavailable_identity"):
        return understanding
    residual = normalize(query)
    for pattern in _SOFTWARE_ADDONS.values():
        residual = re.sub(pattern, " ", residual)
    workplace = r"\bна нов(?:ое|ом) рабоч(?:ее|ем) мест(?:о|е)\b"
    new_workplace = bool(re.search(workplace, residual))
    residual = " ".join(re.sub(workplace, " ", residual).split())
    if not residual or residual == normalize(query):
        return understanding
    reduced = understand(residual, products, knowledge_dir)
    if reduced.constraints.get("unavailable_identity"):
        return understanding
    if not reduced.entities:
        # A short brand request may be lexical rather than a vendor entity.
        # Require every residual word in the software's own name, plus an
        # actual requested offer role in that family; descriptions cannot qualify.
        words = _words(residual) - _STOP
        requested, _ = _software_query_roles(query)
        candidates = [
            p for p in products if p.product_type == "софт"
            and words and words <= _words(p.name)
            and any(_offer_role_matches(requested, _software_offer_evidence(
                v.name, _values(v, r"тип лиценз|license type|тип поставки")
            )[0]) for v in p.variants)
        ]
        if not candidates:
            return understanding
        reduced.entities = [
            {"kind": "product", "product_key": p.product_key, "name": p.name,
             "matched": residual, "mechanism": "exact"} for p in candidates
        ]
        reduced.intent = "product"
    resolved = _resolved_entities(products, reduced.entities)
    if not any(p.product_type == "софт" and p.product_key in resolved for p in products):
        return understanding
    reduced.constraints.update({
        k: v for k, v in understanding.constraints.items() if k != "unavailable_identity"
    })
    if new_workplace:
        reduced.constraints.setdefault("license_type", "new")
    reduced.normalized = understanding.normalized
    return reduced


def _buyer_reading(
    query: str,
    products: Sequence[Product],
    knowledge_dir: str | Path,
    buyer: BuyerRequest,
    understanding: QueryUnderstanding,
) -> tuple[QueryUnderstanding, str]:
    """Read the identity without the words naming the buyer ('для вуза', 'для ООО').

    Those words say who buys, not which product. The identity read without them is
    adopted only when the original reading found no product and the re-read finds it.
    A special buyer also needs its own edition among the products found, so an absent
    edition stays absent ('МойОфис для вуза'). A commercial buyer needs a SKU it may buy,
    and its phrase must not be part of a catalogue name: 'для дома и бизнеса' names the
    Home & Business edition. Ordering by eligibility is unchanged either way.
    """
    commercial = buyer.explicit and not buyer.special_edition
    if not (buyer.special_edition or commercial) or not normalize(buyer.residual) or (
        understanding.entities and not understanding.constraints.get("unavailable_identity")
    ):
        return understanding, query
    if commercial:
        phrases = [phrase.casefold().replace("ё", "е") for phrase in buyer.phrases]
        if any(
            phrase in product.name.casefold().replace("ё", "е")
            for product in products for phrase in phrases
        ):
            return understanding, query
    reduced = understand(buyer.residual, products, knowledge_dir)
    if reduced.constraints.get("unavailable_identity"):
        # The product is absent with or without the buyer words: keep the original reading.
        return understanding, query
    if reduced.entities:
        keys = _resolved_entities(products, reduced.entities)
        candidates = [p for p in products if p.product_key in keys]
    else:
        tokens = _words(normalize(buyer.residual)) - _STOP
        candidates = [
            p for p in products
            if tokens and max(
                len(tokens & _words(field)) / len(tokens)
                for field in (p.name, p.vendor, " ".join(p.category_path), p.description)
            ) >= 0.6
        ]
    wanted = {PREFERRED, ELIGIBLE} if commercial else {PREFERRED}
    if not any(
        eligibility(sku_evidence(v, p), buyer) in wanted for p in candidates for v in p.variants
    ):
        return understanding, query
    reduced.normalized = understanding.normalized
    return reduced, buyer.residual


def _name_forms(text: str) -> frozenset[str]:
    words = _words(normalize(text))
    return words | {transliterate(word) for word in words}


def _named_editions(
    cards: Sequence[dict], query: str, understanding: QueryUnderstanding, buyer: BuyerRequest
) -> set[str]:
    """Restricted products whose own edition the query names, for the assumed buyer only.

    SPEC §0's commercial buyer is an assumption; a product or edition the query names is
    what the person asked for. A restricted card keeps its place when its name, without
    buyer phrases and licence terms, carries a query word (as typed, layout-corrected or
    transliterated) that no eligible relevant card of its identity tier carries. Category,
    constraint and stop words are not edition evidence. Explicit buyers stay strict.
    """
    if buyer.explicit:
        return set()
    restricted = [
        card for card in cards
        if card["relevant"] and card["buyer_eligibility"]["status"] == RESTRICTED
    ]
    if not restricted:
        return set()
    generic = set(_STOP)
    for entity in understanding.entities:
        generic |= _name_forms(entity.get("matched") or "")
    for value in understanding.constraints.values():
        generic |= _name_forms(" ".join(map(str, value)) if isinstance(value, list) else str(value))
    requested = {
        word
        for text in (query, *(correct_layout(query, d) for d in ("ru_to_en", "en_to_ru")))
        for word in _name_forms(text)
        if len(word) > 2 and not word.isdigit() and word not in generic
    }
    eligible: dict[float, set[str]] = {}
    for card in cards:
        if card["relevant"] and card["buyer_eligibility"]["status"] != RESTRICTED:
            tier = eligible.setdefault(card["score_components"]["identity"], set())
            tier |= _name_forms(edition_name(card["name"]))
    return {
        card["product_key"]
        for card in restricted
        if requested & (
            _name_forms(edition_name(card["name"]))
            - eligible.get(card["score_components"]["identity"], set())
        )
    }


def search(
    query: str,
    products: Sequence[Product],
    index_dir: str | Path | None = None,
    knowledge_dir: str | Path = "knowledge",
    limit: int = 10,
) -> dict:
    """Return unique real cards; relevance is established before fallback padding."""
    products = list({p.product_key: p for p in products}.values())
    # SPEC §0: without buyer words the buyer is a commercial legal entity.
    buyer = buyer_request(query)
    understanding, interpreted = _buyer_reading(
        query, products, knowledge_dir, buyer, understand(query, products, knowledge_dir)
    )
    understanding = _software_reading(interpreted, products, knowledge_dir, understanding)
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
    retrieval_query = positive_query(interpreted, exclusions)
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
    tokens = _words(normalized) - _STOP
    scored = []
    for product in products:
        if is_excluded(product, exclusions):
            continue
        entity = resolved.get(product.product_key)
        mechanism = entity.get("mechanism", "exact") if entity else None
        components = {
            "identity": 0.0,
            "full_text": 0.0,
            "intent": 0.0,
            "constraints": 0.0,
            "availability": 0.0,
            "known_price": 0.0,
        }
        section = _POPULAR
        reason = "Подборка реального каталога; совпадение с запросом не подтверждено. "
        reason += "«Популярное» — резервная подборка, без данных о продажах."
        relevant = False
        if entity and not unavailable_identity:
            relevant = True
            tier = {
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
            # Keep identity tiers apart under constraint penalties.
            components["identity"] = float(100 * tier.get(mechanism, 700))
            section = _EXACT
            reason = (
                f"Найдено по {_MECHANISMS.get(mechanism, mechanism)} "
                f"«{entity.get('matched', query)}»."
            )
            if entity.get("evidence_status") == "proposed":
                section = "Поиск по смыслу"
                reason += " Предложенная интерпретация; область: " + entity.get("scope", "название")
            if entity["kind"] == "successor":
                section = "Альтернатива"
                components["identity"] = 40000.0
                reason = "Преемник продукта; проверьте редакцию и условия перехода."
            elif entity["kind"] == "category":
                section = "По намерению"
                components["intent"] = 50.0
                reason += (
                    " Серверное оборудование по намерению."
                    if (entity.get("semantic_category") == "servers")
                    else " Соответствует области категории."
                )
                if entity.get("product_type") == "электроника" and entity.get("vendor"):
                    reason += f" Вендор: «{entity['vendor']}»."
                if entity.get("semantic_category") == "servers" and not _complete_server(product):
                    relevant = False
                if entity.get("semantic_category") == "routers" and not router_evidence(product)[
                    "complete"
                ]:
                    relevant = False
        elif not unavailable_identity and (not entities or accessory):
            # In-memory retrieval mirrors field priority, with token coverage to avoid
            # incidental single-word matches in multiword unrelated requests.
            fields = [
                product.name,
                product.vendor,
                " ".join(product.category_path),
                product.description,
            ]
            coverage = [
                len(tokens & _words(field)) / len(tokens) if tokens else 0 for field in fields
            ]
            lexical = max(
                (weight * value for weight, value in zip((40, 20, 8, 4), coverage, strict=True)),
                default=0,
            )
            if tokens and (max(coverage) >= 0.6 or product.product_key in fts_complete):
                # Scoped entity results take precedence; other lexical results are candidates.
                relevant = not entities
                if relevant:
                    components["full_text"] = lexical + fts.get(product.product_key, 0)
                    section = "По тексту"
                    reason = (
                        "Полнотекстовое совпадение; название важнее вендора, категории и описания."
                    )
            if accessory:
                relevant = bool(
                    product.product_type == "электроника"
                    and lemmas(accessory[0]) in lemmas(product.name)
                )
                if relevant:
                    components["intent"] = 80.0
                    section = "По намерению"
                    reason = (
                        f"Аксессуар / компонент «{accessory[0]}» по запросу; не готовый сервер."
                    )
        edition = (
            _product_edition(product, constraints["edition"]) if "edition" in constraints else None
        )
        if edition in {"conflict", "unknown"}:
            relevant = False
        if not relevant:
            components["identity"] = 0.0
            components["intent"] = 0.0
            components["full_text"] = 0.0
            section = _POPULAR
            reason = (
                "Резервная подборка каталога; совпадение не подтверждено; данных о продажах нет."
            )
            if unavailable_identity:
                reason += f" Запрошенный продукт «{unavailable_identity}» в каталоге не найден."
        variants, status = (
            _select_variants(product, constraints, retrieval_query, buyer)
            if relevant
            else (
                sorted(
                    product.variants,
                    key=lambda v: (
                        not v.available,
                        v.price is None,
                        v.price or float("inf"),
                        v.sku,
                    ),
                ),
                {k: "unknown" for k in constraints},
            )
        )
        selected = variants[0] if variants else None
        if relevant and selected and product.product_type == "софт":
            roles, _ = _software_offer_evidence(
                selected.name, _values(selected, r"тип лиценз|license type|тип поставки")
            )
            if roles:
                reason += (
                    " Выбран дополнительный вариант / переход по данным SKU; "
                    "базовая лицензия этим предложением не подтверждена."
                )
            requested, excluded = _software_query_roles(retrieval_query)
            if requested and not _offer_role_matches(requested, roles):
                reason += " Запрошенный тип дополнения выбранным SKU не подтвержден."
                section = "Требует проверки ограничений"
            if _offer_role_matches(excluded, roles):
                reason += " Выбранный SKU содержит исключённый тип дополнения."
                section = "Требует проверки ограничений"
        if not relevant and edition:
            status["edition"] = edition
            if edition != "match":
                reason += f" Запрошенная редакция «{constraints['edition']}» " + (
                    "противоречит редакции товара."
                    if edition == "conflict"
                    else "для этого товара не подтверждена."
                )
        if relevant:
            if (
                product.product_key in curated
                and entity
                and (entity["kind"] in {"vendor", "category"} or entity.get("family"))
                and all(value == "match" for value in status.values())
            ):
                components["catalog_preference"] = 50.0
                reason += " Приоритет продукта из проверенного каталожного словаря."
            components["full_text"] += fts.get(product.product_key, 0) if entity else 0
            components["constraints"] = sum(
                {"match": 10, "unknown": -20, "conflict": -150}[value] for value in status.values()
            )
            if status.get("version") == "match" and str(constraints["version"]).isdecimal():
                reason += (
                    " Версия SKU соответствует запрошенной основной версии "
                    f"«{constraints['version']}»."
                )
            if any(value != "match" for value in status.values()):
                reason += (
                    " Ограничения требуют проверки: "
                    + ", ".join(
                        f"{key} ({value})" for key, value in status.items() if value != "match"
                    )
                    + "."
                )
                if "conflict" in status.values():
                    section = "Требует проверки ограничений"
            # Order and label editions by who may buy them; never drop a matched product.
            # Both bounds stay below the gap between identity tiers.
            buyer_verdict = assess(selected, product, buyer)
            if buyer_verdict["status"] == PREFERRED:
                components["buyer_eligibility"] = 500.0
                reason += " " + buyer_verdict["note"]
            elif buyer_verdict["status"] == RESTRICTED:
                # The explanation's ordering clause is settled by _named_editions below.
                components["buyer_eligibility"] = -1000.0
                reason += " " + buyer_verdict["note"]
        else:
            buyer_verdict = None
        # The fallback policy also favours purchasable, priced catalogue entries.
        # It is deterministic availability curation, never a sales-popularity score.
        components["availability"] = 2.0 if selected and selected.available else 0.0
        components["known_price"] = 1.0 if selected and selected.price else 0.0
        if re.search(r"рабочая станция|workstation", normalize(product.name)) and any(
            "сервер" in normalize(c) for c in product.category_path
        ):
            reason += " Конфликт категории фида: название указывает рабочую станцию; это не сервер."
        score = sum(components.values())
        scored.append(
            (
                relevant,
                score,
                product.product_key,
                {
                    "product_key": product.product_key,
                    "name": product.name,
                    "vendor": product.vendor,
                    "product_type": product.product_type,
                    "category_ids": list(product.category_ids),
                    "section": section,
                    "explanation": reason,
                    "score": score,
                    "score_components": components,
                    "relevant": relevant,
                    "constraint_status": status,
                    "variants": variants,
                    "selected_sku": selected.sku if selected else None,
                    "price": selected.price if selected else None,
                    "url": selected.url if selected else None,
                    "picture": (selected.picture if selected else None) or product.picture,
                    "buyer_eligibility": buyer_verdict,
                    "badges": [],
                    "sources": (
                        understanding.sources + [curated[product.product_key]]
                        if components.get("catalog_preference")
                        else understanding.sources
                        if entity
                        else []
                    ),
                },
            )
        )
    named = _named_editions([item[3] for item in scored], retrieval_query, understanding, buyer)
    for position, (relevant, _, key, card) in enumerate(scored):
        if not relevant or card["buyer_eligibility"]["status"] != RESTRICTED:
            continue
        if key in named:
            # The restriction stays visible; only the assumed buyer's demotion is lifted.
            card["score_components"]["buyer_eligibility"] = 0.0
            card["explanation"] += (
                " Редакция названа в запросе, поэтому не понижена; "
                "проверьте, подходит ли покупателю это ограничение."
            )
        else:
            card["explanation"] += " Ранжируется после подходящих покупателю лицензий."
        card["score"] = sum(card["score_components"].values())
        scored[position] = (relevant, card["score"], key, card)
    # Prefer the actual functional categories of retrieved products for padding.
    # Raw ancestry informs this fallback only, never semantic server membership.
    anchor_categories = {
        category for relevant, _, _, card in scored if relevant for category in card["category_ids"]
    }
    if anchor_categories:
        contextual = []
        for relevant, score, key, card in scored:
            if not relevant and anchor_categories.intersection(card["category_ids"]):
                card["score_components"]["category_context"] = 8.0
                card["score"] = score = sum(card["score_components"].values())
                card["explanation"] += " Та же функциональная категория каталога."
            contextual.append((relevant, score, key, card))
        scored = contextual
    scored.sort(key=lambda item: (-item[0], -item[1], item[2]))
    catalog = {p.product_key: p for p in products}
    families = {}
    for item in scored:
        relevant, score, key, card = item
        identity = hardware_family_identity(catalog[key])
        family = identity["key"]
        if identity["proven"]:
            card["family_identity"] = identity
        # Relevance and selected-SKU constraints precede configuration and commerce.
        # A source value only breaks ties among configurations of this proven model.
        status = card["constraint_status"]
        priority = (
            relevant,
            card["score_components"]["identity"],
            -sum(v == "conflict" for v in status.values()),
            -sum(v == "unknown" for v in status.values()),
            _configuration_match(catalog[key], card["selected_sku"], retrieval_query)
            if identity["proven"] else 0,
            score,
        )
        if family not in families or priority > families[family][0]:
            families[family] = (priority, item)
    # Only relevant configurations count: a family with a relevant member keeps a
    # relevant representative, and collapsed fallback filler says nothing about the query.
    suppressed = sum(item[0] for item in scored)
    scored = [item for _, item in families.values()]
    scored.sort(key=lambda item: (-item[0], -item[1], item[2]))
    suppressed -= sum(item[0] for item in scored)
    suitable_families = sum(
        relevant and all(v == "match" for v in card["constraint_status"].values())
        for relevant, _, _, card in scored
    )
    # Labelled fallback cards still pad the response; they are never counted as
    # suitable families, so the shortage stays visible on the relevant cards.
    shortage = suppressed and understanding.intent == "hardware_category" and suitable_families < 4
    count = max(4, limit) if query else max(0, limit)
    results = [item[3] for item in scored[:count]]
    for card in results:
        if card["buyer_eligibility"] is None:
            # Fallback filler is not ranked by buyer, but a restriction is still shown.
            selected = next(
                (v for v in card["variants"] if v.sku == card["selected_sku"]), None
            )
            card["buyer_eligibility"] = assess(selected, catalog[card["product_key"]], buyer)
            if card["buyer_eligibility"]["status"] == RESTRICTED:
                card["explanation"] += " " + card["buyer_eligibility"]["note"]
        card["variants"] = [v.to_dict() for v in card["variants"]]
        if shortage and card["relevant"]:
            card["explanation"] += (
                f" В каталоге подтверждено подходящих семейств: {suitable_families}; "
                "конфигурации одной модели не считаются разными семействами."
            )
    return {
        "query": query,
        "understanding": understanding.to_dict(),
        "buyer": buyer.to_dict(),
        "results": results,
        "recommendations": [],
        "relevant_count": sum(item[0] for item in scored),
        **({"family_diversity": {
            "suppressed_configurations": suppressed,
            "suitable_family_count": suitable_families,
            "shortage": bool(shortage),
        }} if suppressed else {}),
    }
