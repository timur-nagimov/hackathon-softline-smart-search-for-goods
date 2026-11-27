"""Small exact-name projection of the independently pinned full catalogue.

The historical SQLite bytes need not survive runner migration. The same original
products.json is hash checked and decoded one product at a time, never all SKUs.
"""

import hashlib
import json
from pathlib import Path

PRODUCTS = Path("data/site-mapping/products.json")
EXPECTED_PRODUCTS = "f59dc02ce25f843b2b735a3ab2ff0526926881ad0d3c98549cce9da64d21f4ab"


def iter_product_names(stream, chunk_size=65536):
    decoder = json.JSONDecoder()
    buffer, position, ended = "", 0, False

    def refill():
        nonlocal buffer, position, ended
        chunk = stream.read(chunk_size)
        buffer = buffer[position:] + chunk
        position = 0
        ended = not chunk

    def token():
        nonlocal position
        while True:
            while position < len(buffer) and buffer[position].isspace():
                position += 1
            if position < len(buffer):
                return buffer[position]
            if ended:
                return ""
            refill()

    if token() != "[":
        raise ValueError("Catalogue must be a JSON array")
    position += 1
    first = True
    while token() != "]":
        if not first:
            if token() != ",":
                raise ValueError("Missing product separator")
            position += 1
        token()
        while True:
            try:
                product, position = decoder.raw_decode(buffer, position)
                break
            except json.JSONDecodeError:
                if ended:
                    raise ValueError("Invalid or truncated catalogue") from None
                refill()
        key, name = product["product_key"], product["name"]
        if not isinstance(key, str) or not key or not isinstance(name, str) or not name:
            raise ValueError("Product identity and name required")
        yield {"product_key": key, "name": name}
        first = False
    position += 1
    if token():
        raise ValueError("Trailing catalogue data")


def product_names(path=PRODUCTS):
    path = Path(path)
    with path.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != EXPECTED_PRODUCTS:
            raise ValueError("Full catalogue SHA-256 mismatch")
    with path.open(encoding="utf-8") as stream:
        products = list(iter_product_names(stream))
    if len(products) != 12538 or len({p["product_key"] for p in products}) != 12538:
        raise ValueError("Expected 12538 distinct catalogue products")
    return products


def provenance(products):
    encoded = json.dumps(products, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return {
        "verification_type": "exact_original_catalogue_projection",
        "source_path": str(PRODUCTS),
        "sha256": EXPECTED_PRODUCTS,
        "products_count": 12538,
        "projection_sha256": hashlib.sha256(encoded.encode("utf-8")).hexdigest(),
        "method": "streamed product_key/name projection of hash-verified original products.json",
        "historical_sqlite_reused": False,
    }
