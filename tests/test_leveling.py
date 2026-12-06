import json
from pathlib import Path

import pytest

from speclock import leveling

ROOT = Path(__file__).resolve().parent.parent
PKGS = sorted((ROOT / "data/synthetic/bids").glob("pkg-*"))


@pytest.mark.parametrize("pkg", PKGS, ids=lambda p: p.name)
def test_every_bid_line_cites_a_page_and_quote(pkg):
    res = leveling.level_bids([str(p) for p in sorted(pkg.glob("*.pdf"))], use_model=False)
    assert res.matrix
    for line in res.matrix:
        assert line.sources and all(s.quote and s.page >= 1 for s in line.sources)
    for issue in res.issues:
        assert issue["sources"] if isinstance(issue, dict) else issue.sources


def _caught(trap, bidder_issues):
    """A trap counts as caught when an issue on that bidder cites its quote or page, or names its item."""
    quote = trap["quote"].lower().lstrip("*- ")[:40]
    note = trap["note"].lower()
    for i in bidder_issues:
        blob = json.dumps(i).lower()
        if quote in blob:
            return True
        if trap["type"] == "missing_line_item":
            item = note.split("'")[1] if "'" in note else ""
            if item and item in blob:
                return True
        if trap["type"] != "missing_line_item" and any(s["page"] == trap["page"] for s in i["sources"]):
            return True
    return False


@pytest.mark.parametrize("pkg", PKGS, ids=lambda p: p.name)
def test_seeded_traps_are_found(pkg):
    gold = json.loads((pkg / "gold.json").read_text())
    res = leveling.level_bids([str(p) for p in sorted(pkg.glob("*.pdf"))], use_model=False)
    issues = [i if isinstance(i, dict) else i.model_dump(mode="json") for i in res.issues]
    missed = []
    for b in gold["bids"]:
        mine = [i for i in issues if i["bidder"] == b["bidder"]]
        for t in b["traps"]:
            if not t.get("control") and not _caught(t, mine):  # a control row has nothing to catch
                missed.append((b["bidder"], t["type"], t["quote"][:40]))
    assert not missed, missed


def test_rejects_wrong_bid_count():
    with pytest.raises(Exception):
        leveling.level_bids([str(next(PKGS[0].glob("*.pdf")))], use_model=False)


def test_recommendation_is_for_a_human():
    res = leveling.level_bids([str(p) for p in sorted(PKGS[0].glob("*.pdf"))], use_model=False)
    assert res.recommendation.approval_required is True


# ---- Wave 5A: seeded transformer package (SYNTHETIC SAMPLE): rating and stated-total checks, offline
def test_pkg_d_rating_and_total_checks():
    import json
    from pathlib import Path
    from speclock import leveling
    bd = Path(__file__).resolve().parent.parent / "data" / "synthetic" / "bids" / "pkg-d-transformer"
    g = json.loads((bd / "gold.json").read_text())
    r = leveling.level_bids([str(bd / b["file"]) for b in g["bids"]], use_model=False)
    by = {}
    for i in r.issues:
        for s in i.sources:
            by.setdefault(Path(s.doc).stem, []).append((i.kind, s.quote))
    files = {Path(b["file"]).stem: Path(b["file"]).stem for b in g["bids"]}
    assert any(k == "rating_mismatch" and "700 kVA" in q for k, q in by[files["sample-magnetics"]])
    assert any(k == "unsure" for k, q in by[files["imaginary-grid"]])
    assert any(k == "arithmetic_error" and "Total base bid" in q for k, q in by[files["demo-substation"]])
    assert not any(k in ("rating_mismatch", "unsure", "arithmetic_error") for k, q in by.get(files["example-transformer"], []))


def test_rating_check_spec_wins_and_conflict_is_unsure():
    from speclock.leveling import rating_issues, ParsedBid, requirement_lines
    from speclock.schemas import Source
    off = Source(doc="b.pdf", page=2, quote="Pad-mounted transformer, 700 kVA")
    fake = Source(doc="b.pdf", page=1, quote="Requirement: pad-mounted transformer rated not less than 700 kVA.")
    spec = Source(doc="spec.pdf", page=4, quote="Pad-mounted transformer rated not less than 750 kVA.")
    b = ParsedBid(bidder="B", file="b.pdf", rating_lines=[off, fake])
    # spec given: only the spec judges, so the bid's own restated 700 kVA cannot excuse it
    kinds = [i.kind for i in rating_issues(b, requirement_lines([spec], from_spec=True))]
    assert kinds == ["rating_mismatch"]
    # no spec and bid copies disagree: report unsure, do not pick one
    other = Source(doc="a.pdf", page=1, quote="Requirement: pad-mounted transformer rated not less than 750 kVA.")
    assert [i.kind for i in rating_issues(b, [fake, other])] == ["unsure"]
