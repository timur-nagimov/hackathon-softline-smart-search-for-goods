# Normalization invariant audit

Task T-1061, 2026-11-26. Scope: public functions in `search.normalize`,
SPEC F2/AC-3 and preservation supporting AC-5. This is a transform audit,
not a ranking, selected-SKU, customer-query or website-quality measurement.

## Existing coverage and additions

Before this audit, `tests/test_normalize.py` covered six normalization examples
(case/ё/separators, CSP 5.0 and 5,0, fullwidth SERVER, Webinar.ru and empty text),
their canonical idempotence, one joined-name comparison, two layout corrections,
two transliterations, one morphology sentence and invalid directions. Other tests
use separate corpus/alias normalization helpers; they do not exercise these public
transforms on the cases below. No existing tests or frozen corpora were changed.

`tests/test_normalize_invariants.py` adds 35 result-based cases. Expected tokens
are explicit semantic witnesses; no test reproduces the tokenizer implementation.

| New coverage | Evidence and result |
| --- | --- |
| Multi-component versions, leading zeroes, years | Synthetic `Модуль 12.03.004 — Linux 2027`, `Р7_Office [7,4,2] / сборка 009`, `СЪЁМНЫЙ SSD 02.007.1` retain their complete numeric tokens and order. Three wrappers per input leave canonical tokens unchanged. |
| Unicode equivalents | Synthetic fullwidth `Пакет Ｌｉｎｕｘ １２．０３．００４` and decomposed `Е\u0308лка` with NBSP/tab/newline become stable canonical tokens. |
| Separator metamorphism | Seven separators between `Ёлка`, `NAS`, `12.03.004`, `2027` preserve tokens and the same compact comparison key. Separators are outside the version token. |
| Mixed-script identity | Synthetic Latin `Astra` and Cyrillic-first-letter `Аstra` remain distinct. Correct Latin segments survive ordinary normalization. |
| Transform composition | Both transliteration directions and morphology preserve complete numeric version/year tokens on novel mixed text. Morphology leaves Latin/numeric tokens intact. |
| Layout ambiguity | Pure Cyrillic letters plus digits/space round-trip after casefold; mixed Latin/Cyrillic text and punctuation do not generally round-trip. |
| Transliteration ambiguity | Hard/soft sign loss and й/ы collisions are explicit; `shch` resolves to `щ` as a multiletter comparison sequence. |
| Genuine feed witnesses | Public `parse_feed` reads committed `tests/fixtures/feed_sample.xml`: SKU 532183 contains `ALSE 1.8`; SKU 28328 contains `АПЕКСОФТ 4.1`; SKU 173820 contains `TektonIT RMS Удалённый доступ 7.1`. Each retains its name witness and complete version token under normalization, including a second application. |

The three SKU records are genuine stratified fixture data, with provenance in
`tests/fixtures/feed_provenance.json`. All other strings are explicitly synthetic
controls, including D1 below; they are neither observed customer queries nor
new catalog records. No full-catalog performance or relevance claim follows.

## Stability and intended loss boundaries

- `normalize` is canonical on the tested mixed text: applying it again preserves
  the result. It intentionally loses casing, ё/е distinctions, separator spelling
  and Unicode compatibility distinctions. Comma versions become dot versions;
  leading zeroes remain significant. This is canonicalization, not reconstruction.
- `compact` is a comparison key, never a display name. Joined/split spellings
  collide by design. Its docstring does not promise idempotence: joining a name
  to a dotted version can change how a second call tokenizes that version.
  Example: `compact("NAS 12.03.004")` is `nas12.03.004`, then a second call
  gives `nas1203.004`. Keep the original normalized query/version for constraints;
  a compact key is not a reversible representation. This is a limitation, not a
  separate claimed contract violation.
- `correct_layout` produces a global keyboard-position candidate for validation
  against vocabulary, not a script detector. For `тфы Linux` it produces
  `nas linux`, whose inverse is `тфы дштгч`. Literal `;` and `ж` can collide;
  EN→RU maps `12.03` to `12ю03`. Thus round-trip equality applies only to the
  controlled single source alphabet plus unmapped digits/space, after casefold.
  Version extraction should use the preserved query rather than a layout candidate.
- `transliterate` is a comparison transform: `объект`/`обект`, `мель`/`мел`,
  and `й`/`ы` collide. Reverse transliteration is not an inverse, and applying
  it again is not promised to be idempotent. Normalization first also loses
  punctuation and ё. Curated aliases, rather than reversible transliteration,
  supply pronunciation matches.
- `lemma`/`lemmas` discard inflection by design. No universal inverse or
  idempotence claim is made for ambiguous morphological analyses. The tests
  assert the known noun results and intact Latin/numeric tokens.

## D1: attached version loses a dotted component

**Actionable, reported to lead in message #1404; product module unchanged.**
Inspected baseline: `4a35142`; audit test commit: `451d8d1`.

Public one-shot reproduction (no server, catalog or network required):

```sh
uv run --offline --no-sync python -c 'from search.normalize import normalize; print(normalize("CSP5.0")); print(normalize("Модуль v12.3.04 — Linux 2027"))'
```

Observed output:

```text
csp5 0
модуль v12 3.04 linux 2027
```

The `5.0` and `12.3.04` numeric version sequences must survive, whether or not
the product or `v` prefix is retained as a separate token. The documented
preservation of dotted numeric versions and SPEC F2's hard-constraint preservation
do not exclude an adjacent alphabetic prefix. The equivalent separated controls
`CSP 5.0` and `Модуль 12.3.04 — Linux 2027` retain those versions. The tokenizer
consumes the prefix and first digits as an alphanumeric word before seeing the
remaining dots. This can turn an explicit version into different numeric tokens
before constraints can be extracted. Ranking impact is not measured here.

Agflow searches for `normalization`, `dotted` and `version`, plus inspection of
existing tests/audit documents, found no existing report of this defect. The
regression should assert complete version tokens for both attached-prefix cases
when the product owner fixes it. The passing audit suite does not encode the
broken result as desired behavior, skip a failing test, or claim D1 is fixed.

## Verification

Focused public-function/fixture entry point:

```sh
uv run --offline --no-sync pytest -q tests/test_normalize_invariants.py
```

Result: **35 passed**. The D1 one-shot above reproduces both failures.
`git fetch origin main` and `git merge origin/main` reported already up to date.
`bash scripts/check.sh` passed ruff and all **629 tests**.

Remaining integration work: the normalization owner must preserve attached
version tokens and add the corresponding desired-result regression with the fix.
