"""Read-only validation of explicitly supplied catalogue availability fields."""


def validate_stock_fields(record: dict[str, object], *, path: str = "product") -> None:
    """Reject non-Boolean stock evidence in one decoded Product dictionary.

    Missing stock fields remain absent; model defaults belong to the caller.
    Only the product/variant container shapes needed for navigation are checked.
    No aggregate, price, identity, URL or raw source metadata is validated here.
    """
    if not isinstance(record, dict):
        raise ValueError(f"{path} must be an object")
    if "available" in record and type(record["available"]) is not bool:
        raise ValueError(f"{path}.available must be a Boolean")
    if "variants" not in record:
        return
    variants = record["variants"]
    if not isinstance(variants, list):
        raise ValueError(f"{path}.variants must be an array")
    for index, variant in enumerate(variants):
        variant_path = f"{path}.variants[{index}]"
        if not isinstance(variant, dict):
            raise ValueError(f"{variant_path} must be an object")
        if "available" in variant and type(variant["available"]) is not bool:
            raise ValueError(f"{variant_path}.available must be a Boolean")
