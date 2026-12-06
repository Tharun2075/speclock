"""Set 8 (heldout8) gate: unseal needs T6-pass.json AND a committed, unchanged PROTOCOL-AMENDMENT-2.md.
Never decrypts anything: the archive path points at an empty temp folder."""
import importlib.util
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def load():
    spec = importlib.util.spec_from_file_location("heldout_seal_t", ROOT / "scripts" / "heldout_seal.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def git(repo, *a):
    subprocess.run(["git", "-C", str(repo), *a], check=True, capture_output=True)


def test_amendment2_committed(tmp_path):
    m = load()
    m.ROOT = tmp_path
    git(tmp_path, "init", "-q")
    git(tmp_path, "config", "user.email", "t@example.invalid")
    git(tmp_path, "config", "user.name", "t")
    assert not m.amendment2_committed()  # missing
    f = tmp_path / "evidence" / "PROTOCOL-AMENDMENT-2.md"
    f.parent.mkdir()
    f.write_text("amendment\n")
    assert not m.amendment2_committed()  # exists, untracked
    git(tmp_path, "add", "evidence/PROTOCOL-AMENDMENT-2.md")
    git(tmp_path, "commit", "-qm", "a2")
    assert m.amendment2_committed()
    f.write_text("edited after commit\n")
    assert not m.amendment2_committed()  # changed since commit


def test_unseal_heldout8_refused_without_amendment(tmp_path, monkeypatch):
    m = load()
    monkeypatch.setenv("SPECLOCK_SEALED_DIR", str(tmp_path / "sealed"))
    m.select("heldout8")
    m.ROOT = tmp_path
    m.GATE = tmp_path / "T6-pass.json"
    m.GATE.write_text("{}")
    with pytest.raises(SystemExit) as e:
        m.unseal(tmp_path / "out")
    assert "PROTOCOL-AMENDMENT-2" in str(e.value)
    assert not (tmp_path / "out").exists()


def test_run_benchmark_accepts_heldout8_and_tags_t8g():
    src = (ROOT / "scripts" / "run_benchmark.py").read_text()
    assert '"heldout8": "T8g"' in src and "amendment2_committed" in src
