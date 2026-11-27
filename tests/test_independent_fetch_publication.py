"""Independent local transport audit of the public fetch script and real validator."""

import hashlib
import json
import os
import shlex
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests/fixtures/feed_sample.xml"
PROVENANCE = FIXTURE.with_name("feed_provenance.json")

# Only curl is replaced. The production script still invokes uv and the semantic validator.
TRANSPORT = r'''
import json
import os
import signal
import sys
from pathlib import Path

args = sys.argv[1:]
Path(os.environ["AUDIT_CALL"]).write_text(json.dumps(args))
assert args[-1] == "local-audit://catalogue-only"
target = Path(args[args.index("--output") + 1])
payload = Path(os.environ["AUDIT_SOURCE"]).read_bytes()
mode = os.environ["AUDIT_MODE"]
if mode in {"partial-exit18", "partial-sigterm"}:
    payload = payload[:4096]
elif mode == "empty-success":
    payload = b""
target.write_bytes(payload)
if mode == "partial-sigterm":
    os.kill(os.getpid(), signal.SIGTERM)
sys.exit({"partial-exit18": 18, "complete-exit22": 22}.get(mode, 0))
'''


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


@pytest.fixture(scope="module")
def transport_dir(tmp_path_factory):
    """Write the curl stub once: its behaviour comes from each case's environment.

    macOS assesses every new script file on its first exec, which takes seconds
    on a loaded runner; re-executing the same file does not repeat that.
    """
    directory = tmp_path_factory.mktemp("fake transport bin")
    transport = directory / "curl"
    transport.write_text(f"#!/bin/sh\nexec {shlex.quote(sys.executable)} - \"$@\" <<'PY'\n"
                         + TRANSPORT + "\nPY\n")
    transport.chmod(0o755)
    return directory


@pytest.mark.parametrize(
    ("case", "exit_code", "diagnostic"),
    [
        ("partial-exit18", 18, None),
        ("complete-exit22", 22, None),
        ("partial-sigterm", 143, None),
        ("empty-success", 1, "Feed validation failed"),
        ("truncated-success", 1, "Premature end of data"),
        ("non-yml-success", 1, "Expected yml_catalog"),
        ("valid-success", 0, None),
    ],
)
def test_a1_a2_public_fetch_preserves_inputs(
    transport_dir, tmp_path, case, exit_code, diagnostic
):
    original = FIXTURE.read_bytes()
    provenance_bytes = PROVENANCE.read_bytes()
    provenance = json.loads(provenance_bytes)
    assert len(original) == provenance["fixture_bytes"]
    assert hashlib.sha256(original).hexdigest() == provenance["fixture_sha256"]

    source = tmp_path / "local source catalogue.xml"
    payload = original
    if case == "truncated-success":
        # Fail after every genuine offer has already been streamed by the validator.
        assert payload.endswith(b"</yml_catalog>\n")
        payload = payload.removesuffix(b"</yml_catalog>\n")
    elif case == "non-yml-success":
        payload = b"<html><body>synthetic download consent page</body></html>"
    source.write_bytes(payload)
    source_hash = sha256(source)

    publication = tmp_path / "publication directory with spaces"
    publication.mkdir()
    destination = publication / "published feed.xml"
    sentinel = b"previous feed sentinel\x00\xff\n"
    destination.write_bytes(sentinel)
    # The EXIT trap must remove only its own download, even with similarly named siblings.
    unrelated = publication / "published feed.xml.download.keep"
    unrelated_bytes = b"unrelated preexisting download; preserve me\x00"
    unrelated.write_bytes(unrelated_bytes)
    directory_before = set(publication.iterdir())

    external_cwd = tmp_path / "external caller directory"
    external_cwd.mkdir()
    caller_input = external_cwd / "feed.xml"
    caller_input.write_bytes(b"unrelated caller feed")
    call_log = tmp_path / "curl arguments.json"
    env = {
        **os.environ,
        "PATH": str(transport_dir) + os.pathsep + os.environ["PATH"],
        "FEED_URL": "local-audit://catalogue-only",
        "AUDIT_SOURCE": str(source),
        "AUDIT_MODE": case,
        "AUDIT_CALL": str(call_log),
    }

    result = subprocess.run(
        ["bash", str(ROOT / "scripts/fetch_data.sh"), str(destination)],
        cwd=external_cwd, env=env, capture_output=True, text=True, timeout=60,
    )

    assert result.returncode == exit_code, (result.stdout, result.stderr)
    args = json.loads(call_log.read_text())
    temporary = Path(args[args.index("--output") + 1])
    assert temporary.parent == publication
    assert temporary.name.startswith(destination.name + ".download.")
    assert not temporary.exists()
    assert set(publication.iterdir()) == directory_before
    assert unrelated.read_bytes() == unrelated_bytes
    assert caller_input.read_bytes() == b"unrelated caller feed"
    assert set(external_cwd.iterdir()) == {caller_input}
    assert source.read_bytes() == payload and sha256(source) == source_hash
    assert FIXTURE.read_bytes() == original
    assert PROVENANCE.read_bytes() == provenance_bytes
    assert "Traceback" not in result.stderr
    if exit_code == 0:
        assert destination.read_bytes() == original
        assert sha256(destination) == source_hash == provenance["fixture_sha256"]
        assert "2263 SKUs" in result.stdout
        assert f"Validated feed saved to {destination}" in result.stdout
    else:
        assert destination.read_bytes() == sentinel
        assert "Validated feed saved" not in result.stdout
        if diagnostic:
            assert diagnostic in result.stderr
        else:
            # A failed transport must stop before attempting semantic validation.
            assert "Validated catalogue" not in result.stdout
            assert "Feed validation failed" not in result.stderr
