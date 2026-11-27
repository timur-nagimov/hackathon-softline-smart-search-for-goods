"""Complete paired-response reader, adapted from the merged optical evidence verifier."""

import gzip
import hashlib
import json
import zlib
from itertools import zip_longest


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def body_digest(body):
    encoded = json.dumps(body, ensure_ascii=False, sort_keys=True, allow_nan=False)
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def _read_pairs(directory, comparison, consume_pair):
    hashes = comparison["response_sha256"]
    changes = comparison["changes"]
    require(isinstance(hashes, list) and isinstance(changes, list), "incorrect comparison lists")
    seen, changed_ids = set(), []
    with (gzip.open(directory / "before-dev.jsonl.gz", "rb") as before,
          gzip.open(directory / "after-dev.jsonl.gz", "rb") as after):
        for number, (old_line, new_line, expected) in enumerate(
                zip_longest(before, after, hashes), 1):
            require(None not in (old_line, new_line, expected), f"incomplete pair at {number}")
            old = json.loads(old_line)
            same_line = old_line == new_line
            new = old if same_line else json.loads(new_line)
            qid = old["query_id"]
            require(isinstance(qid, str) and qid and qid not in seen, f"duplicate ID at {number}")
            require(qid == new["query_id"] == expected["query_id"], f"ID/order at {number}")
            seen.add(qid)
            left, right = old["response"], new["response"]
            require(left["query"] == right["query"], f"before/after query differs at {qid}")
            lh = body_digest(left)
            rh = lh if same_line else body_digest(right)
            require((lh, rh) == (expected["before"], expected["after"]), f"body SHA at {qid}")
            if lh != rh:
                index = len(changed_ids)
                require(index < len(changes), f"unreported change at {qid}")
                change = changes[index]
                def change_hash(value):
                    return value if isinstance(value, str) else body_digest(value)

                require(change["query_id"] == qid and change_hash(change["before"]) == lh
                        and change_hash(change["after"]) == rh, f"inconsistent change at {qid}")
                changed_ids.append(qid)
            if consume_pair is not None:
                consume_pair(qid, left, right)
    require(len(changed_ids) == len(changes), "unobserved extra changed rows")
    return len(seen), changed_ids

def read_pairs(directory, comparison, consume_pair=None):
    """Read every nested field of both arms; comparison must be authenticated separately."""
    try:
        return _read_pairs(directory, comparison, consume_pair)
    except (KeyError, TypeError, OSError, EOFError, IndexError, zlib.error) as exc:
        raise ValueError(f"invalid or incomplete response evidence: {exc}") from exc
