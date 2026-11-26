# Catalogue SKU compatibility evidence, 26 November 2026

None of the three frozen pairs supports a selected-SKU compatibility certificate.
All remain **unverified**. This is an evidence audit for SPEC F4/AC-6; it adds no runtime
rules, knowledge relations, catalogue fields or evaluation labels. It does not prove that
the products are incompatible.

The [freeze](frozen-candidates.json) was committed as `e37f142` before vendor lookup.
It preserves every meaningful original child field, its attributes and its order, including
repeated parameters. The committed genuine feed sample matches its independently recorded
SHA-256 `33f98a92f94d4fa871f8dc2ee99bbfda8f709eef32926c0d96cf9b1c2c99f678`.
Its provenance traces it to the supplied 25 November feed. The sample projection removes
empty/placeholder fields; this audit cannot establish what those removed values meant.
No full feed/index is present in this checkout; no full-feed measurement is claimed.
Selection was by explicit workstation edition/platform and the provided sample's office
licences, before looking up vendor evidence. No cheapest-family substitution was used.

| Frozen source → target | Evidence observed | Why certification remains unverified |
| --- | --- | --- |
| Astra SE `488094` → CSP `410137` | [Astra protocol 31720/2026](https://astra.ru/upload/parser_jira/certs/Prot_se18_rdy-31720.pdf), dated 27 January 2026 | Catalogue CSP 5.0 does not identify R3 build 5.0.13003 or its Linux amd64 package. Astra 1.8 does not establish tested 1.8.4, kernel or security configuration. Protocol does not bind merchant SKU to tested package. |
| Astra SE `488094` → MyOffice `420216` | [Matrix for Standard 3.2](https://astra.ru/ready-for-astra/compatible-software/versions/41247/) and [protocol 26881/2025](https://astra.ru/upload/parser_jira/certs/914469/Prot_se18_rdy-26881.pdf), dated 4 February 2025 | Catalogue Standard 3 omits minor/component builds and platform. Protocol uses specific amd64 packages, kernels and a frozen OS repository. ZPS checks failed; nonzero confidentiality was untested. No merchant SKU binding or actual deployment configuration. |
| Astra SE `488094` → R7 `267672` | [R7 desktop support](https://support.r7-office.ru/desktop_editors/general_de/requirements_os_de/), updated 19 November 2026, and [older Astra desktop 7.3 matrix](https://astra.ru/ready-for-astra/compatible-software/versions/36309/) | Current support is for editor 2026.3.1.3993 on Astra 1.8.5 with X11; neither SKU identifies these revisions/configuration. Actual current certificate/protocol was not retrieved. The older matrix names OS 1.7.0/1.7.3; it cannot establish 1.8 support or disprove it. |

[Findings](findings.json) map the exact version, edition, platform, build and licence gaps
to original fields for each pair. A pointer such as `source.name` means the `name` element
in the frozen source SKU; `target.param:Пользователь` means **all** original matching param
elements, retaining order and repetitions. `params` denotes the complete ordered parameter
list. A pointer to absent `vendorCode` records missing evidence, not an inferred article.
Product names come from the original group categories. Catalogue term, commercial licence,
organisation and availability are retained; vendor technical tests do not establish a merchant
licence's entitlement to a tested build. No prices or commercial claims are evaluated here.

The distinction matters: an OS plus office/cryptography product can be a functional complement;
a vendor's versioned support statement can suggest a deployment worth checking; a matrix or
test protocol can establish a **bounded tested configuration**. None alone establishes that
these particular merchant SKUs supply that configuration. Certificates for another platform,
revision, server product or organiser cannot fill missing desktop scope.

## Captures and acquisition limits

[Observation records](observed-responses.json) contain original/final HTTPS URLs, UTC observation
times, HTTP status, response SHA-256, and mandatory versioned narrow excerpts with their own
SHA-256. All six content responses were HTTP 200. Excerpts use `[…]` between separate source
spans, not continuous quotations. They contain at most 25 quoted words per source; detailed
scope is paraphrased in the findings. PDF locations: CSP pages 1–4, sections 1–4 and appendices
1–2; MyOffice pages 1–4, sections 1–5 and appendices 1–2. The narrow excerpts survive in a clean
clone; full bodies and `pdftotext -layout` output are in ignored
`data/catalogue-compatibility-source/` in the acquisition checkout. Full-body hashes can be
verified when those bodies are transferred; the offline check does not claim to rehash absent
raw bodies or to independently reperform the vendor tests. Re-fetching is a new observation.

[Robots observations](robots.json) and captured policies cover the preflight hosts. Astra's
public version pages and `/upload/parser_jira/certs/` and R7's exact public support path are
allowed by the observed policies. CryptoPro's ten-second delay and disallowed login/download
paths were observed; no CryptoPro content request followed. MyOffice support was preflighted
but not used because Astra supplied the relevant matrix/protocol. No login, form submission,
captcha bypass, internal API or prohibited query URL was used. Astra's catalogue landing
response did not expose the product names in its static HTML; direct public version pages
and protocols were used instead. Indexed search snippets were discovery aids and are not
treated as captured certificate evidence. Research stops at these three pairs.

## Reproduce the checks

```sh
uv run --offline --no-sync python docs/audits/catalogue-compatibility-source/verify.py
uv run --offline --no-sync pytest -q tests/test_catalogue_compatibility_source_evidence.py
bash scripts/check.sh
```

The one-shot verifier compares frozen fields to the committed original sample and checks
each evidence reference, timestamp, excerpt hash and missing-scope verdict. The test also
passes the SKUs through the application's real `parse_feed` entry point and checks the
resulting variant fields and ordered parameters. Explicitly synthetic damaged-report controls
cover missing/corrupt excerpts, absent citations/hashes, HTTP errors, same-family wrong SKU,
invented builds and attempted promotion to confirmed/recommended. These are integrity checks
for this report, not a new runtime compatibility validator or synthetic certification evidence.
`build_report.py` only rebuilds excerpts from already captured raw bodies; it performs no
network requests and requires the two PDF text files created with `pdftotext -layout`.

Later curation needs independent original evidence binding the purchased licences to the
tested application packages and the actual OS update/kernel/security configuration. MyOffice
also needs the failed/untested modes preserved. R7 additionally needs its actual current
certificate/protocol. T-1253 owns runtime selection binding; this audit supplies no safe new
`compatible_with` edge pending that work and completion of these missing conditions.
