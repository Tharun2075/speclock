#!/usr/bin/env python3
"""T11: cost and time per run, built only from measured usage records in evidence/.

Reads evidence/demo-run.json, evidence/walkthrough-2a.json and evidence/T6-*.json / T7-*.json
(each written by a real run with token counts from the API usage fields) and writes
evidence/T11-cost-table.md. A run without measured usage is listed as "no model run", never estimated.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EV = ROOT / "evidence"


def rows():
    d = EV / "demo-run.json"
    if d.exists():
        j = json.loads(d.read_text())
        c = j.get("cost", {})
        yield ("demo: one package (extract + check + level)", j.get("model_run"), c.get("calls"),
               (c.get("input_tokens") or 0) + (c.get("output_tokens") or 0), c.get("usd"), j.get("seconds"))
        for name, s in (j.get("stages") or {}).items():
            yield (f"  stage {name}", j.get("model_run"), None, None, s.get("usd"), s.get("seconds"))
    w = EV / "walkthrough-2a.json"
    if w.exists():
        j = json.loads(w.read_text())
        us = [(j.get("check_report") or {}).get("usage"),
              ((j.get("extraction_live") or {}).get("report") or {}).get("usage")]
        us = [u for u in us if isinstance(u, dict)]
        if us:
            yield ("walkthrough s2623-1 (extract 1 section + check 10 requirements)", True, len(us),
                   sum(u.get("input_tokens", 0) + u.get("output_tokens", 0) for u in us),
                   round(sum(u.get("usd", 0) for u in us), 4), j.get("seconds"))
    for f in sorted(EV.glob("T[67]-*.json")):
        if f.name.endswith("pass.json"):
            continue
        j = json.loads(f.read_text())
        c = j.get("cost") or {}
        yield (f"{f.stem}: benchmark {j.get('set')}", j.get("mode") == "cloud", None, c.get("tokens"), c.get("usd"), c.get("seconds"))


def main() -> int:
    f = lambda x: "-" if x is None else x
    out = ["| Run | Model run | Calls | Tokens | Cost (USD) | Seconds |", "|---|---|---|---|---|---|"]
    for name, live, calls, tok, usd, sec in rows():
        usd_s = "-" if usd is None else f"{usd:.4f}"
        out.append(f"| {name} | {'yes' if live else 'no model run'} | {f(calls)} | {f(tok)} | {usd_s} | {f(sec)} |")
    tl = EV / "tuning-log.md"
    if tl.exists():
        out.append(f"\nEvery tuning round with its measured cost: {tl.relative_to(ROOT)}")
    (EV / "T11-cost-table.md").write_text("\n".join(out) + "\n")
    print("\n".join(out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
