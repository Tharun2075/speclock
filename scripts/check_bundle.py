#!/usr/bin/env python3
"""BUNDLE: the judge text bundle stays under 90,000 characters and every local link resolves.
Bundle = START_HERE.md, README.md, JUDGE-START.md, SAFETY.md, judging/*.md (docs/DETAIL.md and CLAIMS.md are archive, outside the bundle).
Also needs judging/{architecture,workflow,logo}.svg, judging/deck.md and judging/samples/. Writes evidence/bundle.txt.
usage: check_bundle.py"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LIMIT = 90_000
BUNDLE = ["START_HERE.md", "README.md", "JUDGE-START.md", "SAFETY.md"] + sorted(
    str(p.relative_to(ROOT)) for p in (ROOT / "judging").glob("*.md"))
REQUIRED = ["judging/metrics.md", "judging/deck.md", "judging/PENDING.md", "judging/architecture.svg",
            "judging/workflow.svg", "judging/logo.svg", "judging/samples"]
LINK = re.compile(r"(?<!!)\[[^\]]*\]\(([^)\s]+)\)|!\[[^\]]*\]\(([^)\s]+)\)")


def main() -> int:
    out, fails = [], 0
    for rel in REQUIRED:
        if not (ROOT / rel).exists():
            fails += 1
            out.append(f"FAIL missing {rel}\nFix: create {rel} (see judging/PENDING.md and scripts/gen_deck_md.py)")
    total = 0
    for rel in BUNDLE:
        p = ROOT / rel
        if not p.is_file():
            fails += 1
            out.append(f"FAIL bundle file missing {rel}\nFix: create {rel}")
            continue
        text = p.read_text(encoding="utf-8")
        total += len(text)
        for m in LINK.finditer(re.sub(r"```.*?```", "", text, flags=re.S)):
            tgt = (m.group(1) or m.group(2)).split("#")[0]
            if not tgt or re.match(r"[a-z]+:", tgt) or tgt.startswith("<"):
                continue
            if not (p.parent / tgt).exists():
                fails += 1
                out.append(f"FAIL broken link in {rel}: {tgt}\nFix: point it at an existing file or remove it")
    if total >= LIMIT:
        fails += 1
        out.append(f"FAIL text bundle is {total} characters, limit {LIMIT}\nFix: shorten judging/*.md or README.md")
    out.append(f"bundle: {len(BUNDLE)} files, {total} characters (limit {LIMIT})")
    out.append("BUNDLE PASS" if not fails else f"BUNDLE FAIL ({fails} fault(s))")
    rep = "\n".join(out)
    print(rep)
    (ROOT / "evidence").mkdir(exist_ok=True)
    (ROOT / "evidence" / "bundle.txt").write_text(rep + "\n")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
