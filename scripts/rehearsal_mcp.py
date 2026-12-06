#!/usr/bin/env python3
"""W27A judge-like MCP rehearsal on fresh pairs. Run with the CLONE's venv python:
  rehearse_mcp.py CLONE FIXTURES OUT
Connects a stock MCP client over stdio exactly as the README config does (CLONE/.venv/bin/python -m
speclock.mcp_server, PYTHONPATH=CLONE/src), calls extract_requirements + check_submittal per pair, re-verifies
every citation against a fresh read of the PDF, checks OCR / NO TEXT labels, classifies every 'missing'
(all gold items are present in the submittals), renders one cited page per pair, writes OUT/summary.json.
"""
from __future__ import annotations

import asyncio
import json
import os
import re
import sys
import time
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

CLONE, FIX, OUT = (Path(p).resolve() for p in sys.argv[1:4])
sys.path.insert(0, str(CLONE / "src"))
from speclock import citations  # noqa: E402
from speclock.parsers.pdf import read_pdf  # noqa: E402

PAIRS = ["native", "scanned", "photo"]
MAXR = 12


async def call(s: ClientSession, tool: str, args: dict) -> tuple[dict | None, str | None, float]:
    t = time.monotonic()
    try:
        r = await s.call_tool(tool, args)
        if r.isError:
            return None, (r.content[0].text if r.content else "tool error"), time.monotonic() - t
        return json.loads(r.content[0].text), None, time.monotonic() - t
    except Exception as e:  # noqa: BLE001
        return None, f"{type(e).__name__}: {e}", time.monotonic() - t


async def drive() -> dict:
    params = StdioServerParameters(command=str(CLONE / ".venv/bin/python"), args=["-m", "speclock.mcp_server"],
                                   env={**os.environ, "PYTHONPATH": str(CLONE / "src")})
    res = {}
    async with stdio_client(params) as (r, w), ClientSession(r, w) as s:
        await s.initialize()
        res["tools"] = [t.name for t in (await s.list_tools()).tools]
        for p in PAIRS:
            spec, sub = FIX / f"{p}-spec.pdf", FIX / f"{p}-submittal.pdf"
            ext, e1, t1 = await call(s, "extract_requirements", {"spec_pdf": str(spec), "max_requirements": MAXR})
            chk, e2, t2 = (None, "skipped (extract failed)", 0.0)
            if ext:
                chk, e2, t2 = await call(s, "check_submittal", {"spec_pdf": str(spec), "submittal_pdf": str(sub),
                                                                "requirements": ext["result"]["requirements"]})
            res[p] = {"ext": ext, "chk": chk, "errors": [e for e in (e1, e2) if e], "t_extract": t1, "t_check": t2}
    return res


def key_of(text: str, gold: dict) -> str | None:
    """Match a requirement to a gold item by its most specific token overlap."""
    words = set(re.findall(r"[a-z0-9]+", text.lower()))
    best, score = None, 0
    for k, g in gold.items():
        gw = set(re.findall(r"[a-z0-9]+", g["spec"].lower()))
        sc = len(words & gw) / max(1, len(gw))
        if sc > score:
            best, score = k, sc
    return best if score >= 0.5 else None


def render(pdf: Path, page: int, quote: str, label: str, out: Path) -> None:
    import pypdfium2
    from PIL import Image, ImageDraw
    d = pypdfium2.PdfDocument(str(pdf))
    img = d[page - 1].render(scale=1.0).to_pil().convert("RGB")
    d.close()
    c = Image.new("RGB", (max(img.width, 900), img.height + 50), "#F7F5EF")  # BRAND.lock light bg
    c.paste(img, (0, 50))
    ImageDraw.Draw(c).text((6, 6), f"{pdf.name} p{page} [{label}]\n{quote[:140]}", fill="#14120F")  # BRAND.lock ink
    c.save(out)


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    t0 = time.monotonic()
    raw = asyncio.run(drive())
    wall = round(time.monotonic() - t0, 1)
    gold = json.loads((FIX / "gold.json").read_text())
    summary = {"tools": raw["tools"], "wall_s": wall, "pairs": {}}
    usd = 0.0
    for p in PAIRS:
        r = raw[p]
        (OUT / f"{p}-extract.json").write_text(json.dumps(r["ext"], indent=2))
        (OUT / f"{p}-check.json").write_text(json.dumps(r["chk"], indent=2))
        spec, sub = FIX / f"{p}-spec.pdf", FIX / f"{p}-submittal.pdf"
        sp, su = list(read_pdf(spec)), list(read_pdf(sub))
        idx = citations.merge(citations.index_pages(sp, doc=spec.stem), citations.index_pages(su, doc=sub.stem))
        reqs = (r["ext"] or {}).get("result", {}).get("requirements", [])
        finds = (r["chk"] or {}).get("result", {}).get("findings", [])
        srcs = [s for x in reqs for s in x["sources"]] + [s for f in finds for s in f["sources"]]
        bad = [{"src": s, "why": citations.check_source(s, idx)} for s in srcs if citations.check_source(s, idx)]
        labels = {(x["doc"], x["page"]): x for o in (r["ext"], r["chk"]) if o for x in o.get("ocr_pages", [])}
        image_pages = [(d.stem, pg.page) for d, pages in ((spec, sp), (sub, su)) for pg in pages
                       if pg.text_source == "ocr" or getattr(pg, "low_quality", False)]
        unlabelled = [k for k in image_pages if k not in labels]
        rmap = {x["id"]: x for x in reqs}
        sub_text = " ".join(pg.text for pg in su).lower()
        sub_low = [pg.page for pg in su if getattr(pg, "low_quality", False)]
        rows, counts = [], {}
        for f in finds:
            counts[f["status"]] = counts.get(f["status"], 0) + 1
            req = rmap.get(f.get("requirement_id"), {})
            k = key_of(req.get("text", ""), gold[p])
            row = {"req": f.get("requirement_id"), "gold_key": k, "status": f["status"],
                   "expected": gold[p][k]["expected"] if k else None,
                   "hand_off": bool(f.get("handoff")), "reason": (f.get("reason") or "")[:160]}
            if f["status"] == "missing":
                vals = re.findall(r"[a-z0-9]+", gold[p][k]["submittal"].lower()) if k else []
                text_has = bool(vals) and all(v in sub_text for v in vals if len(v) > 1)
                row["missing_cause"] = ("not a gold item" if not k else
                                        "unusable text" if (sub_low or not text_has) else "model miss (text was readable)")
            rows.append(row)
        u = sum(o["usage"]["usd"] for o in (r["ext"], r["chk"]) if o)
        usd += u
        exp_dev = {k for k, g in gold[p].items() if g["expected"] == "deviates"}
        got_dev = {x["gold_key"] for x in rows if x["status"] == "deviates" and x["gold_key"]}
        summary["pairs"][p] = {
            "errors": r["errors"], "t_extract_s": round(r["t_extract"], 1), "t_check_s": round(r["t_check"], 1),
            "requirements": len(reqs), "findings": counts, "citations_checked": len(srcs),
            "citation_failures": len(bad), "bad": bad[:5],
            "image_pages": len(image_pages), "labels": sorted({x["label"] for x in labels.values()}),
            "label_rows": list(labels.values()), "unlabelled_image_pages": unlabelled,
            "submittal_low_quality_pages": sub_low,
            "missing_from_unusable_text": sum(1 for x in rows if x.get("missing_cause") == "unusable text"),
            "missing_model_miss": sum(1 for x in rows if x.get("missing_cause", "").startswith("model miss")),
            "gold_deviations": sorted(exp_dev), "deviations_flagged": sorted(got_dev & exp_dev),
            "false_flags": sorted(got_dev - exp_dev),
            "wrong_complies": sorted(x["gold_key"] for x in rows if x["status"] == "complies" and x["expected"] == "deviates"),
            "usd": round(u, 4), "rows": rows}
        # one cited page per pair, submittal side first (OCR page when there is one)
        sub_src = [s for f in finds for s in f["sources"] if s["doc"] == sub.stem]
        pick = (sub_src or [s for s in srcs if s["doc"] == spec.stem] or [None])[0]
        if pick:
            lab = labels.get((pick["doc"], pick["page"]), {}).get("label", "TEXT")
            render(sub if pick["doc"] == sub.stem else spec, pick["page"], pick["quote"], lab, OUT / f"cited-{p}.png")
            summary["pairs"][p]["rendered"] = {"file": f"cited-{p}.png", **pick, "label": lab}
    summary["usd"] = round(usd, 4)
    tot = summary["pairs"].values()
    summary["gate"] = {
        "crashes": sum(len(x["errors"]) for x in tot),
        "citation_failures": sum(x["citation_failures"] for x in tot),
        "missing_from_unusable_text": sum(x["missing_from_unusable_text"] for x in tot),
        "unlabelled_image_pages": sum(len(x["unlabelled_image_pages"]) for x in tot),
        "native_has_no_ocr_labels": not summary["pairs"]["native"]["label_rows"],
        "rendered": sum(1 for x in tot if "rendered" in x)}
    g = summary["gate"]
    g["pass"] = (g["crashes"] == 0 and g["citation_failures"] == 0 and g["missing_from_unusable_text"] == 0
                 and g["unlabelled_image_pages"] == 0 and g["native_has_no_ocr_labels"] and g["rendered"] == 3
                 and all(x["requirements"] for x in tot))
    (OUT / "summary.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps({"gate": g, "wall_s": wall, "usd": summary["usd"],
                      "pairs": {k: {kk: v[kk] for kk in ("requirements", "findings", "citation_failures", "labels",
                                                         "submittal_low_quality_pages", "deviations_flagged",
                                                         "gold_deviations", "false_flags", "wrong_complies",
                                                         "t_extract_s", "t_check_s", "usd")}
                                for k, v in summary["pairs"].items()}}, indent=1))
    return 0 if g["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
