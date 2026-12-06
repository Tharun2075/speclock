import pytest
from pydantic import ValidationError
from speclock.schemas import AwardRecommendation, Finding, Source

SRC = [{"doc": "spec.pdf", "page": 3, "quote": "rated 65 kA"}]


def test_finding_requires_sources():
    with pytest.raises(ValidationError):
        Finding(requirement_id="r1", status="complies", confidence=0.9, reason="ok", sources=[])


def test_confidence_bounds():
    with pytest.raises(ValidationError):
        Finding(requirement_id="r1", status="complies", confidence=1.2, reason="ok", sources=SRC)


def test_unsure_needs_handoff():
    with pytest.raises(ValidationError):
        Finding(requirement_id="r1", status="unsure", confidence=0.4, reason="two ratings", sources=SRC)
    f = Finding(requirement_id="r1", status="unsure", confidence=0.4, reason="two ratings", sources=SRC,
                handoff={"reason": "conflicting short-circuit ratings"})
    assert f.handoff.to == "engineer of record"


def test_no_award_state():
    with pytest.raises(ValidationError):
        AwardRecommendation(reasons=["x"], sources=SRC, confidence=0.7, approval_required=False)
    with pytest.raises(ValidationError):
        AwardRecommendation(reasons=["x"], sources=SRC, confidence=0.7, state="awarded")
    a = AwardRecommendation(recommended_bidder="Bidder A", reasons=["lowest leveled"], sources=SRC, confidence=0.7)
    assert a.approval_required is True


def test_source_page_positive():
    with pytest.raises(ValidationError):
        Source(doc="d", page=0, quote="q")
