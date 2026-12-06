"""Set 9 (heldout9, T9g) gate: unseal and run_benchmark need T6-pass.json AND a committed, unchanged
PROTOCOL-AMENDMENT-3.md. Never decrypts anything: the archive path points at an empty temp folder."""
import importlib.util
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def load():
    spec = importlib.util.spec_from_file_location("heldout_seal_t9", ROOT / "scripts" / "heldout_seal.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def git(repo, *a):
    subprocess.run(["git", "-C", str(repo), *a], check=True, capture_output=True)


def test_amendment3_committed(tmp_path):
    m = load()
    m.ROOT = tmp_path
    git(tmp_path, "init", "-q")
    git(tmp_path, "config", "user.email", "t@example.invalid")
    git(tmp_path, "config", "user.name", "t")
    assert not m.amendment3_committed()  # missing
    f = tmp_path / "evidence" / "PROTOCOL-AMENDMENT-3.md"
    f.parent.mkdir()
    f.write_text("amendment 3\n")
    assert not m.amendment3_committed()  # exists, untracked
    git(tmp_path, "add", "evidence/PROTOCOL-AMENDMENT-3.md")
    git(tmp_path, "commit", "-qm", "a3")
    assert m.amendment3_committed()
    assert not m.amendment2_committed()  # amendment 2 does not open set 9 and vice versa
    f.write_text("edited after commit\n")
    assert not m.amendment3_committed()  # changed since commit


def test_unseal_heldout9_refused_without_amendment3(tmp_path, monkeypatch):
    m = load()
    monkeypatch.setenv("SPECLOCK_SEALED_DIR", str(tmp_path / "sealed"))
    m.select("heldout9")
    assert m.SERVICE == "speclock-heldout9" and m.ARCHIVE.name == "heldout9.tar.enc"
    m.ROOT = tmp_path
    m.GATE = tmp_path / "T6-pass.json"
    m.GATE.write_text("{}")
    with pytest.raises(SystemExit) as e:
        m.unseal(tmp_path / "out")
    assert "PROTOCOL-AMENDMENT-3" in str(e.value)
    assert not (tmp_path / "out").exists()


def test_unseal_heldout9_refused_without_t6(tmp_path, monkeypatch):
    m = load()
    monkeypatch.setenv("SPECLOCK_SEALED_DIR", str(tmp_path / "sealed"))
    m.select("heldout9")
    m.GATE = tmp_path / "absent-T6-pass.json"
    with pytest.raises(SystemExit) as e:
        m.unseal(tmp_path / "out")
    assert "T6-pass.json" in str(e.value)
    assert not (tmp_path / "out").exists()


def test_run_benchmark_heldout9_gate_wired():
    src = (ROOT / "scripts" / "run_benchmark.py").read_text()
    assert '"heldout9": "T9g"' in src and "amendment3_committed" in src and "T9g refused" in src


@pytest.mark.skipif((ROOT / "evidence" / "PROTOCOL-AMENDMENT-3.md").exists(), reason="amendment 3 present; refusal path not reachable here")
def test_run_benchmark_heldout9_refuses_now():
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "run_benchmark.py"), "--mode", "offline", "--set", "heldout9"],
                       capture_output=True, text=True, cwd=ROOT, timeout=120)
    assert r.returncode != 0
    assert "refused" in (r.stderr + r.stdout)
