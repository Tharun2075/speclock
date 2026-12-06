"""Tests for scripts/value_calc.py (customer-entered inputs; review time always counted)."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("vc", ROOT / "scripts" / "value_calc.py")
vc = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(vc)


def test_plain_numbers():
    r = vc.calc(pages=60, manual_min_per_page=10, rate=30, machine_seconds=360,
                model_cost=2.0, reviewer_actions=20, review_min_per_action=3)
    assert r["manual_hours"] == 10.0 and r["manual_cost"] == 300.0
    assert r["review_hours"] == 1.0 and r["machine_hours"] == 0.1
    assert r["speclock_hours"] == 1.1 and r["speclock_cost"] == 32.0
    assert r["hours_difference"] == 8.9 and r["cost_difference"] == 268.0


def test_review_time_is_counted_and_saving_can_be_negative():
    r = vc.calc(pages=2, manual_min_per_page=1, rate=60, machine_seconds=0, reviewer_actions=30)
    assert r["speclock_hours"] == 1.5 and r["hours_difference"] < 0


def test_negative_input_rejected():
    with pytest.raises(ValueError):
        vc.calc(pages=-1, manual_min_per_page=5, rate=10)


def test_cli_prints_and_requires_inputs(capsys):
    assert vc.main(["--pages", "78", "--manual-min-per-page", "6", "--rate", "40",
                    "--reviewer-actions", "22", "--model-cost", "1.74"]) == 0
    out = capsys.readouterr().out
    assert "Manual:" in out and "SpecLock:" in out and "not a benchmark" in out
    with pytest.raises(SystemExit):
        vc.main(["--pages", "5"])
