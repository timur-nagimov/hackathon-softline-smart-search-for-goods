# Portable original source evidence

This archive preserves the 18 original HTTP response bodies used by the
[26 November 2026 dictionary audit](../source-evidence-20261126/README.md).
All 18 bodies were independently hashed against its immutable
[manifest](../source-evidence-20261126/manifest.json) before packaging. No page
was fetched again and no response bytes, observations or conclusions were rewritten.

Run the standalone Python 3 verifier from **any working directory**, offline:

```sh
python3 /absolute/path/to/checkout/docs/audits/source-evidence-archive/verify.py
```

It uses only the Python standard library and committed files. No installation,
producer workspace, ignored `data/` directory or network is needed. In a fresh
checkout the command prints JSON with `verified_bodies: 18`, the original
manifest SHA-256, `supported: 10`, `partial: 7`, and the archive size. A failure
prints `Verification failed: ...` on stderr and exits 1, without a success report.
Optional `--archive`, `--manifest` and `--inventory` arguments allow checking
copies; they do not relax the expected historical manifest hash.

The original manifest SHA-256 is
`26b0b2cb2d75f38f6804d7630e000a61c17c500e9c815342f17050b36e47861f`.
Pinning its exact bytes binds the 17 record findings, citation scopes and verdicts
as well as every original URL, final URL, UTC retrieval timestamp, HTTP status,
capture path and body SHA-256. [inventory.json](inventory.json) repeats all 18
source observations with byte counts and the archive SHA-256. The verifier
compares each observation to the pinned original and hashes every body.

[original-bodies.zip](original-bodies.zip) contains exactly the manifest's 18
relative capture paths, with no directory entries or other producer files.
Original uncompressed bodies total **5,101,260 bytes**; the lossless DEFLATE
archive is **1,492,631 bytes**. ZIP entry metadata is normalized (regular files,
mode 0644, timestamp 2026-11-26 00:00:00); that timestamp is packaging metadata.
The observation times remain the original `retrieved_at` values in the manifest
and inventory. All task additions, including tests and this guide, fit below
the **20 MiB** committed-addition limit.

Verification reads members in memory and never extracts them, executes content
or renders the captured HTML/PDF. It rejects missing, extra, duplicate, absolute,
parent-traversal, backslash, drive-prefixed and noncanonical paths, non-regular
members (including symlinks), encrypted members, changed sizes, body hashes,
container hashes and original-manifest bytes. Archive reads and declared body
sizes are bounded. The ZIP is a durable consumer-owned copy in this repository;
its verification never reads the original producer's directory.

These bytes preserve historical evidence, not a current website observation.
The **10 supported / 7 partial** conclusions retain the exact original scope.
Dr.Web feedback and Microsoft Q&A examples are authored by community users on
vendor-hosted sites; hosting does not turn their words into vendor assertions.
One slang occurrence does not establish frequency, customer preference or licence
suitability. Partial findings still leave merchant categories, microserver scope
and other stated gaps unconfirmed. This archive adds no compatibility certificate,
SKU suitability, popularity, current price or website-baseline assertion.
Authorship and content remain those of the original sources; this archive is
not a new licensing or legal audit.

Regression checks (from the checkout root):

```sh
uv run --offline --no-sync pytest -q tests/test_source_evidence_archive.py
bash scripts/check.sh
```

Tests copy only the committed archive/verifier/inventory and original manifest
into a fresh checkout layout, invoke the real CLI from an unrelated directory,
and test synthetic changed bodies, missing/extra/duplicate/unsafe members,
symlinks, corrupt containers, changed provenance and altered original manifests.
They also enforce the total addition budget and check all original body hashes.
