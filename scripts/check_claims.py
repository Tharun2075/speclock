#!/usr/bin/env python3
"""T13: guardrail phrase scan of the written pack. Prints PASS or FAIL with a Fix: line per fault.

Reads GUARDRAILS.md (contest root, two levels above the repo; override with --guardrails):
  STAY-AWAY lines   "- ... ; phrases: "a" | "b" (source: ...)"  -> none may appear in any pack file
  MUST-ACKNOWLEDGE  "- ... ; any_of: "a" | "b" (source: ...)"   -> one of each group must appear
Pack files: see PACK (README, START_HERE, JUDGE-START, SAFETY, docs/DETAIL, judging/*.md, claims.json, deck html and pdf).
Also: every CLAIMS-TABLE block in the docs must equal the table generated from claims/claims.json (scripts/gen_claims.py).
Matching is case-insensitive with whitespace collapsed. Writes evidence/T13.txt.
usage: check_claims.py [--guardrails PATH]
"""
from __future__ import annotations

import argparse
import html
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PACK = ["README.md", "START_HERE.md", "JUDGE-START.md", "SAFETY.md", "docs/DETAIL.md", "judging/metrics.md",
        "judging/deck.md", "judging/PENDING.md", "claims/claims.json", "deck/speclock.html", "deck/speclock.pdf"]
ACK_FILES = ["README.md", "SAFETY.md"]


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", s.replace("’", "'")).lower()


def read_text(rel: str) -> str:
    p = ROOT / rel
    if p.suffix == ".pdf":
        import pdfplumber
        with pdfplumber.open(p) as pdf:
            return "\n".join(page.extract_text() or "" for page in pdf.pages)
    text = p.read_text(encoding="utf-8")
    if p.suffix == ".html":
        text = re.sub(r"<(style|script)\b.*?</\1>", " ", text, flags=re.S | re.I)
        text = html.unescape(re.sub(r"<[^>]+>", " ", text))
    return text


def parse_guardrails(path: Path) -> tuple[list[str], list[list[str]]]:
    stay, ack = [], []
    for line in path.read_text(encoding="utf-8").splitlines():
        for key, bucket in (("phrases:", stay), ("any_of:", ack)):
            if key in line:
                body = line.split(key, 1)[1].split("(source:", 1)[0]
                quoted = re.findall(r'"([^"]+)"', body)
                if key == "phrases:":
                    bucket.extend(quoted)
                elif quoted:
                    bucket.append(quoted)
    return stay, ack


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--guardrails", default=str(next((q / "GUARDRAILS.md" for q in ROOT.parents if (q / "GUARDRAILS.md").is_file()), ROOT.parent.parent / "GUARDRAILS.md")))
    a = ap.parse_args()
    gpath = Path(a.guardrails)
    out: list[str] = []
    fails = 0
    if not gpath.is_file():
        print(f"FAIL guardrails file missing: {gpath}\nFix: pass --guardrails <path to GUARDRAILS.md>")
        return 1
    stay, ack = parse_guardrails(gpath)
    if not stay or not ack:
        print(f"FAIL parsed {len(stay)} stay-away phrases and {len(ack)} acknowledge groups from {gpath}\n"
              "Fix: keep the '; phrases: \"a\" | \"b\" (source: ...)' and '; any_of: ...' line format in GUARDRAILS.md")
        return 1
    texts = {}
    for rel in PACK:
        if not (ROOT / rel).is_file():
            fails += 1
            out.append(f"FAIL missing pack file {rel}\nFix: create {rel} (deck: python3 deck/build_deck.py)")
            continue
        texts[rel] = norm(read_text(rel))
    for rel, t in texts.items():
        for ph in stay:
            n = norm(ph)
            i = t.find(n)
            if i >= 0:
                fails += 1
                ctx = t[max(0, i - 40): i + len(n) + 40]
                src = "deck/build_deck.py" if rel.startswith("deck/") else rel
                out.append(f"FAIL stay-away phrase \"{ph}\" in {rel}: ...{ctx}...\n"
                           f"Fix: reword that sentence in {src} so it no longer contains \"{ph}\" (a negation still counts)")
    ack_text = " ".join(texts.get(r, "") for r in ACK_FILES)
    for group in ack:
        if not any(norm(g) in ack_text for g in group):
            fails += 1
            out.append(f"FAIL no acknowledgement from group {' | '.join(group)}\n"
                       f"Fix: add a true sentence containing \"{group[0]}\" to README.md or SAFETY.md")
    sys.path.insert(0, str(ROOT / "scripts"))
    import gen_claims
    for rel in gen_claims.DOCS:
        want = gen_claims.block(rel in gen_claims.SHORT_DOCS)
        doc = (ROOT / rel).read_text(encoding="utf-8") if (ROOT / rel).is_file() else ""
        m = re.search(re.escape(gen_claims.BEGIN[:20]) + r".*?" + re.escape(gen_claims.END), doc, flags=re.S)
        if not m or m.group(0) != want:
            fails += 1
            out.append(f"FAIL claims table in {rel} is {'missing' if not m else 'different from claims/claims.json'}\n"
                       "Fix: python3 scripts/gen_claims.py --sync")
    out.append(f"checked {len(texts)} files, {len(stay)} stay-away phrases, {len(ack)} acknowledge groups")
    out.append("T13 PASS" if not fails else f"T13 FAIL ({fails} fault(s))")
    report = "\n".join(out)
    print(report)
    (ROOT / "evidence").mkdir(exist_ok=True)
    (ROOT / "evidence" / "T13.txt").write_text(report + "\n")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
