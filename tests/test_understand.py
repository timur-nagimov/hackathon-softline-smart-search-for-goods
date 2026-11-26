"""Runtime acceptance checks using an explicitly synthetic, scoped mini-catalogue."""

from copy import deepcopy

import pytest
import yaml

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
