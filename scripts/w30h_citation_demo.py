#!/usr/bin/env python3
"""W30H: REAL-model withheld-citation demo. Production model + current verifier on the predeclared
data/w30h fixtures (committed before the first call). Keeps the raw model replies. A row counts as
"withheld" only when audit.dropped_quotes > 0 and the row ended unsure. Nothing is edited after seeing results.
Needs SPECLOCK_WORKSPACE_ID, SPECLOCK_ONLY_COMPLIANCE, ANTHROPIC_API_KEY in the environment (never logged).
Output: artifacts/trust/citation_demo/{raw_log.jsonl,final.json,hashes.json}
"""
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src")]
from speclock import compliance, config, llm  # noqa: E402
from speclock.parsers.pdf import read_pdf  # noqa: E402
from speclock.schemas import Requirement, Source  # noqa: E402

D, OUT = ROOT / "data" / "w30h", ROOT / "artifacts" / "trust" / "citation_demo"
OUT.mkdir(parents=True, exist_ok=True)
RAW = OUT / "raw_log.jsonl"
RAW.write_text("")
_orig, CASE = llm._claude, {"name": None}


def logged(*a, **kw):
    text, tin, tout = _orig(*a, **kw)
    with open(RAW, "a") as f:  # only prompts, reply and tokens; never env or client objects
        f.write(json.dumps({"case": CASE["name"], "model": a[2] if len(a) > 2 else kw.get("model"), "system": a[0], "user": a[1],
                            "raw_reply": text, "in": tin, "out": tout}) + "\n")
    return text, tin, tout


llm._claude = logged
sha = lambda b: hashlib.sha256(b).hexdigest()
fx = json.loads((D / "fixtures.json").read_text())
fixture_hash = sha(b"".join(sha(p.read_bytes()).encode() for p in sorted(D.rglob("*")) if p.is_file()))
cfg = {"model": config.MAIN_MODEL, "effort": config.EFFORT, "verify": compliance.VERIFY, "offline": config.offline()}
commit = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, cwd=ROOT).stdout.strip()
rows = []
for name, c in fx.items():
    CASE["name"] = name
    r = c["requirement"]
    req = Requirement(id=r["id"], section=r["section"], paragraph=r["paragraph"], text=r["text"],
                      sources=[Source(doc="spec", page=1, quote=r["quote"])])
    findings, report = compliance.check([req], list(read_pdf(D / name / "submittal.pdf")), "submittal")
    f, a = findings[0], report["audit"][0]
    withheld = bool(a.get("dropped_quotes")) and f.status.value == "unsure"
    rows.append({"case": name, "kind": c["kind"], "final_status": f.status.value, "confidence": f.confidence,
                 "model_decided": a.get("decided"), "dropped_quotes": a.get("dropped_quotes"), "withheld_by_citation_check": withheld,
                 "reason": f.reason, "sources": [s.model_dump() for s in f.sources], "handoff": f.handoff.model_dump() if f.handoff else None,
                 "acceptable": c["acceptable_final_statuses"], "audit": a})
tot = llm.run_totals()
final = {"model": config.MAIN_MODEL, "commit_at_run": commit, "fixture_hash": fixture_hash, "config_hash": sha(json.dumps(cfg, sort_keys=True).encode()),
         "config": cfg, "unsupported_candidate_withheld": sum(r["withheld_by_citation_check"] for r in rows), "cases": rows,
         "usage": tot, "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
(OUT / "final.json").write_text(json.dumps(final, indent=1, default=str))
print({r["case"]: (r["final_status"], r["withheld_by_citation_check"]) for r in rows}, round(tot["usd"], 4))
