"""Wave 37A: apply the spec's own precedence clause to text-vs-table conflicts (SPECLOCK_PRECISION=1, default off).

A spec says which statement wins when Part 2 text and the scheduled table disagree ("the text governs" /
"the table governs"). The model rates both statements against the one submittal line, so the losing statement
shows up as a second row (usually a deviates flag beside a complies row). When the governing row is complies and
a non-governing deviates row rates the same submittal line and the same parameter with a different value, that
deviates row folds into the governing row: its citations stay as evidence, no extra flag. A governing deviates
row, a missing clause, an unclear table token or different parameters change nothing. Deviates is never turned
into complies by anything but the spec's own clause; a missed deviation stays a flag.
"""
from __future__ import annotations

import os
import re

from .dedup import _conflict, _is_sub
from .schemas import Finding, Status

_CLAUSE = re.compile(r"where\s+the\s+text\b.{0,60}?\btable\s+(\d+(?:\.\d+)*).{0,120}?\bthe\s+(text|table)\s+governs", re.I | re.S)
_CLAUSE_B = re.compile(r"where\s+table\s+(\d+(?:\.\d+)*)\s+and\s+the\s+text\b.{0,120}?\bthe\s+(text|table)\s+governs", re.I | re.S)


def on() -> bool:
    return os.environ.get("SPECLOCK_PRECISION", "0") == "1"


def clause(spec_text: str) -> tuple[str, str] | None:
    """(table number, 'text'|'table') from the precedence clause, else None."""
    t = " ".join(spec_text.split())
    m = _CLAUSE.search(t) or _CLAUSE_B.search(t)
    return (m.group(1), m.group(2).lower()) if m else None


def page_text(pages) -> str:
    return "\n".join(ln.text for p in pages for ln in p.lines)


def _row(q: str) -> str:
    """Quote without the table row number in front and the data-sheet tag (DS-114) behind."""
    q = " ".join(q.lower().split())
    return re.sub(r"\s+ds-\d+$", "", re.sub(r"^\d+\s+", "", q))


def _sub_key(f: Finding):
    """The submittal line a row rates; a table row's quote carries a leading row number and may sit on another page."""
    s = next((s for s in f.sources if _is_sub(s)), None)
    return (s.doc, _row(s.quote)) if s else None


def _is_table(f: Finding, tok: str) -> bool:
    return f"-{tok}-" in f.requirement_id or f.requirement_id.endswith(f"-{tok}")


def scan_on() -> bool:
    return os.environ.get("SPECLOCK_SCAN_PRECISION", "0") == "1"


def _model_cleared(g: Finding) -> bool:
    """W39A: an unsure row the scan rule downgraded from the model's own complies (never a missing row)."""
    return g.status == Status.unsure and "Model said complies" in g.reason


def apply(findings: list[Finding], spec_text: str, scan: bool = False) -> tuple[list[Finding], list[dict]]:
    """scan=True (SPECLOCK_SCAN_PRECISION): the governing row may also be an unsure row that the scan rule made
    out of a model complies. The folded row keeps the governing row's status (unsure stays unsure; never complies)."""
    c = clause(spec_text)
    if not c:
        return findings, []
    tok, wins = c
    drop: dict[int, int] = {}
    for i, f in enumerate(findings):
        if f.status != Status.deviates or _sub_key(f) is None or (_is_table(f, tok) == (wins == "table")):
            continue  # only a deviates row from the NON-governing statement can fold
        for j, g in enumerate(findings):
            if ((g.status == Status.complies or (scan and _model_cleared(g))) and j != i and _sub_key(g) == _sub_key(f)
                    and _is_table(g, tok) == (wins == "table") and _conflict(f, g)):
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
            log.append({"kept": f.requirement_id, "folded": [m.requirement_id for m in mine], "governs": wins})
        out.append(f)
    return out, log
