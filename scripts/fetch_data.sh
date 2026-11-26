#!/usr/bin/env bash
# Download to a sibling temporary file; only publish a validated catalogue.
set -euo pipefail
cd "$(dirname "$0")/.."
destination="${1:-data/feed.xml}"
source_url="${FEED_URL:-https://drive.usercontent.google.com/download?id=1l0PIJWQ6u7nwymZhp-A2tVTTkg7ugg2E&export=download&confirm=t}"
mkdir -p "$(dirname "$destination")"
temporary="$(mktemp "${destination}.download.XXXXXX")"
trap 'rm -f "$temporary"' EXIT
curl --fail --location --retry 3 --connect-timeout 30 --max-time 900 \
  --output "$temporary" "$source_url"
uv run --offline --no-sync python -m search.validate_feed "$temporary"
mv -f "$temporary" "$destination"
printf 'Validated feed saved to %s\n' "$destination"
