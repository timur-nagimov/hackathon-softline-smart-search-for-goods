"""Scoped, cached catalogue prefix suggestions. Treat input sequences as snapshots."""

import re
from bisect import bisect_left
from collections import OrderedDict
from collections.abc import Sequence
from copy import deepcopy
from pathlib import Path

from rapidfuzz import fuzz, process
from rapidfuzz.distance import OSA

from search import project_path
from search.knowledge import load_knowledge
from search.models import Product
from search.normalize import compact, correct_layout, lemmas, normalize, transliterate
from search.price_labels import decimal_price_text
from search.rank import _select_variants
from search.understand import (
    _constraints,
    _english_category_terms,
    _entity_text,
    _family_suffix,
    _identity,
    _match,
    _resolve,
    _vendor_forms,
    understand,
)

_CACHE: OrderedDict = OrderedDict()
_LABELS = {
    "exact": "Совпадение префикса",
    "layout": "Исправлена раскладка",
    "translit": "Транслитерация",
    "typo": "Исправлена опечатка",
    "alias": "Алиас",
    "slang": "Разговорное название",
    "former_name": "Бывшее название в указанной области",
    "successor": "Преемник продукта",
    "normalization": "Нормализация названия",
    "morphology": "Форма слова",
}


def clear_cache() -> None:
    """Invalidate after in-place edits; new catalogue sequences invalidate automatically."""
    _CACHE.clear()


def _spans(text):
    words = text.split()
    return {" ".join(words[start:end]) for start in range(len(words))
            for end in range(start + 1, len(words) + 1)}


class _ResolutionCatalogue:
    """Catalogue-side candidate index; the shared parser still decides identity.

    Keep global fuzzy winners and complete sourced target memberships, rather
    than treating a literal prefix shortlist as the whole catalogue. Ordering of
    selected products is the original feed ordering, including tied candidates.
    """

    def __init__(self, products, rows):
        self.products = products
        self.positions = {p.product_key: i for i, p in enumerate(products)}
        self.forms = {}
        self.words = {}
        self.fuzzy = {}
        self.anchors = set()
        vendors = {}
        for product in products:
            key = product.product_key
            for word in normalize(product.name).split():
                self.words.setdefault(word, set()).add(key)
            for phrase in (product.name, product.vendor):
                if phrase:
                    self.fuzzy.setdefault(normalize(phrase), set()).add(key)
            for phrase in (product.name, product.vendor, *_vendor_forms(product)):
                if not phrase:
                    continue
                text = normalize(phrase)
                for form in (text, compact(text), lemmas(text), transliterate(text)):
                    self.forms.setdefault(form, set()).add(key)
            if product.vendor:
                vendors.setdefault(product.vendor, key)
        definitions = {}
        for row in rows:
            if row['target'].startswith('category:') and 'product_type' in row:
                old = definitions.get(row['target'])
                if old is None or (old.get('vendor') and not row.get('vendor')):
                    definitions[row['target']] = row
        self.rows = []
        for row in _english_category_terms(rows, definitions):
            keys = set()
            for entity in _resolve(row, products, definitions):
                keys.update(entity.get('product_keys', []))
                if entity.get('product_key'):
                    keys.add(entity['product_key'])
                if entity.get('vendor') in vendors:
                    keys.add(vendors[entity['vendor']])
            source = normalize(row['source'])
            self.rows.append((source, keys))
            if row['type'] in {'alias', 'slang'}:
                self.fuzzy.setdefault(source, set()).update(keys)
            if not row['target'].startswith('category:'):
                # Family availability/qualification is global evidence even when
                # a different spelling of its source was typed.
                self.anchors.update(keys)

    def select(self, query):
        forms = {normalize(query)}
        for direction in ('ru_to_en', 'en_to_ru'):
            forms.add(normalize(correct_layout(query, direction)))
        forms.update(transliterate(form) for form in tuple(forms))
        keys = set(self.anchors)
        for form in forms:
            for view in (form, lemmas(form), transliterate(form)):
                for span in _spans(view):
                    keys.update(self.forms.get(span, ()))
                    keys.update(self.forms.get(compact(span), ()))
            identity = _identity(_entity_text(form))
            # The parser also recognizes whole requested identities inside a
            # longer catalogue title and historical SKU years. A word intersection
            # retains those names even when no complete title occurs in the query.
            words = identity.split()
            if words:
                members = [self.words.get(word, set()) for word in words]
                keys.update(set.intersection(*members))
            if len(identity) >= 5 and any(c.isalpha() for c in identity):
                matches = process.extract(identity, self.fuzzy.keys(), scorer=fuzz.ratio,
                                          score_cutoff=84, limit=3)
                for phrase, score, _ in matches:
                    if matches[0][1] - score <= 3:
                        keys.update(self.fuzzy[phrase])
            for source, members in self.rows:
                if _match(_entity_text(form), source) or _family_suffix(form, source):
                    keys.update(members)
        return [self.products[i] for i in sorted(self.positions[key] for key in keys)]


class _Vocabulary:
    def __init__(self, products, directory):
        self.products = products  # Retain identity for the lifetime of the cache key.
        self.by_key = {p.product_key: p for p in products}
        self.entries: dict[str, list[dict]] = {}
        self.resolutions: OrderedDict = OrderedDict()
        self.fuzzy_prefixes = {}
        self.fuzzy_lengths = {}
        vendors: dict[str, list[str]] = {}
        for p in products:
            self.add(p.name, [p.product_key], "exact", 0)
            if p.vendor:
                vendors.setdefault(p.vendor, []).append(p.product_key)
        for vendor, keys in vendors.items():
            self.add(vendor, keys, "exact", 2)
        rows = load_knowledge(directory)
        self.resolution_catalogue = _ResolutionCatalogue(products, rows)
        for row in rows:
            if row["type"] not in {"alias", "slang", "former_name", "successor"}:
                continue
            resolved = understand(row["source"], products, directory)
            added = False
            for entity in resolved.entities:
                if entity.get("target") != row["target"]:
                    continue
                keys = entity.get("product_keys", [])
                if entity.get("product_key"):
                    keys = [entity["product_key"]]
                    if family := entity.get("family"):
                        # Family references identify products, not incidental mentions
                        # in add-on/compatibility names such as «Backup for MDaemon».
                        name = re.sub(
                            r"^(?:программа|облачная платформа)\s+",
                            "",
                            self.by_key[keys[0]].name.casefold(),
                        )
                        if not compact(name).startswith(compact(family)):
                            continue
                elif entity["kind"] == "vendor":
                    keys = vendors.get(entity["vendor"], [])
                if keys:
                    added = True
                    self.add(
                        row["source"],
                        keys,
                        entity["mechanism"],
                        3 if row["type"] == "successor" else 1,
                        resolved.sources,
                        entity if entity["kind"] == "category" else None,
                        generic_category=row.get("generic_category", False),
                    )
            # An absent category cannot scope suggestions; an empty term would
            # instead suppress layout fallback for prefixes such as «U» → «Г».
            if not added and not row["target"].startswith("category:"):
                # Recognition survives a missing catalogue target. Otherwise an
                # explicit different edition (e.g. MaxPatrol VM) could fall through
                # to fuzzy EPP candidates and be misrepresented as a spelling error.
                self.entries.setdefault(compact(row["source"]), [])
        self.terms = sorted(self.entries)
        # Prefixes of every word after the first: «Бэкап» finds «Кибер Бэкап».
        inner: dict[str, list[str]] = {}
        for p in products:
            words = normalize(p.name).split()
            for start in range(1, len(words)):
                keys = inner.setdefault("".join(words[start:]), [])
                if not keys or keys[-1] != p.product_key:
                    keys.append(p.product_key)
        self.inner = inner
        self.inner_terms = sorted(inner)
        # Keep category completion independent: adding a category must not change
        # product/query matching, fuzzy precedence or semantic category scoping.
        self.leaves: dict[str, list[dict]] = {}
        self.category_members: dict[str, set[str]] = {}
        for product in products:
            if product.category_ids and product.category_path:
                # The feed retains the first offer's path; later offers may add
                # further category IDs without adding corresponding path names.
                category_id = product.category_ids[0]
                name = product.category_path[-1]
                term = compact(name)
                category = {"category_id": category_id, "name": name}
                if term and category not in self.leaves.setdefault(term, []):
                    self.leaves[term].append(category)
        for product in products:
            for category_id in product.category_ids:
                self.category_members.setdefault(category_id, set()).add(product.product_key)
        for entries in self.entries.values():
            for entry in entries:
                if category := entry["category"]:
                    category_id = category.get("category_id") or category["target"]
                    self.category_members.setdefault(category_id, set()).update(entry["keys"])
        priced = {
            p.product_key for p in products if any(v.price is not None for v in p.variants)
        }
        self.category_counts = {
            category_id: len(keys & priced)
            for category_id, keys in self.category_members.items()
        }
        self.leaf_terms = sorted(self.leaves)

    def add(self, phrase, keys, mechanism, priority, sources=None, category=None,
            generic_category=False):
        if term := compact(phrase):
            self.entries.setdefault(term, []).append(
                {
                    "query": phrase,
                    "keys": keys,
                    "mechanism": mechanism,
                    "priority": priority,
                    "sources": sources or [],
                    "category": category,
                    "generic_category": generic_category,
                }
            )

    def prefix(self, text, terms=None):
        terms = self.terms if terms is None else terms
        return terms[
            bisect_left(terms, text) : bisect_left(terms, text + chr(0x10FFFF))
        ]

    def inner_entries(self, text):
        keys = []
        if len(text) < 3:  # One or two letters are too ambiguous to match mid-name.
            return []
        for term in self.prefix(text, self.inner_terms):
            keys.extend(k for k in self.inner[term] if k not in keys)
        return [
            {"query": self.by_key[key].name, "keys": [key], "mechanism": "exact",
             "priority": 4, "sources": [], "category": None}
            for key in keys
        ]

    def fuzzy(self, text, terms=None):
        if len(text) < 4 or not text.isalpha():
            return []
        terms = self.terms if terms is None else terms
        if id(terms) not in self.fuzzy_lengths:
            self.fuzzy_lengths[id(terms)] = (terms, max(map(len, terms), default=0))
        if len(text) > self.fuzzy_lengths[id(terms)][1]:
            return []
        threshold = 1 if len(text) < 9 else 2
        matches = {}
        for length in range(max(1, len(text) - threshold), len(text) + threshold + 1):
            key = (id(terms), length)
            if key not in self.fuzzy_prefixes:
                prefixes = {}
                for term in terms:
                    prefixes.setdefault(term[:length], []).append(term)
                # Retain the terms reference alongside its identity cache key.
                self.fuzzy_prefixes[key] = (terms, prefixes)
            _, prefixes = self.fuzzy_prefixes[key]
            # Batch scoring uses the same OSA distance/cutoff as the original
            # scan. Catalogue prefixes are reused across unrelated new inputs;
            # no query answers or measured query strings are prefilled.
            for prefix, distance, _ in process.extract_iter(
                text, prefixes.keys(), scorer=OSA.distance, score_cutoff=threshold
            ):
                for term in prefixes[prefix]:
                    if len(term) >= len(text):
                        matches[term] = min(matches.get(term, threshold + 1), distance)
        return [term for term in sorted(matches, key=lambda term: (matches[term], term))[:24]]

    def resolve(self, query, directory):
        """Cache complete identity evidence within this catalogue/knowledge snapshot."""
        if query not in self.resolutions:
            candidates = self.resolution_catalogue.select(query)
            self.resolutions[query] = understand(query, candidates, directory)
            if len(self.resolutions) > 256:
                self.resolutions.popitem(last=False)
        self.resolutions.move_to_end(query)
        return self.resolutions[query]


def _resolved_entries(query, resolved, vocab):
    # Qualified-family resolution validates the complete requested label. Other
    # entities must cover the whole parsed identity in their display or sourced
    # alias; a contained short alias alone cannot discard unknown identity words.
    forms = [query, *(correct_layout(query, d) for d in ("ru_to_en", "en_to_ru"))]
    identities = {
        compact(transliterate(_identity(_entity_text(normalize(form))))) for form in forms
    } - {""}
    entries = []
    for entity in resolved.entities:
        key = entity.get("product_key")
        if key not in vocab.by_key or entity["kind"] not in {"product", "successor"}:
            continue
        product = vocab.by_key[key]
        observed = {
            compact(transliterate(_identity(normalize(phrase))))
            for phrase in (product.name, entity.get("matched", ""))
        }
        covered = any(identity in phrase for identity in identities for phrase in observed)
        # The parser may have repaired edition syntax across a version span.
        # Permit that one edit in the complete identity, never a dropped label.
        repaired = (
            resolved.constraints.get("edition")
            and entity["mechanism"] == "typo"
            and any(
                OSA.distance(identity, phrase, score_cutoff=1) <= 1
                for identity in identities for phrase in observed
            )
        )
        if not entity.get("requested_identity") and not covered and not repaired:
            continue
        entries.append(
            {
                "query": product.name,
                "keys": [key],
                "mechanism": entity["mechanism"],
                "priority": 1,
                "sources": resolved.sources,
                "category": None,
            }
        )
    return entries


def _layout_word(query, direction):
    """Keyboard-layout conversion, or None when it does not read as a word.

    «бэк» becomes «,'r», because the letters б and э land on punctuation keys.
    Typed punctuation may stay.
    """
    raw = correct_layout(query, direction)
    plausible = all(
        after.isalpha()
        for before, after in zip(query.casefold(), raw, strict=True)
        if before.isalpha()
    )
    return raw if plausible and compact(raw) else None


def _leaf_categories(query, vocab, *, allow_typo=True, with_mechanism=False):
    text = compact(query)
    terms = vocab.prefix(text, vocab.leaf_terms)
    mechanism = "exact"
    if not terms:
        for direction in ("ru_to_en", "en_to_ru"):
            raw = _layout_word(query, direction)
            terms = vocab.prefix(compact(raw), vocab.leaf_terms) if raw else []
            if terms:
                mechanism = "layout"
                break
    if not terms:
        transformed = compact(transliterate(query))
        terms = vocab.prefix(transformed, vocab.leaf_terms) if transformed != text else []
        if terms:
            mechanism = "translit"
    if not terms and allow_typo:
        terms = vocab.fuzzy(text, vocab.leaf_terms)
        mechanism = "typo"
    return [
        {**category, **({"mechanism": mechanism} if with_mechanism else {})}
        for term in terms for category in vocab.leaves[term]
    ]


def _vocabulary(products, knowledge_dir):
    directory = project_path(knowledge_dir)
    stamp = tuple(
        (str(p), p.stat().st_mtime_ns, p.stat().st_size)
        for p in (directory / "aliases.yaml", directory / "intents.yaml")
        if p.is_file()
    )
    key = (id(products), len(products), str(directory), stamp)
    if key not in _CACHE:
        _CACHE[key] = _Vocabulary(products, directory)
        if len(_CACHE) > 4:
            _CACHE.popitem(last=False)
    _CACHE.move_to_end(key)
    return _CACHE[key]


def _variant(product, constraints):
    if not product.variants:
        return None
    if constraints:
        variants, status = _select_variants(product, constraints)
        if any(status.get(key) == "conflict" for key in ("version", "year", "edition")):
            return None
        return variants[0]
    return min(
        product.variants,
        key=lambda v: (not v.available, v.price is None, v.price or float("inf"), v.sku),
    )


def suggest(
    query: str, products: Sequence[Product], knowledge_dir: str | Path = "knowledge", limit: int = 8
) -> dict:
    """Return query/category/product groups, each bounded by limit, from one character."""
    output = {"queries": [], "categories": [], "products": []}
    text = compact(query)
    if not text or limit <= 0:
        return output
    vocab = _vocabulary(products, knowledge_dir)
    terms = vocab.prefix(text)
    correction = None
    # Category scoping counts the letters that actually matched: punctuation
    # keys compact away in a layout fix, so «Бэк» completes the one letter «r».
    # A longer transliteration never makes a short input scope.
    scope_length = len(text)
    scope_text = normalize(query)
    inner = [] if terms else vocab.inner_entries(text)
    if not terms and not inner:
        # The е/э spelling variants stay in the own script, so they come first.
        for variant in (compact(text.replace("э", "е")), compact(text.replace("е", "э"))):
            if variant != text:
                terms, inner = vocab.prefix(variant), vocab.inner_entries(variant)
                if terms or inner:
                    correction = "normalization"
                    break
    if not terms and not inner:
        for direction in ("ru_to_en", "en_to_ru"):
            raw = _layout_word(query, direction)
            if raw is None:
                continue
            corrected = compact(raw)
            terms = vocab.prefix(corrected)
            inner = [] if terms else vocab.inner_entries(corrected)
            if terms or inner:
                correction = "layout"
                scope_length = min(scope_length, len(corrected))
                scope_text = normalize(raw)
                break
    if not terms and not inner:
        # «линукс» → linux; «кс» is the usual spelling of the Latin x.
        for variant in (
            compact(transliterate(text)), compact(transliterate(text.replace("кс", "x")))
        ):
            if variant != text:
                terms, inner = vocab.prefix(variant), vocab.inner_entries(variant)
                if terms or inner:
                    correction = "translit"
                    scope_length = min(scope_length, len(variant))
                    scope_text = normalize(transliterate(query))
                    break
    entries = [entry for term in terms for entry in vocab.entries[term]] + inner
    leaves = _leaf_categories(query, vocab, allow_typo=not entries, with_mechanism=True)
    direct_leaves = [category for category in leaves if category["mechanism"] != "typo"]
    constraints = _constraints(normalize(query))
    if not entries:
        resolved = vocab.resolve(query, knowledge_dir)
        if resolved.constraints.get("unavailable_identity"):
            return output
        constraints = resolved.constraints
        entries = _resolved_entries(query, resolved, vocab)
        if entries:
            correction = None  # Each entity carries its actual interpretation mechanism.
        elif not terms:
            terms = vocab.fuzzy(text)
            correction = "typo" if terms else None
            entries = [entry for term in terms for entry in vocab.entries[term]]
    category_fallback = not entries
    if category_fallback:
        # A literal category completion can supply its catalogue members when
        # the existing product/alias matcher has no suggestions of its own.
        entries = [
            {
                "query": category["name"],
                "keys": sorted(vocab.category_members[category["category_id"]]),
                "mechanism": category["mechanism"],
                "priority": 0,
                "sources": [],
                "category": {**category, "target": category["category_id"]},
            }
            for category in leaves
        ]
        if entries:
            correction = None
    # A short category prefix proposes its nearest expression first: «серв»
    # means «сервер», while explicit «серверное п» retains its software scope.
    # Generic multiword categories must not narrow an ambiguous first word:
    # «Ска» / «сканер» can mean hardware; «сканер уяз» names the software task.
    scoped = [
        entry for entry in entries if entry["category"] and (
            not entry.get("generic_category")
            or compact(entry["query"]) == compact(scope_text)
            or scope_text.startswith(normalize(entry["query"]).split()[0] + " ")
        )
    ]
    if scoped and scope_length >= 3 and not category_fallback:
        shortest = min(len(compact(entry["query"])) for entry in scoped)
        targets = {
            entry["category"]["target"]
            for entry in scoped
            if len(compact(entry["query"])) == shortest
        }
        entries = [
            entry
            for entry in entries
            if not entry["category"] or entry["category"]["target"] in targets
        ]
        members = {key for entry in entries if entry["category"] for key in entry["keys"]}
        # «серв» also prefixes «Сервис-Склад» and «Серверная платформа».
        # Resolved category identity governs ambiguous partial product names;
        # a full exact catalogue identity and a longer explicit prefix survive.
        entries = [
            dict(entry, keys=keys)
            for entry in entries
            if (
                keys := (
                    entry["keys"]
                    if compact(entry["query"]) == text and entry["priority"] == 0
                    else [key for key in entry["keys"] if key in members]
                )
            )
        ]
    entries.sort(key=lambda e: (e["priority"], len(compact(e["query"])), e["query"]))
    seen_queries, seen_categories, seen_products = set(), set(), set()
    selected = {}
    own_categories = []
    for entry in entries:
        keys = entry["keys"]
        if any(key in constraints for key in ("version", "year", "edition")):
            # Filter before emitting query/category completions too: an unavailable
            # release must not advertise a contradictory canonical display title.
            for key in keys:
                if key not in selected:
                    selected[key] = _variant(vocab.by_key[key], constraints)
            keys = [key for key in keys if selected[key] is not None]
            if not keys:
                continue
        mechanism = correction or entry["mechanism"]
        explanation = _LABELS.get(mechanism, mechanism)
        if entry["query"] not in seen_queries and len(output["queries"]) < limit:
            output["queries"].append(
                {
                    "query": entry["query"],
                    "explanation": explanation,
                    "mechanism": mechanism,
                    "sources": entry["sources"],
                }
            )
            seen_queries.add(entry["query"])
        category = entry["category"]
        for key in keys:
            p = vocab.by_key[key]
            category_allowed = mechanism != "typo" or not direct_leaves
            if (category_allowed and not category_fallback
                    and p.category_ids and p.category_path):
                own_categories.append({
                    "category_id": p.category_ids[0], "name": p.category_path[-1],
                })
            categories = []
            if category:
                categories = [(category.get("category_id") or category["target"], entry["query"])]
            elif p.category_ids and p.category_path:
                categories = [(p.category_ids[0], p.category_path[-1])]
            for category_id, name in categories if category_allowed else []:
                if category_id not in seen_categories and len(output["categories"]) < limit:
                    output["categories"].append(
                        {
                            "category_id": category_id,
                            "name": name,
                            "count": vocab.category_counts.get(category_id, 0),
                        }
                    )
                    seen_categories.add(category_id)
            if key in seen_products or len(output["products"]) >= limit or not p.variants:
                continue
            variant = selected[key] if key in selected else _variant(p, constraints)
            if variant is None:
                continue
            currency = "₽" if variant.currency in {"RUR", "RUB"} else variant.currency
            output["products"].append(
                {
                    "product_key": key,
                    "name": p.name,
                    "price": variant.price,
                    "price_label": "Цена по запросу"
                    if variant.price is None
                    else f"{decimal_price_text(variant.price)} {currency}",
                    "url": variant.url,
                    "picture": variant.picture or p.picture,
                    "explanation": explanation,
                    "mechanism": mechanism,
                    "sources": entry["sources"],
                }
            )
            seen_products.add(key)
    # The shortest sourced scope governs ambiguous prefixes such as «серв».
    # Its products' own leaves precede incidental literal matches (Серверное ПО).
    direct = direct_leaves
    typos = [c for c in leaves if c["mechanism"] == "typo"]
    server_scope = any(entry["category"]["target"] == "category:servers" for entry in scoped)
    candidates = (
        [*own_categories, *direct, *output["categories"], *typos]
        if server_scope and scope_length >= 3 and not category_fallback
        else [*direct, *own_categories, *output["categories"], *typos]
    )
    categories = []
    seen_categories = set()
    for category in candidates:
        category_id = category["category_id"]
        if category_id in seen_categories or not vocab.category_members.get(category_id):
            continue
        categories.append({
            "category_id": category_id, "name": category["name"],
            "count": vocab.category_counts[category_id],
        })
        seen_categories.add(category_id)
    priced = [category for category in categories if category["count"] > 0]
    output["categories"] = (priced or categories)[:limit]
    return deepcopy(output)
