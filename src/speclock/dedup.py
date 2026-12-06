"""Wave 30A: conservative output dedup.

One submittal fact flagged twice because a spec row only points at another paragraph ("refer to Paragraph
2.9.1a", "as required by Paragraph 2.10.1") is one finding: the pointer row folds into the row that carries
the value, and its citations are merged. Merges only when the two rows have the same status, the same
submittal span and the same numbers in the reason, and one spec quote names the other's paragraph.
Different requirement wording, values, parameters or addendum versions never merge.
"""
from __future__ import annotations

import re

from .schemas import Finding, Source, Status

_POINTER = re.compile(r"\b(?:refer to|see|as required by|per|as specified in)\s+(?:sub)?paragraphs?\s+(\d+(?:\.\d+)+)", re.I)
_NUM = re.compile(r"\d+(?:\.\d+)?")


def _spec(f: Finding) -> Source | None:
    return next((s for s in f.sources if not _is_sub(s)), None)


def _is_sub(s: Source) -> bool:
    return s.doc.lower().endswith("submittal") or "submittal" in s.doc.lower()


def _sub_key(f: Finding):
    s = next((s for s in f.sources if _is_sub(s)), None)
    return (s.doc, s.page, " ".join(s.quote.lower().split())) if s else None


def _nums(f: Finding) -> tuple:
    return tuple(_NUM.findall(f.reason.split("(")[0]))


def _points_to(f: Finding, other: Finding, known: set[str]) -> bool:
    """f is a pointer row and other carries the value. A pointer whose paragraph number matches no finding at all
    (a stale reference) still folds into the one same-span, same-status, same-numbers value row."""
    sp, so = _spec(f), _spec(other)
    if not sp or not so:
        return False
    m = _POINTER.search(sp.quote)
    if not m or _POINTER.search(so.quote):
        return False
    return so.quote.strip().startswith(m.group(1)) or m.group(1) not in known


_WORDS = re.compile(r"[a-z]+")
_STOP = {"shall", "be", "not", "less", "more", "than", "at", "least", "most", "minimum", "maximum", "min", "max",
         "the", "a", "of", "for", "this", "project", "to", "in", "is", "and", "or", "exceed", "exceeding", "no", "per"}


def _param(f: Finding) -> frozenset:
    s = _spec(f)
    return frozenset(w for w in _WORDS.findall(re.sub(r"^\(?\w{1,3}\)?\s|^[\d.]+[a-z]?\s", "", s.quote.lower())) if w not in _STOP and len(w) > 2) if s else frozenset()


def _conflict(dev: Finding, ok: Finding) -> bool:
    """Two spec paragraphs (text vs table) rate the same submittal line; one says deviates, one says complies."""
    a, b = _param(dev), _param(ok)
    return bool(a and b) and len(a & b) / len(a | b) >= 0.6 and _nums(dev) != _nums(ok)


def dedup_findings(findings: list[Finding], conflicts: bool = False) -> tuple[list[Finding], list[dict]]:
    """Return (kept findings in original order, merge log). Pointer rows fold into the row carrying the value.
    OFF by default (W30A: on r12 it cut duplicates 22 -> 7 but gold-row precision 100% -> 80%, 15 flags landed on gold-complies rows). With conflicts=True a complies row on the same submittal line as a deviates row that cites a different value for
    the same parameter folds into the deviates row (both citations kept): the stricter paragraph is shown, the lenient
    clear is not. A status only ever moves toward deviates; deviates is never dropped."""
    drop: dict[int, int] = {}
    known = {(_spec(f).quote.split() or [""])[0] for f in findings if _spec(f)}
    for i, f in enumerate(findings):
        if f.status not in (Status.deviates, Status.complies) or _sub_key(f) is None:
            continue
        for j, g in enumerate(findings):
            if i == j or j in drop or g.status != f.status or _sub_key(g) != _sub_key(f):
                continue
            if _nums(f) == _nums(g) and _nums(f) and _points_to(f, g, known):
                drop[i] = j
                break
    if conflicts:
        for i, f in enumerate(findings):
            if f.status != Status.complies or i in drop or _sub_key(f) is None:
                continue
            for j, g in enumerate(findings):
                if j != i and j not in drop and g.status == Status.deviates and _sub_key(g) == _sub_key(f) and _conflict(g, f):
                    drop[i] = j
                    break
    out, log = [], []
    for i, f in enumerate(findings):
        if i in drop:
            continue
        mine = [findings[k] for k, t in drop.items() if t == i]
        if mine:
            seen = {(s.doc, s.page, s.quote) for s in f.sources}
            extra = [s for m in mine for s in m.sources if (s.doc, s.page, s.quote) not in seen]
            f = f.model_copy(update={"sources": f.sources + extra})
            log.append({"kept": f.requirement_id, "merged": [m.requirement_id for m in mine]})
        out.append(f)
    return out, log
