#!/usr/bin/env python3
"""T4: connect to the SpecLock MCP server with a stock MCP client over stdio and call all three tools.

Checks per call: output validates against the schemas, confidence in [0,1], sources non-empty.
Model-backed tools run only when ANTHROPIC_API_KEY is set; without a key they are listed and
their reply is checked to be a clean tool error (never a made-up result). level_bids always runs.
"""
from __future__ import annotations

import asyncio
import json
import os
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from speclock.schemas import AwardRecommendation, Finding, Requirement, Source  # noqa: E402

BIDS = sorted((ROOT / "data/synthetic/bids/pkg-a-switchgear").glob("*.pdf"))
SPEC = ROOT / "data/downloads/ufgs-26-23-00.pdf"
SUB = ROOT / "data/benchmark/seeded/submittals/s2623-1/submittal.pdf"
LIMIT = 6   # requirements per smoke run, keeps the cost to cents

problems: list[str] = []


def check(name: str, ok: bool, why: str = "") -> None:
    print(("PASS " if ok else "FAIL ") + name + (f": {why}" if why and not ok else ""))
    if not ok:
        problems.append(name)


def envelope(name: str, out: dict) -> None:
    check(f"{name}: confidence in [0,1]", isinstance(out.get("confidence"), (int, float)) and 0 <= out["confidence"] <= 1)
    check(f"{name}: sources non-empty", bool(out.get("sources")))
    for s in out.get("sources", []):
        Source.model_validate(s)
    check(f"{name}: usage present", "usage" in out)


async def call(session: ClientSession, tool: str, args: dict) -> dict:
    res = await session.call_tool(tool, args)
    if res.isError:
        raise RuntimeError(res.content[0].text if res.content else "tool error")
    return json.loads(res.content[0].text)


async def main() -> None:
    params = StdioServerParameters(command=sys.executable, args=["-m", "speclock.mcp_server"],
                                   env={**os.environ, "PYTHONPATH": str(ROOT / "src")})
    async with stdio_client(params) as (r, w), ClientSession(r, w) as session:
        await session.initialize()
        names = {t.name for t in (await session.list_tools()).tools}
        check("lists the 3 tools", names == {"extract_requirements", "check_submittal", "level_bids"}, str(names))

        out = await call(session, "level_bids", {"bid_pdfs": [str(p) for p in BIDS]})
        envelope("level_bids", out)
        rec = AwardRecommendation.model_validate(out["result"]["recommendation"])
        check("level_bids: approval_required", rec.approval_required is True)

        if os.environ.get("ANTHROPIC_API_KEY"):
            out = await call(session, "extract_requirements",
                             {"spec_pdf": str(SPEC), "max_requirements": LIMIT})
            envelope("extract_requirements", out)
            reqs = [Requirement.model_validate(x) for x in out["result"]["requirements"]]
            check("extract_requirements: schema-valid items", len(reqs) > 0)
            out = await call(session, "check_submittal",
                             {"spec_pdf": str(SPEC), "submittal_pdf": str(SUB),
                              "requirements": out["result"]["requirements"]})
            envelope("check_submittal", out)
            for f in out["result"]["findings"]:
                Finding.model_validate(f)
        else:
            print("NOTE no ANTHROPIC_API_KEY: extract_requirements and check_submittal not exercised")
            try:
                await call(session, "check_submittal", {"spec_pdf": str(SPEC), "submittal_pdf": "/nonexistent.pdf"})
                check("check_submittal: bad input is an error", False)
            except RuntimeError:
                check("check_submittal: bad input is an error", True)


asyncio.run(main())
print("T4 " + ("PASS" if not problems else "FAIL " + "; ".join(problems)))
sys.exit(1 if problems else 0)
