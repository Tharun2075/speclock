"""Predeclared scoring protocol for held-out compliance runs (Wave 13B). Declared before any run.

Why: set 4 gold covers only requirements linked to rows, so a deviation flag on a requirement
with no gold row was counted "wrong" by run_benchmark.py. This script never changes that score;
it reports it next to an honest breakdown. It does not touch run_benchmark.py scoring or src.

PROTOCOL (fixed; any change needs a new version string and a note in the report)
VERSION = "sp-1"
 1. Inputs per (spec, submittal) pair: the pipeline findings (status, requirement_id, sources) and
    the gold rows. Gold rows = gold["complete_gold"] when present (set 5: every requirement in the
    scoped spec pages, status complies|deviates|missing|not_applicable), else gold["submittal_pairs"].
 2. A FLAG is a finding with status "deviates". Findings with other statuses are not flags.
 3. Alignment is one-to-one, the same priority as run_benchmark.score_compliance:
    requirement_id match > spec quote + submittal quote > spec quote > submittal quote
    (quote_match from run_benchmark; ties by token overlap).
 4. Each flag gets exactly one class:
      true_on_gold      aligned to a gold "deviates" row
      false_on_gold     aligned to a gold complies|missing|not_applicable row
      duplicate         not aligned (its gold row was taken by another finding) but it matches a gold
                        row by id or quote; reported in its own column, never adjudicated
      no_gold           matches no gold row at all -> blind adjudication (5)
 5. Blind adjudication of every no_gold flag: one separate model call (model SPECLOCK_ADJUDICATE_MODEL,
    default claude-opus-5-5) given ONLY the requirement (the flag's requirement text when it carries
    one, else the spec quote), the spec quote and the submittal quote. It never sees gold, the
    pipeline status, confidence or reason. Verdict deviates|complies|unclear maps to
    adjudicated-true|adjudicated-false|unclear. When the quotes were not saved, or --adjudicate is
    off, the flag is "unadjudicated". Verdicts sit in their own column; they are never merged into
    the strict numbers.
 6. Reported numbers (all of them, always side by side):
      strict_precision        true_on_gold / all flags                     (the run_benchmark number)
      gold_row_precision      true_on_gold / (true_on_gold + false_on_gold)
      protocol_precision      (true_on_gold + adjudicated-true) /
                              (true_on_gold + false_on_gold + adjudicated-true + adjudicated-false)
                              unclear, unadjudicated and duplicate flags are left out and counted
      strict_recall           gold deviates rows aligned to a flag / gold deviates rows
    Go criteria (from the Wave 12 plan, fixed): strict_recall >= 0.80, protocol_precision >= 0.85,
    and fabricated citations == 0 when a citation count is given. protocol_precision is "n/a" when
    any flag is unadjudicated; the go check then fails rather than guess.
 7. Diagnostic mode (--from-summary) only re-reads a saved run_benchmark result: flags not saved
    there become "unadjudicated". Diagnostic output is labelled DIAGNOSTIC and is never used for tuning.

Usage:
  score_protocol.py --gold gold.json --dump DIR [--adjudicate] --out OUT.json
      DIR = SPECLOCK_PRED_DUMP folder (heldout-compliance-<submittal>.json per pair)
  score_protocol.py --from-summary evidence/T7d-cloud.json --out OUT.json
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import sys
from pathlib import Path
from typing import Callable, Literal

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
_spec = importlib.util.spec_from_file_location("_rb", ROOT / "scripts" / "run_benchmark.py")
rb = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(rb)

VERSION = "sp-1"
GO = {"strict_recall": 0.80, "protocol_precision": 0.85}
ADJ_MODEL = os.environ.get("SPECLOCK_ADJUDICATE_MODEL", "claude-opus-5-5")
ADJ_SYSTEM = (
    "You check one line of a construction submittal against one specification requirement. "
    "Decide only from the two quotes given. Answer 'deviates' when the submittal quote shows the "
    "product does not meet the requirement, 'complies' when it shows the product meets it, and "
    "'unclear' when the quotes do not let you decide (different topic, missing value, ambiguous).")


def _st(p) -> str:
    return str(rb._src(p, "status")).split(".")[-1].lower()


def _stem(s: str) -> str:
    return Path(str(s)).name.rsplit(".pdf", 1)[0]


def _quotes(p, doc: str | None = None) -> list[str]:
    return [rb._src(s, "quote", "") for s in rb._src(p, "sources", []) or []
            if doc is None or _stem(rb._src(s, "doc", "")) == _stem(doc)]


def _links(g: dict, p) -> float:
    """Alignment strength of finding p to gold row g (0 = no link); same order as score_compliance."""
    if g.get("requirement_id") and str(rb._src(p, "requirement_id")) == str(g["requirement_id"]):
        return 9.0
    qs = _quotes(p)
    gq, gt = g.get("submittal_quote") or "", g.get("spec_quote") or g.get("requirement_text") or ""
    hq = bool(gq) and any(rb.quote_match(gq, q) for q in qs)
    ht = [len(rb._tokens(gt) & rb._tokens(q)) / max(1, len(rb._tokens(gt) | rb._tokens(q)))
          for q in qs if gt and rb.quote_match(gt, q)]
    if ht:
        return (2.0 if hq else 1.0) + max(ht)
    return 0.5 if hq else 0.0


def classify_pair(pred: list, gold: list[dict]) -> tuple[list[dict], dict]:
    """Return (one row per flag with its class, recall counts) for one (spec, submittal) pair."""
    cand = sorted(((s, gi, pi) for gi, g in enumerate(gold) for pi, p in enumerate(pred)
                   if (s := _links(g, p)) > 0), reverse=True)
    match, used = {}, {}
    for _, gi, pi in cand:
        if gi not in match and pi not in used:
            match[gi], used[pi] = pi, gi
    rows = []
    for pi, p in enumerate(pred):
        if _st(p) != "deviates":
            continue
        if pi in used:
            g = gold[used[pi]]
            cls = "true_on_gold" if g["status"] == "deviates" else "false_on_gold"
            gid, gst = g.get("requirement_id") or g.get("id"), g["status"]
        elif any(_links(g, p) > 0 for g in gold):
            cls, gid, gst = "duplicate", None, None
        else:
            cls, gid, gst = "no_gold", None, None
        rows.append({"class": cls, "gold_id": gid, "gold_status": gst,
                     "requirement_id": str(rb._src(p, "requirement_id", "")),
                     "requirement_text": str(rb._src(p, "requirement_text", "") or ""),
                     "spec_quote": "", "submittal_quote": "", "adjudication": None, "_p": p})
    dev_gold = [gi for gi, g in enumerate(gold) if g["status"] == "deviates"]
    caught = sum(gi in match and _st(pred[match[gi]]) == "deviates" for gi in dev_gold)
    return rows, {"deviation_gold": len(dev_gold), "deviation_caught": caught}


def _fill_quotes(rows: list[dict], spec_doc: str, sub_doc: str) -> None:
    for r in rows:
        p = r.pop("_p")
        r["spec_quote"] = next(iter(_quotes(p, spec_doc)), "")
        r["submittal_quote"] = next(iter(_quotes(p, sub_doc)), "")


def adjudicate(row: dict, call: Callable[[str, str], dict] | None = None) -> str:
    """Blind verdict for one no_gold flag. `call(system, user) -> {"verdict": ...}`; default = Claude."""
    if not row.get("spec_quote") or not row.get("submittal_quote"):
        return "unadjudicated"
    user = (f"REQUIREMENT: {row.get('requirement_text') or row['spec_quote']}\n"
            f"SPEC QUOTE: {row['spec_quote']}\nSUBMITTAL QUOTE: {row['submittal_quote']}")
    if call is None:
        from pydantic import BaseModel
        from speclock import llm

        class Verdict(BaseModel):
            verdict: Literal["deviates", "complies", "unclear"]
            reason: str = ""

        call = lambda s, u: llm.complete_json(s, u, Verdict, model=ADJ_MODEL)[0].model_dump()  # noqa: E731
    v = str(call(ADJ_SYSTEM, user).get("verdict", "unclear")).lower()
    return {"deviates": "adjudicated-true", "complies": "adjudicated-false"}.get(v, "unclear")


def summarise(flags: list[dict], recall: dict, citations_fabricated: int | None = None) -> dict:
    c = {k: sum(f["class"] == k for f in flags) for k in ("true_on_gold", "false_on_gold", "duplicate", "no_gold")}
    adj = {k: sum(f.get("adjudication") == k for f in flags if f["class"] == "no_gold")
           for k in ("adjudicated-true", "adjudicated-false", "unclear", "unadjudicated")}
    n = len(flags)
    t, fo = c["true_on_gold"], c["false_on_gold"]
    den = t + fo + adj["adjudicated-true"] + adj["adjudicated-false"]
    proto = None if adj["unadjudicated"] or not den else round((t + adj["adjudicated-true"]) / den, 4)
    out = {"protocol": VERSION, "flags": n, **c, "adjudication": adj,
           "strict_precision": round(t / n, 4) if n else None,
           "gold_row_precision": round(t / (t + fo), 4) if t + fo else None,
           "protocol_precision": proto,
           "strict_recall": round(recall["deviation_caught"] / recall["deviation_gold"], 4) if recall["deviation_gold"] else None,
           **recall, "citations_fabricated": citations_fabricated}
    out["go"] = bool(out["strict_recall"] is not None and out["strict_recall"] >= GO["strict_recall"]
                     and proto is not None and proto >= GO["protocol_precision"] and not citations_fabricated)
    return out


def score_run(gold: dict, preds: dict[tuple[str, str], list], do_adjudicate: bool = False,
              call: Callable | None = None) -> dict:
    """preds: {(spec_doc, submittal_doc): findings}. Gold pairs with no findings still count for recall."""
    rows = gold.get("complete_gold") or gold["submittal_pairs"]
    pairs: dict[tuple[str, str], list] = {}
    for g in rows:
        pairs.setdefault((g["spec_doc"], g["submittal_doc"]), []).append(g)
    flags, rec = [], {"deviation_gold": 0, "deviation_caught": 0}
    for key, grows in pairs.items():
        fl, r = classify_pair(preds.get(key, []), grows)
        _fill_quotes(fl, *key)
        for f in fl:
            f["spec_doc"], f["submittal_doc"] = key
            if f["class"] == "no_gold":
                f["adjudication"] = adjudicate(f, call) if do_adjudicate else "unadjudicated"
        flags += fl
        for k in rec:
            rec[k] += r[k]
    return {"summary": summarise(flags, rec), "flags": flags}


def from_summary(saved: dict) -> dict:
    """DIAGNOSTIC: rebuild the classes from a saved run_benchmark result (flags off gold rows were not saved)."""
    flags, rec = [], {"deviation_gold": 0, "deviation_caught": 0}
    for it in saved["per_item"]["compliance"]:
        t, on, n = it["deviation_flagged_true"], it["deviation_flagged_on_gold_rows"], it["deviation_predicted"]
        flags += [{"class": "true_on_gold"}] * t + [{"class": "false_on_gold"}] * (on - t)
        # run_benchmark keeps no quotes for flags it could not align; duplicates and no-gold flags look the same
        flags += [{"class": "no_gold", "adjudication": "unadjudicated"}] * (n - on)
        rec["deviation_gold"] += it["deviation_gold"]
        rec["deviation_caught"] += it["deviation_caught"]
    s = summarise(flags, rec)
    s["label"] = "DIAGNOSTIC - not for tuning"
    s["as_scored_precision"] = saved["summary"].get("deviation_precision")
    s["note"] = ("off-gold flags were not saved in this file (no quotes), so none could be adjudicated; "
                 "duplicates of gold rows cannot be told apart from no-gold flags here")
    return {"summary": s, "flags": []}


def _load_dump(gold: dict, d: Path) -> dict:
    rows = gold.get("complete_gold") or gold["submittal_pairs"]
    preds = {}
    for spec_d, sub_d in {(g["spec_doc"], g["submittal_doc"]) for g in rows}:
        f = d / f"heldout-compliance-{sub_d}.json"
        preds[(spec_d, sub_d)] = json.loads(f.read_text()) if f.exists() else []
    return preds


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--gold", type=Path)
    ap.add_argument("--dump", type=Path, help="SPECLOCK_PRED_DUMP folder of the run")
    ap.add_argument("--from-summary", type=Path, help="DIAGNOSTIC: saved run_benchmark JSON")
    ap.add_argument("--adjudicate", action="store_true", help="call the blind adjudicator on no-gold flags")
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    if a.from_summary:
        res = from_summary(json.loads(a.from_summary.read_text()))
    elif a.gold and a.dump:
        gold = json.loads(a.gold.read_text())
        res = score_run(gold, _load_dump(gold, a.dump), a.adjudicate)
    else:
        ap.error("give --from-summary, or --gold and --dump")
    a.out.write_text(json.dumps(res, indent=1))
    print(json.dumps({k: v for k, v in res["summary"].items() if k != "note"}))


if __name__ == "__main__":
    main()
