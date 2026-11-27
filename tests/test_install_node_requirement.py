import os
import shlex
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _run_install(
    tmp_path: Path, with_node: bool = True, with_openssl: bool = True
) -> subprocess.CompletedProcess[str]:
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    stubs = {"uv": "exit 0", "node": "exit 0", "openssl": "exit 0"}
    if not with_node:
        del stubs["node"]
    if not with_openssl:
        del stubs["openssl"]
    # A wrapper, not a symlink, so multi-call dirname binaries work under the stripped PATH.
    stubs["dirname"] = f'exec {shlex.quote(shutil.which("dirname"))} "$@"'
    for name, body in stubs.items():
        path = bin_dir / name
        path.write_text(f"#!/bin/sh\n{body}\n")
        path.chmod(0o755)
    env = {**os.environ, "PATH": str(bin_dir)}
    return subprocess.run(
        [shutil.which("bash"), str(ROOT / "scripts/install.sh")],
        capture_output=True, text=True, env=env, timeout=60,
    )


def test_install_succeeds_with_node(tmp_path):
    result = _run_install(tmp_path, with_node=True)
    assert result.returncode == 0, (result.stdout, result.stderr)


def test_install_fails_without_node(tmp_path):
    result = _run_install(tmp_path, with_node=False)
    assert result.returncode != 0
    assert "Node.js" in result.stderr
    assert "18" in result.stderr


def test_install_fails_without_openssl(tmp_path):
    result = _run_install(tmp_path, with_openssl=False)
    assert result.returncode != 0
    assert "openssl" in result.stderr
    assert "1.1.1" in result.stderr


def test_agents_md_declares_node():
    text = (ROOT / "AGENTS.md").read_text()
    assert "Node.js 18" in text
    assert "openssl" in text
