"""Conservative, independently callable hardware family evidence.

Complete rack-server titles need independent vendor and series corroboration.
See docs/hardware-family-identity.md for this deliberately narrow grammar.
"""

import json
import re
from typing import Any

from search.models import Product

_REVIEW = "docs/audits/family-diversity/README.md#minimal-server-failure-witness"


def _text(value: Any) -> str:
    # Preserve punctuation/model suffixes: they may distinguish actual models.
    return " ".join(value.split()).casefold() if isinstance(value, str) else ""


def hardware_family_identity(product: Product) -> dict[str, Any]:
    """Return a derived key, proof flag and fresh source evidence without mutation.

    An unconfirmed result preserves the *exact* original product_key. A proven
    result describes model identity only, never compatibility or query relevance.
    No cross-call state, filesystem access, URL heuristics or CPU inference.
    """
    unknown = {"key": product.product_key, "proven": False, "evidence": []}
    if (
        product.product_type != "электроника"
        or not _text(product.vendor)
        or _text(product.raw_fields.get("vendor")) != _text(product.vendor)
        or product.raw_fields.get("group_id")
        or product.raw_fields.get("complete_server") is False
        or product.category_ids != ["86563"]
        or not product.variants
    ):
        return unknown

    evidence = []
    identity = None
    for variant in product.variants:
        fields = variant.raw_fields.get("fields", {})
        attributes = variant.raw_fields.get("attributes", {})
        if not isinstance(fields, dict) or not isinstance(attributes, dict):
            return unknown
        if (
            attributes.get("id") != variant.sku
            or "group_id" in attributes
            or not isinstance(fields.get("vendor"), list)
            or len(fields["vendor"]) != 1
            or _text(fields["vendor"][0]) != _text(product.vendor)
            or fields.get("name") != [variant.name]
            or fields.get("url") != [variant.url]
            or _text(variant.name) != _text(product.name)
            or fields.get("categoryId") != ["86563"]
        ):
            return unknown

        params = variant.params
        if any(not isinstance(p, dict) or "name" not in p or "value" not in p
               for p in params):
            return unknown
        kinds = [p["value"] for p in params if p["name"] == "Тип продукта"]
        series = [p["value"] for p in params if p["name"] == "Серия сервера"]
        if kinds != ["электроника"] or len(series) != 1 or not _text(series[0]):
            return unknown

        vendor, server_series = _text(product.vendor), _text(series[0])
        # Some source series repeat the vendor already present in the title.
        if server_series.startswith(vendor + " "):
            server_series = server_series[len(vendor) + 1:]
        # Anchored full title, not a prefix or a search for any model-looking word.
        # Independent source series and vendor supply the exact title boundaries.
        match = re.fullmatch(
            r"rack-сервер " + re.escape(vendor) + " " + re.escape(server_series)
            + r" ([a-z0-9][a-z0-9.-]{2,39})", _text(variant.name)
        )
        if match is None:
            return unknown
        model = match[1].rstrip(".-")
        if len(model) < 3:
            return unknown
        if not re.search(r"[a-z]", model) or not re.search(r"[0-9]", model):
            return unknown
        current = (vendor, server_series, model)
        if identity is not None and current != identity:
            return unknown
        identity = current
        accepted_models = {model, server_series + " " + model,
                           vendor + " " + server_series + " " + model}

        # An explicit model may corroborate the reviewed title, never override it.
        models = [p for p in params if p["name"] in {"Модель", "Модель сервера"}]
        if any(_text(p["value"]) not in accepted_models for p in models):
            return unknown
        if any(p["name"] == "Серия ноутбука" for p in params):
            return unknown

        evidence.append({
            "source": "каталог",
            "review": _REVIEW,
            "sku": variant.sku,
            "url": variant.url,
            "vendor": {"field": "vendor", "value": fields["vendor"][0]},
            "model": {"field": "name", "value": fields["name"][0], "identity": model},
            "series": {"field": "param:Серия сервера", "value": series[0]},
            "category": {"field": "categoryId", "value": "86563"},
            "product_type": {"field": "param:Тип продукта", "value": kinds[0]},
            "explicit_models": [{"field": "param:" + p["name"], "value": p["value"]}
                                for p in models],
            "inference": "Complete rack-server title and source server series identify the model; "
                         "CPU, RAM and storage configuration do not define another family.",
        })
    # JSON tuple encoding is unambiguous even for vendor/series punctuation.
    key = "hardware-family:" + json.dumps(identity, ensure_ascii=False, separators=(",", ":"))
    return {"key": key, "proven": True, "evidence": evidence}
