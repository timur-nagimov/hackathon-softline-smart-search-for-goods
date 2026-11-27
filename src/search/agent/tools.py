"""JSON catalogue tools over the existing retrieval, SKU and evidence paths."""

import re
from copy import deepcopy
from datetime import date
from functools import cache, lru_cache, wraps
from inspect import signature
from pathlib import Path
from time import perf_counter

import yaml

from search import project_path
from search.agent.contracts import ToolCall
from search.feed import normalize_vendor
from search.knowledge import load_knowledge
from search.models import Product
from search.normalize import lemma, lemmas, normalize, transliterate
from search.rank import _select_variants, search
from search.recommend import recommend
from search.understand import _constraints, _family_member, _resolve, _vendor_key

_KINDS = {"софт": "software", "электроника": "hardware", "услуга": "service"}
_SOFTWARE, _HARDWARE = "софт", "электроника"
# A need a buyer states for software, the words that state it and the catalogue
# category leaves whose software serves it, best first. A need is software only:
# it never turns a missing product into hardware.
_NEEDS = (
    (
        "база знаний",
        ("база знаний", "управление знаниями", "knowledge base", "knowledge management",
         "вики", "wiki", "корпоративный портал", "интранет", "intranet"),
        ("документооборот", "работа с документами", "поиск документов",
         "управление проектами", "управление в организации"),
    ),
    (
        "совместная работа",
        ("совместная работа", "командная работа", "коллаборация", "collaboration",
         "teamwork", "groupware"),
        ("коммуникации", "онлайн общения", "коммуникационная платформа",
         "управление проектами", "работа с документами", "документооборот"),
    ),
    (
        "документооборот",
        ("документооборот", "сэд", "управление документами", "работа с документами",
         "document management"),
        ("документооборот", "работа с документами", "поиск документов"),
    ),
)
_NEED_SECTION = "Альтернатива по назначению"
_ADJACENT_SECTION = "Смежная категория"
_NO_KNOWLEDGE_BASE = "Замену базы знаний в этом каталоге подтвердить не удалось"
# These terms describe a capability in the product's own catalogue fields.
# A broad category such as document software only supplies adjacent candidates.
_CAPABILITY = {
    "база знаний": re.compile(
        r"\b(?:баз[а-я]*\s+знаний|управлен[а-я]*\s+знаниями|knowledge[ -]+(?:bases?|management)"
        r"|wiki(?:s)?|вики)\b", re.I,
    ),
    "совместная работа": re.compile(
        r"\b(?:(?:совместн|командн)[а-я]*\s+работ[а-я]*|коллабораци[а-я]*"
        r"|collaboration|teamwork|groupware)\b", re.I,
    ),
    "документооборот": re.compile(
        r"\b(?:документооборот[а-я]*|сэд|управлен[а-я]*\s+документами|document management)\b", re.I,
    ),
}
_UNSUPPORTED = re.compile(
    r"\b(?:без|нет|не|отсутств\w*|недоступн\w*|отключ[её]н\w*|отключ\w*|выключен\w*|неактивн\w*"
    r"|нельзя|запрещ\w*|no|not|without|unsupported|unavailable|inactive|off|false|disabled|deny|denied"
    r"|интеграци\w*|integration|коннектор\w*|connector|экспорт\w*|импорт\w*"
    r"|справк\w*|поддержк[иа]\s+производителя|доступ\s+к|справочн\w*|ссылк\w*|help|faq)\b",
    re.I,
)
_LATIN = re.compile(r"[a-z]")
# Edition, licence and request words: their absence from catalogue names never
# means a named product is missing.
_GENERIC = frozenset(
    "a an and app apps basic best buy business cheap cloud corporate desktop edition "
    "enterprise for free home key license licence need new of online plan plans plus "
    "premium pro server software standard subscription suite team teams the to tool "
    "tools user users version with year years".split()
)
# Request words that say nothing about which alternative serves the need better.
_REQUEST_WORDS = frozenset("для под или без нужный нужно надо нужен нужна хотеть купить".split())
# Category leaf words too broad to show that a query names a hardware category.
_BROAD_CATEGORY_WORDS = frozenset(
    "система оборудование решение опция аксессуар комплектующие другой прочий данные".split()
)
# Words that open a clause saying where or with what the requested thing runs, or what
# it excludes: 'на сервере', 'под Windows', 'в облаке', 'без ...'. What such a clause
# names is a condition of the request, not the thing requested.
_CONTEXT = frozenset(
    "на в во под через внутри без кроме on in under via inside without except".split()
)
# Words that end such a clause by opening another part of the request.
_CLAUSE = _CONTEXT | frozenset("для с со и или for with and or".split())


def _vendor_aliases(knowledge_dir):
    path = project_path(knowledge_dir) / "agent_vendor_aliases.yaml"
    if not path.is_file():
        return []
    stat = path.stat()
    return _load_vendor_aliases(str(path), stat.st_mtime_ns, stat.st_size, date.today())


@lru_cache(maxsize=16)
def _load_vendor_aliases(filename, modified, size, today):
    try:
        data = yaml.safe_load(Path(filename).read_text(encoding="utf-8"))
    except (OSError, ValueError, yaml.YAMLError):
        return []
    if not isinstance(data, dict) or data.get("schema_version") != 1:
        return []
    entries = data.get("entries")
    if not isinstance(entries, list):
        return []
    rows = []
    for row in entries:
        if not isinstance(row, dict) or not all(
            isinstance(row.get(k), str) and row[k].strip()
            for k in ("source", "target", "source_url", "verified_on", "verified_by",
                      "catalog_reference", "catalog_date", "product_key", "sku")
        ):
            continue
        try:
            verified = date.fromisoformat(row["verified_on"])
            observed = date.fromisoformat(row["catalog_date"][:10])
        except ValueError:
            continue
        if (
            row.get("type") == "alias" and row.get("direction") == "source_to_target"
            and row.get("evidence_status") == "catalog_documented"
            and row["target"].startswith("vendor:") and row["target"][7:].strip()
            and row["source_url"].startswith(("https://", "http://"))
            and observed <= verified <= today
        ):
            rows.append(row)
            # Curated inflections must still be corroborated by a complete token
            # of the canonical catalogue name using the core morphology path.
            forms = row.get("morphological_forms", [])
            if isinstance(forms, list):
                for form in forms:
                    if isinstance(form, str) and lemmas(form) in lemmas(row["target"][7:]).split():
                        rows.append({**row, "source": form})
    return rows


def _vendor_graph(knowledge_dir):
    rows = [r for r in load_knowledge(knowledge_dir)
            if r["type"] in {"alias", "slang", "former_name"}
            and r["target"].startswith("vendor:")]
    rows.extend(_vendor_aliases(knowledge_dir))
    graph = {}
    for row in rows:
        source = _vendor_key(row["source"])
        target = _vendor_key(row["target"].split(":", 1)[1])
        graph.setdefault(source, set()).add(target)
        graph.setdefault(target, set()).add(source)
    return graph


def _vendor_equivalents(key, graph):
    forms = {key}
    pending = [key]
    while pending:
        for alias in graph.get(pending.pop(), ()):
            if alias not in forms:
                forms.add(alias)
                pending.append(alias)
    return forms


def vendor_matches(
    vendor: str, requested: str, *, knowledge_dir="knowledge", vendor_url: str | None = None,
) -> bool:
    """Compare complete vendor forms and verified catalogue alias pairs.

    URL-free bilingual pairs have explicit source records in knowledge. The
    optional URL is accepted as catalogue metadata; aliases still need explicit
    knowledge. Arbitrary domains and substrings never create equivalences.
    """
    key = _vendor_key(normalize_vendor(vendor))
    expected = _vendor_key(normalize_vendor(requested))
    return key == expected or expected in _vendor_equivalents(key, _vendor_graph(knowledge_dir))


@cache
def _need_phrases():
    """Each need with its stating words and category leaves as lemma phrases."""
    return tuple(
        (label, tuple(lemmas(w) for w in words), tuple(lemmas(c) for c in categories))
        for label, words, categories in _NEEDS
    )


@cache
def _need_words() -> frozenset[str]:
    """Latin words of the need phrases: 'knowledge base' states a need, it names no product."""
    return frozenset(
        word for _, words, _ in _NEEDS for phrase in words for word in normalize(phrase).split()
        if _LATIN.search(word)
    )


def _context_clauses(words: list[str]) -> list[str | None]:
    """Per normalized query word, the context clause holding it, or None.

    A clause opens with a _CONTEXT word and runs until the next _CLAUSE word:
    'для базы знаний на своём сервере для 50 сотрудников' has one, 'на своем сервере'.
    """
    opened: list[int | None] = []
    current = None
    for index, word in enumerate(words):
        if word in _CONTEXT:
            current = index
        elif word in _CLAUSE:
            current = None
        opened.append(current)
    return [
        None if start is None else " ".join(
            w for w, other in zip(words[start:], opened[start:], strict=True) if other == start
        )
        for start in opened
    ]


@lru_cache(maxsize=4096)
def _forms(stem: str) -> frozenset[str]:
    """A lemma and its Latin transliteration: 'сервер' also matches 'server'."""
    return frozenset({stem, transliterate(stem, "ru_to_en")})


def _contains_phrase(text: str, phrase: str) -> bool:
    return f" {phrase} " in f" {text} "


def _needs(query: str) -> list[tuple[str, tuple[str, ...], tuple[str, ...]]]:
    """The software needs the query states: 'для корпоративной базы знаний' -> база знаний."""
    text = lemmas(query)
    return [need for need in _need_phrases() if any(_contains_phrase(text, w) for w in need[1])]


def _capability_quote(fields, label: str) -> str | None:
    """Return a quoted clause, an empty string for missing evidence, or None for a denial."""
    pattern = _CAPABILITY[label]
    quote = ""
    for field in fields:
        if not field or not pattern.search(field):
            continue
        for clause in re.split(r"[;!?\n•]+|\.\s+", field):
            match = pattern.search(clause)
            if not match or re.search(r"https?://|www\.", clause, re.I):
                continue
            if _UNSUPPORTED.search(clause) or re.search(r":\s*0\s*$", clause):
                return None
            if not quote:
                quote = clause[max(0, match.start() - 60):match.end() + 60].strip()
    return quote


def _product_evidence(product: Product, label: str) -> str:
    # Feed ingestion copies the first SKU description onto the family. The final
    # verifier can pick another SKU, so variant-specific proof must hold for all.
    description = product.description
    if product.variants and product.variants[0].description == description:
        description = ""
    family = _capability_quote((product.name, description), label)
    if family is None:
        return ""
    quote = family
    for variant in product.variants:
        parameters = (f"{p.get('name', '')}: {p['value']}" for p in variant.params
                      if p.get("value") is not None)
        source = _capability_quote((variant.name, variant.description, *parameters), label)
        if source is None or not (family or source):
            return ""
        quote = quote or source
    return quote


@lru_cache(maxsize=4096)
def _category_rank(leaf: str, phrases: tuple[str, ...]) -> int | None:
    text = lemmas(leaf)
    return next((rank for rank, phrase in enumerate(phrases) if _contains_phrase(text, phrase)),
                None)


@lru_cache(maxsize=4096)
def _category_words(leaf: str) -> frozenset[str]:
    """Distinctive words of a category leaf: 'Сетевые адаптеры' -> сетевой, адаптер."""
    return frozenset(
        w for w in lemmas(leaf).split() if len(w) > 3 and w not in _BROAD_CATEGORY_WORDS
    )


def _one_edit(word: str, other: str) -> bool:
    """Whether two different words are one insertion, deletion or substitution apart."""
    if len(word) > len(other):
        word, other = other, word
    if len(other) - len(word) > 1:
        return False
    for index, (a, b) in enumerate(zip(word, other, strict=False)):
        if a != b:
            tail = word[index + 1:] if len(word) == len(other) else word[index:]
            return tail == other[index + 1:]
    return True


def _quoted(names: list[str]) -> str:
    return ", ".join(f"«{name}»" for name in names)


def _set_aside(entities, stems, owners) -> list[str] | None:
    """What holds every mention of the core's entities, or None if one is the request's object.

    ``owners`` gives, per query word, the context clause or absent product name holding
    it. Each entity's matched phrase is found in the query by its lemmas or their
    transliteration ('серверы' in 'на сервере', 'сервер' in 'Confluence Server'). An
    entity that cannot be found there (a typo repair, an alias), or that is mentioned
    outside a single clause or name, is what the query asks for.
    """
    held = []
    for entity in entities:
        phrase = [_forms(stem) for stem in lemmas(str(entity.get("matched") or "")).split()]
        starts = [
            start for start in range(len(stems) - len(phrase) + 1)
            if phrase and all(
                _forms(stems[start + offset]) & forms for offset, forms in enumerate(phrase)
            )
        ]
        if not starts:
            return None
        for start in starts:
            owner = owners[start]
            if owner is None or any(o != owner for o in owners[start:start + len(phrase)]):
                return None
            held.append(owner)
    return list(dict.fromkeys(held))


def context_conditions(query: str, entities: list[dict]) -> list[str] | None:
    """The context clauses holding every mention of ``entities`` in ``query``, or None.

    'база знаний на сервере' names the servers category only in 'на сервере': a
    condition of the request, not its object. None when an entity is the request's
    object (mentioned outside a single clause, or not found among the query's words).
    """
    words = normalize(query).split()
    return _set_aside(entities, [lemma(word) for word in words], _context_clauses(words))


def _traced(method):
    parameters = signature(method)

    @wraps(method)
    def call(self, *args, **kwargs):
        started = perf_counter()
        arguments = parameters.bind(self, *args, **kwargs)
        arguments.apply_defaults()
        snapshot = deepcopy({k: v for k, v in arguments.arguments.items() if k != "self"})
        result = None
        try:
            result = method(self, *args, **kwargs)
            return result
        finally:
            if (
                method.__name__ == "search_catalog" and snapshot.get("filters")
                and isinstance(result, list) and len(result) < max(0, snapshot["limit"])
            ):
                snapshot["shortage"] = {
                    "requested": snapshot["limit"], "returned": len(result),
                    "note": "Недостаточно релевантных товаров с заданными фильтрами.",
                }
            if method.__name__ == "search_catalog" and self._alternatives is not None:
                snapshot["alternatives"] = self._alternatives
            self.calls.append(ToolCall(
                method.__name__, snapshot,
                len(result) if isinstance(result, list) else int(
                    bool(result) and (
                        method.__name__ != "select_sku" or result.get("sku") is not None
                    )
                ),
                (perf_counter() - started) * 1000,
            ))

    return call


class CatalogTools:
    """One catalogue snapshot and an ordered trace of completed or failed calls.

    Unknown keys return empty product/relation results or an unselected SKU with
    unknown checks. Nullable TaskRecord constraints are omitted, not asserted.
    """

    def __init__(self, products, index_dir=None, knowledge_dir="knowledge"):
        self.products = list({p.product_key: p for p in products}.values())
        self.catalog = {p.product_key: p for p in self.products}
        self.index_dir = index_dir
        self.knowledge_dir = knowledge_dir
        self.calls: list[ToolCall] = []
        self.knowledge = load_knowledge(knowledge_dir)
        self._name_words: set[str] | None = None
        # What the running search_catalog call found absent or served by a need.
        self._alternatives: dict | None = None

    def vendor_matches(self, vendor: str, requested: str) -> bool:
        """Compare complete canonical vendor names and corroborated aliases."""
        return vendor_matches(vendor, requested, knowledge_dir=self.knowledge_dir)

    def _item(self, card):
        product = self.catalog[card["product_key"]]
        selected = next((v for v in product.variants if v.sku == card.get("selected_sku")), None)
        return {
            **deepcopy(card),
            "title": product.name,
            "vendor": product.vendor,
            "vendor_url": product.vendor_url,
            "category": list(product.category_path),
            "category_ids": list(product.category_ids),
            "kind": _KINDS.get(product.product_type, product.product_type),
            "min_price": product.min_price,
            "in_stock": product.available,
            "currency": selected.currency if selected else None,
            "reason": card.get("explanation", card.get("reason", "")),
            "checks": deepcopy(card.get("constraint_status", {})),
        }

    def _category_candidates(self, query, products):
        """Intersect an unambiguous sourced category with the eligible snapshot.

        Exact product identities and compound/ambiguous requests stay with the
        core interpreter. Resolve semantic membership through its shared helper,
        so a mention of a laptop/server in an accessory cannot create a match.
        """
        normalized = normalize(query)
        rows = [row for row in self.knowledge if normalize(row["source"]) == normalized]
        if (
            len(rows) != 1 or rows[0]["type"] not in {"alias", "slang"}
            or not rows[0]["target"].startswith("category:")
            or any(normalize(p.name) == normalized for p in products)
        ):
            return products
        definitions = {}
        for row in self.knowledge:
            if row["target"].startswith("category:") and "product_type" in row:
                previous = definitions.get(row["target"])
                if previous is None or (previous.get("vendor") and not row.get("vendor")):
                    definitions[row["target"]] = row
        entities = _resolve(rows[0], products, definitions)
        keys = {key for entity in entities for key in entity.get("product_keys", [])}
        return [p for p in products if p.product_key in keys]

    def _absent_names(self, query):
        """Latin product names in the query that no catalogue name or vendor contains.

        A name is a run of Latin words ('Notion Enterprise'); it is absent when one of
        its words occurs in no product name or vendor of this snapshot. A word one
        edit from a catalogue word ('kasperski') may be a typo and never makes a name
        absent, nor do edition, licence or request words, nor the words of a need
        ('knowledge base', 'wiki'), which also leave the edges of a name. Cyrillic
        names cannot be told from ordinary words here and are never reported absent.
        Returns (name, start, end): the positions of its words in normalize(query).
        """
        needs = _need_words()

        def missing(word):
            if len(word) < 3 or not _LATIN.search(word) or word in _GENERIC or word in needs:
                return False
            if self._name_words is None:  # Built only for a query with a Latin name.
                self._name_words = {
                    w for p in self.products for w in normalize(f"{p.name} {p.vendor}").split()
                }
            known = self._name_words
            return word not in known and not (len(word) >= 5 and any(
                other[:1] == word[:1] and _one_edit(word, other) for other in known
            ))

        names, run, position = [], [], 0
        for raw in [*query.split(), ""]:
            words = normalize(raw).split()
            position += len(words)
            if words and all(_LATIN.search(w) or w.replace(".", "").isdigit() for w in words):
                run.append((raw.strip("«»\"'“”„,;:!?()[]"), words, position))
                continue
            if any(missing(word) for _, words, _ in run for word in words):
                while all(word in needs for word in run[-1][1]):
                    run.pop()
                while all(word in needs for word in run[0][1]):
                    run.pop(0)
                start = run[0][2] - len(run[0][1])
                names.append((" ".join(text for text, _, _ in run), start, run[-1][2]))
            run = []
        return names

    def _need_cards(self, query, needs, products, absent):
        """For a missing product, put documented capabilities ahead of adjacent categories."""
        phrases = tuple(dict.fromkeys(c for _, _, categories in needs for c in categories))
        asked = {
            word for word in lemmas(query).split()
            if len(word) > 2 and word not in _REQUEST_WORDS
        }
        ranked = []
        for product in products:
            if product.product_type != _SOFTWARE:
                continue
            leaf = product.category_path[-1] if product.category_path else ""
            rank = _category_rank(leaf, phrases)
            evidence = [_product_evidence(product, need[0]) for need in needs]
            confirmed = bool(evidence) and all(evidence)
            if rank is not None or confirmed:
                overlap = len(asked & set(lemmas(product.name).split()))
                ranked.append((
                    (not confirmed, rank if rank is not None else len(phrases),
                     -overlap, not product.available, product.min_price is None,
                     product.product_key),
                    product, evidence if confirmed else [],
                ))
        label = ", ".join(label for label, _, _ in needs)
        cards = []
        for _, product, evidence in sorted(ranked, key=lambda row: row[0]):
            variants, _ = _select_variants(product, {})
            variant = variants[0] if variants else None
            leaf = product.category_path[-1] if product.category_path else ""
            section = _NEED_SECTION if evidence else _ADJACENT_SECTION
            if evidence:
                finding = f"{section} «{label}». В каталоге указано: {_quoted(evidence)}."
            else:
                finding = f"{section} «{leaf}». Соответствие задаче «{label}» не подтверждено."
            if absent:
                reason = (
                    f"{_quoted(absent)} в каталоге нет. {finding} "
                    f"«{product.name}» — другой продукт, производитель {product.vendor}, "
                    "эквивалентность не подтверждена: сравните функции, "
                    "платформу и условия лицензии."
                )
            else:
                reason = finding
            card = {
                "product_key": product.product_key, "section": section, "score": 1.0,
                "explanation": reason, "relevant": True, "need": label,
                "constraint_status": {}, "variants": [v.to_dict() for v in variants],
                "selected_sku": variant.sku if variant else None,
                "price": variant.price if variant else None,
                "url": variant.url if variant else None,
            }
            if absent:
                card.update(absent=list(absent), role_hint="analog")
            cards.append(card)
        return cards

    def _alternative_search(self, query, products, found, filters):
        """The core's cards, or software alternatives when it understood no requested object.

        The core understood the requested object when it resolved a product, vendor or
        family, or a category named outside context clauses and missing product names,
        e.g. 'сервер для базы знаний'. A category named only in a context clause
        ('…базы знаний на сервере', 'под Windows') is a condition of the request, and one
        inside a missing product's name ('Confluence Server') is part of that name: what
        the core found for it is not offered.

        Otherwise a stated need ('база знаний') adds that need's software first, and a
        named product missing from the catalogue ('Notion Enterprise') is said to be
        missing in every card shown for it. A lexical match on the remaining words is not
        the product asked for either: hardware matched that way ('корпоративной сети',
        'база MAC-адресов') stops being relevant, unless the filters ask for hardware or
        the query names that hardware's category outside a context clause ('сетевой
        адаптер'). The trace call records the absent names, the need, the clauses and
        names the core's entities came from and how many cards left.
        """
        cards = found["results"]
        understanding = found["understanding"]
        entities = understanding["entities"]
        if not entities and understanding["intent"] != "unknown":
            return cards  # The core read hardware (an accessory) from the query's words.
        words = normalize(query).split()
        stems = [lemma(word) for word in words]
        clauses = _context_clauses(words)
        held = _set_aside(entities, stems, clauses) if entities else []
        spans = None
        if held is None:
            # Only a category can be a word of a missing name; a named product is no name
            # missing from the catalogue. Absent names are looked up only then: they cost
            # a pass over the catalogue's names.
            if any(e["kind"] != "category" for e in entities) or not any(
                _LATIN.search(word) for word in words
            ):
                return cards
            spans = self._absent_names(query)
            owners = list(clauses)
            for name, start, end in spans:
                owners[start:end] = [owner or name for owner in owners[start:end]]
            held = _set_aside(entities, stems, owners)
            if held is None:
                return cards
        needs = _needs(query)
        absent = list(dict.fromkeys(
            name for name, _, _ in (self._absent_names(query) if spans is None else spans)
        ))
        if not needs and not absent:
            return cards
        alternatives = self._need_cards(query, needs, products, absent) if needs else []
        label = ", ".join(label for label, _, _ in needs)
        seen = {card["product_key"] for card in alternatives}
        asked = f"запрошено ПО для «{label}»" if needs else f"{_quoted(absent)} в каталоге нет"
        reasons = []
        if conditions := [h for h in held if h not in absent]:
            reasons.append(f"{_quoted(conditions)} — условие запроса, а не запрошенный товар")
        if names := [h for h in held if h in absent]:
            reasons.append(f"слова из названия {_quoted(names)} не задают категорию товара")
        why = "; ".join(reasons)
        head = {stem for stem, clause in zip(stems, clauses, strict=True) if clause is None}
        removed, set_aside, rest = 0, 0, []
        for card in cards:
            if card["product_key"] in seen:
                continue
            path = self.catalog[card["product_key"]].category_path
            if card["relevant"] and held:
                # With entities, only what they matched is relevant: all of it is set aside.
                set_aside += 1
                card = {**card, "relevant": False, "explanation": (
                    f"Не предлагается: {why}; {asked}. " + card["explanation"]
                )}
            elif card["relevant"] and card["product_type"] == _HARDWARE and (
                filters.get("kind") != "hardware"
                and not (path and head & _category_words(path[-1]))
            ):
                removed += 1
                card = {**card, "relevant": False, "explanation": (
                    f"Оборудование не предлагается: {asked}, совпали только отдельные слова. "
                    + card["explanation"]
                )}
            elif card["relevant"] and absent:
                card = {**card, "absent": list(absent), "role_hint": "analog", "explanation": (
                    f"{_quoted(absent)} в каталоге нет: это другой товар, найденный по "
                    "остальным словам запроса; эквивалентность не подтверждена. "
                    + card["explanation"]
                )}
            rest.append(card)
        parts = [f"{_quoted(absent)} в каталоге нет"] if absent else []
        if needs:
            confirmed = sum(card["section"] == _NEED_SECTION for card in alternatives)
            parts.append(
                f"подтверждено по назначению: {confirmed}, смежных: {len(alternatives) - confirmed}"
            )
            if (
                not confirmed
                and any(need[0] == "база знаний" for need in needs)
                and not any(
                    _NO_KNOWLEDGE_BASE in call.args.get("alternatives", {}).get("note", "")
                    for call in self.calls
                )
            ):
                parts.append(_NO_KNOWLEDGE_BASE)
        if held:
            parts.append(f"{why}; найденное по ним не предлагается: {set_aside}")
        if removed:
            parts.append(f"оборудование, совпавшее отдельными словами, не предлагается: {removed}")
        self._alternatives = {
            "absent": absent, "need": label or None, "alternatives": len(alternatives),
            "context": held, "context_removed": set_aside, "hardware_removed": removed,
            "note": "; ".join(parts) + ".",
        }
        return alternatives + sorted(rest, key=lambda card: not card["relevant"])

    @_traced
    def search_catalog(self, query, filters=None, limit=20):
        self._alternatives = None
        filters = filters or {}
        if limit <= 0:
            return []
        if not filters:
            found = search(
                query, self.products, self.index_dir, self.knowledge_dir, limit=max(4, limit),
            )
            cards = self._alternative_search(query, self.products, found, filters)
            return [self._item(c) for c in cards[:limit]]
        eligible = []
        vendor_allowed = {}
        include = {_vendor_key(normalize_vendor(v)) for v in filters.get("vendors_include", [])}
        exclude = {_vendor_key(normalize_vendor(v)) for v in filters.get("vendors_exclude", [])}
        graph = _vendor_graph(self.knowledge_dir) if include or exclude else {}
        for product in self.products:
            if product.vendor not in vendor_allowed:
                forms = _vendor_equivalents(_vendor_key(normalize_vendor(product.vendor)), graph)
                vendor_allowed[product.vendor] = (
                    (not include or bool(include & forms)) and not exclude & forms
                )
            if not vendor_allowed[product.vendor]:
                continue
            if filters.get("kind") and _KINDS.get(product.product_type) != filters["kind"]:
                continue
            category = filters.get("category")
            if category and not any(normalize(category) == normalize(c) for c in (
                *product.category_ids, *product.category_path,
            )):
                continue
            eligible.append(product)
        eligible = self._category_candidates(query, eligible)
        if not eligible:
            return []
        # Filters define the retrieval universe, before interpretation and scoring.
        # The core's four-card fallback remains for unfiltered callers only.
        found = search(query, eligible, self.index_dir, self.knowledge_dir,
                       limit=max(4, limit * 2))
        cards = self._alternative_search(query, eligible, found, filters)
        return [self._item(c) for c in cards if c.get("relevant")][:limit]

    @_traced
    def get_product(self, product_key):
        product = self.catalog.get(product_key)
        if product is None:
            return {}
        return {
            "product_key": product_key, "title": product.name, "vendor": product.vendor,
            "vendor_url": product.vendor_url,
            "category": list(product.category_path), "category_path": list(product.category_path),
            "description": product.description[:1000],
            "variants": [{
                "sku": v.sku, "price": v.price, "currency": v.currency, "url": v.url,
                "params": deepcopy(v.params),
            } for v in product.variants],
        }

    @_traced
    def select_sku(self, product_key, constraints):
        """Use search's minimal identity query and its shared per-SKU selector.

        rank has no public structured-constraint selector. Search(product.name,
        [product]) supplies the real identity card; _select_variants is the exact
        path search uses. Apply structured requirements there without translating
        them to free text and reparsing (which could lose edition or unknown keys).
        Free-text OS and edition values use understand's own constraint parser;
        unsupported values stay unknown. Budget annotates the chosen
        SKU, never substituting another currency or another SKU's price.
        """
        requested = {k: v for k, v in constraints.items() if v is not None}
        product = self.catalog.get(product_key)
        checks = {k: "unknown" for k in requested}
        selected = None
        if product is not None:
            card = search(product.name, [product], knowledge_dir=self.knowledge_dir)["results"][0]
            candidate = Product.from_dict({**product.to_dict(), "variants": card["variants"]})
            core = {k: v for k, v in requested.items() if k != "budget_rub"}
            if "os" in core:
                values = core.pop("os")
                values = [values] if isinstance(values, str) else values
                parsed = [_constraints(normalize(v)).get("os") for v in values]
                if parsed and all(parsed):
                    core["os"] = list(dict.fromkeys(os for group in parsed for os in group))
            if "edition" in core:
                value = normalize(core.pop("edition"))
                edition = _constraints(value).get("edition")
                # A structured edition can be a label without its syntax word.
                # Only complete catalogue edition labels justify that expansion;
                # an unfamiliar abbreviation such as SE remains unknown.
                if edition is None:
                    proposed = _constraints(value + " edition").get("edition")
                    known = {_constraints(normalize(p.name)).get("edition")
                             for p in [product, *product.variants]}
                    if proposed in known:
                        edition = proposed
                if edition is not None:
                    core["edition"] = edition
            variants, status = _select_variants(candidate, core)
            checks.update(status)
            selected = variants[0] if variants else None
        if selected and "budget_rub" in requested:
            if selected.price is not None and selected.currency.upper() in {"RUB", "RUR"}:
                checks["budget_rub"] = (
                    "match" if selected.price <= requested["budget_rub"] else "conflict"
                )
        return {
            "product_key": product_key, "sku": selected.sku if selected else None,
            "price": selected.price if selected else None,
            "currency": selected.currency if selected else None,
            "url": selected.url if selected else None, "checks": checks,
        }

    @_traced
    def find_analogs(self, product_key, limit=4):
        product = self.catalog.get(product_key)
        if product is None or limit <= 0:
            return []
        cards = [self._item(c) for c in recommend(
            product.name, self.products, [product_key], self.knowledge_dir,
        ) if c["relation"] == "alternative"]
        seen = {product_key, *(c["product_key"] for c in cards)}
        for row in self.knowledge:
            if row["type"] not in {"alternative", "successor"} or row["verified_on"] > (
                date.today().isoformat()
            ):
                continue
            source = row["source"]
            family = source.removeprefix("family:")
            if source != product_key and not _family_member(product, family):
                continue
            for entity in _resolve(row, self.products, {}):
                key = entity.get("product_key")
                if key is None or key in seen:
                    continue
                target = self.catalog[key]
                variants, _ = _select_variants(target, {})
                variant = variants[0] if variants else None
                cards.append(self._item({
                    "product_key": key, "section": "Альтернатива", "score": 1.0,
                    "explanation": f"{row['scope']} {row['note']}",
                    "relation": row["type"], "source": row["source_url"],
                    "verified_by": row["verified_by"], "scope": row["scope"],
                    "evidence_status": row["evidence_status"], "provenance": deepcopy(row),
                    "date": row["verified_on"], "selected_sku": variant.sku if variant else None,
                    "price": variant.price if variant else None,
                    "url": variant.url if variant else None,
                }))
                seen.add(key)
        return cards[:limit]

    @_traced
    def cross_sell(self, product_keys, limit=4):
        matched = list(dict.fromkeys(k for k in product_keys if k in self.catalog))
        if not matched or limit <= 0:
            return []
        # recommend validates relationship evidence and calls load_badges for
        # its selected SKU. Preserve gated badges and provenance intact.
        return [self._item(c) for c in recommend(
            "", self.products, matched, self.knowledge_dir,
        ) if c["relation"] in {"complements", "compatible_with"}][:limit]
