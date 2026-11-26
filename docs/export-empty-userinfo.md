# Saved session URLs with empty userinfo

The shared session link helper now requires both parsed username and password to
be `None`. An empty string is still a present credential component. This keeps
`https://@example.invalid/sku` and `https://:@example.invalid/sku` inert in product,
understanding, badge, card evidence and recommendation links. Existing scheme,
host, whitespace, control-character and backslash checks remain in place.
Eligible links retain their original URL, including query strings and fragments;
source labels and other text retain the existing HTML escaping.

## Evidence

- Baseline observed at `019ad17`: a one-shot public `build_session`/`render_session`
  comparison using the original `_link` function loaded from that Git object
  emitted one anchor for each empty-userinfo example. The fixed helper emitted
  zero for each, with the same built session. The original file was not modified.
- `uv run --offline --no-sync pytest tests/test_export_empty_userinfo.py
  tests/test_export_session.py -q`: **174 passed** in 12.37 seconds, with one
  existing Starlette deprecation warning. The new file contributes 145 cases.
- `uv run --offline --no-sync ruff check src/search/export_session.py
  tests/test_export_empty_userinfo.py`: passed.
- The independent oracle `tests/test_independent_session_render.py` was inspected
  through `git show` at both `11832c2` and `b53bf6a`; it was not edited or copied
  into the working tree. Its owning task is T-1319.

The new controls cover seven renderer locations, empty and nonempty credentials,
percent-encoded credentials, repeated userinfo markers, IPv6 authority, literal
controls, and preserved encoded path/query/fragment text. Structural checks parse
every active anchor and require absent userinfo. Hostile markup remains visible
text. SKU, exact price and quantity notes are checked in public rendering and
real CLI exports. For literal CR, serialized text is checked before the HTML
parser's standard CR-to-LF normalization.

CLI coverage uses explicitly synthetic XML for adversarial URLs and a separate
byte-for-byte copy of the genuine committed feed fixture for ordinary exports.
These are fixture checks, not full-feed or live-website measurements. Feed,
index and copied knowledge bytes remain unchanged during exports, and recorded
SHA-256 values are independently recomputed in the tests.

The production fix and regression tests were committed as `159b7b8`, then
`origin/main` at `4dc5c05` was merged before the required canonical check.
On resume, current `origin/main` at `b999d8d` was merged as
`c243c581c428c9cdeb5247b081cb75765ad13926`. At that revision the focused command
above passed again: **174 passed**, one existing warning, in 12.90 seconds;
scoped ruff also passed. These results used the unchanged code, tests and inputs
at that revision; this evidence update is documentation only.

The resumed workspace lacked installed development tools. The canonical command
exited 1 in 0.04 seconds because `ruff` could not be spawned, before any lint or
tests executed. `bash scripts/install.sh --offline` then installed the committed
lock and development tools successfully without configuration changes.

The resumed hostname `10.211.59.139-vpn.dhcp.yndx.net` is R1002, so the previous
R1001 admission does not apply. Lead messages #3254/#3262 require waiting for an
explicit R1002 slot after T-1232 and the T-1323 diagnostic, before T-1322. No full
suite is running and no canonical retry was made. The full check remains
unverified and must complete before submission.
