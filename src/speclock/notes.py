"""Scoped global notes (W30B, SPECLOCK_NOTES=1, default off).

A Part 1 general note ("All enclosures furnished under this Section shall be rated NEMA 4X.") is a requirement
for every product it names, not a procedure. is_general_note() keeps it in the product check; scope() reads the
applies_to / exceptions / addendum facts from its own text so they can be shown next to the finding."""
from __future__ import annotations

import re
from typing import Optional

from .schemas import Requirement

_GLOBAL = re.compile(r"\b(all|each|every|any)\b[^.]{0,80}\b(furnished|provided|supplied|installed|specified|used)\b"
                     r"[^.]{0,40}\b(under|in|by|within)\s+this\s+(section|contract|project)\b|"
                     r"\bunless\s+(otherwise\s+)?(noted|indicated|specified|stated)\b|\bgeneral\s+notes?\b", re.I)
_REQ = re.compile(r"\b(shall|must|minimum|maximum|not\s+(less|more|exceed)|rated|provide[ds]?)\b", re.I)
_EXC = re.compile(r"\b(except|excluding|other than|unless)\b\s+([^.;]+)", re.I)
_ADD = re.compile(r"\b(addendum|addenda|supersede[sd]?|revised|replaces?)\b[^.;]*", re.I)
_APP = re.compile(r"\b(?:all|each|every|any)\s+([a-z][a-z \-/]{2,60}?)\s+(?:furnished|provided|supplied|installed|"
                  r"specified|used|shall|under|in this|rated)\b", re.I)


_LEAD = re.compile(r"^\s*(all|each|every|any)\b", re.I)


def is_general_note(req: Requirement) -> bool:
    """Part 1 sentence that opens with all/each/every/any (or says "unless noted", "general note") and states a
    requirement: it governs the Part 2 products it names."""
    para = str(req.paragraph or "").strip()
    t = req.text or ""
    return para.startswith("1.") and bool(_LEAD.search(t) or _GLOBAL.search(t)) and bool(_REQ.search(t))


def scope(req: Requirement) -> dict[str, Optional[str]]:
    t = req.text or ""
    a, e, d = _APP.search(t), _EXC.search(t), _ADD.search(t)
    return {"applies_to": a.group(1).strip() if a else None,
            "exceptions": e.group(2).strip() if e else None,
            "addendum": d.group(0).strip() if d else None}
