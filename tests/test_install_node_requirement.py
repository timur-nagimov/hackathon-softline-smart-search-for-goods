import os
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _run_install(tmp_path: Path, with_node: bool) -> subprocess.CompletedProcess[str]:
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    for tool in ("bash", "dirname"):
        (bin_dir / tool).symlink_to(shutil.which(tool))
    for stub in ("uv", "node") if with_node else ("uv",):
        path = bin_dir / stub
        path.write_text("#!/bin/sh\nexit 0\n")
        path.chmod(0o755)
    env = {**os.environ, "PATH": str(bin_dir)}
    return subprocess.run(
        [str(bin_dir / "bash"), str(ROOT / "scripts/install.sh")],
        capture_output=True, text=True, env=env, timeout=60,
    )


def test_install_succeeds_with_node(tmp_path):
    result = _run_install(tmp_path, with_node=True)
    assert result.returncode == 0, result.stderr


def test_install_fails_without_node(tmp_path):
    result = _run_install(tmp_path, with_node=False)
    assert result.returncode != 0
    assert "Node.js" in result.stderr
    assert "18" in result.stderr


def test_agents_md_declares_node():
    assert "Node.js 18" in (ROOT / "AGENTS.md").read_text()
