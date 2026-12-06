"""W39C: the two h12 false clears (text W-h12-23-17, scan W-h12s-10-04) were Pa submittals against an
in. w.g. limit that the model cleared while its own reason said 'exceeds'. Quotes are copied from the dump rows."""
import pytest

from speclock import guards
from speclock.compliance import apply_clear_guard, apply_guards
from speclock.schemas import Finding, Requirement, Source, Status

CASES = {
    "text": ("Static pressure drop shall not exceed 2.1 in. w.g.", "static pressure drop 548 Pa"),
    "scan": ("Mounting plate static pressure drop shall not exceed 1.1 in. w.g..",
             "17 mounting plate static pressure drop 299 Pa DS-122"),
}


def _row(spec_q, sub_q, status=Status.complies):
    f = Finding(requirement_id="r1", status=status, confidence=0.9,
                reason="model: 299 Pa = 1.20 in. w.g., exceeds 1.1.",
                sources=[Source(doc="spec", page=2, quote=spec_q), Source(doc="sub", page=4, quote=sub_q)])
    r = Requirement(id="r1", section="10 28 00", paragraph="2.2", text=spec_q, category="other",
                    sources=[Source(doc="spec", page=2, quote=spec_q)])
    return r, f


@pytest.mark.parametrize("kind", CASES)
def test_flag_off_leaves_the_clear(kind, monkeypatch):
    monkeypatch.delenv("SPECLOCK_CLEAR_GUARD", raising=False)
    r, f = _row(*CASES[kind])
    assert apply_clear_guard([r], [f])[0].status == Status.complies


@pytest.mark.parametrize("kind", CASES)
def test_flag_on_turns_clear_into_unsure(kind, monkeypatch):
    monkeypatch.setenv("SPECLOCK_CLEAR_GUARD", "1")
    r, f = _row(*CASES[kind])
    out = apply_clear_guard([r], [f])[0]
    assert out.status == Status.unsure and len(out.sources) >= 2


def test_ok_rows_and_other_statuses_untouched(monkeypatch):
    monkeypatch.setenv("SPECLOCK_CLEAR_GUARD", "1")
    for spec, sub in (("Static pressure drop shall not exceed 1.1 in. w.g..", "static pressure drop 0.9 in. w.g."),
                      ("Static pressure drop maximum 0.9 in. w.g.", "static pressure drop 0.9 in. w.g."),
                      ("Static pressure drop shall not exceed 1.6 in. w.g..", "static pressure drop 1.1 in. w.g."),
                      ("Static pressure drop shall not exceed 1.1 in. w.g.", "static pressure drop 200 Pa"),
                      ("Static pressure drop shall be at least 1.1 in. w.g.", "static pressure drop 300 Pa")):
        r, f = _row(spec, sub)
        assert apply_clear_guard([r], [f])[0].status == Status.complies, (spec, sub)
    for st in (Status.deviates,):
        r, f = _row(*CASES["scan"], status=st)
        assert apply_clear_guard([r], [f])[0].status == st


def test_min_limit_breach_and_units(monkeypatch):
    r, f = _row("Static pressure drop shall be at least 1.1 in. w.g.", "static pressure drop 200 Pa")
    assert guards.clear_conflict(f)
    assert guards.clear_conflict(_row("Drop not to exceed 4 in. wc", "drop 2 kPa")[1])  # 2000 Pa > 996 Pa


def test_release_unit_guard_does_not_see_it(monkeypatch):
    """Why the case slipped: 'in. w.g.' reads as inches of length, so no Pa dimension to compare."""
    monkeypatch.delenv("SPECLOCK_CLEAR_GUARD", raising=False)
    r, f = _row(*CASES["scan"])
    assert guards.unit_conflict(r, f) is None
