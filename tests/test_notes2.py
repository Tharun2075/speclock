"""SPECLOCK_NOTES2: second pass over Part 1 general notes can only ADD deviates; it never edits first-pass findings."""
from speclock import compliance, notes2
from speclock.schemas import Finding, Handoff, Requirement, Source, Status


def _req(i, text, para):
    return Requirement(id=i, section="26 00 00", paragraph=para, text=text, sources=[Source(doc="spec", page=1, quote=text)])


def _find(i, status):
    kw = {"handoff": Handoff(reason="check", question="q")} if status == Status.unsure else {}
    return Finding(requirement_id=i, status=status, confidence=0.9, reason="r",
                   sources=[Source(doc="sub", page=1, quote="x"), Source(doc="spec", page=1, quote="y")], **kw)


def test_only_unflagged_notes_are_checked():
    note = _req("n1", "All enclosures shall be rated NEMA 4X.", "1.3")
    prod = _req("p1", "Panel shall be rated NEMA 12.", "2.1")
    have = _req("n2", "All fasteners shall be Type 316 stainless steel.", "1.3")
    got = notes2.note_requirements([note, prod, have], [_find("n2", Status.complies)])
    assert [r.id for r in got] == ["n1"]


def test_add_flags_keeps_deviates_with_submittal_quote_only(monkeypatch):
    note = _req("n1", "All enclosures shall be rated NEMA 4X.", "1.3")
    note2 = _req("n3", "All fasteners shall be Type 316 stainless steel.", "1.3")
    seen = {}

    def fake(reqs, pages, doc, spec_index=None, note=""):
        seen["note"] = note
        return [_find("n1", Status.deviates), _find("n3", Status.complies)], None

    monkeypatch.setattr(compliance, "check", fake)
    first = [_find("p1", Status.complies)]
    before = [f.model_dump() for f in first]
    out = notes2.add_flags([note, note2], first, [], "sub")
    assert [f.requirement_id for f in out] == ["n1"] and out[0].status == Status.deviates
    assert [f.model_dump() for f in first] == before and "GENERAL NOTE" in seen["note"]


def test_flag_off_by_default(monkeypatch):
    monkeypatch.delenv("SPECLOCK_NOTES2", raising=False)
    assert not notes2.on()
    monkeypatch.setenv("SPECLOCK_NOTES2", "1")
    assert notes2.on()
