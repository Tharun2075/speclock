#!/usr/bin/env python3
"""Film footage: a stock MCP client (official `mcp` python SDK) drives the SpecLock server over stdio
on the example documents in examples/docs (w32 film: r12-s08 spec and submittal, three UPS bids).

Prints a short session transcript (shown in the film) and saves every raw tool reply to video/run/.
The client never imports speclock: it only speaks MCP.
"""
from __future__ import annotations

import asyncio
import json
import os
import sys
import time
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "video/run"
# Paths arrive at run time: film_client.py SPEC.pdf SUBMITTAL.pdf BID1.pdf BID2.pdf [BID3.pdf]
if len(sys.argv) < 5:
    sys.exit("usage: film_client.py SPEC.pdf SUBMITTAL.pdf BID.pdf BID.pdf [BID.pdf]")
SPEC, SUB, BIDS = (Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), [Path(x).resolve() for x in sys.argv[3:]])
T_START = time.time()


USAGE: list[dict] = []


def say(line: str = "") -> None:
    print(line, flush=True)


async def call(session: ClientSession, tool: str, args: dict) -> tuple[dict, float]:
    shown = {k: (Path(v).name if isinstance(v, str) else
                 [Path(x).name for x in v] if isinstance(v, list) and v and isinstance(v[0], str) else
                 f"<{len(v)} items>" if isinstance(v, list) else v) for k, v in args.items()}
    say(f">>> call_tool {tool} {json.dumps(shown)}")
    t0 = time.time()
    res = await session.call_tool(tool, args)
    secs = time.time() - t0
    if res.isError:
        raise RuntimeError(res.content[0].text if res.content else "tool error")
    out = json.loads(res.content[0].text)
    (OUT / f"{tool}.json").write_text(json.dumps(out, indent=1))
    return out, secs


async def main() -> None:
    OUT.mkdir(exist_ok=True)
    params = StdioServerParameters(command=sys.executable, args=["-m", "speclock.mcp_server"],
                                   env={**os.environ, "PYTHONPATH": str(ROOT / "src")})
    async with stdio_client(params) as (r, w), ClientSession(r, w) as session:
        init = await session.initialize()
        say(f"connected over stdio: {init.serverInfo.name}")
        say(f"spec {SPEC.name} | submittal {SUB.name} | {len(BIDS)} bids (paths given at run time)")
        say(">>> list_tools")
        for t in (await session.list_tools()).tools:
            say(f"  {t.name}: {(t.description or '').strip().splitlines()[0]}")

        out, secs = await call(session, "extract_requirements", {"spec_pdf": str(SPEC)})
        reqs = out["result"]["requirements"]
        say(f"  {len(reqs)} requirements, each with page + quote  ({secs:.1f} s, {out['usage'].get('calls')} calls)")
        USAGE.append(out["usage"])

        out, secs = await call(session, "check_submittal",
                               {"spec_pdf": str(SPEC), "submittal_pdf": str(SUB), "requirements": reqs})
        fs = out["result"]["findings"]
        counts: dict[str, int] = {}
        for f in fs:
            counts[f["status"]] = counts.get(f["status"], 0) + 1
        say(f"  {len(fs)} findings {json.dumps(counts)}; handoffs to a person: {len(out['handoffs'])}"
            f"  ({secs:.1f} s)")
        USAGE.append(out["usage"])
        for f in fs:
            if f["status"] == "deviates":
                say(f"  DEVIATES {f['requirement_id']} conf {f['confidence']}: {f['reason'][:90]}")
        for f in fs:
            if f["status"] == "unsure":
                say(f"  UNSURE {f['requirement_id']} conf {f['confidence']} -> {f['handoff']['to']}")

        out, secs = await call(session, "level_bids", {"bid_pdfs": [str(p) for p in BIDS]})
        USAGE.append(out["usage"])
        res = out["result"]
        for t in res["totals"]:
            say(f"  {t['bidder']}: stated {t['stated_total']:,.0f} leveled {t['leveled_total']:,.0f}"
                f" lead {t['lead_weeks']} wk")
        rec = res["recommendation"]
        say(f"  {len(res['issues'])} issues; recommendation: {rec['recommended_bidder']}"
            f"  state={rec['state']} approval_required={rec['approval_required']}  ({secs:.1f} s)")
        (OUT / "usage.jsonl").write_text("".join(json.dumps(u) + "\n" for u in USAGE))
        chk = json.loads((OUT / "check_submittal.json").read_text())["result"]
        hi = max((f for f in chk["findings"] if f["status"] == "deviates"), key=lambda f: f["confidence"])
        uns1 = next(f for f in chk["findings"] if f["status"] == "unsure")
        spec_src, sub_src = hi["sources"][0], hi["sources"][1]
        final = {"finding": {"requirement_id": hi["requirement_id"], "status": hi["status"], "confidence": hi["confidence"],
                             "reason": hi["reason"], "spec": spec_src, "submittal": sub_src, "handoff": hi["handoff"]},
                 "unsure_example": {"requirement_id": uns1["requirement_id"], "status": "unsure", "confidence": uns1["confidence"],
                                    "handoff": uns1["handoff"]},
                 "recommendation": {"state": rec["state"], "recommended_bidder": rec["recommended_bidder"],
                                    "approval_required": rec["approval_required"], "approver_role": rec["approver_role"]}}
        say(f"  KEY  {spec_src['doc']} p{spec_src['page']}: \"{spec_src['quote']}\"")
        say(f"  KEY  {sub_src['doc']} p{sub_src['page']}: \"{sub_src['quote']}\"  confidence {hi['confidence']}")
        say(f"  KEY  unsure {uns1['requirement_id']} confidence {uns1['confidence']} -> hand-off to {uns1['handoff']['to']}")
        (OUT / "final.json").write_text(json.dumps(final, indent=1))
        say("wrote final.json")
        wall = time.time() - T_START
        log = [json.loads(l) for l in Path(os.environ["SPECLOCK_USAGE_LOG"]).read_text().splitlines() if l.strip()]
        models = sorted({r["model"] for r in log})
        tot = {"calls": len(log), "input_tokens": sum(r["in"] for r in log), "output_tokens": sum(r["out"] for r in log),
               "usd": round(sum(r["usd"] for r in log), 4)}
        per_model = {m: {"calls": sum(r["model"] == m for r in log), "usd": round(sum(r["usd"] for r in log if r["model"] == m), 4)} for m in models}
        (OUT / "runlog.json").write_text(json.dumps({"models": models, "per_model": per_model, **tot, "wall_seconds": round(wall, 1)}, indent=1))
        say(f"done. {tot['calls']} model calls, {tot['input_tokens']:,} in / {tot['output_tokens']:,} out tokens, ${tot['usd']:.2f}, {wall:.0f} s, models: {', '.join(models)}")


asyncio.run(main())
