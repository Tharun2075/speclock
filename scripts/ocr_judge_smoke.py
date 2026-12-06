#!/usr/bin/env python3
"""Wave 25A judge-style smoke on scanned PDFs, through the MCP server with a stock MCP client (stdio).

Makes two image-only PDFs (a scanned spec excerpt and a scanned submittal, rotated and noisy), calls
extract_requirements and check_submittal, re-verifies every returned citation against a fresh read of the
scanned PDF, and renders 3 cited pages to PNG (quote written beside) so a person can open them.
Needs ANTHROPIC_API_KEY. Usage: ocr_judge_smoke.py OUT_DIR [--max-requirements 10]
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
from make_scanned_fixtures import make  # noqa: E402
from speclock import citations  # noqa: E402
from speclock.parsers.pdf import read_pdf  # noqa: E402

SPEC = ROOT / "data/downloads/ufgs-26-33-53.pdf"
SPEC_PAGES = list(range(15, 21))   # start of PART 2 PRODUCTS
SUB = ROOT / "data/benchmark/seeded/submittals/s3353-1/submittal.pdf"


async def call(session: ClientSession, tool: str, args: dict) -> dict:
    res = await session.call_tool(tool, args)
    if res.isError:
        raise RuntimeError(res.content[0].text if res.content else "tool error")
    return json.loads(res.content[0].text)


async def run(spec: Path, sub: Path, maxr: int) -> tuple[dict, dict]:
    params = StdioServerParameters(command=sys.executable, args=["-m", "speclock.mcp_server"],
                                   env={**os.environ, "PYTHONPATH": str(ROOT / "src")})
    async with stdio_client(params) as (r, w), ClientSession(r, w) as session:
        await session.initialize()
        ext = await call(session, "extract_requirements", {"spec_pdf": str(spec), "max_requirements": maxr})
        reqs = ext["result"]["requirements"]
        chk = await call(session, "check_submittal", {"spec_pdf": str(spec), "submittal_pdf": str(sub),
                                                       "requirements": reqs})
        return ext, chk


def render(pdf: Path, page: int, quote: str, out: Path) -> None:
    import pypdfium2
    from PIL import Image, ImageDraw
    d = pypdfium2.PdfDocument(str(pdf))
    img = d[page - 1].render(scale=1.2).to_pil().convert("RGB")
    d.close()
    canvas = Image.new("RGB", (img.width, img.height + 60), "white")
    canvas.paste(img, (0, 60))
    ImageDraw.Draw(canvas).text((8, 8), f"{pdf.stem} p{page}: {quote[:150]}", fill="#14120F")  # BRAND.lock light.ink
    canvas.save(out)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--max-requirements", type=int, default=10)
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    spec, sub = out / "scanned-spec.pdf", out / "scanned-submittal.pdf"
    make(SPEC, spec, SPEC_PAGES, [0, 90, 0, 180, 0, 270], 1.5, 18, 0.6, 200, seed=11)
    make(SUB, sub, None, [270, 0, 90], 2.0, 22, 0.7, 200, seed=12)
    ext, chk = asyncio.run(run(spec, sub, a.max_requirements))
    (out / "extract_requirements.json").write_text(json.dumps(ext, indent=2))
    (out / "check_submittal.json").write_text(json.dumps(chk, indent=2))
    idx = citations.merge(citations.index_pages(read_pdf(spec), doc=spec.stem),
                          citations.index_pages(read_pdf(sub), doc=sub.stem))
    srcs = [s for r in ext["result"]["requirements"] for s in r["sources"]]
    srcs += [s for f in chk["result"]["findings"] for s in f["sources"]]
    bad = [s for s in srcs if citations.check_source(s, idx) is not None]
    ocr_keys = {(p["doc"], p["page"]) for p in chk.get("ocr_pages", [])}
    sub_srcs = [s for f in chk["result"]["findings"] for s in f["sources"] if s["doc"] == sub.stem]
    picks = (sub_srcs[:2] + [s for s in srcs if s["doc"] == spec.stem][:1])[:3]
    for i, s in enumerate(picks, 1):
        render(spec if s["doc"] == spec.stem else sub, s["page"], s["quote"], out / f"cited-{i}.png")
    counts: dict[str, int] = {}
    for f in chk["result"]["findings"]:
        counts[f["status"]] = counts.get(f["status"], 0) + 1
    summary = {"requirements": len(ext["result"]["requirements"]), "findings": counts,
               "citations_checked": len(srcs), "citations_not_found": len(bad), "not_found": bad,
               "ocr_pages_labelled": len(ocr_keys), "all_cited_pages_labelled_ocr":
                   all((s["doc"], s["page"]) in ocr_keys for s in srcs),
               "usd": round(ext["usage"]["usd"] + chk["usage"]["usd"], 4),
               "rendered": [f"cited-{i}.png" for i in range(1, len(picks) + 1)], "picked": picks}
    (out / "summary.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=2))
    return 0 if not bad and summary["requirements"] else 1


if __name__ == "__main__":
    sys.exit(main())
