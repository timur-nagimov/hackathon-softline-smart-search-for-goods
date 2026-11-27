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


def _source_configuration_identity(product: Product) -> dict[str, Any] | None:
    """Prove reviewed INFERIT platforms or exact duplicate laptop offers.

    Source strings are deliberately exact here. A laptop article alone, or an
    INFERIT chassis prefix alone, cannot establish model identity.
    """
    category = product.category_ids
    laptop = category == ["70824"]
    inferit = category == ["86563"] and product.vendor == "Инферит"
    if not (laptop or inferit):
        return None
    if (product.product_type != "электроника" or not product.vendor
            or product.raw_fields.get("vendor") != product.vendor
            or product.raw_fields.get("group_id") or not product.variants
            or (inferit and product.raw_fields.get("complete_server") is False)):
        return None
    identity = None
    evidence = []
    for variant in product.variants:
        fields = variant.raw_fields.get("fields", {})
        attributes = variant.raw_fields.get("attributes", {})
        if not isinstance(fields, dict) or not isinstance(attributes, dict):
            return None
        if (attributes.get("id") != variant.sku or "group_id" in attributes
                or fields.get("vendor") != [product.vendor]
                or fields.get("categoryId") != category
                or fields.get("name") != [variant.name]
                or fields.get("url") != [variant.url]
                or variant.name != product.name):
            return None
        params = variant.params
        if any(not isinstance(p, dict) or not isinstance(p.get("name"), str)
               or not isinstance(p.get("value"), str)
               or (p.get("unit") is not None and not isinstance(p["unit"], str))
               for p in params):
            return None
        if [p["value"] for p in params if p["name"] == "Тип продукта"] != ["электроника"]:
            return None
        if laptop:
            if (not variant.name.startswith("Ноутбук ") or not variant.vendor_code
                    or fields.get("vendorCode") != [variant.vendor_code]):
                return None
            current = ("exact-laptop", product.vendor, variant.vendor_code,
                       variant.name, category[0], params)
            proof = {"mpn": {"field": "vendorCode", "value": variant.vendor_code},
                     "parameters": params}
        else:
            platform, separator, configuration = variant.name.partition("/")
            if (not separator or not configuration.strip()
                    or re.fullmatch(r"Сервер INFERIT RS[0-9]{3} R[0-9]+G[0-9]+D[0-9]+",
                                    platform) is None):
                return None
            model = platform.removeprefix("Сервер INFERIT ")
            if any(p["name"] in {"Модель", "Модель сервера"}
                   and p["value"] not in {model, "INFERIT " + model, platform}
                   for p in params):
                return None
            current = ("inferit-platform", product.vendor, platform, category[0])
            proof = {"platform": {"field": "name before first /", "value": platform},
                     "review": "https://inferit.com/configure/server", "date": "2026-11-27"}
        # Compare the entire identity for every original offer within a Product.
        if identity is not None and identity != current:
            return None
        identity = current
        evidence.append({"source": "каталог", "sku": variant.sku, "url": variant.url,
                         "vendor": {"field": "vendor", "value": product.vendor},
                         "name": {"field": "name", "value": variant.name},
                         "category": {"field": "categoryId", "value": category[0]}, **proof})
    # Serialization also creates fresh parameter evidence, independent of callers.
    return json.loads(json.dumps({
        "key": "hardware-family:" + json.dumps(identity, ensure_ascii=False,
                                                sort_keys=True, separators=(",", ":")),
        "proven": True, "evidence": evidence,
    }, ensure_ascii=False))


def hardware_family_identity(product: Product) -> dict[str, Any]:
    """Return a derived key, proof flag and fresh source evidence without mutation.

    An unconfirmed result preserves the *exact* original product_key. A proven
    result describes model identity only, never compatibility or query relevance.
    No cross-call state, filesystem access, URL heuristics or CPU inference.
    """
    configuration = _source_configuration_identity(product)
    if configuration is not None:
        return configuration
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
