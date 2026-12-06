#!/usr/bin/env python3
"""Parser kill test: hand counts vs extraction on held-out documents.

Reads data/benchmark/parser_kill/handcount.json, runs src/speclock/parsers on each page,
and writes evidence/parser-kill.json with verdict KEEP or SWAP.
SWAP (to Docling) if item recall < 0.80 on any document or any page span is missing.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from speclock.parsers import numbered_paragraphs, read_pdf  # noqa: E402

DL = ROOT / "data" / "downloads"
THRESHOLD = 0.80
_DASH = str.maketrans({"–": "-", "—": "-", "−": "-"})
_NUMLIKE = re.compile(r"^[-\d.,]+$")


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", s.translate(_DASH)).strip().lower()


def spec_found(page, item: str):
    want = norm(item)
    for l in page.lines:
        if norm(l.text.lstrip("[]")).startswith(want[:40]):
            return l
    return None


def row_match(cells: list[str], gold: list[str]) -> bool:
    """Gold tokens must appear in order; a number/dash must equal a whole token of a cell
    (cells may hold lists or qualifiers: '2,000, 2,200', 'up to 7,010'); text is a substring."""
    cells = [norm(c) for c in cells if c and c.strip()]
    i = 0
    for tok in (norm(t) for t in gold):
        while i < len(cells):
            c = cells[i]; i += 1
            if (tok in re.split(r"(?:,\s+|\s+)", c)) if _NUMLIKE.match(tok) else (tok in c):
                break
        else:
            return False
    return True


def table_found(page, rows: list[list[str]]):
    pool = [(t, r) for t in page.tables for r in t.rows]
    used, hits = set(), []
    for g in rows:
        hit = None
        for k, (t, r) in enumerate(pool):
            if k not in used and row_match(r, g):
                used.add(k); hit = (t, r); break
        hits.append(hit)
    return hits


def heading_crosscheck(doc: str) -> dict:
    """Whole-document heading count vs pdftotext -layout (independent extractor)."""
    f = DL / f"{doc}.pdf"
    out = subprocess.run(["pdftotext", "-layout", str(f), "-"], capture_output=True, text=True).stdout
    pat = re.compile(r"^\s*[\[\]]*(\d+\.\d+(?:\.\d+)*)\s+[A-Z\"'(]")
    ref = {(m.group(1), i + 1) for i, pg in enumerate(out.split("\f")) for l in pg.splitlines() if (m := pat.match(l))}
    ours = {(n, p) for n, p, _ in numbered_paragraphs(list(read_pdf(f)))}
    return {"pdftotext_headings": len(ref), "speclock_headings": len(ours), "both": len(ref & ours),
            "agreement": round(len(ref & ours) / max(len(ref | ours), 1), 3)}


def main() -> int:
    gold = json.loads((ROOT / "data/benchmark/parser_kill/handcount.json").read_text())
    pages_out, per_doc = [], {}
    for g in gold["pages"]:
        f = DL / f"{g['doc']}.pdf"
        if not f.exists():
            print(f"missing {f.name}: run `make data` first", file=sys.stderr)
            return 2
        page = next(read_pdf(f, pages=[g["page"]]))
        if g["kind"] == "spec":
            hits = [spec_found(page, it) for it in g["items"]]
            spans_ok = all(h.page == g["page"] and h.x1 > h.x0 and h.bottom > h.top for h in hits if h)
            missed = [it for it, h in zip(g["items"], hits) if not h]
        else:
            hits = table_found(page, g["rows"])
            spans_ok = all(t.page == g["page"] and len(t.bbox) == 4 for t, _ in (h for h in hits if h))
            missed = [r for r, h in zip(g["rows"], hits) if not h]
        n, k = len(hits), sum(1 for h in hits if h)
        pages_out.append({"doc": g["doc"], "page": g["page"], "kind": g["kind"], "set": g["set"],
                          "hand_count": n, "extracted": k, "recall": round(k / n, 3),
                          "page_spans_ok": spans_ok, "text_source": page.text_source,
                          "table_strategies": sorted({t.strategy for t in page.tables}), "missed": missed})
        d = per_doc.setdefault(g["doc"], {"hand_count": 0, "extracted": 0, "page_spans_ok": True})
        d["hand_count"] += n; d["extracted"] += k; d["page_spans_ok"] &= spans_ok
    for doc, d in per_doc.items():
        d["recall"] = round(d["extracted"] / d["hand_count"], 3)
        if doc.startswith("ufgs-"):
            d["heading_crosscheck"] = heading_crosscheck(doc)
    swap = [doc for doc, d in per_doc.items() if d["recall"] < THRESHOLD or not d["page_spans_ok"]]
    result = {
        "test": "parser kill (hand count vs extraction, held-out documents)",
        "generated": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "parser": "src/speclock/parsers/pdf.py (pdfplumber + pypdfium2, written fresh for this entry)",
        "rule": f"SWAP to Docling if recall < {THRESHOLD} on any document or any page span missing; else KEEP",
        "verdict": "SWAP" if swap else "KEEP",
        "swap_reasons": swap,
        "documents": per_doc,
        "pages": pages_out,
        "confirm_set_recall": round(sum(p["extracted"] for p in pages_out if p["set"] == "confirm")
                                    / max(sum(p["hand_count"] for p in pages_out if p["set"] == "confirm"), 1), 3),
        "notes": gold["notes"],
    }
    out = ROOT / "evidence" / "parser-kill.json"
    out.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")
    for p in pages_out:
        print(f"{p['doc']:32s} p{p['page']:<3d} {p['set']:7s} {p['extracted']}/{p['hand_count']} spans={p['page_spans_ok']}")
    print("verdict:", result["verdict"], "| confirm-set recall:", result["confirm_set_recall"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
