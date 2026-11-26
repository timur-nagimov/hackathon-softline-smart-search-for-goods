"""Synthetic importer fixtures: never commercial observations or live network tests."""

import copy
import hashlib
import importlib.util
import json
import subprocess
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    "commercial", ROOT / "scripts/refresh_commercial_evidence.py"
)
commercial = importlib.util.module_from_spec(spec)
spec.loader.exec_module(commercial)
NOW = datetime(2026, 11, 26, 12, tzinfo=UTC)


@pytest.fixture
def evidence(tmp_path):
    raw = b"Synthetic public offer; not a real commercial observation"
    robots = b"User-agent: *\nAllow: /\n"
    (tmp_path / "page.html").write_bytes(raw)
    (tmp_path / "robots.txt").write_bytes(robots)

    def source(host, path):
        return {
            "source_url": f"https://{host}/{path}",
            "checked_at": NOW.isoformat(),
            "authorized": True,
            "status": "ok",
            "saved_by": "synthetic test",
            "method": "manual_public_save",
            "raw_path": "page.html",
            "sha256": hashlib.sha256(raw).hexdigest(),
            "robots": {
                "status": "ok",
                "http_status": 200,
                "source_url": f"https://{host}/robots.txt",
                "checked_at": NOW.isoformat(),
                "raw_path": "robots.txt",
                "sha256": hashlib.sha256(robots).hexdigest(),
            },
        }

    config = dict(
        zip(commercial.CONFIG, ("12", "5", "2", "Pro", "5.0", "new", "Linux"), strict=True)
    )
    own = {
        "article": "SYNTHETIC-1",
        "name": "Synthetic Pro",
        "price": 100,
        "currency": "RUR",
        "duration_months": 12,
        "devices": 5,
        "users": 2,
        "tax": "VAT included",
        "availability": True,
        "configuration": config,
        "conditions": {k: "public standard" for k in commercial.CONDITIONS},
        "source": source("store.softline.ru", "synthetic/sku"),
    }
    own["conditions"]["tax"] = own["tax"]
    other = copy.deepcopy(own)
    other.update(price=150, source=source("example.org", "synthetic"))
    row = {
        "kind": "prices",
        "product_key": "group:synthetic",
        "sku": "synthetic",
        "store": "Synthetic store",
        "source_url": other["source"]["source_url"],
        "checked_at": NOW.isoformat(),
        "verified_by": "synthetic test",
        "catalog_bindings": {k: k for k in commercial.CONFIG},
        "own_offer": own,
        "competitor_offer": other,
    }
    variant = {
        "sku": row["sku"],
        "name": own["name"],
        "url": own["source"]["source_url"],
        "vendor_code": own["article"],
        "price": 100,
        "currency": "RUR",
        "available": True,
        "params": [{"name": k, "value": v, "unit": None} for k, v in config.items()],
    }
    return row, [{"product_key": row["product_key"], "variants": [variant]}]


def run_refresh(tmp_path, rows, products):
    return commercial.refresh(
        rows, products, tmp_path, tmp_path / "out", tmp_path / "report.json", NOW
    )


def test_complete_comparison_and_cached_provenance(evidence, tmp_path):
    row, products = evidence
    result = run_refresh(tmp_path, [row], products)
    assert result["accepted"] == {"prices": 1, "promos": 0}
    assert json.loads((tmp_path / "out/prices.json").read_text()) == [row]
    assert not result["rejected"]


@pytest.mark.parametrize(
    "change,reason",
    [
        (
            lambda r: r.update(checked_at=(NOW - timedelta(hours=24, seconds=1)).isoformat()),
            "24 hours",
        ),
        (lambda r: r.update(checked_at=(NOW + timedelta(seconds=1)).isoformat()), "future"),
        (lambda r: r["own_offer"]["source"].update(checked_at="2026-11-26T12:00:00"), "timezone"),
        (lambda r: r["competitor_offer"]["conditions"].update(tax="VAT excluded"), "mismatch"),
        (lambda r: r["competitor_offer"].update(devices=10), "mismatch"),
        (lambda r: r["competitor_offer"].update(article="WRONG"), "mismatch"),
        (lambda r: r["competitor_offer"].update(users=None), "mismatch"),
        (lambda r: r["own_offer"]["conditions"].pop("delivery"), "delivery"),
        (lambda r: r["competitor_offer"]["source"].update(status="captcha"), "denied"),
        (lambda r: r["competitor_offer"]["source"].update(authorized=False), "denied"),
        (lambda r: r["own_offer"]["source"].update(sha256="bad"), "hash mismatch"),
        (lambda r: r["own_offer"]["configuration"].update(version="4.0"), "parameter mismatch"),
        (lambda r: r["own_offer"].update(price=0), "price mismatch"),
        (lambda r: r["competitor_offer"].update(price=float("nan")), "saving"),
        (lambda r: r["competitor_offer"].update(price=90), "saving"),
        (lambda r: r.update(sku="absent"), "identity missing"),
    ],
)
def test_rejected_records_leave_empty_arrays(evidence, tmp_path, change, reason):
    row, products = evidence
    change(row)
    result = run_refresh(tmp_path, [row], products)
    assert result["accepted"] == {"prices": 0, "promos": 0}
    assert reason in result["rejected"][0]["reason"]
    assert result["gap"]
    assert json.loads((tmp_path / "out/prices.json").read_text()) == []


def test_robots_denial_is_enforced_offline(evidence, tmp_path):
    row, products = evidence
    raw = b"User-agent: *\nDisallow: /\n"
    (tmp_path / "robots.txt").write_bytes(raw)
    for offer in (row["own_offer"], row["competitor_offer"]):
        offer["source"]["robots"]["sha256"] = hashlib.sha256(raw).hexdigest()
    result = run_refresh(tmp_path, [row], products)
    assert "denied by robots" in result["rejected"][0]["reason"]


def test_robots_challenge_is_not_a_policy(evidence, tmp_path):
    row, products = evidence
    row["own_offer"]["source"]["robots"]["http_status"] = 429
    assert "robots unavailable" in run_refresh(tmp_path, [row], products)["rejected"][0]["reason"]
    row["own_offer"]["source"]["robots"]["http_status"] = 200
    raw = b"<html>Captcha required</html>"
    (tmp_path / "robots.txt").write_bytes(raw)
    row["own_offer"]["source"]["robots"]["sha256"] = hashlib.sha256(raw).hexdigest()
    assert "unrecognized robots" in run_refresh(tmp_path, [row], products)["rejected"][0]["reason"]


@pytest.mark.parametrize("offset,accepted", [(-1, False), (1, True), (0, True)])
def test_promo_dates_and_real_sku(evidence, tmp_path, offset, accepted):
    row, products = evidence
    row.update(
        kind="promos",
        title="Synthetic promo",
        eligible_skus=[row["sku"]],
        starts_at=(NOW - timedelta(hours=1)).isoformat(),
        ends_at=(NOW + timedelta(seconds=offset)).isoformat(),
        source=row["own_offer"]["source"],
    )
    row["source_url"] = row["source"]["source_url"]
    result = run_refresh(tmp_path, [row], products)
    assert result["accepted"]["promos"] == int(accepted)
    if accepted:
        row["starts_at"] = (NOW + timedelta(seconds=1)).isoformat()
        assert run_refresh(tmp_path, [row], products)["accepted"]["promos"] == 0


def test_limit_six_and_duplicates(evidence, tmp_path):
    row, products = evidence
    rows = []
    for i in range(7):
        item = copy.deepcopy(row)
        item["product_key"] = f"group:synthetic-{i}"
        products.append({"product_key": item["product_key"], "variants": products[0]["variants"]})
        rows.append(item)
    result = run_refresh(tmp_path, rows + [rows[0]], products)
    assert result["accepted"]["prices"] == 6
    assert len(result["rejected"]) == 2
    result = run_refresh(tmp_path, [row, row], products)
    assert "duplicate" in result["rejected"][0]["reason"]


def test_real_cli_replaces_old_data_and_reports_gap(tmp_path):
    (tmp_path / "manifest.json").write_text('[{"kind":"prices"}]')
    (tmp_path / "products.json").write_text("[]")
    output = tmp_path / "out"
    output.mkdir()
    (output / "prices.json").write_text('[{"old":"untrusted"}]')
    completed = subprocess.run(
        [
            sys.executable,
            str(ROOT / "scripts/refresh_commercial_evidence.py"),
            str(tmp_path / "manifest.json"),
            "--catalog",
            str(tmp_path / "products.json"),
            "--output",
            str(output),
            "--report",
            str(tmp_path / "report.json"),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    assert json.loads(completed.stdout)["gap"]
    assert json.loads((output / "prices.json").read_text()) == []


def test_real_cli_accepts_complete_fresh_pair(evidence, tmp_path):
    row, products = evidence
    captured = datetime.now(UTC).isoformat()
    row["checked_at"] = captured
    for offer in (row["own_offer"], row["competitor_offer"]):
        offer["source"]["checked_at"] = captured
        offer["source"]["robots"]["checked_at"] = captured
    (tmp_path / "manifest.json").write_text(json.dumps([row]))
    (tmp_path / "products.json").write_text(json.dumps(products))
    completed = subprocess.run(
        [
            sys.executable,
            str(ROOT / "scripts/refresh_commercial_evidence.py"),
            str(tmp_path / "manifest.json"),
            "--catalog",
            str(tmp_path / "products.json"),
            "--output",
            str(tmp_path / "out"),
            "--report",
            str(tmp_path / "report.json"),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    assert json.loads(completed.stdout)["accepted"]["prices"] == 1
    published = json.loads((tmp_path / "out/prices.json").read_text())[0]
    commercial.validate(published, products, tmp_path, datetime.now(UTC))


@pytest.mark.parametrize("hours,accepted", [(24, True), (24.001, False), (-0.001, False)])
def test_each_snapshot_freshness_boundary(evidence, tmp_path, hours, accepted):
    row, products = evidence
    row["own_offer"]["source"]["checked_at"] = (NOW - timedelta(hours=hours)).isoformat()
    assert run_refresh(tmp_path, [row], products)["accepted"]["prices"] == int(accepted)


def test_public_footer_is_not_a_captcha_bypass(evidence, tmp_path):
    row, products = evidence
    raw = b"Public offer with SmartCaptcha footer privacy notice"
    (tmp_path / "page.html").write_bytes(raw)
    for offer in (row["own_offer"], row["competitor_offer"]):
        offer["source"]["sha256"] = hashlib.sha256(raw).hexdigest()
    assert run_refresh(tmp_path, [row], products)["accepted"]["prices"] == 1
    row["own_offer"]["source"]["status"] = "captcha"
    assert run_refresh(tmp_path, [row], products)["accepted"]["prices"] == 0
