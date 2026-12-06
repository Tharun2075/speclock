"""T9 abstain rule: missing or conflicting ratings give unsure, confidence < 0.5, hand-off to the engineer of record."""
import pytest

from speclock import compliance, llm
from speclock.confidence import ENGINEER, FieldCheck, decide
from speclock.parsers.pdf import read_pdf
from speclock.schemas import HANDOFF_THRESHOLD, Requirement, Source, Status
from fixtures.mock_llm import ScriptedLLM
from pathlib import Path

RT = Path(__file__).resolve().parents[1] / "data" / "redteam"


@pytest.fixture(autouse=True)
def _reset_backend():
    yield
    llm.set_backend(None)


def _assert_abstains(d):
    assert d.status == Status.unsure
    assert d.confidence < HANDOFF_THRESHOLD < 0.5 + 1e-9
    assert d.handoff is not None and d.handoff.to == ENGINEER


def test_conflicting_rating_abstains():
    d = decide([FieldCheck(field="rating", required="65 kA", stated=["65 kA", "42 kA"], result="match")],
               "complies", 0.95, addressed=True)
    _assert_abstains(d)
    assert "conflicting rating" in d.reason


def test_unstated_rating_abstains_even_if_voltage_matches():
    d = decide([FieldCheck(field="voltage", required="15 kV", stated=["15 kV"], result="match"),
                FieldCheck(field="rating", required="1200 A", stated=[], result="not_stated")],
               "complies", 0.9, addressed=True)
    _assert_abstains(d)
    assert "rating" in d.reason


def test_voltage_and_rating_checked_separately():
    d = decide([FieldCheck(field="voltage", required="15 kV", stated=["15 kV"], result="match"),
                FieldCheck(field="rating", required="2000 A", stated=["1200 A"], result="mismatch")],
               "complies", 0.9, addressed=True)
    assert d.status == Status.deviates and "rating" in d.reason


def test_missing_document_abstains():
    d = decide([], "complies", 0.9, missing_documents=["TR-77"], addressed=True)
    _assert_abstains(d)


def test_low_model_confidence_abstains():
    _assert_abstains(decide([], "complies", 0.3))


def _req(rid, quote, doc="spec"):
    return Requirement(id=rid, section="26 23 00", paragraph="2.1", text=quote, category="testing",
                       sources=[Source(doc=doc, page=1, quote=quote)])


def test_two_hop_missing_report_is_unsure():
    """Model claims complies on 'see test report TR-77 (not attached)': the rule overrides it."""
    sub = list(read_pdf(RT / "missing-two-hop" / "submittal.pdf"))
    req = _req("r1", "Short-circuit withstand shall be proven by a certified test report.")
    llm.set_backend(ScriptedLLM(lambda s, u: {"results": [{
        "requirement_id": "r1", "addressed": True, "status": "complies", "confidence": 0.9,
        "fields": [], "quotes": [{"page": 1, "quote": "Short-circuit withstand: proven, see test report TR-77 (not attached)."}]}]}))
    [f], rep = compliance.check([req], sub, "sub")
    assert f.status == Status.unsure and f.confidence < 0.5
    assert f.handoff and f.handoff.to == ENGINEER
    assert "not supplied" in f.reason


def test_no_answer_or_model_error_is_unsure():
    sub = list(read_pdf(RT / "missing-two-hop" / "submittal.pdf"))
    reqs = [_req("r1", "a"), _req("r2", "b")]
    llm.set_backend(ScriptedLLM(lambda s, u: {"results": [{"requirement_id": "other", "status": "complies"}]}))
    fs, _ = compliance.check(reqs, sub, "sub")
    assert [f.status for f in fs] == [Status.unsure, Status.unsure]

    def boom(system, user, model):
        raise llm.LLMError("down")
    llm.set_backend(boom)
    fs, _ = compliance.check(reqs, sub, "sub")
    assert all(f.status == Status.unsure and f.handoff for f in fs)
