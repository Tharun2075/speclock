"""Fixture tests for scripts/score_protocol.py (no network: the adjudicator is a stub)."""
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("sp", ROOT / "scripts" / "score_protocol.py")
sp = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(sp)

SPEC, SUB = "SPEC-A", "SUB-A"
GOLD = {"complete_gold": [
    {"spec_doc": SPEC, "submittal_doc": SUB, "status": "deviates",
     "spec_quote": "Motor efficiency shall be NEMA Premium at 93.6 percent minimum",
     "submittal_quote": "Motor efficiency 91.0 percent nominal"},
    {"spec_doc": SPEC, "submittal_doc": SUB, "status": "complies",
     "spec_quote": "Enclosure shall be NEMA 4X stainless steel construction",
     "submittal_quote": "Enclosure NEMA 4X type 304 stainless steel"},
    {"spec_doc": SPEC, "submittal_doc": SUB, "status": "deviates",
     "spec_quote": "Provide five year manufacturer warranty on all parts",
     "submittal_quote": "Warranty two years parts only"},
    {"spec_doc": SPEC, "submittal_doc": SUB, "status": "not_applicable",
     "spec_quote": "Seismic bracing shall comply with the building code requirements",
     "submittal_quote": ""},
]}


def f(status, spec_q, sub_q, rid="", text=""):
    src = [{"doc": SPEC + ".pdf", "page": 1, "quote": spec_q}]
    if sub_q:
        src.append({"doc": SUB + ".pdf", "page": 1, "quote": sub_q})
    return {"status": status, "requirement_id": rid, "requirement_text": text, "sources": src}


PRED = [
    f("deviates", "Motor efficiency shall be NEMA Premium at 93.6 percent minimum", "Motor efficiency 91.0 percent nominal"),
    f("deviates", "Enclosure shall be NEMA 4X stainless steel construction", "Enclosure NEMA 4X type 304 stainless steel"),
    f("complies", "Provide five year manufacturer warranty on all parts", "Warranty two years parts only"),
    f("deviates", "Sound level shall not exceed 70 dBA measured at one meter", "Sound pressure 78 dBA at 1 m", text="Max 70 dBA"),
    f("deviates", "Paint finish shall be baked polyester powder coat gray color", ""),
]


def test_classes_and_strict_numbers():
    res = sp.score_run(GOLD, {(SPEC, SUB): PRED})
    s = res["summary"]
    assert s["flags"] == 4
    assert (s["true_on_gold"], s["false_on_gold"], s["no_gold"]) == (1, 1, 2)
    assert s["strict_precision"] == 0.25 and s["gold_row_precision"] == 0.5
    assert s["strict_recall"] == 0.5 and s["deviation_gold"] == 2
    assert s["adjudication"]["unadjudicated"] == 2 and s["protocol_precision"] is None and s["go"] is False


def test_blind_adjudication_sees_only_three_fields():
    seen = []

    def call(system, user):
        seen.append(user)
        return {"verdict": "deviates"}

    res = sp.score_run(GOLD, {(SPEC, SUB): PRED}, do_adjudicate=True, call=call)
    assert len(seen) == 1  # the flag without a submittal quote cannot be adjudicated
    u = seen[0]
    assert u.startswith("REQUIREMENT: Max 70 dBA") and "SUBMITTAL QUOTE: Sound pressure 78 dBA" in u
    for leak in ("deviates", "complies", "gold", "status", "confidence"):
        assert leak not in u.lower()
    s = res["summary"]
    assert s["adjudication"] == {"adjudicated-true": 1, "adjudicated-false": 0, "unclear": 0, "unadjudicated": 1}
    # strict numbers are not changed by adjudication; the protocol column stays n/a while one flag is open
    assert s["strict_precision"] == 0.25 and s["protocol_precision"] is None
    verdicts = [r["adjudication"] for r in res["flags"] if r["class"] == "no_gold"]
    assert sorted(verdicts) == ["adjudicated-true", "unadjudicated"]


def test_protocol_precision_when_all_adjudicated():
    pred = PRED[:4]
    res = sp.score_run(GOLD, {(SPEC, SUB): pred}, do_adjudicate=True, call=lambda s, u: {"verdict": "complies"})
    s = res["summary"]
    assert s["adjudication"]["adjudicated-false"] == 1
    assert s["protocol_precision"] == round(1 / 3, 4)
    res = sp.score_run(GOLD, {(SPEC, SUB): pred}, do_adjudicate=True, call=lambda s, u: {"verdict": "unclear"})
    assert res["summary"]["adjudication"]["unclear"] == 1 and res["summary"]["protocol_precision"] == 0.5


def test_duplicate_flag_is_not_adjudicated():
    dup = PRED[:1] * 2
    res = sp.score_run(GOLD, {(SPEC, SUB): dup}, do_adjudicate=True, call=lambda s, u: 1 / 0)
    assert res["summary"]["duplicate"] == 1 and res["summary"]["no_gold"] == 0


def test_missing_pair_counts_for_recall_and_falls_back_to_submittal_pairs():
    gold = {"submittal_pairs": GOLD["complete_gold"][:3]}
    s = sp.score_run(gold, {})["summary"]
    assert s["flags"] == 0 and s["strict_recall"] == 0.0 and s["strict_precision"] is None


def test_from_summary_diagnostic():
    saved = {"summary": {"deviation_precision": 0.48}, "per_item": {"compliance": [
        {"deviation_flagged_true": 2, "deviation_flagged_on_gold_rows": 3, "deviation_predicted": 6,
         "deviation_gold": 5, "deviation_caught": 2}]}}
    s = sp.from_summary(saved)["summary"]
    assert s["label"].startswith("DIAGNOSTIC") and s["as_scored_precision"] == 0.48
    assert (s["true_on_gold"], s["false_on_gold"], s["no_gold"]) == (2, 1, 3)
    assert s["adjudication"]["unadjudicated"] == 3 and s["strict_precision"] == round(2 / 6, 4)
