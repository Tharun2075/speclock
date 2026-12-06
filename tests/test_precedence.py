from speclock import precedence
from speclock.schemas import Finding, Source

TXT = "1.2 Where the text of Part 2 and Table 2.9 state different values for the same item, the text governs."
TBL = "Where Table 2.9 and the text state different values for the same item, the table governs."


def _f(rid, status, reason, quote, sub="pump casing static pressure drop 2.0 in. w.g."):
    return Finding(requirement_id=rid, status=status, confidence=0.95, reason=reason,
                   sources=[Source(doc="s-spec", page=2, quote=quote), Source(doc="s-submittal", page=2, quote=sub)])


def _pair(tdev=False):
    t = _f("21 30 00-2.2.C-r1", "deviates" if tdev else "complies",
           "static pressure drop 2.0 in. w.g. meets max 2.3 in. w.g. (ok)", "2.2.C Pump casing static pressure drop max 2.3.")
    b = _f("21 30 00-2.9-r2", "deviates", "static pressure drop: requires max 1.9 in. w.g., submittal states 2.0 in. w.g. (over)",
           "Pump casing static pressure drop shall not exceed 1.9.", sub="3 pump casing static pressure drop 2.0 in. w.g. DS-114")
    return [t, b]


def test_clause_text_and_table():
    assert precedence.clause(TXT) == ("2.9", "text")
    assert precedence.clause(TBL) == ("2.9", "table")
    assert precedence.clause("no precedence here") is None


def test_off_by_default(monkeypatch):
    monkeypatch.delenv("SPECLOCK_PRECISION", raising=False)
    assert not precedence.on()
    monkeypatch.setenv("SPECLOCK_PRECISION", "1")
    assert precedence.on()


def test_folds_losing_table_flag_into_governing_text_row():
    out, log = precedence.apply(_pair(), TXT)
    assert [f.requirement_id for f in out] == ["21 30 00-2.2.C-r1"]
    assert len(out[0].sources) == 4 and log[0]["governs"] == "text"


def test_governing_row_deviates_changes_nothing():
    out, log = precedence.apply(_pair(tdev=True), TXT)
    assert len(out) == 2 and not log


def test_no_clause_changes_nothing():
    out, log = precedence.apply(_pair(), "nothing")
    assert len(out) == 2 and not log


def test_table_governs_keeps_table_flag():
    out, _ = precedence.apply(_pair(), TBL)
    assert len(out) == 2


def test_different_parameter_not_folded():
    a, b = _pair()
    a = a.model_copy(update={"sources": [Source(doc="s-spec", page=2, quote="2.2.C Base plate design pressure max 9 psi."), a.sources[1]]})
    out, _ = precedence.apply([a, b], TXT)
    assert len(out) == 2
