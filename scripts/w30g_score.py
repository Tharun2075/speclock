#!/usr/bin/env python3
"""Score the W30G baseline: machine findings and manual CSVs vs gold, deviation recall/precision per package.

strict recall   = gold deviations the reviewer marked deviates / gold deviations (unsure counts as a miss)
surfaced recall = gold deviations marked deviates OR unsure (machine only; a human sheet has no unsure rows)
precision       = flagged deviates that sit on a gold-deviates row / flagged deviates
Manual rows carry no quotes, so they are matched to gold by spec page plus parameter words in the gold requirement text.
Writes artifacts/value/baseline/scores.json.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(ROOT / "src"))
import score_protocol as sp  # noqa: E402
from speclock.schemas import Finding  # noqa: E402

B = ROOT / "artifacts/value/baseline"
GOLD = {"r12": ROOT.parents[1] / "w29b/data/r12/gold/gold.json", "d12": ROOT.parents[1] / "w28a/data/dev/gold/gold.json"}
W = lambda s: set(re.findall(r"[a-z0-9]+", s.lower()))


def gold_rows(pkg):
    g = json.loads(GOLD[pkg[:3]].read_text())
    rows = g.get("complete_gold") or g["submittal_pairs"]
    sid = pkg.split("-")[1]
    return [r for r in rows if f"-{sid}-" in r["spec_doc"] + "-" or r["spec_doc"].endswith(f"-{sid}-spec") or r["spec_doc"].endswith(f"-{sid}")]


def machine(pkg, rows):
    d = json.loads((B / "machine" / f"{pkg}.json").read_text())
    fl = [Finding.model_validate(f) for f in d["findings"]]
    key = (rows[0]["spec_doc"], rows[0]["submittal_doc"])
    s = sp.score_run({"complete_gold": rows}, {key: fl})["summary"]
    dev = [r for r in rows if r["status"] == "deviates"]
    surf = 0
    flagged = [f for f in fl if sp._st(f) in ("deviates", "unsure")]
    used = set()
    for r in dev:
        for i, f in enumerate(fl):
            if i not in used and sp._links(r, f) > 0 and sp._st(f) in ("deviates", "unsure"):
                used.add(i); surf += 1; break
    return {"gold_deviations": s["deviation_gold"], "caught_strict": s["deviation_caught"],
            "surfaced": surf, "flags": s["flags"], "flags_on_gold_true": s["true_on_gold"],
            "wall_s": d["wall_s"], "usd": d["usd"]}


def manual(pkg, rows):
    import csv
    p = B / "manual" / f"primary_{pkg}.csv"
    if not p.exists():
        return None
    ms = list(csv.DictReader(p.open()))
    dev = [r for r in rows if r["status"] == "deviates"]
    used, caught = set(), 0
    for r in dev:
        for i, m in enumerate(ms):
            if i in used or m["verdict"].strip().lower() != "deviates":
                continue
            if (not m["spec_page"].strip() or str(m["spec_page"]) == str(r["spec_page"])) and W(m["parameter"]) <= W(r["requirement_text"]):
                used.add(i); caught += 1; break
    flagged = [m for m in ms if m["verdict"].strip().lower() == "deviates"]
    return {"gold_deviations": len(dev), "caught_strict": caught, "flags": len(flagged), "flags_on_gold_true": len(used)}


def main():
    sel = json.loads((B / "selection.json").read_text())
    pk = sel["text"] + sel["scan"]
    out = {}
    for pkg in pk:
        pkg = pkg if pkg.startswith(("r12", "d12")) else pkg
        try:
            rows = gold_rows(pkg)
            if not (B / "machine" / f"{pkg}.json").exists():
                out[pkg] = {"error": "machine run missing"}; continue
            out[pkg] = {"machine": machine(pkg, rows), "manual": manual(pkg, rows), "gold_rows": len(rows)}
        except Exception as e:  # keep scoring the rest
            out[pkg] = {"error": repr(e)[:200]}
    (B / "scores.json").write_text(json.dumps(out, indent=1) + "\n")
    for k, v in out.items():
        print(k, json.dumps(v)[:330])


main()
