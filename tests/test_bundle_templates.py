"""Offline integrity gate for the actual bundle data; no synthetic catalogue rows."""

from copy import deepcopy
from datetime import date
from pathlib import Path
from urllib.parse import urlparse
from xml.etree import ElementTree

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
IDS = {"workplace", "signing", "remote_access", "backup_storage", "vulnerability_protection"}


def load_templates():
    return yaml.safe_load((ROOT / "knowledge/bundle_templates.yaml").read_text())


@pytest.fixture(scope="module")
def catalogue():
    tree = ElementTree.parse(ROOT / "tests/fixtures/feed_sample.xml")
    groups = {}
    for offer in tree.findall(".//offer"):
        if offer.get("group_id"):
            groups.setdefault(f"group:{offer.get('group_id')}", set()).add(
                offer.findtext("categoryId")
            )
    return groups


def validate(data, catalogue):
    """Reject claims outside the inherited evidence, including in copied data."""
    assert type(data["schema_version"]) is int and data["schema_version"] == 1
    templates = data["templates"]
    assert len(templates) == 5 and {t["id"] for t in templates} == IDS
    relations = yaml.safe_load((ROOT / "knowledge/relations.yaml").read_text())
    sources = {r["source_url"]: r["verified_on"] for r in relations["entries"]}
    sources.update({
        url: r["verified_on"] for r in relations["entries"]
        for url in r.get("supporting_source_urls", [])
    })
    aliases = yaml.safe_load((ROOT / "knowledge/aliases.yaml").read_text())
    sources.update({r["source_url"]: r["verified_on"] for r in aliases["entries"]})
    for template in templates:
        for field in ("title", "applicability_limits"):
            assert isinstance(template[field], str) and template[field].strip(), field
        triggers = template["trigger_categories"]
        assert isinstance(triggers, list) and triggers
        assert all(isinstance(t, str) and t.strip() for t in triggers)
        assert len(triggers) == len(set(triggers))
        roles = template["roles"]
        assert isinstance(roles, list) and roles
        assert len({r["role"] for r in roles}) == len(roles)
        for role in roles:
            for field in ("role", "why_together", "source", "date", "caveat"):
                assert isinstance(role.get(field), str) and role[field].strip(), field
            keys = role["product_keys"]
            assert isinstance(keys, list) and keys
            assert all(isinstance(k, str) and k in catalogue for k in keys), "catalogue key"
            assert len(keys) == len(set(keys))
            url = urlparse(role["source"])
            assert url.scheme == "https" and url.hostname, "source"
            assert date.fromisoformat(role["date"]) <= date.today(), "date"
            assert sources.get(role["source"]) == role["date"], "inherited source/date"
            # None of the inherited sources certifies the selected SKU configuration.
            # Adding verified requires new scoped evidence and an integrity rule update.
            assert role["compatibility"] == "check_required", "unsupported compatibility"


def test_a1_five_sourced_templates_and_real_keys(catalogue):
    validate(load_templates(), catalogue)


def test_a1_astra_workplace_roles_and_fixture_categories(catalogue):
    workplace = next(t for t in load_templates()["templates"] if t["id"] == "workplace")
    assert len(workplace["roles"]) >= 3
    assert {"основа", "СЗИ", "офис", "резервное копирование", "удалённый доступ"} <= {
        r["role"] for r in workplace["roles"]
    }
    categories = {
        category for role in workplace["roles"] for key in role["product_keys"]
        for category in catalogue[key]
    }
    assert None not in categories and len(categories) >= 2


@pytest.mark.parametrize(
    ("field", "value", "error"),
    [
        ("product_keys", ["group:999999999"], "catalogue key"),
        ("source", None, "source"),
        ("date", None, "date"),
        ("source", "https://example.org/invented", "inherited source/date"),
        ("date", "2099-01-01", "date"),
        ("compatibility", "verified", "unsupported compatibility"),
        ("compatibility", "probably", "unsupported compatibility"),
        ("why_together", "", "why_together"),
    ],
)
def test_a2_corrupted_role_rejected(catalogue, field, value, error):
    data = deepcopy(load_templates())
    data["templates"][0]["roles"][0][field] = value
    with pytest.raises(AssertionError, match=error):
        validate(data, catalogue)


@pytest.mark.parametrize("field", ["source", "date"])
def test_a2_missing_evidence_field_rejected(catalogue, field):
    data = deepcopy(load_templates())
    del data["templates"][0]["roles"][0][field]
    with pytest.raises(AssertionError, match=field):
        validate(data, catalogue)


def test_novel_astra_remote_support_does_not_invent_antivirus():
    """Data-side guard; runtime platform/vendor filtering is owned by T-1455."""
    templates = {t["id"]: t for t in load_templates()["templates"]}
    astra = templates["workplace"]
    assert "group:3761" not in {k for r in astra["roles"] for k in r["product_keys"]}
    remote = templates["remote_access"]
    assert "не для Astra" in remote["applicability_limits"]
    protection = next(r for r in remote["roles"] if r["role"] == "защита")
    assert "для Astra пропустите" in protection["caveat"]
    assert "group:3761" in protection["product_keys"]
    assert "group:360667" in {
        k for r in remote["roles"] if r["role"] == "удалённый доступ"
        for k in r["product_keys"]
    }
