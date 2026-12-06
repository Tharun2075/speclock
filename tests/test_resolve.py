"""Wave 14A: second-pass resolver for unsure rows (stub backend, no API). A new verdict stands only when
both quotes are on their cited pages; anything else keeps the row unsure with its hand-off."""
import hashlib

import pytest

from speclock import compliance, llm
from speclock.compliance import RESOLVE_PROMPT, resolve_unsure, unsure_finding
from speclock.schemas import Requirement, Source, Status

SPEC = {1: "General notes.", 2: "2.2 Enclosure shall be NEMA ICS 6 Type 3R, outdoor, stainless steel.", 3: "2.3 Busbars."}
SUB = {1: "Cover sheet.", 2: "Enclosure: NEMA Type 1 indoor, painted steel.", 3: "Busbars copper."}
INDEX = {**{("spec", p): t for p, t in SPEC.items()}, **{("sub", p): t for p, t in SUB.items()}}


def _req(rid="r1"):
    return Requirement(id=rid, section="26 23 00", paragraph="2.2", text="Enclosure shall be NEMA ICS 6 Type 3R.",
                       sources=[Source(doc="spec", page=2, quote="Enclosure shall be NEMA ICS 6 Type 3R")])


def _unsure(rid="r1"):
    return unsure_finding(_req(rid), "earlier pass could not decide")


def _reply(label, spec_q="Enclosure shall be NEMA ICS 6 Type 3R", sub_q="Enclosure: NEMA Type 1 indoor",
           spec_p=2, sub_p=2):
    return (f"The submittal names a different enclosure type.\nSPEC_PAGE: {spec_p}\nSPEC_QUOTE: {spec_q}\n"
            f"SUB_PAGE: {sub_p}\nSUB_QUOTE: {sub_q}\nLABEL: {label}")


@pytest.fixture
def stub():
    seen = []

    def make(reply):
        def backend(system, user, model):
            seen.append((system, user, model))
            if isinstance(reply, Exception):
                raise reply
            return reply, 100, 10
        llm.set_backend(backend)
        return seen
    yield make
    llm.set_backend(None)


def _run(reply, stub, finding=None):
    seen = stub(reply)
    found = [finding or _unsure()]
    notes = resolve_unsure([_req()], found, "sub", INDEX, model="m")
    return found[0], notes, seen


def test_deviates_with_two_verified_quotes_is_accepted(stub):
    f, notes, seen = _run(_reply("DEVIATES"), stub)
    assert f.status == Status.deviates and f.handoff is None
    assert {(s.doc, s.page) for s in f.sources} == {("spec", 2), ("sub", 2)}
    assert notes == {0: "resolved deviates"} and seen[0][2] == "m"


def test_complies_with_two_verified_quotes_is_accepted(stub):
    f, notes, _ = _run(_reply("COMPLIES", sub_q="Busbars copper", sub_p=3), stub)
    assert f.status == Status.complies and notes == {0: "resolved complies"}


def test_fabricated_quote_stays_unsure(stub):
    f, notes, _ = _run(_reply("DEVIATES", sub_q="Enclosure: NEMA Type 4X stainless"), stub)
    assert f.status == Status.unsure and f.handoff is not None
    assert "sub quote not verified" in notes[0]


def test_quote_on_wrong_page_stays_unsure(stub):
    f, notes, _ = _run(_reply("DEVIATES", sub_p=1), stub)
    assert f.status == Status.unsure and "not verified" in notes[0]


def test_fabricated_spec_quote_stays_unsure(stub):
    f, notes, _ = _run(_reply("COMPLIES", spec_q="Enclosure may be any NEMA type"), stub)
    assert f.status == Status.unsure and "spec quote not verified" in notes[0]


def test_missing_quote_or_trivial_quote_stays_unsure(stub):
    f, notes, _ = _run("Looks like it deviates.\nLABEL: DEVIATES", stub)
    assert f.status == Status.unsure and "no quote" in notes[0]
    f, notes, _ = _run(_reply("DEVIATES", sub_q="Enclosure"), stub)
    assert f.status == Status.unsure and "too short" in notes[0]


def test_still_unsure_keeps_handoff(stub):
    f, notes, _ = _run("Silent on this.\nLABEL: STILL_UNSURE", stub)
    assert f.status == Status.unsure and f.handoff is not None and "STILL_UNSURE" in notes[0]


def test_api_error_fails_closed(stub):
    f, notes, _ = _run(RuntimeError("down"), stub)
    assert f.status == Status.unsure and "call failed" in notes[0]


def test_only_unsure_rows_are_sent(stub):
    seen = stub(_reply("DEVIATES"))
    reqs = [_req("a"), _req("b")]
    found = [_unsure("a"), compliance.Finding(requirement_id="b", status=Status.complies, confidence=0.9,
                                              reason="ok", sources=[Source(doc="sub", page=3, quote="Busbars copper")])]
    resolve_unsure(reqs, found, "sub", INDEX, model="m")
    assert len(seen) == 1 and found[1].status == Status.complies


def test_context_has_adjacent_spec_pages_and_whole_short_submittal(stub):
    _, _, seen = _run("x\nLABEL: STILL_UNSURE", stub)
    user = seen[0][1]
    for p in (1, 2, 3):
        assert f"[spec page {p}]" in user and f"[sub page {p}]" in user
    assert "earlier pass could not decide" not in user  # the earlier rationale is not shown


def test_prompt_is_frozen():
    assert hashlib.sha256(RESOLVE_PROMPT.encode()).hexdigest()[:12] == FROZEN


@pytest.mark.parametrize("on", [False, True])
def test_switch_in_check(monkeypatch, on):
    monkeypatch.setattr(compliance, "RESOLVE", on)
    called = []
    monkeypatch.setattr(compliance, "resolve_unsure", lambda *a, **k: called.append(1) or {})
    monkeypatch.setattr(compliance, "VERIFY", False)
    monkeypatch.setattr(compliance, "RECHECK", False)
    llm.set_backend(lambda s, u, m: ('{"results": []}', 1, 1))
    try:
        compliance.check([_req()], [], "sub", batch=5)
    finally:
        llm.set_backend(None)
    assert called == ([1] if on else [])


FROZEN = "83b0ad01f1aa"  # Wave 14A prompt; any edit to RESOLVE_PROMPT must be a new wave
