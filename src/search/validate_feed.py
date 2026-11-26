"""Validate a raw catalogue with the same streaming parser used by search.build."""

import argparse
import sys
from pathlib import Path

from lxml import etree

from search.feed import parse_feed


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("feed", type=Path)
    args = parser.parse_args()
    try:
        products = parse_feed(args.feed)
    except (OSError, ValueError, etree.XMLSyntaxError) as error:
        print(f"Feed validation failed for {args.feed}: {error}", file=sys.stderr)
        return 1
    variants = sum(len(product.variants) for product in products)
    print(f"Validated catalogue: {len(products)} products, {variants} SKUs")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
