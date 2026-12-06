#!/usr/bin/env python3
"""Wave 25A no-regression check: every page of the given text-layer PDFs must parse byte-identically with
SPECLOCK_OCR on and off (page text, tables, text source, page_block prompt text, citation index).
Each mode runs in its own process. Writes a JSON summary with one sha256 per mode.

  ocr_parity.py --out FILE PDF_OR_DIR...
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def dump(paths: list[str]) -> dict:
    sys.path.insert(0, os.environ.get("SPECLOCK_PARITY_SRC") or str(ROOT / "src"))
    from speclock import citations
    from speclock.extract import page_block
    from speclock.parsers.pdf import read_pdf
    out = {}
    for p in paths:
        pages = list(read_pdf(p))
        doc = Path(p).stem
        rows = [{"page": pg.page, "text": pg.text, "tables": [t.rows for t in pg.tables], "source": pg.text_source,
                 "low_quality": getattr(pg, "low_quality", False)} for pg in pages]
        out[p] = {"pages": rows, "block": page_block(pages, doc)[0],
                  "index": sorted([f"{k[0]}|{k[1]}", v] for k, v in citations.index_pages(pages, doc=doc).items()),
                  "flagged": [pg.page for pg in pages if getattr(pg, "low_quality", False) or pg.text_source == "ocr"]}
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="")
    ap.add_argument("--dump", action="store_true", help=argparse.SUPPRESS)
    ap.add_argument("--baseline-src", default="", help="also compare against this older src/ tree (OCR code absent)")
    ap.add_argument("paths", nargs="+")
    a = ap.parse_args()
    if a.dump:
        print(json.dumps(dump(a.paths), sort_keys=True))
        return 0
    pdfs = sorted(str(f) for x in a.paths for f in ([Path(x)] if x.endswith(".pdf") else Path(x).rglob("*.pdf")))
    res = {}
    for mode in ("0", "1"):
        r = subprocess.run([sys.executable, __file__, "--dump", *pdfs], capture_output=True, text=True,
                           env={**os.environ, "SPECLOCK_OCR": mode}, check=True)
        res[mode] = r.stdout
    if a.baseline_src:
        r = subprocess.run([sys.executable, __file__, "--dump", *pdfs], capture_output=True, text=True, check=True,
                           env={**os.environ, "SPECLOCK_PARITY_SRC": a.baseline_src})
        res["base"] = r.stdout
    a_, b_ = json.loads(res["0"]), json.loads(res["1"])
    differ = [p for p in pdfs if a_[p] != b_[p]]
    flagged = {Path(p).name: b_[p]["flagged"] for p in pdfs if b_[p]["flagged"] or a_[p]["flagged"]}
    summary = {"pdfs": len(pdfs), "pages": sum(len(a_[p]["pages"]) for p in pdfs),
               "sha256_ocr_off": hashlib.sha256(res["0"].encode()).hexdigest(),
               "sha256_ocr_on": hashlib.sha256(res["1"].encode()).hexdigest(),
               **({"sha256_baseline": hashlib.sha256(res["base"].encode()).hexdigest()} if "base" in res else {}),
               "identical": res["0"] == res["1"] and res.get("base", res["0"]) == res["0"], "differing_pdfs": differ, "pages_flagged_or_ocr": flagged}
    print(json.dumps(summary, indent=2))
    if a.out:
        Path(a.out).write_text(json.dumps(summary, indent=2))
    return 0 if summary["identical"] else 1


if __name__ == "__main__":
    sys.exit(main())
