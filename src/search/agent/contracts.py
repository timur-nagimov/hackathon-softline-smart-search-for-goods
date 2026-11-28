"""Contracts shared by every agent module: task record, LLM provider, cards and trace.

The LLM must answer with an object matching ``TASK_RECORD_JSON_SCHEMA``; ``validate_llm_record``
checks such an answer and ``TaskRecord.from_dict`` applies the same rules, plus ``query``,
``source`` and ``confidence``, to a whole record. Both use the small stdlib validator below.
"""

import json
from dataclasses import asdict, dataclass, field
from math import isfinite
from typing import Any, Protocol, Self, TypedDict, runtime_checkable

SCHEMA_VERSION = 1
INTENTS = ("product", "category", "task", "comparison", "nonsense")
KINDS = ("software", "hardware", "service")
SEGMENTS = ("gov", "smb", "enterprise")
LICENSE_TYPES = ("new", "renewal")
ROLES = ("exact", "analog", "upsell")
REJECTION_CODES = (
    "excluded_vendor",
    "wrong_edition",
    "wrong_platform",
    "wrong_version",
    "addon_not_base",
    "constraint_conflict",
    "duplicate_family",
    "irrelevant",
)

_SOURCES = ("rules", "llm", "rules_fallback")
_CHECK_VALUES = ("match", "conflict", "unknown")


def _nullable(kind: str, description: str, **rules: Any) -> dict[str, Any]:
    return {"type": [kind, "null"], "description": description, **rules}


def _nullable_enum(values: tuple[str, ...], description: str) -> dict[str, Any]:
    return _nullable("string", description, enum=[*values, None])


def _names(description: str, **rules: Any) -> dict[str, Any]:
    return {
        "type": "array",
        "description": description,
        "items": {"type": "string", "minLength": 1},
        **rules,
    }


def _llm_schema() -> dict[str, Any]:
    constraints = {
        "users": _nullable("integer", "Number of users or seats", minimum=1),
        "devices": _nullable("integer", "Number of computers or devices", minimum=1),
        "duration_months": _nullable("integer", "Licence or service term in months", minimum=1),
        "os": _nullable("string", "Operating system, e.g. 'Astra Linux', 'Windows'", minLength=1),
        "license_type": _nullable_enum(LICENSE_TYPES, "new licence or renewal"),
        "budget_rub": _nullable("integer", "Upper budget in roubles", minimum=1),
    }
    properties = {
        "intent": {
            "type": "string",
            "enum": list(INTENTS),
            "description": "product: a named product; category: a kind of product; "
            "task: a need to solve; comparison: products to compare; nonsense: no request",
        },
        "kind": _nullable_enum(KINDS, "What is bought"),
        "category": _nullable("string", "Catalogue category, e.g. 'антивирус'", minLength=1),
        "vendors_include": _names("Vendors the user asks for"),
        "vendors_exclude": _names("Vendors the user rules out, e.g. 'кроме Kaspersky'"),
        "family": _nullable(
            "string", "Product family, e.g. 'Kaspersky Endpoint Security'", minLength=1
        ),
        "edition": _nullable("string", "Edition, e.g. 'Standard', 'Pro'", minLength=1),
        "version": _nullable("string", "Version or year, e.g. '2021'", minLength=1),
        "constraints": {
            "type": "object",
            "properties": constraints,
            "required": list(constraints),
            "additionalProperties": False,
        },
        "segment": _nullable_enum(SEGMENTS, "Buyer: gov (state), smb or enterprise"),
        "search_queries": _names("1-3 short catalogue search queries", minItems=1, maxItems=3),
    }
    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "title": "TaskRecord",
        "type": "object",
        "properties": properties,
        "required": list(properties),
        "additionalProperties": False,
    }


def _record_schema() -> dict[str, Any]:
    """The LLM schema relaxed for a whole record: only query and intent are required."""
    llm = _llm_schema()["properties"]
    llm["constraints"]["required"] = []
    del llm["search_queries"]["minItems"]
    return {
        "type": "object",
        "properties": {
            "query": {"type": "string"},
            **llm,
            "source": {"type": "string", "enum": list(_SOURCES)},
            "confidence": {"type": "number", "minimum": 0, "maximum": 1},
        },
        "required": ["query", "intent"],
        "additionalProperties": False,
    }


TASK_RECORD_JSON_SCHEMA: dict[str, Any] = _llm_schema()
# Private copies, so a caller editing the public schema cannot change validation.
_LLM_SCHEMA = _llm_schema()
_RECORD_SCHEMA = _record_schema()


def _json_type(value: Any) -> str:
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "boolean"
    if isinstance(value, int):
        return "integer"
    if isinstance(value, float):
        return "number"
    if isinstance(value, str):
        return "string"
    if isinstance(value, list):
        return "array"
    if isinstance(value, dict):
        return "object"
    return type(value).__name__


def _has_type(value: Any, kind: str) -> bool:
    actual = _json_type(value)
    if kind == "number":
        return actual == "integer" or (actual == "number" and isfinite(value))
    return actual == kind


def _show(value: Any) -> str:
    text = json.dumps(value, ensure_ascii=False, default=repr)
    return text if len(text) <= 60 else text[:57] + "..."


def _schema_errors(value: Any, schema: dict[str, Any], path: str) -> list[str]:
    """Check ``value`` against the subset of JSON Schema used in this module."""
    where = path or "record"
    kinds = schema.get("type")
    if kinds is not None:
        kinds = [kinds] if isinstance(kinds, str) else kinds
        if not any(_has_type(value, kind) for kind in kinds):
            return [f"{where}: expected {' or '.join(kinds)}, got {_show(value)}"]
    if "enum" in schema and value not in schema["enum"]:
        choices = ", ".join(_show(choice) for choice in schema["enum"])
        return [f"{where}: must be one of {choices}, got {_show(value)}"]
    errors = []
    if isinstance(value, str) and len(value) < schema.get("minLength", 0):
        errors.append(f"{where}: must not be empty")
    if _has_type(value, "number"):
        if "minimum" in schema and value < schema["minimum"]:
            errors.append(f"{where}: must be at least {schema['minimum']}, got {_show(value)}")
        if "maximum" in schema and value > schema["maximum"]:
            errors.append(f"{where}: must be at most {schema['maximum']}, got {_show(value)}")
    if isinstance(value, list):
        if len(value) < schema.get("minItems", 0):
            errors.append(f"{where}: needs at least {schema['minItems']} item(s), got none")
        if "maxItems" in schema and len(value) > schema["maxItems"]:
            errors.append(f"{where}: allows at most {schema['maxItems']} items, got {len(value)}")
        if "items" in schema:
            for index, item in enumerate(value):
                errors += _schema_errors(item, schema["items"], f"{path}[{index}]")
    if isinstance(value, dict):
        properties = schema.get("properties", {})
        for name in schema.get("required", ()):
            if name not in value:
                errors.append(f"{path + '.' if path else ''}{name}: is required")
        for name, item in value.items():
            child = f"{path}.{name}" if path else str(name)
            if name in properties:
                errors += _schema_errors(item, properties[name], child)
            elif schema.get("additionalProperties", True) is False:
                errors.append(f"{child}: unexpected property")
    return errors


def _vendors(data: Any, name: str) -> list[str]:
    names = data.get(name) if isinstance(data, dict) else None
    if isinstance(names, list) and all(isinstance(item, str) for item in names):
        return names
    return []


def _record_errors(data: Any, schema: dict[str, Any]) -> list[str]:
    """Schema errors plus a vendor both asked for and ruled out."""
    errors = _schema_errors(data, schema, "")
    included = {vendor.casefold() for vendor in _vendors(data, "vendors_include")}
    clashes = [v for v in _vendors(data, "vendors_exclude") if v.casefold() in included]
    if clashes:
        errors.append(f"vendors_exclude: also listed in vendors_include: {_show(clashes)}")
    return errors


def _raise_invalid(what: str, errors: list[str]) -> None:
    if errors:
        raise ValueError(f"invalid {what}: " + "; ".join(errors))


def validate_llm_record(data: dict[str, Any]) -> list[str]:
    """Return human-readable problems with an LLM answer; an empty list means it is valid."""
    return _record_errors(data, _LLM_SCHEMA)


@dataclass
class Constraints:
    users: int | None = None
    devices: int | None = None
    duration_months: int | None = None
    os: str | None = None
    license_type: str | None = None
    budget_rub: int | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Self:
        schema = _RECORD_SCHEMA["properties"]["constraints"]
        _raise_invalid("constraints", _schema_errors(data, schema, "constraints"))
        return cls(**data)


@dataclass
class TaskRecord:
    query: str
    intent: str
    kind: str | None = None
    category: str | None = None
    vendors_include: list[str] = field(default_factory=list)
    vendors_exclude: list[str] = field(default_factory=list)
    family: str | None = None
    edition: str | None = None
    version: str | None = None
    constraints: Constraints = field(default_factory=Constraints)
    segment: str | None = None
    search_queries: list[str] = field(default_factory=list)
    source: str = "rules"
    confidence: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Self:
        """Build a record, raising ValueError on unknown keys, wrong types or values."""
        _raise_invalid("task record", _record_errors(data, _RECORD_SCHEMA))
        values = {name: list(v) if isinstance(v, list) else v for name, v in data.items()}
        values["constraints"] = Constraints(**data.get("constraints", {}))
        if "confidence" in values:
            values["confidence"] = float(values["confidence"])
        return cls(**values)


@dataclass
class LLMResult:
    data: dict[str, Any]
    model: str
    prompt_tokens: int
    completion_tokens: int
    latency_ms: float
    cached: bool
    cached_tokens: int = 0


class LLMError(Exception):
    """The provider failed: timeout, transport error, refusal or an answer that is not JSON."""


@runtime_checkable
class Provider(Protocol):
    name: str
    model: str

    def complete_json(
        self, *, system: str, user: str, schema: dict[str, Any], timeout_s: float
    ) -> LLMResult:
        """Return the model's JSON object for ``schema`` or raise LLMError within ``timeout_s``."""
        ...


@dataclass
class ToolCall:
    tool: str
    args: dict[str, Any]
    result_count: int
    latency_ms: float

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class Rejection:
    product_key: str
    reason_code: str
    reason: str

    def __post_init__(self) -> None:
        if self.reason_code not in REJECTION_CODES:
            raise ValueError(f"reason_code must be one of {REJECTION_CODES}: {self.reason_code!r}")

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class AgentCard:
    product_key: str
    role: str
    title: str
    selected_sku: str | None = None
    price: str | None = None
    url: str | None = None
    reasons: list[str] = field(default_factory=list)
    # Constraint name -> "match", "conflict" or "unknown".
    checks: dict[str, str] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.role not in ROLES:
            raise ValueError(f"role must be one of {ROLES}: {self.role!r}")
        wrong = {name: value for name, value in self.checks.items() if value not in _CHECK_VALUES}
        if wrong:
            raise ValueError(f"checks must be one of {_CHECK_VALUES}: {wrong!r}")

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class AgentTrace:
    understood: TaskRecord
    fast_path: bool
    rounds: int = 0
    tool_calls: list[ToolCall] = field(default_factory=list)
    rejected: list[Rejection] = field(default_factory=list)
    llm_calls: int = 0
    prompt_tokens: int = 0
    completion_tokens: int = 0
    cost_rub: float = 0.0
    cache_hits: int = 0
    latency_ms: float = 0.0
    notes: list[str] = field(default_factory=list)
    # Prompt tokens the provider served from its own cache, priced at the cached rate.
    cached_tokens: int = 0

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class ClarifyingQuestion(TypedDict):
    """One buyer-facing prompt. Its id identifies the answer and options are display strings."""

    id: str
    text: str
    options: list[str]


@dataclass
class AgentResult:
    query: str
    profile: str | None
    cards: list[AgentCard]
    bundle: list[dict[str, Any]]
    clarifying_questions: list[ClarifyingQuestion]
    trace: AgentTrace

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
