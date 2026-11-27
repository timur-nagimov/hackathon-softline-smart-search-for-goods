"""Check the public-surface table from source, without importing agent searches."""

import ast
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
DOCUMENT = ROOT / "docs/agent-architecture.md"
PROVIDER = "Provider.complete_json(*, system, user, schema, timeout_s)"


def _rows(document):
    table = document.split("## Modules and contracts\n", 1)[1].split("\n## ", 1)[0]
    rows = []
    for line in table.splitlines():
        if not line.startswith("| `search."):
            continue
        module, task, status, exports, role = [part.strip() for part in line.split("|")[1:-1]]
        assert status in {"Merged", "Planned"}, f"Explicit status required: {module}"
        assert task.startswith("T-") and role
        rows.append((module.strip("`"), status, re.findall(r"`([^`]+)`", exports)))
    assert rows, "Missing module table"
    return rows


def _resolve(tree, name):
    """Resolve definitions and constants, including class methods, through the AST."""
    node = tree
    for part in name.split("."):
        found = None
        for child in getattr(node, "body", []):
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                if child.name == part:
                    found = child
            elif isinstance(child, (ast.Assign, ast.AnnAssign)):
                targets = child.targets if isinstance(child, ast.Assign) else [child.target]
                if any(isinstance(target, ast.Name) and target.id == part for target in targets):
                    found = child
        assert found is not None, f"Missing export: {name}"
        node = found
    return node


def _signature(args):
    def names(values):
        return tuple(value.arg for value in values if value.arg not in {"self", "cls"})

    def defaults(values):
        return tuple(None if value is None else ast.dump(value) for value in values)

    return (
        names(args.posonlyargs), names(args.args), names(args.kwonlyargs),
        args.vararg.arg if args.vararg else None,
        args.kwarg.arg if args.kwarg else None,
        defaults(args.defaults), defaults(args.kw_defaults),
    )


def _verify(document, source_overrides=None):
    source_overrides = source_overrides or {}
    for module, status, exports in _rows(document):
        if status == "Planned":
            continue
        path = ROOT / "src" / Path(*module.split(".")).with_suffix(".py")
        assert path.is_file(), f"Missing merged module: {module}"
        tree = ast.parse(source_overrides.get(module, path.read_text(encoding="utf-8")))
        assert exports, f"No merged exports documented: {module}"
        for export in exports:
            name = export.split("(", 1)[0]
            node = _resolve(tree, name)
            if "(" in export:
                # Parse the documented parameters as Python; compare names, parameter kinds
                # and defaults, while ignoring annotations and the implicit receiver.
                documented = ast.parse("def surface" + export[export.index("("):] + ": pass")
                assert isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)), export
                assert _signature(node.args) == _signature(documented.body[0].args), (
                    f"Signature mismatch: {module}.{export}"
                )


def test_documented_merged_exports_and_signatures_resolve():
    _verify(DOCUMENT.read_text(encoding="utf-8"))


def test_required_provider_and_business_surface_is_documented():
    rows = {module: (status, exports) for module, status, exports in _rows(DOCUMENT.read_text())}
    status, contracts = rows["search.agent.contracts"]
    assert status == "Merged"
    assert {PROVIDER, "ToolCall", "LLMResult", "LLMError"} <= set(contracts)
    assert not {"ToolResult", "LLMProvider"} & {item.split("(")[0] for item in contracts}
    status, business = rows["search.agent.business"]
    assert status == "Merged"
    assert "build_report(events_path, products, *, knowledge_dir='knowledge')" in business
    assert "render_html(report)" in business


@pytest.mark.parametrize("export", ["ToolResult", "LLMProvider", "AgentTrace.missing_method"])
def test_nonexistent_claimed_merged_export_is_detected(export):
    document = DOCUMENT.read_text().replace("`ToolCall`", f"`{export}`")
    with pytest.raises(AssertionError, match="Missing export"):
        _verify(document)


@pytest.mark.parametrize("parameters", [
    "*, prompt, user, schema, timeout_s",
    "system, user, schema, timeout_s",
    "*, system, user, schema, timeout_s=3.0",
    "*, system, schema, timeout_s",
])
def test_changed_documented_provider_parameters_are_detected(parameters):
    document = DOCUMENT.read_text().replace(PROVIDER, f"Provider.complete_json({parameters})")
    with pytest.raises(AssertionError, match="Signature mismatch"):
        _verify(document)


def test_changed_required_source_provider_parameter_is_detected():
    path = ROOT / "src/search/agent/contracts.py"
    source = path.read_text().replace("system: str, user: str", "prompt: str, user: str")
    assert source != path.read_text()
    with pytest.raises(AssertionError, match="Signature mismatch"):
        _verify(DOCUMENT.read_text(), {"search.agent.contracts": source})


def test_explicitly_planned_missing_module_is_tolerated_but_merged_is_not():
    document = (
        "## Modules and contracts\n"
        "| `search.agent.unimplemented_future` | T-9999 | Planned | `future_api()` | Goal |\n"
    )
    _verify(document)
    with pytest.raises(AssertionError, match="Missing merged module"):
        _verify(document.replace("Planned", "Merged"))
    with pytest.raises(AssertionError, match="Explicit status required"):
        _verify(document.replace("Planned", "Unknown"))
