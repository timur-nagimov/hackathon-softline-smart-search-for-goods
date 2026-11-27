"""Who may buy a licence, read from the SKU's own source evidence and the query's buyer words.

SPEC §0: the main buyer is a legal entity buying software for a business. Without buyer
words a query is therefore read for a commercial organisation. Academic, home, individual,
government-only and non-profit editions remain real catalogue products: ranking only orders
them after the licences this buyer may use and labels them, it never hides them. An explicit
buyer ('для вуза', 'для дома', 'для госучреждения') selects the matching editions instead.

Evidence precedence for one SKU: the organisation-type parameter, then the customer-type
parameter, then the SKU name, then the product name. Hardware has no buyer restriction.
"""

import re
from dataclasses import dataclass
from functools import lru_cache

from search.models import Product, Variant

COMMERCIAL = "commercial"
ACADEMIC = "academic"
HOME = "home"
INDIVIDUAL = "individual"
GOVERNMENT = "government"
NONPROFIT = "nonprofit"
SEGMENTS = (COMMERCIAL, ACADEMIC, HOME, INDIVIDUAL, GOVERNMENT, NONPROFIT)

PREFERRED = "preferred"
ELIGIBLE = "eligible"
RESTRICTED = "restricted"
# Sort rank of each status: an edition made for the named buyer, then usable, then restricted.
ORDER = {PREFERRED: 0, ELIGIBLE: 1, RESTRICTED: 2}

# Card-note wording: whom a licence is for, and who the buyer is.
_LICENCE = {
    COMMERCIAL: "для коммерческих организаций",
    ACADEMIC: "для образовательных организаций",
    HOME: "для дома",
    INDIVIDUAL: "для физических лиц",
    GOVERNMENT: "для государственных организаций",
    NONPROFIT: "для некоммерческих организаций",
}
_BUYER = {
    COMMERCIAL: "коммерческая организация",
    ACADEMIC: "образовательная организация",
    HOME: "покупка для дома",
    INDIVIDUAL: "физическое лицо",
    GOVERNMENT: "государственная организация",
    NONPROFIT: "некоммерческая организация",
}

_ORGANISATION_PARAMS = {"тип организации", "тип покупателя", "тип организации покупателя"}
_CUSTOMER_PARAMS = {"пользователь", "тип клиента", "тип пользователя"}
_PARAM_VALUES = {
    "коммерческая": COMMERCIAL,
    "юрлицо": COMMERCIAL,
    "юридическое лицо": COMMERCIAL,
    "академическая": ACADEMIC,
    "образовательная": ACADEMIC,
    "для дома": HOME,
    "домашняя": HOME,
    "физлицо": INDIVIDUAL,
    "физическое лицо": INDIVIDUAL,
    "государственная": GOVERNMENT,
    "некоммерческая": NONPROFIT,
    "нко": NONPROFIT,
}

# Catalogue name wording, matched on casefolded text with ё read as е. "Для дома и бизнеса"
# (Home & Business) is licensed for home and for commercial use: both buyers may use it.
_NAME_PATTERNS = tuple(
    (segment, re.compile(pattern))
    for segment, pattern in (
        (NONPROFIT, r"некоммерческ\w*|\bnon\W?profit\b|\bнко\b|благотворительн\w*"),
        (
            GOVERNMENT,
            r"\bдля\W+государственн\w*(?:\W+(?:организац|учрежден|заказчик|орган)\w*)?|"
            r"\bгосударственн\w*\W+(?:организац|учрежден|заказчик|орган|сектор)\w*|"
            r"\bгосучрежден\w*|\bgov(?:ernment)?\b",
        ),
        (
            ACADEMIC,
            r"\bдля\W+(?:высш\w*\W+)?(?:образовательн|учебн)\w*"
            r"(?:\W+(?:организац|учрежден|заведен)\w*)?|\bакадемическ\w*|"
            r"\bобразовательн\w*\W+(?:организац|учрежден)\w*|\bучебн\w*\W+(?:заведен|учрежден)\w*|"
            r"\bдля\W+(?:школ|вуз|студент|учащ|преподавател|университет)\w*|"
            r"\bacademic\b|\beducation(?:al)?\b|\bedu\b|\bfor\W+(?:students?|schools?)\b",
        ),
        (INDIVIDUAL, r"\bфизическ\w*\W+лиц\w*|\bфизлиц\w*|\bчастн\w*\W+лиц\w*"),
        (
            HOME,
            r"\bдля\W+дома\b|\bдомашн\w*|\bдля\W+семьи\b|"
            r"\bдля\W+личного\W+использован\w*|\bhome\b(?!\W+(?:and\W+)?business)|"
            r"\bpersonal\W+(?:edition|licen[cs]e)\b",
        ),
        (
            COMMERCIAL,
            r"\bдля\W+дома\W+и\W+бизнес\w*|"
            r"\bдля\W+(?:коммерческ|юридическ|бизнес|организац|компани|предприят)\w*|"
            r"\bкоммерческ\w*\W+(?:организац|заказчик|компани|лиценз|использован)\w*|"
            r"\bюрлиц\w*|\bюридическ\w*\W+лиц\w*|\bhome\W+(?:and\W+)?business\b|"
            r"\bfor\W+business\b|\bbusiness\W+edition\b",
        ),
    )
)

# Query buyer words. Specific buyers come first: a commercial phrase inside an already
# matched span ("образовательной организации") never adds a commercial buyer. English
# Home/Education/Business/Personal are catalogue edition labels, not buyer words.
_PREPOSITION = r"(?:(?:для|под|в|во|на)\s+(?:нужд\s+)?)?"
_QUERY_PATTERNS = tuple(
    (segment, re.compile(rf"(?<!\w){_PREPOSITION}(?:{pattern})(?!\w)", re.IGNORECASE))
    for segment, pattern in (
        (
            NONPROFIT,
            r"некоммерческ\w*(?:\s+(?:организац|учрежден|фонд|использован)\w*)?|нко|"
            r"благотворительн\w*(?:\s+(?:организац|фонд)\w*)?",
        ),
        (
            GOVERNMENT,
            r"(?:гос(?:ударственн\w*)?|бюджетн\w*|муниципальн\w*)[\s-]*"
            r"(?:сектор|учрежден|орган|организац|заказчик|структур|компани|служб|предприяти|"
            r"корпорац|нужд)\w*|"
            r"гос(?:сектор|учрежден|орган|заказчик|компани|структур|корпорац|служб)\w*|"
            r"государственн\w*(?!\s+(?:тайн|реестр))|гос",
        ),
        (
            # A training centre ('учебный центр') is an organisation, not an academic buyer.
            ACADEMIC,
            r"(?:высш\w*\s+)?(?:образовательн|учебн)\w*(?!\s+центр)"
            r"(?:\s+(?:учрежден|организац|заведен)\w*)?|"
            r"академическ\w*(?:\s+(?:лиценз|организац|верси|редакци)\w*)?|вуз\w*|университет\w*|"
            r"колледж\w*|техникум\w*|школ\w*|студент\w*|учащ\w*|преподавател\w*|учител\w*",
        ),
        (INDIVIDUAL, r"физ(?:ическ\w*)?\.?\s*лиц\w*|физлиц\w*|частн\w*\s+лиц\w*"),
        (
            HOME,
            r"для\s+дома(?:\s+и\s+(?:для\s+)?учеб\w*)?(?!\s+и\s+(?:для\s+)?бизнес)|"
            r"домашн\w*(?:\s+(?:использован|пользовател|компьютер|пк)\w*)?|для\s+семьи|"
            r"семейн\w*|для\s+себя|личн\w*\s+(?:использован|нужд|цел)\w*",
        ),
        (
            COMMERCIAL,
            r"для\s+дома\s+и\s+(?:для\s+)?бизнес\w*|(?:мал\w*|средн\w*|крупн\w*)\s+бизнес\w*|"
            r"бизнес\w*|компани\w*|фирм\w*|предприяти\w*|организац\w*|"
            r"коммерческ\w*(?:\s+(?:организац|компани|предприяти|заказчик|использован)\w*)?|"
            r"юр(?:идическ\w*)?\.?\s*лиц\w*|юрлиц\w*|корпоративн\w*|сотрудник\w*|"
            r"ооо|оао|зао|пао|ао|ип",
        ),
    )
)
_NEGATED = re.compile(r"(?<!\w)(?:не|кроме|без|not|except|without)\s*$", re.IGNORECASE)
_DANGLING = re.compile(
    r"^(?:\s*(?:(?:и|или|and|or)(?!\w)|[,;&+/]))+\s*|(?:\s*(?:(?<!\w)(?:и|или|and|or)|[,;&+/]))+\s*$",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class BuyerRequest:
    """The buyer a query is read for. Without buyer words, a commercial legal entity.

    residual is the query without its buyer phrases: the product identity alone.
    """

    segments: frozenset[str]
    explicit: bool
    phrases: tuple[str, ...] = ()
    residual: str = ""

    @property
    def special_edition(self) -> bool:
        """The query names a non-commercial buyer, so it asks for that buyer's edition."""
        return self.explicit and bool(self.segments - {COMMERCIAL})

    def to_dict(self) -> dict:
        return {
            "segments": sorted(self.segments),
            "explicit": self.explicit,
            "phrases": list(self.phrases),
            "label": buyer_label(self),
        }


@dataclass(frozen=True)
class BuyerEvidence:
    """The buyers one SKU is licensed for, and the source text that says so."""

    segments: frozenset[str]
    source: str


DEFAULT_BUYER = BuyerRequest(frozenset({COMMERCIAL}), explicit=False)


@lru_cache(maxsize=4096)
def buyer_request(query: str) -> BuyerRequest:
    """Read buyer words; negated ones ('не для дома') do not name a buyer."""
    text = query.replace("ё", "е").replace("Ё", "Е")
    spans: list[tuple[int, int, str]] = []
    for segment, pattern in _QUERY_PATTERNS:
        for match in pattern.finditer(text):
            start, end = match.span()
            if any(start < other_end and other_start < end for other_start, other_end, _ in spans):
                continue
            if _NEGATED.search(text[:start]):
                continue
            spans.append((start, end, segment))
    if not spans:
        return BuyerRequest(DEFAULT_BUYER.segments, False, (), query.strip())
    spans.sort()
    residual, cursor = [], 0
    for start, end, _ in spans:
        residual.append(query[cursor:start])
        cursor = end
    residual.append(query[cursor:])
    remainder = re.sub(r"\(\s*\)|«\s*»|\"\s*\"", " ", " ".join(residual))
    remainder = _DANGLING.sub("", " ".join(remainder.split()))
    return BuyerRequest(
        frozenset(segment for _, _, segment in spans),
        True,
        tuple(query[start:end] for start, end, _ in spans),
        remainder,
    )


def _param_segments(variant: Variant, names: set[str]) -> tuple[frozenset[str], str] | None:
    segments, sources = set(), []
    for param in variant.params:
        name = param["name"].casefold().replace("ё", "е").strip()
        if name not in names:
            continue
        for value in re.split(r"[,;/]", param["value"]):
            segment = _PARAM_VALUES.get(" ".join(value.casefold().replace("ё", "е").split()))
            if segment:
                segments.add(segment)
                sources.append(f"{param['name']}: {value.strip()}")
    return (frozenset(segments), "; ".join(dict.fromkeys(sources))) if segments else None


@lru_cache(maxsize=65536)
def _name_segments(name: str) -> tuple[frozenset[str], tuple[str, ...]]:
    text = name.casefold().replace("ё", "е")
    segments, phrases = set(), []
    for segment, pattern in _NAME_PATTERNS:
        if match := pattern.search(text):
            segments.add(segment)
            phrases.append(match[0])
    return frozenset(segments), tuple(phrases)


def edition_name(name: str) -> str:
    """A catalogue name without its buyer phrases and parenthesised licence terms.

    What remains names the product and its edition ('Windows Server Standard'), the only
    name evidence a query can request explicitly.
    """
    text = re.sub(r"\([^()]*\)", " ", name.casefold().replace("ё", "е"))
    # Overlapping phrases ('для дома' inside 'для дома и бизнеса') are removed as a union.
    buyer = {i for _, p in _NAME_PATTERNS for m in p.finditer(text) for i in range(*m.span())}
    return " ".join("".join(c for i, c in enumerate(text) if i not in buyer).split())


def sku_evidence(variant: Variant, product: Product | None = None) -> BuyerEvidence | None:
    """Source evidence of who may buy this SKU, or None when the catalogue does not say."""
    if product is not None and product.product_type == "электроника":
        return None
    for names in (_ORGANISATION_PARAMS, _CUSTOMER_PARAMS):
        if found := _param_segments(variant, names):
            return BuyerEvidence(*found)
    for label, name in (("название SKU", variant.name),
                        ("название продукта", product.name if product else "")):
        segments, phrases = _name_segments(name)
        if segments:
            return BuyerEvidence(segments, f"{label}: «" + "», «".join(phrases) + "»")
    return None


def _wanted(buyer: BuyerRequest) -> frozenset[str]:
    # A home purchase is an individual's purchase and vice versa.
    if buyer.segments & {HOME, INDIVIDUAL}:
        return buyer.segments | {HOME, INDIVIDUAL}
    return buyer.segments


def eligibility(evidence: BuyerEvidence | None, buyer: BuyerRequest = DEFAULT_BUYER) -> str:
    """preferred: an edition made only for the buyer the query names; restricted: not usable.

    Missing evidence is eligible: absence of a restriction is not a restriction. A commercial
    licence is usable by every buyer. Without buyer words nothing is preferred, so the
    default reading only moves restricted editions down.
    """
    if evidence is None:
        return ELIGIBLE
    wanted = _wanted(buyer)
    if buyer.explicit and evidence.segments <= wanted:
        return PREFERRED
    if evidence.segments & wanted or COMMERCIAL in evidence.segments:
        return ELIGIBLE
    return RESTRICTED


def buyer_label(buyer: BuyerRequest) -> str:
    labels = ", ".join(_BUYER[s] for s in SEGMENTS if s in buyer.segments)
    return labels if buyer.explicit else f"{labels} (по умолчанию: покупатель — юрлицо)"


def licence_label(evidence: BuyerEvidence) -> str:
    return ", ".join(_LICENCE[s] for s in SEGMENTS if s in evidence.segments)


def assess(variant: Variant | None, product: Product | None,
           buyer: BuyerRequest = DEFAULT_BUYER) -> dict:
    """JSON verdict for one selected SKU, with the human note shown on its card."""
    evidence = sku_evidence(variant, product) if variant is not None else None
    status = eligibility(evidence, buyer)
    note = None
    if status == RESTRICTED:
        note = (
            f"Ограничение покупателя: лицензия {licence_label(evidence)} ({evidence.source}). "
            f"Не подходит покупателю: {buyer_label(buyer)}."
        )
    elif status == PREFERRED:
        note = (
            f"Лицензия {licence_label(evidence)} ({evidence.source}) соответствует покупателю "
            f"из запроса: {buyer_label(buyer)}."
        )
    return {
        "status": status,
        "segments": sorted(evidence.segments) if evidence else [],
        "evidence": evidence.source if evidence else None,
        "buyer": sorted(buyer.segments),
        "buyer_explicit": buyer.explicit,
        "note": note,
    }
