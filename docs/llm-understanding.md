# Optional query structuring

`search.llm_understand.structure_query(query, *, provider=None, cache_dir=None,
timeout_s=3.0)` returns validated requirements or `None`. It is a standalone helper;
the current rules interpreter is unchanged. A later integration should call it for
long queries and use the existing rules when it returns `None`. LLM output is an
interpretation, not verified catalogue identity or compatibility evidence.

The built-in provider is disabled unless all four variables are present:

```sh
export SEARCH_LLM_PROVIDER=openai-compatible
export SEARCH_LLM_URL=https://your-service.example/v1/chat/completions
export SEARCH_LLM_MODEL=your-model
# Supply SEARCH_LLM_API_KEY through your deployment's secret store.
```

The URL is the complete chat-completions endpoint, with HTTP or HTTPS and without
credentials, query parameters or fragments. HTTPS is appropriate for remote services;
HTTP supports local services. Unsupported provider names and incomplete configuration
return `None` without constructing an HTTP client or opening a socket. There is no
implicit service, model, credential lookup or network access when disabled.
The adapter sends messages and requests JSON-object output; the local schema validator
is authoritative. Redirects and environment proxies are disabled. The existing locked
httpx dependency handles transport; no extra dependencies are required.

`QUERY_SCHEMA` in the module is a JSON Schema (draft 2020-12), versioned by
`SCHEMA_VERSION`. Required output fields are `intent`, `constraints`, `source: "llm"`,
`provider`, and `model`. Intent is one of `product`, `vendor`, `hardware_category`,
`software_category`, `task`. Optional `category`, `vendor`, `product` are nonempty
strings. Constraints permit only:

| Field | Value |
| --- | --- |
| version | Nonempty string |
| year, duration_months, users, devices | Positive integer, excluding booleans |
| os | Nonempty array of nonempty strings |
| license_type | `new` or `renewal` |

Unknown fields, missing required fields, coercible strings, nulls and non-JSON numeric
constants are rejected. The validator implements exactly the schema vocabulary used
here. Extend both together and increment the schema version when changing semantics.
Providers return a dict or strict JSON string containing intent, constraints and optional
identity fields; provenance is added locally. They must omit source/provider/model.
An injected provider implements `name: str`, `model: str` and
`structure(query: str, *, timeout_s: float) -> dict | str`. Its query is normalized by
Unicode NFKC, case folding, ё→е and whitespace collapsing; punctuation is preserved
so version separators remain meaningful.

Successful responses are cached in `data/cache/llm` under `search.project_path()`
(or an explicit `cache_dir`). SHA-256 filenames identify provider, model, normalized
query and schema version. Repeated calls, including new provider instances, validate
and reuse the disk response without a provider call. Cache files contain only validated
output, not prompts, raw queries or credentials. Writes use atomic replacement and
private temporary files; new cache directories have mode 0700. Cache corruption causes
a fresh call; an unwritable cache still permits a validated response. Failures are not
cached. Delete the directory to clear entries; changing a service behind the same
provider/model should use a new model identifier or clear its cache.

Timeout, HTTP failure, invalid JSON, schema violations and configuration errors return
`None` without exposing exception text. A daemon worker bounds provider wait time even
if an injected provider ignores the timeout. Python cannot forcibly cancel that worker;
providers must honor the deadline to release resources. Late results are not cached.
At most four provider calls run concurrently; if all slots are busy, calls immediately
return `None` (cached results remain available). Slots are released when workers finish.
The timeout bounds provider waiting, not filesystem latency. No server is started.

Enabling this feature sends normalized search text to the configured service. Follow
that service's data-retention policy and avoid confidential queries. Extracted identity
and constraint values can themselves be sensitive: restrict cache access and retention.
The module never logs prompts, responses, credentials or exception text. Keys travel
only in the Authorization header, and a response echoing the configured API key is
rejected before return/cache. Injected providers are responsible for their own logging
and credentials. Credentials are never part of a cache key or cache file.

Offline verification: `uv run --offline --no-sync pytest -q tests/test_llm_understand.py`.
Tests inject providers and httpx MockTransport and forbid socket construction.
