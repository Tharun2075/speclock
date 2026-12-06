"""Typed min/max/range constraint with a deterministic comparison (W30B, SPECLOCK_RANGES=1, default off).

A spec bound ("not less than 10 kA", "shall not exceed 40 C", "between 5 and 9 psi") is parsed into a Constraint;
a submittal value or range ("8 to 12 kA", "10-14 kA", "10 kA") is parsed into an Interval. compare() says
violates / ok / unsure. Units reuse compliance._UNIT; a missing or different unit dimension returns unsure,
never a verdict. Only a violation the numbers prove flips a finding (see range_flags)."""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Optional

from . import compliance
from .schemas import Finding, Requirement, Status

_N = r"(\d[\d,]*(?:\.\d+)?)"
_U = compliance._NUM.pattern.split(r"\s*(", 1)[1].rsplit(r")\b", 1)[0]
_UNITS = r"(" + _U + r")"
_RANGE = re.compile(_N + r"\s*(?:" + _UNITS + r")?\s*(?:to|through|thru|-|–|—)\s*" + _N + r"\s*" + _UNITS + r"\b", re.I)
_BETWEEN = re.compile(r"between\s+" + _N + r"\s*" + _UNITS + r"?\s+and\s+" + _N + r"\s*" + _UNITS + r"\b", re.I)
_TOL = re.compile(_N + r"\s*" + _UNITS + r"?\s*(?:±|\+/-|plus or minus)\s*" + _N + r"\s*(%|" + _U + r")?", re.I)


@dataclass(frozen=True)
class Constraint:
    kind: str                      # min | max | range | exact | tolerance
    dim: str
    lo: Optional[float] = None
    hi: Optional[float] = None
    lo_incl: bool = True
    hi_incl: bool = True


@dataclass(frozen=True)
class Interval:
    dim: Optional[str]
    lo: float
    hi: float


def _val(num: str, unit: Optional[str]) -> tuple[Optional[str], float]:
    x = float(num.replace(",", ""))
    if not unit:
        return None, x
    dim, k = compliance._UNIT[unit.lower()]
    return dim, x * k


def parse_interval(text: str) -> Optional[Interval]:
    """First range ("A to B unit") or single value in text. A range whose two units differ in dimension: None."""
    m = _RANGE.search(text or "")
    if m:
        d2, b = _val(m.group(3), m.group(4))
        d1, a = _val(m.group(1), m.group(2) or m.group(4))
        if d1 != d2 or d2 is None:
            return None
        return Interval(d2, min(a, b), max(a, b))
    vals = compliance._values(text or "")
    if len(vals) == 1:
        return Interval(vals[0][0], vals[0][1], vals[0][1])
    return None


def parse_constraint(req: Requirement) -> Optional[Constraint]:
    """Typed bound from a requirement; None unless exactly one numeric fact (or one range) is stated."""
    text = req.text or ""
    m = _BETWEEN.search(text) or _RANGE.search(text)
    if m:
        iv = parse_interval(m.group(0))
        return Constraint("range", iv.dim, iv.lo, iv.hi) if iv else None
    t = _TOL.search(text)
    if t:
        d, c = _val(t.group(1), t.group(2) or t.group(4))
        _, w = _val(t.group(3), t.group(4) or t.group(2))
        if t.group(4) == "%":
            w = c * w / 100.0
        return Constraint("tolerance", d, c - w, c + w) if d else None
    rv = compliance._values(f"{req.value or ''} {req.unit or ''}") or compliance._values(text)
    if len(set(rv)) != 1:
        return None
    dim, x = rv[0]
    lo, hi = bool(compliance._MIN.search(text)), bool(compliance._MAX.search(text))
    if lo and not hi:
        return Constraint("min", dim, lo=x)
    if hi and not lo:
        return Constraint("max", dim, hi=x)
    return Constraint("exact", dim, lo=x, hi=x)


def compare(c: Constraint, iv: Optional[Interval]) -> str:
    """violates | ok | unsure. The submitted interval must lie wholly inside the allowed one to be ok;
    any part outside is a violation; unknown or mismatched units are unsure."""
    if iv is None or iv.dim is None or iv.dim != c.dim:
        return "unsure"
    eps = 1e-9 * max(1.0, abs(iv.lo), abs(iv.hi))
    if c.kind == "exact":
        tol = 0.01 * abs(c.lo)
        return "ok" if abs(iv.lo - c.lo) <= tol and abs(iv.hi - c.lo) <= tol else "violates"
    if c.lo is not None and iv.lo < c.lo - eps:
        return "violates"
    if c.hi is not None and iv.hi > c.hi + eps:
        return "violates"
    return "ok"


def range_flags(requirements: list[Requirement], findings: list[Finding], audit: list[dict]) -> list[Finding]:
    """Turn complies/unsure into deviates only when the submittal quote names the requirement's parameter and
    the numbers prove a violation of a min / max / range / tolerance bound. Never turns a deviation off."""
    by_id = {r.id: r for r in requirements}
    out = list(findings)
    for i, f in enumerate(findings):
        req = by_id.get(f.requirement_id)
        if req is None or f.status not in (Status.complies, Status.unsure):
            continue
        c = parse_constraint(req)
        if c is None or c.kind == "exact":
            continue
        words = set(re.findall(r"[a-z]{3,}", (req.parameter or "").lower()))
        sub = next((s for s in f.sources if s.doc not in {x.doc for x in req.sources}), None)
        if sub is None or not words or sum(w in sub.quote.lower() for w in words) * 2 < len(words):
            continue
        if compare(c, parse_interval(sub.quote)) == "violates":
            out[i] = f.model_copy(update={"status": Status.deviates, "confidence": max(f.confidence, 0.8),
                                          "handoff": None,
                                          "reason": f"Submitted range outside the {c.kind} bound in the specification: "
                                                    f"{sub.quote[:160]}"})
            if i < len(audit):
                audit[i]["decided"] = f"deviates (range check, was {f.status.value})"
    return out
