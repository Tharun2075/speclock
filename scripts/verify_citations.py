#!/usr/bin/env python3
"""Fail-closed citation check over a SpecLock output JSON.

Usage: verify_citations.py OUT.json [--docs id=path ...]

OUT.json holds "findings" and/or "requirements" (each with "sources") and a
"docs" map {doc id: pdf path}. Every quote must be on its cited page of its
cited document. Prints a one-line summary per kind; exits 1 on any miss.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from speclock import citations  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("out_json")
    ap.add_argument("--docs", nargs="*", default=[], help="extra doc id=path pairs")
    a = ap.parse_args(argv)

    data = json.loads(Path(a.out_json).read_text())
    docs = dict(data.get("docs") or {})
    for pair in a.docs:
        k, _, v = pair.partition("=")
        docs[k] = v
    if not docs:
        print("FAIL: no docs map in the output and none given with --docs")
        return 1
    base = Path(a.out_json).resolve().parent
    index = citations.PageIndex()
    for doc, path in docs.items():
        p = Path(path)
        if not p.is_absolute() and not p.exists():
            p = base / p
        if not p.exists():
            print(f"FAIL: document {doc!r} not found at {path}")
            return 1
        index = citations.merge(index, citations.index_pdf(p, doc=doc))

    ok, total = True, 0
    for kind in ("requirements", "findings", "lines"):
        items = data.get(kind)
        if not items:
            continue
        res = citations.verify(items, index)
        total += res.checked
        s = res.summary()
        print(f"{kind}: {s['sources_found']}/{s['sources_checked']} quotes found, "
              f"{s['items_dropped']} item(s) with a missing quote")
        for d in res.dropped[:10]:
            print(f"  MISS {d['id']}: {d['failures'][0].get('why')}")
        ok &= res.all_found and not res.dropped
    if total == 0:
        print("FAIL: no sources to check")
        return 1
    print("PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
