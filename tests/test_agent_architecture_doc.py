"""Keep the architecture inventory and clarification wire shape aligned with source."""

import re
from pathlib import Path
from typing import get_type_hints

from search.agent.clarify import clarifying_questions
from search.agent.contracts import (
    AgentResult,
    AgentTrace,
    ClarifyingQuestion,
    TaskRecord,
)

ROOT = Path(__file__).resolve().parents[1]
DOCUMENT = ROOT / "docs/agent-architecture.md"


def test_module_status_table_matches_checkout():
    rows = re.findall(
        r"^\| `(search\.[\w.]+)` \| (T-\d+) \| (Merged|Planned) \|",
        DOCUMENT.read_text(), re.MULTILINE,
    )
    modules = {module: (task, status) for module, task, status in rows}
    assert len(modules) == len(rows), "Duplicate module rows"
    present = {
        f"search.agent.{path.stem}"
        for path in (ROOT / "src/search/agent").glob("*.py")
        if path.stem != "__init__"
    } | {"search.agent_vocabulary"}
    assert {module for module, (_, status) in modules.items() if status == "Merged"} == present
    for module, (_, status) in modules.items():
        path = ROOT / "src" / Path(*module.split(".")).with_suffix(".py")
        assert path.is_file() == (status == "Merged"), module
    assert modules["search.agent.verify"] == ("T-1453", "Merged")
    assert modules["search.agent.loop"] == ("T-1457", "Merged")
    assert modules["search.agent.business_routes"] == ("T-1510", "Merged")


def test_clarification_annotation_documentation_and_serialization():
    assert get_type_hints(AgentResult)["clarifying_questions"] == list[ClarifyingQuestion]
    assert get_type_hints(ClarifyingQuestion) == {
        "id": str, "text": str, "options": list[str],
    }
    document = DOCUMENT.read_text()
    for text in (
        "AgentResult.clarifying_questions", "list[ClarifyingQuestion]",
        "id: str", "text: str", "options: list[str]", "{id, text, options}",
    ):
        assert text in document
    record = TaskRecord(query="защита рабочих мест филиала", intent="task")
    questions = clarifying_questions(record)
    assert 1 <= len(questions) <= 2
    for question in questions:
        assert set(question) == {"id", "text", "options"}
        assert isinstance(question["id"], str)
        assert isinstance(question["text"], str)
        assert isinstance(question["options"], list)
        assert all(isinstance(option, str) for option in question["options"])
    result = AgentResult(record.query, None, [], [], questions, AgentTrace(record, True))
    assert result.to_dict()["clarifying_questions"] == questions
