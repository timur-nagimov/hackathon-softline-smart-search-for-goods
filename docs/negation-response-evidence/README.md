# Historical rejected S1304 negation response retention

**This evidence describes the historical rejected S1304 punctuation implementation
`2405300`, not final corrected T-1232 behavior.** The closed DEV capture is dated
2026-11-26. Original files and their revision/metric claims are preserved unchanged. The original
catalogue snapshot is dated 2026-11-25. The rejected preliminary comparison is never
an input to this verifier. This is historical DEV evidence, not a final held-out
quality claim; T-1155 owns the integrated held-out measurement.

The producer supplied the original nine artifact sizes and SHA-256 values in agflow
messages #3024/#3025 before consumer copying. Their total is 34,958,359 bytes, below
50 MiB. Both original complete gzip response streams must be retained unchanged.
`original-expectations.json` records those independent expectations. Frozen Python
programs use a `.py.txt` storage suffix with identical bytes; `audit.py` maps their
original names to that suffix. No feed or generated index belongs in this archive.

Producer baseline: `4b88025`; historical runtime commit: `82e54ce`; observed application
revision: `68e830fa2dbeee8fa12361b780e533974e21f6b3`; seed: zero. The producer reports
466 complete pairs and 24 synthetic queries/backend controls over genuine full-source
products. There are 12 queries, each through memory and SQLite. The reported single
changed DEV response, `q-de9f8547da2e624e`, drops unused alias provenance only in
`/understanding/sources` and `/results/0/sources`; rankings, selected SKUs, prices,
URLs, constraints, scores and official aggregate metric objects remain identical.
Full consumer corpus execution remains pending; these are producer observations.

Run the standard-library reader from any directory:

```sh
python /absolute/checkout/docs/negation-response-evidence/audit.py
```

It checks original compressed bytes, complete paired bodies, original official metric
objects, source identities and baseline module identities, and repeats the control
assertions including both original camera SKU/price/URL selections. It reuses the
unchanged optical evidence reader through an owned adapter. It does not rerun search.
The original `capture.py` is provenance only and must not be rerun as an old measurement.
`comparison.json` preserves the producer's runtime/frozen-input manifest and all four
source hashes; checking those manifest identities does not independently remeasure
the original feed/index.

Transport receipt: **all nine originals received and independently verified** on
2026-11-27, actual host `10.211.59.139-vpn.dhcp.yndx.net`. The published T-1323
transport was merged from origin/main. Its manifest SHA-256 is
`325e9d03bf8f110ca48e913a690c08b4cbe1b23ba69f0673cbcda1998dae8860`.
All nine original paths, sizes and hashes match the previously committed independent
producer inventory, totaling 34,958,359 bytes. Separate ordinary copies were read
back in consumer-owned ignored `data/negation-evidence-staging/` and this directory;
source programs here retain their exact bytes under `.py.txt` names. Consumer custody
ACKs were sent to lead, T-1323 and T-1232 in #3685/#3686/#3687.

Bounded standard-library smoke passed on this runner: three complete miniature pairs
including both changed arms, twelve malformed-stream cases, unexpected-artifact
rejection, historical status, Python syntax and line lengths. Eighteen pytest cases
are now defined; they have not been run on this runner. `git diff --check` passed.

Validation pending on this migrated runner: it has no `.venv`, pytest or Ruff.
The lead current-main T-1355 gate (#3671) forbids a heavy canonical/archive run
until actual current-main green and explicit actual-runner admission. No install
or heavy retry was attempted. Original receipt hashes and lightweight standard-library
checks do not establish a full corpus or canonical pass. A1 remains unverified:
a fresh committed export must still execute this reader from an unrelated cwd and
validate all 466 complete pairs, 24 controls and original metric objects.

Prior validation (earlier runner/source only): all 15 miniature tests and Ruff passed.
A preliminary full check passed 4,594 tests in 424.66 seconds, but collected only
14 consumer tests before the fifteenth test and matrix assertion were added; it is
not frozen final-source proof. No final held-out quality claim is made.
