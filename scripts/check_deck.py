#!/usr/bin/env python3
"""T16: deck check. Prints PASS or FAIL with a Fix: line per fault.

PASS = deck/speclock.pdf has 8-10 pages, and page 1 carries the accuracy table: the words
"Evaluation set" and "Set size", and for every evidence run (seeded, evaluation set 1, evaluation set 2, offline)
its compliance accuracy and requirement count, read here straight from evidence/*.json,
independent of deck/build_deck.py. Writes evidence/T16.txt.
usage: check_deck.py [--pdf PATH]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RUNS = ["T6-cloud.json", "T7-cloud.json", "T7b-w11-cloud.json", "T7c-cloud.json", "T6-offline-reduced.json"]
FIX_BUILD = "Fix: run `python3 deck/build_deck.py` (slide 1 table comes from rows() in deck/build_deck.py)"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pdf", default=str(ROOT / "deck" / "speclock.pdf"))
    a = ap.parse_args()
    pdf_path = Path(a.pdf)
    out: list[str] = []
    fails = 0
    if not pdf_path.is_file():
        print(f"FAIL deck missing: {pdf_path}\n{FIX_BUILD}")
        return 1
    import pdfplumber
    with pdfplumber.open(pdf_path) as pdf:
        n = len(pdf.pages)
        page1 = re.sub(r"\s+", " ", pdf.pages[0].extract_text() or "")
    if not 8 <= n <= 10:
        fails += 1
        out.append(f"FAIL deck has {n} pages, need 8-10\n"
                   "Fix: keep exactly 8-10 slide(...) calls in build_html() in deck/build_deck.py, then rebuild")
    for word in ("Evaluation set", "Set size"):
        if word.lower() not in page1.lower():
            fails += 1
            out.append(f"FAIL page 1 lacks \"{word}\"\n{FIX_BUILD}")
    for fname in RUNS:
        f = ROOT / "evidence" / fname
        if not f.is_file():
            fails += 1
            out.append(f"FAIL evidence/{fname} missing\nFix: restore evidence/{fname} from git")
            continue
        d = json.loads(f.read_text())
        comp = f"{100 * d['summary']['compliance_accuracy']:.1f}%"
        req = f"{sum(i['gold'] for i in d['per_item']['extraction'])} req"
        for want in (comp, req):
            if want not in page1:
                fails += 1
                out.append(f"FAIL page 1 lacks \"{want}\" from evidence/{fname}\n{FIX_BUILD}")
    out.append(f"deck {pdf_path.name}: {n} pages; page 1 checked against {len(RUNS)} evidence runs")
    out.append("T16 PASS" if not fails else f"T16 FAIL ({fails} fault(s))")
    report = "\n".join(out)
    print(report)
    (ROOT / "evidence" / "T16.txt").write_text(report + "\n")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
