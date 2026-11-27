#!/usr/bin/env bash
# Exercise the merged T-1468 agent replay CLI as a presenter would, without a key or network.
set -u
cd "$(dirname "$0")/../../.."
D=docs/qa/2026-11-27-1326
L="$D/agent-cli.log"
: > "$L"
empty="$(mktemp "${TMPDIR:-/tmp}/qa-empty.XXXXXX")"
own="$(mktemp "${TMPDIR:-/tmp}/qa-own.XXXXXX")"
printf 'антивирус для 10 ПК на Astra\n' > "$own"
step() {
  printf '\n$ %s\n' "$*" >> "$L"
  env -u SEARCH_LLM_API_KEY -u SEARCH_LLM_PROVIDER uv run --offline --no-sync "$@" >> "$L" 2>&1
  printf 'exit=%s\n' "$?" >> "$L"
}
step python scripts/record_agent_demo.py --mode dry-run
step python scripts/record_agent_demo.py --mode replay
step python scripts/record_agent_demo.py --mode replay --out-dir "$D/no-such-replay"
step python scripts/record_agent_demo.py --mode dry-run --queries "$empty"
step python scripts/record_agent_demo.py --mode dry-run --queries "$own"
step python scripts/record_agent_demo.py --mode dry-run --queries "$D/no-such-queries.txt"
step python scripts/record_agent_demo.py --mode bogus
rm -f "$empty" "$own"
sed -e "s#$PWD/##g" -e "s#${TMPDIR:-/tmp}[^ \"]*#<tmp>#g" "$L" > "$L.tmp" && mv "$L.tmp" "$L"
grep -c '^exit=' "$L"
