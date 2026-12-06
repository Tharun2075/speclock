from speclock import comply_gate as G
from speclock.schemas import Finding, Handoff, Source, Status

SP, SB = "spec", "sub"


def row(spec, sub, reason="Meets the requirement.", conf=0.95, rid="26 23 00-2.2.A-a"):
    return Finding(requirement_id=rid, status=Status.complies, confidence=conf, reason=reason,
                   sources=[Source(doc=SP, page=1, quote=spec), Source(doc=SB, page=1, quote=sub)],
                   handoff=Handoff(reason="low confidence") if conf < 0.7 else None)


def j(f, items=None, idx=None):
    return G.judge_row(f, SB, items or {}, idx)[0]


def test_clear_row_passes():
    assert j(row("2.2.A Casing design life minimum 29 years.", "casing design life 35 years")) is None


def test_number_outside_limit_deviates():
    assert j(row("2.2.B Wall thickness minimum 1.95 in.", "wall thickness 1.90 in")) == Status.deviates


def test_unit_conversion_deviates():
    assert j(row("Wall thickness shall be not less than 25.4 mm.", "wall thickness 0.9 in")) == Status.deviates


def test_table_precedence_does_not_flag():
    spec = "2.2.B Wall thickness shall be minimum 1.95 in."
    idx = {(SP, 1): spec + "\nWall thickness minimum 1.80 in per table"}
    assert j(row(spec, "wall thickness 1.85 in"), idx=idx) is None


def test_addendum_replaces_limit():
    items = {"2.2.A": [(1, "29 years", "40 years", "Paragraph 2.2.A (x): delete ...", 3)]}
    assert j(row("2.2.A Casing design life minimum 29 years.", "casing design life 35 years"), items) == Status.deviates


def test_unreadable_value_unsure():
    assert j(row("Motor design life shall be at least 11 years.", "motor design life [?] years")) == Status.unsure


def test_self_contradiction_unsure():
    assert j(row("2.2.P Full-load current shall not exceed 63 A.", "full-load current 51 A",
                 reason="Current exceeds the maximum.")) == Status.unsure


def test_meets_or_exceeds_not_contradiction():
    assert j(row("2.2.A Casing design life minimum 29 years.", "casing design life 35 years",
                 reason="Value meets or exceeds the minimum.")) is None


def test_low_confidence_unsure():
    assert j(row("2.2.A Casing design life minimum 29 years.", "casing design life 35 years", conf=0.6)) == Status.unsure


def test_flag_off_by_default(monkeypatch):
    monkeypatch.delenv("SPECLOCK_COMPLY_GATE", raising=False)
    assert not G.on()
    monkeypatch.setenv("SPECLOCK_COMPLY_GATE", "1")
    assert G.on()
