# Comparison CLI destination diagnostics

T-1313, based on `e34b264`; implementation commit `a639545`.

`uv run --offline --no-sync python -m search.compare_reports BEFORE AFTER --output OUTPUT`
reports expected destination filesystem failures through argparse (exit 2), with the
destination and original operating-system cause, without a Python traceback. For example:

```text
error: Cannot write --output 'sentinel/result.md': [Errno 20] Not a directory: 'sentinel/result.md'
```

Destination identity checks and the write catch only `OSError`. Rendering remains outside
the write handler. Public comparison/rendering functions, report schema, calculations,
input validation, exact byte hashes and source alias guards retain their behavior.
The output parent must already exist; this change does not create directories.

Verification:

- `uv run --offline --no-sync pytest -q tests/test_compare_report_output_errors.py
  tests/test_compare_reports.py`: 56 passed. Real subprocess controls cover a regular file
  blocking the parent, directory output, missing parent, genuine permission denial, and
  direct/symlink/hardlink aliases to both inputs. Reports and sentinel contents remain intact.
- A separate Unicode/spaced destination replaces an existing output and matches the entire
  expected rendered comparison, including SHA-256 hashes of differently serialized input
  bytes. Rendering, validation and write `RuntimeError` controls propagate and preserve
  the pre-existing output.
- The permission control restores permissions in `finally`; it skips only on platforms or
  users that bypass filesystem write permissions. It ran successfully without skipping here.

No evaluation labels, measured reports, source data, shared settings or existing tests changed.
