"""Deterministic corpus independent of retrieval. --check verifies the freeze.

Default regenerates CSV, but never changes the manifest. --freeze creates the
initial manifest and refuses overwrite. Catalog evidence transcribes real rows.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
import unicodedata
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
FIELDS = (
    "query_id", "query", "expected_product_keys", "expected_category", "intent",
    "phenomenon", "split", "rationale", "answerable", "family",
)
SPLIT_ALGORITHM = "sha256('softline-eval-v1:' + family), first 8 hex as int % 4 == 0 -> test; else dev"


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def split_for(family: str) -> str:
    value = int(digest(("softline-eval-v1:" + family).encode())[:8], 16)
    return "test" if value % 4 == 0 else "dev"


def normalize(query: str) -> str:
    return " ".join(unicodedata.normalize("NFKC", query).casefold().split())


def serialize(rows: list[dict[str, str]]) -> bytes:
    out = io.StringIO(newline="")
    writer = csv.DictWriter(out, fieldnames=FIELDS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return out.getvalue().encode("utf-8")


def test_bytes(rows: list[dict[str, str]]) -> bytes:
    return serialize([row for row in rows if row["split"] == "test"])
