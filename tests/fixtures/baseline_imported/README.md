# Acquisition audit, not website responses

`audit.json` records the 2026-11-26 checkout audit. `missing-test-queries.csv`
lists every missing frozen test query in corpus order, including its intended
source URL. Those URLs are collection targets, not sources already retrieved.
No row represents a request, response, empty result or verified mapping.

There are **no imported website snapshots** here. The existing genuine denied
record is in `../baseline/server-denied.json`. It is unavailable evidence.
The colocated pytest file checks the audit against the frozen corpus and
exercises the real capture entry point offline using the genuine robots policy.
Any temporary denial records it creates are offline replays, not new captures.

See `docs/baseline-acquisition.md` for the missing screenshot and manual handoff.
