"""Parse agent: a query becomes a TaskRecord through the rules fast path or one LLM call.

``parse_task`` first runs the offline rules (``search.understand``). When they name a concrete
catalogue product or family literally and nothing else is left in the query, that is the answer
and no LLM is called. Otherwise a provider, if given, answers with a JSON task record; numbers
the rules read explicitly from the query override its values. Without a provider, or when it
fails or answers outside the schema, the rules' own record is returned instead.

Successful provider answers are cached in this process, so a repeated request needs no new
completion (SPEC F9.1):
- The key is a SHA-256 digest of: the query with only Unicode composition, letter case and
  runs of whitespace normalized; the catalogue projection the prompt is built from (names,
  vendors, types, category paths, variant counts) and the prompt itself; the profile; the
  knowledge directory with its files' sizes and modification times; the provider's identity
  (``provider_identity``: endpoint and model, or the provider object, never a credential);
  and the JSON schema. A change to any of them, including an in-place edit of those product
  fields, is another key. Other product fields never reach the provider, and the rules that
  read them run again on every request.
- Only an answer that passed validation and became the returned record is stored, as JSON.
  Failures and rejected answers are not stored, so the next request asks the provider again.
- A hit rebuilds the record and notes from the stored answer against the current rules, so
  every call gets independent values. ``meta["llm"]`` is then a new LLMResult marked
  ``cached=True``: its token counts stay readable, and ``llm.cost_rub`` charges nothing.
- Expiry: an answer is reused for at most one hour after the provider gave it. At most 256
  answers and about 1 MiB of them are kept, least recently used evicted first, and an answer
  above 16 KiB is not kept. ``clear_response_cache()`` drops them all, e.g. after the model
  behind an endpoint changed.
"""

import hashlib
import itertools
import json
import os
import re
import sys
import threading
import time
import unicodedata
import weakref
from collections import Counter, OrderedDict
from collections.abc import Callable, Mapping, Sequence
from decimal import Decimal
from math import isfinite
from pathlib import Path
from typing import Any

from rapidfuzz import fuzz, process

from search import project_path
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
from search.agent.llm import OpenAICompatibleProvider, ReplayProvider
from search.agent.tools import vendor_matches
from search.agent_vocabulary import build_vocabulary, prompt_text
from search.feed import normalize_vendor
from search.models import Product, QueryUnderstanding
from search.normalize import compact, lemma, normalize, transliterate
from search.understand import (
    _PLATFORM,
    _STOP,
    _constraints,
    _entity_text,
    _identity,
    positive_query,
    understand,
)

# The provider enforces timeout_s itself; this grace only bounds a provider that does not.
_GRACE_S = 0.25
_MAX_QUERY_CHARS = 500
_PROMPT_VOCABULARY_CHARS = 4000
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
    r"(?:(?:до|за|не дороже|не более|не больше|дешевле|в пределах|up to|under|max)\s+)?"
    r"(?P<int>\d{1,3}(?:[ \u00a0.,]\d{3})+(?![\d.,]\d)|\d+)(?:[.,](?P<frac>\d+))?\s*"
    r"(?:(?P<mult>тыс(?:яч\w*)?\.?|млн\.?|миллион\w*|k|к)(?![\w.])\s*)?"
    r"(?P<currency>руб(?:лей|ля|ль)?\.?|р\.|р(?![\w.])|₽|rub\b|rur\b)?",
    re.IGNORECASE,
)
# A lower bound is not a budget: 'от 50 000 руб', 'дороже 1000 р'.
_LOWER_BOUND = re.compile(r"\b(?:от|дороже|больше|свыше|from|over|above)\s*$", re.IGNORECASE)
_WORD = re.compile(r"[^\W\d_]{4,}")
_NEED = re.compile(
    r"\b(?:нужн\w*|нужен|защитить|защищ\w*|подобра\w*|обеспеч\w*|перевести|"
    r"рабоч(?:ее|ие|их|его)\s+мест\w*|need|protect|choose)\b", re.I,
)
# Renewing, replacing or buying a named product: the query is about that product.
_PRODUCT_ACTION = re.compile(
    r"(?:замен\w*|заменить|аналог\w*|альтернатив\w*|вместо|друго\w+|продл\w*|"
    r"нов\w+\s+лицензи\w*|купить|что\s+купить)", re.I,
)
_DOMAIN = re.compile(
    r"\b(?:пк|компьютер\w*|устройств\w*|рабоч\w*\s+(?:станци\w*|мест\w*)|"
    r"лицензи\w*|софт|программ\w*|оборудован\w*|ос|pcs?|computers?|software|hardware)\b",
    re.I,
)
_SECURITY = re.compile(r"\b(?:защит\w*|защищ\w*|антивирус\w*|безопасност\w*)\b", re.I)
_OFFICE_PLACE = re.compile(
    r"\b(?:(?:для|в|во|наш\w*)\s+офис\w*|офиса|офисе|офису|офисом|офисов)\b", re.I,
)
_OFFICE_SUITE = re.compile(
    r"\b(?:офисн\w*\s+(?:пакет\w*|программ\w*)|microsoft\s+office|"
    r"ворд\s+и\s+эксель)\b", re.I,
)

_SYSTEM_PROMPT = """\
Ты разбираешь поисковые запросы интернет-магазина Softline (store.softline.ru): лицензии ПО, \
подписки, оборудование и услуги для организаций. Верни только JSON-объект по заданной схеме, \
без пояснений.

Поля:
- intent — что нужно покупателю. Проверяй по порядку и бери первое подходящее:
  1. nonsense — запроса нет: случайные символы, бессмыслица, тема не про покупку ПО, \
оборудования или услуг.
  2. comparison — покупатель выбирает между двумя или более названными продуктами, \
семействами или производителями: «X или Y», «X vs Y», «сравнить X и Y», «что лучше: X или Y».
  3. product — назван конкретный продукт, семейство или производитель, которого покупатель \
хочет купить, продлить или заменить, — с опечаткой, редакцией, версией (даже несуществующей), \
сроком или количеством. «X чем заменить», «аналог X», «альтернатива X», «вместо X» — тоже \
product, а не comparison: назван один X, выбирать не из чего.
  4. category — в запросе прямо назван вид товара, но не конкретный продукт: «антивирус», \
«ноутбук», «сервер», «удалённый доступ», «офисный пакет». Исключения («кроме X», «не X»), \
количество, ОС, бюджет и назначение («для бухгалтера») не меняют intent: это category. \
Исключённый производитель не делает запрос product.
  5. task — описана задача, цель или потребность, а вид товара не назван: «наладить \
электронный документооборот», «рабочее место бухгалтера». Если вид товара приходится \
додумывать по цели («защитить», «хранить», «наладить», «перейти», «оснастить»), это task, \
даже когда подходящая категория очевидна.
- kind — software (ПО, лицензии, подписки), hardware (оборудование), service (услуги) или null.
- category — категория каталога по-русски в единственном числе: «антивирус», «ноутбук», \
«офисный пакет»; null, если не ясно.
- vendors_include — производители, которых покупатель хочет или сравнивает; иначе [].
- vendors_exclude — только производители, от которых покупатель отказывается: «кроме X», \
«не X», «без X», «только не X», «X не предлагать». Такой X никогда не попадает в \
vendors_include. Продукт, которому ищут замену («X чем заменить», «аналог X», «вместо X», \
«нужна альтернатива»), и система, с которой переходят («с X на Y»), — не исключения: для них \
vendors_exclude = []. Без слов отказа («кроме», «не», «без», «исключая») vendors_exclude = [].
- family — семейство продукта («Kaspersky Endpoint Security»), edition — редакция \
(«Standard», «Pro»), version — версия или год («2021»); иначе null.
- constraints — только то, что прямо сказано в запросе, остальное null. Числа пиши целыми \
числами, не строками:
  users — число пользователей, сотрудников или человек; devices — число компьютеров, ПК, \
компов, рабочих станций, ноутбуков, устройств или узлов. Без числа в запросе ставь null: \
«на рабочее место», «на сервер», «для компании» — не количество;
  duration_months — срок лицензии в месяцах («на год» = 12, «на 2 года» = 24);
  os — система, на которой будет работать покупаемый продукт («под астру», «для Linux», \
«на линуксе»). Пиши полностью: «Astra Linux», «Windows», «РЕД ОС», «Linux», «macOS». Если \
покупают саму ОС, os = null; система, с которой переходят на другую, — не os;
  license_type — new, только если сказано «новая лицензия»; renewal — «продление», \
«продлить»; иначе null. Срок («на год») не задаёт тип лицензии;
  budget_rub — верхняя граница бюджета в рублях («до 50 тыс. руб.» = 50000).
- segment — gov (госсектор, бюджетное учреждение, импортозамещение), smb (малый бизнес), \
enterprise (крупная компания) или null, если запрос этого не говорит.
- search_queries — от 1 до 3 коротких поисковых запросов к каталогу, каждый понятен без \
исходной фразы. Первый — широкий: вид товара и главное условие («антивирус для Astra Linux»); \
если ищут замену продукту — вид товара, к которому он относится. Остальные — по одному на \
подходящего кандидата из каталога («Dr.Web Desktop Security Suite»). Не упоминай в них \
исключённых производителей и не пиши «кроме», «не», «без».

Примеры (показаны не все поля):
- «ноутбук не Lenovo для 15 сотрудников с Windows 11» → intent category, category «ноутбук», \
vendors_exclude ["Lenovo"], users 15, os «Windows 11».
- «Secret Net Studio 8 продление на 3 года на 5 рабочих станций» → intent product, \
family «Secret Net Studio», version «8», license_type renewal, duration_months 36, devices 5.
- «ViPNet Client 2050 найдите замену» → intent product, family «ViPNet Client», \
version «2050», vendors_exclude [].
- «1С:Бухгалтерия или Контур.Бухгалтерия для ИП» → intent comparison.
- «подключить сотрудников к Wi-Fi в новом офисе» → intent task: точки доступа не названы.
- «как приготовить борщ» → intent nonsense.

Не выдумывай продукты и условия, которых нет в запросе. Если не уверен в поле, ставь null \
или []. Называй категории, производителей и семейства так, как они названы в каталоге ниже, \
когда они подходят; каталог дан выборкой, и отсутствие названия в ней не значит, что товара нет.

Каталог магазина:
"""


def _projection(products: Sequence[Product]) -> tuple[tuple[Any, ...], ...]:
    """Every product value the cached prompt, vendor names and word index are built from.

    Copied into immutable tuples, so an in-place edit of a product or of its category list
    changes the next projection but never the stored one. About 20 ms on the full catalogue.
    """
    return tuple(
        (
            p.name,
            p.vendor,
            p.raw_fields.get("vendor", p.vendor),
            p.product_type,
            tuple(p.category_path),
            len(p.variants),
        )
        for p in products
    )


class _Catalogue:
    """The LLM prompt, vendor names and word index of one catalogue content.

    Only derived values are kept, never the products, so nothing here follows later edits.
    """

    def __init__(self, products: Sequence[Product], projection: tuple[tuple[Any, ...], ...]):
        self.projection = projection
        vocabulary = build_vocabulary(list(products), source={})
        # Variant parameter statistics are left out of the prompt: keeping them fresh would
        # need a scan of every parameter on each query, and the instructions above already
        # define license_type and os. All remaining sections derive from the projection.
        rendered = {**vocabulary, "license_types": [], "os_values": []}
        self.system_prompt = _SYSTEM_PROMPT + prompt_text(
            _PROMPT_VOCABULARY_CHARS, vocabulary=rendered
        )
        # Vocabulary label or raw spelling (compact key) -> actual Product.vendor values.
        self.vendor_names: dict[str, list[str]] = {}
        for row in vocabulary["vendors"]:
            actual = sorted({normalize_vendor(raw) for raw in row["raw_spellings"]} - {""})
            for spelling in (row["name"], *row["raw_spellings"]):
                if actual and (key := compact(spelling)):
                    known = self.vendor_names.setdefault(key, [])
                    known += [vendor for vendor in actual if vendor not in known]
        # Punctuation is often omitted in a brand written in the product title
        # (Dr.Web -> drweb), even when the vendor's legal name uses another script.
        for name, vendor, *_ in projection:
            prefix = name.split()[0] if name.split() else ""
            if vendor and "." in prefix and len(compact(prefix)) >= 4:
                known = self.vendor_names.setdefault(compact(prefix), [])
                if vendor not in known:
                    known.append(vendor)
        # Word stems of names, vendors and categories: is a query word in the catalogue?
        self.stems = frozenset(
            _stems("\n".join(f"{row[0]} {row[1]} {' '.join(row[4])}" for row in projection))
        )
        # The catalogue part of the response cache key. repr() escapes every unusual
        # character, so the text always encodes.
        self.fingerprint = hashlib.sha256(
            repr((self.system_prompt, projection)).encode("utf-8")
        ).hexdigest()


_catalogue_cache: list[_Catalogue] = []


def _catalogue(products: Sequence[Product]) -> _Catalogue:
    """Reuse the one cached catalogue only while the products' content is unchanged."""
    projection = _projection(products)
    cached = _catalogue_cache[0] if _catalogue_cache else None
    if cached is None or cached.projection != projection:
        cached = _Catalogue(products, projection)
        _catalogue_cache[:] = [cached]
    return cached


def system_prompt(products: Sequence[Product]) -> str:
    """The Russian system prompt sent to the provider for this catalogue."""
    return _catalogue(products).system_prompt


def prepare_catalogue(products: Sequence[Product]) -> None:
    """Build the vocabulary prompt and word index now, e.g. at startup.

    Otherwise the first query that needs them pays for it (1–2 s on the full catalogue).
    Later queries only compare the products' projection (milliseconds) and rebuild after an
    edit. Queries on the rules fast path never need them.
    """
    _catalogue(products)


class _ResponseCache:
    """Successful LLM answers by request key, bounded in count and size, each with an expiry.

    Values are stored as JSON text, so no caller can reach or change a kept answer.
    """

    def __init__(
        self,
        *,
        max_entries: int = 256,
        max_bytes: int = 1 << 20,
        max_entry_bytes: int = 16 << 10,
        ttl_s: float = 3600.0,
        clock: Callable[[], float] = time.monotonic,
    ):
        self.max_entries = max_entries
        self.max_bytes = max_bytes
        self.max_entry_bytes = max_entry_bytes
        self.ttl_s = ttl_s
        self.clock = clock
        # Key -> (expiry on clock(), approximate bytes, JSON text), least recently used first.
        self._entries: OrderedDict[str, tuple[float, int, str]] = OrderedDict()
        self.bytes = 0
        self._lock = threading.Lock()

    def __len__(self) -> int:
        return len(self._entries)

    def get(self, key: str) -> LLMResult | None:
        """A new copy of the kept answer, marked cached, or None when absent or expired."""
        with self._lock:
            entry = self._entries.get(key)
            if entry is None:
                return None
            if self.clock() >= entry[0]:
                self._remove(key)
                return None
            self._entries.move_to_end(key)
        data, model, prompt_tokens, completion_tokens, latency_ms = json.loads(entry[2])
        return LLMResult(data, model, prompt_tokens, completion_tokens, latency_ms, cached=True)

    def put(self, key: str, result: LLMResult) -> None:
        """Keep a validated answer; one that cannot be serialized or is too large is skipped."""
        fields = [
            result.data,
            result.model,
            result.prompt_tokens,
            result.completion_tokens,
            result.latency_ms,
        ]
        try:
            text = json.dumps(fields, ensure_ascii=False, allow_nan=False)
        except (TypeError, ValueError):
            return
        # The text itself plus the key, tuple and dictionary slot that hold it.
        size = sys.getsizeof(text) + 512
        if self.max_entries < 1 or size > min(self.max_entry_bytes, self.max_bytes):
            return
        with self._lock:
            self._remove(key)
            now = self.clock()
            for old in [old for old, entry in self._entries.items() if now >= entry[0]]:
                self._remove(old)
            while len(self._entries) >= self.max_entries or self.bytes + size > self.max_bytes:
                self._remove(next(iter(self._entries)))
            self._entries[key] = (now + self.ttl_s, size, text)
            self.bytes += size

    def discard(self, key: str) -> None:
        with self._lock:
            self._remove(key)

    def clear(self) -> None:
        with self._lock:
            self._entries.clear()
            self.bytes = 0

    def _remove(self, key: str) -> None:
        entry = self._entries.pop(key, None)
        if entry is not None:
            self.bytes -= entry[1]


_responses = _ResponseCache()


def clear_response_cache() -> None:
    """Forget every cached LLM answer; later requests ask their provider again."""
    _responses.clear()


# Providers without a known configuration are told apart by object. The serial is never
# reused, so an object later created at the same address cannot inherit cached answers.
# Only weak references are kept, so the cache never holds a provider or its credentials.
_provider_serials: dict[int, tuple[weakref.ref, int]] = {}
_next_serial = itertools.count(1)
_serials_lock = threading.Lock()


def _object_serial(provider: object) -> int | None:
    with _serials_lock:
        known = _provider_serials.get(id(provider))
        if known is not None and known[0]() is provider:
            return known[1]
        try:
            reference = weakref.ref(provider)
        except TypeError:  # Without weak references it cannot be told apart safely.
            return None
        if len(_provider_serials) >= 64:
            dead = [key for key, (ref, _) in _provider_serials.items() if ref() is None]
            for key in dead:
                del _provider_serials[key]
        serial = next(_next_serial)
        _provider_serials[id(provider)] = (reference, serial)
        return serial


def _plain(value: Any) -> bool:
    """Strings, numbers, booleans, None and tuples of them: values that compare by content."""
    if value is None or isinstance(value, str | int | float | bool):
        return True
    return isinstance(value, tuple) and all(_plain(item) for item in value)


def provider_identity(provider: Provider) -> tuple[Any, ...] | None:
    """A credential-free value, equal only for providers whose answers are interchangeable.

    The OpenAI-compatible provider is identified by endpoint and model, so one rebuilt from
    the same SEARCH_LLM_* settings shares cached answers; a replay provider by its directory
    and inner provider. A recording replay provider gets None, so every request text reaches
    it and is recorded for the offline demo. Any other provider is identified by the object
    itself. A provider may declare ``cache_identity``: a tuple of strings and numbers, for
    example a delegating wrapper made per request setting ``provider_identity(inner)``. None
    means its answers are never cached.
    """
    missing = object()
    custom = getattr(provider, "cache_identity", missing)
    if custom is not missing:
        return custom if isinstance(custom, tuple) and _plain(custom) else None
    kind = type(provider)
    name, model = getattr(provider, "name", None), getattr(provider, "model", None)
    if not (_plain(name) and _plain(model)):
        return None
    if kind is OpenAICompatibleProvider and isinstance(provider.url, str):
        return ("openai", provider.url, model)
    if kind is ReplayProvider:
        inner = None if provider.inner is None else provider_identity(provider.inner)
        if provider.record or (provider.inner is not None and inner is None):
            return None
        return ("replay", str(provider.replay_dir), inner, model)
    serial = _object_serial(provider)
    if serial is None:
        return None
    return ("object", serial, f"{kind.__module__}.{kind.__qualname__}", name, model)


def _request_text(query: str) -> str:
    """The query as the response cache compares it.

    Only composition of Unicode characters, letter case and runs of whitespace change; words,
    digits, signs and negations stay, so 'кроме Kaspersky', '10 ПК' and '100 ПК' never share.
    """
    text = unicodedata.normalize("NFC", unicodedata.normalize("NFC", query).casefold())
    return " ".join(text.split())


def _knowledge_stamp(knowledge_dir: str | Path) -> list[Any]:
    """The knowledge directory and its files' names, sizes and modification times."""
    directory = project_path(knowledge_dir)
    files = []
    with os.scandir(directory) as entries:
        for entry in entries:
            if entry.is_file():
                stat = entry.stat()
                files.append([entry.name, stat.st_size, stat.st_mtime_ns])
    return [str(directory), sorted(files)]


def _response_key(
    query: str,
    catalogue: _Catalogue,
    profile: Mapping[str, Any] | None,
    knowledge_dir: str | Path,
    provider: Provider,
) -> str | None:
    """Digest of everything a cached answer depends on; None if the request is not cached."""
    identity = provider_identity(provider)
    if identity is None:
        return None
    try:
        material = json.dumps(
            [
                _request_text(query),
                catalogue.fingerprint,
                dict(profile) if isinstance(profile, Mapping) else profile,
                _knowledge_stamp(knowledge_dir),
                identity,
                TASK_RECORD_JSON_SCHEMA,
            ],
            sort_keys=True,
            allow_nan=False,
        )
    except (TypeError, ValueError, OSError):  # An unusual profile or unreadable knowledge.
        return None
    return hashlib.sha256(material.encode("ascii")).hexdigest()


def _stems(text: str) -> set[str]:
    # Whole lemmas avoid accidental prefix collisions (рецепт / рецептор).
    return {lemma(word) for word in _WORD.findall(text.casefold())}


_GENERIC_STEMS = frozenset(_stems(" ".join(_STOP | _FILLER)))


def _brand_vendors(residual: str, catalogue: _Catalogue) -> list[str]:
    """Resolve a whole brand, with the core understanding's typo threshold.

    Never repair a substring in a longer need or invent a vendor absent from this
    catalogue. Ambiguous best spellings are left unresolved.
    """
    spellings: dict[str, set[str]] = {}
    for name, vendors in catalogue.vendor_names.items():
        spellings.setdefault(compact(transliterate(name)), set()).update(vendors)
    key = compact(transliterate(residual))
    if key in spellings:
        return sorted(spellings[key])
    if len(key) < 5:
        return []
    matches = process.extract(key, spellings.keys(), scorer=fuzz.ratio, score_cutoff=84, limit=2)
    if not matches or (len(matches) > 1 and matches[0][1] - matches[1][1] <= 3):
        return []
    return sorted(spellings[matches[0][0]])


# Read at most three brand words. Preserve the next request, quantity or platform clause.
_BRAND_PHRASE = (
    r"(?P<brand>(?:(?![\s,;.]*(?:кроме|без|не|исключая|за\s+исключением|except|excluding|"
    r"without|not|на|для|под|до|с|по|и|или|от|за|но|for|on|and|or|but)\b)[^\s,;()]+\s*){1,3})"
)
_REFUSAL = re.compile(
    r"\b(?:кроме|за\s+исключением|исключая|без|не|except|excluding|without|not)\s+" + _BRAND_PHRASE,
    re.IGNORECASE,
)
_JOINED_BRAND = re.compile(r"\s*(?P<join>и|and)\s+" + _BRAND_PHRASE, re.IGNORECASE)
_CASE_ENDINGS = (
    ("ого", "ий"), ("ого", "ый"), ("его", "ий"), ("ому", "ий"), ("ому", "ый"), ("ым", "ий"),
    ("ым", "ый"), ("им", "ий"), ("ом", ""), ("ов", ""), ("а", ""), ("у", ""), ("е", ""),
    ("ы", ""), ("и", ""),
)


def _brand_forms(phrase: str) -> list[str]:
    """The phrase as written, then with its last word put back in the nominative."""
    words = phrase.split()
    forms = [phrase]
    last = words[-1].casefold()
    for ending, replacement in _CASE_ENDINGS:
        if last.endswith(ending) and len(last) - len(ending) >= 4:
            forms.append(" ".join([*words[:-1], last[: -len(ending)] + replacement]))
    return forms


def _vendor_names(phrase: str, catalogue: _Catalogue) -> list[str]:
    for form in _brand_forms(phrase):
        if names := _brand_vendors(form, catalogue):
            return names
    return []


def _expand_joined_refusals(text: str, catalogue: _Catalogue) -> str:
    """Give each coordinated catalogue vendor its own exclusion marker before core parsing."""
    joins = []
    for refusal in _REFUSAL.finditer(text):
        joined = _JOINED_BRAND.match(text, refusal.end())
        if not joined or not _vendor_names(refusal["brand"].strip(), catalogue):
            continue
        while joined and _vendor_names(joined["brand"].strip(), catalogue):
            joins.append(joined.span("join"))
            joined = _JOINED_BRAND.match(text, joined.end())
    for start, end in reversed(joins):
        text = text[:start] + "без" + text[end:]
    return text


def _refused_vendors(text: str, catalogue: _Catalogue) -> tuple[list[str], list[tuple[int, int]]]:
    """Catalogue vendors after 'кроме/без/не/исключая X' in any script or case, with spans."""
    vendors: list[str] = []
    spans: list[tuple[int, int]] = []
    for match in _REFUSAL.finditer(text):
        words = list(re.finditer(r"[^\s,;()]+", match.group("brand")))
        for count in range(len(words), 0, -1):
            base = match.start("brand")
            end = base + words[count - 1].end()
            phrase = text[base + words[0].start() : end]
            if found := _vendor_names(phrase, catalogue):
                vendors += found
                spans.append((match.start(), end))
                break
    return list(dict.fromkeys(vendors)), spans


_MIGRATION = re.compile(
    rf"\b(?:с|from)\s+(?:(?:ос|os)\s+)?{_PLATFORM}\s+(?:на|to)\b", re.IGNORECASE
)
_PLATFORM_REQUIREMENT = re.compile(
    rf"\b(?:для|под|на|for|on|under)\s+(?:(?:ос|os)\s+)?"
    rf"(?P<os>{_PLATFORM}(?:\s+(?:и|and)\s+{_PLATFORM})*)\b", re.IGNORECASE
)


def _platform_requirement(query: str) -> str | None:
    """Only OS names attached to a platform preposition can fill an unreported platform."""
    text = _MIGRATION.sub(" ", query)
    systems = []
    for match in _PLATFORM_REQUIREMENT.finditer(text):
        if re.search(
            r"\b(?:не|без|кроме|исключая|not|except|without)\s*$", text[:match.start()], re.I
        ):
            continue
        systems.extend(_constraints(normalize(match["os"])).get("os", []))
    return ", ".join(dict.fromkeys(systems)) or None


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
    if understanding.intent != "product" or understanding.constraints.get("unavailable_identity"):
        return False
    primary = next((e for e in understanding.entities if e["kind"] == "product"), None)
    if primary is None or primary.get("mechanism") in {"typo", "layout"}:
        return False
    matched = normalize(primary.get("matched") or primary.get("name") or "")
    query = normalize(positive)
    if not matched or not _residual(query) or _residual(query) != _residual(matched):
        return False
    # A platform inside the product's own name must be the platform the query names.
    return _entity_text(matched) == matched or _residual(query, keep_platform=True) == _residual(
        matched, keep_platform=True
    )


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


def _with_catalogue_names(names: list[str], catalogue: _Catalogue) -> list[str]:
    """Follow each vocabulary label ('Kaspersky') with the catalogue's own vendor names."""
    result: list[str] = []
    for name in names:
        for spelling in (name, *catalogue.vendor_names.get(compact(name), [])):
            if spelling.casefold() not in {seen.casefold() for seen in result}:
                result.append(spelling)
    return result


def _segment(profile: Mapping[str, Any] | None) -> str | None:
    segment = profile.get("segment") if isinstance(profile, Mapping) else None
    return segment if segment in SEGMENTS else None


def _rules_record(
    query: str,
    understanding: QueryUnderstanding,
    positive: str,
    products: Sequence[Product],
    catalogue: Callable[[], _Catalogue],
    *,
    refused: list[str],
    budget: int | None,
    segment: str | None,
    fast_path: bool,
) -> TaskRecord:
    """The rules' record. ``catalogue`` is only called when nothing named was recognized."""
    entities = [e for e in understanding.entities if e["kind"] != "successor"]
    search_text = " ".join(positive.split())
    if products and not any(e["kind"] in {"product", "vendor"} for e in entities):
        # An office can be a workplace. Only an explicit suite name beats a
        # protection need; do not pass the ambiguous place word to retrieval.
        semantic = None
        qualified_missing = understanding.constraints.get("unavailable_identity") and any(
            understanding.constraints.get(key) for key in ("edition", "version", "year")
        )
        if _OFFICE_SUITE.search(positive) and not qualified_missing:
            semantic = "office-suites"
        elif _SECURITY.search(positive) and not any(
            e["kind"] == "category"
            and e.get("semantic_category") not in {"office-suites", "antivirus"}
            for e in entities
        ) and (
            _OFFICE_PLACE.search(positive)
            or any(e.get("semantic_category") == "office-suites" for e in entities)
        ):
            semantic = "antivirus"
        if semantic:
            entities = [{"kind": "category", "semantic_category": semantic, "product_type": "софт"}]
            search_text = _CATEGORY_LABELS[semantic]
        elif _OFFICE_PLACE.search(positive):
            entities = [e for e in entities if e.get("semantic_category") != "office-suites"]
    primary = entities[0] if entities else None
    constraints = _rules_constraints(understanding.constraints, budget)
    excluded = list(dict.fromkeys([*_excluded_vendors(understanding), *refused]))
    kind = category = family = None
    vendors: list[str] = []
    confidence = 0.5
    residual = _residual(normalize(positive))
    words = _stems(positive) - _GENERIC_STEMS
    if primary and primary["kind"] == "product":
        intent = "product"
        keys = {e.get("product_key") for e in entities if e["kind"] == "product"}
        by_key = {p.product_key: p for p in products if p.product_key in keys}
        named = [
            by_key[e["product_key"]]
            for e in entities
            if e["kind"] == "product" and e.get("product_key") in by_key
        ]
        vendors = [p.vendor for p in named]
        kinds = {_KINDS.get(p.product_type) for p in named}
        kind = kinds.pop() if len(kinds) == 1 else None
        # A family spans several leaves; its most common one describes it best.
        leaves = Counter(p.category_path[-1] for p in named if p.category_path)
        category = (leaves.most_common(1)[0][0] or None) if leaves else None
        family = primary.get("family") or (named[0].name or None if len(named) == 1 else None)
    elif primary and primary["kind"] == "vendor":
        intent = "product"
        vendors = [e["vendor"] for e in entities if e["kind"] == "vendor"]
    elif primary and primary["kind"] == "category":
        # understand() calls a software category with seats or devices a task.
        counted = constraints["users"] or constraints["devices"]
        intent = "task" if (understanding.intent == "task" and counted) or _NEED.search(
            positive
        ) else "category"
        kind = _KINDS.get(primary.get("product_type") or "")
        slug = primary.get("semantic_category") or primary.get("name") or ""
        category = _CATEGORY_LABELS.get(slug, slug.replace("-", " ") or None)
        vendors = [e["vendor"] for e in entities if e["kind"] == "category" and e.get("vendor")]
    elif (
        primary is None
        and understanding.constraints.get("unavailable_identity")
        and _PRODUCT_ACTION.search(positive)
    ):
        # A known family with an edition or version the catalogue lacks, to renew or replace.
        intent = "product"
    elif residual and (vendors := _brand_vendors(residual, catalogue())):
        # A vocabulary brand label ('Kaspersky') names its catalogue vendor.
        intent = "product"
    elif products and _DOMAIN.search(positive) and (
        _NEED.search(positive) or any(value is not None for value in constraints.values())
    ):
        intent, confidence = "task", 0.3
    elif words and words & catalogue().stems:
        # Words the catalogue uses but the rules cannot resolve: a need, not nonsense.
        intent, confidence = "task", 0.2
    else:
        intent = "nonsense"
    if intent == "product" and vendors and kind is None:
        kinds = {_KINDS.get(p.product_type) for p in products if p.vendor in vendors}
        kind = kinds.pop() if len(kinds) == 1 else None
    edition = understanding.constraints.get("edition")
    version = understanding.constraints.get("version") or understanding.constraints.get("year")
    banned = {vendor.casefold() for vendor in excluded}
    included = [v for v in dict.fromkeys(vendors) if v and v.casefold() not in banned]
    if intent == "nonsense":
        confidence = 0.0
    elif fast_path:
        confidence = 1.0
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
    query: str,
    data: dict[str, Any],
    rules: TaskRecord,
    catalogue: _Catalogue,
    segment: str | None,
    notes: list[str],
    knowledge_dir: str | Path,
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
    if constraints["os"] is None and explicit["os"] is not None:
        constraints["os"] = _platform_requirement(query)
    if constraints["license_type"] is None:
        constraints["license_type"] = explicit["license_type"]
    # Expand every label before identity deduplication. Downstream kit filters need
    # catalogue spellings even when an earlier knowledge alias names the same vendor.
    catalogue_spellings = {
        vendor.casefold() for names in catalogue.vendor_names.values() for vendor in names
    }
    excluded: list[str] = []
    for vendor in _with_catalogue_names(data["vendors_exclude"], catalogue):
        if vendor.casefold() in catalogue_spellings or not any(
            vendor_matches(vendor, seen, knowledge_dir=knowledge_dir) for seen in excluded
        ):
            excluded.append(vendor)
    for vendor in rules.vendors_exclude:
        if vendor.casefold() not in {seen.casefold() for seen in excluded} and (
            vendor.casefold() in catalogue_spellings or not any(
                vendor_matches(vendor, seen, knowledge_dir=knowledge_dir) for seen in excluded
            )
        ):
            excluded.append(vendor)
            notes.append(f"vendors_exclude: сохранено исключение из правил — {vendor}")
    included = _with_catalogue_names(data["vendors_include"], catalogue)
    queries = list(dict.fromkeys(q.strip() for q in data["search_queries"] if q.strip()))
    return TaskRecord.from_dict(
        {
            **data,
            "query": query,
            "vendors_include": [
                vendor for vendor in included
                if not any(
                    vendor_matches(vendor, banned, knowledge_dir=knowledge_dir)
                    for banned in excluded
                )
            ],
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
    ``profile`` only fills ``segment`` when the query does not state one. A repeated request
    is answered from the response cache (see the module docstring) with ``meta["llm"]``
    marked ``cached=True`` and no provider call.
    """
    if not (isinstance(timeout_s, int | float) and isfinite(timeout_s) and timeout_s > 0):
        raise ValueError(f"timeout_s must be a positive number of seconds: {timeout_s!r}")
    started = time.perf_counter()
    checked: list[_Catalogue] = []

    def catalogue() -> _Catalogue:
        # Checked against the products at most once per call, and only when needed.
        if not checked:
            checked.append(_catalogue(products))
        return checked[0]

    budget, text = _budget(query)
    text = _EXCEPT.sub("без ", text)
    if re.search(r"\b(?:и|and)\b", text, re.IGNORECASE) and _REFUSAL.search(text):
        text = _expand_joined_refusals(text, catalogue())
    understanding = understand(text, products, knowledge_dir)
    positive = positive_query(text, understanding.constraints.get("excluded_entities", []))
    refused: list[str] = []
    if _REFUSAL.search(positive):
        refused, spans = _refused_vendors(positive, catalogue())
        for start, end in reversed(spans):
            positive = positive[:start] + " " + positive[end:]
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
            positive,
            products,
            catalogue,
            refused=refused,
            budget=budget,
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

    def accept(result: LLMResult) -> TaskRecord | None:
        """The record from an LLM answer; None, with meta["error"] set, if it is rejected."""
        meta["llm"] = result
        if errors := validate_llm_record(result.data):
            meta["error"] = "invalid LLM record: " + "; ".join(errors[:5])
            return None
        notes: list[str] = []
        segment = _segment(profile)
        try:
            record = _llm_record(
                query, result.data, fallback, catalogue(), segment, notes, knowledge_dir
            )
        except ValueError as error:
            meta["error"] = f"invalid LLM record: {error}"
            return None
        meta["notes"].extend(notes)
        return record

    key = _response_key(query, catalogue(), profile, knowledge_dir, provider)
    cached = _responses.get(key) if key is not None else None
    if cached is not None:
        if (record := accept(cached)) is not None:
            meta["notes"].append("ответ LLM взят из кэша: новый вызов модели не понадобился")
            return finish(record)
        # Kept answers passed this once; drop one that no longer does and ask again.
        _responses.discard(key)
        meta.update(llm=None, error=None)
    try:
        result = _call(
            provider,
            system=catalogue().system_prompt,
            user=f"Запрос покупателя: {query.strip()[:_MAX_QUERY_CHARS]}",
            timeout_s=timeout_s,
        )
    except Exception as error:  # Any provider failure degrades to the rules record.
        meta["error"] = f"{type(error).__name__}: {error}"
    else:
        if (record := accept(result)) is not None:
            if key is not None:
                _responses.put(key, result)
            return finish(record)
    meta["notes"].append("ответ LLM не использован: запрос разобран правилами")
    return finish(fallback)
