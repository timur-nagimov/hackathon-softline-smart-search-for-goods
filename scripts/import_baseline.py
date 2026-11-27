"""Import saved HTML/ordered JSON offline, retaining declared acquisition provenance."""

import argparse
import json
from datetime import datetime
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from search.baseline_cache import validate_provenance

try:
    from scripts.capture_baseline import (
        CACHE,
        SITE,
        cache_path,
        digest,
        map_names,
        parse_results,
        write_json,
    )
except ModuleNotFoundError:
    from capture_baseline import (
        CACHE,
        SITE,
        cache_path,
        digest,
        map_names,
        parse_results,
        write_json,
    )


def import_saved(path, *, query, source_url, fetched_at, saved_by, root=CACHE, products=()):
    """Import a genuine manual save; this remains the default import mode."""
    provenance = {
        "http_status": None,
        "provenance": "manual_import",
        "saved_by": saved_by,
        "robots": {
            "allowed": None,
            "decision": "offline_manual_import_no_request",
            "source_url": SITE + "/robots.txt",
        },
    }
    validate_provenance(provenance)
    return _import(
        path, query=query, source_url=source_url, fetched_at=fetched_at,
        root=root, products=products, provenance=provenance,
    )


def import_authorized(
    path, *, query, source_url, fetched_at, collector, robots, authorization,
    http_status, root=CACHE, products=(),
):
    """Import an explicitly authorized original HTML capture without a request.

    Caller supplies the actual HTTP/robots metadata and the user instruction.
    These are declarations, not independently verified access permission.
    """
    if Path(path).suffix.lower() == ".json":
        raise ValueError("Authorized automation requires original HTML, not a JSON transcription")
    provenance = {
        "http_status": http_status,
        "provenance": "automated_authorized",
        "collector": collector,
        "robots": robots,
        "authorization": authorization,
    }
    validate_provenance(provenance)
    return _import(
        path, query=query, source_url=source_url, fetched_at=fetched_at,
        root=root, products=products, provenance=provenance,
    )


def _import(path, *, query, source_url, fetched_at, root, products, provenance):
    date = datetime.fromisoformat(fetched_at.replace("Z", "+00:00"))
    if date.tzinfo is None:
        raise ValueError("Timezone-aware capture date required")
    url = urlsplit(source_url)
    if (
        url.scheme != "https"
        or url.netloc != urlsplit(SITE).netloc
        or url.path != "/search/"
        or parse_qs(url.query).get("query") != [query]
    ):
        raise ValueError("Source must be the exact Softline search URL for this query")
    path = Path(path)
    body = path.read_bytes()
    if provenance["provenance"] == "automated_authorized" and provenance["http_status"] != 200:
        # A failure body can contain product links or an empty-result marker.
        # Neither is an observed ranking when the actual response was non-200.
        status, results = f"unavailable_http_{provenance['http_status']}", []
    elif path.suffix == ".json":
        data = json.loads(body)
        if not isinstance(data, list):
            raise ValueError("Saved JSON must be an ordered array of name/url objects")
        results = []
        for row in data:
            if (
                not isinstance(row, dict)
                or not isinstance(row.get("name"), str)
                or not row["name"].strip()
                or urlsplit(row.get("url", "")).netloc != urlsplit(SITE).netloc
                or urlsplit(row["url"]).scheme != "https"
            ):
                raise ValueError("Each result requires a name and absolute Softline HTTPS URL")
            results.append({"name": row["name"], "url": row["url"], "product_key": None})
        status = "ok"
    else:
        status, results = parse_results(body)
    map_names(results, products)
    target = cache_path(root, query, date.date().isoformat())
    if target.exists():
        raise FileExistsError("Preserve existing evidence; choose a separate import cache root")
    target.parent.mkdir(parents=True, exist_ok=True)
    raw_name = target.stem + ".saved" + path.suffix
    (target.parent / raw_name).write_bytes(body)
    record = {
        "query": query,
        "fetched_at": fetched_at,
        "source_url": source_url,
        "status": status,
        "results": results,
        **provenance,
        "raw_path": raw_name,
        "sha256": digest(body),
    }
    write_json(target, record)
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path)
    for name in ("query", "source-url", "fetched-at", "saved-by"):
        parser.add_argument("--" + name, required=True)
    parser.add_argument("--cache", type=Path, default=CACHE)
    parser.add_argument("--catalog", type=Path, help="products.json for unique exact-name mapping")
    args = parser.parse_args()
    record = import_saved(
        args.path,
        query=args.query,
        source_url=args.source_url,
        fetched_at=args.fetched_at,
        saved_by=args.saved_by,
        root=args.cache,
        products=json.loads(args.catalog.read_text()) if args.catalog else (),
    )
    print(json.dumps(record, ensure_ascii=False))
    return 0 if record["status"] == "ok" else 2


if __name__ == "__main__":
    raise SystemExit(main())
