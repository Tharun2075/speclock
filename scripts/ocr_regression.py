#!/usr/bin/env python3
"""Wave 25A scanned-fixture regression: scan text-layer PDFs (rotated, tilted, noisy), OCR them, and measure
  - gold quote resolution: share of gold submittal quotes the citation verifier finds on the OCR'd page,
  - wrong values: a word with a digit in the OCR text (so a model could quote it) that is not on the original
    page, e.g. "635mm" for "6.35 mm". Words OCR was unsure of are withheld as "[?]" and counted apart,
  - OCR lines on the original: share of OCR lines (fragments between "[?]") the verifier finds on the original,
  - pages flagged low quality.
Writes JSON to --out. Usage: ocr_regression.py --out evidence/W25A-ocr-regression.json [--tmp DIR]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
from make_scanned_fixtures import make  # noqa: E402
from speclock import citations  # noqa: E402
from speclock.parsers.pdf import read_pdf  # noqa: E402

VARIANTS = [  # (name, rotations per page, tilt, noise, blur, dpi)
    ("clean-upright", [0], 0.0, 8, 0.3, 300),
    ("rotated-noisy", [90, 180, 270, 0], 1.5, 18, 0.6, 200),
    ("tilted-noisier", [0, 270], 2.5, 30, 0.8, 200),
]


def run(tmp: Path) -> dict:
    subs = sorted((ROOT / "data/benchmark/seeded/submittals").glob("*/submittal.pdf"))
    out = {"variants": {}, "submittals": [s.parent.name for s in subs]}
    for name, rots, tilt, noise, blur, dpi in VARIANTS:
        v = {"gold_quotes": 0, "gold_resolved": 0, "ocr_lines": 0, "ocr_lines_on_original": 0,
             "digit_words": 0, "digit_words_withheld": 0, "wrong_values": 0, "wrong_value_examples": [], "pages": 0, "low_quality_pages": 0, "confidences": []}
        for i, sub in enumerate(subs):
            doc = sub.parent.name
            scan = tmp / f"{doc}-{name}.pdf"
            make(sub, scan, None, rots, tilt, noise, blur, dpi, seed=100 + i)
            orig = citations.index_pages(read_pdf(sub), doc=doc)
            pages = list(read_pdf(scan))
            idx = citations.index_pages(pages, doc=doc)
            for p in pages:
                v["pages"] += 1
                v["low_quality_pages"] += p.low_quality
                v["confidences"].append(p.ocr_confidence)
                o = orig[(doc, p.page)]
                for ln in p.lines:
                    v["ocr_lines"] += 1
                    frags = [f.strip() for f in ln.text.split("[?]") if f.strip()]
                    v["ocr_lines_on_original"] += all(
                        citations.check_source({"doc": doc, "page": p.page, "quote": f},
                                               citations.PageIndex({(doc, p.page): o})) is None for f in frags)
                    for w in ln.text.split():
                        if w == "[?]":
                            v["digit_words_withheld"] += 1
                        elif re.search(r"\d", w):
                            v["digit_words"] += 1
                            core = w.strip(".,:;'\"()|")
                            if citations._squash(citations.ocr_fold(core)) not in citations._squash(citations.ocr_fold(o)):
                                v["wrong_values"] += 1
                                if len(v["wrong_value_examples"]) < 12:
                                    v["wrong_value_examples"].append({"doc": doc, "page": p.page, "word": w, "line": ln.text})
            gold = json.loads((sub.parent / "gold.json").read_text())["labels"]
            for g in gold:
                q, pg = g.get("submittal_quote"), g.get("submittal_page")
                if not q or not pg:
                    continue
                v["gold_quotes"] += 1
                v["gold_resolved"] += citations.check_source({"doc": doc, "page": pg, "quote": q}, idx) is None
        v["gold_resolve_rate"] = round(v["gold_resolved"] / max(1, v["gold_quotes"]), 4)
        v["ocr_line_precision"] = round(v["ocr_lines_on_original"] / max(1, v["ocr_lines"]), 4)
        out["variants"][name] = v
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--tmp", default="")
    a = ap.parse_args()
    with tempfile.TemporaryDirectory(prefix="speclock-ocr-reg-") as t:
        res = run(Path(a.tmp or t))
    Path(a.out).write_text(json.dumps(res, indent=2))
    for k, v in res["variants"].items():
        print(f"{k}: pages {v['pages']} low {v['low_quality_pages']} gold {v['gold_resolved']}/{v['gold_quotes']} "
              f"lines on original {v['ocr_lines_on_original']}/{v['ocr_lines']} digit words {v['digit_words']} "
              f"withheld {v['digit_words_withheld']} wrong values {v['wrong_values']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
