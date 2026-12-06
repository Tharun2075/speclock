from speclock.schemas import AwardRecommendation


def test_approval_always_required():
    schema = AwardRecommendation.model_json_schema()
    assert schema["properties"]["approval_required"]["const"] is True
    assert schema["properties"]["state"]["const"] == "recommendation_for_human_approval"

import json
import re
from pathlib import Path

import pytest

from speclock import pipeline
from speclock.store import Store

ROOT = Path(__file__).resolve().parent.parent
PKG_B = sorted((ROOT / "data/synthetic/bids/pkg-b-ups").glob("*.pdf"))


def test_recommendation_is_never_an_award():
    res = pipeline.level_full([str(p) for p in PKG_B])
    rec = res.recommendation
    assert rec.approval_required is True
    assert rec.state == "recommendation_for_human_approval"
    dumped = json.dumps(res.model_dump(mode="json")).lower()
    assert "awarded" not in dumped
    assert re.search(r"recommendation only", dumped)


def test_award_recommendation_cannot_be_built_without_approval():
    from pydantic import ValidationError
    from speclock.schemas import AwardRecommendation
    with pytest.raises(ValidationError):
        AwardRecommendation(recommended_bidder="x", state="awarded", approval_required=False,
                            approver_role="x", reasons=[], sources=[], confidence=0.5)


def test_review_queue_needs_a_named_human():
    from speclock.schemas import Finding, Source
    st = Store()
    src = [Source(doc="d", page=1, quote="q")]
    st.put_findings([
        Finding(requirement_id="r1", status="unsure", confidence=0.4, reason="unclear", sources=src,
                handoff={"to": "engineer of record", "reason": "unclear"}),
        Finding(requirement_id="r2", status="complies", confidence=0.95, reason="matches", sources=src),
    ])
    q = st.review_queue()
    assert len(q) == 1                      # only the unsure one is handed off
    with pytest.raises(ValueError):
        st.resolve(q[0]["id"], "approve", "  ")
    assert len(st.review_queue()) == 1      # still open after the refused close
    st.resolve(q[0]["id"], "approve", "J. Engineer")
    assert st.review_queue() == []


def test_unsure_finding_without_handoff_is_rejected():
    from pydantic import ValidationError
    from speclock.schemas import Finding, Source
    with pytest.raises(ValidationError):
        Finding(requirement_id="r", status="unsure", confidence=0.9, reason="x",
                sources=[Source(doc="d", page=1, quote="q")])


def test_no_approval_wording_in_source():
    bad = re.compile(r"auto-award|auto-approve|fully autonomous", re.I)
    for p in list((ROOT / "src").rglob("*.py")) + list((ROOT / "scripts").rglob("*.py")):
        for n, line in enumerate(p.read_text().splitlines(), 1):
            assert not bad.search(line) or "T12-allow" in line, f"{p}:{n}"
