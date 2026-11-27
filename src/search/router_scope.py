"""Conservative source evidence for routers and their requested expansion modules."""

import re
import unicodedata

from search.models import Product

_EXPANSION = re.compile(r"\b(?:модул\w*|плат[ауы]\w*|карт[ауы]\w*|modules?|cards?|boards?)\b")
_FOR_ROUTER = re.compile(r"\b(?:для|for)\s+(?:маршрутизатор\w*|роутер\w*|routers?)\b")
_NON_MODULE = re.compile(
    r"\b(?:support|maintenance|services?|software|firmware|licen[cs]\w*|"
    r"поддерж\w*|техподдерж\w*|услуг\w*|программ\w*|лиценз\w*|подписк\w*)\b"
)

_ROUTER = re.compile(r"\b(?:routers?|маршрутизатор\w*|роутер\w*)\b")
_ACCESSORY = re.compile(
    r"\b(?:modules?|expansions?|chassis|options?|accessor(?:y|ies)|parts?|spares?|"
    r"cards?|boards?|adapters?|cables?|transceivers?|antennas?|brackets?|rails?|"
    r"mount\w*|kits?|fans?|batter(?:y|ies)|psus?|enclosures?|covers?|"
    r"support|maintenance|services?|warrant\w*|software|firmware|licen[cs]\w*|"
    r"subscriptions?|renewals?|модул\w*|расширени\w*|шасси|опци\w*|"
    r"аксессуар\w*|запчаст\w*|зип|плат[аы]\w*|карт[аы]\w*|адаптер\w*|кабел\w*|"
    r"трансивер\w*|антенн\w*|креплен\w*|направляющ\w*|комплект\w*|"
    r"вентилятор\w*|аккумулятор\w*|корпус\w*|крышк\w*|поддерж\w*|техподдерж\w*|"
    r"обслуживани\w*|услуг\w*|гаранти\w*|программ\w*|прошивк\w*|"
    r"лиценз\w*|подписк\w*|продлен\w*|smartnet|injectors?|инжектор\w*|"
    r"cases?|чехл\w*|чехол)\b|"
    r"\b(?:power suppl\w*|блок\w* питания|операционн\w* систем\w*|"
    r"activation keys?|ключ\w* активаци\w*|care packs?|memory upgrades?|"
    r"(?:апгрейд|расширени\w*|увеличени\w*) памяти)\b"
)
_OTHER_DEVICE = re.compile(
    r"\b(?:servers?|microservers?|switch\w*|workstations?|modems?|"
    r"сервер\w*|микросервер\w*|коммутатор\w*|модем\w*|"
    r"ноутбук\w*|принтер\w*|хранилищ\w*|printers?|laptops?|notebooks?|storage|"
    r"repeaters?|ретранслятор\w*|повторител\w*)\b|"
    r"\b(?:access points?|wireless bridges?|точк\w* доступа|рабоч\w* станци\w*)\b"
)
_INCIDENTAL = re.compile(
    r"\b(?:for|для|под|совместим\w*|compatib\w*|replacement|замен\w*)\b"
)
_ROUTER_CATEGORY = re.compile(
    r"(?:(?:3g|4g|5g|lte|wi fi|vpn|сетевые|беспроводные|проводные)\s+)*"
    r"(?:routers?|маршрутизаторы?|роутеры?)"
)
_DEVICE_PARAMS = frozenset({"тип устройства", "тип оборудования", "тип", "device type"})
# Device-type values are singular and can put Wi-Fi after the noun. Keep this
# separate from the functional-leaf grammar rather than accepting arbitrary prose.
_ROUTER_DEVICE_TYPE = re.compile(
    r"(?:(?:беспроводной|проводной|wireless|wired)\s+)?"
    r"(?:router|маршрутизатор|роутер)(?:\s+wi fi)?"
)
# Match standalone module labels in the original title. Normalizing punctuation
# first would also reject genuine model suffixes such as ER-X-SFP in the witness.
_MODULE_IDENTITY = re.compile(r"(?<![\w-])(?:sfp|dram|nim|hwic|ehwic|wic|aim|pvdm\d*)\b", re.I)
_WIFI = r"wi fi(?:\s*[4-7]e?)?"
_FEATURE_SUPPORT = re.compile(
    rf"\b(?:с поддержкой {_WIFI}|with (?:support for {_WIFI}|{_WIFI} support))\b"
)
_HOME_USE = re.compile(r"\b(?:для дома(?: и офиса)?|for home(?: use)?)\s*$")
_COUNT_DETAIL = re.compile(
    r"(?:антенн(?:а|ы)? [1-9][0-9]*(?: шт)?|"
    r"[1-9][0-9]* (?:внешн(?:ие|их) )?антенн(?:а|ы)?(?: шт)?|"
    r"antennas? [1-9][0-9]*|[1-9][0-9]* (?:external )?antennas?|"
    r"комплект [1-9][0-9]* шт|(?:bundle|pack)(?: of)? [1-9][0-9]*|"
    r"[1-9][0-9]* (?:pack|pcs|units?|шт))"
)


def _normal(value: str) -> str:
    value = unicodedata.normalize("NFKC", value).casefold().replace("ё", "е")
    return " ".join(re.sub(r"[^\w]+", " ", value).split())


def router_module_scope(query: str, products: list[Product]) -> dict | None:
    """Resolve a module FOR a router, retaining the router only as context.

    Called by ranking only for unresolved/hardware requests. Explicit product
    identities remain the interpreter's responsibility. An empty resolved scope
    is intentional: unrelated routers must not become text matches in its place.
    Membership uses original titles, never descriptions or router ancestry.
    """
    normalized = _normal(query)
    head = _EXPANSION.search(normalized)
    context = _FOR_ROUTER.search(normalized)
    if not head or not context or head.end() > context.start():
        return None

    def member(product: Product) -> bool:
        if _normal(product.product_type) != "электроника":
            return False
        titles = [product.name]
        for variant in product.variants:
            titles.append(variant.name)
            titles.extend(variant.raw_fields.get("fields", {}).get("name", []))
            for param in variant.params:
                key, value = _normal(param["name"]), _normal(param["value"])
                if key == "тип продукта" and value != "электроника":
                    return False
                if key == "тип поставки" and value != "физическая":
                    return False
        return all(
            _EXPANSION.search(_normal(title))
            and _FOR_ROUTER.search(_normal(title))
            and not _NON_MODULE.search(_normal(title))
            for title in titles
        )

    return {
        "kind": "category", "semantic_category": "router-modules",
        "name": "Модули расширения для маршрутизаторов",
        "product_type": "электроника", "matched": query, "mechanism": "morphology",
        "product_keys": [p.product_key for p in products if member(p)],
    }


def _title_identity(title: str) -> str:
    """Ignore only bounded router descriptions, retaining every other identity word."""
    text = unicodedata.normalize("NFKC", title)

    def count_detail(match: re.Match) -> str:
        if (_ROUTER.search(_normal(text[:match.start()]))
                and _COUNT_DETAIL.fullmatch(_normal(match[1]))):
            return " "
        return match[0]

    normalized = _normal(re.sub(r"\(([^()]*)\)", count_detail, text))
    router = _ROUTER.search(normalized)
    if router:
        # A service or a reference preceding the noun is never a router feature.
        prefix, suffix = normalized[:router.end()], normalized[router.end():]
        suffix = _FEATURE_SUPPORT.sub(" ", suffix)
        suffix = _HOME_USE.sub(" ", suffix)
        normalized = prefix + suffix
    return normalized


def router_evidence(product: Product) -> dict:
    """Return detached JSON evidence; false means unconfirmed, never hide the product.

    Explicit electronics type and router title need corroborating functional leaf
    or device-type parameter. Every supplied SKU/original title must agree. Negative
    identity evidence wins regardless of its position or the vendor's spelling.
    Descriptions, availability, price, query text and broad ancestors prove nothing.
    """
    evidence: list[dict] = []
    exclusions: list[str] = []

    def record(field: str, value: str, reason: str = "") -> None:
        evidence.append({"field": field, "value": value, "reason": reason})
        if reason and reason not in exclusions:
            exclusions.append(reason)

    record("product_type", product.product_type,
           "type_unconfirmed" if _normal(product.product_type) != "электроника" else "")
    titles = [("name", product.name)]
    corroborated = False
    for variant in product.variants:
        prefix = f"variants[{variant.sku}]"
        titles.append((f"{prefix}.name", variant.name))
        # Feed preserves repeated original names here. Never trust a shortened or
        # rewritten public title if the original identity says something else.
        for name in variant.raw_fields.get("fields", {}).get("name", []):
            titles.append((f"{prefix}.raw_fields.fields.name", name))
        for index, param in enumerate(variant.params):
            field = f"{prefix}.params[{index}]"
            key, value = _normal(param["name"]), _normal(param["value"])
            if key == "тип продукта":
                record(field, param["value"],
                       "type_conflict" if value != "электроника" else "")
            elif key == "тип поставки":
                record(field, param["value"],
                       "delivery_unconfirmed" if value != "физическая" else "")
            elif key in _DEVICE_PARAMS:
                is_router = bool(_ROUTER_CATEGORY.fullmatch(value)
                                 or _ROUTER_DEVICE_TYPE.fullmatch(value))
                record(field, param["value"], "" if is_router else "device_type_unconfirmed")
                corroborated |= is_router
            elif key in {"модель", "модель устройства", "model"}:
                # A model label is useful only when it identifies this original
                # title, not some compatible router mentioned elsewhere.
                matches = bool(value) and f" {value} " in f" {_normal(variant.name)} "
                record(field, param["value"], "" if matches else "model_unconfirmed")

    for field, title in titles:
        normalized = _normal(title)
        identity = _title_identity(title)
        reason = ""
        if _ACCESSORY.search(identity) or _MODULE_IDENTITY.search(title):
            reason = "accessory_or_service"
        elif _OTHER_DEVICE.search(identity):
            reason = "other_device_identity"
        elif _INCIDENTAL.search(identity):
            reason = "incidental_router_reference"
        elif not _ROUTER.search(normalized):
            reason = "router_identity_missing"
        record(field, title, reason)
        if normalized != _normal(product.name):
            record(field, title, "source_identity_conflict")

    # Only the functional leaf can corroborate identity. Router ancestors do not
    # make network cards/options or unrelated appliances complete routers.
    if product.category_path:
        leaf = product.category_path[-1]
        normalized = _normal(leaf)
        reason = ""
        if _ACCESSORY.search(normalized):
            reason = "accessory_or_service"
        elif _OTHER_DEVICE.search(normalized):
            reason = "category_conflict"
        elif not _ROUTER_CATEGORY.fullmatch(normalized) and normalized != "сетевое оборудование":
            reason = "category_unconfirmed"
        record("category_path[-1]", leaf, reason)
        corroborated |= bool(_ROUTER_CATEGORY.fullmatch(normalized))
    if not corroborated:
        record("corroboration", "", "router_kind_unconfirmed")

    return {"complete": not exclusions, "evidence": evidence, "exclusions": exclusions}
