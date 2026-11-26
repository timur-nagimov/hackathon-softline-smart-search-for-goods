# Badge timezone overflow repair — 2026-11-26

Observed baseline: `955b45e63fa8896894d4091d3faa5596225176c8`.
The owned regression commit `526bd72` reproduced 52 failures and 32 passing
controls through `badges_for_variant` and `load_badges`: 48 external-evidence
UTC conversion exceptions and four feed lower-bound dates incorrectly retained.
The fix is `d58ac84`; its expanded owned suite passes all 96 cases.

External ISO timestamps now treat `OverflowError` during parsing/UTC conversion
as unusable evidence, using the existing missing-evidence result. This covers
promotion observation/start/end, price observation, and both captured offer dates.
There is no surrounding catch for badge validation or unrelated exceptions.
Timezone-bearing feed dates must also have a representable UTC instant before
being checked for futurity. Their returned provenance remains the original
calendar date. The other UTC conversion in this module, converting the injected
clock for timezone-free feed dates, rejects overflow with an unusable date.
No timestamp is clamped or replaced with the request date.

Existing legacy feed price-only badges retain `date=None` when their date is
unusable. `selected_feed_badges` suppresses these undated claims. This preserves
the existing freshness tests and shared architecture contract rather than
expanding the policy for missing/invalid catalogue dates.

The tests parse the genuine fixture and deep-copy Samsung SKU `205812` for
external controls, preserving its SKU, article, price, URL and parameters.
Complete purchase terms, competitor price, sources under `example.org` and
promotion content are explicitly synthetic and are never written to knowledge.
Feed controls deep-copy Microsoft 365 Family SKU `195981` with its actual
discount. Both public entrypoints test lower/upper UTC overflow with ±14-hour
offsets and novel one-minute offsets with microseconds. Other controls cover
equivalent offsets, exact 24 hours, one microsecond older/future, inclusive
promotion start/end and one microsecond outside, representable year limits,
feed calendar-day preservation and future rejection. Invalid external evidence
must suppress only its own badge while the unrelated valid badge survives.

Each invocation asserts that product and observation objects remain unchanged;
the file adapter asserts byte preservation of its synthetic JSON inputs.
The fixture is also checked byte-for-byte after the suite. Direct comparison
against the pinned baseline Git blobs confirmed the following unchanged source
files (sizes and SHA-256 measured locally, not a new independent handoff):

| Path | Bytes | SHA-256 |
| --- | ---: | --- |
| `tests/fixtures/feed_sample.xml` | 4213999 | `33f98a92f94d4fa871f8dc2ee99bbfda8f709eef32926c0d96cf9b1c2c99f678` |
| `knowledge/promos.json` | 3 | `37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570` |
| `knowledge/prices.json` | 3 | `37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570` |

Validation commands:

- `uv run --offline --no-sync pytest -q tests/test_badge_timezone_overflow.py`:
  96 passed.
- Existing `tests/test_badges.py` and `tests/test_badge_observation_freshness.py`
  plus the first 84 owned tests: 207 passed.
- `git fetch origin` and `git merge origin/main`: already up to date with the
  observed baseline.
- `git diff --check` and owned-file ruff: passed; whole diff reviewed.
- `bash scripts/check.sh`: ruff passed; 4676 tests passed in 678.63 seconds
  with one pre-existing Starlette/httpx deprecation warning.

T-1318's independent oracle is not present in this checkout or its Git refs.
Its owner has been asked for the original commit; no independent-oracle replay
is claimed here. T-1318 must rerun its unchanged oracle after reviewed integration.
