"""Clause-atomic requirements (SPECLOCK_ATOMIC=1).

Extraction sometimes returns one requirement whose spec quote holds several obligations
("...switch with manual stored energy operator. SF6 gas must conform to ASTM D2472.").
A submittal can meet one and miss the other, so each clause needs its own finding.

The split is deterministic and span-grounded: every child quote is an exact substring of
the parent quote, so it cites the same page and verifies the same way. We split only where
a new, independently testable obligation starts (new sentence, "; ", "and" + a new
obligation, a "with/without" feature phrase), never inside brackets, and never into
fragments too short to test. Nothing is invented and nothing is dropped.
"""
from __future__ import annotations

import re

from .schemas import Requirement, Source

MIN_TOKENS = 3

# words that start a new obligation after "and" (a second requirement, not a list of nouns)
_AND_HEADS = {
    "designed", "sized", "braced", "rated", "provided", "equipped", "furnished", "arranged",
    "constructed", "listed", "labeled", "labelled", "tested", "capable", "suitable", "fitted",
    "mounted", "located", "connected", "protected", "shall", "must", "provide", "include",
    "includes", "including", "have", "has", "be", "that", "which", "whose",
}
# "with" after these words is part of the same obligation ("complying with UL 489")
_WITH_BOUND = {
    "comply", "complies", "complying", "conform", "conforms", "conforming", "accordance",
    "compatible", "coordinated", "consistent", "along", "together", "use", "used", "associated",
    "compliance", "agreement", "contact", "interface", "interfaced", "integrated", "filled",
    "coated", "lined", "covered", "replaced", "supplied", "provided", "equipped", "furnished",
}
_ABBREV = {"no", "nos", "approx", "e.g", "i.e", "min", "max", "nom", "fig", "ref", "sect",
           "art", "par", "para", "vol", "dia", "typ", "incl", "std", "etc"}
_LABEL = re.compile(r"^\s*(?:\(?[a-zA-Z0-9]{1,3}[.)]\s+)")
_WORD = re.compile(r"[A-Za-z0-9_]+")


def _ntok(s: str) -> int:
    return len(_WORD.findall(s))


def _depths(q: str) -> list[int]:
    out, d = [], 0
    for ch in q:
        if ch == "[":
            d += 1
        out.append(d)
        if ch == "]":
            d = max(0, d - 1)
    return out


def _match(s: str, i: int) -> int:
    """Index of the bracket closing s[i] ("["), or -1."""
    d = 0
    for j in range(i, len(s)):
        d += {"[": 1, "]": -1}.get(s[j], 0)
        if d == 0:
            return j
    return -1


def _cuts(q: str) -> list[int]:
    """Start offsets of new obligations inside q (exact positions, depth-0 only)."""
    depth = _depths(q)
    cuts = set()
    # new sentence: ". " + capital or bracket, not after an abbreviation or a one-letter label
    for m in re.finditer(r"[.!?]\]?(?:\s+(?=[A-Z\[])|(?=\[\s*[A-Z]))", q):
        if depth[m.start()] > 0 and q[m.start() + 1:m.start() + 2] != "]":
            continue
        prev = re.search(r"([A-Za-z.]+)$", q[:m.start()])
        if prev and (prev.group(1).lower() in _ABBREV or len(prev.group(1)) == 1):
            continue
        cuts.add(m.end())
    for m in re.finditer(r";\s+", q):
        if depth[m.start()] == 0:
            cuts.add(m.end())
    for m in re.finditer(r",?\s+and\s+(?=(\[|[A-Za-z]+))", q):
        if depth[m.start()] > 0:
            continue
        head = m.group(1)
        if head == "[" or head.lower() in _AND_HEADS:
            cuts.add(m.start() + (1 if q[m.start()] == "," else 0))
    for m in re.finditer(r"\s+(with|without)\s+", q):
        if depth[m.start()] > 0:
            continue
        prev = re.search(r"([A-Za-z]+)\W*$", q[:m.start()])
        if prev and prev.group(1).lower() in _WITH_BOUND:
            continue
        cuts.add(m.start())
    return sorted(c for c in cuts if 0 < c < len(q))


def _clean(piece: str) -> str:
    """Trim whitespace, a leading list label and an unmatched outer bracket (substring only)."""
    s = piece.strip(" \t\n,")
    m = _LABEL.match(s)
    if m and _ntok(s[m.end():]) >= MIN_TOKENS:
        s = s[m.end():]
    for _ in range(2):
        s = s.strip()
        if s.startswith("[") and s.count("[") > s.count("]"):
            s = s[1:]
        elif s.endswith("]") and s.count("]") > s.count("["):
            s = s[:-1]
        elif s.startswith("[") and s.endswith("]") and _match(s, 0) == len(s) - 1:
            s = s[1:-1]
    return s.strip()


def clauses(quote: str) -> list[str]:
    """Exact substrings of quote, one per independently testable obligation."""
    cuts = _cuts(quote)
    bounds = [0] + cuts + [len(quote)]
    parts = [quote[a:b] for a, b in zip(bounds, bounds[1:])]
    merged: list[str] = []
    for p in parts:
        # too short to test on its own: keep it with the clause before
        if merged and _ntok(_clean(p)) < MIN_TOKENS:
            merged[-1] += p
        else:
            merged.append(p)
    if len(merged) > 1 and _ntok(_clean(merged[0])) < MIN_TOKENS:
        merged[1] = merged[0] + merged[1]
        merged = merged[1:]
    out, seen = [], set()
    for p in merged:
        c = _clean(p)
        key = " ".join(_WORD.findall(c.lower()))
        if c and key and key not in seen and c in quote:
            seen.add(key)
            out.append(c)
    return out or [quote]


_END = re.compile(r"[.;:!?)\]]\s*$")
MAX_EXTEND = 200


def extend(requirements: list[Requirement], spec_index: dict) -> list[Requirement]:
    """Missed-clause coverage: a spec quote cut off mid-sentence ("... must have current") is
    extended to the end of its sentence on the same page, so the clause it starts is checked
    whole. The new quote is an exact span of the normalized page text (it verifies the same
    way); quotes not found on their page, or with no sentence end close by, stay unchanged."""
    from .citations import norm
    out = []
    for r in requirements:
        src = r.sources[0] if r.sources else None
        text = spec_index.get((src.doc, src.page)) if src else None
        q = norm(src.quote) if src else ""
        if not text or not q or _END.search(q) or _ntok(q) < 2:
            out.append(r)
            continue
        page = norm(text)
        i = page.find(q)
        if i < 0 or page.find(q, i + 1) >= 0:  # not found, or ambiguous
            out.append(r)
            continue
        tail = page[i + len(q):i + len(q) + MAX_EXTEND]
        m = re.search(r"[.;](?=\s|$)", tail)
        if not m or re.search(r"\s(?:\(?[a-z0-9]{1,2}[.)])\s+[A-Z]", tail[:m.start()]):
            out.append(r)  # no sentence end near, or the next list item starts first
            continue
        newq = q + tail[:m.end()]
        out.append(r.model_copy(update={"sources": [Source(doc=src.doc, page=src.page, quote=newq)]
                                        + list(r.sources[1:])}))
    return out


CONTEXT = " (check only this clause; context: "


def siblings(a: Requirement | None, b: Requirement | None) -> bool:
    """True when a and b are clauses split from the same requirement: each keeps its own finding."""
    if a is None or b is None or CONTEXT not in a.text or CONTEXT not in b.text:
        return False
    return a.text.split(CONTEXT, 1)[1] == b.text.split(CONTEXT, 1)[1] and a.sources[0].doc == b.sources[0].doc


def split(requirements: list[Requirement]) -> list[Requirement]:
    """One requirement per clause of its spec quote; unsplittable requirements pass unchanged.
    Requirements whose quote repeats an earlier one are dropped (dedupe)."""
    out: list[Requirement] = []
    seen: set[str] = set()
    for r in requirements:
        src = r.sources[0]
        parts = clauses(src.quote)
        if len(parts) == 1:
            key = " ".join(_WORD.findall(src.quote.lower()))
            if key in seen:
                continue
            seen.add(key)
            out.append(r)
            continue
        letters = "abcdefghijklmnopqrstuvwxyz"
        n = 0
        for c in parts:
            key = " ".join(_WORD.findall(c.lower()))
            if key in seen:
                continue
            seen.add(key)
            has_value = bool(r.value) and str(r.value).lower() in c.lower()
            out.append(Requirement(
                id=f"{r.id}{letters[n % 26]}{'' if n < 26 else n // 26}", section=r.section,
                paragraph=r.paragraph,
                text=f"{c}{CONTEXT}{r.text})",
                category=r.category,
                parameter=r.parameter if has_value else None,
                value=r.value if has_value else None,
                unit=r.unit if has_value else None,
                sources=[Source(doc=src.doc, page=src.page, quote=c)] + list(r.sources[1:])))
            n += 1
    return out
