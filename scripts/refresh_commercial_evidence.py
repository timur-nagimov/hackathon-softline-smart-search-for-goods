"""Import reviewed public snapshots without making network requests (stdlib only)."""

import argparse
import copy
import hashlib
import json
import math
import os
from datetime import UTC, datetime, timedelta
from pathlib import Path
from urllib.parse import urlsplit
from urllib.robotparser import RobotFileParser

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ("duration_months", "devices", "users", "edition", "version", "license_type", "os")
CONDITIONS = ("tax", "delivery", "region", "customer", "membership", "quantity", "combinability")


def timestamp(value):
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError("timestamp requires timezone")
    return parsed


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def fresh(value, now):
    require(
        timedelta(0) <= now - timestamp(value) <= timedelta(hours=24),
        "observation future or older than 24 hours",
    )


def nonempty(value):
    return (
        isinstance(value, str)
        and value.strip()
        and value.strip().lower() not in {"unknown", "?", "not_applicable"}
    )


def positive(value):
    return type(value) in (int, float) and math.isfinite(value) and value > 0


def snapshot(source, base, now):
    """Verify capture provenance, authorization, robots and bytes; never fetch a URL."""
    url = urlsplit(source["source_url"])
    require(
        url.scheme == "https" and url.hostname and not url.username, "public HTTPS URL required"
    )
    require(source["authorized"] is True and source["status"] == "ok", "source denied or blocked")
    require(nonempty(source["saved_by"]), "capture reviewer required")
    require(
        source["method"] == "manual_public_save", "only authorized manual public saves supported"
    )
    fresh(source["checked_at"], now)
    raw = (base / source["raw_path"]).read_bytes()
    require(hashlib.sha256(raw).hexdigest() == source["sha256"], "snapshot hash mismatch")
    require(
        not any(
            s in raw.lower()
            for s in (b"captcha required", b"verify you are human", b"access denied")
        ),
        "blocked snapshot",
    )
    robots = source["robots"]
    require(
        robots["status"] == "ok" and robots["http_status"] == 200, "robots unavailable or denied"
    )
    require(robots["source_url"] == f"https://{url.netloc}/robots.txt", "robots origin mismatch")
    fresh(robots["checked_at"], now)
    body = (base / robots["raw_path"]).read_bytes()
    require(hashlib.sha256(body).hexdigest() == robots["sha256"], "robots hash mismatch")
    require(
        b"user-agent:" in body.lower() and b"<html" not in body.lower(),
        "unrecognized robots policy",
    )
    policy = RobotFileParser()
    policy.parse(body.decode("utf-8").splitlines())
    require(policy.can_fetch("*", source["source_url"]), "source denied by robots")


def validate(row, products, base, now):
    """Require exact SKU/article/parameter identity and identical purchase conditions."""
    require(row["kind"] in {"prices", "promos"}, "unknown kind")
    require(nonempty(row["verified_by"]), "reviewer required")
    fresh(row["checked_at"], now)
    product = next(p for p in products if p["product_key"] == row["product_key"])
    variant = next(v for v in product["variants"] if v["sku"] == row["sku"])
    own = row["own_offer"]
    snapshot(own["source"], base, now)
    require(own["source"]["source_url"] == variant["url"], "own snapshot URL differs from SKU")
    require(
        own["article"] == variant["vendor_code"] and nonempty(own["article"]),
        "catalog article missing or mismatched",
    )
    require(own["name"] == variant["name"], "catalog variant name mismatch")
    require(own["currency"] == variant["currency"], "catalog currency mismatch")
    require(own["price"] == variant["price"] and positive(own["price"]), "catalog price mismatch")
    require(own["availability"] is True and variant["available"] is True, "unavailable SKU")
    for field in CONFIG:
        value = own["configuration"][field]
        require(nonempty(value), f"missing configuration: {field}")
        if field in {"duration_months", "devices", "users"}:
            require(
                type(own[field]) is int and own[field] > 0 and str(own[field]) == value,
                f"invalid count: {field}",
            )
        binding = row["catalog_bindings"][field]
        values = [p["value"] for p in variant["params"] if p["name"] == binding]
        require(values == [value], f"catalog parameter mismatch: {field}")
    for field in CONDITIONS:
        require(nonempty(own["conditions"][field]), f"missing condition: {field}")
    require(own["tax"] == own["conditions"]["tax"], "tax differs from conditions")
    if row["kind"] == "prices":
        other = row["competitor_offer"]
        snapshot(other["source"], base, now)
        require(
            row["source_url"] == other["source"]["source_url"]
            and row["checked_at"] == other["source"]["checked_at"],
            "source metadata mismatch",
        )
        require(nonempty(row["store"]), "competitor store required")
        require(
            urlsplit(other["source"]["source_url"]).hostname
            != urlsplit(own["source"]["source_url"]).hostname,
            "same-store comparison",
        )
        for field in (
            "article",
            "name",
            "currency",
            "configuration",
            "conditions",
            "availability",
            "duration_months",
            "devices",
            "users",
            "tax",
        ):
            require(other[field] == own[field], f"comparison mismatch: {field}")
        require(
            positive(other["price"]) and other["price"] > own["price"],
            "no positive verified saving",
        )
    else:
        require(
            urlsplit(row["source"]["source_url"]).hostname == "store.softline.ru",
            "promotion must be from Softline",
        )
        snapshot(row["source"], base, now)
        require(
            row["source_url"] == row["source"]["source_url"]
            and row["checked_at"] == row["source"]["checked_at"],
            "source metadata mismatch",
        )
        require(
            timestamp(row["starts_at"]) <= now <= timestamp(row["ends_at"]),
            "promotion expired or not started",
        )
        require(
            nonempty(row["title"]) and row["eligible_skus"] == [row["sku"]],
            "specific promotion eligibility required",
        )
    return row


def refresh(rows, products, base, output, report, now=None):
    now = now or datetime.now(UTC)
    accepted = {"prices": [], "promos": []}
    rejected = []
    for number, row in enumerate(rows, 1):
        try:
            validate(row, products, base, now)
            require(sum(map(len, accepted.values())) < 6, "six-observation limit")
            require(
                not any(
                    r["product_key"] == row["product_key"] and r["sku"] == row["sku"]
                    for r in accepted[row["kind"]]
                ),
                "duplicate SKU",
            )
            published = copy.deepcopy(row)
            sources = [published["own_offer"]["source"]]
            sources.append(
                published["competitor_offer"]["source"]
                if row["kind"] == "prices"
                else published["source"]
            )
            for source in sources:
                for capture in (source, source["robots"]):
                    capture["raw_path"] = os.path.relpath(
                        (base / capture["raw_path"]).resolve(), output.resolve().parent
                    )
            accepted[row["kind"]].append(published)
        except (ValueError, KeyError, TypeError, AttributeError, StopIteration, OSError) as error:
            rejected.append({"record": number, "reason": str(error) or "catalog identity missing"})
    output.mkdir(parents=True, exist_ok=True)
    for kind, entries in accepted.items():
        (output / f"{kind}.json").write_text(
            json.dumps(entries, ensure_ascii=False, indent=2) + "\n"
        )
    result = {
        "checked_at": now.isoformat(),
        "accepted": {k: len(v) for k, v in accepted.items()},
        "rejected": rejected,
        "gap": None
        if any(accepted.values())
        else "No complete current authorized source snapshots matched to catalog variants.",
    }
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path, help="JSON array; paths relative to this file")
    parser.add_argument("--catalog", type=Path, required=True, help="current products.json")
    parser.add_argument("--output", type=Path, default=ROOT / "knowledge")
    parser.add_argument(
        "--report", type=Path, default=ROOT / "data/baseline/commercial-report.json"
    )
    args = parser.parse_args()
    result = refresh(
        json.loads(args.manifest.read_text()),
        json.loads(args.catalog.read_text()),
        args.manifest.resolve().parent,
        args.output,
        args.report,
    )
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
