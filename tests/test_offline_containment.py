"""Wave 12A offline containment: local-model compliance and bid verdicts abstain unless opted in."""
from pathlib import Path

import pytest

from speclock import compliance, config, leveling
from speclock.confidence import ENGINEER
from speclock.schemas import HANDOFF_THRESHOLD, Finding, Source, Status

ROOT = Path(__file__).resolve().parent.parent
PKG = sorted((ROOT / "data/synthetic/bids").glob("pkg-*"))[0]
SRC = [Source(doc="spec.pdf", page=3, quote="rated 65 kA"), Source(doc="sub.pdf", page=2, quote="42 kA")]


def _f(status, conf=0.9):
    return Finding(requirement_id="R1", status=status, confidence=conf, reason="model reason", sources=SRC)


@pytest.mark.parametrize("env,expect", [({}, False), ({"SPECLOCK_OFFLINE": "1"}, True),
                                        ({"SPECLOCK_OFFLINE": "1", "SPECLOCK_OFFLINE_VERDICTS": "1"}, False),
                                        ({"SPECLOCK_OFFLINE_VERDICTS": "1"}, False)])
def test_contain_flag(monkeypatch, env, expect):
    for k in ("SPECLOCK_OFFLINE", "SPECLOCK_OFFLINE_VERDICTS"):
        monkeypatch.delenv(k, raising=False)
    for k, v in env.items():
        monkeypatch.setenv(k, v)
    assert config.contain_offline() is expect


@pytest.mark.parametrize("status", [Status.complies, Status.deviates, Status.missing])
def test_offline_verdict_becomes_unsure_handoff(status):
    audit = [{"requirement_id": "R1", "decided": status.value}]
    (out,) = compliance.contain_offline([_f(status)], audit)
    assert out.status == Status.unsure
    assert out.confidence < HANDOFF_THRESHOLD
    assert out.handoff is not None and out.handoff.to == ENGINEER
    assert "offline mode" in out.handoff.reason and "not validated" in out.reason
    assert status.value in out.reason          # the raw local verdict stays visible to the engineer
    assert out.sources == SRC                  # citations are kept for search
    assert audit[0]["offline_raw"] == status.value


def test_unsure_stays_untouched():
    f = compliance.unsure_finding(type("R", (), {"id": "R1", "sources": SRC[:1]})(), "conflicting rating")
    assert compliance.contain_offline([f]) == [f]


def test_bid_levelling_abstains_offline(monkeypatch):
    pdfs = [str(p) for p in sorted(PKG.glob("*.pdf"))]
    monkeypatch.delenv("SPECLOCK_OFFLINE", raising=False)
    online = leveling.level_bids(pdfs, use_model=False)
    monkeypatch.setenv("SPECLOCK_OFFLINE", "1")
    monkeypatch.delenv("SPECLOCK_OFFLINE_VERDICTS", raising=False)
    off = leveling.level_bids(pdfs, use_model=False)
    assert off.recommendation.recommended_bidder is None and off.recommendation.confidence == 0.0
    assert off.matrix == online.matrix                       # extraction stays on
    assert len(off.issues) == len(online.issues)
    assert all(i.kind == "unsure" and "offline mode" in i.reason for i in off.issues)
    monkeypatch.setenv("SPECLOCK_OFFLINE_VERDICTS", "1")
    opted = leveling.level_bids(pdfs, use_model=False)
    assert opted.recommendation.recommended_bidder == online.recommendation.recommended_bidder
