"""Synthetic query perturbations; supplied names are never typo knowledge."""

import random
import re
import time
import unicodedata
from collections.abc import Iterable, Mapping
from copy import deepcopy
from itertools import permutations
from types import MappingProxyType

import pytest
from rapidfuzz.distance import DamerauLevenshtein

import search.identity_candidates as identity_module
from search.identity_candidates import candidate_identities
from search.normalize import normalize, transliterate


@pytest.fixture
def identities():
    return [
        {"product_key": "group:121231", "name": "Astra Linux Special Edition"},
        {"product_key": "group:scad", "name": "SCAD"},
        {"product_key": "group:kristall", "name": "SCAD Кристалл"},
        {"product_key": "group:dekor", "name": "SCAD Декор"},
    ]


def test_qualified_brand_transposition_requires_supplied_full_name(identities):
    query = "нужна atsra linux special edition"
    result = candidate_identities(query, identities)
    assert len(result) == 1
    candidate = result[0]
    assert candidate["product_key"] == "group:121231"
    assert candidate["matched"] == query[candidate["start"]:candidate["end"]]
    assert candidate["matched"] == "atsra linux special edition"
    assert candidate["mechanism"] == "typo"
    assert candidate["evidence"]["correction"] == {
        "token_index": 0, "query_token": "atsra", "identity_token": "astra",
        "comparison_query": "atsra", "comparison_identity": "astra",
        "distance": 1, "metric": "damerau_levenshtein", "max_distance": 1,
        "transliteration_used": False,
    }
    assert candidate_identities(query, identities[1:]) == []
    assert candidate_identities(query, []) == []


@pytest.mark.parametrize("query,key", [
    ("scad kristall", "group:kristall"),
    ("SCAD dekor", "group:dekor"),
    ("скад кристалл", "group:kristall"),
])
def test_longer_transliterated_name_survives_exact_prefix(query, key, identities):
    if query.startswith("скад"):
        # Explicit caller-supplied alias assumption, not a phonetic c->k rule.
        identities = deepcopy(identities)
        identities[1]["aliases"] = ["скад"]
        identities[2]["aliases"] = ["скад кристалл"]
    result = candidate_identities(query, identities)
    assert [row["product_key"] for row in result] == [key, "group:scad"]
    assert result[0]["mechanism"] == ("exact" if query.startswith("скад") else "translit")
    assert not result[0]["evidence"]["correction"]
    assert result[0]["matched"] == query


def test_nonmechanical_spelling_requires_explicit_alias(identities):
    assert candidate_identities("скад кристалл", identities) == []


@pytest.mark.parametrize("query", [
    "Veeam Backup Enterprise", "veeam backup enterprise", "veeаm backup enterprise",
    "veaem backup enterprise", "veem backup enterprise", "veeamx backup enterprise",
])
def test_novel_named_family_uses_same_matching_rules(query):
    records = [{"product_key": "veeam", "name": "Veeam Backup Enterprise"}]
    result = candidate_identities(query, records)
    assert len(result) == 1
    assert result[0]["product_key"] == "veeam"
    assert result[0]["matched"] == query


def test_exact_full_name_outranks_corrected_and_duplicate_alias():
    records = [
        {"product_key": "corrected", "name": "Veeam Backup Enterprise"},
        {"product_key": "exact", "name": "Veaem Backup Enterprise",
         "aliases": ["Veaem Backup Enterprise", "veaem backup enterprise"]},
    ]
    result = candidate_identities("Veaem Backup Enterprise", records)
    assert [row["product_key"] for row in result] == ["exact", "corrected"]
    assert result[0]["source_kind"] == "name"
    assert result[0]["mechanism"] == "exact"
    assert result[1]["mechanism"] == "typo"


@pytest.mark.parametrize("query", [
    "atsra linux professional edition", "atsra linux special edtion",
    "atsra linux speical edition", "axxxra linux special edition",
    "atraa linux special edition", "atsra linux special editionplus",
    "atsra linuxspecial edition", "xatsrax linux special edition",
])
def test_unknown_qualifiers_and_excessive_edits_do_not_match(query, identities):
    assert candidate_identities(query, identities) == []


@pytest.mark.parametrize("query", [
    "Veaem Backup Ultimate", "Veaem Backup Enterprise 2099",
    "Veaem Backup Enterprise 2025", "Veaem Backup Enterprise 2024.1",
    "Veaem Backup Enterprise 20..24", "Veaem Backup Enterprise -2024",
])
def test_unknown_plan_year_and_malformed_numeric_text_are_not_rewritten(query):
    records = [{"product_key": "v2024", "name": "Veeam Backup Enterprise 2024"}]
    result = candidate_identities(query, records)
    # A sign is a separator in the existing normalizer; no new interpretation
    # of numeric validity is made by this mention-only helper.
    if query.endswith("-2024"):
        assert result[0]["matched"] == query
    else:
        assert result == []


@pytest.mark.parametrize("query", [
    "Orino Suite 5.1", "Orino Suite 5..0", "Orino Suite 5.0.1", "Orino Suite 50",
])
def test_version_tokens_never_receive_edits(query):
    assert candidate_identities(query, [{"product_key": "o", "name": "Orion Suite 5.0"}]) == []


def test_unmatched_suffix_is_retained_in_original_query_not_a_verdict(identities):
    query = "atsra linux special edition 2099 unknown plan"
    row = candidate_identities(query, identities)[0]
    assert row["matched"] == "atsra linux special edition"
    assert query[row["end"]:] == " 2099 unknown plan"
    assert not {"relevance", "constraint_status", "entitlement", "supported"} & row.keys()


@pytest.mark.parametrize("query,name,matched", [
    ("🙂 купить Ａｓｔｒａ—Linux Special Edition!", "Astra Linux Special Edition",
     "Ａｓｔｒａ—Linux Special Edition"),
    ("нет Cafe\u0301 Suite, нужен другой", "Café Suite", "Cafe\u0301 Suite"),
    ("до oﬃce Suite после", "office Suite", "oﬃce Suite"),
    ("до И\u0306ота Suite после", "Йота Suite", "И\u0306ота Suite"),
    ("до Suite все\u0308 после", "Suite всё", "Suite все\u0308"),
    ("до CSP5,0 после", "CSP 5.0", "CSP5,0"),
])
def test_original_unicode_offsets_and_normalization(query, name, matched):
    row = candidate_identities(query, [{"product_key": "unicode", "name": name}])[0]
    assert row["start"] == query.index(matched)
    assert row["end"] == query.index(matched) + len(matched)
    assert row["matched"] == query[row["start"]:row["end"]] == matched
    assert row["source_name"] == name
    assert row["mechanism"] == "normalization"


def test_explicit_alias_and_separate_mentions_preserve_source_and_polarity_spans():
    records = [{"product_key": "suite", "name": "Current Suite",
                "aliases": ["Исторический Комплект"]}]
    query = "не исторический комплект; нужен Исторический Комплект"
    result = candidate_identities(query, records)
    assert len(result) == 2
    assert result[0]["start"] == 3
    assert result[1]["start"] == query.index("Исторический")
    assert all(row["source_name"] == records[0]["aliases"][0] for row in result)
    assert all(row["source_kind"] == "alias" for row in result)
    assert all(row["name"] == "Current Suite" for row in result)
    assert candidate_identities(query, [{"product_key": "suite", "name": "Current Suite"}]) == []


def test_deterministic_order_and_deep_mutation_isolation(identities):
    records = identities[1:] + [
        {"product_key": "another", "name": "SCAD Кристалл",
         "aliases": ["SCAD Kristall", "scad kristall"], "metadata": {"source": ["kept"]}},
    ]
    before = deepcopy(records)
    expected = candidate_identities("scad kristall", records)
    for order in permutations(records):
        assert candidate_identities("scad kristall", iter(order)) == expected
    assert records == before
    expected[0]["evidence"]["correction"]["injected"] = True
    expected[0]["name"] = "mutated"
    assert records == before
    assert candidate_identities("scad kristall", records) != expected


@pytest.mark.parametrize("query,records,error", [
    (None, [], TypeError), ("x", [None], TypeError),
    ("x", [{"name": "x"}], TypeError),
    ("x", [{"product_key": "", "name": "x"}], ValueError),
    ("x", [{"product_key": "x", "name": "!!!"}], ValueError),
    ("x", [{"product_key": "x", "name": "x", "aliases": "x"}], TypeError),
    ("x", [{"product_key": "x", "name": "x", "aliases": [None]}], TypeError),
    ("x", [{"product_key": "x", "name": "x", "aliases": [""]}], ValueError),
])
def test_malformed_input_fails_explicitly(query, records, error):
    with pytest.raises(error):
        candidate_identities(query, records)


def test_no_fuzzy_single_token_names_or_arbitrary_substrings(identities):
    records = identities + [{"product_key": "brand", "name": "Veeam"}]
    for query in ("Veaem", "xSCADx", "astra", "", "!!!"):
        assert candidate_identities(query, records) == []


# Independent pre-change oracle: the T-1378 helper (35e8e56) verbatim, renamed.
# T-1513 optimizations must reproduce its output, spans, order and errors exactly.


def _oracle_query_tokens(query: str) -> list[tuple[str, int, int]]:
    """Map normalized tokens back to raw Python string offsets, including NFKC.

    Prefix normalization also handles characters that combine with earlier input.
    This intentionally favors exact offsets over throughput for short search text;
    it has quadratic worst-case cost and retains no query or catalogue state.
    """
    previous = ""
    offsets: list[tuple[int, int]] = []
    for end in range(1, len(query) + 1):
        current = normalize(query[:end])
        common = 0
        for left, right in zip(previous, current, strict=False):
            if left != right:
                break
            common += 1
        start = offsets[common][0] if common < len(offsets) else end - 1
        offsets[common:] = [(start, end)] * (len(current) - common)
        if (
            current == previous
            and offsets
            and offsets[-1][1] == end - 1
            and unicodedata.category(query[end - 1]).startswith("M")
        ):
            # A combining mark can disappear under normalization (decomposed ё)
            # while still belonging to the original matched token.
            offsets[-1] = (offsets[-1][0], end)
        previous = current
    return [
        (match[0], offsets[match.start()][0], offsets[match.end() - 1][1])
        for match in re.finditer(r"\S+", previous)
    ]


def _oracle_match(words: list[str], expected: list[str]) -> tuple[str, dict, str | None] | None:
    if words == expected:
        return "exact", {}, None
    forms = [(None, words, expected)] + [
        (direction, [transliterate(word, direction) for word in words],
         [transliterate(word, direction) for word in expected])
        for direction in ("ru_to_en", "en_to_ru")
    ]
    for direction, left, right in forms[1:]:
        if left == right:
            return "translit", {}, direction
    # Only the initial brand token may change. Numbers, editions and plan tokens
    # after it must match mechanically; single-token names never receive edits.
    if len(words) < 2:
        return None
    for direction, left, right in forms:
        brand, source_brand = left[0], right[0]
        if not (
            left[1:] == right[1:]
            and brand.isalpha()
            and source_brand.isalpha()
            and len(brand) >= 4
            and len(source_brand) >= 5
            and max(len(brand), len(source_brand)) <= 64
            and DamerauLevenshtein.distance(brand, source_brand, score_cutoff=1) == 1
        ):
            continue
        return "typo", {
            "token_index": 0,
            "query_token": words[0],
            "identity_token": expected[0],
            "comparison_query": brand,
            "comparison_identity": source_brand,
            "distance": 1,
            "metric": "damerau_levenshtein",
            "max_distance": 1,
            "transliteration_used": left != words or right != expected,
        }, direction
    return None


def _oracle_order(candidate: dict) -> tuple:
    evidence = candidate["evidence"]
    return (
        bool(evidence["correction"]),
        -evidence["identity_tokens"],
        -evidence["identity_characters"],
        candidate["start"],
        candidate["end"],
        {"exact": 0, "normalization": 1, "translit": 2, "typo": 3}[candidate["mechanism"]],
        candidate["product_key"],
        candidate["name"],
        candidate["source_kind"] != "name",
        candidate["source_name"],
    )


def _oracle_candidate_identities(query: str, identities: Iterable[Mapping]) -> list[dict]:
    if not isinstance(query, str):
        raise TypeError("query must be a string")
    tokens = _oracle_query_tokens(query)
    proposals = []
    for record in identities:
        if not isinstance(record, Mapping):
            raise TypeError("identity must be a mapping")
        for field in ("product_key", "name"):
            if not isinstance(record.get(field), str):
                raise TypeError(f"identity {field} must be a string")
            if not record[field].strip():
                raise ValueError(f"identity {field} must be nonempty")
        aliases = record.get("aliases", ())
        if not isinstance(aliases, (list, tuple)):
            raise TypeError("aliases must be a list or tuple of sourced strings")
        if any(not isinstance(alias, str) for alias in aliases):
            raise TypeError("aliases must contain strings")
        if any(not normalize(alias) for alias in aliases) or not normalize(record["name"]):
            raise ValueError("identity names and aliases must contain tokens")
        for source_kind, source in [("name", record["name"]), *[
            ("alias", alias) for alias in aliases
        ]]:
            expected = normalize(source).split()
            for index in range(len(tokens) - len(expected) + 1):
                span = tokens[index:index + len(expected)]
                words = [token[0] for token in span]
                match = _oracle_match(words, expected)
                if match is None:
                    continue
                mechanism, correction, direction = match
                start, end = span[0][1], span[-1][2]
                matched = query[start:end]
                if mechanism == "exact" and matched != source:
                    mechanism = "normalization"
                proposals.append({
                    "product_key": record["product_key"],
                    "name": record["name"],
                    "start": start,
                    "end": end,
                    "matched": matched,
                    "source_name": source,
                    "source_kind": source_kind,
                    "mechanism": mechanism,
                    "evidence": {
                        "normalized_query": " ".join(words),
                        "normalized_identity": " ".join(expected),
                        "identity_tokens": len(expected),
                        "identity_characters": sum(map(len, expected)),
                        "transliteration_direction": direction,
                        "correction": correction,
                    },
                })
    # Keep the strongest explanation for each identity occurrence. Multiple
    # occurrences remain separate so callers can preserve clause polarity.
    unique = {}
    for candidate in sorted(proposals, key=_oracle_order):
        key = (candidate["product_key"], candidate["start"], candidate["end"])
        unique.setdefault(key, candidate)
    return list(unique.values())


_real_transliterate = transliterate


def _control_inputs(identities):
    """Every (query, records) input exercised by the original controls above."""
    aliased = deepcopy(identities)
    aliased[1]["aliases"] = ["скад"]
    aliased[2]["aliases"] = ["скад кристалл"]
    ranked = [
        {"product_key": "corrected", "name": "Veeam Backup Enterprise"},
        {"product_key": "exact", "name": "Veaem Backup Enterprise",
         "aliases": ["Veaem Backup Enterprise", "veaem backup enterprise"]},
    ]
    suite = "не исторический комплект; нужен Исторический Комплект"
    ordered = identities[1:] + [
        {"product_key": "another", "name": "SCAD Кристалл",
         "aliases": ["SCAD Kristall", "scad kristall"], "metadata": {"source": ["kept"]}},
    ]
    astra = "нужна atsra linux special edition"
    cases = [
        (astra, identities), (astra, identities[1:]), (astra, []),
        ("скад кристалл", aliased), ("скад кристалл", identities),
        ("Veaem Backup Enterprise", ranked),
        ("atsra linux special edition 2099 unknown plan", identities),
        (suite, [{"product_key": "suite", "name": "Current Suite",
                  "aliases": ["Исторический Комплект"]}]),
        (suite, [{"product_key": "suite", "name": "Current Suite"}]),
    ]
    cases += [(query, identities) for query in (
        "scad kristall", "SCAD dekor",
        "atsra linux professional edition", "atsra linux special edtion",
        "atsra linux speical edition", "axxxra linux special edition",
        "atraa linux special edition", "atsra linux special editionplus",
        "atsra linuxspecial edition", "xatsrax linux special edition",
    )]
    veeam = [{"product_key": "veeam", "name": "Veeam Backup Enterprise"}]
    cases += [(query, veeam) for query in (
        "Veeam Backup Enterprise", "veeam backup enterprise", "vee\u0430m backup enterprise",
        "veaem backup enterprise", "veem backup enterprise", "veeamx backup enterprise",
    )]
    v2024 = [{"product_key": "v2024", "name": "Veeam Backup Enterprise 2024"}]
    cases += [(query, v2024) for query in (
        "Veaem Backup Ultimate", "Veaem Backup Enterprise 2099",
        "Veaem Backup Enterprise 2025", "Veaem Backup Enterprise 2024.1",
        "Veaem Backup Enterprise 20..24", "Veaem Backup Enterprise -2024",
    )]
    cases += [(query, [{"product_key": "o", "name": "Orion Suite 5.0"}]) for query in (
        "Orino Suite 5.1", "Orino Suite 5..0", "Orino Suite 5.0.1", "Orino Suite 50",
    )]
    cases += [(query, [{"product_key": "unicode", "name": name}]) for query, name in (
        ("🙂 купить Ａｓｔｒａ—Linux Special Edition!", "Astra Linux Special Edition"),
        ("нет Cafe\u0301 Suite, нужен другой", "Café Suite"),
        ("до oﬃce Suite после", "office Suite"),
        ("до И\u0306ота Suite после", "Йота Suite"),
        ("до Suite все\u0308 после", "Suite всё"),
        ("до CSP5,0 после", "CSP 5.0"),
    )]
    cases += [("scad kristall", list(order)) for order in permutations(ordered)]
    cases += [(query, identities + [{"product_key": "brand", "name": "Veeam"}])
              for query in ("Veaem", "xSCADx", "astra", "", "!!!")]
    return cases


_MALFORMED = [
    (None, []), ("x", [None]), ("x", [{"name": "x"}]),
    ("x", [{"product_key": "", "name": "x"}]),
    ("x", [{"product_key": "x", "name": "!!!"}]),
    ("x", [{"product_key": "x", "name": "x", "aliases": "x"}]),
    ("x", [{"product_key": "x", "name": "x", "aliases": [None]}]),
    ("x", [{"product_key": "x", "name": "x", "aliases": [""]}]),
    ("", [{"product_key": "x", "name": "x"}, {"product_key": "y", "name": "!!!"}]),
    ("atsra linux special edition", [
        {"product_key": "astra", "name": "Astra Linux Special Edition"}, 7]),
]


def test_matches_pre_change_oracle_on_original_controls(identities):
    cases = _control_inputs(identities)
    assert len(cases) == 70
    for query, records in cases:
        before = deepcopy(records)
        assert candidate_identities(query, records) == _oracle_candidate_identities(
            query, records), query
        assert records == before
    for query, records in _MALFORMED:
        errors = []
        for helper in (candidate_identities, _oracle_candidate_identities):
            with pytest.raises((TypeError, ValueError)) as caught:
                helper(query, iter(deepcopy(records)))
            errors.append((type(caught.value), str(caught.value)))
        assert errors[0] == errors[1], (query, records)


_BRANDS = ("Orbita", "Veeam", "Astra", "Kaspersky", "Zabbix", "Bitrix", "Rosa", "SCAD",
           "Атлас", "Гарант", "Мегаплан", "Ярус", "Кедр", "Скайдо")
_WORDS = ("Linux", "Backup", "Server", "Special", "Edition", "Enterprise", "Suite", "Cloud",
          "Office", "Сервер", "Облако", "Защита", "Стандарт", "Всё")
_QUALIFIERS = ("2024", "2025", "5.0", "12.1", "SE", "Pro", "Plus")
_FILLERS = ("нужна", "нужен", "не", "без", "и", "для", "купить", "лицензия", "на", "2",
            "года", "срочно", "!", "?", "🙂", "x", "2099", "—")
_DIRECTIONS = ("ru_to_en", "en_to_ru")


def _edit(rng, word, count=1):
    """Apply random transposition/deletion/insertion/substitution edits."""
    for _ in range(count):
        if len(word) < 2:
            return word + rng.choice("xя")
        index = rng.randrange(len(word) - 1)
        letter = rng.choice("абвгдеклмнорст" if re.search("[а-яё]", word.lower())
                            else "abcdeklmnorst")
        word = rng.choice((
            word[:index] + word[index + 1] + word[index] + word[index + 2:],
            word[:index] + word[index + 1:],
            word[:index] + letter + word[index:],
            word[:index] + letter + word[index + 1:],
        ))
    return word


def _unicode_noise(rng, text):
    """Fullwidth letters, combining marks, ligatures and separator variants."""
    return rng.choice((
        lambda: "".join(chr(ord(char) + 0xFEE0) if char.isascii() and char.isalpha()
                        and rng.random() < 0.5 else char for char in text),
        lambda: text.replace("e", "e\u0301", 1).replace("ё", "е\u0308"),
        lambda: text.replace("ffi", "ﬃ").replace("fi", "ﬁ").replace("й", "и\u0306"),
        lambda: text.replace(".", ",").replace(" ", "\u00a0", 1),
    ))()


def _mention(rng, source):
    words = source.split()
    if rng.random() < 0.2:
        words = transliterate(source, rng.choice(_DIRECTIONS)).split()
    roll = rng.random()
    if roll < 0.35:
        words[0] = _edit(rng, words[0])
    elif roll < 0.45:
        words[0] = _edit(rng, words[0], 2)
    elif roll < 0.55 and len(words) > 1:
        index = rng.randrange(1, len(words))
        words[index] = _edit(rng, words[index])
    if rng.random() < 0.3:
        words = [word.upper() if rng.random() < 0.5 else word.lower() for word in words]
    text = rng.choice((" ", " ", " ", "—", ", ", " - ", "  ")).join(words)
    return _unicode_noise(rng, text) if rng.random() < 0.25 else text


def _novel_pool(rng):
    pool = [
        {"product_key": "numeric", "name": "2024 Office Suite"},
        {"product_key": "single", "name": "Veeam"},
        {"product_key": "short", "name": "Rosa Linux", "aliases": ("Роса Линукс",)},
    ]
    while len(pool) < 40:
        words = [rng.choice(_BRANDS), *rng.sample(_WORDS, rng.randint(0, 3))]
        if rng.random() < 0.35:
            words.append(rng.choice(_QUALIFIERS))
        name = " ".join(words)
        aliases = []
        if rng.random() < 0.3:
            aliases.append(transliterate(name, rng.choice(_DIRECTIONS)))
        if len(words) > 2 and rng.random() < 0.3:
            aliases.append(" ".join(words[:2]))
        if rng.random() < 0.1:
            aliases.append(name)
        # Some keys repeat, so several records can explain one product.
        record = {"product_key": f"n{len(pool) % 31}", "name": name}
        if aliases:
            record["aliases"] = rng.choice((aliases, tuple(aliases)))
        pool.append(record)
    return pool


def _novel_cases(count, seed=1513):
    rng = random.Random(seed)
    pool = _novel_pool(rng)
    for _ in range(count):
        mentioned = rng.sample(pool, rng.randint(1, 3))
        parts = []
        for record in mentioned:
            source = rng.choice([record["name"], *record.get("aliases", ())])
            mention = _mention(rng, source)
            parts += [*rng.sample(_FILLERS, rng.randint(0, 3)), mention]
            if rng.random() < 0.25:
                # The same identity again under the opposite clause polarity.
                parts += ["не", mention if rng.random() < 0.5 else _mention(rng, source)]
        parts += rng.sample(_FILLERS, rng.randint(0, 2))
        records = rng.sample(pool, rng.randint(5, len(pool)))
        if rng.random() < 0.8:
            records += [record for record in mentioned if record not in records]
        rng.shuffle(records)
        yield " ".join(parts), records


def test_matches_pre_change_oracle_on_seeded_novel_cases():
    mechanisms, matched, repeated, translit_typos = set(), 0, 0, 0
    cases = list(_novel_cases(150))
    for query, records in cases:
        before = deepcopy(records)
        result = candidate_identities(query, records)
        assert result == _oracle_candidate_identities(query, records), query
        assert records == before
        mechanisms |= {row["mechanism"] for row in result}
        matched += bool(result)
        keys = [row["product_key"] for row in result]
        repeated += len(keys) != len(set(keys))
        translit_typos += any(
            row["evidence"]["correction"].get("transliteration_used") for row in result)
    # The seeded cases exercise every mechanism, misses, repeats and translit typos.
    assert mechanisms == {"exact", "normalization", "translit", "typo"}
    assert 0 < matched < len(cases)
    assert repeated and translit_typos


_CATALOGUE_WORDS = (
    "linux", "backup", "server", "edition", "special", "enterprise", "suite", "office",
    "cloud", "security", "endpoint", "replication", "standard", "professional",
    "антивирус", "сервер", "защита", "офис", "облако", "линукс", "бэкап", "стандарт",
)
_SHORT_QUERY = "нужна atsra linux special edition 2024 и veeam backup на 2 года!"
_LONG_QUERY = 4 * (
    "Ищем лицензии: Astra Linux Special Edition 2024 на 40 рабочих мест, не нужна "
    "veeam backup & replication, нужен виам бэкап и kasperksy endpoint security "
    "для сервера, а также офис и облако; бюджет 2025 год, срок 12 месяцев. "
)


def _representative_catalogue(size=1532, seed=1513):
    """Sourced identities sharing product vocabulary, as a bounded caller set would."""
    rng = random.Random(seed)
    records = [
        {"product_key": "astra-2024", "name": "Astra Linux Special Edition 2024",
         "aliases": ["Астра Линукс Special Edition 2024"]},
        {"product_key": "astra", "name": "Astra Linux Special Edition"},
        {"product_key": "veeam", "name": "Veeam Backup", "aliases": ["Виам Бэкап"]},
        {"product_key": "veeam-br", "name": "Veeam Backup & Replication"},
        {"product_key": "kaspersky", "name": "Kaspersky Endpoint Security"},
    ]
    while len(records) < size:
        latin = rng.random() < 0.5
        alphabet = "abcdefghijklmnopqrstuvwxyz" if latin else "абвгдежзиклмнопрстуфхцчшэюя"
        brand = "".join(rng.choice(alphabet) for _ in range(rng.randint(4, 9)))
        words = [brand.capitalize(), *rng.sample(_CATALOGUE_WORDS, rng.randint(0, 3))]
        if rng.random() < 0.3:
            words.append(rng.choice(("2023", "2024", "2025", "5.0", "12.1", "SE", "Pro")))
        record = {"product_key": f"p{len(records)}", "name": " ".join(words)}
        aliases = []
        if rng.random() < 0.4:
            aliases.append(transliterate(record["name"], "en_to_ru" if latin else "ru_to_en"))
        if len(words) > 2 and rng.random() < 0.2:
            aliases.append(" ".join(words[:2]))
        if aliases:
            record["aliases"] = aliases
        records.append(record)
    return records


def _explain(rows):
    return [(row["product_key"], row["source_name"], row["mechanism"], row["matched"])
            for row in rows]


def test_representative_catalogue_matches_oracle_and_is_materially_faster():
    records = _representative_catalogue()
    assert (len(records), len(_SHORT_QUERY)) == (1532, 64)
    started = time.perf_counter()
    expected = _oracle_candidate_identities(_SHORT_QUERY, records)
    oracle_seconds = time.perf_counter() - started
    identity_module._token_forms_cached.cache_clear()
    durations = []
    for _ in range(3):
        started = time.perf_counter()
        assert candidate_identities(_SHORT_QUERY, records) == expected
        durations.append(time.perf_counter() - started)
    # Exact outranks typo; the longer sourced 2024 identity keeps its qualifier.
    assert _explain(expected) == [
        ("veeam", "Veeam Backup", "normalization", "veeam backup"),
        ("astra-2024", "Astra Linux Special Edition 2024", "typo",
         "atsra linux special edition 2024"),
        ("astra", "Astra Linux Special Edition", "typo", "atsra linux special edition"),
    ]
    # About 90x on the author runner; the bound leaves room for parallel-check noise.
    assert min(durations) * 10 < oracle_seconds, (durations, oracle_seconds)


def test_transliteration_work_is_bounded_by_unique_tokens(monkeypatch):
    calls = []

    def counting(text, direction="ru_to_en"):
        calls.append((text, direction))
        return _real_transliterate(text, direction)

    records = _representative_catalogue()
    monkeypatch.setattr(identity_module, "transliterate", counting)
    monkeypatch.setitem(globals(), "transliterate", counting)
    unique = set(normalize(_LONG_QUERY).split()).union(*(
        normalize(source).split()
        for record in records for source in (record["name"], *record.get("aliases", ()))
    ))
    identity_module._token_forms_cached.cache_clear()
    result = candidate_identities(_LONG_QUERY, records)
    # Each unique query/identity token is transliterated at most once per direction,
    # independent of how many windows and sources compare it.
    assert len(calls) == len(set(calls)) <= 2 * len(unique)
    assert [row["product_key"] for row in result][:4] == ["astra-2024"] * 4
    calls.clear()
    assert candidate_identities(_LONG_QUERY, records) == result
    assert calls == []
    # The pre-change helper repeated this work for every window/source pair.
    subset = records[:200]
    identity_module._token_forms_cached.cache_clear()
    calls.clear()
    result = candidate_identities(_SHORT_QUERY, subset)
    optimized = len(calls)
    calls.clear()
    assert _oracle_candidate_identities(_SHORT_QUERY, subset) == result
    assert optimized * 20 < len(calls), (optimized, len(calls))


def test_long_tokens_are_reused_per_request_without_retention(monkeypatch):
    brand = "Orbita" + "x" * 70
    records = [{"product_key": "long", "name": f"{brand} Suite"}]
    query = f"{brand} Suite и {brand.lower()} suite"
    calls = []

    def counting(text, direction="ru_to_en"):
        calls.append(text)
        return _real_transliterate(text, direction)

    monkeypatch.setattr(identity_module, "transliterate", counting)
    identity_module._token_forms_cached.cache_clear()
    result = candidate_identities(query, records)
    assert result == _oracle_candidate_identities(query, records)
    assert [row["mechanism"] for row in result] == ["exact", "normalization"]
    # Three occurrences of the uncached token share one computation per direction.
    assert calls.count(brand.lower()) == 2
    info = identity_module._token_forms_cached.cache_info()
    assert (info.currsize, info.maxsize) == (2, 32768)


def test_changed_identity_inputs_never_reuse_stale_matches():
    query = "нужна atsra linux special edition и Veeam Backup, не veeam backup enterprise"
    records = [{"product_key": "astra", "name": "Astra Linux Special Edition"}]
    veeam = {"product_key": "veeam", "name": "Veeam Backup"}

    def snapshot():
        return deepcopy([dict(record) for record in records]), deepcopy(veeam)

    def check(make, expected):
        before = snapshot()
        result = candidate_identities(query, make())
        assert result == _oracle_candidate_identities(query, make())
        assert snapshot() == before
        assert _explain(result) == expected

    typo = ("astra", "Astra Linux Special Edition", "typo", "atsra linux special edition")
    check(lambda: records, [typo])
    records[0]["name"] = "Astra Linux Common Edition"
    check(lambda: records, [])
    records[0]["aliases"] = ["atsra linux special edition"]
    check(lambda: records, [
        ("astra", "atsra linux special edition", "exact", "atsra linux special edition"),
    ])
    records[0]["aliases"][0] = "Astra Linux Special Edition"
    records[0]["product_key"] = "astra-renamed"
    check(lambda: records, [("astra-renamed", *typo[1:])])
    records.append(MappingProxyType(veeam))
    exact_veeam = ("veeam", "Veeam Backup", "exact", "Veeam Backup")
    plain_veeam = ("veeam", "Veeam Backup", "normalization", "veeam backup")
    check(lambda: (record for record in records),
          [exact_veeam, plain_veeam, ("astra-renamed", *typo[1:])])
    veeam["name"] = "Veeam Backup Enterprise"
    check(lambda: (record for record in records), [
        ("veeam", "Veeam Backup Enterprise", "normalization", "veeam backup enterprise"),
        ("astra-renamed", *typo[1:]),
    ])
    del records[0]
    veeam["aliases"] = ("Veeam Backup",)
    # The shorter alias still proposes its own spans after the longer full name.
    check(lambda: iter(records), [
        ("veeam", "Veeam Backup Enterprise", "normalization", "veeam backup enterprise"),
        exact_veeam, plain_veeam,
    ])
    records.clear()
    check(lambda: records, [])


def test_fuzzy_position_is_the_first_token_not_a_detected_brand():
    records = [
        {"product_key": "orbita", "name": "Orbita Astra Linux"},
        {"product_key": "numeric", "name": "2024 Office Suite"},
        {"product_key": "mixed", "name": "Office1 Suite Pro"},
    ]
    result = candidate_identities("Obrita Astra Linux", records)
    assert [(row["product_key"], row["evidence"]["correction"]["token_index"],
             row["evidence"]["correction"]["comparison_identity"]) for row in result] == [
        ("orbita", 0, "orbita"),
    ]
    for query in ("Orbita Atsra Linux", "Orbita Astra Lniux", "2042 Office Suite",
                  "2024 Ofifce Suite", "Ofifce1 Suite Pro", "Office1 Siute Pro"):
        assert candidate_identities(query, records) == []
        assert _oracle_candidate_identities(query, records) == []
