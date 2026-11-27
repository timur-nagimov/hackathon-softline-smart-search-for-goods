"""Offline data-contract checks; runtime interpretation is the consumer's responsibility."""

import re
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
KNOWLEDGE = ROOT / "knowledge"
REQUIRED = {
    "id",
    "type",
    "source",
    "target",
    "direction",
    "source_url",
    "verified_on",
    "verified_by",
    "evidence_status",
    "scope",
    "note",
}
STATUSES = {
    "official_observed",
    "secondary_observed",
    "catalog_documented",
    "brief_supplied",
    "proposed",
}

B2B_INTENT_IDS = {
    "b2b-firewall-ru", "b2b-firewall-en", "b2b-ngfw", "b2b-utm", "b2b-vpn",
    "b2b-antispam", "b2b-dlp", "b2b-backup", "b2b-vulnerability-search",
    "b2b-vulnerability-scanner-ru", "b2b-vulnerability-scanner-en",
}

ANTIVIRUS_ALIAS_IDS = {
    "drweb-brand", "drweb-merged", "drweb-cyrillic", "drweb-russian-name",
    "kaspersky-russian-name", "kaspersky-genitive",
}


def read_rows(name):
    document = yaml.safe_load((KNOWLEDGE / name).read_text(encoding="utf-8"))
    assert set(document) == {"schema_version", "entries"}
    assert type(document["schema_version"]) is int
    assert document["schema_version"] == 1
    assert isinstance(document["entries"], list) and document["entries"]
    return document["entries"]


ALIASES = read_rows("aliases.yaml")
INTENTS = read_rows("intents.yaml")


def normalized(expression):
    """Reference normalization for comparing data expressions, not production code."""
    return " ".join(re.findall(r"\w+", expression.casefold().replace("ё", "е")))


def by_source(expression, rows=ALIASES):
    matches = [r for r in rows if normalized(r["source"]) == normalized(expression)]
    assert len(matches) == 1, expression
    return matches[0]


@pytest.mark.parametrize("name", ["aliases.yaml", "intents.yaml"])
def test_a1_rows_have_typed_directed_dated_provenance(name):
    rows = read_rows(name)
    assert len({row["id"] for row in rows}) == len(rows)
    expressions = set()
    register = (KNOWLEDGE / "sources.md").read_text(encoding="utf-8")
    for row in rows:
        assert REQUIRED <= row.keys(), row
        assert all(
            isinstance(row[field], str) and row[field].strip() for field in REQUIRED
        )
        assert row["type"] in {"alias", "slang", "former_name", "successor"}
        assert row["direction"] == "source_to_target"
        assert re.fullmatch(
            r"(?:group:[1-9]\d*|(?:vendor|family):\S.+|category:[a-z]+(?:-[a-z]+)*)",
            row["target"],
        )
        assert row["evidence_status"] in STATUSES
        assert row["evidence_status"] in register
        router_ids = {
            "router-hardware", "router-hardware-genitive-plural", "router-hardware-russian",
            "router-hardware-english", "router-hardware-english-plural",
        }
        assert row["verified_by"] == (
            "agent:A-1923" if name == "intents.yaml" and row["id"] in ANTIVIRUS_ALIAS_IDS
            else "agent:A-1864" if name == "intents.yaml" and row["id"] in B2B_INTENT_IDS
            else "agent:A-1550" if name == "intents.yaml" and row["id"] in router_ids
            else "agent:A-1010"
        )
        checked = date.fromisoformat(row["verified_on"])
        assert checked <= date.today()
        if "effective_on" in row:
            assert date.fromisoformat(row["effective_on"]) <= checked
        url = row["source_url"]
        assert url == "catalog" or (
            urlsplit(url).scheme == "https" and urlsplit(url).netloc
        )
        assert url in register, f"Unregistered source: {url}"
        if "mechanism" in row:
            assert row["mechanism"] in {"alias", "transliteration", "normalization"}
        expression = normalized(row["source"])
        assert expression not in expressions, (
            f"Ambiguous duplicate expression: {expression}"
        )
        expressions.add(expression)


def test_a1_evidence_does_not_promote_proposed_slang_to_observation():
    assert by_source("каспер")["evidence_status"] == "proposed"
    for expression in ["антивирь", "винда", "офис"]:
        assert by_source(expression)["evidence_status"] == "brief_supplied"
    assert by_source("Акронис Инфозащита")["evidence_status"] == "secondary_observed"
    assert all(
        r["type"] in {"former_name", "successor"}
        for r in ALIASES
        if r["evidence_status"] == "official_observed"
    )
    for expression in ["астра линукс", "макс патрол", "анидеск", "мдаемон"]:
        assert by_source(expression)["evidence_status"] == "proposed"


def test_a1_catalog_group_ids_are_documented_not_invented():
    from test_b2b_category_intents import SCOPES, SOURCE_ROWS

    witness = {r["product_key"]: r for r in SOURCE_ROWS}
    profile = (ROOT / "docs/spec/feed-profile.md").read_text(encoding="utf-8")
    spec = (ROOT / "SPEC.md").read_text(encoding="utf-8")
    for row in ALIASES + INTENTS:
        keys = row.get("product_keys", [])
        if row["target"].startswith("group:"):
            keys = [row["target"], *keys]
        for key in keys:
            assert re.fullmatch(r"group:[1-9]\d*", key)
            if row in INTENTS and row["id"] in B2B_INTENT_IDS:
                # New catalogue vocabulary has its own retained source sample;
                # the original organiser groups keep both original document pins.
                assert key in SCOPES[row["target"].removeprefix("category:")]
                assert key in witness
                assert witness[key]["category_ids"] and witness[key]["variants"]
                continue
            assert key.removeprefix("group:") in profile
            assert key.removeprefix("group:") in spec


@pytest.mark.parametrize(
    ("expression", "target"),
    [
        ("astra linux", "group:121231"),
        ("Microsoft Office для дома и бизнеса", "group:391338"),
        ("kaspersky small office security", "group:3761"),
        ("крипто про csp", "group:22268"),
        ("anydesk", "group:306539"),
        ("кибер бэкап", "category:cyber-backup"),
        ("сканер-вс", "group:46421"),
        ("мтс", "vendor:МТС Линк"),
        ("max patrol", "group:437421"),
        ("365", "group:165034"),
    ],
)
def test_a2_organiser_entities_have_documented_destinations(expression, target):
    row = by_source(expression)
    assert row["target"] == target
    assert row["evidence_status"] == "catalog_documented"


@pytest.mark.parametrize(
    ("expression", "target", "mechanism"),
    [
        ("антивирь", "category:antivirus", "alias"),
        ("винда", "category:windows-os", "alias"),
        ("офис", "category:office-suites", "alias"),
        ("мдаемон", "family:MDaemon", "transliteration"),
        ("астра линукс", "family:Astra Linux", "transliteration"),
        ("каспер", "vendor:Лаборатория Касперского", "alias"),
        ("крипто про", "vendor:КриптоПро", "normalization"),
        ("макс патрол", "family:MaxPatrol", "transliteration"),
        ("кибербэкап", "category:cyber-backup", "normalization"),
        ("анидеск", "group:306539", "transliteration"),
        ("офис 365", "family:Microsoft 365", "transliteration"),
        ("р7 офис", "family:Р7-Офис", "normalization"),
        ("мой офис", "family:МойОфис", "normalization"),
    ],
)
def test_a2_ac3_vocabulary_has_typed_destinations_and_explanation_mechanisms(
    expression, target, mechanism
):
    row = by_source(expression)
    assert row["target"] == target
    assert row["mechanism"] == mechanism


def test_a2_keyboard_and_synthetic_typo_examples_are_tests_not_knowledge():
    # Deterministically constructed QWERTY/ЙЦУКЕН fixture from AC-3.
    latin = "qwertyuiop[]asdfghjkl;'zxcvbnm,."
    russian = "йцукенгшщзхъфывапролджэячсмитьбю"
    corrected = "фыекф дштгч".translate(str.maketrans(russian, latin))
    assert corrected == "astra linux"
    assert by_source(corrected)["target"] == "group:121231"
    synthetic = {"фыекф дштгч", "astr linux", "anydsek", "mdaemom", "касперсикй"}
    assert synthetic.isdisjoint({r["source"] for r in ALIASES + INTENTS})


@pytest.mark.parametrize(
    ("old", "new", "kind"),
    [
        ("Webinar", "vendor:МТС Линк", "former_name"),
        ("Webinar.ru", "vendor:МТС Линк", "former_name"),
        ("Акронис Инфозащита", "vendor:Киберпротект", "former_name"),
        ("Alt-N Technologies", "vendor:MDaemon Technologies", "former_name"),
        ("Alt-N", "vendor:MDaemon Technologies", "former_name"),
        (
            "Office 365 Business Essentials",
            "family:Microsoft 365 Business Basic",
            "former_name",
        ),
        (
            "Office 365 Business Premium",
            "family:Microsoft 365 Business Standard",
            "former_name",
        ),
        (
            "Office 365 Business",
            "family:Microsoft 365 Apps for business",
            "former_name",
        ),
        (
            "Microsoft 365 Business",
            "family:Microsoft 365 Business Premium",
            "former_name",
        ),
        (
            "Office 365 ProPlus",
            "family:Microsoft 365 Apps for enterprise",
            "former_name",
        ),
        ("Azure AD", "family:Microsoft Entra ID", "former_name"),
        ("Azure Active Directory", "family:Microsoft Entra ID", "former_name"),
        ("Kaspersky Internet Security", "family:Kaspersky Standard", "successor"),
        ("Кибер Бэкап Персональный", "family:Кибер Бэкап Старт", "successor"),
        ("Кибер Бэкап Малый бизнес", "family:Кибер Бэкап Старт", "successor"),
    ],
)
def test_a2_historical_edges_are_scoped_and_not_synonyms(old, new, kind):
    row = by_source(old)
    assert row["target"] == new
    assert row["type"] == kind
    assert row["scope"] and row["note"]
    assert "mechanism" not in row


def test_a2_generic_slang_has_no_arbitrary_product_and_category_refs_are_defined():
    definitions = {r["target"] for r in INTENTS}
    for row in ALIASES:
        if row["target"].startswith("category:"):
            assert row["target"] in definitions
    for expression in ["антивирь", "винда", "офис"]:
        assert by_source(expression)["target"].startswith("category:")
    cyber = next(r for r in INTENTS if r["target"] == "category:cyber-backup")
    assert cyber["category_id"] == "1033"
    assert cyber["vendor"] == "Киберпротект"
    assert set(cyber["product_keys"]) == {
        "group:173614",
        "group:173615",
        "group:442025",
        "group:444870",
    }
    for row in INTENTS:
        if row["id"] in ANTIVIRUS_ALIAS_IDS:
            assert row["type"] == "alias"
            assert row["target"] == (
                "vendor:Доктор Веб" if row["id"].startswith("drweb-")
                else "vendor:Лаборатория Касперского"
            )
        else:
            assert row["target"].startswith("category:")
            assert row["product_type"] in {"софт", "электроника"}


def test_a2_hardware_and_software_intent_scopes_remain_separate():
    for expression in ["сервер", "серверы", "купить сервер", "ноутбук", "коммутатор"]:
        assert by_source(expression, INTENTS)["product_type"] == "электроника"
    for expression in [
        "по для сервера",
        "windows server",
        "серверная лицензия",
        "альт сервер",
    ]:
        assert by_source(expression, INTENTS)["product_type"] == "софт"
    assert by_source("MaxPatrol SIEM")["target"] != by_source("MaxPatrol EPP")["target"]
    assert not any(
        r["source"] in {"Acronis", "Active Directory", "ABBYY FineReader"}
        for r in ALIASES
    )


def test_a2_novel_punctuation_yo_legacy_name_and_workplace_count_examples():
    assert (
        by_source("  УДАЛЁННЫЙ—ДОСТУП! ", INTENTS)["target"] == "category:remote-access"
    )
    assert by_source("Р7—ОФИС!")["target"] == "family:Р7-Офис"
    assert by_source("WEBINAR.RU")["type"] == "former_name"
    # Data must support the task head without asserting an exact 12-seat product alias.
    task = "офис на 12 человек"
    head = by_source(task.split()[0])
    assert head["target"] == "category:office-suites"
    assert head["type"] == "slang"
    assert not any(r["source"] == task for r in ALIASES + INTENTS)
    assert "users/devices" in head["scope"]
    assert "5.0" in by_source("крипто про csp")["scope"]
