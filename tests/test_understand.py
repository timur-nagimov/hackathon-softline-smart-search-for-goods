"""Runtime acceptance checks using an explicitly synthetic, scoped mini-catalogue."""

from copy import deepcopy
from pathlib import Path

import pytest
import yaml
from lxml import etree

from search.knowledge import load_knowledge
from search.models import Product, QueryUnderstanding
from search.understand import understand


@pytest.fixture
def products():
    # Real documented organiser keys; synthetic product payloads, no stock/price claims.
    return [
        Product("group:121231", "Astra Linux Special Edition", "Астра"),
        Product("group:391338", "Microsoft Office 2024 для дома и бизнеса", "Microsoft"),
        Product(
            "group:3761",
            "Kaspersky Small Office Security",
            "Лаборатория Касперского",
            category_ids=["av"],
            category_path=["Антивирусы"],
        ),
        Product("group:22268", "КриптоПро CSP 5.0", "КриптоПро"),
        Product("group:306539", "AnyDesk", "AnyDesk"),
        Product("group:46421", "Эшелон СКАНЕР-ВС", "Эшелон"),
        Product("group:437421", "MaxPatrol EPP", "Positive Technologies"),
        Product("group:165034", "Microsoft 365 Family", "Microsoft"),
        Product("synthetic:mdaemon", "MDaemon Email Server", "MDaemon Technologies"),
        Product("synthetic:r7", "Р7-Офис Профессиональный", "Р7"),
        Product("synthetic:myoffice", "МойОфис Стандартный", "МойОфис"),
        Product("synthetic:windows", "Windows 11 Pro", "Microsoft"),
        Product("synthetic:mts", "МТС Линк Вебинары", "МТС Линк"),
        Product("group:173614", "Кибер Бэкап", "Киберпротект", category_ids=["1033"]),
        Product(
            "url:synthetic-server",
            "Rack-сервер Synthetic",
            product_type="электроника",
            category_ids=["srv"],
            category_path=["Серверы и опции"],
        ),
        Product(
            "synthetic:chassis",
            "Шасси сервера",
            product_type="электроника",
            category_ids=["srv"],
            category_path=["Серверы и опции"],
        ),
        Product("synthetic:winserver", "Windows Server 2025", "Microsoft"),
        Product("synthetic:altserver", "Альт Сервер 11", "Базальт СПО"),
    ]


@pytest.mark.parametrize(
    ("query", "field", "expected", "mechanism"),
    [
        ("антивирь", "semantic_category", "antivirus", "slang"),
        ("винда", "semantic_category", "windows-os", "slang"),
        ("офис", "semantic_category", "office-suites", "slang"),
        ("мдаемон", "product_key", "synthetic:mdaemon", "translit"),
        ("астра линукс", "product_key", "group:121231", "translit"),
        ("фыекф дштгч", "product_key", "group:121231", "layout"),
        ("каспер", "vendor", "Лаборатория Касперского", "slang"),
        ("крипто про", "vendor", "КриптоПро", "normalization"),
        ("макс патрол", "product_key", "group:437421", "translit"),
        ("кибербэкап", "semantic_category", "cyber-backup", "normalization"),
        ("анидеск", "product_key", "group:306539", "translit"),
        ("офис 365", "product_key", "group:165034", "translit"),
        ("р7 офис", "product_key", "synthetic:r7", "normalization"),
        ("мой офис", "product_key", "synthetic:myoffice", "normalization"),
    ],
)
def test_ac3_entities_and_mechanisms(products, query, field, expected, mechanism):
    result = understand(query, products)
    assert any(entity.get(field) == expected for entity in result.entities)
    assert mechanism in result.mechanisms
    assert result.sources
    assert all(
        source["date"] and source["source"] and source["scope"] and source["evidence_status"]
        for source in result.sources
    )


@pytest.mark.parametrize("query", ["сервер", "серверы", "купить сервер", "купить серверов"])
def test_hardware_purchase_intents(products, query):
    result = understand(query, products)
    assert result.intent == "hardware_category"
    assert result.entities[0]["product_keys"] == ["url:synthetic-server"]
    assert result.entities[0]["category_ids"] == ["srv"]
    assert "category_id" not in result.entities[0]  # Semantic slug is never a feed ID.


@pytest.mark.parametrize(
    "query",
    [
        "ПО для сервера",
        "windows server",
        "серверная лицензия",
        "альт сервер",
    ],
)
def test_explicit_server_software(products, query):
    result = understand(query, products)
    assert result.intent in {"software_category", "product"}
    assert result.entities[0].get("product_type", "софт") == "софт"
    assert all(entity.get("semantic_category") != "servers" for entity in result.entities)


def test_server_software_expression_keeps_its_own_vendor_scope(products):
    windows = understand("windows server", products).entities[0]
    assert windows["vendor"] == "Microsoft"
    assert windows["product_keys"] == ["synthetic:winserver"]
    alt = understand("альт сервер", products).entities[0]
    assert alt["vendor"] == "Базальт СПО"
    assert alt["product_keys"] == ["synthetic:altserver"]
    generic = understand("ПО для сервера", products).entities[0]
    assert "vendor" not in generic
    assert "synthetic:altserver" in generic["product_keys"]
    assert "synthetic:winserver" in generic["product_keys"]


def test_constraints_before_correction_and_layout_year(products):
    result = understand("CSP 5.0 на 2 года для 15 пользователей продление", products)
    assert result.constraints == {
        "version": "5.0",
        "duration_months": 24,
        "users": 15,
        "license_type": "renewal",
    }
    result = understand("фыекф дштгч 2024", products)
    assert result.constraints["year"] == 2024
    assert result.constraints["os"] == ["Astra Linux"]
    assert result.entities[0]["product_key"] == "group:121231"
    assert "layout" in result.mechanisms
    result = understand("офис на 10 человек на линуксе новая лицензия на 6 месяцев", products)
    assert result.intent == "task"
    assert result.constraints == {
        "users": 10,
        "os": ["Linux"],
        "license_type": "new",
        "duration_months": 6,
    }
    result = understand("антивирь для 8 компьютеров на Astra продление", products)
    assert result.constraints == {"devices": 8, "os": ["Astra Linux"], "license_type": "renewal"}


def test_exact_beats_typo_and_unknown_does_not_fabricate(products):
    catalog = [
        *products,
        Product("synthetic:near", "AnyDesks"),
        Product("synthetic:historical", "Office 365 Business Premium", "Microsoft"),
        Product("synthetic:current", "Microsoft 365 Business Standard", "Microsoft"),
    ]
    before = deepcopy(catalog)
    assert understand("AnyDesk", catalog).entities[0]["product_key"] == "group:306539"
    historical = understand("Office 365 Business Premium", catalog)
    assert historical.entities[0]["product_key"] == "synthetic:historical"
    assert historical.entities[0]["mechanism"] == "exact"
    assert any(source["relation"] == "former_name" for source in historical.sources)
    assert catalog == before
    assert understand("AnyDsek", catalog).entities[0]["product_key"] == "group:306539"
    assert "typo" in understand("AnyDsek", catalog).mechanisms
    assert understand("zzqvkkxx", catalog).entities == []
    assert understand("", catalog).intent == "unknown"


def test_family_and_category_scope_conflicts(products):
    catalog = [
        *products,
        Product("synthetic:vm", "MaxPatrol VM", "Positive Technologies"),
        Product("synthetic:wrong-vendor", "Кибер Бэкап", "Other", category_ids=["1033"]),
        Product("synthetic:wrong-category", "Кибер Бэкап", "Киберпротект", category_ids=["other"]),
        Product("synthetic:premium", "Microsoft 365 Business Premium", "Microsoft"),
    ]
    result = understand("кибербэкап", catalog)
    assert result.entities[0]["product_keys"] == ["group:173614"]
    assert result.entities[0]["category_id"] == "1033"
    result = understand("кибер бэкап", catalog)
    assert result.entities[0]["product_keys"] == ["group:173614"]
    assert understand("maxpatrol vm", catalog).entities[0]["product_key"] == "synthetic:vm"
    assert understand("max patrol vm", catalog).entities[0]["product_key"] == "synthetic:vm"
    result = understand("Microsoft 365 Business Premium", catalog)
    assert result.entities[0]["product_key"] == "synthetic:premium"
    assert not any(source["relation"] == "former_name" for source in result.sources)


@pytest.mark.parametrize("query", ["КриптоПро CSP 5.0", "крипто-про csp 5.0"])
def test_joined_split_product_specificity(products, query):
    result = understand(query, products)
    assert result.entities[0]["product_key"] == "group:22268"
    assert result.constraints["version"] == "5.0"


def test_historical_exact_names_do_not_rename_current_or_unrelated_families(products):
    catalog = [
        *products,
        Product("synthetic:oldplan", "Office 365 Business Essentials", "Microsoft"),
        Product("synthetic:newplan", "Microsoft 365 Business Basic", "Microsoft"),
        Product("synthetic:oldwebinar", "Webinar.ru", "Webinar"),
        Product("synthetic:lookalike", "MDaemonette", "Other"),
    ]
    before = deepcopy(catalog)
    old = understand("Office 365 Business Essentials на 12 месяцев продление", catalog)
    assert old.entities[0]["product_key"] == "synthetic:oldplan"
    assert old.constraints == {"duration_months": 12, "license_type": "renewal"}
    assert old.sources[0]["relation"] == "former_name"
    assert understand("Webinar.ru", catalog).entities[0]["product_key"] == "synthetic:oldwebinar"
    assert not understand("Microsoft 365 Business Basic", catalog).sources
    assert all(
        e.get("product_key") != "synthetic:lookalike"
        for e in understand("мдаемон", catalog).entities
    )
    assert catalog == before
    result = understand("Azure AD B2C", catalog)
    assert not any(source["relation"] == "former_name" for source in result.sources)


def test_successors_are_not_aliases_and_history_stays_directed(products):
    catalog = [
        *products,
        Product("synthetic:old", "Kaspersky Internet Security"),
        Product("synthetic:new", "Kaspersky Standard"),
        Product("synthetic:entra", "Microsoft Entra ID P1"),
    ]
    result = understand("Kaspersky Internet Security", catalog)
    assert result.entities[0]["product_key"] == "synthetic:old"
    assert any(e["kind"] == "successor" and e["relation"] == "successor" for e in result.entities)
    assert understand("Kaspersky Standard", catalog).entities[0]["product_key"] == "synthetic:new"
    assert understand("Azure AD", catalog).entities[0]["product_key"] == "synthetic:entra"
    result = understand("Webinar.ru", catalog)
    assert result.entities[0]["vendor"] == "МТС Линк"
    assert result.sources[0]["relation"] == "former_name"
    assert QueryUnderstanding.from_dict(result.to_dict()) == result


def test_loader_validates_evidence_and_returns_independent_rows(tmp_path):
    rows = load_knowledge()
    rows[0]["scope"] = "modified"
    assert load_knowledge()[0]["scope"] != "modified"
    path = tmp_path / "aliases.yaml"
    path.write_text(yaml.safe_dump({"schema_version": 1, "entries": [{"source": "x"}]}))
    with pytest.raises(ValueError, match="incomplete"):
        load_knowledge(tmp_path)
    path.write_text("schema_version: 2\nentries: []\n")
    with pytest.raises(ValueError, match="schema_version"):
        load_knowledge(tmp_path)


@pytest.fixture(scope="module")
def fixture_catalog():
    """Read genuine fixture vocabulary; feed/build grouping is tested by its owner."""
    root = etree.parse(Path(__file__).parent / "fixtures" / "feed_sample.xml")
    categories = {node.get("id"): node for node in root.iter("category")}
    products = {}
    for offer in root.iter("offer"):
        group = offer.get("group_id")
        key = f"group:{group}" if group else f"url:{offer.findtext('url')}"
        category_id = offer.findtext("categoryId")
        path = []
        current = category_id
        while current in categories:
            category = categories[current]
            path.insert(0, category.text)
            current = category.get("parentId")
        products.setdefault(
            key,
            Product(
                key,
                categories[group].text if group else offer.findtext("name"),
                offer.findtext("vendor") or "",
                category_ids=[category_id],
                category_path=path,
                product_type=next(
                    p.text for p in offer.findall("param") if p.get("name") == "Тип продукта"
                ),
            ),
        )
    return list(products.values())


@pytest.mark.parametrize(
    "query",
    [
        "антивирь",
        "винда",
        "офис",
        "мдаемон",
        "астра линукс",
        "фыекф дштгч",
        "каспер",
        "крипто про",
        "макс патрол",
        "кибербэкап",
        "анидеск",
        "офис 365",
        "р7 офис",
        "мой офис",
    ],
)
def test_ac3_resolves_real_fixture_vocabulary(fixture_catalog, query):
    result = understand(query, fixture_catalog)
    assert result.entities
    assert result.mechanisms
    assert all(entity.get("product_keys", [True]) for entity in result.entities)
    if result.entities[0]["kind"] == "product":
        real_keys = {p.product_key for p in fixture_catalog}
        assert all(entity["product_key"] in real_keys for entity in result.entities)


def test_real_fixture_hardware_and_software_scopes(fixture_catalog):
    result = understand("купить сервер", fixture_catalog)
    keys = result.entities[0]["product_keys"]
    assert len(keys) >= 4
    assert all(p.product_type == "электроника" for p in fixture_catalog if p.product_key in keys)
    assert any("микросервер" in p.name.lower() for p in fixture_catalog if p.product_key in keys)
    for query in ("windows server", "альт сервер", "серверная лицензия"):
        result = understand(query, fixture_catalog)
        keys = result.entities[0]["product_keys"]
        assert keys
        assert result.intent == "software_category"
        assert all(p.product_type == "софт" for p in fixture_catalog if p.product_key in keys)


@pytest.mark.parametrize(
    ("query", "excluded", "included"),
    [
        ("винда", "group:332806", "group:286676"),
        ("офис", "group:3761", "group:391338"),
        ("антивирь", "group:188229", "group:3761"),
        (
            "сервер",
            "url:https://store.softline.ru/depo/depo-race-st918-535372/",
            "url:https://store.softline.ru/depo/3470s2a-1-438239/",
        ),
        (
            "серверы",
            "url:https://store.softline.ru/depo/depo-race-st948-535373/",
            "url:https://store.softline.ru/depo/1040c2x-op-n3060-4gb3sl1-1dt240-cc-4glan-bkt-car1s-531625/",
        ),
    ],
)
def test_real_fixture_semantic_membership_excludes_incidental_and_conflicting_identity(
    fixture_catalog,
    query,
    excluded,
    included,
):
    real_keys = {p.product_key for p in fixture_catalog}
    assert {excluded, included} <= real_keys
    keys = understand(query, fixture_catalog).entities[0]["product_keys"]
    assert excluded not in keys
    assert included in keys


@pytest.mark.parametrize(
    ("query", "name", "path"),
    [
        ("винда", "Редактор для Windows", ["Операционные системы", "Утилиты"]),
        ("винда", "Microsoft Windows Server CAL 2022", ["Операционные системы Windows"]),
        ("офис", "Защита для Microsoft Office", ["Офисные программы", "Программы для защиты"]),
        ("офис", "Microsoft Office 365 Advanced Security Management", ["Офисные пакеты"]),
        ("антивирь", "Средство резервного копирования", ["Антивирусы и безопасность", "Другие"]),
        ("сервер", "Рабочая станция Rack Workstation", ["Серверы и опции", "Rack-серверы"]),
        ("сервер", "Сетевая карта для сервера", ["Серверы и опции", "Rack-серверы"]),
    ],
)
def test_semantic_scope_does_not_trust_broad_paths_or_compatibility(products, query, name, path):
    unrelated = Product(
        "synthetic:incidental",
        name,
        category_path=path,
        product_type="электроника" if query == "сервер" else "софт",
    )
    keys = understand(query, [*products, unrelated]).entities[0]["product_keys"]
    assert keys
    assert unrelated.product_key not in keys


@pytest.mark.parametrize(
    ("family", "expected"),
    [
        ("vm", "synthetic:vm"),
        ("siem", "synthetic:siem"),
    ],
)
@pytest.mark.parametrize(
    ("qualifier", "constraints"),
    [
        ("", {}),
        ("на Linux", {"os": ["Linux"]}),
        ("для Windows", {"os": ["Windows"]}),
        (
            "на Astra Linux для 15 пользователей на 2 года продление",
            {"os": ["Astra Linux"], "users": 15, "duration_months": 24, "license_type": "renewal"},
        ),
        ("для отдела безопасности", {}),
    ],
)
def test_explicit_split_family_survives_os_and_task_qualifiers(
    family, expected, qualifier, constraints
):
    catalog = [
        Product("group:437421", "MaxPatrol EPP"),
        Product("synthetic:vm", "MaxPatrol VM 2.0"),
        Product("synthetic:siem", "MaxPatrol SIEM 10"),
    ]
    result = understand(f"max patrol {family} {qualifier}", catalog)
    assert [entity.get("product_key") for entity in result.entities] == [expected]
    assert result.constraints == constraints
    assert result.sources[0]["to"] == f"family:MaxPatrol {family.upper()}"


def test_os_qualifier_does_not_become_the_requested_product(products):
    result = understand("антивирь на Astra Linux для 8 компьютеров", products)
    assert result.intent == "task"
    assert result.entities[0]["semantic_category"] == "antivirus"
    assert result.constraints == {"os": ["Astra Linux"], "devices": 8}


def test_missing_explicit_family_is_not_redirected_to_organiser_default():
    catalog = [Product("group:437421", "MaxPatrol EPP")]
    result = understand("max patrol vm на Linux", catalog)
    assert result.entities == []
    assert result.constraints == {"os": ["Linux"]}


def test_platform_qualifier_preserves_historical_name_and_constraints(products):
    catalog = [
        *products,
        Product("synthetic:oldplan", "Office 365 Business Essentials", "Microsoft"),
        Product("synthetic:newplan", "Microsoft 365 Business Basic", "Microsoft"),
    ]
    result = understand("Office 365 Business Essentials на Linux продление", catalog)
    assert result.entities[0]["product_key"] == "synthetic:oldplan"
    assert result.sources[0]["relation"] == "former_name"
    assert result.constraints == {"os": ["Linux"], "license_type": "renewal"}
