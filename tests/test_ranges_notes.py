"""W30B: typed min/max/range comparator (ranges.py) and scoped general notes (notes.py). No model calls."""
import pytest
import random

from speclock import notes, pipeline, ranges
from speclock.schemas import Finding, Requirement, Source, Status

def given(**strats):
    """Seeded stand-in for hypothesis.given (not installed here): 300 random cases per test."""
    def deco(fn):
        def run():
            rng = random.Random(30)
            for _ in range(300):
                fn(**{k: v(rng) for k, v in strats.items()})
        run.__name__ = fn.__name__
        return run
    return deco


class st:
    floats = staticmethod(lambda a, b: lambda r: r.uniform(a, b))
    integers = staticmethod(lambda a, b: lambda r: r.randint(a, b))


def _req(text, para="2.1.A", parameter="short circuit rating", rid="r1"):
    return Requirement(id=rid, section="26 24 16", paragraph=para, text=text, parameter=parameter,
                       sources=[Source(doc="spec", page=1, quote=text)])


def _c(text):
    return ranges.parse_constraint(_req(text))


def test_min_range_straddle_violates():
    assert ranges.compare(_c("Short circuit rating shall be not less than 10 kA."), ranges.parse_interval("8 to 12 kA")) == "violates"


def test_max_range_straddle_violates():
    assert ranges.compare(_c("Operating temperature shall not exceed 40 mm."), ranges.parse_interval("30 to 45 mm")) == "violates"


def test_range_inside_ok():
    assert ranges.compare(_c("Short circuit rating not less than 10 kA."), ranges.parse_interval("10-14 kA")) == "ok"


def test_unit_conversion_kv_v():
    assert ranges.compare(_c("Voltage shall not exceed 1 kV."), ranges.parse_interval("600 to 900 V")) == "ok"
    assert ranges.compare(_c("Voltage shall not exceed 1 kV."), ranges.parse_interval("600 to 1100 V")) == "violates"


def test_ambiguous_units_unsure():
    c = _c("Short circuit rating not less than 10 kA.")
    assert ranges.compare(c, ranges.parse_interval("8 to 12")) == "unsure"
    assert ranges.compare(c, ranges.parse_interval("8 to 12 psi")) == "unsure"
    assert ranges.compare(c, None) == "unsure"


def test_between_and_tolerance():
    assert ranges.compare(_c("Pressure between 5 and 9 psi."), ranges.parse_interval("4 to 8 psi")) == "violates"
    assert ranges.compare(_c("Voltage 120 V ± 5%."), ranges.parse_interval("118 V")) == "ok"
    assert ranges.compare(_c("Voltage 120 V ± 5%."), ranges.parse_interval("110 V")) == "violates"


def test_flag_flips_only_proven_violation():
    req = _req("Short circuit rating shall be not less than 10 kA.")
    sub = Source(doc="sub", page=2, quote="Short circuit rating 8 to 12 kA")
    f = Finding(requirement_id="r1", status=Status.complies, confidence=0.9, reason="ok", sources=[req.sources[0], sub])
    audit = [{}]
    assert ranges.range_flags([req], [f], audit)[0].status == Status.deviates
    sub2 = Source(doc="sub", page=2, quote="Short circuit rating 10 to 12 kA")
    g = f.model_copy(update={"sources": [req.sources[0], sub2]})
    assert ranges.range_flags([req], [g], [{}])[0].status == Status.complies
    sub3 = Source(doc="sub", page=2, quote="Rating 8 to 12 kA")   # parameter words absent: no verdict
    h = f.model_copy(update={"sources": [req.sources[0], sub3]})
    assert ranges.range_flags([req], [h], [{}])[0].status == Status.complies


@given(lo=st.floats(0, 1e4), width=st.floats(0, 1e4), bound=st.floats(0.1, 1e4))
def test_property_min_matches_interval_math(lo, width, bound):
    c = ranges.Constraint("min", "A", lo=bound)
    iv = ranges.Interval("A", lo, lo + width)
    assert ranges.compare(c, iv) == ("ok" if lo >= bound - 1e-9 * max(1, lo, lo + width) else "violates")


@given(lo=st.floats(0, 1e4), width=st.floats(0, 1e4), bound=st.floats(0.1, 1e4))
def test_property_max_matches_interval_math(lo, width, bound):
    c = ranges.Constraint("max", "A", hi=bound)
    iv = ranges.Interval("A", lo, lo + width)
    assert ranges.compare(c, iv) == ("ok" if lo + width <= bound + 1e-9 * max(1, lo, lo + width) else "violates")


@given(a=st.integers(1, 999), b=st.integers(1, 999), bound=st.integers(1, 999))
def test_property_range_text_order_invariant(a, b, bound):
    c = _c(f"Short circuit rating not less than {bound} kA.")
    assert ranges.compare(c, ranges.parse_interval(f"{a} to {b} kA")) == ranges.compare(c, ranges.parse_interval(f"{b} to {a} kA"))


@given(x=st.integers(1, 500), bound=st.integers(1, 500))
def test_property_unit_scale_invariant(x, bound):
    c1 = _c(f"Voltage not less than {bound} kV.")
    c2 = _c(f"Voltage not less than {bound * 1000} V.")
    iv = ranges.parse_interval(f"{x} to {x + 1} kV")
    assert ranges.compare(c1, iv) == ranges.compare(c2, iv)


def test_general_note_detection_and_scope():
    n = _req("All enclosures furnished under this Section shall be rated NEMA 4X, except pull boxes.", para="1.3.A")
    assert notes.is_general_note(n)
    sc = notes.scope(n)
    assert sc["applies_to"] == "enclosures" and sc["exceptions"].startswith("pull boxes")
    assert not notes.is_general_note(_req("Submit shop drawings within 10 days.", para="1.2.A"))
    assert not notes.is_general_note(_req("All enclosures furnished under this Section shall be NEMA 4X.", para="2.1.A"))


def test_scope_keeps_part1_notes_only_when_flag_on(monkeypatch):
    n = _req("All enclosures furnished under this Section shall be rated NEMA 4X.", para="1.3.A", rid="n")
    p = _req("Enclosure NEMA 12.", rid="p")
    proc = _req("Submit shop drawings.", para="1.2.A", rid="s")
    monkeypatch.delenv("SPECLOCK_NOTES", raising=False)
    assert [r.id for r in pipeline.product_requirements([n, p, proc])] == ["p"]
    monkeypatch.setenv("SPECLOCK_NOTES", "1")
    assert [r.id for r in pipeline.product_requirements([n, p, proc])] == ["n", "p"]
