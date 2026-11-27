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
# Hints prevent repeated questions; the query parser owns interpretation.
_QUERY_HINTS = {
    "os": r"\b(?:windows|винд\w*|astra|астр\w*|linux|линукс\w*|ред\s+ос|"
    r"альт|alt|macos|mac\s+os|android|андроид\w*)\b",
    "users": r"\b\d+\s*(?:пользовател\w*|сотрудник\w*|человек\w*|users?)\b",
    "devices": r"\b\d+\s*(?:пк|компьютер\w*|устройств\w*|узл\w*|devices?)\b",
    "budget_rub": r"\bбюджет\w*\s*(?:(?:до|от)\s*)?\d|"
    r"\b\d[\d\s]*(?:тыс\.?\s*)?(?:₽|руб\w*|rub\b)",
}


def _profile_values(profile: dict | None) -> dict:
    values = dict(profile or {})
    defaults = values.get("defaults", {})
    if isinstance(defaults, dict):
        values.update(defaults)
        if isinstance(defaults.get("constraints"), dict):
            values.update(defaults["constraints"])
    if isinstance((profile or {}).get("constraints"), dict):
        values.update(profile["constraints"])
    return values


def clarifying_questions(record: TaskRecord, profile: dict | None = None) -> list[dict]:
    """Ask at most two missing questions for task/category intents.

    Unknown kinds follow the primary software scenario. Hardware/services need
    only a budget unless licences are requested. Known seats or devices suffice.
    """
    if record.intent not in {"task", "category"}:
        return []
    known = _profile_values(profile)
    known.update({k: v for k, v in record.constraints.to_dict().items() if v is not None})
    for key, pattern in _QUERY_HINTS.items():
        if re.search(pattern, record.query, re.IGNORECASE):
            known[key] = True

    def missing(key: str) -> bool:
        return known.get(key) is None or known.get(key) == ""

    software = record.kind in {None, "software"} or bool(
        re.search(r"\b(?:лиценз\w*|licenses?)\b", record.query, re.IGNORECASE)
    )
    candidates = []
    if software:
        if missing("os"):
            candidates.append("os")
        if missing("users") and missing("devices"):
            capacity = (
                "devices"
                if re.search(
                    r"\b(?:пк|компьютер\w*|устройств\w*|узл\w*|devices?)\b",
                    record.query,
                    re.IGNORECASE,
                )
                else "users"
            )
            candidates.append(capacity)
    if missing("budget_rub"):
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
    return TaskRecord.from_dict(data)
