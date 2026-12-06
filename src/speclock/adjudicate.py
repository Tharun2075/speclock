"""Adjudication of rows left unsure (SPECLOCK_ADJUDICATE=1, default off: nothing here runs when off).

Step 1 (deterministic, no model): when the spec quote and a submittal quote both carry numbers with units,
convert to one base unit, apply min / max / equals semantics (an addendum "delete the value X and substitute
Y" takes its semantics from the base paragraph it amends) and decide deviates or complies. A "[?]" (unread
number), a missing unit, an ambiguous range or an unclear limit stays unsure. A row with no submittal quote
gets the one submittal line that names the same parameter, when there is exactly one such line.
Step 2 (model, only for what remains): a second call sees only the two quoted passages and answers
deviates / complies / unsure. Both quotes must be on their pages; the citation verifier fails closed.
"""
from __future__ import annotations

import os
import re
from typing import Any, Optional

from . import citations, config, llm
from .guards import _COND, _MAX, _MIN, _RANGE, _toks, values
from .schemas import Finding, Requirement, Source, Status

UNREAD = "[?]"
_ADD = re.compile(r"delete\s+(?:the\s+value\s+)?(.+?)\s+and\s+substitute\s+(.+?)[.;]?\s*$", re.I)
_PARA = re.compile(r"Paragraph\s+([\w.]+?)\s*\(", re.I)
_RNG = re.compile(r"(\d[\d,]*(?:\.\d+)?)\s*(?:to|through|thru|-|–)\s*(\d[\d,]*(?:\.\d+)?)\s*([a-z%/]+)", re.I)


def on() -> bool:
    return os.environ.get("SPECLOCK_ADJUDICATE") == "1"


def _mode(text: str) -> Optional[str]:
    lo, hi = bool(_MIN.search(text)), bool(_MAX.search(text))
    if lo != hi:
        return "min" if lo else "max"
    if lo and hi:
        return None
    return "eq" if re.search(r"\b(shall be|equal|exactly|rated|of)\b", text, re.I) else None


def limit(spec_quote: str, requirements: list[Requirement]) -> Optional[tuple[str, float, str]]:
    """(dimension, base value, mode) the spec quote sets, else None."""
    q = spec_quote or ""
    m = _ADD.search(q.split("):", 1)[-1].strip()) if "delete" in q.lower() else None
    if m:
        new = values(m.group(2))
        if len(new) != 1:
            return None
        mode = None
        p = _PARA.search(q)
        if p:
            for r in requirements:
                if (r.paragraph or "").strip().rstrip(".") == p.group(1).rstrip(".") and "delete" not in r.text.lower():
                    mode = _mode(r.text)
                    break
        mode = mode or _mode(q.replace(m.group(0), ""))
        return (new[0][0], new[0][1], mode) if mode else None
    if _RANGE.search(q) or (_COND.search(q) and not (_MIN.search(q) or _MAX.search(q))):
        return None
    vs = []
    for d, v in values(q):
        if not any(d == d2 and abs(v - v2) <= 0.02 * abs(v2) for d2, v2 in vs):
            vs.append((d, v))
    if len(vs) != 1:
        return None
    mode = _mode(q)
    return (vs[0][0], vs[0][1], mode) if mode else None


def submitted(dim: str, quote: str) -> Optional[tuple[float, float]]:
    """(low, high) of the submitted value in `dim`: one value (dual units agree) or one stated range."""
    from .guards import _UNIT
    rs = [(float(a.replace(",", "")), float(b.replace(",", "")), u.lower()) for a, b, u in _RNG.findall(quote)]
    rs = [(a, b, u) for a, b, u in rs if u in _UNIT and _UNIT[u][0] == dim]
    if len(rs) > 1:
        return None
    if rs:
        a, b, u = rs[0]
        k = _UNIT[u][1]
        return min(a, b) * k, max(a, b) * k
    vs = [v for d, v in values(quote) if d == dim]
    if not vs or max(vs) - min(vs) > 0.02 * max(vs):
        return None
    return vs[0], vs[0]


def decide(spec_quote: str, sub_quote: str, requirements: list[Requirement]) -> Optional[tuple[Status, str]]:
    """Deterministic verdict, or None when the numbers cannot settle it."""
    if UNREAD in spec_quote or UNREAD in sub_quote:
        return None
    lim = limit(spec_quote, requirements)
    if not lim:
        return None
    dim, w, mode = lim
    got = submitted(dim, sub_quote)
    if not got or w == 0:
        return None
    lo, hi = got
    tol = 0.005 * abs(w)
    if mode == "min":
        ok, bad = lo >= w - tol, hi < w - tol
    elif mode == "max":
        ok, bad = hi <= w + tol, lo > w + tol
    else:
        ok = lo >= w * 0.98 and hi <= w * 1.02
        bad = hi < w * 0.98 or lo > w * 1.02
    if bad:
        return Status.deviates, f"number check ({mode}): the submittal value is outside the specified limit after unit conversion"
    if ok:
        return Status.complies, f"number check ({mode}): the submittal value meets the specified limit after unit conversion"
    return None


def find_line(req: Requirement, sub_index: citations.PageIndex, spec_quote: str) -> Optional[Source]:
    """The single submittal line naming the requirement's parameter with a same-dimension number, else None."""
    lim = limit(spec_quote, [])
    dim = lim[0] if lim else None
    if dim is None:
        vs = values(spec_quote)
        dim = vs[0][0] if vs else None
    param = _toks(req.parameter or "")
    if not dim or len(param) < 1:
        return None
    hits = []
    for (doc, page), text in sub_index.items():
        for line in text.splitlines():
            line = line.strip()
            if _toks(line) >= param and any(d == dim for d, _ in values(line)) and UNREAD not in line:
                hits.append(Source(doc=doc, page=page, quote=line))
    return hits[0] if len(hits) == 1 else None


MODEL_SYSTEM = """You compare one specification passage with one submittal passage, using only those two passages.
Decide whether the submittal violates the specification for the same item and property.
Use the passages' own limits (minimum, maximum, exact), units (convert exactly), scope and
selected options. Never use outside knowledge and never infer from silence.
Answer with reasons first, then a last line exactly `VERDICT: deviates`, `VERDICT: complies` or `VERDICT: unsure`.
Unsure when they concern different items, a number is unreadable, or the passages are not enough."""


def model_verdict(req: Requirement, spec_q: str, sub_q: str, model: Optional[str], usage: Any) -> Optional[str]:
    user = f"Requirement: {req.text}\nSpecification passage: {spec_q}\nSubmittal passage: {sub_q}"
    try:
        text, u = llm.complete_text(MODEL_SYSTEM, user, model=model or config.MAIN_MODEL, max_tokens=1500)
    except Exception:
        return None  # fail closed: the row stays unsure
    if usage is not None and u is not None:
        usage.add(u) if hasattr(usage, "add") else None
    for line in reversed((text or "").strip().splitlines()):
        m = re.search(r"VERDICT\s*:\s*\**\s*(deviates|complies|unsure)", line, re.I)
        if m:
            return m.group(1).lower()
    return None


def apply(requirements: list[Requirement], findings: list[Finding], sub_doc: str, index: citations.PageIndex,
          sub_index: citations.PageIndex, usage: Any = None, audit: Optional[list[dict]] = None,
          model: Optional[str] = None) -> list[Finding]:
    reqs = {r.id: r for r in requirements}
    out = []
    for i, f in enumerate(findings):
        req = reqs.get(f.requirement_id)
        if f.status != Status.unsure or req is None or not f.sources:
            out.append(f)
            continue
        spec_q = f.sources[0].quote
        subs = [s for s in f.sources[1:] if s.doc == sub_doc]
        if not subs:
            line = find_line(req, sub_index, spec_q)
            subs = [line] if line else []
        if not subs:
            out.append(f)
            continue
        sub_q = " ".join(s.quote for s in subs)
        verdict, how = decide(spec_q, sub_q, requirements), "numbers"
        if verdict is None and UNREAD not in spec_q + sub_q:
            m = model_verdict(req, spec_q, sub_q, model, usage)
            verdict, how = ((Status(m), f"model, quotes only") if m == "deviates" else None), "model"  # a model "complies" never drops a hand-off
        if not verdict:
            out.append(f)
            continue
        status, why = verdict
        nf = Finding(requirement_id=f.requirement_id, status=status, confidence=0.8 if how == "numbers" else 0.7,
                     reason=f"{why}. Earlier: {f.reason}"[:1000], sources=[f.sources[0]] + subs, handoff=None)
        if citations.verify([nf], index).dropped:  # fail closed
            out.append(f)
            continue
        if audit is not None and i < len(audit):
            audit[i]["adjudicated"] = f"{status.value} ({how})"
            audit[i]["decided"] = f"{status.value} (adjudicated, {how})"
        out.append(nf)
    return out
