"""JSON catalogue tools over the existing retrieval, SKU and evidence paths."""

from copy import deepcopy
from datetime import date
from functools import wraps
from inspect import signature
from time import perf_counter
from urllib.parse import unquote, urlsplit

from search.agent.contracts import ToolCall
from search.feed import normalize_vendor
from search.knowledge import load_knowledge
from search.models import Product
from search.normalize import normalize
from search.rank import _select_variants, search
from search.recommend import recommend
from search.understand import _resolve, _vendor_forms, _vendor_key

_KINDS = {"софт": "software", "электроника": "hardware", "услуга": "service"}


def vendor_matches(vendor, requested, *, knowledge_dir="knowledge", vendor_url=None):
    """Compare complete names using sourced aliases and a corroborated vendor URL.

    A bilingual storefront slug needs a vendor-target knowledge row whose evidence
    hostname contains that exact brand label. An arbitrary URL cannot rename a
    vendor. Unknown names retain exact normalized matching.
    """
    key = _vendor_key(normalize_vendor(vendor))
    expected = _vendor_key(normalize_vendor(requested))
    if key == expected:
        return True
    forms = {_vendor_key(n) for n in _vendor_forms(Product(
        "", "", vendor=vendor, vendor_url=vendor_url,
    ))}
    url = urlsplit(vendor_url or "")
    slug = normalize(unquote(url.path.rstrip("/").rsplit("/", 1)[-1]))
    rows = [r for r in load_knowledge(knowledge_dir)
            if r["type"] in {"alias", "slang", "former_name"}
            and r["target"].startswith("vendor:")]
    while True:
        previous = set(forms)
        for row in rows:
            aliases = {_vendor_key(row["source"]), _vendor_key(row["target"].split(":", 1)[1])}
            if forms & aliases:
                forms.update(aliases)
                host = urlsplit(row["source_url"]).hostname or ""
                if url.scheme in {"http", "https"} and url.netloc and slug and (
                    slug in host.split(".")
                ):
                    forms.add(_vendor_key(slug))
        if forms == previous:
            return expected in forms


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
            self.calls.append(ToolCall(
                method.__name__, snapshot,
                len(result) if isinstance(result, list) else int(bool(result)),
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
        self._vendor_urls = {p.vendor: p.vendor_url for p in self.products if p.vendor_url}

    def vendor_matches(self, vendor: str, requested: str) -> bool:
        """Compare complete canonical vendor names and corroborated aliases."""
        return vendor_matches(vendor, requested, knowledge_dir=self.knowledge_dir,
                              vendor_url=self._vendor_urls.get(vendor))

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

    @_traced
    def search_catalog(self, query, filters=None, limit=20):
        filters = filters or {}
        if limit <= 0:
            return []
        # Retrieve before filtering so excluded vendors cannot hide eligible
        # products below the requested result count.
        cards = search(query, self.products, self.index_dir, self.knowledge_dir,
                       limit=len(self.products))["results"]
        results = []
        for card in cards:
            product = self.catalog[card["product_key"]]
            include = filters.get("vendors_include", [])
            exclude = filters.get("vendors_exclude", [])
            if include and not any(self.vendor_matches(product.vendor, v) for v in include):
                continue
            if any(self.vendor_matches(product.vendor, v) for v in exclude):
                continue
            if filters.get("kind") and _KINDS.get(product.product_type) != filters["kind"]:
                continue
            category = filters.get("category")
            if category and not any(normalize(category) == normalize(c) for c in (
                *product.category_ids, *product.category_path,
            )):
                continue
            results.append(self._item(card))
            if len(results) == limit:
                break
        return results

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
        TaskRecord's scalar os maps to rank's list. Budget annotates the chosen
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
            if isinstance(core.get("os"), str):
                core["os"] = [core["os"]]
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
            if row["source"] != product_key and normalize(row["source"]) != normalize(product.name):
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
