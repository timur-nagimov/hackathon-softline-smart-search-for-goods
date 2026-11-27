"""Bounded source-platform evidence; see docs/platform-evidence.md for syntax."""

import re
import unicodedata
from collections.abc import Sequence

# Longest names first: the Linux part of Astra Linux is not a second assertion.
_NAMES = re.compile(
    r"\b(?:astra\s+linux|астра\s+линукс\w*|astra|астра|астре|астру|"
    r"windows|винд\w*|linux|линукс\w*|macos|mac\s+os|android|андроид\w*|ред\s+ос)\b"
)
_CANONICAL = {"Windows", "Linux", "Astra Linux", "macOS", "Android", "РЕД ОС"}
_ITEM = r"@\d+@(?:\s+(?:\d+(?:\.\d+)*|x86(?:-64)?|x64|32-bit|64-bit))*"
_LIST = rf"{_ITEM}(?:\s*(?:,|/|\+|&|\band\b|\bor\b|\bи\b|\bили\b)\s*{_ITEM})*"
_POSITIVE = (
    r"supports?|supported(?:\s+(?:platforms?|operating systems?))?|"
    r"compatible\s+with|works?\s+(?:on|with)|"
    r"поддерживает|поддерживаются|поддерживается|"
    r"поддерживаемые\s+(?:ос|платформы)|совместим[аоы]?\s+с|работает\s+на"
)
_NEGATIVE = (
    r"(?:does|do)\s+not\s+support|not\s+supported|unsupported|"
    r"(?:is\s+)?not\s+compatible\s+with|excluded|"
    r"не\s+поддерживает|не\s+поддерживаются|не\s+поддерживается|"
    r"несовместим[аоы]?\s+с|не\s+совместим[аоы]?\s+с|исключены?|кроме|except"
)
_POSITIVE_AFTER = r"(?:is\s+|are\s+)?supported|поддерживается|поддерживаются"
_NEGATIVE_AFTER = (
    r"(?:is\s+|are\s+)?(?:not\s+supported|unsupported|excluded)|"
    r"не\s+поддерживается|не\s+поддерживаются|исключены?"
)
_CLAUSES = re.compile(
    r"[;\n!•]+|(?<!\d)\.|\.(?!\d)|\b(?:but|но|однако)\b(?!\s+(?:also|и)\b)"
)
_QUOTES = re.compile(r"[\"'«»“”‘’`]")
_ARCHITECTURE = re.compile(r"(?:x86(?:-64)?|x64|32-bit|64-bit|\s|/|,)+")
_UNRESOLVED = "unresolved source clause"
# These are SKU title shapes, not a grammar for arbitrary prose. The identity
# prefix cannot contain another platform, punctuation or an assertion/discussion.
_IDENTITY_WORD = r"(?:[^\W_]\w*(?:-\w+)*|\d+(?:\.\d+)*)"
_IDENTITY = re.compile(rf"{_IDENTITY_WORD}(?:\s+{_IDENTITY_WORD}){{0,7}}")
_UNCERTAIN_WORDING = re.compile(
    r"\b(?:if|when|unless|may|might|could|would|planned|planning|unknown|"
    # Negation and exclusion, including separate/hyphenated non-/no-/без-.
    r"support\w*|unsupport\w*|compatib\w*|incompatib\w*|not|only|except|"
    r"no|non|never|without|exclu\w*|unable|unavailable|against|denied|"
    r"если|при|возможно|план\w*|не|нет|ни|кроме|без|против|минус|"
    r"исключ\w*|отсутств\w*|отказ\w*|"
    r"поддерж\w*|совмест\w*|неподдерж\w*|несовмест\w*|гарант\w*|guarantee\w*|"
    # Substitution and competition are relationships, not platform assertions.
    r"instead|replac\w*|alternativ\w*|substitut\w*|compet\w*|rival\w*|"
    r"вместо|замен\w*|альтернатив\w*|аналог\w*|конкур\w*|"
    # A topic, reference or emulated identity is not the selected platform.
    r"mention\w*|referenc\w*|discuss\w*|guide\w*|tutorial\w*|handbook\w*|"
    r"document\w*|manual\w*|emulat\w*|simulat\w*|imitat\w*|migration|"
    r"compar\w*|contrast\w*|article\w*|book\w*|course\w*|lesson\w*|why|how|"
    r"упомин\w*|обсужд\w*|руководств\w*|инструкц\w*|миграц\w*|"
    r"гайд\w*|учеб\w*|пособи\w*|справ\w*|документац\w*|обзор\w*|эмуля\w*|"
    r"имитац\w*|сравн\w*|книг\w*|обуч\w*|курс\w*|стать[яи]|почему|как)\b"
)
_TITLE_UNCERTAIN = re.compile(
    rf"{_UNCERTAIN_WORDING.pattern}|"
    r"\b(?:to|of|about|vs|versus|with|using|uses|для|for|на|on|под|under|"
    r"о|об|обо|про|от|с|со|по)\b"
)
_PURCHASE = (
    r"(?:на|для)\s+\d+\s+(?:пользовател\w*|устройств\w*|компьютер\w*|"
    r"год\w*|лет|месяц\w*|мес\.?)"
)
_TITLE_PLATFORM = (
    rf"{_LIST}(?:\s+(?:special|common|professional|enterprise|standard|home|business)"
    rf"\s+edition(?:\s+\d+(?:\.\d+)*)?)?"
)
_TITLE_SUFFIX = re.compile(
    rf"{_TITLE_PLATFORM}(?:\s+{_PURCHASE})*(?:\s+(?:продление|renewal))?"
    # Comma-separated catalogue attributes can quote an edition label. A quoted
    # platform is replaced by @n@ and cannot match the label production below.
    rf"(?:\s*,\s*(?:x86(?:-64)?|x64|32-bit|64-bit|"
    rf"«[^«»@?]+»|\"[^\"@?]+\"|"
    rf"для\s+(?:рабочей\s+станции|сервера)|тип\s+[^\W_][\w-]*|"
    rf"{_PURCHASE}(?:\s+\(для\s+мсп\))?))*"
)


def _canonical(name: str) -> str:
    if name.startswith(("astra", "астр")):
        return "Astra Linux"
    if name.startswith(("windows", "винд")):
        return "Windows"
    if name.startswith(("linux", "линукс")):
        return "Linux"
    if name.startswith("mac"):
        return "macOS"
    if name.startswith(("android", "андроид")):
        return "Android"
    return "РЕД ОС"


def _polarity(clause: str, *, bare: bool) -> str:
    """Only whole supported templates assert evidence; leftovers stay unknown."""
    # Retain question punctuation: asking about support is not asserting it.
    if "?" in clause or _QUOTES.search(clause):
        return "unknown"
    # A complete not-only pair is additive. An incomplete pair stays unresolved.
    if re.search(r"\b(?:not\s+only|не\s+только)\b", clause):
        pair = re.fullmatch(
            rf"(?:(?P<predicate>{_POSITIVE})\s*:?\s*)?"
            rf"(?:not\s+only|не\s+только)\s+(?P<first>{_LIST})\s*,?\s*"
            rf"(?:but\s+also|но\s+и)\s+(?P<second>{_LIST})",
            clause,
        )
        return "match" if pair and (bare or pair["predicate"]) else "unknown"
    if re.fullmatch(rf"(?:{_NEGATIVE})\s*:?\s*(?:for\s+)?{_LIST}", clause):
        return "conflict"
    if re.fullmatch(rf"{_LIST}\s*:?\s*(?:{_NEGATIVE_AFTER})", clause):
        return "conflict"
    if re.fullmatch(rf"(?:{_POSITIVE})\s*:?\s*{_LIST}", clause):
        return "match"
    if re.fullmatch(rf"{_LIST}\s*:?\s*(?:{_POSITIVE_AFTER})", clause):
        return "match"
    if re.fullmatch(rf"(?:for|on|для|под|на)\s+{_LIST}", clause):
        return "match"
    if re.fullmatch(
        rf"(?:ос|платформ[аы]?|operating systems?|platforms?)(?:\s*:\s*|\s+){_LIST}", clause
    ):
        return "match"
    if bare and re.fullmatch(
        rf"(?:(?:ос|платформ[аы]?|operating systems?|platforms?)\s*:\s*)?{_LIST}", clause
    ):
        return "match"
    return "unknown"


def _evidence(text: str, *, bare: bool, descriptive: bool = False) -> dict[str, set[str]]:
    text = unicodedata.normalize("NFKC", text).casefold().replace("ё", "е")
    evidence: dict[str, set[str]] = {}
    quoted = bool(_QUOTES.search(text))
    for clause in _CLAUSES.split(text):
        names: list[str] = []

        def replace(match: re.Match, names: list[str] = names) -> str:
            names.append(_canonical(match[0]))
            return f"@{len(names) - 1}@"

        template = " ".join(_NAMES.sub(replace, clause).split()).strip()
        if not names:
            # A typed description contains unrelated catalogue attributes. Keep
            # detached support assertions unresolved, but ignore ordinary prose.
            if descriptive and not (
                _UNCERTAIN_WORDING.search(template)
                or re.search(
                    rf"\b(?:{_POSITIVE}|{_NEGATIVE}|{_POSITIVE_AFTER}|{_NEGATIVE_AFTER})\b",
                    template,
                )
            ):
                continue
            if template and not _ARCHITECTURE.fullmatch(template):
                evidence.setdefault(_UNRESOLVED, set()).add("unknown")
            continue
        polarity = "unknown" if quoted else _polarity(template, bare=bare)
        for name in names:
            evidence.setdefault(name, set()).add(polarity)
    return evidence


def _title_evidence(text: str) -> dict[str, set[str]]:
    text = unicodedata.normalize("NFKC", text).casefold().replace("ё", "е")
    reserved_marker = bool(re.search(r"@\d+@", text))
    names: list[str] = []

    def replace(match: re.Match) -> str:
        names.append(_canonical(match[0]))
        return f"@{len(names) - 1}@"

    template = " ".join(_NAMES.sub(replace, text).split()).strip()
    evidence = {name: {"unknown"} for name in names}
    if not names or "?" in template or reserved_marker:
        return evidence
    start = template.index("@0@")
    prefix = template[:start].strip()
    prefix = re.sub(r"(?:^|\s)(?:for|on|для|под|на)$", "", prefix).strip()
    suffix = template[start:]
    attributes = suffix.partition(",")[2]
    if (
        (not prefix or _IDENTITY.fullmatch(prefix))
        and not _TITLE_UNCERTAIN.search(prefix)
        and _TITLE_SUFFIX.fullmatch(suffix)
        and not _UNCERTAIN_WORDING.search(attributes)
    ):
        evidence = {name: {"match"} for name in names}

    # Titles can also explicitly exclude a platform after the product identity.
    # Only complete unquoted assertions are negatives; a token alone never is.
    for clause in _CLAUSES.split(template):
        if _QUOTES.search(clause):
            continue
        for pattern in (
            rf"(?:{_NEGATIVE})\s*:?\s*(?:for\s+)?{_LIST}$",
            rf"{_LIST}\s*:?\s*(?:{_NEGATIVE_AFTER})$",
        ):
            assertion = re.search(rf"(?<!\w)(?:{pattern})", clause.strip())
            if assertion:
                lead = clause.strip()[:assertion.start()].strip()
                lead = re.sub(r"(?:^|\s)(?:for|on|для|под|на)$", "", lead).strip()
                if lead and (not _IDENTITY.fullmatch(lead) or _TITLE_UNCERTAIN.search(lead)):
                    continue
                for index in re.findall(r"@(\d+)@", assertion[0]):
                    evidence[names[int(index)]].add("conflict")
    return evidence


def platform_status(
    requested: Sequence[str], fields: Sequence[str], fallback_text: str = "", *,
    selected_title: str = "",
) -> str:
    """Assess supplied selected-SKU OS fields without mutating or joining them.

    All requested canonical platforms need unambiguous positive evidence. Explicit
    negatives win over positives; unresolved mentions cannot confirm support.
    Fallback positives apply only without informative fields. Pass the original
    selected description in fallback_text and its title separately, never joined.
    Description positives require a whole explicit support/platform clause; title
    positives require a bounded identity/platform/purchase shape. Negatives veto.
    This checks source assertions, not compatibility certificates or entitlements.
    """
    if not requested or any(name not in _CANONICAL for name in requested):
        return "unknown"
    evidence: dict[str, set[str]] = {}
    for field in fields:
        for name, statuses in _evidence(field, bare=True).items():
            evidence.setdefault(name, set()).update(statuses)
    fallback = _evidence(fallback_text, bare=False, descriptive=bool(selected_title))
    for name, statuses in _title_evidence(selected_title).items():
        fallback.setdefault(name, set()).update(statuses)
    if not evidence:
        evidence = fallback
    else:
        for name, statuses in fallback.items():
            if "conflict" in statuses:
                evidence.setdefault(name, set()).add("conflict")
    if any("conflict" in evidence.get(name, set()) for name in requested):
        return "conflict"
    if _UNRESOLVED in evidence:
        return "unknown"
    if all(evidence.get(name) == {"match"} for name in requested):
        return "match"
    return "unknown"
