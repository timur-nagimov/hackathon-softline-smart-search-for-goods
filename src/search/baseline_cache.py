"""Offline validation shared by HTTP and capture replay of dated evidence."""

import hashlib
import re
from datetime import datetime
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

SITE = "https://store.softline.ru"
AUTHORIZED_SCOPE = SITE + "/search/"
PUBLIC_CACHE_ERROR_REASON = "Недостоверный снимок"


def digest(value):
    return hashlib.sha256(value).hexdigest()


def validate_provenance(record):
    """Validate the declared acquisition mode without rewriting robots decisions."""
    if record.get("http_status") is not None and record["http_status"] != 200 and (
        record.get("status") == "ok" or record.get("results")
    ):
        raise ValueError("Non-200 cached evidence cannot contain an available ranking")
    provenance = record.get("provenance")
    if provenance == "manual_import":
        saved_by = record.get("saved_by")
        if not isinstance(saved_by, str) or not saved_by.strip():
            raise ValueError("Manual cached evidence requires saved_by")
    elif provenance == "automated":
        robots = record.get("robots")
        if (
            record.get("http_status") != 200
            or not isinstance(robots, dict)
            or robots.get("allowed") is not True
        ):
            raise ValueError("Automated evidence requires HTTP 200 and robots permission")
    elif provenance == "automated_authorized":
        robots = record.get("robots")
        collector = record.get("collector")
        authorization = record.get("authorization")
        if (
            type(record.get("http_status")) is not int
            or not 100 <= record["http_status"] <= 599
            or not isinstance(robots, dict)
            or type(robots.get("allowed")) is not bool
            or not isinstance(collector, str)
            or not collector.strip()
        ):
            raise ValueError(
                "Authorized automation requires a valid HTTP status, collector and robots decision"
            )
        # Imports validate acquisition metadata before the parser assigns a status.
        if record["http_status"] != 200 and "status" in record and (
            record["status"] != f"unavailable_http_{record['http_status']}"
        ):
            raise ValueError("Authorized cached status must match its non-200 HTTP status")
        if (
            not isinstance(authorization, dict)
            or authorization.get("kind") != "user_instruction"
            or authorization.get("scope") != AUTHORIZED_SCOPE
            or any(
                not isinstance(authorization.get(field), str) or not authorization[field].strip()
                for field in ("reference", "authorized_by")
            )
        ):
            raise ValueError("Authorized automation requires a scoped user instruction")
    else:
        raise ValueError("Cached observation requires a supported provenance mode")


def validate_cached_result(row, index):
    """Require the observed name/URL and an explicit nullable mapping identity."""
    label = f"Cached result {index}"
    if not isinstance(row.get("name"), str) or not row["name"].strip():
        raise ValueError(f"{label} requires a nonempty name string")
    source = row.get("url")
    if not isinstance(source, str) or not source.strip():
        raise ValueError(f"{label} requires an absolute Softline HTTPS URL string")
    try:
        url = urlsplit(source)
    except ValueError as error:
        raise ValueError(f"{label} has an invalid URL") from error
    if url.scheme != "https" or url.netloc != urlsplit(SITE).netloc:
        raise ValueError(f"{label} requires an absolute Softline HTTPS URL")
    # Unknown catalogue matches are valid observations, represented explicitly as null.
    if "product_key" not in row or (
        row["product_key"] is not None
        and (not isinstance(row["product_key"], str) or not row["product_key"].strip())
    ):
        raise ValueError(f"{label} requires product_key to be null or a nonempty string")


def validate_cached_record(record, *, query, day, folder):
    """Check identity and the dated original before replaying stored evidence."""
    if not isinstance(record, dict):
        raise ValueError("Cached record must be a JSON object")
    if record.get("query") != query:
        raise ValueError("Cached query does not match the requested query")
    source = record.get("source_url")
    if not isinstance(source, str):
        raise ValueError("Cached source_url must be the Softline search URL")
    url = urlsplit(source)
    if (
        url.scheme != "https"
        or url.netloc != urlsplit(SITE).netloc
        or url.path != "/search/"
        or parse_qs(url.query).get("query") != [query]
    ):
        raise ValueError("Cached source_url does not match this Softline search query")
    fetched_at = record.get("fetched_at")
    if not isinstance(fetched_at, str):
        raise ValueError("Cached fetched_at must be a timezone-aware capture date")
    date = datetime.fromisoformat(fetched_at.replace("Z", "+00:00"))
    if date.tzinfo is None or date.date().isoformat() != day:
        raise ValueError("Cached fetched_at must match the cache day and include a timezone")
    status, results = record.get("status"), record.get("results")
    if not isinstance(status, str) or not (status == "ok" or status.startswith("unavailable_")):
        raise ValueError("Cached status must be ok or explicitly unavailable")
    if not isinstance(results, list) or any(not isinstance(row, dict) for row in results):
        raise ValueError("Cached results must be an ordered array of result objects")
    if status != "ok" and results:
        raise ValueError("Unavailable cached evidence cannot contain observed results")
    for index, row in enumerate(results):
        validate_cached_result(row, index)
    authorized = record.get("provenance") == "automated_authorized"
    if status == "ok" or authorized:
        validate_provenance(record)
    # Denials and persisted stops need no search original: no observation was made.
    if status != "ok" and not authorized and "raw_path" not in record and "sha256" not in record:
        return
    raw_name, expected_hash = record.get("raw_path"), record.get("sha256")
    if not isinstance(raw_name, str) or not raw_name:
        raise ValueError("Cached observation requires a raw_path")
    relative = Path(raw_name)
    raw_path = folder / relative
    if (
        relative.is_absolute()
        or ".." in relative.parts
        or not raw_path.resolve().is_relative_to(folder.resolve())
    ):
        raise ValueError("Cached raw_path must stay within its dated cache folder")
    if not raw_path.is_file():
        raise ValueError("Cached raw original is missing or is not a regular file")
    if not isinstance(expected_hash, str) or not re.fullmatch(r"[0-9a-fA-F]{64}", expected_hash):
        raise ValueError("Cached raw original requires a SHA-256 hash")
    if digest(raw_path.read_bytes()) != expected_hash.lower():
        raise ValueError("Cached raw original SHA-256 mismatch")
