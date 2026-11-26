# JSON source member fidelity

`search.source_json.unique_object_pairs(pairs) -> dict` is a pure callback for
the standard library JSON decoder:

```python
import json

from search.source_json import unique_object_pairs

record = json.loads(payload, object_pairs_hook=unique_object_pairs)
```

The decoder calls the hook for every object, including objects nested in arrays
or other objects, with ordered pairs of already decoded string keys and values.
A repeated key raises `ValueError("Duplicate JSON field: 'sku'")` (for example)
before a replacement value is inserted or an object is returned. Same-value
duplicates are rejected too. JSON escapes are resolved by the decoder, so `sku`
and `\u0073ku` are the same key. Keys are compared exactly as decoded: no case
folding or Unicode normalization is applied. Keys repeated in separate objects
remain valid.

Unique members produce a fresh dictionary in input order with the exact supplied
value references. The hook does not modify the supplied pair sequence, pairs or
nested containers, on success or failure. It accepts an iterable of pairs; an
iterator is consumed as it is read. Strings, nulls, lists, objects and values
created by decoder callbacks such as `parse_float` pass through unchanged.

This prevents ambiguous source identity or constraints from silently becoming a
last-write object. It does not retain raw JSON tokens or numeric spellings,
stringify keys or values, validate schema or money, or inspect nested containers
on direct calls. Recursion and string-key syntax belong to the JSON decoder;
product and monetary validation belong to their callers.

This task supplies the helper only. Public catalogue loader integration belongs
to T-1406 after its loader prerequisite; existing loaders are unchanged here.
Run the synthetic callback controls with
`uv run --offline --no-sync pytest -q tests/test_source_json_pairs.py`.
