"""Retain all original case names and version parameters.

Success and missing-Node cases exercise the installer entry point. The remaining
tool cases call its sourced requirement function, with no uv/install steps.
"""

import os
import shlex
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
GOOD_NODE = 'echo "v16.20.2"'
GOOD_OPENSSL = 'echo "OpenSSL 1.1.1w  11 Sep 2023"'
BROKEN = 'echo "shared library unavailable" >&2; exit 127'


def _run_install_entrypoint(
    tmp_path: Path, node: str | None = GOOD_NODE, openssl: str | None = GOOD_OPENSSL
) -> subprocess.CompletedProcess[str]:
    """Run scripts/install.sh on a PATH holding only stubs; None omits the tool."""
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    stubs = {"uv": 'echo "UV_SYNC_REACHED $*"', "node": node, "openssl": openssl}
    # A wrapper, not a symlink, so multi-call dirname binaries work under the stripped PATH.
    stubs["dirname"] = f'exec {shlex.quote(shutil.which("dirname"))} "$@"'
    for name, body in stubs.items():
        if body is None:
            continue
        path = bin_dir / name
        path.write_text(f"#!/bin/sh\n{body}\n")
        path.chmod(0o755)
    env = {**os.environ, "PATH": str(bin_dir)}
    return subprocess.run(
        [shutil.which("bash"), str(ROOT / "scripts/install.sh")],
        capture_output=True, text=True, env=env, timeout=60,
    )


def _run_install(
    tmp_path: Path, node: str | None = GOOD_NODE, openssl: str | None = GOOD_OPENSSL
) -> subprocess.CompletedProcess[str]:
    """Call the real check with builtin-only tools, avoiding stub interpreters."""
    definitions = "\n".join(
        f"{name}() {{ {body}; }}"
        for name, body in {"node": node, "openssl": openssl}.items()
        if body is not None
    )
    return subprocess.run(
        [
            shutil.which("bash"), "--noprofile", "--norc", "-c",
            'PATH=""; source "$1"; ' + definitions + "\ncheck_requirements",
            "requirements-test", str(ROOT / "scripts/install.sh"),
        ],
        capture_output=True, text=True, timeout=10,
    )


def _refused(result: subprocess.CompletedProcess[str], *words: str) -> None:
    assert result.returncode != 0
    assert "UV_SYNC_REACHED" not in result.stdout
    for word in words:
        assert word in result.stderr, result.stderr


def test_install_succeeds_with_node_and_openssl(tmp_path):
    result = _run_install_entrypoint(tmp_path)
    assert result.returncode == 0, (result.stdout, result.stderr)
    assert "UV_SYNC_REACHED sync --locked --group dev" in result.stdout


@pytest.mark.parametrize("version", ["v16.0.0", "v16.20.2", "v18.0.0", "v24.8.0", "v100.1.2"])
def test_supported_node_versions_pass(tmp_path, version):
    assert _run_install(tmp_path, node=f'echo "{version}"').returncode == 0


def test_install_fails_without_node(tmp_path):
    _refused(_run_install_entrypoint(tmp_path, node=None), "Node.js", "16")


def test_install_fails_with_broken_node(tmp_path):
    _refused(_run_install(tmp_path, node=BROKEN), "Node.js", "16", "shared library unavailable")


@pytest.mark.parametrize("version", ["v15.14.0", "v8.0.0", "garbage"])
def test_install_fails_with_old_or_unparsable_node(tmp_path, version):
    _refused(_run_install(tmp_path, node=f'echo "{version}"'), "Node.js", "16", version)


def test_install_fails_without_openssl(tmp_path):
    _refused(_run_install(tmp_path, openssl=None), "openssl", "1.1.1")


def test_install_fails_with_broken_openssl(tmp_path):
    result = _run_install(tmp_path, openssl=BROKEN)
    _refused(result, "openssl", "1.1.1", "shared library unavailable")


@pytest.mark.parametrize(
    "version", ["OpenSSL 1.0.2u  20 Dec 2019", "OpenSSL 1.1.0l", "LibreSSL 2.8.3", "nonsense"]
)
def test_install_fails_with_old_or_unparsable_openssl(tmp_path, version):
    _refused(_run_install(tmp_path, openssl=f'echo "{version}"'), "openssl", "1.1.1", version)


@pytest.mark.parametrize(
    "version",
    ["OpenSSL 1.1.1", "OpenSSL 3.0.13 30 Jan 2024", "OpenSSL 1.2.0", "LibreSSL 3.3.6"],
)
def test_supported_openssl_versions_pass(tmp_path, version):
    assert _run_install(tmp_path, openssl=f'echo "{version}"').returncode == 0


def test_agents_md_declares_node():
    text = (ROOT / "AGENTS.md").read_text()
    assert "Node.js 16" in text
    assert "openssl" in text


def test_sourcing_install_has_no_side_effects(tmp_path):
    result = subprocess.run(
        [
            shutil.which("bash"), "--noprofile", "--norc", "-c",
            'cd "$1"; before="$-:$PWD"; PATH=""; '
            'source "$2" || exit; '
            '[[ "$before" == "$-:$PWD" ]] || exit 1; '
            '[[ -z "${node_help+x}${openssl_help+x}" ]] || exit 1; '
            'declare -F check_requirements >/dev/null',
            "source-test", str(tmp_path), str(ROOT / "scripts/install.sh"),
        ],
        capture_output=True, text=True, timeout=10,
    )
    assert result.returncode == 0, (result.stdout, result.stderr)
    assert result.stdout == result.stderr == ""
