#!/usr/bin/env python3
"""Draft the gold requirement lists for the seeded benchmark from pdftotext (an extractor
independent of src/speclock/parsers), so the gold does not inherit our parser's mistakes.

A requirement = one sentence in PART 2 or PART 3 that says "must", "shall" or starts with
an imperative verb ("Provide", "Equip", "Install", ...). In PART 2 (products), a lettered
list item or a sentence carrying a number or a bracketed option ("Voltage [208][480] volts")
also counts, because UFGS writes product values without "shall". Each gets section, paragraph (with sub-item letter/number),
page and the exact sentence as printed. UFGS editor notes (between asterisk rules) are skipped.
Text that runs across a page break is joined; each row takes the page where its sentence
starts, and a sentence that straddles the break gets sources[0].continues_to_page.
Hand checks are recorded separately in data/benchmark/seeded/requirements/HANDCHECK.md.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SECTIONS = {"ufgs-26-23-00": "26 23 00", "ufgs-26-33-53": "26 33 53", "ufgs-23-64-26": "23 64 26"}
PARA = re.compile(r"^\s*[\[\]]*\s*(\d+\.\d+(?:\.\d+)*)\s{2,}(\S.*)$")
PART = re.compile(r"^\s*PART\s+(\d)\b")
SUB = re.compile(r"^\s*[\[\]]*\s*([a-z]|\(\d+\)|\([a-z]\))\.?\s{2,}(\S.*)$")
STARS = re.compile(r"^\s*\*{10,}")
SKIP = re.compile(r"^\s*(SECTION \d\d \d\d \d\d|UFC\b|.*Page \d+|-- End of Section|PART \d)")
REQ = re.compile(r"\b(must|shall)\b|^(Provide|Equip|Furnish|Submit|Install|Coordinate|Test|Perform|Connect|Mount|Ground|Label|Identify|Use|Include|Conform)\b")
VALUE = re.compile(r"\d|\[|_{3}")
SENT = re.compile(r"(?:(?<=[.;])|(?<=[.;]\]))\s+(?=[A-Z\[])")


def pages(pdf: Path) -> list[str]:
    out = subprocess.run(["pdftotext", "-layout", str(pdf), "-"], capture_output=True, text=True, check=True).stdout
    return out.split("\f")


def blocks(doc: str):
    """Yield (paragraph_id, page, text) blocks: a heading body or a sub-item."""
    part, para, sub, note, letter = 0, None, None, False, None
    cur: list[str] = []
    start = 0

    def flush():
        if cur and para and part in (2, 3):
            pid = para + (f"-{sub}" if sub else "")
            return (pid, start, " ".join(cur), part, end if end > start else None)
        return None

    pending, last, end = False, 0, 0
    armed = False  # saw an asterisk rule; a note starts only if "NOTE:" follows
    for pno, text in enumerate(pages(ROOT / "data/downloads" / f"{doc}.pdf"), 1):
        for raw in text.splitlines():
            if STARS.match(raw):
                note, armed = False, not note
                continue
            if armed and raw.strip():
                armed = False
                if raw.strip().startswith("NOTE:"):
                    note = True
            if note:
                continue
            if m := PART.match(raw):
                if b := flush(): yield b
                part, para, sub, cur = int(m.group(1)), None, None, []
                continue
            if not raw.strip():
                pending = True  # paragraph end, unless the text simply runs onto the next page
                continue
            if SKIP.match(raw):
                continue
            if pending:
                pending = False
                if pno == last or PARA.match(raw) or SUB.match(raw):
                    if b := flush(): yield b
                    cur = []
                else:
                    end = pno  # sentence runs across a page break
            last = pno
            if m := PARA.match(raw):
                if b := flush(): yield b
                para, sub, cur, start, letter, end = m.group(1), None, [], pno, None, 0
                continue  # heading title is not a requirement
            if m := SUB.match(raw):
                if b := flush(): yield b
                g = m.group(1).strip("()")
                if g.isdigit() and letter:
                    sub = f"{letter}.{g}"
                else:
                    sub = letter = g
                cur, start, end = [m.group(2).strip()], pno, 0
                continue
            if not cur:
                start, end = pno, 0
            cur.append(raw.strip())
    if b := flush(): yield b


def main() -> int:
    outdir = ROOT / "data/benchmark/seeded/requirements"
    outdir.mkdir(parents=True, exist_ok=True)
    summary = {}
    for doc, section in SECTIONS.items():
        reqs, seen = [], {}
        flat = [re.sub(r"\s+", " ", t) for t in pages(ROOT / "data/downloads" / f"{doc}.pdf")]
        for pid, page, text, part, cont in blocks(doc):
            text = re.sub(r"\s+", " ", text).strip()
            for s in SENT.split(text):
                s = s.strip()
                value = part == 2 and (VALUE.search(s) or ("-" in pid and len(s.split()) > 4))  # skip bare item titles
                if len(s) < 12 or not (REQ.search(s) or value):
                    continue
                n = seen[pid] = seen.get(pid, 0) + 1
                reqs.append({"id": f"{section}-{pid}-s{n}", "section": section, "paragraph": pid.split("-")[0],
                             "text": s, "sources": [{"doc": doc, "page": page, "quote": s}]})
                if cont:  # put the row on the page where the sentence starts; flag it if it straddles
                    head, tail = s[:40], s[-25:]
                    if head not in flat[page - 1] and head in flat[cont - 1]:
                        reqs[-1]["sources"][0]["page"] = page_used = cont
                    else:
                        page_used = page
                    if tail not in flat[page_used - 1]:
                        reqs[-1]["sources"][0]["continues_to_page"] = cont
        (outdir / f"{doc}.json").write_text(json.dumps(
            {"doc": doc, "section": section, "method": "pdftotext -layout draft, see HANDCHECK.md",
             "count": len(reqs), "requirements": reqs}, indent=1, ensure_ascii=False) + "\n")
        summary[doc] = len(reqs)
    print(json.dumps(summary))
    return 0


if __name__ == "__main__":
    sys.exit(main())
