#!/usr/bin/env python3
"""T14: every data file is accounted for and every synthetic page is labelled.

Checks
1. No file under data/downloads/ is tracked by git (vendor PDFs are never redistributed).
2. Every manifest document has id, url, licence, split and sha256, and is named in DATA.md.
3. Every tracked file under data/ sits in a documented place (manifest, fetch script,
   synthetic bids, seeded benchmark, parser kill hand counts, red-team fixtures).
4. Every page of every PDF under data/synthetic/, data/benchmark/seeded/ and data/redteam/ carries
   "SYNTHETIC SAMPLE", and each such folder has a gold.json next to its PDFs.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pdfplumber
import yaml

ROOT = Path(__file__).resolve().parents[1]
ALLOWED = ("data/manifest.yaml", "data/fetch.sh", "data/synthetic/bids/",
           "data/benchmark/seeded/requirements/", "data/benchmark/seeded/submittals/",
           "data/benchmark/parser_kill/", "data/redteam/")
FIELDS = ("id", "url", "licence", "split", "sha256")


def main() -> int:
    errors: list[str] = []
    tracked = subprocess.run(["git", "ls-files", "data"], cwd=ROOT, capture_output=True,
                             text=True, check=True).stdout.split()
    errors += [f"tracked vendor download: {f}" for f in tracked if f.startswith("data/downloads/")]
    errors += [f"undocumented data file: {f}" for f in tracked
               if not f.startswith("data/downloads/") and not f.startswith(ALLOWED)]

    data_md = (ROOT / "DATA.md").read_text()
    docs = yaml.safe_load((ROOT / "data/manifest.yaml").read_text())["documents"]
    for d in docs:
        errors += [f"manifest {d.get('id')}: missing {k}" for k in FIELDS if not d.get(k)]
        if d.get("split") not in ("dev", "heldout"):
            errors.append(f"manifest {d.get('id')}: split must be dev or heldout")
        if d.get("id") and f"[{d['id']}]" not in data_md:
            errors.append(f"manifest {d['id']}: not listed in DATA.md")

    pdfs = sorted(p for base in ("data/synthetic", "data/benchmark/seeded", "data/redteam")
                  for p in (ROOT / base).rglob("*.pdf"))
    pages = 0
    for pdf in pdfs:
        if not (pdf.parent / "gold.json").exists():
            errors.append(f"{pdf.relative_to(ROOT)}: no gold.json beside it")
        with pdfplumber.open(pdf) as doc:
            for n, page in enumerate(doc.pages, 1):
                pages += 1
                if "SYNTHETIC SAMPLE" not in (page.extract_text() or ""):
                    errors.append(f"{pdf.relative_to(ROOT)} p{n}: no SYNTHETIC SAMPLE label")

    for e in errors:
        print("FAIL", e)
    print(f"T14 {'PASS' if not errors else 'FAIL'}: {len(tracked)} tracked data files, "
          f"{len(docs)} manifest docs, {len(pdfs)} synthetic PDFs / {pages} pages labelled")
    if errors:
        print("Fix: label the page in its generator, list the document in DATA.md, or move the file "
              "under a documented data/ folder")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
