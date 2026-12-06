#!/usr/bin/env python3
"""W29C logged run: a stock MCP client drives extract_requirements, check_submittal, level_bids on ONE
synthetic data-centre package through the real stdio server. Everything written is measured; no answers
are baked in. Output: evidence/W29C-three-tool-run.json (+ raw replies in evidence/W29C-run-raw/)."""
from __future__ import annotations

import asyncio, json, os, subprocess, sys, time
from datetime import datetime, timezone
from pathlib import Path

import pdfplumber
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "evidence/W29C-run-raw"
SPEC = ROOT / "data/downloads/ufgs-26-33-53.pdf"
SUB = ROOT / "data/benchmark/seeded/submittals/s3353-1/submittal.pdf"
BIDS = sorted((ROOT / "data/synthetic/bids/pkg-b-ups").glob("*.pdf"))


def pages(p: Path) -> int:
    with pdfplumber.open(p) as f:
        return len(f.pages)


async def main() -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    env = {**os.environ, "PYTHONPATH": str(ROOT / "src")}
    params = StdioServerParameters(command=sys.executable, args=["-m", "speclock.mcp_server"], env=env)
    log: dict = {"started_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), "commit": commit,
                 "client": "official mcp python SDK, stdio", "env_flags": {k: env.get(k) for k in
                 ("SPECLOCK_DEDUP", "SPECLOCK_ALIGN_GUARD", "SPECLOCK_ONLY_COMPLIANCE")},
                 "package": {"spec": SPEC.name, "spec_pages": pages(SPEC), "submittal": str(SUB.relative_to(ROOT)),
                             "submittal_pages": pages(SUB), "bids": [p.name for p in BIDS],
                             "bid_pages": sum(pages(p) for p in BIDS)}, "tools": {}}
    t_all = time.time()

    async def call(session, tool, args):
        t0 = time.time()
        res = await session.call_tool(tool, args)
        secs = round(time.time() - t0, 1)
        if res.isError:
            raise RuntimeError(res.content[0].text if res.content else "tool error")
        out = json.loads(res.content[0].text)
        (RAW / f"{tool}.json").write_text(json.dumps(out, indent=1))
        return out, secs

    async with stdio_client(params) as (r, w), ClientSession(r, w) as session:
        init = await session.initialize()
        log["server"] = init.serverInfo.name
        log["tools_listed"] = [t.name for t in (await session.list_tools()).tools]

        out, secs = await call(session, "extract_requirements", {"spec_pdf": str(SPEC)})
        reqs = out["result"]["requirements"]
        part2 = [q for q in reqs if str(q.get("paragraph", "")).startswith("2.")]
        log["tools"]["extract_requirements"] = {"wall_s": secs, "rows": len(reqs), "rows_in_part2": len(part2),
            "confidence": out.get("confidence"), "n_sources": len(out.get("sources") or []),
            "handoffs": len(out["handoffs"]), "usage": out["usage"]}

        out, secs = await call(session, "check_submittal", {"spec_pdf": str(SPEC), "submittal_pdf": str(SUB), "requirements": part2})
        fs = out["result"]["findings"]
        cnt: dict[str, int] = {}
        for f in fs:
            cnt[f["status"]] = cnt.get(f["status"], 0) + 1
        log["tools"]["check_submittal"] = {"wall_s": secs, "rows": len(fs), "status_counts": cnt,
            "confidence": out.get("confidence"), "n_sources": len(out.get("sources") or []),
            "handoffs": len(out["handoffs"]), "usage": out["usage"]}

        out, secs = await call(session, "level_bids", {"bid_pdfs": [str(p) for p in BIDS]})
        res = out["result"]
        log["tools"]["level_bids"] = {"wall_s": secs, "rows": len(res["matrix"]), "issues": len(res["issues"]),
            "recommendation_state": res["recommendation"]["state"],
            "approval_required": res["recommendation"]["approval_required"],
            "handoffs": len(out["handoffs"]), "usage": out["usage"]}

    log["wall_total_s"] = round(time.time() - t_all, 1)
    u = [t["usage"] for t in log["tools"].values()]
    log["totals"] = {k: round(sum(x.get(k) or 0 for x in u), 4) for k in ("calls", "input_tokens", "output_tokens", "usd")}
    log["model"] = {"main": os.environ.get("SPECLOCK_MAIN_MODEL", "claude-sonnet-5-5"),
                    "cheap": os.environ.get("SPECLOCK_CHEAP_MODEL", "claude-haiku-5-5")}
    (ROOT / "evidence/W29C-three-tool-run.json").write_text(json.dumps(log, indent=1))
    print(json.dumps(log["totals"]), log["wall_total_s"])


asyncio.run(main())
