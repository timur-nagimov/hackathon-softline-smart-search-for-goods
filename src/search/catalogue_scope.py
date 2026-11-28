"""Conservative population labels for an application's pinned catalogue snapshot."""

import hashlib
import json
import re
from collections import Counter
from datetime import date
from pathlib import Path

from search import project_path
from search.feed import parse_feed
from search.models import Product

SAMPLE_LABEL = "Репрезентативная выборка фида (не полный каталог)"
UNKNOWN_LABEL = "Снимок каталога: охват источника не подтверждён"


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate metadata key")
        result[key] = value
    return result


def _read_object(path: Path) -> dict:
    value = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=_unique_object)
    if not isinstance(value, dict):
        raise ValueError("Expected metadata object")
    return value


def _fixture_evidence() -> tuple[Path, dict]:
    fixture = project_path("tests/fixtures/feed_sample.xml")
    provenance = _read_object(fixture.with_name("feed_provenance.json"))
    with fixture.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    if (
        digest != provenance.get("fixture_sha256")
        or fixture.stat().st_size != provenance.get("fixture_bytes")
    ):
        raise ValueError("Fixture does not match expected provenance")
    return fixture, provenance


def _full_feed_label(metadata: dict) -> str | None:
    """Match the pinned build to the frozen report, without reopening its source."""
    try:
        quality = _read_object(project_path("reports/metrics.json"))["quality"]
        feed = quality["artifacts"]["data/t1155/full/feed.xml"]
        catalogue = quality["catalogue"]
        if (
            metadata["source_sha256"] != feed["sha256"]
            or metadata["source_bytes"] != feed["bytes"]
            or type(feed["bytes"]) is not int
            or catalogue["scope"] != "frozen full feed"
            or catalogue["source_sha256"] != feed["sha256"]
            or type(catalogue["products"]) is not int
            or metadata["products"] != catalogue["products"]
        ):
            return None
        observed = date.fromisoformat(metadata["catalog_date"][:10]).strftime("%d.%m.%Y")
        count = f'{metadata["products"]:,}'.replace(",", " ")
        return f"Полный каталог Softline: {count} товаров, снимок от {observed}"
    except (OSError, UnicodeError, ValueError, KeyError, TypeError):
        return None


def catalogue_scope(
    products: list[Product], *, product_file: Path | None = None, fallback: bool = False
) -> dict:
    """Read only a resolved product file's sibling metadata, never a public pointer.

    Unknown source hashes are reported as build metadata, not verified population
    evidence. Injected products cannot acquire source evidence from an index path.
    The original build source path need not survive publication.
    """
    result = {
        "source_population": "unknown",
        "source_sha256": None,
        "source_scope_evidence": "unavailable",
        "label": UNKNOWN_LABEL,
    }
    if product_file is None and not fallback:
        return result
    try:
        if fallback:
            fixture, provenance = _fixture_evidence()
            metadata = {
                "source_sha256": provenance["fixture_sha256"],
                "source_bytes": provenance["fixture_bytes"],
            }
        else:
            # product_file was pinned before load_products. A symlink to another
            # generation's metadata must not mix evidence with this snapshot.
            metadata_file = product_file.parent / "metadata.json"
            if metadata_file.resolve(strict=True).parent != product_file.parent:
                raise ValueError("Metadata outside pinned generation")
            metadata = _read_object(metadata_file)
            digest = metadata.get("source_sha256")
            if (
                not isinstance(digest, str)
                or re.fullmatch(r"[0-9a-f]{64}", digest) is None
                or not isinstance(metadata.get("source"), str)
                or not metadata["source"].strip()
                or type(metadata.get("source_bytes")) is not int
                or metadata["source_bytes"] <= 0
                or type(metadata.get("products")) is not int
                or metadata["products"] != len(products)
                or type(metadata.get("variants")) is not int
                or metadata["variants"] != sum(len(p.variants) for p in products)
                or metadata.get("products_by_type")
                != dict(Counter(p.product_type for p in products))
                or metadata.get("catalog_date") != products[0].raw_fields.get("catalog_date")
            ):
                raise ValueError("Inconsistent build metadata")
            result.update(source_sha256=digest, source_scope_evidence="unverified_build_metadata")
            full_label = _full_feed_label(metadata)
            if full_label:
                result.update(
                    source_population="full_catalogue",
                    source_scope_evidence="verified_frozen_feed",
                    label=full_label,
                )
                return result
            fixture, provenance = _fixture_evidence()
        if metadata["source_sha256"] != provenance["fixture_sha256"]:
            return result
        if (
            metadata["source_bytes"] != provenance["fixture_bytes"]
            or products != parse_feed(fixture)
        ):
            raise ValueError("Sample identity does not match loaded catalogue")
        result.update(
            source_population="representative_sample",
            source_sha256=provenance["fixture_sha256"],
            source_scope_evidence="verified_fixture",
            label=SAMPLE_LABEL,
        )
    except (OSError, UnicodeError, ValueError, RuntimeError, KeyError, IndexError):
        # Missing original assets also prevent verification of a claimed sample.
        result.update(source_population="unknown", label=UNKNOWN_LABEL)
        result.update(source_sha256=None, source_scope_evidence="unavailable")
    return result
