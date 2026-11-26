"""Synthetic XML controls for the independent raw-source vocabulary census."""

import hashlib
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/audit_license_parameter_vocabulary.py"
spec = importlib.util.spec_from_file_location("license_vocabulary_audit", SCRIPT)
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


@pytest.fixture
def source(tmp_path):
    path = tmp_path / "synthetic.xml"
    path.write_text('''<yml_catalog><shop><offers>
<offer id="synthetic-a" group_id="family-a"><name>Example 7.9 2028 6 пользователей</name>
<url>https://example.invalid/a</url><vendor>Synthetic</vendor>
<param name="Тип продукта">софт</param>
<param name="Версия">другое или отсутствует</param>
<param name="Срок действия">12 мес.</param><param name="Срок действия">24 мес.</param>
<param name="К-во пользователей до">6</param><param name="К-во узлов">13</param>
<param name="Тип лицензии">Продление</param>
<param name="Opaque" unit="">  raw  </param><param name="Opaque">  raw  </param>
<param name="Opaque" unit="месяц">raw</param><param name="Opaque" unit="месяц">raw</param>
<param name="Opaque ">raw</param>
</offer>
<offer id="synthetic-b" group_id="family-b">
<name>Example 8.2 2029 13 устройств 27 пользователей</name>
<url>https://example.invalid/b</url><vendor>Other synthetic</vendor>
<param name="Срок действия">Не определено</param>
<param name="Версия">7.9</param><param name="Версия">7.9</param>
<param name="К-во пользователей до">0</param><param name="К-во узлов">до 13</param>
<param name="Тип лицензии">Техподдержка</param><param name="Empty"/>
</offer></offers></shop></yml_catalog>''')
    return path


def run(source):
    return audit.inventory(source, hashlib.sha256(source.read_bytes()).hexdigest())


def field(report, name, unit=None):
    return next(f for f in report["fields"] if (f["name"], f["unit"]) == (name, unit))


def test_a1_exact_population_raw_distinctions_and_determinism(source):
    report = run(source)
    assert report == run(source)
    assert report["source_bytes"] == source.stat().st_size
    assert report["population"] == {
        "offers": 2, "software_offers": 1, "parameter_occurrences": 19,
    }
    assert field(report, "Opaque", "")["values"][0]["value"] == "  raw  "
    assert field(report, "Opaque")["values"][0]["value"] == "  raw  "
    assert field(report, "Opaque ")["values"][0]["value"] == "raw"
    assert field(report, "Empty")["values"][0]["value"] == ""
    assert sum(f["occurrences"] for f in report["fields"]) == 19
    assert field(report, "Версия")["families"] == 2
    assert field(report, "Версия")["software_offers"] == 1
    assert field(report, "Версия")["values"][0]["witness"]["sku"] == "synthetic-b"


def test_a1_all_six_axes_and_real_cli(source, tmp_path):
    output, md = tmp_path / "report.json", tmp_path / "report.md"
    result = subprocess.run(
        [sys.executable, str(SCRIPT), "--feed", str(source), "--expected-sha256",
         audit.digest(source), "--output", str(output), "--markdown", str(md)],
        check=True, capture_output=True, text=True,
    )
    report = json.loads(output.read_text())
    assert json.loads(result.stdout)["offers"] == 2
    assert set(report["axes"]) == {"version", "year", "duration", "users", "devices", "new-renewal"}
    assert all(f"Review scope: {axis}" in md.read_text() for axis in report["axes"])
    assert "synthetic-a" in md.read_text()
    assert report["title_hints"]["year"]["offers"] == 2
    assert report["title_hints"]["users"]["offers"] == 2
    assert report["title_hints"]["devices"]["offers"] == 1


def test_a1_unverified_or_mutating_source_rejected(source, monkeypatch):
    with pytest.raises(ValueError, match="independently supplied"):
        audit.inventory(source, "0" * 64)
    expected = audit.digest(source)
    responses = iter([expected, "changed"])
    monkeypatch.setattr(audit, "digest", lambda _: next(responses))
    with pytest.raises(ValueError, match="changed during"):
        audit.inventory(source, expected)


def test_a2_identical_repeats_distinct_values_and_placeholder_are_separate(source):
    report = run(source)
    versions = field(report, "Версия")
    assert versions["occurrences"] == 3 and versions["offers"] == 2
    assert versions["repeated_name_offers"] == 1
    assert versions["distinct_value_or_unit_offers"] == 0
    duration = field(report, "Срок действия")
    assert duration["repeated_name_offers"] == duration["distinct_value_or_unit_offers"] == 1
    witness = duration["repeat_witnesses"][0]
    assert witness["distinct"] is True
    assert [p["value"] for p in witness["parameters"] if p["name"] == "Срок действия"] == [
        "12 мес.", "24 мес.",
    ]
    assert {v["kind"] for v in duration["values"]} == {
        "explicit-month-count", "empty-or-placeholder",
    }
    # No year parameter is present; title hints and placeholder metadata coexist.
    assert not any(f["name"] == "Год выпуска модели" for f in report["fields"])
    assert report["title_hints"]["year"]["offers"] == 2
    assert field(report, "Opaque", "месяц")["distinct_value_or_unit_offers"] == 1


@pytest.mark.parametrize(("name", "value", "kind"), [
    ("К-во узлов", "0", "other-or-ambiguous-count"),
    ("К-во пользователей до", "до 13", "other-or-ambiguous-count"),
    ("Срок действия", "мес.", "other-or-ambiguous-term"),
    ("Срок действия", "Не определено", "empty-or-placeholder"),
    ("Срок действия", "бессрочная", "perpetual"),
    ("Срок действия", "12 мес.", "explicit-month-count"),
    ("Версия", "Standard", "edition-or-other-label"),
    ("Версия", "5.0", "numeric-version-or-year"),
    ("Тип лицензии", "Full", "explicit-full"),
    ("Тип лицензии", "Подписка", "other-license-status"),
    ("Пользователь", "Юрлицо", "context-only"),
])
def test_a2_review_buckets_do_not_certify_unknown_forms(name, value, kind):
    assert audit.form_kind(name, value) == kind


def test_a2_concrete_review_signals_keep_raw_witnesses(source):
    report = run(source)
    # A supplied invalid count remains supplied evidence, not an absent parameter.
    assert "user-title-without-count" not in report["review_signals"]
    source.write_text(source.read_text().replace(
        '<param name="К-во пользователей до">0</param>', ""
    ))
    signal = run(source)["review_signals"]["user-title-without-count"]
    assert signal["offers"] == 1
    witness = signal["witnesses"][0]
    assert witness["sku"] == "synthetic-b"
    assert witness["name"].endswith("27 пользователей")
    assert not any(p["name"] == "К-во пользователей до" for p in witness["parameters"])


def test_a2_novel_fractional_day_conflicting_status_and_absent_count():
    params = [
        {"name": "Срок действия", "value": "2.5000 мес.", "unit": None},
        {"name": "Срок действия", "value": "8 дн.", "unit": None},
        {"name": "Срок действия", "value": "мес.", "unit": None},
        {"name": "Тип лицензии", "value": "Полная версия", "unit": None},
        {"name": "Тип лицензии", "value": "Продление", "unit": None},
        {"name": "Пользователь", "value": "Юрлицо", "unit": None},
    ]
    before = json.dumps(params)
    assert set(audit.review_signals(params, "Synthetic на 27 пользователей")) == {
        "fractional-months", "day-terms", "unit-only-duration", "new-and-renewal-labels",
        "user-title-without-count",
    }
    assert json.dumps(params) == before
    params.append({"name": "К-во пользователей до", "value": "27", "unit": None})
    assert "user-title-without-count" not in audit.review_signals(params, "27 пользователей")


def test_empty_rerun_cannot_inherit_fullsource_findings(source):
    full = run(source)
    assert full["population"]["offers"] == 2
    source.write_text("<yml_catalog><shop><offers/></shop></yml_catalog>")
    empty = run(source)
    assert empty["population"] == {
        "offers": 0, "software_offers": 0, "parameter_occurrences": 0,
    }
    assert empty["fields"] == [] and empty["review_signals"] == {}
    rendered = audit.markdown(empty)
    assert "synthetic-a" not in rendered and "synthetic-b" not in rendered
    assert "Title lexical hints: 0 offers" in rendered


def test_failing_cli_does_not_write_success_report(source, tmp_path):
    output, md = tmp_path / "failed.json", tmp_path / "failed.md"
    source.write_text("<broken>")
    result = subprocess.run(
        [sys.executable, str(SCRIPT), "--feed", str(source), "--expected-sha256",
         audit.digest(source), "--output", str(output), "--markdown", str(md)],
        capture_output=True, text=True,
    )
    assert result.returncode != 0
    assert not output.exists() and not md.exists()


def test_title_term_hints_exclude_russian_seat_word(source):
    source.write_text('''<yml_catalog><shop><offers>
<offer id="synthetic-seats"><name>Example на 25 мест</name></offer>
<offer id="synthetic-months"><name>Example на 3 месяца</name></offer>
</offers></shop></yml_catalog>''')
    report = run(source)
    assert report["title_hints"]["duration"]["offers"] == 1
    assert report["title_hints"]["duration"]["witnesses"][0]["sku"] == "synthetic-months"
