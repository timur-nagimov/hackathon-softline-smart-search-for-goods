"""Regression: inspector HTML wraps long tokens on narrow screens; other formats untouched."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

from search.build import build_index

FIXTURE = Path(__file__).parent / "fixtures/feed_sample.xml"


def cli(index, *args):
    return subprocess.run(
        [sys.executable, "-m", "search.inspect_product", "--index", str(index),
         "--product-key", "group:22268", *map(str, args)],
        capture_output=True, text=True, check=False,
    )


@pytest.fixture(scope="module")
def index(tmp_path_factory):
    path = tmp_path_factory.mktemp("wrap") / "index"
    build_index(FIXTURE, path)
    return path


def test_html_has_viewport_and_wrapping_css(index, tmp_path):
    out = tmp_path / "out.html"
    result = cli(index, "--format", "html", "--limit", 6, "--output", out)
    assert result.returncode == 0, result.stderr
    page = out.read_text(encoding="utf-8")
    assert '<meta name="viewport" content="width=device-width, initial-scale=1">' in page
    assert "overflow-wrap:anywhere" in page
    assert "table{max-width:100%}" in page
    for selector in ("p", "li", "a", "td"):
        assert selector in page.split("{overflow-wrap:anywhere")[0].rsplit("}", 1)[-1].split(",")
    sha = json.loads(cli(index).stdout)["source"]["products_sha256"]
    assert f"products.json SHA-256: {sha}</p>" in page


def test_json_output_unchanged_by_html_flags(index):
    assert cli(index).stdout == cli(index, "--format", "json").stdout
    assert json.loads(cli(index).stdout)["variant_count"] == 42
