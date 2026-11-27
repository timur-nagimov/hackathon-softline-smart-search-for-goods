import copy
import json
from typing import get_args, get_origin, get_type_hints, is_typeddict

import pytest

from search.agent import contracts
from search.agent.clarify import clarifying_questions
from search.agent.contracts import (
    INTENTS,
    KINDS,
    LICENSE_TYPES,
    REJECTION_CODES,
    ROLES,
    SCHEMA_VERSION,
    SEGMENTS,
    TASK_RECORD_JSON_SCHEMA,
    AgentCard,
    AgentResult,
    AgentTrace,
    Constraints,
    LLMError,
    LLMResult,
    Provider,
    Rejection,
    TaskRecord,
    ToolCall,
    validate_llm_record,
)

QUERY = "нужен антивирус для 10 компьютеров на Astra кроме Kaspersky"


def full_record() -> TaskRecord:
    return TaskRecord(
        query=QUERY,
        intent="task",
        kind="software",
        category="антивирус",
        vendors_include=["Dr.Web"],
        vendors_exclude=["Kaspersky"],
        family="Dr.Web Enterprise Security Suite",
        edition="Комплексная защита",
        version="13",
        constraints=Constraints(
            users=10,
            devices=10,
            duration_months=12,
            os="Astra Linux",
            license_type="new",
            budget_rub=150000,
        ),
        segment="smb",
        search_queries=["антивирус Astra Linux", "Dr.Web для Linux"],
        source="llm",
        confidence=0.85,
    )


def llm_payload() -> dict:
    return {
        "intent": "task",
        "kind": "software",
        "category": "антивирус",
        "vendors_include": [],
        "vendors_exclude": ["Kaspersky"],
        "family": None,
        "edition": None,
        "version": None,
        "constraints": {
            "users": None,
            "devices": 10,
            "duration_months": None,
            "os": "Astra Linux",
            "license_type": None,
            "budget_rub": None,
        },
        "segment": None,
        "search_queries": ["антивирус Astra Linux"],
    }


def agent_result() -> AgentResult:
    record = full_record()
    trace = AgentTrace(
        understood=record,
        fast_path=False,
        rounds=2,
        tool_calls=[
            ToolCall("rank", {"query": "антивирус Astra Linux", "limit": 20}, 14, 12.5),
            ToolCall("recommend", {"product_key": "drweb-ess"}, 3, 4.0),
        ],
        rejected=[
            Rejection("kaspersky-kes", "excluded_vendor", "Kaspersky исключён пользователем"),
            Rejection("eset-win", "wrong_platform", "Только для Windows"),
        ],
        llm_calls=1,
        prompt_tokens=812,
        completion_tokens=96,
        cost_rub=0.42,
        cache_hits=0,
        latency_ms=1840.3,
        notes=["vendor filter removed 1 product"],
    )
    cards = [
        AgentCard(
            "drweb-ess",
            "exact",
            "Dr.Web Enterprise Security Suite",
            selected_sku="LBW-AC-12M-10-A3",
            price="18 900 ₽",
            url="https://store.softline.ru/drweb/ess/",
            reasons=["поддерживает Astra Linux", "лицензия на 10 устройств"],
            checks={"os": "match", "devices": "match", "budget_rub": "unknown"},
        ),
        AgentCard("kaspersky-free", "analog", "Аналог", checks={"vendor": "conflict"}),
    ]
    bundle = [{"product_key": "drweb-ess", "sku": "LBW-AC-12M-10-A3", "qty": 1}]
    return AgentResult(QUERY, "smb", cards, bundle, clarifying_questions(record), trace)


def test_public_constants_match_the_contract():
    assert SCHEMA_VERSION == 1
    assert INTENTS == ("product", "category", "task", "comparison", "nonsense")
    assert KINDS == ("software", "hardware", "service")
    assert SEGMENTS == ("gov", "smb", "enterprise")
    assert LICENSE_TYPES == ("new", "renewal")
    assert ROLES == ("exact", "analog", "upsell")
    assert REJECTION_CODES == (
        "excluded_vendor",
        "wrong_edition",
        "wrong_platform",
        "wrong_version",
        "addon_not_base",
        "constraint_conflict",
        "duplicate_family",
        "irrelevant",
    )


def test_full_task_record_round_trips_through_plain_json():
    record = full_record()
    data = record.to_dict()

    assert data["constraints"] == {
        "users": 10,
        "devices": 10,
        "duration_months": 12,
        "os": "Astra Linux",
        "license_type": "new",
        "budget_rub": 150000,
    }
    assert data["vendors_exclude"] == ["Kaspersky"]
    assert json.loads(json.dumps(data, ensure_ascii=False)) == data
    assert TaskRecord.from_dict(data) == record
    assert TaskRecord.from_dict(json.loads(json.dumps(data))) == record


def test_minimal_record_takes_defaults_and_defaults_are_not_shared():
    record = TaskRecord.from_dict({"query": "ноутбук", "intent": "category"})

    assert record == TaskRecord(query="ноутбук", intent="category")
    assert record.constraints == Constraints()
    assert record.source == "rules"
    assert record.confidence == 0.0
    record.vendors_exclude.append("Acer")
    record.constraints.devices = 3
    fresh = TaskRecord(query="ноутбук", intent="category")
    assert fresh.vendors_exclude == []
    assert fresh.constraints.devices is None


def test_from_dict_copies_lists_and_normalises_integer_confidence():
    data = full_record().to_dict()
    data["confidence"] = 1
    record = TaskRecord.from_dict(data)
    data["vendors_exclude"].append("ESET")
    data["constraints"]["devices"] = 99

    assert record.vendors_exclude == ["Kaspersky"]
    assert record.constraints.devices == 10
    assert record.confidence == 1.0 and isinstance(record.confidence, float)


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ({"colour": "red"}, "colour: unexpected property"),
        ({"users": 10}, "users: unexpected property"),
        ({"intent": "buy"}, "intent: must be one of"),
        ({"constraints": {"users": "ten"}}, "constraints.users: expected integer or null"),
        ({"constraints": {"users": True}}, "constraints.users: expected integer or null"),
        ({"constraints": {"devices": 2.5}}, "constraints.devices: expected integer or null"),
        ({"constraints": {"users": 0}}, "constraints.users: must be at least 1"),
        ({"constraints": {"seats": 3}}, "constraints.seats: unexpected property"),
        ({"constraints": {"license_type": "upgrade"}}, "constraints.license_type: must be one"),
        ({"constraints": None}, "constraints: expected object"),
        ({"vendors_exclude": None}, "vendors_exclude: expected array"),
        ({"vendors_exclude": "Kaspersky"}, "vendors_exclude: expected array"),
        ({"vendors_include": [""]}, "vendors_include[0]: must not be empty"),
        ({"search_queries": ["a", "b", "c", "d"]}, "search_queries: allows at most 3"),
        ({"kind": "food"}, "kind: must be one of"),
        ({"segment": "b2c"}, "segment: must be one of"),
        ({"source": "gpt"}, "source: must be one of"),
        ({"confidence": 1.5}, "confidence: must be at most 1"),
        ({"confidence": float("nan")}, "confidence: expected number"),
        ({"confidence": "high"}, "confidence: expected number"),
        ({"query": None}, "query: expected string"),
        ({"vendors_include": ["kaspersky"]}, "also listed in vendors_include"),
    ],
)
def test_from_dict_rejects_wrong_keys_types_and_values(change, message):
    data = full_record().to_dict()
    for key, value in change.items():
        if key == "constraints" and isinstance(value, dict):
            data["constraints"].update(value)
        else:
            data[key] = value

    with pytest.raises(ValueError, match="invalid task record") as error:
        TaskRecord.from_dict(data)
    assert message in str(error.value)


@pytest.mark.parametrize("missing", ["query", "intent"])
def test_from_dict_requires_query_and_intent(missing):
    data = full_record().to_dict()
    del data[missing]

    with pytest.raises(ValueError, match=f"{missing}: is required"):
        TaskRecord.from_dict(data)


@pytest.mark.parametrize("data", [None, [], "task", 3])
def test_from_dict_rejects_non_objects(data):
    with pytest.raises(ValueError, match="record: expected object"):
        TaskRecord.from_dict(data)


def test_constraints_from_dict_is_strict():
    assert Constraints.from_dict({"devices": 10, "os": "Astra Linux"}) == Constraints(
        devices=10, os="Astra Linux"
    )
    with pytest.raises(ValueError, match="constraints.users: expected integer"):
        Constraints.from_dict({"users": "ten"})
    with pytest.raises(ValueError, match="constraints.term: unexpected property"):
        Constraints.from_dict({"term": 12})


def test_agent_result_to_dict_is_json_serializable():
    result = agent_result()
    data = result.to_dict()
    text = json.dumps(data, ensure_ascii=False)

    assert json.loads(text) == data
    assert data["trace"]["understood"]["constraints"]["os"] == "Astra Linux"
    assert data["trace"]["tool_calls"][0] == {
        "tool": "rank",
        "args": {"query": "антивирус Astra Linux", "limit": 20},
        "result_count": 14,
        "latency_ms": 12.5,
    }
    assert data["trace"]["rejected"][0]["reason_code"] == "excluded_vendor"
    assert data["cards"][0]["checks"] == {
        "os": "match",
        "devices": "match",
        "budget_rub": "unknown",
    }
    assert data["cards"][1]["selected_sku"] is None
    assert TaskRecord.from_dict(data["trace"]["understood"]) == result.trace.understood


def test_agent_result_with_fast_path_defaults_serialises():
    trace = AgentTrace(understood=TaskRecord(query="asdfgh", intent="nonsense"), fast_path=True)
    # Older callers may still supply a string question for serialization at runtime.
    result = AgentResult("asdfgh", None, [], [], ["Что вы ищете?"], trace)

    data = json.loads(json.dumps(result.to_dict()))
    assert data["clarifying_questions"] == ["Что вы ищете?"]
    assert data["profile"] is None
    assert data["trace"]["rounds"] == 0
    assert data["trace"]["tool_calls"] == [] and data["trace"]["notes"] == []
    assert trace.to_dict() == data["trace"]


def test_agent_result_preserves_typed_questions_from_clarify():
    field_type = get_type_hints(AgentResult)["clarifying_questions"]
    assert get_origin(field_type) is list
    question_type, = get_args(field_type)
    assert is_typeddict(question_type)
    fields = {"id": str, "text": str, "options": list[str]}
    assert get_type_hints(question_type) == fields
    assert question_type.__required_keys__ == fields.keys()

    record = TaskRecord("Нужна защита офиса", "task")
    questions = clarifying_questions(record)
    result = AgentResult(record.query, None, [], [], questions, AgentTrace(record, False))
    data = result.to_dict()
    restored = json.loads(json.dumps(data, ensure_ascii=False, allow_nan=False))
    assert restored["clarifying_questions"] == questions
    assert questions
    for question in questions:
        assert question.keys() == fields.keys()
        assert isinstance(question["id"], str) and isinstance(question["text"], str)
        assert isinstance(question["options"], list) and question["options"]
        assert all(isinstance(option, str) for option in question["options"])
    data["clarifying_questions"][0]["options"].clear()
    assert questions[0]["options"]


def test_cards_and_rejections_reject_unknown_codes():
    with pytest.raises(ValueError, match="reason_code"):
        Rejection("p1", "too_expensive", "дорого")
    with pytest.raises(ValueError, match="role"):
        AgentCard("p1", "bestseller", "Товар")
    with pytest.raises(ValueError, match="checks"):
        AgentCard("p1", "exact", "Товар", checks={"os": "yes"})
    assert Rejection("p1", "irrelevant", "не по теме").to_dict()["reason_code"] == "irrelevant"
    assert AgentCard("p1", "upsell", "Товар").to_dict()["reasons"] == []


def test_provider_protocol_and_llm_types():
    class FakeProvider:
        name = "fake"
        model = "fake-1"

        def complete_json(self, *, system, user, schema, timeout_s):
            if timeout_s <= 0:
                raise LLMError("timeout")
            return LLMResult(llm_payload(), self.model, 120, 40, 15.0, False)

    provider = FakeProvider()
    assert isinstance(provider, Provider)
    assert not isinstance(object(), Provider)
    result = provider.complete_json(
        system="s", user=QUERY, schema=TASK_RECORD_JSON_SCHEMA, timeout_s=3.0
    )
    assert validate_llm_record(result.data) == []
    assert issubclass(LLMError, Exception)
    with pytest.raises(LLMError):
        provider.complete_json(system="s", user=QUERY, schema={}, timeout_s=0)


def test_llm_schema_shape():
    schema = TASK_RECORD_JSON_SCHEMA
    expected = [
        "intent",
        "kind",
        "category",
        "vendors_include",
        "vendors_exclude",
        "family",
        "edition",
        "version",
        "constraints",
        "segment",
        "search_queries",
    ]

    assert schema["$schema"] == "https://json-schema.org/draft/2020-12/schema"
    assert schema["type"] == "object"
    assert schema["additionalProperties"] is False
    assert list(schema["properties"]) == expected
    assert schema["required"] == expected
    assert schema["properties"]["intent"]["enum"] == list(INTENTS)
    assert schema["properties"]["search_queries"]["minItems"] == 1
    assert schema["properties"]["search_queries"]["maxItems"] == 3
    constraints = schema["properties"]["constraints"]
    assert constraints["additionalProperties"] is False
    assert list(constraints["properties"]) == [
        "users",
        "devices",
        "duration_months",
        "os",
        "license_type",
        "budget_rub",
    ]
    assert constraints["properties"]["license_type"]["enum"] == ["new", "renewal", None]
    json.dumps(schema)


def test_valid_llm_payload_has_no_errors_and_becomes_a_record():
    payload = llm_payload()

    assert validate_llm_record(payload) == []
    record = TaskRecord.from_dict({**payload, "query": QUERY, "source": "llm", "confidence": 0.9})
    assert record.constraints == Constraints(devices=10, os="Astra Linux")
    assert record.vendors_exclude == ["Kaspersky"]


def test_full_llm_payload_with_every_value_set_is_valid():
    payload = {
        key: value
        for key, value in full_record().to_dict().items()
        if key not in ("query", "source", "confidence")
    }
    payload["search_queries"] = ["a", "b", "c"]

    assert validate_llm_record(payload) == []


def invalid(change) -> list[str]:
    payload = llm_payload()
    change(payload)
    return validate_llm_record(payload)


def test_llm_errors_for_the_contract_cases():
    def missing_intent(p):
        del p["intent"]

    def four_queries(p):
        p["search_queries"] = ["a", "b", "c", "d"]

    def extra(p):
        p["price"] = 100

    def upgrade(p):
        p["constraints"]["license_type"] = "upgrade"

    def negative_users(p):
        p["constraints"]["users"] = -5

    assert invalid(missing_intent) == ["intent: is required"]
    assert invalid(four_queries) == ["search_queries: allows at most 3 items, got 4"]
    assert invalid(extra) == ["price: unexpected property"]
    assert invalid(upgrade) == [
        'constraints.license_type: must be one of "new", "renewal", null, got "upgrade"'
    ]
    assert invalid(negative_users) == ["constraints.users: must be at least 1, got -5"]


@pytest.mark.parametrize(
    ("path", "value", "message"),
    [
        (("search_queries",), [], "search_queries: needs at least 1 item"),
        (("search_queries",), ["ok", 7], "search_queries[1]: expected string"),
        (("search_queries",), ["ok", ""], "search_queries[1]: must not be empty"),
        (("constraints", "seats"), 5, "constraints.seats: unexpected property"),
        (("constraints", "users"), True, "constraints.users: expected integer or null"),
        (("constraints", "users"), 10.0, "constraints.users: expected integer or null"),
        (("constraints", "budget_rub"), 0, "constraints.budget_rub: must be at least 1"),
        (("constraints",), {}, "constraints.users: is required"),
        (("intent",), None, "intent: expected string"),
        (("intent",), "buy", "intent: must be one of"),
        (("kind",), "Software", "kind: must be one of"),
        (("segment",), "b2b", "segment: must be one of"),
        (("vendors_include",), ["Kaspersky"], "also listed in vendors_include"),
        (("category",), "", "category: must not be empty"),
    ],
)
def test_llm_errors_for_other_bad_payloads(path, value, message):
    payload = llm_payload()
    target = payload
    for key in path[:-1]:
        target = target[key]
    target[path[-1]] = value

    errors = validate_llm_record(payload)
    assert errors and any(message in error for error in errors), errors


def test_llm_record_reports_every_problem_and_non_objects():
    payload = llm_payload()
    del payload["segment"]
    payload["intent"] = "buy"
    payload["constraints"]["users"] = -1
    payload["extra"] = 1
    payload["vendors_include"] = ["KASPERSKY"]

    assert validate_llm_record(payload) == [
        "segment: is required",
        'intent: must be one of "product", "category", "task", "comparison", "nonsense", got "buy"',
        "constraints.users: must be at least 1, got -1",
        "extra: unexpected property",
        'vendors_exclude: also listed in vendors_include: ["Kaspersky"]',
    ]
    payload["vendors_include"] = "KASPERSKY"
    errors = validate_llm_record(payload)
    assert 'vendors_include: expected array, got "KASPERSKY"' in errors
    assert not any("also listed" in error for error in errors)
    assert validate_llm_record([]) == ["record: expected object, got []"]
    assert validate_llm_record(None) == ["record: expected object, got null"]


def test_editing_the_public_schema_does_not_change_validation():
    original = copy.deepcopy(TASK_RECORD_JSON_SCHEMA)
    TASK_RECORD_JSON_SCHEMA["properties"]["search_queries"]["maxItems"] = 10
    try:
        payload = llm_payload()
        payload["search_queries"] = ["a", "b", "c", "d"]
        assert validate_llm_record(payload)
    finally:
        TASK_RECORD_JSON_SCHEMA.clear()
        TASK_RECORD_JSON_SCHEMA.update(original)
    assert contracts.TASK_RECORD_JSON_SCHEMA == original
