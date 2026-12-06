"""Recall-safe atomic (SPECLOCK_ATOMIC_SAFE): whole verdicts stay; sibling flags only under complies/unsure parents."""
from speclock import atomic, citations, compliance, pipeline
from speclock.schemas import Finding, Handoff, Requirement, Source, Status


def req(rid):
    return Requirement(id=rid, section="26 00 00", paragraph="2.1", text="rule",
                       sources=[Source(doc="spec", page=1, quote="q")])


def fnd(rid, status):
    return Finding(requirement_id=rid, status=status, confidence=0.7, reason="r",
                   sources=[Source(doc="spec", page=1, quote="q")],
                   handoff=Handoff(reason="check") if status == Status.unsure else None)


def test_sibling_flags_only_under_open_parents_and_only_flags(monkeypatch):
    parents = {"A": Status.complies, "B": Status.unsure, "C": Status.missing, "D": Status.deviates}
    kids = [req(p + s) for p in parents for s in "ab"]
    seen = []
    monkeypatch.setattr(citations, "index_pages", lambda pages, doc=None: {})
    monkeypatch.setattr(atomic, "extend", lambda reqs, idx: reqs)
    monkeypatch.setattr(atomic, "split", lambda reqs: [r for r in reqs] + kids)

    def fake_check(reqs, *a, **k):
        seen.extend(r.id for r in reqs)
        return [fnd(r.id, Status.deviates if r.id.endswith("a") else Status.complies) for r in reqs], {}
    monkeypatch.setattr(compliance, "check", fake_check)
    whole = [fnd(p, s) for p, s in parents.items()]
    out = pipeline.sibling_flags([req(p) for p in parents], whole, [], [], "spec.pdf", "sub.pdf")
    assert sorted(seen) == ["Aa", "Ab", "Ba", "Bb"]          # missing/deviates parents are not split
    assert sorted(f.requirement_id for f in out) == ["Aa", "Ba"]  # only flags are added, never complies
