# Browse directed knowledge evidence

Run from the checkout (no server, network, full feed, API key, or new dependency):

```bash
uv run --offline --no-sync python -m search.explore_knowledge --knowledge-dir knowledge --output /tmp/knowledge.html --json-output /tmp/knowledge.json
uv run --offline --no-sync python -m search.explore_knowledge --query Webinar --type former_name --output /tmp/rename.html
uv run --offline --no-sync python -m search.explore_knowledge --query csp_token --type complements --output /tmp/complement.html
```

Open the resulting HTML locally. It is a standalone responsive page with inline CSS,
escaped evidence and no JavaScript or remote assets. Only absolute HTTP(S) source URLs
become links; other source values remain text. Output parent directories must already
exist. Explicit relative knowledge paths follow `search.project_path()` (checkout root,
or `SEARCH_PROJECT_ROOT`); output paths follow the caller's working directory.

The seven relation types have separate sections: `alias`, `slang`, `former_name`,
`successor`, `alternative`, `compatible_with`, `complements`. Each card shows the original
source phrase or product key → typed target, direction, scope, source URL, observation
date, checker, evidence status, notes/reasons/caveats and all original fields. A relation
without an explicit scope displays “Not supplied” and preserves its category and caveat.
Task templates appear separately as unfiltered planning metadata, outside entry counts.

`--query` is only a Unicode case-insensitive substring of each record's sorted,
indented JSON serialization (including keys and values). `--type` intersects this filter.
There is no spelling repair, stemming, entity expansion, ranking or reverse traversal.
For example, `фыекф` does not become `astra`. No rows is a successful export explicitly
showing “No matches”, the supplied filter and actual matched/total counts.

This command consumes `search.knowledge.load_knowledge()` for aliases/intents and the
existing internal recommendation reader `search.recommend._load()` for relations.
It requires all three YAML inputs and schema version 1. It checks renderable collection
and evidence field shapes because the recommendation reader intentionally falls back to
an empty mapping on bad files. It does not create another recommendation eligibility
validator: reader acceptance, a relation label, or a historical source observation does
not establish present-day configuration compatibility. Dates are copied from evidence;
the command does not invent today's verification date. Missing files, invalid reader
output, malformed collection shapes, wholly empty knowledge, non-JSON extra fields and
inputs changing during reading fail with exit code 2 before output is written. Previously
created output files are left untouched on read failure; rely on the command exit status.

## Genuine examples from committed evidence

`webinar-history-1` records **Webinar → vendor:МТС Линк** as `former_name`, sourced to
<https://help.mts-link.ru/article/19379>, observed 2026-11-26 by agent:A-1010, effective
2023-10-19. Its scope retains historical SKU names and excludes unrelated MTS services.
The browser reproduces that historical assertion without relabeling products.

`csp_token` records **group:22268 → group:37267** as `complements`, sourced to
<https://cryptopro.ru/products/equipment/usbtokens/rutoken>, observed 2026-11-26 by
agent:A-1011. This is a `task_template` with `compatibility_badge_eligible: false`:
the reason suggests a signature key carrier and the caveat requires checking the model,
driver, CSP version and OS. It does not grant a signature certificate or CSP rights.

`office_myoffice` remains an `alternative` with `functional_alternative` status and
document/macro/mail caveats. Astra links remain `complements`; the committed inputs
contain no certified `compatible_with` entry, so that group has zero rows. The browser
does not turn task planning into generic compatibility.

## JSON schema version 1 and reproducibility

The optional JSON contains `schema_version: 1`, `inputs` (three relative filenames and
their byte SHA-256 hashes), `filter` (`query`, `type` or null, and
`mode: casefold_json_substring`), `total_entries`, `matched_entries`, filtered `entries`
and unfiltered `task_templates`. Each entry wraps an unmodified `record` and `collection`
(`aliases/intents`, `relations.entries` or `relations.unavailable_source_alternatives`).
The vocabulary loader combines aliases and intents; this collection label does not
claim a more specific originating file. All three file hashes remain available.
Unknown extra JSON-compatible fields survive unchanged, including nested values.
Source order and original field names are preserved; object keys serialize sorted.
No request clock or machine-specific absolute path enters the report. Repeated exports
on identical inputs and filters produce byte-identical HTML and JSON.

## Verification, including hostile synthetic inputs

```bash
uv run --offline --no-sync pytest tests/test_explore_knowledge.py -q
bash scripts/check.sh
```

Tests invoke the real module from another working directory, compare every committed
record and file hash, check rename/successor/alternative/complement distinctions,
separate templates, deterministic reruns, and filtered empty counts. Explicitly synthetic
fixtures add `<script>` and `<img onerror>` text, `javascript:alert(1)` source URLs,
hostile query/template fields and an unverified `compatible_with` record. Parsed output
keeps the text inert, creates no unsafe link and preserves the original evidence status
without asserting certification. Missing/malformed inputs and output/input collisions
exercise CLI failure controls. These synthetic records are not source observations.
