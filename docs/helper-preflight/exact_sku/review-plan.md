# Exact SKU helper preflight plan

This review targets `d92737d:src/search/exact_sku.py` from T-1376. It is a
snapshot review, not certification of current main, ranking, HTTP responses,
selected commercial fields, or the 466-query DEV evaluation.

The original T-1376 contract requires a literal complete source SKU or bounded
case-insensitive ASCII `SKU <id>` marker. Extra clauses return `None`. Existing
ambiguous identities return a dictionary with `product_key=None` and
`ambiguous=True`; absent identities return `None`. Numeric years and obvious
versions must remain conservative without an explicit marker. Identical repeated
rows can resolve only when their source offer evidence agrees. Caller products
remain mutable and must not be changed or cached by the lookup.

Independent oracle families, to be checked against the original author tests
before choosing exact novel inputs:

1. Distinct NFC and NFD source identifiers resolve only to their literal rows;
   a canonically equivalent spelling absent from the catalogue does not resolve.
2. Case-distinct source identifiers remain distinct while marker case varies.
3. Whole marker boundaries and appended positive, negative, or disjunctive clauses
   cannot consume part of a longer request.
4. Repeated rows differing only in nested source observation metadata remain
   ambiguous in either order, even when their commercial values agree.
5. A novel existing bare year remains ambiguous; its explicit form can resolve,
   and a non-year identifier is judged without inventing a broader grammar.
6. Nested metadata mutation changes the next lookup's verdict; permutation of
   products and offers cannot select a different identity or mutate caller data.

The replay must verify the exact archived source byte count and SHA-256 before
isolated execution of its public helper. Complete synthetic inputs, independent
expected outputs, and actual outputs belong in a committed replay record. A
deliberately corrupted archive must fail integrity verification; a helper mutant
that returns a confident first match must fail the ambiguity oracle. Neither
control may replace or alter the reviewed bytes.

Concrete defects require immediate notification to the lead and original owner,
with the minimal public-helper reproduction and source hash. Strict expectations
must not be weakened or marked xfail to obtain a passing suite. A repair outside
this review's owned paths needs a formal dependency.

Only existing dependencies and tiny synthetic inputs are used. Canonical
`bash scripts/check.sh` requires actual-runner admission before eventual
submission. No install, network data acquisition, catalogue measurement, or
shared-file edit is part of this review.
