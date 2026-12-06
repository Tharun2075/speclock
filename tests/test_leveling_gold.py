"""Gold bid-leveling cases: expected totals come from scripts/make_gold_bids.py (computed from the
line items, not from SpecLock output). Checks totals, no double counting, alternates kept out."""
import json
from pathlib import Path

import pytest

from speclock import leveling

ROOT = Path(__file__).resolve().parent.parent / "data" / "gold_bids"
CASES = sorted(p for p in ROOT.iterdir() if p.is_dir())


def _run(case):
    return leveling.level_bids(sorted(str(p) for p in case.glob("*.pdf")), None, use_model=False)


def test_cases_present():
    assert {c.name[:2] for c in CASES} == {"g1", "g2", "g3", "g4"}


@pytest.mark.parametrize("case", CASES, ids=lambda c: c.name)
def test_totals_match_gold(case):
    exp = json.loads((case / "expected.json").read_text())
    res = _run(case)
    got = {t.bidder: t for t in res.totals}
    assert set(got) == set(exp)
    for bidder, want in exp.items():
        t = got[bidder]
        for key in ("stated_total", "corrected_total", "leveled_total"):
            assert t.__dict__[key] == pytest.approx(want[key], abs=0.01), (case.name, bidder, key)
        assert t.gap_estimate == pytest.approx(want.get("gap_estimate", 0.0), abs=0.01)
        has_arith = any(i.kind == "arithmetic_error" and i.bidder == bidder for i in res.issues)
        assert has_arith == want.get("arithmetic_error", False), (case.name, bidder)


@pytest.mark.parametrize("case", CASES, ids=lambda c: c.name)
def test_no_double_counting(case):
    res = _run(case)
    for b in {t.bidder for t in res.totals}:
        lines = [m for m in res.matrix if m.bidder == b and m.price is not None and m.included != "excluded"]
        assert len({m.scope_item for m in lines}) == len(lines)  # one price per scope item
        t = next(t for t in res.totals if t.bidder == b)
        assert sum(m.price for m in lines) == pytest.approx(t.corrected_total, abs=0.01)


def test_exclusion_gap_is_labelled_estimate():
    res = _run(next(c for c in CASES if c.name.startswith("g3")))
    ex = [i for i in res.issues if i.kind == "exclusion"]
    assert ex and all(i.is_estimate and i.sources for i in ex)
