"""Offline, evidence-preserving query interpretation over the supplied catalogue."""

import re
import unicodedata
from collections.abc import Sequence
from fractions import Fraction
from functools import lru_cache
from pathlib import Path
from urllib.parse import unquote, urlsplit

from rapidfuzz import fuzz, process
from rapidfuzz.distance import DamerauLevenshtein

from search.knowledge import evidence, load_knowledge, mechanism
from search.models import Product, QueryUnderstanding
from search.normalize import compact, correct_layout, lemmas, normalize, transliterate
from search.router_scope import router_evidence

_COUNT = (
    r"(\d+)\s+(пользовател\w*|человек\w*|сотрудник\w*|users?\b|компьютер\w*|"
    r"устройств\w*|пк\b|devices?\b|узл\w*)"
)
# Capture the complete number-like span, including malformed decimal syntax, so
# neither version extraction nor a retry at its numeric suffix can invent a term.
# Exponent markers and signs remain in that span across repetitions/whitespace;
# the separate decimal validator alone decides whether the term is supported.
_TERM = (
    r"(?<![\w.,/⁄+\-−])(?:на\s*)?"
    r"((?:[+\-−/⁄]+\s*)?(?:[.,]+\s*)?\d+"
    r"(?:\s*[.,/⁄+\-−](?:\s*\d+)?)*"
    r"(?:\s*e[\d.,/⁄+\-−e]*(?:\s+[\d.,/⁄+\-−e]+)*)?)\s*"
    r"(год(?:а|у|ов|ом|ами|ах)?|лет|месяц(?:а|ы|ев|у|ем|ами|ах)?|мес|years?|months?)\b"
)
# Inspect optical dimensions before normalization separates model/unit tokens and
# discards range dashes. The unit licenses the whole numeric range, not just its
# last endpoint. This view is only for constraints; identity/display text is kept.
_OPTICAL_NUMBER = r"\d+(?:[.,]\d+)?"
_OPTICAL_UNIT = r"(?:mm|мм|nm|нм)\b"
# NFKC maps the nonbreaking hyphen to U+2010, not ASCII '-'. Keep
# Unicode hyphens/dashes and tilde range notation inside the unit-bound span.
_OPTICAL_RANGE = r"[-‐‑‒–—―−~∼〜]"
_OPTICAL_MEASUREMENT = (
    rf"(?<![\d.,]){_OPTICAL_NUMBER}\s*"
    rf"(?:{_OPTICAL_UNIT}\s*)?"
    rf"(?:{_OPTICAL_RANGE}\s*{_OPTICAL_NUMBER}\s*)?{_OPTICAL_UNIT}"
)
_VERSION_MARKER = r"\b(?:версия|версии|version)\s*"
_LICENSE_NOUN = r"(?:лиценз\w*|license)"
_NEW_LICENSE = rf"\b(?:новая|новую|новой|первичная|new)\s+{_LICENSE_NOUN}\b"
_RENEWAL = r"(?:продлен\w*|renewal|renew)"
# Both Cyrillic е and э transliterate to e; neither spelling aliases an edition label.
_EDITION_MARKER = r"(?:edition|[еэ]дитион)"
_EDITION = rf"\b\w+ {_EDITION_MARKER}\b"
_PLATFORM = (
    r"(?:astra linux|астра линукс|astra|астр[аеу]|linux|линукс\w*|"
    r"(?:windows|винд\w*)(?:\s+\d+(?:\.\d+)*)?"
    r"(?:\s+(?:pro|home|enterprise|education)(?:\s+edition)?)?|"
    r"macos|mac os|android|андроид\w*|ред ос)"
)
_PLATFORM_CLAUSE = (
    rf"\b(?:на|под|для|on|under)\s+{_PLATFORM}\b(?: \w+ {_EDITION_MARKER}\b)?"
)
_STOP = {"купить", "нужен", "нужна", "нужны", "для", "на", "в", "с", "и", "лицензия"}
_LEGAL = {
    "ооо",
    "ао",
    "зао",
    "пао",
    "оао",
    "ltd",
    "limited",
    "inc",
    "corporation",
    "corp",
    "llc",
    "программы",
    "и",
    "лицензии",
}


def _vendor_key(name: str) -> str:
    return "".join(word for word in normalize(name).split() if word not in _LEGAL)


def _constraints(query: str, *, term_query: str | None = None) -> dict:
    result = {}
    # An edition is an identity requirement even when it is absent from the catalogue.
    edition_text = _entity_text(query)
    if match := re.search(_EDITION, edition_text):
        result["edition"] = transliterate(match[0])
    for match in re.finditer(_EDITION, query):
        if not _contains(edition_text, match[0]):
            result["os_edition"] = transliterate(match[0])
    # Normalization discards signs and malformed separators. Inspect raw purchase
    # syntax first; only the remaining text can supply a product version/year.
    numeric_text = unicodedata.normalize("NFKC", term_query if term_query is not None else query)
    numeric_text = numeric_text.casefold()
    version_text = re.sub(_TERM, " ", numeric_text)
    version_text = re.sub(
        _OPTICAL_MEASUREMENT,
        # Explicit version syntax remains authoritative even next to a unit.
        lambda match: match[0] if re.search(
            rf"{_VERSION_MARKER}$", version_text[:match.start()]
        ) else " ",
        version_text,
    )
    version_text = normalize(version_text)
    if match := re.search(r"(?<!\w)\d+\.\d+(?:\.\d+)*(?!\w)", version_text):
        result["version"] = match[0]
    elif match := re.search(r"\b(?:версия|версии|version)\s+(\d+)\b", version_text):
        result["version"] = match[1]
    if match := re.search(r"\b(20\d{2})\b", version_text):
        result["year"] = int(match[1])
    if (match := re.search(_TERM, numeric_text)) and re.fullmatch(r"\d+(?:[.,]\d+)?", match[1]):
        months = Fraction(match[1].replace(",", ".")) * (
            1 if match[2].startswith(("ме", "month")) else 12
        )
        if months > 0 and months.denominator == 1:
            result["duration_months"] = months.numerator
    for match in re.finditer(_COUNT, query):
        key = "users" if match[2].startswith(("польз", "человек", "сотруд", "user")) else "devices"
        result[key] = int(match[1])
    os_patterns = {
        "Astra Linux": r"\b(?:astra|астра|астре|астру)\b",
        "Linux": r"\b(?:linux|линукс\w*)\b",
        "Windows": r"\b(?:windows|винд\w*)\b",
        "macOS": r"\b(?:macos|mac os)\b",
        "Android": r"\b(?:android|андроид\w*)\b",
        "РЕД ОС": r"\bред ос\b",
    }
    operating_systems = [os for os, pattern in os_patterns.items() if re.search(pattern, query)]
    if "Astra Linux" in operating_systems and "Linux" in operating_systems:
        operating_systems.remove("Linux")
    if operating_systems:
        result["os"] = operating_systems
    if re.search(rf"\b{_RENEWAL}\b", query):
        result["license_type"] = "renewal"
    elif re.search(_NEW_LICENSE, query):
        result["license_type"] = "new"
    return result


def _purchase_text(query: str) -> str:
    """Remove recognized purchase spans before locating a family or its labels."""
    preposition = r"(?:(?:for|on|under|для|на)\s+)?"
    text = re.sub(rf"\b{preposition}{_COUNT}", " ", query)
    text = re.sub(rf"\b{preposition}{_TERM}", " ", text)
    # Remove the complete clauses recognized by _constraints, including the noun;
    # a leftover 'license'/'лицензии' is not an additional requested edition.
    text = re.sub(_NEW_LICENSE, " ", text)
    text = re.sub(
        rf"\b(?:{_LICENSE_NOUN}\s+{_RENEWAL}|{_RENEWAL}(?:\s+{_LICENSE_NOUN})?)\b",
        " ",
        text,
    )
    text = re.sub(r"\b(?:новая|новую|новой|первичная|new)\b", " ", text)
    return text


def _identity(query: str) -> str:
    """Remove purchase qualifiers, retaining unknown edition/plan identifiers."""
    text = _purchase_text(query)
    text = re.sub(r"\b(?:версия|версии|version)\s+\d+(?:\.\d+)*\b", " ", text)
    text = re.sub(r"\b(?:20\d{2}|\d+\.\d+(?:\.\d+)*)\b", " ", text)
    return " ".join(word for word in text.split() if word not in _STOP)


def _without_version_marker(query: str) -> str:
    """Keep the identity number while removing its already parsed syntax word."""
    return re.sub(r"\b(?:версия|версии|version)\s+(?=\d)", "", query)


def _unavailable_identity(query: str) -> str:
    return normalize(_without_version_marker(_purchase_text(query)))


def _without_platform(query: str) -> str:
    """Remove platform clauses without discarding punctuation keyboard keys."""
    return re.sub(_PLATFORM_CLAUSE, " ", query)


@lru_cache(maxsize=65536)
def _entity_text(query: str) -> str:
    """An explicit platform requirement is not another requested product identity."""
    return normalize(_without_platform(query))


def _prefer_specific(candidates: list, query: str, recognized: list[str]) -> list:
    """A recognized longer name wins over its shorter organiser-preference prefix.

    Complete unedited catalogue names also qualify across mechanical script
    conversion. A name mention never bypasses the subsequent qualification guards.
    Typo and layout guesses keep their existing priority.
    """
    from search.identity_candidates import candidate_identities

    def phrase(candidate: tuple) -> str:
        return normalize(candidate[4]["source"] if candidate[4] else candidate[3][0]["matched"])

    # A sourced alias spelling the whole requested identity across scripts is as
    # reliable as a literal match: its shorter family prefix cannot outrank it.
    identity = compact(transliterate(_family_label(query)))
    reliable = recognized + [
        phrase(candidate)
        for candidate in candidates
        if (match := _match(query, phrase(candidate))) and (
            match[0] >= 95
            or (
                match[1] == "translit"
                and candidate[4] is not None
                and compact(transliterate(_family_label(phrase(candidate)))) == identity
            )
        )
    ]
    # A complete sourced literal-кроме alias already protected that token from
    # negation syntax. Its embedded shorter product cannot replace that identity.
    # Keep full literal catalogue-name collisions and unrelated alias rules intact.
    literal_aliases = [
        phrase(candidate)
        for candidate in candidates
        if candidate[4] and candidate[4]["type"] in {"alias", "slang"}
        and candidate[4]["target"].startswith("group:")
        and "кроме" in phrase(candidate).split()
        and phrase(candidate) == query
    ]
    # The helper sees only names already admitted by the ordinary matcher, not
    # the full catalogue or unsourced aliases. It must confirm the complete name;
    # a fuzzy first-token repair cannot displace a literal shorter identity.
    identities = {
        entity["product_key"]: {"product_key": entity["product_key"], "name": entity["name"]}
        for _, _, label, entities, row in candidates
        if row is None and label in {"exact", "normalization", "translit"}
        for entity in entities if entity["kind"] == "product"
    }
    sourced = {
        compact(transliterate(proposal["source_name"]))
        for proposal in candidate_identities(query, identities.values())
        if not proposal["evidence"]["correction"]
    }
    # Retain the displaced prefix's priority. Otherwise an incidental exact
    # category token inside the longer name can win after its short name leaves.
    priorities = {
        longer: max((candidate[0] for candidate in candidates
                     if len(longer) > len(shorter := compact(transliterate(phrase(candidate))))
                     and longer.startswith(shorter)), default=0)
        for longer in sourced
    }
    return [
        (max(candidate[0], priorities.get(compact(transliterate(phrase(candidate))), 0)),
         *candidate[1:])
        if candidate[4] is None and candidate[3][0]["kind"] == "product" else candidate
        for candidate in candidates
        if not any(
            len(compact(longer)) > len(compact(phrase(candidate)))
            and compact(longer).startswith(compact(phrase(candidate)))
            for longer in reliable
        )
        and not any(
            len(longer) > len(shorter := compact(transliterate(phrase(candidate))))
            and longer.startswith(shorter)
            for longer in sourced
        )
        and not (
            candidate[4] is None and candidate[3][0]["kind"] == "product"
            and any(len(longer) > len(phrase(candidate)) and _contains(longer, phrase(candidate))
                    for longer in literal_aliases)
        )
    ]


def _contains(text: str, phrase: str) -> bool:
    return bool(phrase) and f" {phrase} " in f" {text} "


def _family_member(product: Product, family: str) -> bool:
    """A family starts the identity, optionally after a catalogue display descriptor.

    A mention inside another product's name is compatibility evidence, not identity.
    Exact catalogue-name lookup remains independent of this expansion rule.
    """
    name = normalize(product.name)
    name = re.sub(r"^(?:операционная система|облачная платформа|программа|по) ", "", name)
    phrase = normalize(family)
    # Sources may omit the vendor (Windows Server vs Microsoft Windows Server).
    vendor = " ".join(word for word in normalize(product.vendor).split() if word not in _LEGAL)
    if vendor and not _contains(phrase, vendor) and name.startswith(vendor + " "):
        name = name[len(vendor) + 1 :]
    words = name.split()
    family_key = compact(phrase)
    starts_family = any(
        family_key == "".join(words[:end]) for end in range(1, len(words) + 1)
    )
    return starts_family and not re.search(
        r"\bsupport\b|поддерж\w*|сопровожд\w*|\bcompatible\b|совместим\w*|"
        r"\bconnector\b|коннектор\w*|\bintegration\b|интеграц\w*",
        name,
    )


def _source_prefix(query: str, phrase: str) -> bool:
    """Complete only a multiword source's final token, after at least three letters."""
    words = _identity(query).split()
    source_words = phrase.split()
    return (
        len(words) >= 2
        and len(words) == len(source_words)
        and words[:-1] == source_words[:-1]
        and len(words[-1]) >= 3
        and source_words[-1].startswith(words[-1])
    )


def _display_identity(text: str) -> str:
    """Ignore catalogue presentation words, retaining the product's own labels."""
    return re.sub(
        r"^(?:операционная система|облачная платформа|программа|по) ", "", normalize(text)
    )


def _sourced_year_identity(product: Product, query: str, year: int) -> dict | None:
    """A complete primary SKU title can retain a historical group identity.

    Group display names can name a later release. Neither a support mention nor
    a number in licensing/compatibility prose proves the requested identity.
    """
    identity = _identity(_display_identity(query))
    if set(re.findall(r"(?<![\w.])20\d{2}(?![\w.])", query)) != {str(year)}:
        return None
    if not identity or not set(identity.split()) <= set(
        _identity(_display_identity(product.name)).split()
    ):
        return None
    for variant in product.variants:
        primary = re.split(r"[（(]", variant.name, maxsplit=1)[0].strip()
        if (
            set(re.findall(r"(?<![\w.])20\d{2}(?![\w.])", normalize(primary))) == {str(year)}
            and _identity(_display_identity(primary)) == identity
        ):
            return {"sku": variant.sku, "name": primary, "source": "каталог"}
    return None


def _family_words(text: str) -> list[str]:
    """Identity words that can start with a family name, after leading stop words."""
    words = _display_identity(_purchase_text(text)).split()
    while words and words[0] in _STOP:
        words.pop(0)
    return words


def _family_suffix(text: str, source: str) -> tuple[str, str] | None:
    """Locate a whole family prefix, including separator/transliteration/typo repair."""
    words = _family_words(text)
    for end in range(1, len(words) + 1):
        prefix = " ".join(words[:end])
        if compact(prefix) == compact(source):
            return " ".join(words[end:]), "normalization"
        if compact(transliterate(prefix)) == compact(transliterate(source)):
            return " ".join(words[end:]), "translit"
        # Repair the family spelling only. Unknown plan labels never enter fuzzy
        # whole-query expansion, where the longer family name could hide a conflict.
        if (
            len(compact(source)) >= 8
            and len(prefix.split()) == len(source.split())
            and re.findall(r"\d+", prefix) == re.findall(r"\d+", source)
            and fuzz.ratio(prefix, source) >= 84
        ):
            return " ".join(words[end:]), "typo"
    return None


def _qualifier_match(requested: str, observed: str) -> bool:
    """A complete requested label may omit a trailing catalogue display translation."""
    if not requested:
        return True
    if _contains(observed, requested):
        return True
    left, right = requested.split(), observed.split()
    # Only cross-script mechanical spelling repair is allowed here. Require every
    # label token and its digits; a shared family prefix cannot inflate the score.
    if (
        len(left) <= len(right)
        and all(
            a == b
            or (
                bool(re.search("[а-я]", a)) != bool(re.search("[а-я]", b))
                and re.findall(r"\d+", a) == re.findall(r"\d+", b)
                and fuzz.ratio(transliterate(a), transliterate(b)) >= 70
            )
            for a, b in zip(left, right, strict=False)
        )
        and fuzz.ratio(transliterate(requested), transliterate(" ".join(right[: len(left)]))) >= 80
    ):
        return True
    # A mixed-layout display label can survive a corrected family prefix (e.g.
    # an English plan name followed by Russian words typed on Latin keys). Each
    # remaining token must validate against the actual label; dropping a keyboard
    # stop word alone cannot turn an unknown suffix into an existing plan.
    stop = _STOP | {transliterate(word) for word in _STOP}
    repaired = []
    for word in left:
        forms = [
            normalize(correct_layout(word, direction)) for direction in ("ru_to_en", "en_to_ru")
        ]
        if any(form in stop for form in forms):
            continue
        repaired.append((word, forms))
    if not repaired or len(repaired) > len(right):
        return False
    used_layout = False
    for (word, forms), expected in zip(repaired, right, strict=False):
        if transliterate(word) == transliterate(expected):
            continue
        if not any(
            re.findall(r"\d+", form) == re.findall(r"\d+", expected)
            and fuzz.ratio(transliterate(form), transliterate(expected)) >= 84
            for form in forms
        ):
            return False
        used_layout = True
    return used_layout


def _family_label(text: str) -> str:
    words = _identity(text).split()
    stop = {"for", "on", "under"}
    translit_stop = {transliterate(word) for word in _STOP}
    if any(word in translit_stop and len(word) > 1 for word in words):
        stop |= translit_stop
    return " ".join(word for word in words if word not in stop)


def _edition_context_tail(text: str, preserved_constraints: dict) -> str:
    """Remove parsed number spans for syntax matching, never from the request.

    A year or purchased release before the edition label does not invalidate the
    known family. Unparsed numbers and unrelated words still block correction.
    """
    constraints = {**preserved_constraints, **_constraints(text)}
    text = _without_version_marker(text)
    for key in ("version", "year"):
        if (value := constraints.get(key)) is not None:
            text = re.sub(rf"(?<![\w.]){re.escape(str(value))}(?![\w.])", " ", text)
    return normalize(text)


def _correct_edition_marker(
    query: str, rows: list[dict], products: Sequence[Product], preserved_constraints: dict,
) -> str:
    """Repair one marker edit only after a sourced prefix and a separate label.

    This corrects syntax, never the requested edition label. Ordinary words and
    unrecognized product prefixes cannot acquire an edition constraint this way.
    """
    words = query.split()
    constraints = {**_constraints(query), **preserved_constraints}
    for index in range(2, len(words)):
        word = words[index]
        if re.fullmatch(_EDITION_MARKER, word):
            continue
        markers = [
            marker
            for marker in ("edition", "едитион", "эдитион")
            if len(word) >= 6 and DamerauLevenshtein.distance(word, marker) == 1
        ]
        if not markers or not words[index - 1].isalpha():
            continue
        # Literal catalogue evidence wins even when its spelling resembles a
        # marker typo. Repair syntax only when it does not replace a real name.
        year = constraints.get("year")
        if any(
            _identity(_display_identity(product.name)) == _identity(_display_identity(query))
            and (not year or str(year) in normalize(product.name).split())
            for product in products
        ):
            return query
        prefix = " ".join(words[: index - 1])
        prefixes = [prefix]
        # Product labels can themselves contain prepositions. Inspect every
        # later clause; a sourced OS prefix must validate the selected context.
        for platform in re.finditer(r"\b(?:на|под|для|on|under)\s+", prefix):
            context = prefix[platform.end() :]
            if _constraints(context).get("os"):
                prefixes.append(context)
        if any(
            row["type"] in {"alias", "slang"}
            and row["target"].startswith(("family:", "group:"))
            and any(
                (match := _family_suffix(context, normalize(row["source"])))
                and not _edition_context_tail(match[0], constraints)
                for context in prefixes
            )
            for row in rows
        ):
            words[index] = markers[0]
    return " ".join(words)


# The catalogue itself abbreviates this plan in product names, e.g. «КриптоПро CSP
# для Astra Linux SE, Лицензия …» (feed 2026-11-25, also in the committed fixture).
# This is catalogue evidence for one family's label only, not a general initialism.
_ASTRA_LINUX = "astra linux"
_ASTRA_SE = "special edition"


def _expand_astra_se(query: str, products: Sequence[Product], rows: list[dict]) -> str:
    """Spell the catalogue's 'SE' label as Special Edition directly after Astra Linux.

    The family may be any sourced Astra Linux spelling, with the existing whole
    family repair; the SE token itself is literal. Platform clauses never start
    the identity, so their text is kept. A literal catalogue name keeps priority.
    """
    words = _family_words(query)
    if "se" not in words:
        return query
    for row in rows:
        if row["type"] not in {"alias", "slang"}:
            continue
        family = row["target"].split(":", 1)[1] if row["target"].startswith(
            "family:"
        ) else row["source"]
        if compact(family) != compact(_ASTRA_LINUX):
            continue
        request = _family_suffix(query, normalize(row["source"]))
        if not request or request[0].split()[:1] != ["se"]:
            continue
        prefix = " ".join(words[: len(words) - len(request[0].split())])
        identity = _identity(_display_identity(query))
        # Only names with their own SE token can literally be this identity.
        if f" {prefix} se " not in f" {query} " or any(
            _contains(name, "se") and _identity(_display_identity(name)) == identity
            for name in map(normalize, (product.name for product in products))
        ):
            return query
        return f" {query} ".replace(f" {prefix} se ", f" {prefix} {_ASTRA_SE} ", 1).strip()
    return query


def _qualified_families(
    candidates: list,
    query: str,
    products: Sequence[Product],
    rows: list[dict],
    definitions: dict,
    constraints: dict,
    raw_query: str,
) -> tuple[list, bool]:
    """Keep explicit family labels/year before selecting any shorter identity.

    Family vocabulary comes from sourced aliases; labels come from the request and
    real catalogue names. No plan translation or new equivalence is asserted.
    """
    # A complete literal catalogue identity keeps priority, including support
    # products and historical plans which intentionally are not family members.
    if any(
        row is None
        and label in {"exact", "normalization"}
        and (entities[0].get("identity_sku") or (
            _identity(_display_identity(entities[0]["name"]))
            == _identity(_display_identity(query))
            and (
                not constraints.get("year")
                or str(constraints["year"]) in normalize(entities[0]["name"]).split()
            )
        ))
        for _, _, label, entities, row in candidates
        if entities[0]["kind"] == "product"
    ):
        return candidates, False
    # A fully matched sourced group alias proves the identity even when its
    # abbreviation differs from the catalogue display label. Purchase spans may
    # be removed, but extra unknown labels and contradictory named years may not.
    if any(
        row
        and row["type"] in {"alias", "slang"}
        and row["target"].startswith("group:")
        and compact(transliterate(_family_label(query)))
        == compact(transliterate(_family_label(normalize(row["source"]))))
        and (
            not constraints.get("year")
            or not re.search(r"\b20\d{2}\b", normalize(entities[0]["name"]))
            or str(constraints["year"]) in normalize(entities[0]["name"]).split()
        )
        for _, _, _, entities, row in candidates
    ):
        return candidates, False
    if any(
        row["type"] in {"former_name", "successor"} and _identity(query) == normalize(row["source"])
        for row in rows
    ):
        # A directed historical plan name is already a more specific sourced
        # interpretation than the current family's shared prefix.
        return candidates, False
    requests = []
    longest_source = 0
    operator_tail = re.search(r"\b(?:AND|OR)(?:\s+(?:AND|OR))*\s*$", raw_query)
    for row in rows:
        if row["type"] not in {"alias", "slang"} or not row["target"].startswith(
            ("family:", "group:")
        ):
            continue
        source = normalize(row["source"])
        if not (request := _family_suffix(query, source)):
            continue
        tail, correction = request
        group = row["target"].startswith("group:")
        family = source if group else row["target"].split(":", 1)[1]
        if group and not any(
            _family_suffix(entity["name"], source)
            for entity in _resolve(row, products, definitions)
        ):
            # Abbreviations remain explicit aliases, not invented name prefixes.
            continue
        # OS editions/platform clauses already have their own explicit guard.
        if not group and _constraints(normalize(family)).get("os"):
            continue
        longest_source = max(longest_source, len(compact(source)))
        # Purchase/platform clauses are already extracted independently. A task
        # clause is not an edition. Retain other 'для/for' phrases even when no
        # catalogue member has their words: the requested edition may be absent.
        tail = re.split(
            r"\b(?:для (?:отдел\w*|задач\w*)|for (?:department|task)\b)", tail, maxsplit=1
        )[0]
        qualifier = _family_label(_edition_context_tail(tail, constraints))
        year = constraints.get("year")
        if group and operator_tail and qualifier == normalize(operator_tail[0]):
            continue  # Raw uppercase FTS syntax is not a requested plan label.
        if not qualifier and not year:
            if group:
                continue
            # A complete specific sourced family (e.g. a named plan) may itself
            # be absent. Keep available complete families at their original tier;
            # shorter generic aliases must not reinterpret their display labels.
            if _resolve(row, products, definitions) or not any(
                other["type"] in {"alias", "slang"}
                and other["target"].startswith("family:")
                and len(compact(other["source"])) < len(compact(source))
                and (prefix := _family_suffix(source, normalize(other["source"])))
                and prefix[0]
                for other in rows
            ):
                continue
        entities = []
        qualifier_correction = False
        for entity in _resolve(row, products, definitions):
            if constraints.get("edition") and not _contains(
                transliterate(normalize(entity["name"])), constraints["edition"]
            ):
                continue
            suffix = _family_suffix(entity["name"], normalize(family))
            if not suffix:
                continue
            observed = _family_label(suffix[0])
            if not _qualifier_match(qualifier, observed):
                continue
            if year and str(year) not in normalize(entity["name"]).split() and not (
                group and constraints.get("edition") and _constraints(normalize(family)).get("os")
            ):
                continue
            # A matched OS edition need not date its group display name. Keep
            # year in constraints for the existing selected-SKU evaluation.
            qualifier_correction |= not _contains(observed, qualifier)
            entity["matched"] = row["source"]
            entity["requested_identity"] = query
            entities.append(entity)
        if qualifier_correction and correction == "normalization":
            correction = "translit"
        requests.append((len(compact(source)), correction, entities, row))
    if not requests:
        return candidates, False
    # A longer sourced family retains its specificity over a generic family alias.
    requests = [request for request in requests if request[0] == longest_source]
    if not requests:
        return candidates, False
    allowed = {entity["product_key"] for _, _, entities, _ in requests for entity in entities}
    if not allowed:
        constraints["unavailable_identity"] = _unavailable_identity(query)
    narrowed = []
    for score, length, label, entities, row in candidates:
        if row and row["target"].startswith("family:"):
            continue  # Reassemble narrowed family evidence, including label correction.
        entities = [entity for entity in entities if entity.get("product_key") in allowed]
        if entities:
            narrowed.append((score, length, label, entities, row))
    for length, correction, entities, row in requests:
        if entities:
            label = mechanism(row) if correction == "normalization" else correction
            narrowed.append((100, length, label, entities, row))
    return narrowed, True


def _composed_alias(
    query: str,
    products: Sequence[Product],
    rows: list[dict],
    definitions: dict,
    constraints: dict,
) -> tuple[str, dict, str] | None:
    """Spell a family by its canonical name when a longer sourced name then applies.

    A sourced family alias (e.g. a Cyrillic spelling) names its canonical family,
    while longer sourced names (family plus plan abbreviation) are usually written
    only with the canonical spelling. Rewrite just the family words when the
    canonical name and the request's complete remaining label form another sourced
    alias with catalogue members. The label is compared mechanically (separators,
    script), never repaired, so unknown or different plans keep their own identity.
    """
    text = _entity_text(query)
    words = _family_words(text)
    for row in rows:
        if row["type"] not in {"alias", "slang"} or not row["target"].startswith("family:"):
            continue
        source = normalize(row["source"])
        family = normalize(row["target"].split(":", 1)[1])
        if compact(transliterate(source)) == compact(transliterate(family)):
            continue  # Already the canonical spelling: nothing to compose.
        if not (request := _family_suffix(text, source)) or not request[0]:
            continue
        tail, correction = request
        label = _family_label(_edition_context_tail(tail, constraints))
        if not label:
            continue
        spelled = " ".join(words[: len(words) - len(tail.split())])
        composed = compact(transliterate(f"{family} {label}"))
        if f" {spelled} " not in f" {query} " or not any(
            other["type"] in {"alias", "slang"}
            and other["target"].startswith(("family:", "group:"))
            and compact(transliterate(_family_label(normalize(other["source"])))) == composed
            and _resolve(other, products, definitions)
            for other in rows
        ):
            continue
        return f" {query} ".replace(f" {spelled} ", f" {family} ", 1).strip(), row, correction
    return None


def _identity_brand_repair(
    query: str, products: Sequence[Product], rows: list[dict], definitions: dict,
) -> tuple[str, dict] | None:
    """Use complete supplied-name proposals to repair only a leading brand.

    The untouched suffix still passes through the ordinary qualification guards.
    Proposals inside later clauses never rewrite another requested identity.
    """
    from search.identity_candidates import candidate_identities

    text = _entity_text(query)
    # Reuse the existing vocabulary shortlist and source-prefix resolver. The
    # helper receives those identities rather than scanning the full catalogue.
    shortlisted = {
        entity["product_key"]
        for candidate in _fuzzy(_identity(text), products, rows, definitions)
        for entity in candidate[3] if entity["kind"] == "product"
    }
    aliases = {}
    for row in rows:
        if row["type"] not in {"alias", "slang"} or not row["target"].startswith(
            ("family:", "group:")
        ) or not _family_suffix(text, normalize(row["source"])):
            continue
        for entity in _resolve(row, products, definitions):
            key = entity["product_key"]
            shortlisted.add(key)
            aliases.setdefault(key, []).append(row["source"])
    identities = [
        {"product_key": product.product_key, "name": product.name,
         "aliases": aliases.get(product.product_key, [])}
        for product in products if product.product_key in shortlisted
    ]
    proposals = [
        proposal for proposal in candidate_identities(text, identities)
        if all(word in _STOP for word in text[:proposal["start"]].split())
    ]
    # A complete unedited identity keeps priority over every typo proposal.
    if any(
        not proposal["evidence"]["correction"]
        and _family_label(text) == _family_label(normalize(proposal["source_name"]))
        for proposal in proposals
    ):
        return None
    for proposal in proposals:
        if proposal["mechanism"] != "typo":
            continue
        start = proposal["start"]
        end = text.index(" ", start) if " " in text[start:] else len(text)
        # Preserve every token after the initial brand, including unknown labels,
        # years and version syntax. Mechanical script conversion is the helper's.
        brand = normalize(proposal["source_name"]).split()[0]
        if query[:end] == text[:end]:
            corrected = query[:start] + brand + query[end:]
            proposal["sources"] = [
                evidence(row) for row in rows
                if row["type"] in {"alias", "slang"}
                and row["target"].startswith(("family:", "group:"))
                and _family_suffix(corrected, normalize(row["source"]))
                and any(entity.get("product_key") == proposal["product_key"]
                        for entity in _resolve(row, products, definitions))
            ]
            return corrected, proposal
    return None


def _vendor_product_query(
    candidate: tuple, query: str, products: Sequence[Product], rows: list[dict],
) -> tuple[str, list[Product]] | None:
    """Compose a sourced vendor spelling with a complete catalogue-name prefix.

    A brand must occur at the start of that vendor's own product name, backed by
    its vendor forms, another sourced vendor alias, or its catalogue vendor URL.
    Every remaining identity token must match in order; this is not fuzzy repair.
    The caller reinterprets the complete query through the ordinary guards.
    """
    row = candidate[4]
    if not row or row["type"] not in {"alias", "slang"} or not all(
        entity["kind"] == "vendor" for entity in candidate[3]
    ):
        return None
    source = normalize(row["source"])
    words = _family_words(_entity_text(query))
    prefix = source.split()
    if words[:len(prefix)] != prefix or not _contains(query, source):
        return None
    tail = " ".join(words[len(prefix):])
    if not _family_label(tail):
        return None
    vendors = {_vendor_key(entity["vendor"]) for entity in candidate[3]}
    aliases = {
        normalize(other["source"]) for other in rows
        if other["type"] in {"alias", "slang"} and other["target"].startswith("vendor:")
        and _vendor_key(other["target"].split(":", 1)[1]) in vendors
    }
    proposals: dict[str, dict[str, Product]] = {}
    for product in products:
        if _vendor_key(product.vendor) not in vendors:
            continue
        name = normalize(product.name)
        brands = _vendor_forms(product) | aliases
        if product.vendor_url:
            url = urlsplit(product.vendor_url)
            slug = normalize(unquote(url.path.rstrip("/").rsplit("/", 1)[-1]))
            if url.scheme in {"http", "https"} and url.netloc and slug:
                brands.add(slug)  # Still requires the literal name prefix below.
        for brand in sorted(brands):
            if brand == source or not name.startswith(brand + " "):
                continue
            requested = compact(transliterate(_family_label(f"{brand} {tail}")))
            observed = transliterate(_family_label(name)).split()
            if any(requested == "".join(observed[:end])
                   for end in range(1, len(observed) + 1)):
                composed = f" {query} ".replace(f" {source} ", f" {brand} ", 1).strip()
                proposals.setdefault(composed, {})[product.product_key] = product
    if not proposals:
        return None
    composed = next(iter(proposals))
    return composed, list(proposals[composed].values())


def _layout_query(
    query: str,
    products: Sequence[Product],
    rows: list[dict],
    *,
    preserve_native: bool,
    definitions: dict,
) -> str | None:
    """Convert raw keyboard keys, then validate against exact/separator vocabulary."""
    normalized = normalize(query)
    names = {normalize(p.name) for p in products}
    names.update(normalize(p.vendor) for p in products if p.vendor)

    def recognized(text: str) -> bool:
        entity_text = _entity_text(text)
        identity = _identity(entity_text)
        phrases = names | {
            normalize(row["source"])
            for row in rows
            if (
                row["type"] not in {"former_name", "successor"}
                or identity == normalize(row["source"])
            )
            and (not row["source"].isdigit() or identity == row["source"])
        }
        return any(
            text == phrase or ((match := _match(text, phrase)) and match[0] >= 95)
            for phrase in phrases
        )

    def convert(text: str, direction: str) -> str:
        # A native preposition may precede an OS typed with the wrong keyboard.
        # Preserve that syntax only when the converted following clause proves
        # an actual platform; otherwise convert the complete raw keyboard text.
        for match in re.finditer(r"\b(?:на|под|для|on|under)\s+", text):
            suffix = normalize(correct_layout(text[match.end() :], direction))
            clause = normalize(match[0] + suffix)
            if _entity_text(clause) != clause:
                return normalize(
                    correct_layout(text[: match.start()], direction) + match[0] + suffix
                )
        return normalize(correct_layout(text, direction))

    if preserve_native and recognized(normalized):
        return None
    for direction in ("ru_to_en", "en_to_ru"):
        corrected = convert(query, direction)
        if corrected != normalized and recognized(corrected):
            return corrected
        # A punctuation key may be decoration rather than a letter. Validate the
        # stripped interpretation separately and return its complete query, so
        # platform and edition guards never receive the rejected raw spelling.
        corrected = convert(normalized, direction)
        corrected_entity = normalize(correct_layout(_entity_text(normalized), direction))
        if corrected != normalized and (recognized(corrected) or recognized(corrected_entity)):
            return corrected
    # A converted complete name may also carry a one-edit leading brand typo. Only
    # after both directions fail, accept it when whole-name brand repair validates it.
    for direction in ("ru_to_en", "en_to_ru"):
        corrected = convert(normalized, direction)
        if corrected != normalized and _identity_brand_repair(
            corrected, products, rows, definitions
        ):
            return corrected
    return None


@lru_cache(maxsize=256)
def _joined_spans(query: str) -> set[str]:
    words = query.split()
    return {
        "".join(words[start:end])
        for start in range(len(words))
        for end in range(start + 1, len(words) + 1)
    }


@lru_cache(maxsize=256)
def _query_forms(query: str) -> tuple:
    return (
        _joined_spans(query),
        lemmas(query),
        [normalize(correct_layout(query, direction)) for direction in ("ru_to_en", "en_to_ru")],
        transliterate(query),
    )


@lru_cache(maxsize=65536)
def _match(query: str, phrase: str) -> tuple[int, str] | None:
    if _contains(query, phrase):
        return (100, "exact")
    joined, morphology, layouts, translit = _query_forms(query)
    # Joining applies to whole token spans, never arbitrary substrings.
    if phrase.replace(" ", "") in joined:
        return (95, "normalization")
    if _contains(morphology, lemmas(phrase)):
        return (90, "morphology")
    for layout in layouts:
        if _contains(layout, phrase):
            return (85, "layout")
    if _contains(translit, transliterate(phrase)):
        return (80, "translit")
    return None


def _semantic_member(slug: str, product: Product) -> bool:
    """Require a product identity; raw ancestor labels are not semantic membership."""
    if slug == "routers":
        return router_evidence(product)["complete"]
    name = normalize(product.name)
    leaf = normalize(product.category_path[-1]) if product.category_path else ""
    patterns = {
        "servers": (
            r"^(?:(?:rack|tower|стоечный|напольный) )?"
            r"(?:сервер|микросервер|server|microserver|superserver)\b"
        ),
        "notebooks": r"^(?:ноутбук|notebook|laptop)\b",
        "windows-os": (
            r"^(?:операционная система )?(?:microsoft )?windows"
            r"(?:$| (?:\d+\b|server\b|multipoint\b|e[35]\b))"
        ),
        "office-suites": (
            r"^(?:облачная платформа )?"
            r"(?:microsoft (?:office|365)\b|мойофис\b|р7 офис\b)"
        ),
        "server-software": r"сервер|\bserver\b",
        "remote-access": r"^(?:удален\w* доступ|remote|anydesk|teamviewer|rudesktop|rms)\b",
    }
    exclusions = {
        "servers": (
            r"шасси|опци\w*|комплект|процессор|память|блок питания|рейк|chassis|"
            r"\boptions?\b|рабочая станция|workstation"
        ),
        "windows-os": r"\bcal\b|remote desktop services|rights management|external connector",
        "office-suites": (
            r"security|audit|control management|outlook|publisher|word|excel|"
            r"powerpoint|access|почта|mail"
        ),
        "antivirus": r"services|услуг|safe kids|password|менеджер паролей",
    }
    if slug in exclusions and re.search(exclusions[slug], name):
        return False
    if slug == "network-switches":
        # A complete switch may start with its vendor/model rather than the
        # equipment noun. Component/service nouns anywhere in the title or its
        # functional leaf remain contrary evidence, even after the word Switch.
        # Broad ancestors and compatibility descriptions never prove identity.
        if re.search(
            r"\b(?:support|maintenance|services?|software|licen[cs]es?|subscriptions?|"
            r"transceivers?|adapters?|cables?|modules?|routers?|antennas?|"
            r"kits?|fans?|blowers?|brackets?|rails?|chassis|cards?|boards?|"
            r"assembl(?:y|ies)|parts?|accessor(?:y|ies)|batter(?:y|ies)|psus?|"
            r"поддерж\w*|услуг\w*|лиценз\w*|продлен\w*|программ\w*|"
            r"модул\w*|адаптер\w*|кабел\w*|трансивер\w*|маршрутизатор\w*|"
            r"антенн\w*|креплен\w*|вентилятор\w*|комплект\w*|набор\w*|"
            r"аксессуар\w*|сопутствующ\w*|запчаст\w*|зип)\b|"
            r"\b(?:power suppl(?:y|ies)|rack ears?|access points?|wireless bridges?|"
            r"блок\w* питания|запасн\w* част\w*|точк\w* доступа)\b",
            name + " " + leaf,
        ):
            return False
        # Hyphen normalization makes Switch-compatible an ordinary token pair.
        # Check this adjectival use before either leading or trailing noun paths;
        # otherwise an access point can masquerade as a switch after its vendor.
        if re.search(r"\b(?:switch|коммутатор\w*) (?:compatib\w*|совместим\w*)\b", name):
            return False
        vendor = normalize(product.vendor)
        title = name[len(vendor) + 1 :] if vendor and name.startswith(vendor + " ") else name
        if re.match(r"(?:коммутатор|switch)\b", title):
            return True
        # English catalogue titles put Switch after vendor/model descriptors.
        # Russian equipment identities lead with Коммутатор; a later mention
        # can instead describe a telephone accessory or an audio/video hub.
        identity = re.search(r"\bswitch\b", title)
        # Noninitial nouns need a known vendor prefix. Prepositions before the
        # noun identify something *for* a switch, not the switch.
        return title != name and identity is not None and not re.search(
            r"\b(?:for|with|compatible|для|под|совместим\w*)\b", title[: identity.start()]
        )
    if slug == "antivirus":
        # Only the functional leaf, never the broad 'Антивирусы и безопасность' ancestor.
        return bool(
            re.fullmatch(r"антивирусы?(?: для .+)?", leaf)
            or re.search(
                r"\b(?:антивирус\w*|antivirus|anti virus|endpoint security|endpoint protection|"
                r"small office security)\b",
                name,
            )
        )
    return bool(re.search(patterns[slug], name)) if slug in patterns else True


def _category_members(slug: str, scope: dict, products: Sequence[Product]) -> list[Product]:
    # Semantic scopes are not feed IDs. Explicit feed IDs remain separate filters.
    semantic_categories = {
        "servers",
        "notebooks",
        "network-switches",
        "routers",
        "antivirus",
        "windows-os",
        "office-suites",
        "server-software",
        "remote-access",
    }
    members = []
    for product in products:
        if scope.get("product_type") and product.product_type != scope["product_type"]:
            continue
        if scope.get("vendor") and _vendor_key(scope["vendor"]) != _vendor_key(product.vendor):
            continue
        if scope.get("category_id") and scope["category_id"] not in product.category_ids:
            continue
        if scope.get("product_keys") and product.product_key not in scope["product_keys"]:
            continue
        if not _semantic_member(slug, product):
            continue
        # Unrecognised semantic categories require explicit catalogue hints.
        if (
            slug not in semantic_categories
            and not scope.get("category_id")
            and not scope.get("product_keys")
        ):
            continue
        members.append(product)
    return members


def _resolve(row: dict, products: Sequence[Product], definitions: dict) -> list[dict]:
    target = row["target"]
    namespace, name = target.split(":", 1)
    common = {
        "target": target,
        "relation": row["type"],
        "scope": row["scope"],
        "evidence_status": row["evidence_status"],
    }
    if namespace == "group":
        return [
            dict(common, kind="product", product_key=p.product_key, name=p.name)
            for p in products
            if p.product_key == target
        ]
    if namespace == "family":
        return [
            dict(common, kind="product", product_key=p.product_key, name=p.name, family=name)
            for p in products
            if _family_member(p, name)
        ]
    if namespace == "vendor":
        vendors = dict.fromkeys(
            p.vendor for p in products if _vendor_key(p.vendor) == _vendor_key(name)
        )
        return [dict(common, kind="vendor", vendor=vendor, name=vendor) for vendor in vendors]
    scope = {**definitions.get(target, {}), **row}
    if scope.get("vendor") and not any(
        _vendor_key(p.vendor) == _vendor_key(scope["vendor"]) for p in products
    ):
        # Canonical vendor labels can differ from the feed. Infer only from a unique
        # vendor of the exact named software family, retaining the supplied scope evidence.
        vendors = {
            p.vendor
            for p in products
            if p.vendor
            and p.product_type == scope.get("product_type")
            and _contains(normalize(p.name), normalize(row["source"]))
        }
        if len(vendors) == 1:
            scope["vendor"] = vendors.pop()
    members = _category_members(name, scope, products)
    if name == "server-software" and row.get("vendor"):
        # A vendor's named server OS is narrower than the shared server-software target.
        members = [p for p in members if _family_member(p, row["source"])]
        # Windows Server licences for clients/accessories are not the operating system.
        if _contains(normalize(row["source"]), "windows"):
            members = [p for p in members if _semantic_member("windows-os", p)]
    entity = dict(
        common,
        kind="category",
        name=name,
        semantic_category=name,
        product_type=scope.get("product_type"),
        product_keys=[p.product_key for p in members],
        category_ids=list(dict.fromkeys(c for p in members for c in p.category_ids)),
    )
    for field in ("category_id", "vendor"):
        if field in scope:
            entity[field] = scope[field]
    return [entity]


def _vendor_forms(product: Product) -> set[str]:
    """Source names and a corroborated catalogue vendor-page slug, never substrings."""
    names = {normalize(product.vendor), normalize(product.raw_fields.get("vendor", ""))}
    names |= {" ".join(word for word in name.split() if word not in _LEGAL)
              for name in tuple(names)}
    if product.vendor_url:
        url = urlsplit(product.vendor_url)
        slug = normalize(unquote(url.path.rstrip("/").rsplit("/", 1)[-1]))
        # The URL alone cannot invent an alias: its complete token span must
        # also occur in a supplied vendor name (Dell -> Dell Technologies).
        if url.scheme in {"http", "https"} and url.netloc and any(
            _contains(transliterate(name), transliterate(slug)) for name in names
        ):
            names.add(slug)
    return names - {""}


def _mention_spans(words: list[str], phrase: str) -> list[tuple[int, int]]:
    """The shortest token span matching a phrase at each start, including joined names."""
    matches = []
    for start in range(len(words)):
        for end in range(start + 1, len(words) + 1):
            if not _match(" ".join(words[start:end]), phrase):
                continue
            if end > start + 1 and (
                _match(" ".join(words[start + 1:end]), phrase)
                or _match(" ".join(words[start:end - 1]), phrase)
            ):
                break
            matches.append((start, end))
            break
    return matches


def _separate_mentions(query: str, category: str, vendor: str) -> bool:
    """The category and vendor need independent token spans, including joined names."""
    words = query.split()
    return any(left_end <= right_start or right_end <= left_start
               for left_start, left_end in _mention_spans(words, category)
               for right_start, right_end in _mention_spans(words, vendor))


def _vendor_mentions(candidates: list, query: str, category_phrase: str,
                     products: Sequence[Product]) -> list:
    """Vendor candidates and catalogue vendor forms outside the category's own span."""
    vendors = [c for c in candidates if all(e["kind"] == "vendor" for e in c[3])
               and not _match(category_phrase, normalize(c[3][0]["matched"]))]
    forms = {}
    sources = set()
    for product in products:
        source = (product.vendor, product.vendor_url, product.raw_fields.get("vendor", ""))
        if product.vendor and source not in sources:
            sources.add(source)
            forms.setdefault(product.vendor, set()).update(_vendor_forms(product))
    for vendor, phrases in forms.items():
        for phrase in sorted(phrases):
            if not _match(category_phrase, phrase) and (match := _match(query, phrase)):
                score, label = match
                vendors.append((score, len(phrase), label, [{
                    "kind": "vendor", "vendor": vendor, "name": vendor, "matched": phrase,
                }], None))
    return [c for c in vendors if _separate_mentions(
        query, category_phrase, normalize(c[3][0]["matched"]))]


def _hardware_vendor_scope(selected: list, candidates: list, query: str,
                           products: Sequence[Product]) -> list:
    """Combine a complete-equipment category and an independently sourced vendor."""
    if not selected or any(
        e["kind"] not in {"vendor", "category"}
        or (e["kind"] == "category" and e.get("product_type") != "электроника")
        for e in selected[0][3]
    ):
        return selected
    hardware = [c for c in candidates if all(
        e["kind"] == "category" and e.get("product_type") == "электроника" for e in c[3]
    )]
    if not hardware:
        return selected
    category = max(hardware, key=lambda c: (c[0], c[1]))
    category_phrase = normalize(category[3][0]["matched"])
    vendors = _vendor_mentions(candidates, query, category_phrase, products)
    if not vendors:
        return selected
    best = max((c[0], c[1]) for c in vendors)
    vendors = [c for c in vendors if (c[0], c[1]) == best]
    by_key = {p.product_key: p for p in products}
    scoped = []
    seen = set()
    for candidate in vendors:
        for vendor in candidate[3]:
            for entity in category[3]:
                key = (entity.get("target"), vendor["vendor"])
                if key in seen or (entity.get("vendor") and entity["vendor"] != vendor["vendor"]):
                    continue
                seen.add(key)
                members = [by_key[k] for k in entity["product_keys"]
                           if by_key[k].vendor == vendor["vendor"]]
                scoped.append({**entity, "vendor": vendor["vendor"],
                               "product_keys": [p.product_key for p in members],
                               "category_ids": list(dict.fromkeys(
                                   c for p in members for c in p.category_ids))})
    if not scoped:
        return selected
    # Retain both mechanisms and any curated alias provenance without adding a
    # standalone vendor entity that could widen an empty category intersection.
    return [(*category[:3], scoped, category[4]),
            *((c[0], c[1], c[2], [], c[4]) for c in vendors)]


@lru_cache(maxsize=65536)
def _content_words(name: str) -> str:
    """A product name without the stop words that a request's identity omits."""
    return " ".join(word for word in normalize(name).split() if word not in _STOP)


def _leading_name(product: Product, words: list[str]) -> bool:
    """A name starts with these complete words, optionally after its vendor.

    A quoted catalogue title such as «Континент» is the product's own name too.
    """
    name = _display_identity(product.name).split()
    vendor = [word for word in normalize(product.vendor).split() if word not in _LEGAL]
    forms = [name, name[len(vendor):]] if vendor and name[:len(vendor)] == vendor else [name]
    forms += [normalize(title).split() for title in re.findall(r"«([^«»]+)»", product.name)]
    return any(form[:len(words)] == words for form in forms)


def _software_brand_scope(selected: list, candidates: list, query: str,
                          products: Sequence[Product], definitions: dict) -> list:
    """Rank a separately named brand's category members first, then the other members.

    The brand is literal catalogue text outside the category phrase: a vendor form,
    the leading words of member names, or a product name containing the whole
    request. An explicitly enumerated scope (sourced keys or feed category) is not
    exhaustive, so a product so named outside it follows as its own exact identity;
    a semantic category's rule already decided that product is another kind.
    Spelling corrections and vocabulary aliases are no stronger evidence than the
    category phrase itself, so they keep its order. Vendor-specific categories and
    hardware keep their own scope rules.
    """
    if not selected or not selected[0][3] or any(
        e["kind"] != "category" or e.get("product_type") == "электроника" or e.get("vendor")
        for e in selected[0][3]
    ):
        return selected
    category = selected[0]
    phrase = normalize(category[3][0]["matched"])
    words = query.split()
    spans = _mention_spans(words, phrase)
    if not spans:
        return selected
    start, end = spans[0]
    # Purchase, version and stop words around the category phrase name no brand.
    runs = [run for run in (_identity(" ".join(part)).split()
                            for part in (words[:start], words[end:]))
            if any(char.isalpha() for char in "".join(run))]
    if not runs:
        return selected
    members = {key for entity in category[3] for key in entity["product_keys"]}
    by_key = {p.product_key: p for p in products}
    brands = {}
    for candidate in _vendor_mentions(candidates, query, phrase, products):
        if candidate[2] != "exact":
            continue
        for vendor in candidate[3]:
            brands.setdefault(vendor["matched"], set()).update(
                key for key in members if by_key[key].vendor == vendor["vendor"]
            )
    for run in runs:
        # Longest spans that start member names, e.g. «Dr.Web» in «Dr.Web Katana»;
        # each named brand of «dr.web или kaspersky» is read in turn.
        position = 0
        while position < len(run):
            for size in range(len(run) - position, 0, -1):
                prefix = run[position:position + size]
                if len(compact(" ".join(prefix))) < 2 or not any(
                    char.isalpha() for char in "".join(prefix)
                ):
                    continue
                if keys := {key for key in members if _leading_name(by_key[key], prefix)}:
                    brands.setdefault(" ".join(prefix), set()).update(keys)
                    position += size
                    break
            else:
                position += 1
    row = category[4] or {}
    scope = {**definitions.get(row.get("target"), {}), **row}
    enumerated = bool(scope.get("product_keys") or scope.get("category_id"))
    identity = _identity(query)
    named = [p for p in (products if enumerated else map(by_key.get, members))
             if _contains(_content_words(p.name), identity)]
    if inside := {p.product_key for p in named if p.product_key in members}:
        brands.setdefault(identity, set()).update(inside)
    # One entity per brand that adds members: a vendor and its own name prefix
    # usually describe the same products, and the first mention explains them.
    claimed = set()
    for brand, keys in brands.items():
        brands[brand] = keys - claimed
        claimed |= keys
    scoped = [
        {**entity, "brand": brand, "matched": brand,
         "product_keys": [key for key in entity["product_keys"] if key in keys],
         "category_ids": list(dict.fromkeys(
             c for key in entity["product_keys"] if key in keys
             for c in by_key[key].category_ids))}
        for brand, keys in brands.items()
        for entity in category[3]
        if keys.intersection(entity["product_keys"])
    ]
    outside = [
        {"kind": "product", "product_key": p.product_key, "name": p.name, "matched": identity}
        for p in named if p.product_key not in members
    ]
    if not scoped and not outside:
        return selected
    # The brand's literal evidence outranks the category phrase alone; the category
    # still describes the intent and keeps every other member after the brand.
    return [
        *([(category[0], category[1], "exact", scoped, category[4])] if scoped else []),
        *selected,
        *([(category[0], len(identity), "exact", outside, None)] if outside else []),
    ]


def understand(
    query: str, products: Sequence[Product], knowledge_dir: str | Path = "knowledge"
) -> QueryUnderstanding:
    """Interpret query without changing products, SKU names or license requirements.

    constraints.edition retains a normalized '<label> edition' identity. An absent
    explicit edition yields no substituted product entity and never triggers fuzzy repair.
    An edition inside a platform clause is retained separately as constraints.os_edition.
    Cyrillic edition spellings retain mechanical transliteration, without equating plans.
    """
    positive, exclusions, sources = _scoped_negations(query, products, knowledge_dir)
    result = _disjunction(positive, products, knowledge_dir) or _understand(
        positive, products, knowledge_dir
    )
    result.normalized = normalize(query)
    if exclusions:
        result.constraints["excluded_entities"] = exclusions
        result.sources.extend(source for source in sources if source not in result.sources)
    return result


def _disjunction(
    query: str, products: Sequence[Product], knowledge_dir: str | Path
) -> QueryUnderstanding | None:
    """Resolve two choices, protecting literal catalogue/alias separator spans.

    Emit bounded concrete product selectors so ordinary ranking cannot expand a
    broad family/vendor on one side and crowd the other choice out of the top four.
    Unknown choices stay visible in the matched evidence used by card explanations.
    """
    separators = list(re.finditer(r"\b(?:или|or)\b|/", query, re.IGNORECASE))
    if not separators:
        return None
    # Capacities and dimensions are parts of a specification, not alternatives.
    if re.search(r"\d\s*/\s*\d", query):
        return None
    rows = load_knowledge(knowledge_dir)
    # Normalization discards '/', so compare raw separator-bearing vocabulary
    # before deciding whether punctuation is an operator.
    normalized = normalize(query)
    literal_names = [p.name for p in products] + [row["source"] for row in rows]
    if any(re.search(r"\b(?:или|or)\b|/", name, re.IGNORECASE)
           and (_contains(normalized, normalize(name))
                or normalize(_purchase_text(query.casefold())) == normalize(name)
                or _identity(normalized) == normalize(name))
           for name in literal_names):
        return None
    if len(separators) != 1:
        return None
    # Reuse the complete identity parser for qualified and repaired names. A
    # prefix such as "цена" or a leading typo must not turn a literal slash into
    # an operator. Partial catalogue names can also retain a slash (3G/LTE).
    whole = _understand(query, products, knowledge_dir)
    literal_keys = {p.product_key for p in products
                    if re.search(r"\b(?:или|or)\b|/", p.name, re.IGNORECASE)}
    if any(e.get("product_key") in literal_keys for e in whole.entities):
        return None
    slash_pairs = {normalize(m.group()) for name in literal_names
                   for m in re.finditer(r"\w+\s*/\s*\w+", name)}
    if any(normalize(m.group()) in slash_pairs
           for m in re.finditer(r"\w+\s*/\s*\w+", query)):
        return None
    separator = separators[0]
    parts = [query[:separator.start()].strip(), query[separator.end():].strip()]
    if not all(parts):
        return None
    # An order size before both names or after both names scopes over the
    # complete choice. Keep counts between names local, just like terms/OS.
    # Work on raw spans so literal separators and fractional terms keep their
    # guards above, and reuse exactly the count syntax accepted by constraints.
    shared_counts = {}
    for side, prefix in ((0, True), (1, False)):
        part = parts[side]
        spans = []
        for match in re.finditer(
            rf"\b(?:(?:для|на|for|on|under)\s+)?{_COUNT}\b", part, re.IGNORECASE
        ):
            # A word boundary also occurs inside 1.5 or 10–20. Do not remove
            # that suffix and turn an unresolved numeric request into a name.
            # Slice raw offsets first, then use the parser's numeric NFKC view.
            numeric_prefix = unicodedata.normalize("NFKC", part[:match.start(1)])
            if re.search(r"[.,/⁄+\-−‐‑‒–—―~∼〜]\s*$", numeric_prefix):
                continue
            outside = part[:match.start()] if prefix else part[match.end():]
            # Only request framing may occur beyond a common count. A name or
            # another condition there makes it a condition of this choice.
            if set(normalize(outside).split()) - _STOP:
                continue
            count = {key: value for key, value in _constraints(normalize(match[0])).items()
                     if key in {"users", "devices"}}
            if any(key in shared_counts and shared_counts[key] != value
                   for key, value in count.items()):
                return None
            shared_counts.update(count)
            spans.append(match.span())
        for start, end in reversed(spans):
            part = part[:start] + " " + part[end:]
        parts[side] = part.strip()
    understood = [_understand(part, products, knowledge_dir) for part in parts]
    # A shared category ("Dr.Web или Kaspersky антивирус") keeps its full
    # membership and brand priorities in the ordinary category parser.
    if any(entity["kind"] == "category" for side in understood for entity in side.entities):
        return None
    # A vendor mention alone cannot resolve the model words beside it. Let the
    # ordinary ranker retain those words instead of selecting arbitrary SKUs.
    if any(side.intent == "vendor" and not any(
        _identity(normalize(part)) == _identity(normalize(e.get("matched", "")))
        for e in side.entities if e["kind"] == "vendor"
    ) for part, side in zip(parts, understood, strict=True)):
        return None
    # Different licence requirements need separate per-choice SKU evaluation;
    # the shared rank contract currently accepts one common constraint mapping.
    constraints = [
        {k: v for k, v in side.constraints.items()
         if k != "unavailable_identity"
         and (k != "os" or re.search(_PLATFORM_CLAUSE, normalize(part)))}
        for part, side in zip(parts, understood, strict=True)
    ]
    if any(key in conditions and conditions[key] != value
           for conditions in constraints for key, value in shared_counts.items()):
        return None
    constraints = [{**shared_counts, **conditions} for conditions in constraints]
    if any(constraints[0][key] != constraints[1][key]
           for key in constraints[0].keys() & constraints[1].keys()):
        return None
    if any(constraints[0].get(key) != constraints[1].get(key)
           for key in (constraints[0].keys() | constraints[1].keys()) - {"version", "year"}):
        return None
    preferred = {row["target"] for row in rows
                 if row["evidence_status"] == "catalog_documented"}
    choices = []
    for part, side in zip(parts, understood, strict=True):
        keys = {entity["product_key"] for entity in side.entities
                if entity["kind"] == "product"}
        vendors = {entity["vendor"] for entity in side.entities if entity["kind"] == "vendor"}
        # An exact leading brand/family in catalogue names is sufficient for a
        # broad choice (e.g. Kaspersky); incidental description mentions are not.
        members = [] if side.constraints.get("unavailable_identity") else [
            p for p in products if p.product_key in keys or p.vendor in vendors
            or (not side.entities and (
                normalize(p.name).startswith(normalize(part) + " ")
                or _display_identity(p.name) == normalize(part)
            ))
        ]
        members.sort(key=lambda p: (p.product_key not in preferred, not p.available,
                                    p.min_price is None))
        choices.append(members[:2])
    if not any(choices):
        return None
    # A bare term or edition label is not an unknown alternative product. Keep
    # the whole-query parser's malformed-number and unavailable-plan guards.
    if any(not members and (
        conditions or re.search(r"\b(?:plan|edition|тариф|редакция)\b", normalize(part))
    ) for part, members, conditions in zip(parts, choices, constraints, strict=True)):
        return None
    unknown = [part for part, members in zip(parts, choices, strict=True) if not members]
    # An unresolved phrase can be a compound identity, an unfinished comparison,
    # or licence prose. Only a bare unknown name gets the A2 missing-half note.
    if any(not re.fullmatch(r"[^\W\d_]+", part, re.UNICODE) for part in unknown):
        return None
    note = "" if not unknown else f"; часть запроса «{unknown[0]}» не распознана в каталоге"
    entities = {}
    for members in choices:
        for product in members:
            entities.setdefault(product.product_key, {
                "kind": "product", "product_key": product.product_key,
                "name": product.name, "matched": product.name + note, "mechanism": "exact",
            })
    return QueryUnderstanding(
        normalized, intent="product", entities=list(entities.values()),
        constraints={**constraints[0], **constraints[1]}, mechanisms=["exact"],
        sources=[source for side in understood for source in side.sources],
    )


_NEGATION = re.compile(r"\b(?:(?:не|без|not|without)\s+|кроме(?:\s+|$))", re.IGNORECASE)


def is_excluded(product: Product, excluded_entities: list[dict]) -> bool:
    """Match resolved retrieval selectors; never infer exclusions from free text."""
    for entity in excluded_entities:
        kind, target = entity.get("kind"), entity.get("target")
        if kind == "product" and target == product.product_key:
            return True
        if kind == "vendor" and isinstance(target, str) and (
            _vendor_key(target) == _vendor_key(product.vendor)
        ):
            return True
        if kind == "category" and isinstance(target, dict) and (
            product.product_key in target.get("product_keys", [])
        ):
            return True
    return False


def positive_query(query: str, excluded_entities: list[dict]) -> str:
    """Remove exactly resolved negative spans, preserving raw positive syntax."""
    spans = []
    for entity in excluded_entities:
        span = entity.get("raw_span")
        if not isinstance(span, dict):
            continue
        start, end = span.get("start"), span.get("end")
        if (type(start) is int and type(end) is int and 0 <= start < end <= len(query)
                and query[start:end] == entity["matched"]):
            spans.append((start, end))
    merged = []
    for start, end in sorted(spans):
        if merged and start < merged[-1][1]:
            merged[-1] = (merged[-1][0], max(end, merged[-1][1]))
        else:
            merged.append((start, end))
    for start, end in reversed(merged):
        query = query[:start] + " " + query[end:]
    for entity in excluded_entities:
        if "raw_span" not in entity:
            query = query.replace(entity["matched"], " ")
    return query


def _english_category_terms(rows: list[dict], definitions: dict) -> list[dict]:
    # Share general terminology between positive and negative scope resolution.
    # A generic token inside a longer identity still admits whole-name typo repair.
    office = definitions.get("category:office-suites")
    if not office:
        return rows
    return [*rows, *({**office, "source": name, "generic_category": True}
                    for name in ("office", "office suites"))]


def _scoped_negations(query: str, products: Sequence[Product], knowledge_dir: str | Path):
    markers = list(_NEGATION.finditer(query))
    if not markers:
        return query, [], []
    # Vocabulary is consulted only for explicit negative syntax. No fuzzy, layout,
    # transliteration or substring repair can create an exclusion.
    rows = load_knowledge(knowledge_dir)
    definitions = {}
    for row in rows:
        if row["target"].startswith("category:") and "product_type" in row:
            previous = definitions.get(row["target"])
            if previous is None or (previous.get("vendor") and not row.get("vendor")):
                definitions[row["target"]] = row
    rows = _english_category_terms(rows, definitions)
    vocabulary = {}
    category_keys = {}
    for product in products:
        for category in product.category_path:
            category_keys.setdefault(category, set()).add(product.product_key)

    def add(phrase, kind, target, source=None, priority=0):
        phrase = normalize(phrase)
        if phrase:
            item = (priority, kind, target, source)
            entries = vocabulary.setdefault(phrase, [])
            if item not in entries:
                entries.append(item)

    for product in products:
        add(product.name, "product", product.product_key, priority=3)
        for name in _vendor_forms(product):
            add(name, "vendor", product.vendor, priority=2)
        if product.vendor_url:
            url = urlsplit(product.vendor_url)
            slug = normalize(unquote(url.path.rstrip("/").rsplit("/", 1)[-1]))
            # A vendor-page slug is corroborated by its own product brand, even
            # when the legal vendor is in another script (Kaspersky / Касперского).
            if url.scheme in {"http", "https"} and url.netloc and slug and (
                normalize(product.name).startswith(slug + " ")
            ):
                add(slug, "vendor", product.vendor, priority=2)
    for category, keys in category_keys.items():
        add(category, "category", {"product_keys": sorted(keys)}, priority=1)
    for row in rows:
        if row["type"] not in {"alias", "slang"}:
            continue
        for entity in _resolve(row, products, definitions):
            kind = entity["kind"]
            target = (entity["product_key"] if kind == "product" else entity["vendor"]
                      if kind == "vendor" else {"product_keys": entity["product_keys"]})
            add(row["source"], kind, target, evidence(row))
    # A literal word inside a complete sourced name is not query syntax. Check
    # exact normalized token context only; fuzzy/translit repair cannot protect
    # (or create) an exclusion marker. This also covers names beginning with кроме.
    literal_names = [phrase.split() for phrase in vocabulary if "кроме" in phrase.split()]
    literal_names.extend(normalize(row["source"]).split() for row in rows
                         if "кроме" in normalize(row["source"]).split()
                         and _resolve(row, products, definitions))

    def literal_krome(marker):
        if marker[0].strip().casefold() != "кроме":
            return False
        before = normalize(query[:marker.start()]).split()
        after = normalize(query[marker.end():]).split()
        for words in literal_names:
            for position, word in enumerate(words):
                if word != "кроме":
                    continue
                left, right = words[:position], words[position + 1:]
                if (not left or before[-len(left):] == left) and after[:len(right)] == right:
                    return True
        return False

    protected_markers = [marker for marker in markers if literal_krome(marker)]
    markers = [marker for marker in markers if marker not in protected_markers]
    exclusions, sources, scoped_spans = [], [], []
    for number, marker in enumerate(markers):
        next_marker = markers[number + 1].start() if number + 1 < len(markers) else len(query)
        tail = query[marker.end():next_marker]
        if re.match(r"(?:только|only)\b", tail, re.IGNORECASE) or (
            marker[0].strip().casefold() == "кроме"
            and re.match(r"(?:того|этого)\b", tail, re.IGNORECASE)
        ):
            continue
        best = None
        # Catalogue punctuation belongs to the identity too. Resolve complete
        # known prefixes before treating commas/semicolons as clause separators;
        # unknown suffixes cannot extend a match merely by sharing some words.
        clause = tail.split("\n", 1)[0]
        for end in re.finditer(r"\S+(?=\s|$)", clause):
            phrase = normalize(clause[:end.end()])
            if phrase in vocabulary:
                best = (end.end(), vocabulary[phrase])
        # Polarity does not depend on resolving a catalogue selector. Unknown
        # negative names and their qualifiers cannot describe the positive item.
        # Resolve complete known names first so their own punctuation stays intact;
        # only then find an explicit clause boundary, preserving decimal commas.
        suffix_start = marker.end() + (best[0] if best else 0)
        boundary_start = suffix_start
        if best and query[suffix_start - 1] in ",;":
            boundary_start -= 1  # A resolved raw span may include its final delimiter.
        boundary = re.search(
            r"(?<!\d),|,(?!\d)|[;\n]|\b(?:but|а|но)\b",
            query[boundary_start:next_marker], re.IGNORECASE,
        )
        scope_end = boundary_start + boundary.end() if boundary else next_marker
        # A following purchase/platform clause constrains the positive request,
        # even without a delimiter. Complete sourced names above take priority;
        # their internal purchase-looking words never split the selector. Edition,
        # version and year alone remain qualifiers of the negative identity.
        purchase = (
            rf"\b(?:(?:for|on|under|для|на)\s+)?"
            rf"(?:{_COUNT}|{_TERM}|{_NEW_LICENSE}|"
            rf"(?:{_LICENSE_NOUN}\s+)?{_RENEWAL}\b)"
        )
        for clause_pattern in (purchase, _PLATFORM_CLAUSE):
            for clause_match in re.finditer(
                clause_pattern, query[suffix_start:scope_end], re.IGNORECASE,
            ):
                # 'без продления' negates the noun itself, not the purchase;
                # only a clause following an identity can end its negative scope.
                if (best or clause_match.start() > 0) and _constraints(
                    normalize(clause_match[0]), term_query=clause_match[0],
                ):
                    scope_end = suffix_start + clause_match.start()
                    break
        scoped_spans.append((marker.start(), scope_end))
        if best is None:
            continue  # No fuzzy repair or invented exclusion for unknown names.
        length, selectors = best
        priority = max(item[0] for item in selectors)
        matched = query[marker.start():marker.end() + length]
        for weight, kind, target, source in selectors:
            if weight != priority:
                continue
            exclusion = {"kind": kind, "target": target, "matched": matched}
            if marker[0].strip().casefold() == "кроме" and any(
                query.startswith(matched, protected.start()) for protected in protected_markers
            ):
                # The same bytes can also occur inside a protected literal name.
                # Retrieval receives the original raw offsets only in this case.
                exclusion["raw_span"] = {"start": marker.start(), "end": marker.end() + length}
            if exclusion not in exclusions:
                exclusions.append(exclusion)
            if source and source not in sources:
                sources.append(source)
    for start, end in reversed(scoped_spans):
        query = query[:start] + " " + query[end:]
    return query, exclusions, sources


def _understand(
    query: str,
    products: Sequence[Product],
    knowledge_dir: str | Path,
    *,
    allow_layout: bool = True,
    allow_brand: bool = True,
    allow_composition: bool = True,
    preserved_constraints: dict | None = None,
    term_query: str | None = None,
) -> QueryUnderstanding:
    normalized = normalize(query)
    rows = load_knowledge(knowledge_dir) if query.strip() else []
    marker = _correct_edition_marker(normalized, rows, products, preserved_constraints or {})
    # A spelled-out catalogue abbreviation is not a typo; only marker repair is.
    interpreted = _expand_astra_se(marker, products, rows)
    result = QueryUnderstanding(
        normalized,
        constraints={
            **_constraints(interpreted, term_query=query if term_query is None else term_query),
            **(preserved_constraints or {}),
        },
    )
    if marker != normalized:
        result.mechanisms.append("typo")
    if query != normalized or interpreted != marker:
        result.mechanisms.append("normalization")
    if any(transliterate(match[0]) != match[0] for match in re.finditer(_EDITION, normalized)):
        result.mechanisms.append("translit")
    if not query.strip():
        return result
    definitions = {}
    recognized = []
    for row in rows:
        if row["target"].startswith("category:") and "product_type" in row:
            previous = definitions.get(row["target"])
            # A vendor-specific expression must not narrow every expression for the category.
            if previous is None or (previous.get("vendor") and not row.get("vendor")):
                definitions[row["target"]] = row
    rows = _english_category_terms(rows, definitions)
    if allow_brand and (repair := _identity_brand_repair(interpreted, products, rows, definitions)):
        corrected_query, proposal = repair
        corrected = _understand(
            corrected_query, products, knowledge_dir, allow_layout=allow_layout,
            allow_brand=False,
            term_query=query if term_query is None else term_query,
            # Raw numeric syntax was parsed before normalization. Recompute OS
            # identity from the corrected brand while retaining those raw values.
            preserved_constraints={key: value for key, value in result.constraints.items()
                                   if key != "os"},
        )
        if proposal["source_kind"] == "name" and _family_label(
            _edition_context_tail(_entity_text(corrected_query), corrected.constraints)
        ) != _family_label(_edition_context_tail(
            normalize(proposal["source_name"]), corrected.constraints
        )):
            # A full-name span cannot prove a trailing unknown plan or label.
            corrected.entities = []
            corrected.intent = "unknown"
            corrected.constraints["unavailable_identity"] = _unavailable_identity(corrected_query)
        corrected.normalized = normalized
        corrected.sources.extend(source for source in proposal["sources"]
                                 if source not in corrected.sources)
        corrected.mechanisms = list(dict.fromkeys([*result.mechanisms, "typo",
                                                   *corrected.mechanisms]))
        for entity in corrected.entities:
            if entity.get("product_key") == proposal["product_key"]:
                entity["mechanism"] = "typo"
                entity["identity_correction"] = proposal
        return corrected
    entity_text = _entity_text(interpreted)
    identity = _identity(entity_text)
    edition = result.constraints.get("edition")
    # A candidate stores priority, phrase length, mechanism, entities and optional provenance.
    candidates = []
    for product in products:
        phrase = normalize(product.name)
        if edition and not _contains(transliterate(phrase), edition):
            continue
        # A platform clause inside a catalogue name belongs to that identity, even
        # with purchase qualifiers. Other products still match platform-free text,
        # so an OS requirement does not become a request for the OS itself.
        product_text = normalized if _entity_text(phrase) != phrase else entity_text
        year_identity = (
            _sourced_year_identity(product, product_text, result.constraints["year"])
            if result.constraints.get("year") else None
        )
        match = (100, "exact") if year_identity else _match(product_text, phrase)
        if match:
            score, label = match
            if label == "layout" and not allow_layout:
                continue
            candidates.append(
                (
                    score
                    + (10 if label == "exact" else 0)
                    + (8 if compact(identity) == compact(phrase) else 0),
                    len(phrase),
                    label,
                    [
                        {
                            "kind": "product",
                            "product_key": product.product_key,
                            "name": product.name,
                            "matched": (
                                normalize(year_identity["name"]) if year_identity else phrase
                            ),
                            **({"identity_sku": year_identity} if year_identity else {}),
                        }
                    ],
                    None,
                )
            )
    for vendor in dict.fromkeys(p.vendor for p in products if p.vendor):
        if match := _match(entity_text, normalize(vendor)):
            score, label = match
            if label == "layout" and not allow_layout:
                continue
            candidates.append(
                (
                    score,
                    len(normalize(vendor)),
                    label,
                    [
                        {
                            "kind": "vendor",
                            "vendor": vendor,
                            "name": vendor,
                            "matched": vendor,
                        }
                    ],
                    None,
                )
            )
    for row in rows:
        phrase = normalize(row["source"])
        match = _match(entity_text, phrase)
        if (
            not match
            and row["target"].startswith("category:")
            and row.get("vendor")
            and _source_prefix(entity_text, phrase)
        ):
            # A specific multiword source completion wins over an incidental exact
            # vendor token (e.g. SER in 'windows ser'), but not an exact product name.
            match = (100, "prefix")
        if not match:
            continue
        score, label = match
        if label == "layout" and not allow_layout:
            continue
        # Company/plan history only applies to its full name, not longer conflicting plans.
        if row["type"] in {"former_name", "successor"} and identity != phrase:
            continue
        if phrase.isdigit() and identity != phrase:
            continue
        if score >= 95:
            recognized.append(phrase)
        entities = _resolve(row, products, definitions)
        if edition:
            entities = [
                entity
                for entity in entities
                if entity["kind"] != "product" or _contains(transliterate(entity["name"]), edition)
            ]
            # Unknown explicit editions also suppress shorter aliases and vendor matches.
            if not entities:
                recognized.append(identity)
        if not entities:
            continue
        if compact(identity) == compact(phrase):
            score += 8
        if label == "exact" and row["target"].startswith("category:"):
            scope = definitions.get(row["target"], {})
            if scope.get("category_id") or scope.get("product_keys"):
                # Explicit vendor/category acceptance scope outranks coincidental product names.
                score += 20
        label = mechanism(row) if label == "exact" else label
        for entity in entities:
            entity["matched"] = row["source"]
        candidates.append((score, len(phrase), label, entities, row))
    scope_candidates = candidates
    # Prefer the most specific exact expression; corrections cannot override exact vocabulary.
    candidates = _prefer_specific(candidates, entity_text, recognized)
    candidates, qualified_family = _qualified_families(
        candidates, entity_text, products, rows, definitions, result.constraints, query
    )
    candidates.sort(key=lambda candidate: (candidate[0], candidate[1]), reverse=True)
    # Only a family request that found no member is respelled, so exact names and
    # complete aliases keep priority over the composed interpretation.
    if allow_composition and qualified_family and not candidates and (
        composition := _composed_alias(interpreted, products, rows, definitions,
                                       result.constraints)
    ):
        composed_query, row, correction = composition
        composed = _understand(
            composed_query, products, knowledge_dir, allow_layout=allow_layout,
            allow_brand=False, allow_composition=False,
            term_query=query if term_query is None else term_query,
            preserved_constraints={key: value for key, value in result.constraints.items()
                                   if key not in {"os", "unavailable_identity"}},
        )
        if composed.entities:
            label = mechanism(row) if correction == "normalization" else correction
            composed.normalized = normalized
            composed.sources = [evidence(row), *(
                source for source in composed.sources if source != evidence(row)
            )]
            composed.mechanisms = list(dict.fromkeys([*result.mechanisms, label,
                                                      *composed.mechanisms]))
            for entity in composed.entities:
                if entity.get("mechanism") not in {"typo", "layout"}:
                    entity["mechanism"] = label
            return composed
    if allow_composition and not qualified_family and candidates and not any(
        entity["kind"] == "product" for entity in candidates[0][3]
    ):
        for candidate in candidates:
            if not (proposal := _vendor_product_query(candidate, interpreted, products, rows)):
                continue
            composed_query, members = proposal
            composed = _understand(
                composed_query, products, knowledge_dir, allow_layout=allow_layout,
                allow_brand=False, allow_composition=False,
                term_query=query if term_query is None else term_query,
                preserved_constraints=result.constraints,
            )
            vendors = {_vendor_key(entity["vendor"]) for entity in candidate[3]}
            keys = {product.product_key for product in products
                    if _vendor_key(product.vendor) in vendors}
            if composed.intent in {"vendor", "unknown"} and not composed.constraints.get(
                "unavailable_identity"
            ):
                # A complete requested prefix can omit trailing catalogue labels
                # (e.g. a display translation). Preserve every admitted member;
                # never choose an arbitrary edition from the vendor's products.
                composed.intent = "product"
                composed.entities = [{
                    "kind": "product", "product_key": product.product_key, "name": product.name,
                } for product in members]
            if composed.intent != "product" or not all(
                entity.get("product_key") in keys for entity in composed.entities
            ):
                continue
            row = candidate[4]
            label = mechanism(row)
            composed.normalized = normalized
            composed.sources = [evidence(row), *(
                source for source in composed.sources if source != evidence(row)
            )]
            composed.mechanisms = list(dict.fromkeys([*result.mechanisms, label,
                                                      *composed.mechanisms]))
            for entity in composed.entities:
                entity["matched"] = entity_text
                entity["mechanism"] = label
                entity["evidence_status"] = row["evidence_status"]
                entity["scope"] = row["scope"]
            return composed
    if allow_layout and (not candidates or candidates[0][2] == "layout"):
        if corrected_query := _layout_query(
            _without_version_marker(_without_platform(_purchase_text(query.casefold()))),
            products, rows, preserve_native=not candidates, definitions=definitions,
        ):
            # Punctuation can be a Cyrillic letter key (e.g. comma -> б). Keep
            # that evidence until conversion; the public payload stays normalized.
            # Reinterpret the complete corrected query before selecting entities, so
            # edition guards, platform clauses and specificity all see the same text.
            corrected = _understand(
                corrected_query,
                products,
                knowledge_dir,
                allow_layout=False,
                preserved_constraints=result.constraints,
                term_query=term_query,
            )
            result.intent = corrected.intent
            result.entities = corrected.entities
            result.sources = corrected.sources
            for entity in result.entities:
                entity["mechanism"] = "layout"
            for key, value in corrected.constraints.items():
                result.constraints.setdefault(key, value)
            result.mechanisms.append("layout")
            return result
    if candidates:
        top = candidates[0]
        selected = _hardware_vendor_scope([top], scope_candidates, entity_text, products)
        if not edition and not any(
            e["kind"] == "category" and e.get("vendor") for e in selected[0][3]
        ):
            selected = _named_before_generic(top, identity, products, rows, definitions) or selected
        selected = _software_brand_scope(
            selected, scope_candidates, entity_text, products, definitions
        )
        # Keep an exact historical product first and the directed rename as separate evidence.
        selected.extend(
            c
            for c in candidates[1:]
            if c[4]
            and c[4]["type"] in {"former_name", "successor"}
            and identity == normalize(c[4]["source"])
        )
    else:
        # An explicit known family missing from the catalogue is not a spelling error.
        selected = (
            []
            if recognized or edition or qualified_family
            else _fuzzy(identity, products, rows, definitions)
        )
    if edition and not selected and any(
        row["type"] in {"alias", "slang"}
        and row["target"].startswith(("family:", "group:"))
        and (request := _family_suffix(entity_text, normalize(row["source"])))
        and re.search(_EDITION, request[0])
        for row in rows
    ):
        result.constraints["unavailable_identity"] = _unavailable_identity(entity_text)
    seen = set()
    for _, _, label, entities, row in selected:
        if row:
            source = evidence(row)
            if source not in result.sources:
                result.sources.append(source)
        for entity in entities:
            if row and row["type"] == "successor":
                entity["kind"] = "successor"
            entity["mechanism"] = "typo" if marker != normalized else (
                "normalization" if interpreted != marker and label == "exact" else label
            )
            key = (
                entity["kind"],
                entity.get("product_key"),
                entity.get("vendor"),
                entity.get("semantic_category"),
                entity.get("brand"),
            )
            if key not in seen:
                result.entities.append(entity)
                seen.add(key)
        if label not in result.mechanisms:
            result.mechanisms.append(label)
    primary = next((e for e in result.entities if e["kind"] != "successor"), None)
    if primary:
        if primary["kind"] == "category":
            result.intent = (
                "hardware_category"
                if primary.get("product_type") == "электроника"
                else "software_category"
            )
        else:
            result.intent = primary["kind"]
    if result.intent == "software_category" and (
        "users" in result.constraints or "devices" in result.constraints
    ):
        result.intent = "task"
    return result


def _named_before_generic(
    candidate: tuple,
    identity: str,
    products: Sequence[Product],
    rows: list[dict],
    definitions: dict,
) -> list:
    """A category token inside a near-complete product name is weaker evidence.

    Generic hardware and English workplace terms admit this repair. Exact products,
    vendors and specific software scopes keep priority, as do whole-query categories.
    Use the existing whole-name typo threshold, never fuzzy substring matching.
    """
    row = candidate[4]
    if (
        not row
        or row.get("vendor")
        or not all(
            entity["kind"] == "category"
            and (entity.get("product_type") == "электроника" or row.get("generic_category"))
            for entity in candidate[3]
        )
    ):
        return []
    source = normalize(row["source"])
    source_identity = _identity(source)
    if len(compact(identity)) <= len(compact(source_identity)):
        return []
    return [
        match
        for match in _fuzzy(identity, products, rows, definitions)
        if match[4] is None
        and all(entity["kind"] == "product" for entity in match[3])
        and len(compact(match[3][0]["matched"])) > len(compact(source_identity))
        and _match(match[3][0]["matched"], source_identity)
    ]


def _fuzzy(identity: str, products: Sequence[Product], rows: list[dict], definitions: dict) -> list:
    """Thresholded spelling candidates from real names, vendors and directed aliases."""
    if len(identity) < 5 or not any(char.isalpha() for char in identity):
        return []
    vocabulary = {}
    for product in products:
        vocabulary.setdefault(normalize(product.name), []).append((product, None))
        if product.vendor:
            vocabulary.setdefault(normalize(product.vendor), []).append((None, product.vendor))
    for row in rows:
        if row["type"] in {"alias", "slang"}:
            vocabulary.setdefault(normalize(row["source"]), []).append((None, row))
    matches = process.extract(
        identity, vocabulary.keys(), scorer=fuzz.ratio, score_cutoff=84, limit=3
    )
    selected = []
    for phrase, score, _ in matches:
        if matches[0][1] - score > 3:
            continue
        for product, reference in vocabulary[phrase]:
            row = reference if isinstance(reference, dict) else None
            if product:
                entities = [
                    {
                        "kind": "product",
                        "product_key": product.product_key,
                        "name": product.name,
                        "matched": phrase,
                    }
                ]
            elif row:
                entities = _resolve(row, products, definitions)
            else:
                entities = [
                    {"kind": "vendor", "vendor": reference, "name": reference, "matched": phrase}
                ]
            if entities:
                selected.append((score, len(phrase), "typo", entities, row))
    return selected
