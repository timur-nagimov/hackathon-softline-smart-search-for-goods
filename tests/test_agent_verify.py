"""Synthetic verifier controls; no network, feed edits or frozen labels."""

import json
from copy import deepcopy
from pathlib import Path

import pytest

from search.agent.contracts import Constraints, LLMError, LLMResult, TaskRecord
from search.agent.tools import CatalogTools, vendor_matches
from search.agent.verify import verify
from search.feed import parse_feed


def candidate(key, title, vendor="Vendor", **extra):
    return {"product_key": key, "title": title, "vendor": vendor, **extra}


@pytest.fixture(scope="module")
def products():
    return parse_feed(Path(__file__).parent / "fixtures/feed_sample.xml")


@pytest.fixture(scope="module")
def tools(products):
    return CatalogTools(products)


class Judge:
    def __init__(self, irrelevant=(), *, error=False, data=None):
        self.irrelevant = irrelevant
        self.error = error
        self.data = data
        self.calls = []

    def complete_json(self, **kwargs):
        self.calls.append(kwargs)
        if self.error:
            raise LLMError("timeout")
        items = json.loads(kwargs["user"])["candidates"]
        data = (
            self.data
            if self.data is not None
            else {
                "items": [
                    {
                        "product_key": item["product_key"],
                        "relevant": item["product_key"] not in self.irrelevant,
                        "reason": "Не та задача"
                        if item["product_key"] in self.irrelevant
                        else "Подходит",
                    }
                    for item in items
                ]
            }
        )
        return LLMResult(data, "fake", 10, 5, 1.0, False)


def test_a1_excludes_both_kaspersky_families_without_padding():
    record = TaskRecord("защита кроме Kaspersky", "category", vendors_exclude=["Kaspersky"])
    items = [
        candidate("k1", "Kaspersky EDR", "Kaspersky"),
        candidate("dr", "Dr.Web", "Dr.Web"),
        candidate("eset", "ESET", "ESET"),
        candidate("pt", "PT MaxPatrol EPP", "Positive Technologies"),
        candidate("k2", "Kaspersky Small Office", "Kaspersky"),
    ]
    cards, rejected = verify(record, items)
    assert [card.product_key for card in cards] == ["dr", "eset", "pt"]
    assert [(r.product_key, r.reason_code) for r in rejected] == [
        ("k1", "excluded_vendor"),
        ("k2", "excluded_vendor"),
    ]
    assert all(r.reason and any("а" <= c <= "я" for c in r.reason) for r in rejected)


@pytest.mark.parametrize(
    "vendor,excluded,url",
    [
        ("Лаборатория Касперского", "Kaspersky", "https://store.softline.ru/kaspersky/"),
        ("Kaspersky", "Лаборатория Касперского", None),
        ("Программы и лицензии Microsoft Corporation", "Microsoft", None),
        ("Доктор Веб", "Dr.Web", None),
        ("Лаборатория Касперского", "каспер", None),
    ],
)
def test_a1_russian_vendor_and_legal_name_controls(vendor, excluded, url):
    record = TaskRecord("защита", "task", vendors_exclude=[excluded])
    cards, rejected = verify(record, [candidate("v", "Защита", vendor, vendor_url=url)])
    assert not cards
    assert rejected[0].reason_code == "excluded_vendor"


def test_a1_real_catalogue_search_excludes_russian_kaspersky_vendor(tools):
    # Unfiltered real search: the feed names Kaspersky only in Russian.
    items = tools.search_catalog("антивирус", limit=8)
    kaspersky = {i["product_key"] for i in items if vendor_matches(i["vendor"], "Kaspersky")}
    assert {i["vendor"] for i in items if i["product_key"] in kaspersky} == {
        "Лаборатория Касперского"
    }
    # A partner's product on the Kaspersky engine names that brand in its title only.
    powered = next(i for i in items if i["product_key"] == "group:34031")
    assert not vendor_matches(powered["vendor"], "Kaspersky")
    assert "powered by Kaspersky" in powered["title"]
    record = TaskRecord("антивирус кроме Касперского", "category", vendors_exclude=["Kaspersky"])
    cards, rejected = verify(record, items)
    assert {r.product_key for r in rejected if r.reason_code == "excluded_vendor"} == (
        kaspersky | {"group:34031"}
    )
    assert 0 < len(cards) <= 4
    assert not {c.product_key for c in cards} & kaspersky
    assert len({c.product_key for c in cards}) == len(cards)


@pytest.mark.parametrize("excluded", ["Kaspersky", "Лаборатория Касперского", "Касперский"])
@pytest.mark.parametrize("role", ["exact", "analog", "upsell"])
def test_a1_third_party_catalogue_engines_are_excluded(tools, excluded, role):
    # Genuine 2026-11-25 catalogue rows, not fabricated vendor relationships.
    keys = ["group:34031", "group:65615", "group:123659"]
    items = [{**tools.get_product(key), "role_hint": role} for key in keys]
    assert [i["vendor"] for i in items] == ["Смарт-Cофт", "Qbik New Zealand Limited", "Смарт-Cофт"]
    before = deepcopy(items)
    cards, rejected = verify(TaskRecord("защита", "task", vendors_exclude=[excluded]), items)
    assert not cards
    assert [(r.product_key, r.reason_code) for r in rejected] == [
        (key, "excluded_vendor") for key in keys
    ]
    assert all("бренд" in r.reason.casefold() for r in rejected)
    assert items == before


@pytest.mark.parametrize(
    "title,excluded",
    [
        ("NewShield powered by Dr.Web", "Доктор Веб"),
        ("NewShield POWERED BY Лаборатория Касперского Enterprise", "Kaspersky"),
        ("Dr.Web NewShield", "Доктор Веб"),
        ("Northwind Shield powered by Contoso Labs", "Contoso Labs"),
    ],
)
def test_a2_novel_engine_and_leading_brand_use_shared_vendor_identity(title, excluded):
    item = candidate("novel", title, "Independent Supplier")
    cards, rejected = verify(TaskRecord("защита", "task", vendors_exclude=[excluded]), [item])
    assert not cards
    assert rejected[0].reason_code == "excluded_vendor"
    assert "бренд" in rejected[0].reason.casefold()


@pytest.mark.parametrize(
    "title,vendor",
    [
        ("KasperskyLabs Backup", "KasperskyLabs"),
        ("Backup powered by KasperskyLabs", "Other"),
        ("Backup for Kaspersky", "Other"),
        ("Backup compatible with Kaspersky", "Other"),
        ("Бэкап для Лаборатории Касперского", "Other"),
        ("Бэкап, совместимый с Kaspersky", "Other"),
        ("Kaspersky-compatible Backup", "Other"),
        ("Backup for Gateway powered by Kaspersky", "Other"),
        ("Connector integration with Gateway powered by Kaspersky", "Other"),
        ("Backup with Kaspersky integration", "Other"),
    ],
)
def test_a2_brand_references_do_not_certify_producer_or_compatibility(title, vendor):
    item = candidate("backup", title, vendor, role_hint="upsell")
    baseline = verify(TaskRecord("бэкап", "task", constraints=Constraints(os="Linux")), [item])
    result = verify(
        TaskRecord(
            "бэкап", "task", vendors_exclude=["Kaspersky"], constraints=Constraints(os="Linux")
        ),
        [item],
    )
    assert result == baseline
    cards, rejected = result
    assert not rejected and len(cards) == 1
    assert cards[0].checks == {"os": "unknown"}
    assert "Не проверены условия" in " ".join(cards[0].reasons)
    assert "совместимость требует проверки" in " ".join(cards[0].reasons)


@pytest.mark.parametrize(
    "title,excluded",
    [
        ("Kaspersky Endpoint-compatible Backup", "Kaspersky"),
        ("Kaspersky Endpoint Security-compatible Backup", "Kaspersky"),
        ("Kaspersky Endpoint Security совместимый бэкап", "Kaspersky"),
        ("Kaspersky Security Center integration connector", "Kaspersky"),
        ("Microsoft Exchange compatible mail server", "Microsoft"),
        ("Microsoft Exchange совместимый почтовый сервер", "Microsoft"),
        ("Dr.Web Enterprise Security integration connector", "Доктор Веб"),
        ("Contoso Business Suite-compatible Backup", "Contoso"),
    ],
)
def test_a2_complete_product_names_can_be_compatibility_targets(title, excluded):
    item = candidate("reference", title, "Independent Supplier", role_hint="upsell")
    before = deepcopy(item)
    baseline = verify(TaskRecord("бэкап", "task", constraints=Constraints(os="Linux")), [item])
    result = verify(
        TaskRecord(
            "бэкап", "task", vendors_exclude=[excluded], constraints=Constraints(os="Linux")
        ),
        [item],
    )
    assert result == baseline
    assert not result[1] and result[0][0].checks == {"os": "unknown"}
    assert item == before


def test_a2_real_paragon_producer_attribution_overrides_leading_platform_brand(tools):
    items = tools.search_catalog("Microsoft NTFS for Linux by Paragon Software", limit=4)
    item = next(i for i in items if i["product_key"] == "group:5601")
    assert item["title"] == "Microsoft NTFS for Linux by Paragon Software"
    assert item["vendor"] == "Paragon Software Group"
    item["role_hint"] = "analog"
    before = deepcopy(item)
    baseline = verify(TaskRecord("файловая система", "task"), [item])
    result = verify(TaskRecord("файловая система", "task", vendors_exclude=["Microsoft"]), [item])
    assert result == baseline
    assert not result[1] and result[0][0].role == "analog"
    assert item == before


@pytest.mark.parametrize(
    "excluded,engines",
    [
        ("Kaspersky", {"group:34031", "group:65615", "group:123659"}),
        ("Microsoft", set()),
        ("Доктор Веб", set()),
    ],
)
def test_a2_fixture_brand_sweep_adds_only_documented_third_party_engines(tools, excluded, engines):
    items = [tools.get_product(key) for key in tools.catalog]
    expected = engines | {
        item["product_key"] for item in items if vendor_matches(item["vendor"], excluded)
    }
    _, rejected = verify(TaskRecord("каталог", "task", vendors_exclude=[excluded]), items)
    assert {r.product_key for r in rejected if r.reason_code == "excluded_vendor"} == expected


@pytest.mark.parametrize(
    "title,excluded",
    [
        ("Contoso Filesystem for Linux by Independent Supplier", "Contoso"),
        ("Microsoft NTFS for Linux by Доктор Веб", "Microsoft"),
    ],
)
def test_a2_explicit_catalogue_producer_corroborates_reference_identity(title, excluded):
    vendor = "Dr.Web" if "Доктор Веб" in title else "Independent Supplier Group"
    item = candidate("filesystem", title, vendor)
    assert verify(TaskRecord("файловая система", "task", vendors_exclude=[excluded]), [item]) == (
        verify(TaskRecord("файловая система", "task"), [item])
    )


@pytest.mark.parametrize(
    "title",
    [
        "Shield by Independent Supplier powered by Kaspersky",
        "Microsoft NTFS for Linux by Independent Supplier powered by Kaspersky",
        "Shield powered by Kaspersky compatible with Linux",
        "Traffic Inspector Anti-Virus на базе Kaspersky",
        "Traffic Inspector for Windows powered by Kaspersky",
    ],
)
def test_a2_explicit_engine_survives_producer_and_platform_context(title):
    item = candidate("engine", title, "Independent Supplier")
    cards, rejected = verify(TaskRecord("защита", "task", vendors_exclude=["Kaspersky"]), [item])
    assert not cards and rejected[0].reason_code == "excluded_vendor"


def test_a2_only_selected_sku_title_contributes_engine_identity():
    record = TaskRecord("защита", "task", vendors_exclude=["Kaspersky"])
    item = candidate(
        "suite",
        "Independent Shield",
        selected_sku="engine",
        variants=[
            {"sku": "engine", "name": "Independent Shield powered by Kaspersky"},
            {"sku": "standalone", "name": "Independent Shield Standalone"},
        ],
    )
    before = deepcopy(item)
    cards, rejected = verify(record, [item])
    assert not cards and rejected[0].reason_code == "excluded_vendor"
    assert item == before
    item["selected_sku"] = "standalone"
    cards, rejected = verify(record, [item])
    assert not rejected and cards[0].selected_sku == "standalone"
    item.pop("selected_sku")
    assert not verify(record, [item])[1]


def test_core_padding_is_rejected_as_irrelevant_never_shown(tools):
    items = tools.search_catalog("qzxvplm123", limit=4)
    assert items and all(i["relevant"] is False for i in items)
    cards, rejected = verify(TaskRecord("qzxvplm123", "nonsense"), items)
    assert not cards
    assert [(r.product_key, r.reason_code) for r in rejected] == [
        (i["product_key"], "irrelevant") for i in items
    ]
    assert "заполнения" in rejected[0].reason
    # Items without the core flag (analogs, upsell) are not treated as padding.
    flagless = [candidate("a", "Аналог", role_hint="analog")]
    assert [c.product_key for c in verify(TaskRecord("x", "task"), flagless)[0]] == ["a"]


def test_a1_vendor_inclusion_applies_to_exact_and_exclusion_to_every_role():
    record = TaskRecord(
        "защита",
        "category",
        category="защита",
        vendors_include=["Dr.Web"],
        vendors_exclude=["Kaspersky"],
    )
    items = [
        candidate("wrong", "защита", "ESET"),
        candidate("analog", "защита", "ESET", role_hint="analog"),
        candidate("up", "защита", "Kaspersky", role_hint="upsell"),
        candidate("ok", "защита", "Доктор Веб"),
    ]
    cards, rejected = verify(record, items)
    assert [c.product_key for c in cards] == ["analog", "ok"]
    assert [(r.product_key, r.reason_code) for r in rejected] == [
        ("wrong", "excluded_vendor"),
        ("up", "excluded_vendor"),
    ]


def test_a1_four_depo_configurations_collapse_without_losing_other_models():
    items = [
        candidate(str(i), "Rack-сервер DEPO Storm 3470E2A " + config, "DEPO")
        for i, config in enumerate(
            [
                "Intel Xeon Silver 4310 RAM 32GB SSD 1TB SKU 001",
                "Xeon Gold 5318 64 GB HDD 2TB SKU 002",
                "CPU 2x EPYC 128ГБ NVMe 4ТБ артикул X",
                "256 GB RAM, SSD 8TB SKU 004",
            ]
        )
    ]
    items += [
        candidate("d", "Rack-сервер DEPO Storm 3480E2A", "DEPO"),
        candidate("h", "HPE ProLiant DL380 Gen11", "HPE"),
    ]
    cards, rejected = verify(TaskRecord("сервер", "category", category="сервер"), items)
    assert [c.product_key for c in cards] == ["0", "d", "h"]
    assert [r.reason_code for r in rejected] == ["duplicate_family"] * 3


def test_a1_explicit_family_and_repeated_identity_cannot_make_extra_cards():
    items = [
        candidate("1", "Модель A", family_key="series-7"),
        candidate("2", "Модель B", family_key="series-7"),
        candidate("1", "Совершенно другое имя"),
        candidate("3", "Серия 8"),
    ]
    cards, rejected = verify(TaskRecord("оборудование", "category"), items)
    assert [c.product_key for c in cards] == ["1", "3"]
    assert [r.reason_code for r in rejected] == ["duplicate_family"] * 2


def test_a1_component_names_and_manufacturers_at_start_keep_model_identity():
    items = [
        candidate("s1", "SSD Samsung 990 PRO 1 TB", "Samsung"),
        candidate("s2", "SSD Samsung 990 PRO 2 TB", "Samsung"),
        candidate("s3", "SSD Samsung 980 PRO 1 TB", "Samsung"),
        candidate("i1", "Intel NUC 12 Pro 16 GB", "Intel"),
        candidate("i2", "Intel NUC 13 Pro 32 GB", "Intel"),
    ]
    cards, rejected = verify(TaskRecord("оборудование", "category"), items, max_cards=5)
    assert [c.product_key for c in cards] == ["s1", "s3", "i1", "i2"]
    assert [(r.product_key, r.reason_code) for r in rejected] == [("s2", "duplicate_family")]


def test_a1_known_sku_suffixes_are_removed_without_erasing_model_numbers():
    items = [
        candidate("1", "DEPO Storm 3470E2A-467607", "DEPO", sku="467607"),
        candidate("2", "DEPO Storm 3470E2A (467608)", "DEPO", selected_sku="467608"),
        candidate("3", "DEPO Storm 3480E2A", "DEPO"),
    ]
    cards, rejected = verify(TaskRecord("сервер", "category"), items)
    assert [c.product_key for c in cards] == ["1", "3"]
    assert [(r.product_key, r.reason_code) for r in rejected] == [("2", "duplicate_family")]


def test_a1_real_inferit_slash_configurations_collapse_to_one_model(tools):
    # Review T-1516: R1G3D32/2x4314/2x16GB/... and R1G3D32/4314/1x16GB/... are one model.
    items = tools.search_catalog("INFERIT RS108", limit=4)
    first, second = "ifs-00886-542031", "ifs-00888-542032"
    assert [first in items[0]["product_key"], second in items[1]["product_key"]] == [True, True]
    record = TaskRecord("INFERIT RS108", "product", family="INFERIT RS108")
    cards, rejected = verify(record, items)
    assert [(c.title.split("/")[0], c.role) for c in cards] == [
        ("Сервер INFERIT RS108 R1G3D32", "exact"),
        ("Сервер INFERIT RS108 R1G2D24", "exact"),
        ("Сервер INFERIT RS212 R1G3D32", "analog"),
    ]
    assert [(r.reason_code, second in r.product_key) for r in rejected] == [
        ("duplicate_family", True)
    ]


def test_a1_every_real_inferit_server_keeps_its_model_code(products):
    servers = [candidate(p.product_key, p.name, p.vendor) for p in products if "INFERIT" in p.name]
    assert len(servers) == 7
    cards, rejected = verify(TaskRecord("сервер INFERIT", "category"), servers, max_cards=7)
    models = {s["title"].split("/")[0] for s in servers}
    assert len(models) == 5
    assert {c.title.split("/")[0] for c in cards} == models and len(cards) == 5
    assert [r.reason_code for r in rejected] == ["duplicate_family"] * 2


def test_a1_multiplied_configurations_collapse_but_slash_model_names_stay():
    items = [
        candidate("r740a", "DELL PowerEdge R740 2x16GB 2x480GB", "Dell"),
        candidate("r740b", "DELL PowerEdge R740 2x32GB 4x960GB", "Dell"),
        candidate("r740c", "DELL PowerEdge R740 2х Xeon 4210 1х 64ГБ", "Dell"),
        candidate("r750", "DELL PowerEdge R750 2x16GB 2x480GB", "Dell"),
        candidate("msl18", "HPE Storage MSL 1/8 Gen3 Tape Autoloader", "HPE"),
        candidate("msl224", "HPE Storage MSL 2/24 Gen3 Tape Library", "HPE"),
        candidate("lte", "3G/LTE-роутер TP-LINK TL-MR3020", "TP-LINK"),
        candidate("5800", "Процессор AMD Ryzen 7 5800X3D BOX", "AMD"),
        candidate("7800", "Процессор AMD Ryzen 7 7800X3D BOX", "AMD"),
    ]
    cards, rejected = verify(TaskRecord("оборудование", "category"), items, max_cards=9)
    assert [c.product_key for c in cards] == [
        "r740a",
        "r750",
        "msl18",
        "msl224",
        "lte",
        "5800",
        "7800",
    ]
    assert [(r.product_key, r.reason_code) for r in rejected] == [
        ("r740b", "duplicate_family"),
        ("r740c", "duplicate_family"),
    ]


@pytest.mark.parametrize(
    "suffix",
    [
        "дополнительный пользователь",
        "расширение",
        "add-on",
        "extension",
        "техническая поддержка",
        "продление",
        "Renewal",
    ],
)
def test_a2_anydesk_base_rejects_addons(suffix):
    record = TaskRecord("AnyDesk Standard лицензия", "product", family="AnyDesk")
    cards, rejected = verify(record, [candidate("a", "AnyDesk " + suffix)])
    assert not cards
    assert rejected[0].reason_code == "addon_not_base"


def test_a2_category_addon_is_checked_but_requested_renewal_is_allowed():
    item = candidate("a", "AnyDesk Standard", category=["Софт", "Дополнительные лицензии"])
    assert verify(TaskRecord("AnyDesk Standard лицензия", "product"), [item])[1][0].reason_code == (
        "addon_not_base"
    )
    record = TaskRecord(
        "AnyDesk продление",
        "product",
        family="AnyDesk",
        constraints=Constraints(license_type="renewal"),
    )
    cards, rejected = verify(
        record, [candidate("b", "AnyDesk Standard продление", checks={"license_type": "match"})]
    )
    assert len(cards) == 1 and not rejected
    assert "Не проверены" not in " ".join(cards[0].reasons)
    addon_record = TaskRecord("AnyDesk дополнительный пользователь", "product")
    assert len(verify(addon_record, [item])[0]) == 1


@pytest.mark.parametrize(
    "query", ["AnyDesk без дополнительных лицензий", "AnyDesk не техническая поддержка"]
)
def test_a2_negated_addon_request_still_requires_base_licence(query):
    cards, rejected = verify(
        TaskRecord(query, "product"), [candidate("1", "AnyDesk дополнительный пользователь")]
    )
    assert not cards and rejected[0].reason_code == "addon_not_base"


@pytest.mark.parametrize(
    "query",
    [
        "AnyDesk Standard base licence with Windows support",
        "AnyDesk Standard licence that supports Linux",
        "AnyDesk Standard with support for Astra Linux",
        "AnyDesk Standard macOS support",
        "AnyDesk Standard licence without support",
    ],
)
def test_a2_platform_support_wording_is_not_a_support_service_request(query):
    # Review T-1516: OS support describes the base product; it does not ask for a service.
    record = TaskRecord(
        query,
        "product",
        family="AnyDesk",
        constraints=Constraints(os="Windows", license_type="new"),
    )
    support = candidate(
        "support-only",
        "AnyDesk техническая поддержка",
        "AnyDesk",
        checks={"os": "match", "license_type": "unknown"},
    )
    base = candidate("base", "AnyDesk Standard", "AnyDesk", checks={"os": "match"})
    cards, rejected = verify(record, [support, base])
    assert [(r.product_key, r.reason_code) for r in rejected] == [
        ("support-only", "addon_not_base")
    ]
    assert [(c.product_key, c.role) for c in cards] == [("base", "exact")]


@pytest.mark.parametrize(
    "query",
    [
        "AnyDesk Standard с технической поддержкой",
        "AnyDesk Standard лицензия, включая техподдержку",
        "AnyDesk Standard including technical support",
        "AnyDesk Standard licence, support included",
    ],
)
def test_a2_support_included_in_request_does_not_permit_support_only_sku(query):
    support = candidate("support-only", "AnyDesk техническая поддержка", "AnyDesk")
    base = candidate("base", "AnyDesk Standard", "AnyDesk")
    cards, rejected = verify(TaskRecord(query, "product", family="AnyDesk"), [support, base])
    assert [(r.product_key, r.reason_code) for r in rejected] == [
        ("support-only", "addon_not_base")
    ]
    assert [(c.product_key, c.role) for c in cards] == [("base", "exact")]


@pytest.mark.parametrize(
    "title",
    [
        "AnyDesk Standard, 1 год, с технической поддержкой",
        "AnyDesk Standard лицензия со стандартной техподдержкой",
        "AnyDesk Standard licence with 12 months technical support",
        "AnyDesk Standard (support included)",
    ],
)
def test_a2_base_product_with_included_support_is_not_an_addon(title):
    record = TaskRecord("AnyDesk Standard лицензия", "product", family="AnyDesk")
    described = candidate(
        "d", "AnyDesk Standard", "AnyDesk", description="Техническая поддержка и продление"
    )
    cards, rejected = verify(record, [candidate("b", title, "AnyDesk"), described])
    assert not rejected
    assert [(c.product_key, c.role) for c in cards] == [("b", "exact"), ("d", "exact")]


@pytest.mark.parametrize(
    "query",
    [
        "AnyDesk technical support for Windows",
        "AnyDesk support",
        "техподдержка AnyDesk",
        "AnyDesk техническая поддержка Windows",
    ],
)
def test_a2_explicit_support_service_request_allows_support_product(query):
    item = candidate("s", "AnyDesk техническая поддержка", "AnyDesk")
    cards, rejected = verify(TaskRecord(query, "product", family="AnyDesk"), [item])
    assert [c.product_key for c in cards] == ["s"] and not rejected


def test_a2_platform_support_in_title_is_not_an_addon():
    item = candidate("w", "GO-Global Host with Windows Server support", "GraphOn")
    cards, rejected = verify(TaskRecord("GO-Global Host", "product"), [item])
    assert [c.product_key for c in cards] == ["w"] and not rejected


@pytest.mark.parametrize(
    "query,family",
    [
        ("GraphOn GO-Global for Windows", "GraphOn GO-Global"),
        ("Red Hat High Availability", "Red Hat High Availability"),
    ],
)
def test_a2_real_system_extensions_category_is_not_an_addon(tools, query, family):
    items = tools.search_catalog(query, limit=4)
    assert items[0]["category"][-1] == "Расширения системы"
    cards, rejected = verify(TaskRecord(query, "product", family=family), items)
    assert cards and cards[0].product_key == items[0]["product_key"]
    assert cards[0].role == "exact"
    assert "addon_not_base" not in {r.reason_code for r in rejected}
    # A real support service in the same catalogue is still not a base licence.
    service = tools.search_catalog("Сертификат на техническую поддержку Microsoft", limit=1)
    assert service[0]["category"][-1] == "Техническая поддержка программного обеспечения"
    office = TaskRecord("Microsoft Office", "product", family="Microsoft Office")
    assert verify(office, service)[1][0].reason_code == "addon_not_base"


@pytest.mark.parametrize(
    "check,code",
    [
        ("edition", "wrong_edition"),
        ("version", "wrong_version"),
        ("os", "wrong_platform"),
        ("users", "constraint_conflict"),
        ("devices", "constraint_conflict"),
        ("duration", "constraint_conflict"),
        ("duration_months", "constraint_conflict"),
        ("license_type", "constraint_conflict"),
        ("budget_rub", "constraint_conflict"),
    ],
)
def test_a2_every_conflicting_check_rejected_for_all_roles(check, code):
    items = [
        candidate(role, "AnyDesk " + role, role_hint=role, checks={check: "conflict"})
        for role in ("exact", "analog", "upsell")
    ]
    cards, rejected = verify(TaskRecord("AnyDesk", "product", family="AnyDesk"), items)
    assert not cards
    assert [r.reason_code for r in rejected] == [code] * 3


def test_a2_core_year_conflict_has_russian_reason():
    item = candidate("y", "Продукт 2023", checks={"year": "conflict"})
    rejected = verify(TaskRecord("продукт 2025", "product"), [item])[1]
    assert rejected[0].reason_code == "constraint_conflict"
    assert rejected[0].reason == "Не выполнено условие: год выпуска."


@pytest.mark.parametrize(
    "price,currency,expected",
    [
        (7311, "RUB", "conflict"),
        (7310, "RUR", "match"),
        (7309.99, "rub", "match"),
        ("7 310,01", "RUB", "conflict"),
        ("7\u00a0310,00", "RUR", "match"),
        (None, "RUB", "unknown"),
        (0, "RUB", "unknown"),
        (-1, "RUB", "unknown"),
        ("NaN", "RUB", "unknown"),
        ("Infinity", "RUB", "unknown"),
        (True, "RUB", "unknown"),
        ("по запросу", "RUB", "unknown"),
        (1, "EUR", "unknown"),
        (7311, None, "unknown"),
        (7300, "", "unknown"),
    ],
)
def test_a2_novel_budget_boundary_currency_and_unknown_controls(price, currency, expected):
    record = TaskRecord(
        "Резервное копирование до 7310 рублей", "task", constraints=Constraints(budget_rub=7310)
    )
    item = candidate("b", "Бэкап", price=price, currency=currency, checks={"budget_rub": "match"})
    cards, rejected = verify(record, [item])
    if expected == "conflict":
        assert not cards and rejected[0].reason_code == "constraint_conflict"
        assert "бюджет" in rejected[0].reason
    else:
        assert not rejected and cards[0].checks["budget_rub"] == expected
        assert ("бюджет в рублях" in " ".join(cards[0].reasons)) == (expected == "unknown")


def test_a2_minimum_price_does_not_confirm_selected_sku_budget():
    record = TaskRecord("офис", "category", constraints=Constraints(budget_rub=10000))
    card = verify(record, [candidate("1", "Офис", min_price=500, currency="RUB")])[0][0]
    assert card.checks["budget_rub"] == "unknown"
    assert "бюджет" in " ".join(card.reasons)


def test_a2_unknown_required_attributes_disclosed_without_confirmed_fulfillment():
    record = TaskRecord(
        "AnyDesk",
        "product",
        family="AnyDesk",
        edition="Standard",
        version="9",
        constraints=Constraints(
            users=13,
            devices=17,
            duration_months=24,
            os="Linux",
            license_type="new",
            budget_rub=9000,
        ),
    )
    item = candidate(
        "a", "AnyDesk Standard", checks={"os": "unknown"}, reason="Все условия подтверждены"
    )
    card = verify(record, [item])[0][0]
    assert card.role == "analog"
    assert set(card.checks.values()) == {"unknown"}
    assert set(card.checks) == {
        "edition",
        "version",
        "users",
        "devices",
        "duration_months",
        "os",
        "license_type",
        "budget_rub",
    }
    reason = " ".join(card.reasons)
    assert "Не проверены условия" in reason
    assert "Все условия подтверждены" not in reason
    for label in [
        "редакция",
        "версия",
        "пользователей",
        "устройств",
        "срок",
        "операционная",
        "бюджет",
    ]:
        assert label in reason


def test_a2_role_limits_family_intent_and_selected_metadata_survive():
    items = [
        candidate(
            str(i),
            "Защита " + str(i),
            category="Антивирусы",
            sku="s" + str(i),
            price=123.5,
            currency="RUB",
            url="https://example.test/" + str(i),
        )
        for i in range(6)
    ]
    items[3]["role_hint"] = "upsell"
    record = TaskRecord("антивирус", "category", category="антивирус")
    before = deepcopy(items)
    cards, rejected = verify(record, items)
    assert len(cards) == 4 and not rejected
    assert [c.role for c in cards] == ["exact", "exact", "analog", "upsell"]
    assert cards[0].selected_sku == "s0" and cards[0].price == "123.5"
    assert cards[0].url == items[0]["url"]
    assert items == before
    json.dumps([c.to_dict() for c in cards], allow_nan=False)
    assert [c.role for c in verify(record, items, max_cards=2, max_exact=0)[0]] == ["analog"] * 2


def test_a2_role_hint_cannot_turn_different_family_into_exact():
    record = TaskRecord("AnyDesk", "product", family="AnyDesk")
    cards, _ = verify(
        record, [candidate("r", "RuDesktop", role_hint="exact"), candidate("a", "AnyDesk Standard")]
    )
    assert [c.role for c in cards] == ["analog", "exact"]


def test_a2_judge_once_after_checks_before_card_cap_and_never_resurrects_rejections():
    record = TaskRecord("защита", "task", vendors_exclude=["Kaspersky"])
    items = [candidate("bad", "Kaspersky", "Kaspersky")]
    items += [candidate(str(i), "Семейство " + str(i)) for i in range(6)]
    judge = Judge(irrelevant={"1", "2"})
    cards, rejected = verify(record, items, provider=judge)
    assert [c.product_key for c in cards] == ["0", "3", "4", "5"]
    assert [(r.product_key, r.reason_code) for r in rejected] == [
        ("bad", "excluded_vendor"),
        ("1", "irrelevant"),
        ("2", "irrelevant"),
    ]
    assert len(judge.calls) == 1
    request = judge.calls[0]
    assert request["timeout_s"] == 3.0
    payload = json.loads(request["user"])
    assert payload["task"] == record.to_dict()
    assert len(payload["candidates"]) == 6
    assert "bad" not in {i["product_key"] for i in payload["candidates"]}
    assert request["schema"]["properties"]["items"]["items"]["required"] == [
        "product_key",
        "relevant",
        "reason",
    ]


def test_a2_judge_sees_compact_real_search_items(tools):
    items = tools.search_catalog("антивирус", limit=4)
    assert all("variants" in i or "score_components" in i for i in items)
    judge = Judge(irrelevant={items[1]["product_key"]})
    cards, rejected = verify(TaskRecord("антивирус", "category"), items, provider=judge)
    sent = json.loads(judge.calls[0]["user"])["candidates"]
    assert [s["product_key"] for s in sent] == [i["product_key"] for i in items]
    assert all(
        set(s) <= {"product_key", "title", "vendor", "category", "section", "role_hint", "checks"}
        for s in sent
    )
    assert sent[0]["title"] == items[0]["title"] and sent[0]["vendor"] == items[0]["vendor"]
    assert sent[0]["category"] == " ".join(items[0]["category"])
    assert [(r.product_key, r.reason_code) for r in rejected] == [
        (items[1]["product_key"], "irrelevant")
    ]
    assert items[1]["product_key"] not in {c.product_key for c in cards}


def test_a2_raising_judge_changes_nothing_and_empty_list_does_not_call():
    record = TaskRecord("защита", "category")
    items = [candidate("1", "Защита")]
    judge = Judge(error=True)
    assert verify(record, items, provider=judge) == verify(record, items)
    assert len(judge.calls) == 1
    assert verify(record, [], provider=judge) == ([], [])
    assert len(judge.calls) == 1


@pytest.mark.parametrize(
    "data",
    [
        {},
        {"items": []},
        {"items": "bad"},
        {"items": [{"product_key": "1", "relevant": "false", "reason": "Нет"}]},
        {"items": [{"product_key": "unknown", "relevant": False, "reason": "Нет"}]},
        {"items": [{"product_key": "1", "relevant": False}]},
        {"items": [{"product_key": "1", "relevant": False, "reason": "Нет", "extra": 1}]},
    ],
)
def test_a2_malformed_judge_answer_is_ignored(data):
    record = TaskRecord("запрос", "task")
    items = [candidate("1", "Семейство")]
    assert verify(record, items, provider=Judge(data=data)) == verify(record, items)


def test_a2_no_padding_when_judge_rejects_everything():
    items = [candidate("1", "Семейство A"), candidate("2", "Семейство B")]
    cards, rejected = verify(TaskRecord("защита", "task"), items, provider=Judge(["1", "2"]))
    assert not cards and len(rejected) == 2


@pytest.mark.parametrize("kwargs", [{"max_cards": -1}, {"max_exact": -1}])
def test_invalid_limits_raise(kwargs):
    with pytest.raises(ValueError, match="nonnegative"):
        verify(TaskRecord("запрос", "task"), [], **kwargs)
