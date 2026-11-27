"""Synthetic grammar cases; no catalogue/source entitlement is asserted here."""

import pytest

from search.license_polarity import parse_license_polarity


@pytest.mark.parametrize(("text", "positive", "excluded", "ambiguous", "phrases"), [
    ("Ledger: нужна новая лицензия, не продление", "new", ["renewal"], False,
     ["новая лицензия", "продление"]),
    ("Без продления; покупаем новую лицензию Ledger", "new", ["renewal"], False,
     ["продления", "новую лицензию"]),
    ("Не новую лицензию — нужно продление Ledger", "renewal", ["new"], False,
     ["новую лицензию", "продление"]),
    ("Ledger: продление, без первичной лицензии", "renewal", ["new"], False,
     ["продление", "первичной лицензии"]),
    ("Ledger NEW LICENCES; not a renewal", "new", ["renewal"], False,
     ["NEW LICENCES", "renewal"]),
    ("Without new licenses, renew Ledger", "renewal", ["new"], False,
     ["new licenses", "renew"]),
    ("Renewal is not required; a new license is needed", "new", ["renewal"], False,
     ["Renewal", "new license"]),
    ("Новая лицензия не нужна. Требуется продление", "renewal", ["new"], False,
     ["Новая лицензия", "продление"]),
    ("без ПРОДЛЕНИЯ", None, ["renewal"], False, ["ПРОДЛЕНИЯ"]),
    ("not a new licence", None, ["new"], False, ["new licence"]),
    ("не требуется продление", None, ["renewal"], False, ["продление"]),
    ("renewals are not wanted", None, ["renewal"], False, ["renewals"]),
    ("нет продления", None, ["renewal"], False, ["продления"]),
    ("не только продление, но и новая лицензия", None, [], True,
     ["продление", "новая лицензия"]),
    ("either a new licence or renewal", None, [], True, ["new licence", "renewal"]),
    ("продление или новая лицензия", None, [], True, ["продление", "новая лицензия"]),
    ("new or renewal licence", None, [], True, ["new", "renewal licence"]),
    ("renewal or new", None, [], True, ["renewal", "new"]),
    ("новая или продлённая лицензия", None, [], True, ["новая", "продлённая лицензия"]),
    ("new / renewal", None, [], True, ["new", "renewal"]),
    ("new and renewal licences", None, [], True, ["new", "renewal licences"]),
    ("нужны новая лицензия и продление", None, [], True, ["новая лицензия", "продление"]),
    ("new license; no new license", None, ["new"], True, ["new license", "new license"]),
    ("без продления и новой лицензии", None, ["new", "renewal"], True,
     ["продления", "новой лицензии"]),
    ("neither new licence nor renewal", None, ["new", "renewal"], True,
     ["new licence", "renewal"]),
    ("Нужна лицензия новая", "new", [], False, ["лицензия новая"]),
    ("ПРОДЛЁННАЯ лицензия", "renewal", [], False, ["ПРОДЛЁННАЯ лицензия"]),
    ("renewed licenses", "renewal", [], False, ["renewed licenses"]),
    ("full licence", "new", [], False, ["full licence"]),
    ("новые лицензии", "new", [], False, ["новые лицензии"]),
    ("not for servers; renewal", "renewal", [], False, ["renewal"]),
    ("без поддержки, новая лицензия", "new", [], False, ["новая лицензия"]),
    ("no support and renewal", "renewal", [], False, ["renewal"]),
    ("new license, without support; renewal", None, [], True, ["new license", "renewal"]),
    ('Продукт «Продление Архив»: новая лицензия', "new", [], False, ["новая лицензия"]),
    ('Buy "Renewal Studio" without new licences', None, ["new"], False, ["new licences"]),
    ('product “New License Manager”; renewal', "renewal", [], False, ["renewal"]),
    ('product "Do not" renewal', "renewal", [], False, ["renewal"]),
    ('без «Продление Архив» новая лицензия', "new", [], False, ["новая лицензия"]),
    ('not "Renewal Studio" new licence', "new", [], False, ["new licence"]),
    ('нужна «новая лицензия», без «продления»', "new", ["renewal"], False,
     ["новая лицензия", "продления"]),
    ("renewal history; new license", "new", [], False, ["new license"]),
    ("справка о продлении; новая лицензия", "new", [], False, ["новая лицензия"]),
    ("", None, [], False, []),
    ("совершенно неизвестная фраза", None, [], False, []),
    ("New York renewalish microrenewable лицензирование", None, [], False, []),
])
def test_a1_a2_clause_polarity_and_original_span_oracle(
    text, positive, excluded, ambiguous, phrases,
):
    original_bytes = text.encode("utf-8")
    # Build the independently specified phrase oracle in source order, including repeats.
    cursor = 0
    spans = []
    for phrase in phrases:
        start = text.index(phrase, cursor)
        spans.append([start, start + len(phrase)])
        cursor = start + len(phrase)
    assert parse_license_polarity(text) == {
        "license_type": positive,
        "excluded_license_types": excluded,
        "ambiguous": ambiguous,
        "spans": spans,
    }
    assert text.encode("utf-8") == original_bytes


def test_a1_offsets_are_original_unicode_indices_and_cover_only_type_evidence():
    text = "🧾 Ёж Ledger v03.009: БЕЗ продлённой лицензии; НОВАЯ ЛИЦЕНЗИЯ на 7 мест"
    result = parse_license_polarity(text)
    assert result == {
        "license_type": "new", "excluded_license_types": ["renewal"], "ambiguous": False,
        "spans": [[25, 44], [46, 60]],
    }
    assert [text[start:end] for start, end in result["spans"]] == [
        "продлённой лицензии", "НОВАЯ ЛИЦЕНЗИЯ",
    ]


def test_a2_results_are_independent_mutable_json_values():
    first = parse_license_polarity("без продления")
    first["excluded_license_types"].append("new")
    first["spans"][0][0] = 999
    assert parse_license_polarity("без продления") == {
        "license_type": None, "excluded_license_types": ["renewal"],
        "ambiguous": False, "spans": [[4, 13]],
    }


@pytest.mark.parametrize(("text", "positive", "excluded", "ambiguous", "phrases"), [
    ("without new licences and any renewals", None, ["new", "renewal"], True,
     ["new licences", "renewals"]),
    ("without the new licence or the renewal", None, ["new", "renewal"], True,
     ["new licence", "renewal"]),
    ("without renewal or any new licence", None, ["new", "renewal"], True,
     ["renewal", "new licence"]),
    ("neither a renewal nor any full licences", None, ["new", "renewal"], True,
     ["renewal", "full licences"]),
    ("no new license and support for renewal", "renewal", ["new"], False,
     ["new license", "renewal"]),
    ("without new licenses and a renewal", None, ["new", "renewal"], True,
     ["new licenses", "renewal"]),
    ("WITHOUT NEW LICENSES OR THE REQUIRED RENEWAL", None, ["new", "renewal"], True,
     ["NEW LICENSES", "RENEWAL"]),
    ("без новой лицензии и автоматического продления", None, ["new", "renewal"], True,
     ["новой лицензии", "продления"]),
    ("без продления или требуемой новой лицензии", None, ["new", "renewal"], True,
     ["продления", "новой лицензии"]),
    ("without renewal or any new", None, ["new", "renewal"], True,
     ["renewal", "new"]),
    ("without new or the renewal licence", None, ["new", "renewal"], True,
     ["new", "renewal licence"]),
    ("without new licences and any required renewal", None, ["new", "renewal"], True,
     ["new licences", "renewal"]),
    ("new licences and any renewals", None, [], True, ["new licences", "renewals"]),
    ("the renewal or any new licence", None, [], True, ["renewal", "new licence"]),
    ("without any renewals", None, ["renewal"], False, ["renewals"]),
    ("without the new licence", None, ["new"], False, ["new licence"]),
    ("without new licences; any renewal", "renewal", ["new"], False,
     ["new licences", "renewal"]),
    ("without renewal but any new licence", "new", ["renewal"], False,
     ["renewal", "new licence"]),
    ('without new licences and "Renewal Studio" any renewal', "renewal", ["new"], False,
     ["new licences", "renewal"]),
    ('без продления и «Архив» нужная новая лицензия', "new", ["renewal"], False,
     ["продления", "новая лицензия"]),
])
def test_a3_bounded_coordinated_fillers_and_scope_controls(
    text, positive, excluded, ambiguous, phrases,
):
    original_bytes = text.encode("utf-8")
    cursor = 0
    spans = []
    for phrase in phrases:
        start = text.index(phrase, cursor)
        spans.append([start, start + len(phrase)])
        cursor = start + len(phrase)
    assert parse_license_polarity(text) == {
        "license_type": positive,
        "excluded_license_types": excluded,
        "ambiguous": ambiguous,
        "spans": spans,
    }
    assert text.encode("utf-8") == original_bytes


@pytest.mark.parametrize(("text", "positive", "excluded", "ambiguous", "phrases"), [
    # A trailing negative predicate shared by a coordinated list negates every item.
    ("new licence and renewal are not required", None, ["new", "renewal"], True,
     ["new licence", "renewal"]),
    ("продление и новая лицензия не нужны", None, ["new", "renewal"], True,
     ["продление", "новая лицензия"]),
    ("the renewal or a new licence is not needed", None, ["new", "renewal"], True,
     ["renewal", "new licence"]),
    ("new or renewal licences are not required", None, ["new", "renewal"], True,
     ["new", "renewal licences"]),
    ("Kaspersky: новая лицензия или продление не требуются", None, ["new", "renewal"],
     True, ["новая лицензия", "продление"]),
    ("ни новая лицензия, ни продление не нужны", None, ["new", "renewal"], True,
     ["новая лицензия", "продление"]),
    ("не нужны ни новая лицензия, ни продление", None, ["new", "renewal"], True,
     ["новая лицензия", "продление"]),
    ("neither a new licence, nor renewal", None, ["new", "renewal"], True,
     ["new licence", "renewal"]),
    # An earlier item with its own adjacent affirmative predicate keeps its polarity.
    ("нужна новая лицензия и продление не нужно", "new", ["renewal"], False,
     ["новая лицензия", "продление"]),
    ("need a new licence and renewal is not required", "new", ["renewal"], False,
     ["new licence", "renewal"]),
    ("хотим продление и новая лицензия не нужна", "renewal", ["new"], False,
     ["продление", "новая лицензия"]),
    ("new licence; renewal is not required", "new", ["renewal"], False,
     ["new licence", "renewal"]),
    ("new licence and not renewal", "new", ["renewal"], False,
     ["new licence", "renewal"]),
    # A fresh affirmative predicate after a conjunction starts a positive clause.
    ("не нужна новая лицензия и нужно продление", "renewal", ["new"], False,
     ["новая лицензия", "продление"]),
    ("нужно продление и не нужна новая лицензия", "renewal", ["new"], False,
     ["продление", "новая лицензия"]),
    ("не требуется продление и требуется новая лицензия", "new", ["renewal"], False,
     ["продление", "новая лицензия"]),
    ("требуется новая лицензия и не требуется продление", "new", ["renewal"], False,
     ["новая лицензия", "продление"]),
    ("без продления и требуется новая лицензия", "new", ["renewal"], False,
     ["продления", "новая лицензия"]),
    ("not a new licence and need a renewal", "renewal", ["new"], False,
     ["new licence", "renewal"]),
    ("without renewal and want new licences", "new", ["renewal"], False,
     ["renewal", "new licences"]),
    ("no renewal and requires a new license", "new", ["renewal"], False,
     ["renewal", "new license"]),
    # Adjectival list fillers still inherit the negation.
    ("без новой лицензии и нужного продления", None, ["new", "renewal"], True,
     ["новой лицензии", "продления"]),
    ("without new licences and any needed renewal", None, ["new", "renewal"], True,
     ["new licences", "renewal"]),
    ("не нужна новая лицензия и не нужно продление", None, ["new", "renewal"], True,
     ["новая лицензия", "продление"]),
])
def test_a1_shared_trailing_negation_and_fresh_affirmative_clauses(
    text, positive, excluded, ambiguous, phrases,
):
    original_bytes = text.encode("utf-8")
    cursor = 0
    spans = []
    for phrase in phrases:
        start = text.index(phrase, cursor)
        spans.append([start, start + len(phrase)])
        cursor = start + len(phrase)
    assert parse_license_polarity(text) == {
        "license_type": positive,
        "excluded_license_types": excluded,
        "ambiguous": ambiguous,
        "spans": spans,
    }
    assert text.encode("utf-8") == original_bytes
