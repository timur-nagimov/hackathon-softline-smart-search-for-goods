"""JSON catalogue tools over the existing retrieval, SKU and evidence paths."""

from copy import deepcopy
from datetime import date
from functools import lru_cache, wraps
from inspect import signature
from pathlib import Path
from time import perf_counter

import yaml

from search import project_path
from search.agent.contracts import ToolCall
from search.feed import normalize_vendor
from search.knowledge import load_knowledge
from search.models import Product
from search.normalize import lemmas, normalize
from search.rank import _select_variants, search
from search.recommend import recommend
from search.understand import _constraints, _family_member, _resolve, _vendor_key

_KINDS = {"софт": "software", "электроника": "hardware", "услуга": "service"}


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

    @_traced
    def search_catalog(self, query, filters=None, limit=20):
        filters = filters or {}
        if limit <= 0:
            return []
        if not filters:
            return [self._item(c) for c in search(
                query, self.products, self.index_dir, self.knowledge_dir,
                limit=max(4, limit),
            )["results"][:limit]]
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
        cards = search(query, eligible, self.index_dir, self.knowledge_dir,
                       limit=max(4, limit * 2))["results"]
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
