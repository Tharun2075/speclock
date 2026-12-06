"""Comply-evidence gate (SPECLOCK_COMPLY_GATE=1, default off: nothing here runs when off).

A `complies` row keeps that status only when its own evidence supports it. No model call; every step is
deterministic and a failed step can only turn a confident `complies` into `unsure` (or into `deviates` when
the numbers settle it), never the other way.
 1. Addendum: the last addendum item for the row's paragraph replaces the base value; the submittal is
    re-compared with the replaced limit (base min/max semantics).
 2. Numbers: spec and submittal quotes compared after unit conversion (adjudicate.decide). Outside the
    limit -> deviates. A submittal range with an unreadable low end ("-0 to 16") or a "[?]" -> unsure.
 3. Self-contradiction: the model's own reason says the limit is exceeded / not met / not assured -> unsure.
 4. Weak evidence: confidence below COMPLY_MIN_CONF -> unsure.
Rows that pass every step are returned unchanged. Citations are re-verified for any changed row.
"""
from __future__ import annotations

import os
import re
from typing import Any, Optional

from . import adjudicate, citations
from .guards import values
from .schemas import Finding, Requirement, Source, Status

COMPLY_MIN_CONF = float(os.environ.get("SPECLOCK_COMPLY_MIN_CONF", "0.7"))
_SPLIT = re.compile(r"\bItem\s+\d+\.\s*")
_ITEM = re.compile(r"Paragraph\s+([\w.]+?)\s*\([^)]*\)\s*:\s*delete\s+the\s+value\s+(.+?)(?:\s+stated\s+in\s+Addendum\s+No\.?\s*\d+)?\s+and\s+substitute\s+(.+?)\s*\.?\s*$", re.I | re.S)
_ADDENDUM = re.compile(r"ADDENDUM\s+NO\.?\s*(\d+)\s*[-\u2013]")
_BAD_RANGE = re.compile(r"(?:^|[\s(])[-\u2013\u2014]\s*0*(?:\.0+)?\s*(?:to|through|thru|-|\u2013)\s*\d", re.I)
# the model's own reason says the limit is broken; "meets or exceeds" is a pass, so those phrases are removed first
_PASSING = re.compile(r"\b(?:meets?|satisf\w+|and|or)\s+(?:or\s+)?exceeds?\b|\bexceeds?\s+the\s+(?:minimum|required|specified\s+minimum)|\bnot\s+less\s+than\b", re.I)
_CONTRA = re.compile(r"\b(exceeds?\s+(?:the\s+)?(?:max\w*|limit|allow\w*|upper)|exceeded|fails?|failed|does\s+not\s+meet|doesn.t\s+meet|"
                     r"not\s+assured|not\s+met|falls?\s+below|below\s+the\s+(?:minimum|limit|required)|above\s+the\s+(?:maximum|limit)|"
                     r"violat\w+|non-?compliant|cannot\s+be\s+confirmed|not\s+guaranteed|rather\s+than)\b", re.I)


def on() -> bool:
    return os.environ.get("SPECLOCK_COMPLY_GATE") == "1"


def addendum_items(spec_index: citations.PageIndex) -> dict[str, list[tuple[int, str, str, str, int]]]:
    """paragraph -> [(addendum no, deleted value, new value, span text, page)], from every spec page."""
    out: dict[str, list] = {}
    for (doc, page), text in sorted(spec_index.items(), key=lambda kv: (str(kv[0][0]), kv[0][1])):
        parts = _ADDENDUM.split(text)
        # parts: [before, no, body, no, body ...]
        for k in range(1, len(parts) - 1, 2):
            for chunk in _SPLIT.split(parts[k + 1])[1:]:
                chunk = re.sub(r"\s+", " ", chunk.split("SYNTHETIC SAMPLE")[0]).strip()
                m = _ITEM.search(chunk)
                if m:
                    out.setdefault(m.group(1).rstrip("."), []).append(
                        (int(parts[k]), m.group(2).strip(), m.group(3).strip(), m.group(0).strip(), page))
    return out


def _para(f: Finding) -> str:
    bits = f.requirement_id.split("-")
    return bits[1].rstrip(".") if len(bits) >= 3 else ""


def _key(f: Finding) -> str:
    return re.sub(r"\s+", " ", f.sources[1].quote).strip().lower() if len(f.sources) > 1 else ""


def _sub_quote(f: Finding, sub_doc: str) -> str:
    return " ".join(s.quote for s in f.sources[1:] if s.doc == sub_doc) or " ".join(s.quote for s in f.sources[1:])


def _compare(mode: Optional[str], new_val: tuple[str, float], sub_q: str) -> Optional[bool]:
    """True = within the limit, False = outside, None = cannot say."""
    dim, w = new_val
    got = adjudicate.submitted(dim, sub_q)
    if not got or not w or mode is None:
        return None
    lo, hi = got
    tol = 0.005 * abs(w)
    if mode == "min":
        return True if lo >= w - tol else (False if hi < w - tol else None)
    if mode == "max":
        return True if hi <= w + tol else (False if lo > w + tol else None)
    if lo >= w * 0.98 and hi <= w * 1.02:
        return True
    return False if (hi < w * 0.98 or lo > w * 1.02) else None


_PARAM = re.compile(r"^\s*(?:[\d.]+[A-Z]?\.?\s+)?(.+?)\s+(?:shall|minimum|maximum|max\b|min\b|not\b|no\s+(?:more|less)|at\s+least)", re.I)


def other_spec_values(spec_q: str, spec_index: citations.PageIndex) -> bool:
    """True when another spec line names the same parameter with a different value (e.g. a precedence table): the
    base paragraph alone does not decide, so the number step must not flag it."""
    m = _PARAM.match(spec_q or "")
    if not m or len(m.group(1)) < 6:
        return False
    key = re.sub(r"\s+", " ", m.group(1)).strip().lower()
    mine = re.sub(r"\s+", " ", spec_q).strip().lower()
    for text in spec_index.values():
        for line in re.split(r"\n+", text):
            ln = re.sub(r"\s+", " ", line).strip().lower()
            if key in ln and values(ln) and mine not in ln and ln not in mine:
                return True
    return False


def judge_row(f: Finding, sub_doc: str, items: dict, spec_index: Optional[citations.PageIndex] = None) -> tuple[Optional[Status], str, Optional[Source]]:
    """(new status, why, extra spec source) for one complies row; (None, '', None) = leave it."""
    spec_q = f.sources[0].quote
    sub_q = _sub_quote(f, sub_doc)
    if adjudicate.UNREAD in sub_q or adjudicate.UNREAD in spec_q:
        return Status.unsure, "gate: a value in the evidence is unreadable ([?])", None
    mode = adjudicate._mode(spec_q)
    # 1. addendum chain for this paragraph
    chain = sorted(items.get(_para(f), []))
    if chain:
        no, _old, new, span, page = chain[-1]
        nv = values(new)
        if len(nv) == 1 and mode:
            ok = _compare(mode, nv[0], sub_q)
            src = Source(doc=f.sources[0].doc, page=page, quote=span)
            if ok is False:
                return Status.deviates, f"gate: Addendum No. {no} replaces the limit with {new}; the submittal value is outside it", src
            if ok is None:
                return Status.unsure, f"gate: Addendum No. {no} changes this limit to {new} and the submittal value could not be compared", src
            if ok:
                return None, "", None
        else:
            return Status.unsure, f"gate: an addendum changes this limit ({new}) and it could not be applied", Source(doc=f.sources[0].doc, page=page, quote=span)
    # 2. numbers
    d = adjudicate.decide(spec_q, sub_q, [])
    if d and d[0] == Status.deviates and spec_index and other_spec_values(spec_q, spec_index):
        d = None  # another spec statement (table) may govern: leave the model's reading, the weak-evidence steps still apply
    if d and d[0] == Status.deviates:
        return Status.deviates, d[1], None
    if _BAD_RANGE.search(sub_q) and mode in ("min", "max"):
        return Status.unsure, "gate: the submitted range starts with an unreadable or negative low end, so the limit is not shown to be met", None
    # 3. the model's own reason contradicts its verdict
    if _CONTRA.search(_PASSING.sub(" ", f.reason or "")):
        return Status.unsure, "gate: the explanation says the limit is exceeded or not assured", None
    # 4. weak evidence
    if f.confidence is not None and f.confidence < COMPLY_MIN_CONF:
        return Status.unsure, f"gate: confidence {f.confidence} is below {COMPLY_MIN_CONF} for a clear", None
    return None, "", None


def apply(requirements: list[Requirement], findings: list[Finding], sub_doc: str, index: citations.PageIndex,
          spec_index: Optional[citations.PageIndex] = None, audit: Optional[list[dict]] = None) -> list[Finding]:
    from .compliance import handoff, unsure_finding
    items = addendum_items(spec_index or {})
    reqs = {r.id: r for r in requirements}
    out = []
    # one flag per submittal row: a gate flag whose submittal quote another deviates row already carries is a duplicate
    flagged = {_key(f) for f in findings if f.status == Status.deviates and len(f.sources) > 1}
    for i, f in enumerate(findings):
        if f.status != Status.complies or len(f.sources) < 2:
            out.append(f)
            continue
        status, why, extra = judge_row(f, sub_doc, items, spec_index)
        if status is None:
            out.append(f)
            continue
        req = reqs.get(f.requirement_id)
        srcs = ([f.sources[0]] if extra is None else [f.sources[0], extra]) + f.sources[1:]
        if status == Status.deviates:
            if _key(f) in flagged:
                status, why = Status.unsure, why + " (the same submittal row is already flagged by another requirement)"
        if status == Status.deviates:
            flagged.add(_key(f))
            nf = Finding(requirement_id=f.requirement_id, status=status, confidence=0.8,
                         reason=f"{why}. Earlier: {f.reason}"[:1000], sources=srcs, handoff=None)
            if citations.verify([nf], index).dropped:  # fail closed: never a flag we cannot cite
                status = Status.unsure
        if status == Status.unsure:
            nf = (unsure_finding(req, f"{why}. Model said complies: {f.reason}"[:1000], f.sources[1:]) if req is not None else
                  Finding(requirement_id=f.requirement_id, status=Status.unsure, confidence=0.5,
                          reason=f"{why}. Model said complies: {f.reason}"[:1000], sources=f.sources, handoff=handoff(why)))
        if audit is not None and i < len(audit):
            audit[i]["gate"] = why
            audit[i]["decided"] = f"{nf.status.value} (comply gate, was complies)"
        out.append(nf)
    return out
