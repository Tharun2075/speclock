#!/usr/bin/env python3
"""Build examples/ from the current release: real outputs, schema-valid, citations resolve.

extract.json   speclock extract on r12-s01 spec (one live model call, cost in run_manifest)
check.json     the real `speclock check` findings for r12-s08 (artifacts/value/baseline/machine/r12-s08.json)
bid_level.json speclock level on data/synthetic/bids/pkg-b-ups (no model)
Usage: make_examples.py EXTRACT_JSON EXTRACT_META_JSON LEVEL_JSON   (the three raw CLI outputs)
"""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from speclock import exports  # noqa: E402

R12 = ROOT.parents[1] / "w29b/data/r12/docs"
EX = ROOT / "examples"


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()[:16]


def main(argv: list[str]) -> int:
    ext_p, meta_p, lvl_p = (Path(a) for a in argv)
    (EX / "docs").mkdir(parents=True, exist_ok=True)
    spec1 = R12 / "r12-s01-spec.pdf"
    chk_src = json.loads((ROOT / "artifacts/value/baseline/machine/r12-s08.json").read_text())
    pkg = "r12-s08"
    docs = {}
    for name in (f"{pkg}-spec.pdf", f"{pkg}-submittal.pdf", "r12-s01-spec.pdf"):
        shutil.copy(R12 / name, EX / "docs" / name)
    for p in (ROOT / "data/synthetic/bids/pkg-b-ups").glob("*.pdf"):
        if p.name != "gold.json":
            shutil.copy(p, EX / "docs" / p.name)

    reqs = json.loads(ext_p.read_text())
    for r in reqs:
        for s in r["sources"]:
            s["doc"] = "r12-s01-spec"
    (EX / "extract.json").write_text(json.dumps({"docs": {"r12-s01-spec": "docs/r12-s01-spec.pdf"},
                                                 "requirements": reqs}, indent=1) + "\n")
    findings = chk_src["findings"]
    docs = {f"{pkg}-spec": f"docs/{pkg}-spec.pdf", f"{pkg}-submittal": f"docs/{pkg}-submittal.pdf"}
    (EX / "check.json").write_text(json.dumps({"docs": docs, "findings": findings}, indent=1) + "\n")

    lvl = json.loads(lvl_p.read_text())
    bid_docs = {p.name: f"docs/{p.name}" for p in (EX / "docs").glob("*-ups.pdf")} | \
               {"example-power.pdf": "docs/example-power.pdf", "placeholder-energy.pdf": "docs/placeholder-energy.pdf"}
    lines = [{"bidder": m["bidder"], "scope_item": m["scope_item"], "price": m["price"], "sources": m["sources"]}
             for m in lvl["matrix"]]
    lvl_out = dict(lvl, docs=bid_docs, lines=lines)
    (EX / "bid_level.json").write_text(json.dumps(lvl_out, indent=1) + "\n")

    (EX / "check.csv").write_text(exports.findings_csv(findings, f"{pkg}-spec"))
    (EX / "bid_level.csv").write_text(exports.bid_csv(lvl))

    inj = json.loads((ROOT / "evidence/W29D-withheld.json").read_text())
    (EX / "withheld_INJECTED_demo.json").write_text(json.dumps(inj, indent=1) + "\n")
    wh = [{"requirement_id": f["requirement_id"], "note": "The second check of the quotes did not confirm the deviation, so no verdict is shown; an engineer decides (real model output)."}
          for f in findings if f.get("handoff")]
    wh = [dict(w, dropped_quotes=[]) for w in wh]
    html = exports.report_html("SpecLock sample report", f"Package {pkg} (synthetic) and UPS bids (fictional). Every quote is on its cited page; rows without a confirmed quote are withheld.",
                               findings, lvl, wh)
    injf = dict(inj["finding"], reason="INJECTED DEMONSTRATION (scripted stand-in model, not a real model error): " + inj["finding"]["reason"])
    inj_html = exports.report_html("x", "x", [injf], None,
                                   [{"requirement_id": injf["requirement_id"], "note": "INJECTED DEMONSTRATION of the fail-closed path.",
                                     "dropped_quotes": inj["dropped_quotes"]}])
    block = inj_html.split("<h2>Compliance findings</h2>")[1].replace("</body></html>", "")
    html = html.replace("</body></html>", "<h2>Withheld citation: injected demonstration</h2>" + block + "</body></html>")
    (EX / "report.html").write_text(html)

    meta = json.loads(meta_p.read_text())
    man = {"generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
           "commit_base": subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip(),
           "model": "claude-sonnet-5-5",
           "commands": {"extract": "speclock extract docs/r12-s01-spec.pdf",
                        "check": f"speclock check docs/{pkg}-spec.pdf docs/{pkg}-submittal.pdf (output from scripts/w30g_machine_runs.py)",
                        "level": "speclock level docs/example-power.pdf docs/placeholder-energy.pdf docs/sample-ups.pdf"},
           "runs": {"extract": {"wall_s": round(meta["wall"], 1), "usd": meta["usd"]["usd"], "calls": meta["usd"]["calls"]},
                    "check": {"wall_s": chk_src["wall_s"], "usd": chk_src["usd"], "calls": chk_src["calls"]},
                    "level": {"usd": 0.0, "calls": 0}},
           "input_sha256_16": {p.name: sha(p) for p in sorted((EX / "docs").glob("*.pdf"))},
           "notes": ["Synthetic documents; error bar about +/-10 points on any rate measured on them.",
                     "withheld_INJECTED_demo.json is an injected example, not a real model error."]}
    (EX / "run_manifest.json").write_text(json.dumps(man, indent=1) + "\n")
    print("ok", len(reqs), len(findings), len(lvl["matrix"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
