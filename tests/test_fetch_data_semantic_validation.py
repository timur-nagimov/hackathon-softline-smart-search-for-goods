"""Offline refresh regressions using deliberately damaged copies of the genuine fixture."""

import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

from search.build import load_products
from search.feed import parse_feed

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests/fixtures/feed_sample.xml"


def refresh(source, destination, cwd):
    return subprocess.run(
        ["bash", str(ROOT / "scripts/fetch_data.sh"), str(destination)],
        env={**os.environ, "FEED_URL": source.as_uri()},
        cwd=cwd,
        capture_output=True,
        text=True,
        timeout=60,
    )


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def build(source, output):
    result = subprocess.run(
        [sys.executable, "-m", "search.build", str(source), "--output", str(output)],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert result.returncode == 0, result.stderr
    stats = json.loads(result.stdout)
    assert stats["source_sha256"] == digest(source)
    assert stats["variants"] == 2263
    assert load_products(output) == parse_feed(source)


def damaged_fixture(pattern, replacement):
    damaged, count = re.subn(pattern, replacement, FIXTURE.read_bytes(), count=1)
    assert count == 1 and damaged != FIXTURE.read_bytes()
    return damaged


def test_a1_negative_price_preserves_genuine_source_and_build(tmp_path):
    destination = tmp_path / "published feed.xml"
    destination.write_bytes(FIXTURE.read_bytes())
    before = digest(destination)
    source = tmp_path / "negative price.xml"
    source.write_bytes(damaged_fixture(rb"<price>[^<]*</price>", b"<price>-7</price>"))

    result = refresh(source, destination, tmp_path)

    assert result.returncode != 0
    assert "Feed validation failed" in result.stderr
    assert "Traceback" not in result.stderr
    assert "Invalid catalogue price" in result.stderr
    assert "Validated feed saved" not in result.stdout
    assert digest(destination) == before
    assert not list(tmp_path.glob("*.download.*"))
    build(destination, tmp_path / "preserved index")


@pytest.mark.parametrize("existing", [True, False], ids=["refresh", "first-download"])
@pytest.mark.parametrize(
    ("pattern", "replacement", "diagnostic"),
    [
        (rb"<price>[^<]*</price>", b"<price>NaN</price>", "Invalid catalogue price"),
        (rb"<price>[^<]*</price>", b"<price>inf</price>", "Invalid catalogue price"),
        (rb"<price>[^<]*</price>", b"<price>-Infinity</price>", "Invalid catalogue price"),
        (rb"<price>[^<]*</price>", b"<price>broken</price>", "could not convert"),
        (rb"<oldprice>[^<]*</oldprice>", b"<oldprice>-1</oldprice>", "Invalid catalogue price"),
        (rb'<offer id="[^"]*"', b"<offer", "Offer requires id, name and URL"),
        (rb"(<offer[^>]*>)<name>[^<]*</name>", rb"\1", "Offer requires id, name and URL"),
        (
            rb"(<offer[^>]*>.*?)<url>[^<]*</url>",
            rb"\1",
            "Offer requires id, name and URL",
        ),
        (rb' group_id="[^"]*"', b"", "Software offer requires group_id"),
        (rb"<categoryId>[^<]*</categoryId>", b"", "Offer requires categoryId"),
        (
            rb"<categoryId>[^<]*</categoryId>",
            b"<categoryId>nonexistent-refresh-category</categoryId>",
            "Unknown category",
        ),
        (rb"</yml_catalog>\s*$", b"</wrong-tail>", "Opening and ending tag mismatch"),
        (rb"</yml_catalog>\s*$", b"", "Premature end of data"),
    ],
    ids=[
        "nan", "infinity", "negative-infinity", "nonnumeric", "negative-oldprice",
        "missing-id", "missing-name", "missing-url", "missing-group", "missing-category",
        "unknown-category", "mismatched-tail", "truncated-tail",
    ],
)
def test_a2_invalid_fixture_never_publishes(tmp_path, existing, pattern, replacement, diagnostic):
    destination = tmp_path / "feed.xml"
    if existing:
        destination.write_bytes(FIXTURE.read_bytes())
        before = digest(destination)
    source = tmp_path / "damaged.xml"
    source.write_bytes(damaged_fixture(pattern, replacement))

    result = refresh(source, destination, tmp_path)

    assert result.returncode != 0
    assert "Feed validation failed" in result.stderr
    assert "Traceback" not in result.stderr
    assert diagnostic in result.stderr
    assert "Validated feed saved" not in result.stdout
    if existing:
        assert digest(destination) == before
    else:
        assert not destination.exists()
    assert not list(tmp_path.glob("*.download.*"))


def test_a2_valid_genuine_refresh_parses_and_builds(tmp_path):
    destination = tmp_path / "nested directory" / "feed.xml"
    destination.parent.mkdir()
    # Trailing XML whitespace makes a distinct, still genuine valid prior destination.
    destination.write_bytes(FIXTURE.read_bytes() + b"\n\n")
    before = digest(destination)

    result = refresh(FIXTURE, destination, tmp_path)

    assert result.returncode == 0, result.stderr
    assert "2263 SKUs" in result.stdout
    assert "Validated feed saved" in result.stdout
    assert digest(destination) == digest(FIXTURE) != before
    assert not list(destination.parent.glob("*.download.*"))
    assert parse_feed(destination) == parse_feed(FIXTURE)
    build(destination, tmp_path / "new index")


@pytest.mark.parametrize("existing", [True, False])
def test_a2_download_failure_cleans_temp_without_publication(tmp_path, existing):
    destination = tmp_path / "feed.xml"
    if existing:
        destination.write_bytes(FIXTURE.read_bytes())
        before = digest(destination)

    result = refresh(tmp_path / "missing source.xml", destination, tmp_path)

    assert result.returncode != 0
    if existing:
        assert digest(destination) == before
    else:
        assert not destination.exists()
    assert not list(tmp_path.glob("*.download.*"))


def test_a2_validation_cli_missing_input_has_clear_diagnostic(tmp_path):
    source = tmp_path / "missing.xml"
    result = subprocess.run(
        [sys.executable, "-m", "search.validate_feed", str(source)],
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert result.returncode == 1
    assert "Feed validation failed" in result.stderr
    assert str(source) in result.stderr
    assert "Traceback" not in result.stderr
    assert result.stdout == ""
    assert list(tmp_path.iterdir()) == []
