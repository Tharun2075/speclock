import subprocess, sys, os
from pathlib import Path

SRC = str(Path(__file__).resolve().parents[1] / "src")
CODE = "import os, speclock.config; print(sorted(k for k in os.environ if k.startswith('SPECLOCK_') and k != 'SPECLOCK_PROFILE'))"


def _flags(**env):
    e = {k: v for k, v in os.environ.items() if not k.startswith("SPECLOCK_")}
    e.update(env, PYTHONPATH=SRC)
    return subprocess.run([sys.executable, "-c", CODE], env=e, capture_output=True, text=True).stdout.strip()


def test_release_profile_on_by_default():
    out = _flags()
    for f in ("DEDUP", "DEDUP_POINTER", "UNITS", "RANGES", "COMPLY_GATE"):
        assert f"SPECLOCK_{f}" in out
    assert "SPECLOCK_NOTES2" in out  # W33: general-note second pass is a default
    assert "SPECLOCK_SCAN_VISION" in out  # W36: scan vision is a default; SPECLOCK_PROFILE=baseline opts out
    assert "SPECLOCK_PRECISION" in out  # W38: precedence resolver is a default; SPECLOCK_PROFILE=baseline opts out
    assert "SPECLOCK_NOTES'" not in out and "ADJUDICATE" not in out


def test_baseline_profile_and_env_override():
    assert _flags(SPECLOCK_PROFILE="baseline") == "[]"
    assert "SPECLOCK_DEDUP'" in _flags(SPECLOCK_PROFILE="baseline", SPECLOCK_DEDUP="0")
