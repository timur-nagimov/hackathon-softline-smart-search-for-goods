"""Parse agent: a query becomes a TaskRecord through the rules fast path or one LLM call.

``parse_task`` first runs the offline rules (``search.understand``). When they name a concrete
catalogue product or family literally and nothing else is left in the query, that is the answer
and no LLM is called. Otherwise a provider, if given, answers with a JSON task record; numbers
the rules read explicitly from the query override its values. Without a provider, or when it
fails or answers outside the schema, the rules' own record is returned instead.
"""

import re
import threading
import time
from collections import Counter
from collections.abc import Mapping, Sequence
from decimal import Decimal
from math import isfinite
from pathlib import Path
from typing import Any

from search.agent.contracts import (
    LICENSE_TYPES,
    SEGMENTS,
    TASK_RECORD_JSON_SCHEMA,
    LLMError,
    LLMResult,
    Provider,
    TaskRecord,
    validate_llm_record,
)
from search.models import Product, QueryUnderstanding
from search.normalize import compact, normalize
from search.understand import _entity_text, _identity, positive_query, understand

# The provider enforces timeout_s itself; this grace only bounds a provider that does not.
_GRACE_S = 0.25
_MAX_QUERY_CHARS = 500
_MAX_CATEGORIES = 25
_MAX_VENDORS = 35
_NUMERIC = ("users", "devices", "duration_months", "budget_rub")
_KINDS = {"софт": "software", "электроника": "hardware", "услуга": "service"}
# Russian labels for the semantic categories in knowledge/, in the LLM's style.
_CATEGORY_LABELS = {
    "antivirus": "антивирус",
    "cyber-backup": "резервное копирование",
    "network-switches": "коммутатор",
    "notebooks": "ноутбук",
    "office-suites": "офисный пакет",
    "remote-access": "удалённый доступ",
    "server-software": "серверное ПО",
    "servers": "сервер",
    "windows-os": "операционная система Windows",
}
# Purchase words that name nothing to buy. Removed from both sides of the fast-path
# comparison, so a product title containing one of them still matches itself.
_FILLER = {
    "купить",
    "заказать",
    "цена",
    "цены",
    "стоимость",
    "лицензию",
    "лицензии",
    "лицензий",
    "нужно",
    "хочу",
    "ищу",
    "buy",
    "price",
    "license",
    "licence",
    "please",
}
# understand() resolves 'не/без/not/without X'; these clauses exclude X the same way.
_EXCEPT = re.compile(r"\b(?:кроме|за исключением|исключая|except|excluding)\s+", re.IGNORECASE)
# An amount is a budget only with a currency or after the word 'бюджет'. Digit groups
# may be separated by spaces, dots or commas ('50 000', '1.500.000').
_BUDGET = re.compile(
    r"(?<![\w.,])(?P<word>бюджет(?:ом|а|е|у)?\s+)?"
    r"(?:(?:до|не дороже|не более|не больше|дешевле|в пределах|up to|under|max)\s+)?"
    r"(?P<int>\d{1,3}(?:[ \u00a0.,]\d{3})+(?![\d.,]\d)|\d+)(?:[.,](?P<frac>\d+))?\s*"
    r"(?:(?P<mult>тыс(?:яч\w*)?\.?|млн\.?|миллион\w*|k|к)(?![\w.])\s*)?"
    r"(?P<currency>руб(?:лей|ля|ль)?\.?|р\.|р(?![\w.])|₽|rub\b|rur\b)?",
    re.IGNORECASE,
)
# A lower bound is not a budget: 'от 50 000 руб', 'дороже 1000 р'.
_LOWER_BOUND = re.compile(r"\b(?:от|дороже|больше|свыше|from|over|above)\s*$", re.IGNORECASE)

_SYSTEM_PROMPT = """\
Ты разбираешь поисковые запросы интернет-магазина Softline (store.softline.ru): лицензии ПО, \
подписки, оборудование и услуги для организаций. Верни только JSON-объект по заданной схеме, \
без пояснений.

Поля:
- intent — что нужно покупателю:
  product — назван конкретный продукт или семейство («Kaspersky Small Office Security», \
«Astra Linux»);
  category — нужен вид товара без конкретного продукта («антивирус», «ноутбук», «сервер»);
  task — описана задача или потребность («защитить 10 ПК на Astra», «рабочее место \
бухгалтера»);
  comparison — просят сравнить продукты («Kaspersky или Dr.Web», «что лучше: X или Y»);
  nonsense — запроса нет: случайные символы, бессмыслица, тема не про покупку ПО, \
оборудования или услуг.
- kind — software (ПО, лицензии, подписки), hardware (оборудование), service (услуги) или null.
- category — категория каталога по-русски в единственном числе: «антивирус», «ноутбук», \
«офисный пакет»; null, если не ясно.
- vendors_include — производители, которых покупатель просит явно; иначе [].
- vendors_exclude — производители, которых покупатель исключает. «кроме X», «не X», «без X», \
«только не X», «X не предлагать» означают X в vendors_exclude и никогда в vendors_include.
- family — семейство продукта («Kaspersky Endpoint Security»), edition — редакция \
(«Standard», «Pro»), version — версия или год («2021»); иначе null.
- constraints — только то, что сказано в запросе, остальное null. Числа пиши целыми числами, \
не строками:
  users — число пользователей или сотрудников; devices — число компьютеров, ПК или устройств;
  duration_months — срок лицензии в месяцах («на год» = 12, «на 2 года» = 24);
  os — операционная система, на которой будет работать продукт («Astra Linux», «Windows», \
«РЕД ОС», «Linux», «macOS»);
  license_type — new (новая лицензия) или renewal (продление);
  budget_rub — верхняя граница бюджета в рублях («до 50 тыс. руб.» = 50000).
- segment — gov (госсектор, бюджетное учреждение, импортозамещение), smb (малый бизнес), \
enterprise (крупная компания) или null, если запрос этого не говорит.
- search_queries — от 1 до 3 коротких поисковых запросов к каталогу, каждый понятен без \
исходной фразы. Первый — широкий: вид товара и главное условие («антивирус для Astra Linux»). \
Остальные — по одному на подходящего кандидата из каталога («Dr.Web Desktop Security Suite»). \
Не упоминай в них исключённых производителей и не пиши «кроме», «не», «без».

Не выдумывай продукты и условия, которых нет в запросе. Если не уверен в поле, ставь null \
или [].
"""


class _Catalogue:
    """Lookups over one product list, rebuilt only when another list is passed."""

    def __init__(self, products: Sequence[Product]) -> None:
        self.products = products
        self.size = len(products)
        self.by_key = {product.product_key: product for product in products}
        categories = Counter(p.category_path[0] for p in products if p.category_path)
        vendors = Counter(p.vendor for p in products if p.vendor)
        # Most common first, ties by name: the prompt is part of the LLM cache key.
        top_categories = sorted(categories.items(), key=lambda item: (-item[1], item[0]))
        top_vendors = sorted(vendors.items(), key=lambda item: (-item[1], item[0]))
        self.system_prompt = (
            _SYSTEM_PROMPT
            + "\nКаталог магазина. Основные разделы: "
            + "; ".join(name for name, _ in top_categories[:_MAX_CATEGORIES])
            + ".\nОсновные производители: "
            + "; ".join(name for name, _ in top_vendors[:_MAX_VENDORS])
            + ".\n"
        )


_catalogue_cache: list[_Catalogue] = []


def _catalogue(products: Sequence[Product]) -> _Catalogue:
    cached = _catalogue_cache[0] if _catalogue_cache else None
    if cached is None or cached.products is not products or cached.size != len(products):
        cached = _Catalogue(products)
        _catalogue_cache[:] = [cached]
    return cached


def system_prompt(products: Sequence[Product]) -> str:
    """The Russian system prompt sent to the provider, with this catalogue's digest."""
    return _catalogue(products).system_prompt


def _budget(text: str) -> tuple[int | None, str]:
    """Read an explicit rouble upper bound; return it and the text without that clause."""
    budget = None
    spans = []
    for match in _BUDGET.finditer(text):
        if not (match["currency"] or match["word"]):
            continue
        if _LOWER_BOUND.search(text[: match.start()]):
            continue
        amount = Decimal(re.sub(r"\D", "", match["int"]))
        if match["frac"]:
            amount += Decimal(f"0.{match['frac']}")
        multiplier = (match["mult"] or "").casefold()
        if multiplier.startswith(("тыс", "k", "к")):
            amount *= 1000
        elif multiplier.startswith(("млн", "миллион")):
            amount *= 1_000_000
        # Whole roubles, rounded down: an upper bound never admits a dearer price.
        if budget is None and int(amount) >= 1:
            budget = int(amount)
        spans.append(match.span())
    for start, end in reversed(spans):
        text = f"{text[:start]} {text[end:]}"
    return budget, text


def _residual(text: str, *, keep_platform: bool = False) -> str:
    """Compact identity of normalized text: no purchase terms, filler or platform clause."""
    words = _identity(text if keep_platform else _entity_text(text)).split()
    return compact(" ".join(word for word in words if word not in _FILLER))


def _confident(understanding: QueryUnderstanding, positive: str) -> bool:
    """The rules name one product or family literally and the query asks for nothing else."""
    if understanding.intent != "product" or understanding.constraints.get(
        "unavailable_identity"
    ):
        return False
    primary = next((e for e in understanding.entities if e["kind"] == "product"), None)
    if primary is None or primary.get("mechanism") in {"typo", "layout"}:
        return False
    matched = normalize(primary.get("matched") or primary.get("name") or "")
    query = normalize(positive)
    if not matched or not _residual(query) or _residual(query) != _residual(matched):
        return False
    # A platform inside the product's own name must be the platform the query names.
    return _entity_text(matched) == matched or _residual(
        query, keep_platform=True
    ) == _residual(matched, keep_platform=True)


def _positive_int(value: Any) -> int | None:
    if isinstance(value, int) and not isinstance(value, bool) and value >= 1:
        return value
    return None


def _rules_constraints(constraints: dict[str, Any], budget: int | None) -> dict[str, Any]:
    systems = constraints.get("os") or []
    systems = [systems] if isinstance(systems, str) else systems
    license_type = constraints.get("license_type")
    return {
        "users": _positive_int(constraints.get("users")),
        "devices": _positive_int(constraints.get("devices")),
        "duration_months": _positive_int(constraints.get("duration_months")),
        "os": ", ".join(systems) or None,
        "license_type": license_type if license_type in LICENSE_TYPES else None,
        "budget_rub": budget,
    }


def _excluded_vendors(understanding: QueryUnderstanding) -> list[str]:
    """Catalogue vendor names the query rules out; product exclusions have no field here."""
    vendors = [
        entity["target"]
        for entity in understanding.constraints.get("excluded_entities", [])
        if entity.get("kind") == "vendor" and isinstance(entity.get("target"), str)
    ]
    return list(dict.fromkeys(vendor for vendor in vendors if vendor.strip()))


def _segment(profile: Mapping[str, Any] | None) -> str | None:
    segment = profile.get("segment") if isinstance(profile, Mapping) else None
    return segment if segment in SEGMENTS else None


def _rules_record(
    query: str,
    understanding: QueryUnderstanding,
    catalogue: _Catalogue,
    *,
    budget: int | None,
    search_text: str,
    segment: str | None,
    fast_path: bool,
) -> TaskRecord:
    entities = [e for e in understanding.entities if e["kind"] != "successor"]
    primary = entities[0] if entities else None
    constraints = _rules_constraints(understanding.constraints, budget)
    excluded = _excluded_vendors(understanding)
    kind = category = family = None
    vendors: list[str] = []
    if primary and primary["kind"] == "product":
        intent = "product"
        named = [
            catalogue.by_key[e["product_key"]]
            for e in entities
            if e["kind"] == "product" and e.get("product_key") in catalogue.by_key
        ]
        vendors = [p.vendor for p in named]
        kinds = {_KINDS.get(p.product_type) for p in named}
        kind = kinds.pop() if len(kinds) == 1 else None
        if named and named[0].category_path:
            category = named[0].category_path[-1] or None
        family = primary.get("family") or (named[0].name or None if len(named) == 1 else None)
    elif primary and primary["kind"] == "vendor":
        intent = "product"
        vendors = [e["vendor"] for e in entities if e["kind"] == "vendor"]
        kinds = {_KINDS.get(p.product_type) for p in catalogue.products if p.vendor in vendors}
        kind = kinds.pop() if len(kinds) == 1 else None
    elif primary and primary["kind"] == "category":
        # understand() calls a software category with seats or devices a task.
        intent = "task" if understanding.intent == "task" else "category"
        kind = _KINDS.get(primary.get("product_type") or "")
        slug = primary.get("semantic_category") or primary.get("name") or ""
        category = _CATEGORY_LABELS.get(slug, slug.replace("-", " ") or None)
        vendors = [e["vendor"] for e in entities if e["kind"] == "category" and e.get("vendor")]
    elif any(value is not None for value in constraints.values()) or excluded:
        intent = "task"
    else:
        intent = "nonsense"
    edition = understanding.constraints.get("edition")
    version = understanding.constraints.get("version") or understanding.constraints.get("year")
    banned = {vendor.casefold() for vendor in excluded}
    included = [v for v in dict.fromkeys(vendors) if v and v.casefold() not in banned]
    if intent == "nonsense":
        confidence = 0.0
    elif fast_path:
        confidence = 1.0
    else:
        confidence = 0.5 if primary else 0.3
    return TaskRecord.from_dict(
        {
            "query": query,
            "intent": intent,
            "kind": kind,
            "category": category,
            "vendors_include": included,
            "vendors_exclude": excluded,
            "family": family,
            "edition": str(edition) if edition else None,
            "version": str(version) if version else None,
            "constraints": constraints,
            "segment": segment,
            "search_queries": [search_text] if search_text and intent != "nonsense" else [],
            "source": "rules" if fast_path else "rules_fallback",
            "confidence": confidence,
        }
    )


def _call(provider: Provider, *, system: str, user: str, timeout_s: float) -> LLMResult:
    """Run the provider with a hard deadline, so a hung provider cannot stall the search."""
    outcome: dict[str, Any] = {}

    def run() -> None:
        try:
            outcome["result"] = provider.complete_json(
                system=system, user=user, schema=TASK_RECORD_JSON_SCHEMA, timeout_s=timeout_s
            )
        except Exception as error:  # Reported in the caller's thread.
            outcome["error"] = error

    # A daemon thread: an abandoned provider call never blocks interpreter exit.
    worker = threading.Thread(target=run, name="parse-task-llm", daemon=True)
    worker.start()
    worker.join(timeout_s + _GRACE_S)
    if worker.is_alive():
        raise LLMError(f"provider did not answer within {timeout_s:g} s")
    if "error" in outcome:
        raise outcome["error"]
    if not isinstance(outcome.get("result"), LLMResult):
        raise LLMError(f"provider returned {type(outcome.get('result')).__name__}, not LLMResult")
    return outcome["result"]


def _llm_record(
    query: str, data: dict[str, Any], rules: TaskRecord, segment: str | None, notes: list[str]
) -> TaskRecord:
    """The validated LLM answer, with the rules' explicit numbers and missing facts merged."""
    explicit = rules.constraints.to_dict()
    constraints = dict(data["constraints"])
    for name in _NUMERIC:
        value = explicit[name]
        if value is not None and constraints[name] != value:
            if constraints[name] is not None:
                notes.append(f"{name}: в запросе {value}, LLM предложила {constraints[name]}")
            constraints[name] = value
    for name in ("os", "license_type"):
        if constraints[name] is None:
            constraints[name] = explicit[name]
    excluded = list(data["vendors_exclude"]) or list(rules.vendors_exclude)
    banned = {vendor.casefold() for vendor in excluded}
    queries = list(dict.fromkeys(q.strip() for q in data["search_queries"] if q.strip()))
    return TaskRecord.from_dict(
        {
            **data,
            "query": query,
            "vendors_include": [v for v in data["vendors_include"] if v.casefold() not in banned],
            "vendors_exclude": excluded,
            "constraints": constraints,
            "segment": data["segment"] or segment,
            "search_queries": queries or rules.search_queries or [query.strip()],
            "source": "llm",
            "confidence": 0.8,
        }
    )


def parse_task(
    query: str,
    products: Sequence[Product],
    knowledge_dir: str | Path = "knowledge",
    *,
    provider: Provider | None = None,
    profile: Mapping[str, Any] | None = None,
    timeout_s: float = 3.0,
) -> tuple[TaskRecord, dict[str, Any]]:
    """Return the task record for ``query`` and how it was obtained.

    The meta dict has ``fast_path`` (the rules answered and no LLM was called), ``llm`` (the
    provider's LLMResult whenever it answered, even when the answer was rejected, so its
    tokens still count), ``error`` (why an LLM answer was not used; None without a provider),
    ``latency_ms`` and ``notes`` (Russian remarks for the trace, e.g. a query number that
    replaced the LLM's). Provider failures of any kind fall back to the rules and never raise.
    ``profile`` only fills ``segment`` when the query does not state one.
    """
    if not (isinstance(timeout_s, int | float) and isfinite(timeout_s) and timeout_s > 0):
        raise ValueError(f"timeout_s must be a positive number of seconds: {timeout_s!r}")
    started = time.perf_counter()
    catalogue = _catalogue(products)
    budget, text = _budget(query)
    text = _EXCEPT.sub("без ", text)
    understanding = understand(text, products, knowledge_dir)
    positive = positive_query(text, understanding.constraints.get("excluded_entities", []))
    meta: dict[str, Any] = {
        "fast_path": False,
        "llm": None,
        "error": None,
        "latency_ms": 0.0,
        "notes": [],
    }

    def finish(record: TaskRecord) -> tuple[TaskRecord, dict[str, Any]]:
        meta["latency_ms"] = (time.perf_counter() - started) * 1000
        return record, meta

    def rules(fast_path: bool) -> TaskRecord:
        return _rules_record(
            query,
            understanding,
            catalogue,
            budget=budget,
            search_text=" ".join(positive.split()),
            segment=_segment(profile),
            fast_path=fast_path,
        )

    # Nothing to read, or a literal product name: the rules are certain, no LLM is needed.
    if not any(char.isalnum() for char in query) or _confident(understanding, positive):
        meta["fast_path"] = True
        return finish(rules(True))
    fallback = rules(False)
    if provider is None:
        meta["notes"].append("LLM не подключена: запрос разобран правилами")
        return finish(fallback)
    try:
        result = _call(
            provider,
            system=catalogue.system_prompt,
            user=f"Запрос покупателя: {query.strip()[:_MAX_QUERY_CHARS]}",
            timeout_s=timeout_s,
        )
    except Exception as error:  # Any provider failure degrades to the rules record.
        meta["error"] = f"{type(error).__name__}: {error}"
    else:
        meta["llm"] = result
        if errors := validate_llm_record(result.data):
            meta["error"] = "invalid LLM record: " + "; ".join(errors[:5])
        else:
            notes: list[str] = []
            try:
                record = _llm_record(query, result.data, fallback, _segment(profile), notes)
            except ValueError as error:
                meta["error"] = f"invalid LLM record: {error}"
            else:
                meta["notes"].extend(notes)
                return finish(record)
    meta["notes"].append("ответ LLM не использован: запрос разобран правилами")
    return finish(fallback)
