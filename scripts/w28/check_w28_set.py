#!/usr/bin/env python3
"""Checks for a W28 set root: (1) oracle: gold turned into perfect findings must score sp-1 recall=precision=1;
(2) gold sanity: unique ids, quotes exist in the PDF text layer on image-free pages, scanned share per set;
(3) OCR: every quote on a scanned page is fuzzy-found in tesseract text of that page (page number must survive
rotation, i.e. the footer 'Page N' is read). Prints counts only.   check_w28_set.py <set root> [--ocr]
"""
import argparse, json, re, subprocess, sys, tempfile
from difflib import SequenceMatcher
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
import pdfplumber, pypdfium2 as pdfium  # noqa: E401
import score_protocol as sp  # noqa: E402

norm = lambda s: re.sub(r"\s+", " ", s).strip()  # noqa: E731


def cites(r):
    out = [(r["spec_doc"], r["spec_page"], [r["spec_quote"]]), (r["submittal_doc"], r["submittal_page"], [r["submittal_quote"]])]
    out += [(r["spec_doc"], e["page"], [e["quote"]]) for e in r["evidence"]]
    return out


def oracle(gold):
    preds = {}
    for g in gold["complete_gold"]:
        preds.setdefault((g["spec_doc"], g["submittal_doc"]), []).append({
            "requirement_id": g["requirement_id"], "status": g["status"], "confidence": 0.9, "reason": "oracle",
            "sources": [{"doc": g["spec_doc"], "page": g["spec_page"], "quote": g["spec_quote"]},
                        {"doc": g["submittal_doc"], "page": g["submittal_page"], "quote": g["submittal_quote"]}]})
    s = sp.score_run(gold, preds)["summary"]
    return s


def ocr_page(pdf, n):
    im = pdf[n - 1].render(scale=200 / 72.0, grayscale=True).to_pil()
    best = ""
    for rot in (0, 180, 90, 270):
        with tempfile.NamedTemporaryFile(suffix=".png") as f:
            im.rotate(rot, expand=True).save(f.name)
            t = subprocess.run(["tesseract", f.name, "-", "--psm", "6"], capture_output=True, text=True).stdout
        t = norm(t)
        if re.search(rf"Page {n}\b", t):
            return t
        if len(t) > len(best) * 1.0 and sum(c.isalpha() for c in t) > sum(c.isalpha() for c in best):
            best = t
    return best


def fuzzy(q, text):
    q = norm(q).lower(); text = text.lower()
    if q in text:
        return 1.0
    m = SequenceMatcher(None, text, q, autojunk=False).find_longest_match(0, len(text), 0, len(q))
    # windowed ratio around the longest block
    lo = max(0, m.a - m.b - 20); hi = min(len(text), m.a - m.b + len(q) + 20)
    return SequenceMatcher(None, text[lo:hi], q, autojunk=False).ratio()


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("root", type=Path); ap.add_argument("--ocr", action="store_true")
    a = ap.parse_args()
    gold = json.loads((a.root / "gold" / "gold.json").read_text())
    rows = gold["complete_gold"]
    ids = [r["requirement_id"] for r in rows]
    assert len(ids) == len(set(ids)), "duplicate ids"
    s = oracle(gold)
    print("oracle:", {k: s.get(k) for k in ("strict_recall", "strict_precision", "gold_row_precision", "flags")})
    ok = s.get("strict_recall") == 1 and s.get("strict_precision") == 1
    bad = 0
    pdfs = {}
    tot_pages = scan_pages = 0
    for r in rows:
        for doc, pg, quotes in cites(r):
            p = pdfs.setdefault(doc, pdfplumber.open(a.root / "docs" / f"{doc}.pdf"))
            txt = norm(p.pages[pg - 1].extract_text() or "")
            if txt:
                for q in quotes:
                    if norm(q) not in txt:
                        bad += 1
    for doc, p in pdfs.items():
        tot_pages += len(p.pages); scan_pages += sum(1 for pg in p.pages if not (pg.extract_text() or "").strip())
    print(f"text-layer quote misses (on text pages): {bad}; image-only pages {scan_pages}/{tot_pages} = {scan_pages / tot_pages:.3f}")
    ok = ok and bad == 0 and scan_pages / tot_pages >= 0.35
    if a.ocr:
        miss = chk = pgmiss = 0
        cache = {}
        for r in rows:
            for doc, pg, quotes in cites(r):
                if (pdfs[doc].pages[pg - 1].extract_text() or "").strip():
                    continue
                key = (doc, pg)
                if key not in cache:
                    cache[key] = ocr_page(pdfium.PdfDocument(str(a.root / "docs" / f"{doc}.pdf")), pg)
                    if not re.search(rf"Page {pg}\b", cache[key]):
                        pgmiss += 1
                for q in quotes:
                    chk += 1; miss += fuzzy(q, cache[key]) < 0.8
        print(f"ocr: scanned-page quotes checked {chk}, fuzzy<0.8 {miss}; pages whose 'Page N' not read {pgmiss}/{len(cache)}")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
