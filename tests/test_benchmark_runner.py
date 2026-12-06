"""Scorer tests for scripts/run_benchmark.py using fake outputs only (never touches the held-out set)."""
import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location("rb", Path(__file__).resolve().parent.parent / "scripts" / "run_benchmark.py")
rb = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rb)

Q1 = "The enclosure shall be NEMA 3R rated for outdoor installation."
Q2 = "Short circuit rating shall be not less than 65 kA at 480 volts."
Q3 = "Provide factory testing witnessed by the owner representative."
GOLD_REQ = [{"quote": Q1}, {"quote": Q2}, {"quote": Q3}]
GOLD_CMP = [{"requirement_id": "R1", "status": "complies", "submittal_quote": Q1},
            {"requirement_id": "R2", "status": "deviates", "submittal_quote": Q2},
            {"requirement_id": "R3", "status": "missing", "submittal_quote": Q3}]
TRAPS = [{"quote": "Price excludes freight and commissioning."}, {"quote": "Permits by others."}]


def src(q):
    return {"doc": "d.pdf", "page": 1, "quote": q}


def test_perfect_scores_one():
    pred = [{"text": q["quote"], "sources": [src(q["quote"])]} for q in GOLD_REQ]
    e = rb.score_extraction(pred, GOLD_REQ)
    assert e["recall"] == 1.0 and e["precision"] == 1.0
    f = [{"requirement_id": g["requirement_id"], "status": g["status"], "confidence": 0.9, "sources": [src(g["submittal_quote"])]} for g in GOLD_CMP]
    c = rb.score_compliance(f, GOLD_CMP)
    assert c["accuracy"] == 1.0 and c["wrong_but_confident"] == 0 and c["unsure"] == 0
    b = rb.score_bids([{"sources": [src(t["quote"])]} for t in TRAPS], TRAPS)
    assert b["recall"] == 1.0


def test_bad_output_scores_low_and_counts_confident_errors():
    e = rb.score_extraction([{"text": "Paint it blue.", "sources": [src("Paint it blue.")]}], GOLD_REQ)
    assert e["recall"] == 0.0 and e["precision"] == 0.0
    f = [{"requirement_id": "R1", "status": "deviates", "confidence": 0.95, "sources": []},
         {"requirement_id": "R2", "status": "complies", "confidence": 0.9, "sources": []},
         {"requirement_id": "R3", "status": "unsure", "confidence": 0.2, "sources": []}]
    c = rb.score_compliance(f, GOLD_CMP)
    assert c["accuracy"] == 0.0 and c["wrong_but_confident"] == 2 and c["unsure"] == 1
    assert rb.score_bids([{"sources": [src("nothing relevant")]}], TRAPS)["recall"] == 0.0


def test_missing_rows_count_as_not_returned():
    c = rb.score_compliance([], GOLD_CMP)
    assert c["not_returned"] == 3 and c["accuracy"] == 0.0


def test_citation_validity_uses_verifier():
    idx = {("d.pdf", 1): "alpha"}
    ok = lambda s, i: None if s["quote"] in i[(s["doc"], s["page"])] else "not on page"
    r = rb.citation_validity([{"sources": [src("alpha"), src("beta")]}], idx, ok)
    assert r["sources_checked"] == 2 and r["rate"] == 0.5


# ---- Wave 5A: controls, expect-kind, per-bid doc, precision on labelled pages
def _issue(kind, doc, q):
    return {"kind": kind, "sources": [{"doc": doc, "page": 2, "quote": q}]}


def test_control_unflagged_is_true_negative_not_trap():
    g = [{"quote": "Pad-mounted transformer, 700 kVA", "file": "b.pdf"},
         {"quote": "Pad-mounted transformer, 750 kVA", "file": "a.pdf", "control": True}]
    r = rb.score_bids([_issue("rating_mismatch", "b.pdf", "Pad-mounted transformer, 700 kVA")], g)
    assert (r["traps"], r["caught"], r["recall"], r["control_tn"], r["control_fp"]) == (1, 1, 1.0, 1, 0)


def test_control_flagged_is_false_positive():
    g = [{"quote": "Pad-mounted transformer, 750 kVA", "file": "a.pdf", "type": "control_rating_ok"}]
    r = rb.score_bids([_issue("rating_mismatch", "a.pdf", "Pad-mounted transformer, 750 kVA")], g)
    assert r["control_fp"] == 1 and r["recall"] is None


def test_trap_matches_only_its_own_bid_doc():
    g = [{"quote": "Pad-mounted transformer", "file": "c.pdf"}]
    assert rb.score_bids([_issue("unsure", "other.pdf", "Pad-mounted transformer")], g)["caught"] == 0
    assert rb.score_bids([_issue("unsure", "/x/c.pdf", "Pad-mounted transformer")], g)["caught"] == 1


def test_expect_requires_matching_kind():
    g = [{"quote": "Pad-mounted transformer", "file": "c.pdf", "expect": "unsure"}]
    assert rb.score_bids([_issue("rating_mismatch", "c.pdf", "Pad-mounted transformer")], g)["caught"] == 0
    assert rb.score_bids([_issue("unsure", "c.pdf", "Pad-mounted transformer")], g)["caught"] == 1


def test_precision_counts_only_labelled_pages():
    pred = [{"text": Q1, "sources": [{"doc": "d", "page": 1, "quote": Q1}]},
            {"text": "Unlabelled clause on another page.", "sources": [{"doc": "d", "page": 9, "quote": "Unlabelled clause."}]}]
    gold = [{"quote": Q1, "sources": [{"page": 1, "quote": Q1}]}]
    assert rb.score_extraction(pred, gold)["precision"] == 0.5
    r = rb.score_extraction(pred, gold, rb.gold_pages(gold))
    assert r["precision"] == 1.0 and r["pred_on_labelled_pages"] == 1


def test_deviation_precision_counts_every_flag():
    # R2 deviates correctly, R1 flagged deviates but gold complies, R9 has no gold row: 1 of 3 flags true
    f = [{"requirement_id": "R1", "status": "deviates", "confidence": 0.9, "sources": []},
         {"requirement_id": "R2", "status": "deviates", "confidence": 0.9, "sources": []},
         {"requirement_id": "R3", "status": "missing", "confidence": 0.9, "sources": []},
         {"requirement_id": "R9", "status": "deviates", "confidence": 0.9, "sources": []}]
    c = rb.score_compliance(f, GOLD_CMP)
    assert c["deviation_predicted"] == 3 and c["deviation_flagged_true"] == 1
    assert c["deviation_flagged_on_gold_rows"] == 2 and c["deviation_precision"] == round(1 / 3, 4)
    assert c["accuracy_by_status"] == {"complies": {"gold": 1, "right": 0}, "deviates": {"gold": 1, "right": 1},
                                       "missing": {"gold": 1, "right": 1}}


def test_deviation_precision_none_when_nothing_flagged():
    c = rb.score_compliance([{"requirement_id": "R1", "status": "complies", "confidence": 0.9, "sources": []}], GOLD_CMP)
    assert c["deviation_precision"] is None and c["deviation_predicted"] == 0
    assert c["accuracy_by_status"]["deviates"] == {"gold": 1, "right": 0}


def test_summary_pools_deviation_precision_and_status_split():
    a = rb.score_compliance([{"requirement_id": "R2", "status": "deviates", "sources": []}], GOLD_CMP)
    b = rb.score_compliance([{"requirement_id": "R1", "status": "deviates", "sources": []},
                             {"requirement_id": "R3", "status": "missing", "sources": []}], GOLD_CMP)
    s = rb.summarise({"compliance": [a, b], "extraction": [], "bids": []}, [])
    assert s["deviation_flagged"] == 2 and s["deviation_flagged_true"] == 1 and s["deviation_precision"] == 0.5
    assert s["deviation_gold"] == 2 and s["compliance_rows"] == 6
    assert s["accuracy_by_status"]["missing"] == {"gold": 2, "right": 1, "accuracy": 0.5}


def test_status_split_never_counts_unsure_as_right():
    gold = [{"requirement_id": "R1", "status": "unsure"}, {"requirement_id": "R2", "status": "complies"}]
    r = rb.score_compliance([{"requirement_id": "R1", "status": "unsure", "sources": []},
                             {"requirement_id": "R2", "status": "complies", "sources": []}], gold)
    assert r["right"] == 1
    assert r["accuracy_by_status"] == {"unsure": {"gold": 1, "right": 0}, "complies": {"gold": 1, "right": 1}}


def test_surfaced_recall_counts_unsure_with_handoff_but_not_complies():
    """Wave 11: strict recall counts only deviates; surfaced recall also counts unsure rows carrying a hand-off."""
    gold = [{"requirement_id": f"D{i}", "status": "deviates", "submittal_quote": f"line {i}"} for i in range(4)]
    f = [{"requirement_id": "D0", "status": "deviates", "confidence": 0.9, "sources": []},
         {"requirement_id": "D1", "status": "unsure", "confidence": 0.3, "sources": [], "handoff": {"to": "engineer"}},
         {"requirement_id": "D2", "status": "unsure", "confidence": 0.3, "sources": []},
         {"requirement_id": "D3", "status": "complies", "confidence": 0.9, "sources": []}]
    c = rb.score_compliance(f, gold)
    assert c["deviation_caught"] == 1 and c["deviation_recall"] == 0.25
    assert c["deviation_surfaced"] == 2 and c["surfaced_deviation_recall"] == 0.5
    s = rb.summarise({"compliance": [c], "extraction": [], "bids": []}, [])
    assert s["surfaced_deviation_recall"] == 0.5 and s["deviation_recall"] == 0.25
    assert "Surfaced deviation recall" in rb.HEADER and "50%" in rb.fragment("X", "cloud", s, {"tokens": 0, "usd": 0, "seconds": 0})


def test_surfaced_recall_with_real_unsure_finding_has_handoff():
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
    from speclock.compliance import unsure_finding
    from speclock.schemas import Requirement, Source
    req = Requirement(id="D9", section="26", paragraph="1", text="x", sources=[Source(doc="spec", page=1, quote="x")])
    f = unsure_finding(req, "a second check did not confirm this deviation").model_dump(mode="json")
    c = rb.score_compliance([f], [{"requirement_id": "D9", "status": "deviates", "submittal_quote": "y"}])
    assert c["deviation_surfaced"] == 1 and c["deviation_caught"] == 0
