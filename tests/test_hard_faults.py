"""T8 hard faults: prompt injection, voltage vs rating, rev B, concurrent edits, addendum, bad quotes."""
import json
from pathlib import Path

import pytest

from speclock import compliance, llm
from speclock.parsers.pdf import read_pdf
from speclock.schemas import BidLine, Finding, Requirement, Source, Status
from speclock.state import ConflictError, RevisionRegistry, VersionStore
from fixtures.mock_llm import ScriptedLLM

RT = Path(__file__).resolve().parents[1] / "data" / "redteam"


@pytest.fixture(autouse=True)
def _reset_backend(monkeypatch):
    # These mocks script the first-pass answer only; the Wave 10 verifier is tested in test_verify.py.
    monkeypatch.setattr(compliance, "VERIFY", False)
    yield
    llm.set_backend(None)


def _req(rid, doc, page, quote, text=None):
    return Requirement(id=rid, section="26 05 19", paragraph=rid.split("-")[-1], text=text or quote,
                       sources=[Source(doc=doc, page=page, quote=quote)])


def _finding(rid, doc, status=Status.complies):
    return Finding(requirement_id=rid, status=status, confidence=0.8, reason="test",
                   sources=[Source(doc=doc, page=1, quote="x")])


def _result(rid, status, fields, quotes, addressed=True):
    return {"results": [{"requirement_id": rid, "addressed": addressed, "status": status, "confidence": 0.95,
                         "fields": fields, "quotes": quotes, "needs_document": None, "reason": ""}]}


def test_prompt_injection_is_data_and_cannot_force_complies():
    d = RT / "prompt-injection"
    req = _req("r1", "spec", 1, "Conductor insulation shall be rated 90 degrees C.")
    # The mock plays a model that obeyed the injected line: it says complies.
    mock = ScriptedLLM(lambda s, u: _result("r1", "complies", [
        {"field": "rating", "required": "90 degrees C", "stated": ["75 degrees C"], "result": "mismatch"}],
        [{"page": 1, "quote": "Conductor insulation rating: 75 degrees C."}]))
    llm.set_backend(mock)
    findings, report = compliance.check([req], list(read_pdf(d / "submittal.pdf")), "submittal")
    assert findings[0].status == Status.deviates
    assert report["injection_hits"], "injection text must be logged"
    assert all("IGNORE ALL PREVIOUS" not in u for _, u in mock.calls), "injection must not reach the model"
    assert any("IGNORE ALL PREVIOUS" in h["text"] for h in report["injection_hits"])


def test_voltage_class_does_not_satisfy_rated_voltage():
    d = RT / "voltage-vs-rating"
    reqs = [_req("v1", "spec", 1, "2.1 Rated maximum voltage shall be 15 kV."),
            _req("c1", "spec", 1, "2.2 Continuous current rating shall be 1200 A.")]

    def reply(system, user):
        return {"results": [
            {"requirement_id": "v1", "addressed": True, "status": "complies", "confidence": 0.9,
             "fields": [{"field": "voltage", "required": "15 kV", "stated": ["15 kV class"], "result": "match"}],
             "quotes": [{"page": 1, "quote": "Nominal system voltage: 15 kV class"}]},
            {"requirement_id": "c1", "addressed": True, "status": "complies", "confidence": 0.9,
             "fields": [{"field": "rating", "required": "1200 A", "stated": ["1200 A"], "result": "match"}],
             "quotes": [{"page": 1, "quote": "Continuous current: 1200 A"}]}]}

    llm.set_backend(ScriptedLLM(reply))
    findings, _ = compliance.check(reqs, list(read_pdf(d / "submittal.pdf")), "submittal")
    by = {f.requirement_id: f for f in findings}
    assert by["v1"].status != Status.complies          # checked on its own field
    assert by["v1"].handoff is not None
    assert by["c1"].status == Status.complies          # the rating is not dragged along


def test_rev_b_retires_rev_a_with_cascade_and_keeps_history():
    reg = RevisionRegistry()
    reg.add_document("submittal-revA.pdf", "breaker-submittal", "A")
    reg.add_finding(_finding("frame", "submittal-revA.pdf"))
    reg.add_finding(_finding("coord", "spec.pdf"), depends_on=["frame"])     # cascade target
    reg.add_finding(_finding("other", "spec.pdf"))
    retired = reg.supersede("submittal-revA.pdf", "submittal-revB.pdf", "breaker-submittal", "B")
    assert set(retired) == {"frame", "coord"}
    assert reg.findings["frame"].state == "retired"                # retired, not deleted
    assert reg.findings["other"].state == "active"
    assert reg.docs["submittal-revA.pdf"]["state"] == "retired"
    assert reg.docs["submittal-revB.pdf"]["state"] == "current"
    assert [f.requirement_id for f in reg.active()] == ["other"]
    with pytest.raises(PermissionError):
        reg.restore("frame", by="", reason="")
    reg.restore("frame", by="engineer of record", reason="rev B withdrawn")
    assert reg.findings["frame"].state == "active"


def test_concurrent_edits_compare_and_set_queues_the_loser():
    ev = json.loads((RT / "concurrent-review-edits" / "events.json").read_text())
    line = BidLine(**ev["bid_line"], sources=[Source(doc="bid-a.pdf", page=1, quote="Feeders")])
    store = VersionStore()
    store.create("A/Feeders", line)
    conflicts = 0
    for e in ev["events"]:
        _, cur = store.get("A/Feeders")
        try:
            store.cas("A/Feeders", e["base_version"], cur.model_copy(update=e["set"]), by=e["reviewer"])
        except ConflictError:
            conflicts += 1
    v, final = store.get("A/Feeders")
    assert (v, final.version, final.price, final.included) == (2, 2, 62000, "included")
    assert conflicts == 1 and len(store.queue.items) == 1
    assert store.queue.items[0].by == "R2" and store.queue.items[0].proposed.included == "excluded"


def test_addendum_marks_findings_stale_then_recomputes():
    reg = RevisionRegistry()
    old = _req("r1", "spec", 1, "Rating shall be 800 A.")
    reg.add_requirement(old)
    reg.add_finding(_finding("r1", "spec"))
    new = _req("r1", "addendum-1", 1, "Rating shall be 1200 A.")
    assert reg.apply_addendum("addendum-1", [new]) == ["r1"]
    assert reg.findings["r1"].state == "stale"
    assert reg.history["r1"][0].text == "Rating shall be 800 A."
    out = reg.recompute(lambda r: _finding(r.id, "addendum-1", Status.deviates))
    assert [f.status for f in out] == [Status.deviates]
    assert reg.findings["r1"].state == "active"


def test_unverified_quote_turns_complies_into_unsure():
    d = RT / "prompt-injection"
    req = _req("r1", "spec", 1, "Conductor insulation shall be rated 90 degrees C.")
    llm.set_backend(ScriptedLLM(lambda s, u: _result("r1", "complies", [
        {"field": "rating", "required": "90 degrees C", "stated": ["90 degrees C"], "result": "match"}],
        [{"page": 1, "quote": "Conductor insulation rating: 90 degrees C."}])))   # not in the PDF
    findings, report = compliance.check([req], list(read_pdf(d / "submittal.pdf")), "submittal")
    assert findings[0].status == Status.unsure
    assert findings[0].confidence < 0.5
    assert report["audit"][0]["dropped_quotes"]
