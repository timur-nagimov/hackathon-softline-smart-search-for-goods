# Optical measurements and software versions — T-1260

`understand()` keeps its public signature and existing constraint shape. Raw numeric
spans ending in `mm`, `мм`, `nm` or `нм` cannot supply a software version. A unit
also covers both endpoints of an optical range, with hyphen/en dash/em dash/minus,
optional whitespace, decimal comma, and optional repeated endpoint units. NFKC and
case folding admit fullwidth and uppercase units. Explicit `version`/`версия` syntax
remains authoritative, including next to units. CSP5.0 retains version 5.0.

Only the temporary constraint-extraction view changes. Raw query, normalized query,
catalogue/model identity, units, vendor, hardware type, selected SKU, source amount,
currency and URL remain available unchanged. No feed, rank, API, knowledge, shared
model, frozen label/split/query or shared wiring changes are required.

## Source and regression controls

Read before editing: T1256's original
`docs/audits/catalogue-name-sample/witness-source.xml.json`, selected canonical records
and independently supplied expected hashes. Original feed witnesses:

| SKU | Original model/measurement | Source price | Source URL |
| --- | --- | ---: | --- |
| 451723 | iDS-TCM203-A/R/2812(850nm)(C) 2.8-12мм | 42522 RUR | https://store.softline.ru/hikvision/ids-tcm203-a-r-2812-850nm-c-451723/ |
| 453857 | DS-T203L(C)(2.8mm) 2.8-2.8мм | 2344 RUR | https://store.softline.ru/hiwatch/ds-t203l-c-2-8mm-453857/ |

The dedicated pytest module adds those unchanged source offers and their three
original category rows to the existing fixture in a temporary directory. It checks
public search and HTTP `/search` with memory and SQLite, including exact identity,
name, vendor/type, selected SKU, price/currency/URL, four distinct products and absence
of a version constraint/status/explanation. Novel optical spellings are synthetic
queries, explicitly separate from source inventory. The original parser reproduced
21 failures after the source-category fixture was completed; the fix passes all 31
cases. The first setup attempt omitted the camera categories and failed before
parsing; it is not product evidence.

## Full-source reproduction

Ordinary consumer-owned source files reside at `data/optical/verified`. They were
copied from T1204's pinned flat `data/review-inputs` generation, independently
verified against producer messages 2595/2755/2756, then acknowledged in message2762.
No runtime dependency on that worker remains. Producer A1250/T1249 built generation
`c7b4f24`; supplied Google Drive feed acquired 2026-11-26, catalogue date
2026-11-25 14:12. Source counts: 12,538 products, 136,040 variants/offers.

| Ordinary file | Independently expected and observed SHA-256 |
| --- | --- |
| feed.xml | 27eaec9e77942c61d58b3c04dcaa8991c707dc0fcb64a6442a7408d9908cb148 |
| index/products.json | f59dc02ce25f843b2b735a3ab2ff0526926881ad0d3c98549cce9da64d21f4ab |
| index/search.sqlite3 | 68f6deaae6e917a30c1e9ddffeb55a0606e08544b29d4f10b3d57925c89b04c6 |
| index/metadata.json | 9802bf329bbd46a135651d55b30c69b2efd4e511e309c9312bc480614e61c7ef |

SQLite integrity, 12,538 FTS rows and metadata source SHA were separately checked.
The baseline is original `03b4f5a` understanding with the same rank/runtime modules;
`before_understand.py` and `before_rank.py` were copied before editing. The following
harness captures complete public response bodies, never projections, with identical
source/catalogue/query order and `PYTHONHASHSEED=0`. It also checks actual full-source
cameras through memory/SQLite search and HTTP. It computes official aggregate metrics
with unchanged denominators and lists every changed complete response in comparison
JSON. Raw feed/index and generated evidence remain ignored; no frozen input is edited.

Extract this fenced block to `data/optical/capture.py` and run
`PYTHONHASHSEED=0 uv run --offline --no-sync python data/optical/capture.py`.

```python
import csv
import gzip
import hashlib
import importlib.util
import json
import os
import runpy
from pathlib import Path

from fastapi.testclient import TestClient

from search.api import create_app
from search.build import load_products
from search.metrics import evaluate
from search.rank import search


def digest(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


assert os.environ.get("PYTHONHASHSEED") == "0"
root = Path("data/optical/verified")
output = Path("data/optical/evidence")
output.mkdir(parents=True, exist_ok=True)
expected = json.loads((root / "expected.json").read_text())
assert {name: digest(root / name) for name in expected} == expected
inputs = {str(p): digest(p) for p in sorted([
    *Path("src/search").glob("*.py"), *Path("knowledge").glob("*.*"),
    *Path("data/eval").glob("*.*"),
]) if p.is_file()}
before_rank = module("optical_before_rank", root / "before_rank.py")
before_understand = module("optical_before_understand", root / "before_understand.py")
before_rank.understand = before_understand.understand
products = load_products(root / "index")
assert len(products) == 12538 and sum(len(p.variants) for p in products) == 136040
oracle = runpy.run_path("tests/test_hardware_optical_measurement_identity.py")
controls = []
for sqlite in (False, True):
    index = root / "index" if sqlite else None
    for camera in oracle["CAMERAS"]:
        query = camera.findtext("name")
        old = before_rank.search(query, products, index)
        assert old["understanding"]["constraints"]["version"] == "2.8"
        new = search(query, products, index)
        oracle["assert_camera"](new, camera)
        controls.append({"backend": "sqlite" if sqlite else "memory",
                         "entry": "search", "before": old, "after": new})
    app = create_app(index_dir=index) if sqlite else create_app(products=products)
    with TestClient(app) as client:
        for camera in oracle["CAMERAS"]:
            response = client.get("/search", params={"q": camera.findtext("name")})
            assert response.status_code == 200
            oracle["assert_camera"](response.json(), camera)
            controls.append({"backend": "sqlite" if sqlite else "memory",
                             "entry": "http", "response": response.json()})
with gzip.open(output / "controls.json.gz", "wt") as stream:
    json.dump(controls, stream, ensure_ascii=False, allow_nan=False)
with Path("data/eval/queries.csv").open() as stream:
    rows = [r for r in csv.DictReader(stream) if r["split"] == "dev"]
assert len(rows) == 466
responses = {"before": {}, "after": {}}
changes = []
hashes = []
with gzip.open(output / "before-dev.jsonl.gz", "wt") as left, \
        gzip.open(output / "after-dev.jsonl.gz", "wt") as right:
    for i, row in enumerate(rows):
        pair = {"before": before_rank.search(row["query"], products, root / "index"),
                "after": search(row["query"], products, root / "index")}
        record = {"query_id": row["query_id"]}
        for arm, stream in (("before", left), ("after", right)):
            body = pair[arm]
            responses[arm][row["query_id"]] = body
            encoded = json.dumps(body, ensure_ascii=False, sort_keys=True, allow_nan=False)
            record[arm] = hashlib.sha256(encoded.encode()).hexdigest()
            stream.write(json.dumps({"query_id": row["query_id"], "response": body},
                                    ensure_ascii=False, allow_nan=False) + "\n")
        hashes.append(record)
        if pair["before"] != pair["after"]:
            changes.append({"query_id": row["query_id"], **pair})
        if (i + 1) % 25 == 0:
            print(f"Captured {i + 1}/466 complete pairs", flush=True)
metadata = {p.product_key: p.to_dict() for p in products}
metrics = {arm: evaluate(rows, bodies, products=metadata)["aggregate"]
           for arm, bodies in responses.items()}
assert {name: digest(root / name) for name in expected} == expected
assert {name: digest(name) for name in inputs} == inputs
report = {"expected_and_observed": expected, "runtime_inputs": inputs,
          "baseline_understand_sha256": digest(root / "before_understand.py"),
          "seed": 0, "dev_pairs": 466, "changes": changes,
          "response_sha256": hashes, "metrics": metrics,
          "files": {p.name: {"bytes": p.stat().st_size, "sha256": digest(p)}
                    for p in output.iterdir() if p.suffix == ".gz"}}
(output / "comparison.json").write_text(json.dumps(report, ensure_ascii=False,
                                                   indent=2, allow_nan=False))
print(json.dumps({"changed_ids": [c["query_id"] for c in changes], "metrics": metrics},
                 ensure_ascii=False), flush=True)
assert metrics["before"] == metrics["after"]
```

Final application revision `cbdf79a`, based on merged main `03b4f5a`; only this
report was added afterward. `bash scripts/check.sh` passed Ruff and all **4,458
tests in 371.18 seconds**, including all 31 new cases and neighboring software
vendor/disjoint intent, normalizer, fractional-duration and version regressions.
All **8 genuine full-source search/HTTP memory/SQLite controls pass**. The final
**466/466 complete DEV response bodies are equal: zero changed fields or
queries**, so there are no changed DEV bodies to disclose. All official metrics
and denominators are identical. Original source and frozen/runtime input hashes
were rechecked after capture. A separate reader reopened every full archive
record, compared complete bodies, and verified all 466 per-response hashes plus
archive sizes/SHA. The intermediate 226-pair observation was preliminary only.
T1155 owns final integrated held-out evaluation after this task merges.


## Final metrics and durable lossless evidence

| Metric | Before | After | Denominator |
| --- | ---: | ---: | ---: |
| hit_at_1 | 0.9586956521739131 | 0.9586956521739131 | 460 |
| recall_at_4 | 0.9652173913043478 | 0.9652173913043478 | 460 |
| ndcg_at_10 | 0.9671539574701183 | 0.9671539574701183 | 457 |
| mrr | 0.9615424430641821 | 0.9615424430641821 | 460 |
| empty_rate | 0.0 | 0.0 | 466 |
| four_card_rate | 1.0 | 1.0 | 466 |
| intent_accuracy | 0.924892703862661 | 0.924892703862661 | 466 |

The two embedded gzip/base64 artifacts preserve the complete comparison
manifest (all 466 paired response hashes, runtime/frozen/source hashes,
metrics/denominators and the empty change list) and all eight complete
genuine camera responses, including before/after search bodies. The full
466-body archives stay ignored under `data/optical/evidence`; their exact
sizes/hashes are recorded in the manifest and reproducible with the harness.
No projection is presented as a complete response. These are component DEV
checks, not final integrated held-out evidence.

<details><summary>comparison.json.gz: 29654 bytes; SHA-256 cfb656b88e8248201d14fcd10a15e8f1ba004055ffc6d098e9abdbe150f9503c</summary>

<!-- BEGIN comparison.json.gz -->
```base64
H4sIAAAAAAAC/7S96dImR3Kl919XQevfIzL2RbcyJoPF4tGEiI0oNMXW2Ny7nvMCje6ejppJs5RIoAFUfeWZHhnufk6EL//tf/un
f/qD/edPtn6x/c34YX/z4/xiP/+H7T/8H//03/hNfvuY7X/+z++/41f+EKoNW91q7Sms4nduMy6X9hqj9e5XdXUvd9YsaZSUwqjJ
td27a2v61P7wX36V+e0P2/7zX376+cf9p/XLl3/+v778+IPEn9z502FZyKelOMOsMY84ZjjH5VB6KK35sd2Oq7ec+lrWNw/awZ80
5t+L/2Lj5/Wv//zl37/79heLkl/aKdvGsGLd1xHd8vz5fY7NnIcrrphDbJqh73S8m3Hn2kNerU+XVvl7+d/bL2OPX8bvr9+bC/PE
0OfcqQwfc8ksUZ48qPQZ7Oxk2XuLrq8efZgrNVd8ssLK2fkD0v+7HvGHn//0wy/ffm/ffPvDT3/65ctfv4Ue9y/2H+O7f1n/Or77
zn74o/3z+vIfenjs3rtmI9iae5bdltNynR3qSXujFc9s+q25LLcR2uyn2A6tsBpj/UW3yyO++X788O2xL7/8rmk8s83R+dYh9FZD
T7nmMjfanHEqixh7yXWE6Wz58tkvyVwM3iyefP7xYd+Nad99M/60v/3rUyyObSnW0XJgZ+TNAtc+fe8xtSId55q8+i7ZsXHYa3yv
XEI787iR9z8+5R8UORb2dOyAiQJ1N16vs0bphFNGD9rkfLo2mzs5oJyVkXwZzSK7tJ74j4/49z/Zz9/al798ltVOXfnE0oc7wWWM
w4fE9mJJMv9n4eyWV14h+5NjY7Ov3UNno6cQ++WzfPm3P32zfvzhyy8/j29/+OX3B3WfvU1btvkuKw2shJd1vaTI9sV+DpvfdVY0
eM//rFxSYaNnN+uwNv+XD/rHXbBbsbRb5GE11rXD6W2dtOqajWV0o9RaQ9trav0azgJzKKsPlDY3fzenf/vhx//7O9t/tH8Z3307
vrB4fx6/+hsMfMbqfGa5XSvpnG4rFSxqsveWG6lstsJBixH4uYC5zog2Ax3ZBf/4BDQxrdpfnoCNJ+8s1pbacPzlZTfOzem38z6M
spLnOxRsy4XML2VePY80zyh8qH98wk8/f7vsrz4t1uyrsQP2KqV5bI7vPCpLMpb5HnxoIfmMt8msTth2Rl7RpsPBsSnd7QE/fv/j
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
pUoWuvK1GEOFaa1PkRWh4jg749XkjWs6NCZvJJNNtGe+pk4yONM2rPsYSteViSl1d6fRYrxw42z1Q8f2EbhrdpsSqPTBsojKcWre
s8kr1yqkL1Xp8vZ4nnLOHrbNVhdgHBtW56P6AqbvbJK4doCLaDByWQ0g5MLuGIKwxy/aXuN0evxs8sa1zFr+ML4wWdHnyct5dSLT
ItE4l3zocQP3KqnJhAk1t8E3l6QIMseaUgkBHmpMmrXVLHO6X3s2eeNaUbPOrOCtAHXzf0BqpCG2BRu2AYc3SaYFFfEFuMiEKlvW
z2d+q5m2TZ51jWwhKIVaD86k5s3klWuVp1PU3rFa6ce8ppo7M3WB11fX3HFHIkxAcellVAmhd4LdVk2+6lF1Vrh0Llx8bO58Tf9s
8sq1bjC9JNQIg8/nvTZJq8OWUgvIWwUCIGo7Y/aZlVPmWqp4GL2ThcC4Q6JeO/ge2f89meNeezR545pahjUrbJtFgD0ejINW4MG5
STnV89gyYJVIbJZ0F0MYJm4/p8/gvkh2ja2ALAjsrJ+uotMT0Ho1eeVajZl3PFnYsLxy7oQyOnrJe/lUpQVhnBqqg07l1TCigSt7
5R5t333OBviTVKAE6dgiR22fZ5M3rnUTQ+ZNg3zU/Xzka+r8biwSW6VIVnpKRosDcFRLH70uTcBQN75m3hWgNtBBMyYNaQm6cuJr
ryavXEsatWd1vE7sPwvgdE+OCToohBFnkF9Rz2oZuQejf6+anP/S4qGrOsMn4fGrHETyoqezkWeTV66pJQ42a1uU/N1ZHDhILyj4
6SyQTpeTQ0EajL40AlSDtkcH2WVfdsjDqF5n8aEVrXMuR3HgR5M3rg2jk5GPiF/IZ806lRNBE0cp6jNeJcRi96hqL1hSS2LLeMNu
0SFvTISy2J2uNCX/Hnw8Rchnk3euEXwD8VXihPsoNtWMom/rsWnwFo9XNZnNazamCV2sgR2rya3bS5EZEtG6ZsZpkNrGhdOCfDV5
5ZrbmiFo7CoaZnEsP2u2uWZTmm7b1EoIDo6w2OqwIVtqsqyunj14YppWVQA+dNK9NBYilWP52avJK9d6AppquiW58Hw20lYurkkT
imery+FEOgWottKknE1A1t0DkHw6HdUIAuQ0FmgdAlnysdrn1eSNax/oBqLr3vl5np0RJI3UNKyViNz1jAcxR59O8NZbX+pQPqo+
6ep2jUm0bmyO6LKmYpze2qvJK9e27sK9BhOVfA7+cw7YAcggBgkTAF/t50aokEyHrmhb0/Dr1bs68muROFtgC1kQjpbWsdrn0eSN
a1vayq1CIDxM6YwhwajdTSKW2YUck3Q86PlrIImPRpl3mpVZqgkYGmReVXvBkE1Xk+1RtujV5JVrYrNqA7ENTnNEI10Tz8TBnRGU
k+SEyzzzZkU96p6SSlqz+bw1pSRK4oX9G2C4ZOPjW3s2eeWat+tTU7ear+Zce1yIXzwuiZlYcunW3A6vrvAV60xtp+g1Csj1YFNP
3kh4M81YxyosqGMYeTX5xTX+7/+Q8T/9Zf368/fjF0x/8fM/P/3vfv/b979+1379zvI18+caS9LEe8dehADb3z/hz2u0H37QD4Yv
P/j7z5hA4i+//+CPc/zrx5757eeyjSTeHLKO0fzvP/eXn3/+7QdsDC6AIdInC/z+A+sv/+vXv3/3c/t1fX7O/P6N/dNff/5utJ/n
f3zTfvXN73/8df2IQ2P89ec2/v7lT7hQpH/nS3Ip/edfGD/99cdff/nqWfy2Cr5f+mJI6b/959d/6r+sn/+25j99468/tr+1739o
/YfP5/zqO+3HX/73+vm3b4T09bd+/Om7L9/lO+n4K9998wfNbz/y779/9rl+/Okv3//Yfv3p53/w4Kv3+e0f/fYV/sMH+vqthZi/
+taXF/Xtj3/zbr59Hv/0dr799j+/H77/T96Nn/7GY/jXf3y5X1bzd1999+z3V7/zT35/+71/XK1Va9mJiGgX+H96DN/+9jeP4dtv
/b8W6fEx8P3/eAxfh6ffQ8N/7df/2q//tV//P96v//LbA/nT/v6H9VXGHT/9+OvPP/3wy5//5y8//fjnf/0/X+/l/vdfPz8aAZ6/
P/U//fJv0tz9wIHgDIQ9aopgkPQlaV9sfkRboHCrjsyvQgJNjl2zAqKuhCC4hZ/O69vj2y+h5L/P9bfPR/nhDz4L9CwEgsDh43iv
buvUINNxwNt6ntXqLMEmDS02aknn78bs+o6lL6lH9rL4gmhr/PYO4Dcocvt5To9HwrR7WE0qiSbNUrpxE3ql2yUL/Vp9hK0qVQnO
xWolD257izHWbvzv/XV6c//y7/8XRVyUTyysAQA=
```
<!-- END comparison.json.gz -->

</details>

<details><summary>controls.json.gz: 53716 bytes; SHA-256 a420d4853d8b485e1b413d21c518c2fe9c7537880075b5be35333a43584857ee</summary>

<!-- BEGIN controls.json.gz -->
```base64
H4sICJ6DCGsC/2NvbnRyb2xzLmpzb24A7L1rjxvXle/9VQo6wIGEI6rrfpFfyZIC6UDOaNRJjIxgNIrFosVH3WSbZEtyAgOWbcWZ
cR7Lkwts+CS24wwwL4Izo1tLbbdaBpwv0P0Vnk/y7L12VZFVZHWzyKpikfwjcNQk615rrf37773XXjd/faruerf9duPUeenUlr/V
6b576qx0ym/32R/sq57vdr1b/Ku63+x0ffbdr0+9s+OLXw+/PHx0+PJw9+j9w0fS4ZPDvcNnh7uHrw4P2NePD/ePPqXPB4d7Rw+l
q9elK63bd1q9VqcttS6t13528Q1V1moX1m6sqbainrYNub115vTFM5J6zq4pKjvwS+noN4dPzkmH3x++Yuf44dx5dthdduBPDr/j
17TTbvjdXt9tN1rtt+nS2p3ulrvZ+pVPN8T2m/j6WtvSrcH1NXpS39ti1ye5Ulfi1yfR9Ukevzpp6Oqii5Pi19Zq99lT5Fex3e00
drx+8Fxb/ZbfY1/f/PWp2y3x3Ic2CP7cuO3TA97pbp6/1e9v986vrfX67Pmf63Wa/c1W2z/X3VmLrneNXW9NXG/NrXVr/HprdL01
r6YbiqVqa/zobXfLr8J723L73q35v6It37vltlu9LX4h/j2XvYL33mLfe512r9912RvskVHdYUbGTsm3Ykc+9d7wrvQqI7Nz+3y7
s+HR+MF6nZ2uJ974W3zPrt/b2ewHFrAar/sOiy+dLr+S6NDDtt5/d5su8+j/Pdxnu31/9AE7CL+6PW4cfEvP7ftvs9C0wW6cnrdj
m5YmHq/v9YN3c/gtO/3HbL9Xh7vS0X32z5PDH9gtBjd3uCtezPam23ajff7CNvgu2OSVxLZ/JR19EB3n5dGHEj2mF+xYj+gRfSr9
+Pd5Ge2P++f4PfQ8EYkVWZYV7ZwcfrXhdba2O20/tNtWg+LNu8GmskybNnc2Nzf6/j0em8Q3UagSH+Pmr/Cv3Dtua9OttzbF0VTa
7na7c7e9sd1teXQx52Rh3pv+HZeO1u/u+LHDbbBQ3d8Z8SmKBuRVd9xuy22HztG7vcN/FgZdJXtmbsovI0dPDR+irhqqeLidzUb4
ZZu9MP4cd7pdv+1RoLjx8xunBq9l0x887W23624FDzB6Xt+yR8Ts6Afyq2dHH3IfE551x93cOcH5dtqtfnAV7B2NOSp7SPf58dib
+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
PwAAAP//AwCLMd8NZCwVAA==
```
<!-- END controls.json.gz -->

</details>

Extract and check the embedded artifacts without any catalogue dependency:

```python
import base64
import gzip
import hashlib
import json
import re
from pathlib import Path

text = Path("docs/hardware-optical-measurement-identity.md").read_text()
artifacts = {}
for name, encoded in re.findall(
    r"<!-- BEGIN ([^ ]+) -->\n```base64\n(.*?)\n```", text, re.S
):
    raw = base64.b64decode(encoded)
    assert f"SHA-256 {hashlib.sha256(raw).hexdigest()}" in text
    artifacts[name] = raw
report = json.loads(gzip.decompress(artifacts["comparison.json.gz"]))
controls = json.loads(gzip.decompress(artifacts["controls.json.gz"]))
assert report["dev_pairs"] == len(report["response_sha256"]) == 466
assert report["changes"] == []
assert all(r["before"] == r["after"] for r in report["response_sha256"])
assert report["metrics"]["before"] == report["metrics"]["after"]
assert len(controls) == 8
assert hashlib.sha256(artifacts["controls.json.gz"]).hexdigest() == (
    report["files"]["controls.json.gz"]["sha256"]
)
print("Verified durable 466-pair manifest and eight complete camera controls")
```
