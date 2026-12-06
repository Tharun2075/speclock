#!/usr/bin/env python3
"""Paired rescue-only candidate from a saved baseline run (Wave 18A, written before any set 7 access).

  derive_rescue.py derive --set heldout7 --baseline DUMP_DIR --out DUMP_DIR
  derive_rescue.py summary --set heldout7 --dump DUMP_DIR --out OUT.json

derive: unseals the set through heldout_seal.py into a private temp dir (deleted after), loads the baseline's saved
final findings per (spec, submittal) pair and applies exactly the SPECLOCK_RESCUE=1 branch of compliance.check to
them: compliance.rescue_unsure (same function, model, effort and 2/2 agreement), then the same final fail-closed
citation pass. Requirements come from the extraction cache the baseline run filled (no new extraction calls). Only
rows that rescue_unsure moves to deviates can change, so the candidate is the baseline plus one-way rescues.
Known difference from a fresh SPECLOCK_RESCUE=1 run: in the live pipeline rescue runs before the final citation
pass, so a held-back unsure row whose own citation later failed could still be rescued there; here such a row
already reads "a citation could not be verified" and is not a candidate. Their count is printed.
summary: run_benchmark's own compliance scoring and citation validity for a dump (no model calls).
Gold, scorer, prompts and source are never changed by this script.
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
import run_benchmark as rb  # noqa: E402


def _unseal(which: str) -> tuple[str, Path, dict]:
    tmp = tempfile.mkdtemp(prefix="speclock-held-")
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "heldout_seal.py"), "unseal", tmp, "--set", which],
                       capture_output=True, text=True)
    if r.returncode:
        shutil.rmtree(tmp, ignore_errors=True)
        sys.exit(f"unseal refused: {r.stderr.strip()[:200]}")
    h = next(Path(tmp).rglob("gold.json")).parent.parent
    return tmp, h, json.loads((h / "gold" / "gold.json").read_text())


def _pairs(gold: dict) -> dict:
    pairs: dict = {}
    for it in gold["submittal_pairs"]:
        pairs.setdefault((it["spec_doc"], it["submittal_doc"]), []).append(it)
    return pairs


def derive(a) -> None:
    from speclock import citations, compliance, llm, pipeline
    from speclock.parsers.pdf import read_pdf
    from speclock.schemas import Finding, Status
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    ex = rb.cached_extract(rb.tools()[0])
    tmp, h, gold = _unseal(a.which)
    log = {"pairs": [], "cite_fail_unsure_in_baseline": 0}
    try:
        for (spec_d, sub_d) in _pairs(gold):
            spec, sub = h / "docs" / f"{spec_d}.pdf", h / "docs" / f"{sub_d}.pdf"
            base_f = Path(a.baseline) / f"heldout-compliance-{sub_d}.json"
            findings = [Finding.model_validate(x) for x in json.loads(base_f.read_text())]
            reqs = pipeline.product_requirements(ex(str(spec)))
            spec_index = citations.index_pages(list(read_pdf(str(spec))), doc=spec.stem)
            index = citations.merge(spec_index, citations.index_pages(list(read_pdf(str(sub))), doc=sub.stem))
            log["cite_fail_unsure_in_baseline"] += sum(f.status == Status.unsure and f.reason.startswith(
                "a citation could not be verified") for f in findings)
            usage = llm.Usage(model="rescue")
            notes = compliance.rescue_unsure(reqs, findings, sub.stem, index, usage=usage)
            findings = compliance.apply_guards(reqs, findings)
            res = citations.verify(findings, index)
            dropped = {d["id"] for d in res.dropped}
            findings = [f if f.requirement_id not in dropped else
                        compliance.unsure_finding(next(r for r in reqs if r.id == f.requirement_id),
                                                  "a citation could not be verified") for f in findings]
            (out / base_f.name).write_text(json.dumps([f.model_dump(mode="json") for f in findings]))
            log["pairs"].append({"submittal": sub_d, "candidates": len(notes),
                                 "rescued": sum(n == "rescued deviates" for n in notes.values()),
                                 "notes": sorted(notes.values()), "dropped_after_rescue": len(dropped)})
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    log["cost"] = llm.run_totals()
    (out / "derive-log.json").write_text(json.dumps(log, indent=1, default=str))
    print(json.dumps({"pairs": len(log["pairs"]), "candidates": sum(p["candidates"] for p in log["pairs"]),
                      "rescued": sum(p["rescued"] for p in log["pairs"]),
                      "cite_fail_unsure_in_baseline": log["cite_fail_unsure_in_baseline"]}))


def summary(a) -> None:
    tmp, h, gold = _unseal(a.which)
    try:
        res = {"extraction": [], "compliance": [], "bids": []}
        cites = []
        for (spec_d, sub_d), sp in _pairs(gold).items():
            spec, sub = h / "docs" / f"{spec_d}.pdf", h / "docs" / f"{sub_d}.pdf"
            fnd = json.loads((Path(a.dump) / f"heldout-compliance-{sub_d}.json").read_text())
            res["compliance"].append(rb.score_compliance(fnd, [{"status": s["status"], "submittal_quote": s.get("submittal_quote", ""),
                                                                "requirement_text": s.get("spec_quote", "")} for s in sp]))
            cites.append((fnd, rb._index(spec, sub)))
        s = rb.summarise(res, cites)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    Path(a.out).write_text(json.dumps({"set": a.which, "mode": "cloud", "source": "derive_rescue.py summary",
                                       "summary": s, "per_item": res}, indent=1) + "\n")
    print(json.dumps({k: s[k] for k in ("deviation_caught", "deviation_gold", "deviation_flagged", "wrong_but_confident")}))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("cmd", choices=["derive", "summary"])
    ap.add_argument("--set", dest="which", default="heldout7")
    ap.add_argument("--baseline")
    ap.add_argument("--dump")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    derive(a) if a.cmd == "derive" else summary(a)


if __name__ == "__main__":
    main()
