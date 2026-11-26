"""Independent real CLI boundaries; genuine fixture inputs and synthetic path controls."""

import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

from search import PROJECT_ROOT
from search.build import build_index

MODULES = ("inspect_product", "explore_knowledge", "compare_reports", "export_session")
KEY = "group:447243"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def inventory(directory):
    return {str(p.relative_to(directory)): sha(p) for p in directory.rglob("*") if p.is_file()}


@pytest.fixture(scope="module")
def genuine(tmp_path_factory):
    root = tmp_path_factory.mktemp("CLI исходные данные")
    knowledge = root / "знания с пробелами"
    shutil.copytree(PROJECT_ROOT / "knowledge", knowledge)
    feed = PROJECT_ROOT / "tests/fixtures/feed_sample.xml"
    provenance = json.loads((feed.parent / "feed_provenance.json").read_text())
    assert sha(feed) == provenance["fixture_sha256"]
    index = root / "индекс с пробелами"
    build_index(feed, index, aliases_path=knowledge / "aliases.yaml")
    return index, knowledge


def cli(module, cwd, *args):
    command = [sys.executable, "-m", f"search.{module}", *map(str, args)]
    result = subprocess.run(command, cwd=cwd, capture_output=True, text=True, timeout=30)
    # -s exposes full process output as machine-readable audit evidence.
    print(json.dumps({"module": module, "argv": list(map(str, args)),
                      "returncode": result.returncode, "stdout": result.stdout,
                      "stderr": result.stderr}, ensure_ascii=False))
    return result


def arguments(module, index, knowledge, output):
    return {
        "inspect_product": ["--index", index, "--product-key", KEY, "--output", output],
        "explore_knowledge": ["--knowledge-dir", knowledge, "--output", output],
        "compare_reports": [PROJECT_ROOT / "reports/metrics.json"] * 2 + ["--output", output],
        "export_session": ["--index", index, "--knowledge", knowledge,
                           "--query", "МТС Линк Про", "--output", output],
    }[module]


@pytest.mark.parametrize("module", MODULES)
def test_a1_a2_missing_required_arguments_are_diagnostic(module, tmp_path):
    result = cli(module, tmp_path)
    assert result.returncode == 2
    assert "required" in result.stderr and "usage:" in result.stderr
    assert result.stdout == "" and "Traceback" not in result.stderr
    assert list(tmp_path.iterdir()) == []


def test_a1_a2_unicode_positive_controls_and_original_inputs(genuine, tmp_path):
    index, knowledge = genuine
    before = inventory(index), inventory(knowledge)
    working = tmp_path / "покупатель с пробелами"
    working.mkdir()
    products = json.loads((index / "products.json").read_text())
    inspect_key = "group:3761"
    expected = next(p for p in products if p["product_key"] == inspect_key)
    output = working / "лицензии Касперского.json"
    result = cli("inspect_product", working, "--index", index / "products.json",
                 "--product-key", inspect_key, "--limit", "1", "--output", output)
    assert result.returncode == 0 and result.stdout == result.stderr == ""
    inspected = json.loads(output.read_text())
    assert inspected["product"] == expected
    assert inspected["variant_count"] == len(expected["variants"]) > 1
    assert inspected["source"]["products_sha256"] == sha(index / "products.json")

    page, snapshot = working / "история.html", working / "история.json"
    result = cli("explore_knowledge", working, "--knowledge-dir", knowledge,
                 "--query", "2023-10-19", "--type", "former_name",
                 "--output", page, "--json-output", snapshot)
    assert result.returncode == 0 and result.stderr == ""
    records = json.loads(snapshot.read_text())["entries"]
    source = yaml.safe_load((knowledge / "aliases.yaml").read_text())["entries"]
    expected_history = [r for r in source if r.get("effective_on") == "2023-10-19"]
    assert expected_history and [r["record"] for r in records] == expected_history

    page, snapshot = working / "сессия.html", working / "сессия.json"
    result = cli("export_session", working, "--index", index, "--knowledge", knowledge,
                 "--query", "МТС Линк Про", "--output", page, "--json-output", snapshot)
    assert result.returncode == 0 and result.stderr == ""
    session = json.loads(snapshot.read_text())
    assert session["source"]["population"]["products"] == len(products)
    assert session["queries"][0]["query"] == "МТС Линк Про"
    card = session["queries"][0]["response"]["results"][0]
    assert card["product_key"] == KEY
    expected = next(p for p in products if p["product_key"] == KEY)
    variant = next(v for v in expected["variants"] if v["sku"] == card["selected_sku"])
    assert next(v for v in card["variants"] if v["sku"] == card["selected_sku"]) == variant
    assert (card["url"], card["price"]) == (variant["url"], variant["price"])
    assert all(sha(Path(p)) == digest for p, digest in session["source"]["file_sha256"].items())

    before_report, after_report = working / "до.json", working / "после.json"
    payload = (PROJECT_ROOT / "reports/metrics.json").read_bytes()
    before_report.write_bytes(payload)
    after_report.write_bytes(payload)
    output = working / "сравнение.md"
    result = cli("compare_reports", working, before_report, after_report, "--output", output)
    assert result.returncode == 0 and result.stdout == result.stderr == ""
    assert "Status: comparable." in output.read_text()
    assert before_report.read_bytes() == after_report.read_bytes() == payload
    assert before == (inventory(index), inventory(knowledge))


@pytest.mark.parametrize("module", MODULES)
def test_a1_a2_blocked_parent_fails_without_input_changes(genuine, tmp_path, module):
    index, knowledge = genuine
    before = inventory(index), inventory(knowledge)
    # A regular-file parent is unwritable as a directory, even for privileged users.
    blocker = tmp_path / "не каталог"
    blocker.write_bytes(b"synthetic caller sentinel\x00\xff")
    result = cli(module, tmp_path, *arguments(module, index, knowledge, blocker / "result"))
    assert result.returncode != 0 and result.stdout == ""
    assert "Not a directory" in result.stderr or "existing parent directory" in result.stderr
    assert blocker.read_bytes() == b"synthetic caller sentinel\x00\xff"
    assert list(tmp_path.iterdir()) == [blocker]
    assert before == (inventory(index), inventory(knowledge))


@pytest.mark.parametrize("module", ["explore_knowledge", "export_session"])
def test_a1_a2_symlink_equivalent_outputs_rejected(genuine, tmp_path, module):
    index, knowledge = genuine
    before = inventory(index), inventory(knowledge)
    output, alias = tmp_path / "результат.html", tmp_path / "другое имя.json"
    output.write_bytes(b"synthetic previous result")
    alias.symlink_to(output)
    result = cli(module, tmp_path, *arguments(module, index, knowledge, output),
                 "--json-output", alias)
    assert result.returncode == 2 and result.stdout == ""
    assert "distinct" in result.stderr or "different files" in result.stderr
    assert output.read_bytes() == alias.read_bytes() == b"synthetic previous result"
    assert before == (inventory(index), inventory(knowledge))


def test_a1_a2_knowledge_input_hardlink_is_rejected(genuine, tmp_path):
    _, original = genuine
    knowledge = tmp_path / "копия знаний"
    shutil.copytree(original, knowledge)
    source, output = knowledge / "aliases.yaml", tmp_path / "alias.html"
    os.link(source, output)
    before = inventory(knowledge)
    result = cli("explore_knowledge", tmp_path, "--knowledge-dir", knowledge,
                 "--query", "WEBINAR", "--type", "former_name", "--output", output)
    assert result.returncode == 2 and result.stdout == ""
    assert "overwrite" in result.stderr and "Traceback" not in result.stderr
    assert inventory(knowledge) == before


@pytest.mark.parametrize("module", ["inspect_product", "export_session", "compare_reports"])
def test_a1_a2_hardlink_source_bytes_survive(genuine, tmp_path, module):
    index, knowledge = genuine
    source = (PROJECT_ROOT / "reports/metrics.json" if module == "compare_reports"
              else index / "products.json")
    # Never expose genuine shared input inodes to a potentially destructive command.
    local = tmp_path / "caller source.json"
    local.write_bytes(source.read_bytes())
    output = tmp_path / "hardlink output.html"
    os.link(local, output)
    if module == "inspect_product":
        args = ["--index", local, "--product-key", KEY, "--output", output]
    elif module == "compare_reports":
        args = [local, local, "--output", output]
    else:
        # Use a dereferenced private built generation; products.json is the linked source.
        private = tmp_path / "private index"
        shutil.copytree(index.resolve(), private)
        output.unlink()
        local = private / "products.json"
        os.link(local, output)
        args = arguments(module, private, knowledge, output)
    before = local.read_bytes()
    result = cli(module, tmp_path, *args)
    assert local.read_bytes() == before
    if module == "compare_reports":
        assert result.returncode == 2 and "overwrite" in result.stderr
        assert output.read_bytes() == before
    else:
        # Atomic replacement may safely detach the output inode instead of rejecting.
        assert result.returncode == 0, result.stderr
        assert not output.samefile(local)
        assert output.read_bytes() != before


@pytest.mark.parametrize("module", ["inspect_product", "compare_reports"])
def test_a1_a2_invalid_utf8_is_rejected_without_output_loss(tmp_path, module):
    source, output = tmp_path / "ошибка.json", tmp_path / "previous output"
    source.write_bytes(b"\xffsynthetic invalid UTF-8")
    output.write_bytes(b"synthetic previous output")
    args = (["--index", source, "--product-key", KEY] if module == "inspect_product"
            else [source, source])
    result = cli(module, tmp_path, *args, "--output", output)
    assert result.returncode != 0 and result.stdout == ""
    assert "decode" in result.stderr and "Traceback" not in result.stderr
    assert source.read_bytes() == b"\xffsynthetic invalid UTF-8"
    assert output.read_bytes() == b"synthetic previous output"
