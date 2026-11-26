"""Bounded actual-CLI comparisons: genuine feed sample and explicit synthetic controls."""

import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
import yaml
from lxml import html

from search.build import build_index, load_products
from search.compare_queries import _differences
from search.models import Product, Variant
from search.rank import search

FIXTURE = Path(__file__).parent / "fixtures/feed_sample.xml"
KNOWLEDGE = Path(__file__).resolve().parents[1] / "knowledge"


def cli(index, left, right, output, *extra, injection=None):
    # A subprocess and timeout guarantee each invocation exits without a server.
    command = [sys.executable, "-m", "search.compare_queries"]
    if injection:
        command = [sys.executable, "-c", injection]
    return subprocess.run(
        [*command, "--index", str(index), "--left", left, "--right", right,
         "--output", str(output), *map(str, extra)],
        capture_output=True, text=True, timeout=45, check=False,
    )


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


@pytest.fixture(scope="module")
def genuine_index(tmp_path_factory):
    index = tmp_path_factory.mktemp("query-comparison") / "index"
    build_index(FIXTURE, index)
    return index


def synthetic(tmp_path, url="https://example.test/licence?a=1&b=2"):
    """These rows are synthetic, not catalogue measurements or verified knowledge."""
    index = tmp_path / "index"
    index.mkdir()
    products = [Product(
        "synthetic:prism", 'Prism Archive <img src=x onerror="evil()">',
        variants=[Variant("prism-unknown", '<script>synthetic licence</script>', url,
                          price=None, available=False)],
    )] + [Product(f"synthetic:{i}", f"Synthetic filler {i}", variants=[
        Variant(str(i), "Synthetic licence", "https://example.test/" + str(i), price=10)
    ]) for i in range(3)]
    (index / "products.json").write_text(json.dumps([p.to_dict() for p in products]))
    knowledge = tmp_path / "knowledge"
    knowledge.mkdir()
    row = dict(type="alias", source="prism", target="synthetic:prism")
    # Use supported typed target and corresponding product key for source evidence.
    products[0].product_key = "group:synthetic-prism"
    (index / "products.json").write_text(json.dumps([p.to_dict() for p in products]))
    row.update(target=products[0].product_key, direction="source_to_target",
               source_url="https://example.test/evidence?x=1&y=2", verified_on="2026-10-17",
               verified_by="synthetic test", evidence_status="catalog_documented",
               scope="synthetic fixture", note="Synthetic source preservation control")
    (knowledge / "aliases.yaml").write_text(yaml.safe_dump({"schema_version": 1, "entries": [row]}))
    return index, knowledge


def test_a1_positive_queries_equal_public_search_and_preserve_source(genuine_index, tmp_path):
    left = "КриптоПро CSP версия 5.0 на 1 год"
    right = "крипто про csp 4.0 для сервера"
    output, json_output = tmp_path / "comparison.html", tmp_path / "comparison.json"
    original = {p: digest(p) for p in [*(genuine_index / ".current").resolve().iterdir(),
                                     *KNOWLEDGE.iterdir()] if p.is_file()}
    result = cli(genuine_index, left, right, output, "--json-output", json_output)
    assert result.returncode == 0, result.stderr
    assert result.stdout == ""
    report = json.loads(json_output.read_text())
    products = load_products(genuine_index)
    for side, query in [("left", left), ("right", right)]:
        generation = (genuine_index / "products.json").resolve().parent
        expected = search(query, products, index_dir=generation)
        assert report[side] == expected  # Complete responses, not selected projections.
        assert report[side]["understanding"]["sources"]
        assert report[side]["results"][0]["constraint_status"]["version"] == "match"
    selected = [report[side]["results"][0]["selected_sku"] for side in ("left", "right")]
    assert selected[0] != selected[1]
    assert report["source"]["products_sha256"] == digest(genuine_index / "products.json")
    assert report["source"]["product_count"] == len(products)
    assert report["source"]["catalog_dates"] == ["2026-11-25 14:12"]
    assert report["source"]["fts_used"] is True
    page = html.fromstring(output.read_text())
    for field in ("constraints", "entities", "mechanisms", "sources"):
        cells = page.xpath(f'//tr[@data-field="understanding.{field}"]/td/pre/text()')
        assert [json.loads(cell) for cell in cells] == [
            report[side]["understanding"][field] for side in ("left", "right")]
    for column, side in enumerate(("left", "right"), 1):
        articles = page.xpath(f'//tr[@data-card]/td[{column}]/article')
        assert len(articles) == 4
        for article, card in zip(articles, report[side]["results"][:4], strict=True):
            assert json.loads(article.xpath("./pre/text()")[0]) == card
            assert article.xpath("./p/a/@href")[0] == card["url"]
            assert all(source["source"] in article.text_content() for source in card["sources"])
    assert report["differences"]
    assert all(digest(path) == value for path, value in original.items())


def test_a1_absent_identity_is_honest_fallback(genuine_index, tmp_path):
    output, json_output = tmp_path / "absent.html", tmp_path / "absent.json"
    result = cli(genuine_index, "Microsoft Office 2097", "AnyDesk",
                 output, "--json-output", json_output)
    assert result.returncode == 0, result.stderr
    report = json.loads(json_output.read_text())
    assert report["left"]["understanding"]["constraints"]["unavailable_identity"]
    assert len(report["left"]["results"]) >= 4
    assert all(card["relevant"] is False for card in report["left"]["results"])
    assert all("каталог" in card["explanation"] for card in report["left"]["results"])
    assert "Fallback ≠ relevance" in output.read_text()


def test_a2_identical_queries_no_semantic_diff_unknowns_and_no_network(tmp_path):
    index, knowledge = synthetic(tmp_path)
    output, json_output = tmp_path / "same.html", tmp_path / "same.json"
    query = "prism на 37 пользователей на Linux продление 🧿 <script>☃</script>"
    # Abort any attempt to bind a server or access the network in the real process.
    injection = '''import sys
def audit(event, args):
    if event in {"socket.bind", "socket.connect", "socket.getaddrinfo"}:
        raise AssertionError("Unexpected network/server")
sys.addaudithook(audit)
from search.compare_queries import main
raise SystemExit(main())
'''
    result = cli(index, query, query, output, "--knowledge-dir", knowledge,
                 "--json-output", json_output, injection=injection)
    assert result.returncode == 0, result.stderr
    report = json.loads(json_output.read_text())
    assert report["left"] == report["right"]
    assert report["differences"] == []
    assert report["left"]["query"] == query
    constraints = report["left"]["understanding"]["constraints"]
    assert constraints["users"] == 37
    assert constraints["os"] == ["Linux"]
    assert constraints["license_type"] == "renewal"
    card = report["left"]["results"][0]
    assert set(card["constraint_status"].values()) == {"unknown"}
    assert card["price"] is None
    assert card["variants"][0]["available"] is False
    assert card["sources"][0]["date"] == "2026-10-17"
    page = html.fromstring(output.read_text())
    assert query in page.text_content()
    assert 'Prism Archive <img src=x onerror="evil()">' in page.text_content()
    assert not page.xpath("//script|//img|//iframe|//svg|//*[@onerror or @onclick or @onload]")
    assert not page.xpath('//*[@data-changed="true"]')
    assert "No raw JSON differences" in page.text_content()
    assert "completeness is not verified" in page.text_content()


@pytest.mark.parametrize("url,clickable", [
    ("javascript:alert(1)", False), ("data:text/html,<svg onload=x>", False),
    ("file:///tmp/x", False), ("//example.test/x", False),
    ("https://example.test/\nonload=x", False), ("https://[invalid", False),
    ('https://example.test/?x="onclick=evil()&y=☃', True),
])
def test_a2_hostile_urls_preserved_but_only_safe_http_clickable(tmp_path, url, clickable):
    index, knowledge = synthetic(tmp_path, url)
    output = tmp_path / "urls.html"
    result = cli(index, "prism", "prism", output, "--knowledge-dir", knowledge)
    assert result.returncode == 0, result.stderr
    page = html.fromstring(output.read_text())
    article = page.xpath('//tr[@data-card="0"]/td[1]/article')[0]
    assert url in article.text_content()
    assert (url in article.xpath(".//a/@href")) == clickable
    assert not page.xpath("//script|//svg|//*[@onclick or @onload]")


@pytest.mark.parametrize("kind", [
    "direct", "symlink", "hardlink", "knowledge", "missing-knowledge",
])
@pytest.mark.parametrize("json_alias", [False, True])
def test_a2_output_aliases_reject_without_writing_sources(tmp_path, kind, json_alias):
    index, knowledge = synthetic(tmp_path)
    source = (knowledge / "aliases.yaml" if kind == "knowledge" else index / "products.json")
    alias = source
    if kind in {"symlink", "hardlink"}:
        alias = tmp_path / "alias"
        alias.symlink_to(source) if kind == "symlink" else os.link(source, alias)
    if kind == "missing-knowledge":
        alias = knowledge / "intents.yaml"
    before = source.read_bytes()
    safe = tmp_path / "keep.html"
    safe.write_text("keep")
    result = cli(index, "prism", "prism", safe if json_alias else alias,
                 "--knowledge-dir", knowledge, *(["--json-output", alias] if json_alias else []))
    assert result.returncode == 1
    assert "overwrite source inputs" in result.stderr
    assert source.read_bytes() == before
    assert safe.read_text() == "keep"
    if kind == "missing-knowledge":
        assert not alias.exists()


def test_a2_same_output_alias_and_failed_destination_preserve_existing_output(tmp_path):
    index, knowledge = synthetic(tmp_path)
    output = tmp_path / "keep.html"
    output.write_text("keep")
    alias = tmp_path / "hardlink"
    os.link(output, alias)
    result = cli(index, "prism", "prism", output, "--knowledge-dir", knowledge,
                 "--json-output", alias)
    assert result.returncode == 1 and "must be distinct" in result.stderr
    assert output.read_text() == alias.read_text() == "keep"
    result = cli(index, "prism", "prism", output, "--knowledge-dir", knowledge,
                 "--json-output", tmp_path / "missing" / "file.json")
    assert result.returncode == 1
    assert output.read_text() == "keep"
    assert not list(tmp_path.glob("tmp*"))


@pytest.mark.parametrize("target", [
    "products.json", "metadata.json", "aliases.yaml", "intents.yaml",
])
def test_a2_actual_cli_rejects_source_change_during_search(tmp_path, target):
    index, knowledge = synthetic(tmp_path)
    source = (knowledge if target.endswith("yaml") else index) / target
    output = tmp_path / "keep.html"
    output.write_text("keep")
    original = (index / "products.json").read_bytes()
    injection = f'''from pathlib import Path
import search.compare_queries as module
real_search = module.search
def change(*args, **kwargs):
    response = real_search(*args, **kwargs)
    path = Path({str(source)!r})
    path.write_bytes((path.read_bytes() if path.exists() else b'') + b' ')
    return response
module.search = change
raise SystemExit(module.main())
'''
    result = cli(index, "prism", "prism", output, "--knowledge-dir", knowledge,
                 injection=injection)
    assert result.returncode == 1 and "inputs changed" in result.stderr
    assert output.read_text() == "keep"
    expected = original + (b" " if target == "products.json" else b"")
    assert (index / "products.json").read_bytes() == expected


def test_a2_diff_uses_raw_types_missing_and_escaped_json_paths():
    assert _differences({"a/b": None, "x": True}, {"a/b": 0, "x": 1, "~": None}) == [
        "/a~1b", "/x", "/~0"]
    assert _differences({"a": [1]}, {"a": [1, 2]}) == ["/a/1"]
    assert _differences({"a": 1, "b": 2}, {"b": 2, "a": 1}) == []


def test_a2_actual_cli_rejects_generation_pointer_swap(tmp_path, genuine_index):
    public = tmp_path / "public"
    public.mkdir()
    first, second = tmp_path / "first", tmp_path / "second"
    for generation in (first, second):
        generation.mkdir()
        for name in ("products.json", "metadata.json", "search.sqlite3"):
            (generation / name).write_bytes((genuine_index / name).read_bytes())
    (public / ".current").symlink_to(first, target_is_directory=True)
    for name in ("products.json", "metadata.json", "search.sqlite3"):
        (public / name).symlink_to(".current/" + name)
    original = {p: digest(p) for folder in (first, second) for p in folder.iterdir()}
    output = tmp_path / "keep.html"
    output.write_text("keep")
    injection = f'''from pathlib import Path
import search.compare_queries as module
real_search = module.search
def change(*args, **kwargs):
    response = real_search(*args, **kwargs)
    pointer = Path({str(public / '.current')!r})
    pointer.unlink()
    pointer.symlink_to({str(second)!r}, target_is_directory=True)
    return response
module.search = change
raise SystemExit(module.main())
'''
    result = cli(public, "КриптоПро CSP 5.0", "AnyDesk", output, injection=injection)
    assert result.returncode == 1 and "inputs changed" in result.stderr
    assert output.read_text() == "keep"
    assert all(digest(path) == value for path, value in original.items())


def test_a2_source_change_after_render_rejected_before_publishing(tmp_path):
    index, knowledge = synthetic(tmp_path)
    output = tmp_path / "keep.html"
    output.write_text("keep")
    injection = f'''from pathlib import Path
import search.compare_queries as module
render = module.render_html
def change(report):
    page = render(report)
    Path({str(knowledge / 'intents.yaml')!r}).write_text('external change')
    return page
module.render_html = change
raise SystemExit(module.main())
'''
    result = cli(index, "prism", "prism", output, "--knowledge-dir", knowledge,
                 injection=injection)
    assert result.returncode == 1 and "inputs changed" in result.stderr
    assert output.read_text() == "keep"
    assert not list(tmp_path.glob("tmp*"))


def test_a2_hostile_source_url_and_date_preserved_without_active_content(tmp_path):
    index, knowledge = synthetic(tmp_path)
    source = knowledge / "aliases.yaml"
    document = yaml.safe_load(source.read_text())
    hostile = 'javascript:alert("☃<svg onload=evil()>")'
    document["entries"][0]["source_url"] = hostile
    source.write_text(yaml.safe_dump(document))
    original = source.read_bytes()
    output, json_output = tmp_path / "sources.html", tmp_path / "sources.json"
    result = cli(index, "prism", "prism", output, "--knowledge-dir", knowledge,
                 "--json-output", json_output)
    assert result.returncode == 0, result.stderr
    report = json.loads(json_output.read_text())
    evidence = report["left"]["understanding"]["sources"][0]
    assert evidence["source"] == hostile
    assert evidence["date"] == "2026-10-17"
    page = html.fromstring(output.read_text())
    assert hostile in page.text_content()
    assert hostile not in page.xpath("//a/@href")
    assert not page.xpath("//script|//svg|//*[@onload]")
    assert source.read_bytes() == original


def test_a2_live_sqlite_journal_rejects_without_touching_source(tmp_path):
    index, knowledge = synthetic(tmp_path)
    journal = index / "search.sqlite3-wal"
    journal.write_bytes(b"synthetic live journal sentinel")
    original = journal.read_bytes()
    output = tmp_path / "keep.html"
    output.write_text("keep")
    result = cli(index, "prism", "prism", output, "--knowledge-dir", knowledge)
    assert result.returncode == 1 and "live SQLite journal" in result.stderr
    assert output.read_text() == "keep"
    assert journal.read_bytes() == original
