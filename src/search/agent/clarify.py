"""Two-question clarification for the explicit 'Describe the task' flow.

Questions use {id, text, options}; option strings are accepted by apply_answers.
Budgets are positive upper limits in roubles, not unrepresentable budget ranges.
Profiles may provide constraint values directly or under constraints/defaults.
"""

import re
from typing import Any

from search.agent.contracts import LICENSE_TYPES, TaskRecord

_QUESTIONS = {
    "os": (
        "Для какой операционной системы нужно решение?",
        ("Windows", "Astra Linux", "РЕД ОС", "Альт"),
    ),
    "users": ("Сколько пользователей нужно обеспечить лицензиями?", ("5", "10", "25", "50", "100")),
    "devices": ("Сколько устройств нужно обеспечить лицензиями?", ("5", "10", "25", "50", "100")),
    "budget": ("Каков максимальный бюджет в рублях?", ("50000", "200000", "500000")),
}
# Hints only decide whether to ask; they never write guessed values to the record.
_OS = re.compile(
    r"\b(?:(?P<astra>astra(?:\s+linux)?|астр[аыуе](?:\s+линукс\w*)?)|"
    r"(?P<windows>windows|винд\w*)|(?P<linux>linux|линукс\w*)|(?P<red>ред\s+ос)|"
    r"(?P<alt>альт|alt)|(?P<mac>mac(?:\s*os)?|мак(?:а|е|ом)?)|"
    r"(?P<android>android|андроид\w*))\b", re.I,
)
_EXCLUSION = re.compile(
    r"\b(?:без|кроме|исключая|за\s+исключением|не|not|no|without|except|excluding)"
    r"(?:\s+(?:для|на|под|с|ос|for|on|the|os)){0,3}\s*$", re.I,
)
_DEVICE = (r"пк|комп(?:ы|ов|а|ах|ам|ами)?|компьютер\w*|устройств\w*|узл\w*|"
           r"сервер(?:ы|а|ов|ах|ам|ами)?|devices?|computers?|servers?|pcs?")
_SEAT = (r"пользовател\w*|сотрудник\w*|человек\w*|лицензи\w*|"
         r"рабоч(?:их|ие|ее|его)\s+мест\w*|users?|seats?|licen[cs]es?|workplaces?")
_CAPACITY = re.compile(
    rf"\b(?P<number>\d+)\s*(?:(?P<devices>{_DEVICE})|(?P<users>{_SEAT}))\b", re.I,
)
# An endpoint of a range, fraction or alternative does not determine an exact count.
_UNCERTAIN_COUNT = re.compile(r"(?:[-−–—/]\s*|\d[.,]|\b(?:от|до|или|or|to)\s+)$", re.I)
_BUDGET = re.compile(
    r"\bбюджет\w*\s*(?:(?:до|от)\s*)?\d|"
    r"(?<=\d)\s*(?:тыс\.?\s*)?(?:₽|руб\w*\b|rub\b)", re.I,
)
_LIST_LINK = re.compile(r"\s*(?:\d+(?:\.\d+)*\s*)?(?:[,/]|и|или|and|or)\s*", re.I)
_THOUSANDS_PREFIX = re.compile(r"\b[1-9]\d{0,2}(?:[ \u00a0\u202f]\d{3}){0,4}[ \u00a0\u202f]$")


def _continues_exclusion(query: str, end: int | None, start: int) -> bool:
    return end is not None and start - end <= 32 and bool(_LIST_LINK.fullmatch(query, end, start))


def _has_requested_os(query: str, known_os: str | None) -> bool:
    requested, excluded = set(), set()
    excluded_end = None
    for match in _OS.finditer(query):
        prefix = query[max(0, match.start() - 64):match.start()]
        # An exclusion can list several platforms: "без Windows и Astra Linux".
        if _EXCLUSION.search(prefix) or _continues_exclusion(query, excluded_end, match.start()):
            excluded.add(match.lastgroup)
            excluded_end = match.end()
        else:
            requested.add(match.lastgroup)
            excluded_end = None
    # The rules parser can put a negated OS in constraints. Retain a different
    # explicit answer (including an unfamiliar OS) or an independent profile value.
    for name in re.split(r"[,;/]", known_os if isinstance(known_os, str) else ""):
        if name.strip():
            match = _OS.fullmatch(name.strip())
            requested.add(match.lastgroup if match else name.strip().casefold())
    return bool(requested - excluded)


def _has_capacity(query: str, known: dict) -> bool:
    rejected = set()
    excluded_end = None
    for match in _CAPACITY.finditer(query):
        before = query[max(0, match.start() - 64):match.start()]
        number = match["number"]
        if len(number) == 3 and (groups := _THOUSANDS_PREFIX.search(before)):
            number = "".join(groups[0].split()) + number
            before = before[:groups.start()]
        number = number.lstrip("0") or "0"
        after = query[match.end():match.end() + 32]
        excluded = _EXCLUSION.search(before) or _continues_exclusion(
            query, excluded_end, match.start()
        )
        excluded_end = match.end() if excluded else None
        if (number == "0" or excluded or _UNCERTAIN_COUNT.search(before)
                or re.match(r"\s+(?:или|or)\s+\d", after, re.I)):
            rejected.add((match.lastgroup, number))
        else:
            return True
    # Rules can extract "3" from "-3 users". Keep unrelated counts, e.g. 3 devices.
    return any(
        known.get(key) and (key, str(known[key])) not in rejected for key in ("users", "devices")
    )


def _profile_values(profile: dict | None) -> dict:
    values = dict(profile or {})
    defaults = values.get("defaults", {})
    if isinstance(defaults, dict):
        values.update(defaults)
        if isinstance(defaults.get("constraints"), dict):
            values.update(defaults["constraints"])
    if isinstance((profile or {}).get("constraints"), dict):
        values.update(profile["constraints"])
    return {
        key: value.get("value") if isinstance(value, dict) else value
        for key, value in values.items()
    }


def clarifying_questions(record: TaskRecord, profile: dict | None = None) -> list[dict]:
    """Ask at most two missing questions for task/category intents.

    Unknown kinds follow the primary software scenario. Hardware/services need
    only a budget unless licences are requested. Known seats or devices suffice.
    """
    if record.intent not in {"task", "category"}:
        return []
    known = _profile_values(profile)
    known.update({k: v for k, v in record.constraints.to_dict().items() if v is not None})
    software = record.kind in {None, "software"} or bool(
        re.search(r"\b(?:лиценз\w*|licen[cs]es?)\b", record.query, re.IGNORECASE)
    )
    candidates = []
    answered = getattr(record, "_clarified_fields", frozenset())
    if software:
        if "os" not in answered and not _has_requested_os(record.query, known.get("os")):
            candidates.append("os")
        if answered.isdisjoint({"users", "devices"}) and not _has_capacity(record.query, known):
            is_device = re.search(rf"\b(?:{_DEVICE})\b", record.query, re.I)
            capacity = "devices" if is_device else "users"
            candidates.append(capacity)
    if not known.get("budget_rub") and not _BUDGET.search(record.query):
        candidates.append("budget")
    return [
        {"id": key, "text": _QUESTIONS[key][0], "options": list(_QUESTIONS[key][1])}
        for key in candidates[:2]
    ]


def _positive_integer(value: Any, name: str) -> int:
    if isinstance(value, str) and re.fullmatch(r"[0-9]+", value.strip()):
        value = int(value.strip())
    if type(value) is not int or value < 1:
        raise ValueError(f"{name}: expected a positive integer")
    return value


def apply_answers(record: TaskRecord, answers: dict) -> TaskRecord:
    """Return an independent validated record, replacing explicitly answered fields.

    Accept question ids plus budget_rub (the stored name). Invalid values fail
    atomically. OS accepts any nonblank name, including unlisted platforms.
    """
    if not isinstance(answers, dict):
        raise ValueError("answers must be a dictionary")
    if "budget" in answers and "budget_rub" in answers:
        raise ValueError("provide budget or budget_rub, not both")
    data = record.to_dict()
    for key, value in answers.items():
        if key in {"users", "devices", "budget", "budget_rub"}:
            target = "budget_rub" if key == "budget" else key
            value = _positive_integer(value, key)
        elif key == "os":
            target = key
            if not isinstance(value, str) or not value.strip():
                raise ValueError("os: expected a nonblank operating system")
            value = value.strip()
        elif key == "license_type":
            target = key
            if not isinstance(value, str) or value not in LICENSE_TYPES:
                raise ValueError("license_type: expected new or renewal")
        else:
            raise ValueError(f"unknown answer: {key}")
        data["constraints"][target] = value
    result = TaskRecord.from_dict(data)
    # An explicit choice can confirm the very value the parser inferred from a
    # range or exclusion. Carry that distinction on the copy; keep the wire schema.
    result._clarified_fields = getattr(record, "_clarified_fields", frozenset()).union(answers)
    return result
