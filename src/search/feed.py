"""Protected streaming YML ingestion and lossless SKU grouping."""

import math
import re
from decimal import Decimal, InvalidOperation, localcontext
from pathlib import Path

from lxml import etree

from search.models import Category, Product, Variant

COMPLETE_SERVER_CATEGORIES = frozenset({"86563", "87268"})


def normalize_vendor(value: str) -> str:
    """Clean spelling without substituting historical companies."""
    value = " ".join(value.split()).strip('«»" ')
    return re.sub(r"^Программы и лицензии\s+", "", value, flags=re.I)


def _price(value: str | None) -> int | float | None:
    """Accept only numbers whose JSON decimal spelling preserves source value."""
    if not value or not value.strip():
        return None
    token = value.strip()
    diagnostic = f"Unsupported catalogue monetary precision: {token[:80]!r}"
    # Bound coefficient parsing and integer expansion, independently of the
    # process Decimal context. Even finite Decimal exponents can be enormous.
    if len(token) > 1024:
        raise ValueError(diagnostic)
    # Decimal removes underscores even where float and monetary syntax reject
    # them. Validate the original token before Decimal can normalize it.
    if not re.fullmatch(r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?", token):
        if re.fullmatch(r"[+-]?(?:inf(?:inity)?|s?nan\d*)", token, flags=re.I):
            raise ValueError(f"Invalid catalogue price: {token[:80]!r}")
        raise ValueError(f"could not convert catalogue price: {token[:80]!r}")
    try:
        with localcontext() as context:
            context.traps[InvalidOperation] = True
            source = Decimal(token)
    except InvalidOperation:
        raise ValueError(diagnostic) from None
    if not source.is_finite() or source < 0:
        raise ValueError(f"Invalid catalogue price: {token[:80]!r}")
    if source.is_zero():
        return None
    if not -324 <= source.adjusted() <= 308:
        raise ValueError(diagnostic)
    number = float(source)
    if not math.isfinite(number) or number == 0:
        raise ValueError(diagnostic)
    if source == source.to_integral_value():
        return int(source)
    if Decimal(str(number)) != source:
        raise ValueError(diagnostic)
    return number


def _monetary_field(offer, name: str) -> int | float | None:
    # Preserve first-field semantics and raw repetitions, but validate every
    # occurrence so unsupported evidence cannot hide behind a valid first one.
    values = []
    for child in offer.findall(name):
        try:
            values.append(_price(child.text))
        except ValueError as error:
            raise ValueError(f"{error} in <{name}> for SKU {offer.get('id')!r}") from None
    return values[0] if values else None


def category_path(category_id: str, categories: dict[str, Category]) -> list[str]:
    result, seen = [], set()
    while category_id:
        if category_id in seen:
            raise ValueError(f"Category cycle at {category_id}")
        seen.add(category_id)
        if category_id not in categories:
            raise ValueError(f"Unknown category {category_id}")
        category = categories[category_id]
        result.append(category.name)
        category_id = category.parent_id
    return result[::-1]


def _check_scalar(element) -> None:
    """Reject child markup rather than losing it through text/findtext reads."""
    if len(element):
        owner = element if element.tag == "category" else element.getparent()
        parameter = f" name={element.get('name')!r}" if element.tag == "param" else ""
        raise ValueError(
            f"Nested XML markup in scalar <{element.tag}>{parameter} "
            f"in {owner.tag} id={owner.get('id')!r}; expected literal or CDATA text"
        )


def _variant(offer) -> Variant:
    fields = {}
    for child in offer:
        if not isinstance(child.tag, str):
            raise ValueError("XML entities are not accepted")
        _check_scalar(child)
        if child.tag != "param":
            fields.setdefault(child.tag, []).append(child.text or "")
    params = [
        {"name": p.get("name", ""), "value": p.text or "", "unit": p.get("unit")}
        for p in offer.findall("param")
    ]
    sku, name, url = offer.get("id"), offer.findtext("name"), offer.findtext("url")
    if not sku or not name or not url:
        raise ValueError("Offer requires id, name and URL")
    return Variant(
        sku=sku,
        name=name,
        url=url,
        price=_monetary_field(offer, "price"),
        oldprice=_monetary_field(offer, "oldprice"),
        currency=offer.findtext("currencyId") or "RUR",
        available=offer.get("available", "false").lower() == "true",
        params=params,
        picture=offer.findtext("picture") or None,
        vendor_code=offer.findtext("vendorCode") or None,
        description=offer.findtext("description") or "",
        raw_fields={"attributes": dict(offer.attrib), "fields": fields},
    )


def parse_feed(path: str | Path) -> list[Product]:
    products, _ = parse_feed_with_categories(path)
    return products


def parse_feed_with_categories(path: str | Path) -> tuple[list[Product], dict[str, Category]]:
    """Release XML subtrees; accept inert shops.dtd, never load it or entities."""
    categories: dict[str, Category] = {}
    products: dict[str, Product] = {}
    context = etree.iterparse(
        str(path),
        events=("start", "end"),
        resolve_entities=False,
        no_network=True,
        load_dtd=False,
        huge_tree=False,
    )
    root = None
    for event, element in context:
        if root is None:
            root = element
            if root.tag != "yml_catalog":
                raise ValueError("Expected yml_catalog")
        info = root.getroottree().docinfo
        if info.doctype and (
            info.system_url != "shops.dtd"
            or info.public_id
            or (info.internalDTD is not None and list(info.internalDTD.iterentities()))
        ):
            raise ValueError("Only the inert standard shops.dtd declaration is accepted")
        if event == "start":
            parent = element.getparent()
            if parent is not None and (
                parent.tag == "category"
                or (parent.getparent() is not None and parent.getparent().tag == "offer")
            ):
                # Reject before a nested category/offer can be consumed and cleared.
                _check_scalar(parent)
        if event != "end" or element.tag not in {"category", "offer"}:
            continue
        if element.tag == "category":
            _check_scalar(element)
            identity = element.get("id")
            if not identity or identity in categories:
                raise ValueError("Missing or duplicate category id")
            categories[identity] = Category(identity, element.text or "", element.get("parentId"))
        else:
            variant = _variant(element)
            kinds = [p["value"] for p in variant.params if p["name"] == "Тип продукта"]
            kind = kinds[0] if kinds else "софт"
            if kind not in {"софт", "электроника", "услуга"}:
                raise ValueError(f"Unknown product type: {kind}")
            group = element.get("group_id")
            if kind == "софт" and not group:
                raise ValueError("Software offer requires group_id")
            key = f"group:{group}" if kind == "софт" else f"url:{variant.url}"
            if kind == "софт" and group not in categories:
                raise ValueError(f"Unknown software group {group}")
            category_id = element.findtext("categoryId")
            if not category_id:
                raise ValueError("Offer requires categoryId")
            if kind == "софт" and category_id == group:
                category_id = categories[group].parent_id
            path_names = category_path(category_id, categories)
            if key not in products:
                raw_vendor = element.findtext("vendor") or ""
                products[key] = Product(
                    product_key=key,
                    name=categories[group].name if kind == "софт" else variant.name,
                    vendor=normalize_vendor(raw_vendor),
                    vendor_url=element.findtext("vendorUrl") or None,
                    category_path=path_names,
                    product_type=kind,
                    picture=variant.picture,
                    description=variant.description,
                    raw_fields={
                        "vendor": raw_vendor,
                        "catalog_date": root.get("date"),
                        "group_id": group,
                        "complete_server": kind == "электроника"
                        and category_id in COMPLETE_SERVER_CATEGORIES,
                    },
                )
            product = products[key]
            if category_id not in product.category_ids:
                product.category_ids.append(category_id)
            product.variants.append(variant)
            product.available |= variant.available
            if variant.price is not None:
                product.min_price = min(product.min_price or variant.price, variant.price)
        element.clear()
        while element.getprevious() is not None:
            del element.getparent()[0]
    if not products:
        raise ValueError("Catalogue contains no offers")
    return list(products.values()), categories
