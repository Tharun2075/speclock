"""Deterministic fail-safe guards run after the model verdicts (no extra model calls).

bracket (SPECLOCK_BRACKET=1): a spec quote with an option list "[a][b]" is read with every
option allowed, never option one first, unless the document itself marks one as chosen.
A "deviates" verdict whose submittal quote matches the distinctive words of one option but
not another depends on which option applies, so it becomes unsure and keeps both quotes.

units (SPECLOCK_UNITS=1): before a "complies" stands, every number in the spec quote and the
submittal quote is converted to one base unit per dimension (in/mm, lb/kg, psi/kPa, hp/kW,
gpm/L/s, ...). If a single-valued minimum, maximum or exact spec value is violated by all
same-dimension submittal values after conversion, the verdict becomes unsure (never
deviates: this check only removes confidence, it never adds a flag).
"""
from __future__ import annotations

import re
from typing import Optional

from .schemas import Finding, Requirement, Status

_W = re.compile(r"[a-z]+|\d+(?:\.\d+)?")
_STOP = {"the", "and", "for", "with", "shall", "must", "not", "are", "from", "that", "this", "each",
         "all", "any", "per", "type", "provide", "provided", "include", "including", "or", "of", "to",
         "in", "on", "by", "be", "as", "at", "an", "a", "is", "than", "less", "more", "minimum",
         "maximum", "rated", "rating"}


def _toks(s: str) -> set[str]:
    return {w for w in _W.findall((s or "").lower()) if w not in _STOP and (w[0].isdigit() or len(w) >= 3)}


def option_groups(quote: str) -> list[list[str]]:
    """Runs of two or more adjacent top-level bracket groups ("[a][b]", "[a] [b]", "[a] or [b]")."""
    groups, run, i, last_end = [], [], 0, -1
    while i < len(quote):
        if quote[i] == "[":
            d, j = 0, i
            while j < len(quote):
                d += {"[": 1, "]": -1}.get(quote[j], 0)
                if d == 0:
                    break
                j += 1
            if d != 0:
                break
            gap = quote[last_end + 1:i] if last_end >= 0 else None
            if run and gap is not None and not re.fullmatch(r"\s*(?:,|or|and/or|/)?\s*", gap):
                if len(run) > 1:
                    groups.append(run)
                run = []
            run.append(quote[i + 1:j])
            last_end, i = j, j + 1
            continue
        i += 1
    if len(run) > 1:
        groups.append(run)
    return groups


def bracket_split(f: Finding) -> Optional[str]:
    """Reason text when the verdict depends on which bracket option applies, else None."""
    if f.status not in (Status.deviates, Status.complies) or len(f.sources) < 2:
        return None
    sub = set()
    for s in f.sources[1:]:
        sub |= _toks(s.quote)
    for opts in option_groups(f.sources[0].quote):
        toks = [_toks(o) for o in opts]
        own = [t - set().union(*(u for k, u in enumerate(toks) if k != j)) for j, t in enumerate(toks)]
        hit = [j for j, o in enumerate(own) if o and o & sub]
        if hit and len(hit) < len(opts):
            shown = " | ".join(f"[{o.strip()}]" for o in opts)
            return (f"the spec lists options {shown}; the submittal matches option {hit[0] + 1}, so the "
                    "verdict depends on which option the project selected")
    return None


# unit -> (dimension, factor to the base unit)
_UNIT = {"v": ("V", 1), "vac": ("V", 1), "vdc": ("V", 1), "kv": ("V", 1e3), "a": ("A", 1), "amp": ("A", 1),
         "amps": ("A", 1), "ka": ("A", 1e3), "kaic": ("A", 1e3), "hz": ("Hz", 1), "va": ("VA", 1),
         "kva": ("VA", 1e3), "w": ("W", 1), "kw": ("W", 1e3), "hp": ("W", 745.7), "psi": ("Pa", 6894.76),
         "psig": ("Pa", 6894.76), "kpa": ("Pa", 1e3), "pa": ("Pa", 1), "bar": ("Pa", 1e5), "mm": ("m", 1e-3),
         "cm": ("m", 1e-2), "m": ("m", 1), "in": ("m", 0.0254), "inch": ("m", 0.0254), "inches": ("m", 0.0254),
         "ft": ("m", 0.3048), "feet": ("m", 0.3048), "lb": ("kg", 0.45359), "lbs": ("kg", 0.45359),
         "kg": ("kg", 1), "gpm": ("m3/s", 6.309e-5), "l/s": ("m3/s", 1e-3), "cfm": ("m3/s", 4.719e-4),
         "rpm": ("rpm", 1), "db": ("dB", 1), "dba": ("dB", 1), "%": ("%", 1), "percent": ("%", 1),
         "ms": ("s", 1e-3), "s": ("s", 1), "sec": ("s", 1), "btuh": ("W", 0.29307), "btu/h": ("W", 0.29307),
         "mbh": ("W", 293.07), "ton": ("W", 3516.85), "tons": ("W", 3516.85), "psf": ("Pa", 47.880),
         "kilopascal": ("Pa", 1e3), "kilopascals": ("Pa", 1e3), "fpm": ("m/s", 0.00508),
         "ft/min": ("m/s", 0.00508), "m/s": ("m/s", 1), "hour": ("s", 3600), "hours": ("s", 3600),
         "hrs": ("s", 3600), "day": ("s", 86400), "days": ("s", 86400), "month": ("s", 2629800),
         "months": ("s", 2629800), "year": ("s", 31557600), "years": ("s", 31557600)}
_NUM = re.compile(r"(\d[\d,]*(?:\.\d+)?)[\s-]*(kilopascals?|ft/min|m/s|psf|fpm|hours?|hrs|days?|months?|years?|kaic|kva|kv|ka|vac|vdc|va|v|amps?|a|hz|kw|w|hp|%|percent|psig|psi|"
                  r"kpa|pa|bar|mm|cm|m|inch(?:es)?|in|ft|feet|dba|db|lbs?|kg|gpm|l/s|cfm|rpm|ms|sec|s|btu/h|"
                  r"btuh|mbh|tons?|psf|kilopascals?|fpm|ft/min|m/s|hours?|hrs|days?|months?|years?)(?![a-z/])", re.I)
_MIN = re.compile(r"\b(minimum|min\.|at least|(not|no) (less|lower|smaller|lighter|thinner|shorter|narrower|weaker) than|or (greater|more|higher|larger|heavier|thicker|better))\b", re.I)
_MAX = re.compile(r"\b(maximum|max\.|not (to )?exceed|(not|no) (more|greater|larger|higher|heavier|thicker|longer) than|or (less|lower|smaller|lighter)|up to)\b", re.I)

# "on units below 35 kW": a scope condition, not a value the product must meet
_COND = re.compile(r"\b(below|above|under|over|less than|greater than|exceeding|smaller than|larger than)\b", re.I)
_RANGE = re.compile(r"\d[-\w%]*\s*(?:to|through|thru|-|\u2013|/|or|and)\s*\d|\bbetween\b", re.I)


def values(text: str) -> list[tuple[str, float]]:
    out = []
    for num, unit in _NUM.findall(text or ""):
        dim, k = _UNIT[unit.lower()]
        out.append((dim, float(num.replace(",", "")) * k))
    return out


def unit_conflict(req: Optional[Requirement], f: Finding) -> Optional[str]:
    """Reason text when a 'complies' verdict is contradicted by converted numbers, else None."""
    if f.status != Status.complies or len(f.sources) < 2:
        return None
    spec = f.sources[0].quote
    if _RANGE.search(spec):  # a range or list of sizes is not a single limit
        return None
    want = []
    for d, v in values(spec):  # dual units ("1.44 kPa 30 psf") are one value
        if not any(d == d2 and abs(v - v2) <= 0.02 * abs(v2) for d2, v2 in want):
            want.append((d, v))
    if len({d for d, _ in want}) != len(want):  # several values of one dimension: not a single limit
        want = [w for w in want if sum(d == w[0] for d, _ in want) == 1]
    got = values(" ".join(s.quote for s in f.sources[1:]))
    for dim, w in want:
        g = [v for d, v in got if d == dim]
        if not g or w == 0:
            continue
        lo, hi = bool(_MIN.search(spec)), bool(_MAX.search(spec))
        if not (lo or hi) and _COND.search(spec):
            continue
        if lo and not hi:
            bad = all(v < w * 0.995 for v in g)
        elif hi and not lo:
            bad = all(v > w * 1.005 for v in g)
        else:
            bad = all(abs(v - w) > 0.02 * abs(w) for v in g)
        if bad:
            return (f"unit check: the spec value and the submittal values ({dim}) do not agree after "
                    "conversion; an engineer must confirm the number")
    return None


def one_sided_limit(f: Finding) -> bool:
    """True when the spec quote states exactly one bound (minimum or maximum), so a failed conversion is a real breach."""
    spec = f.sources[0].quote
    return bool(_MIN.search(spec)) != bool(_MAX.search(spec))


# Wave 39C: "in. w.g." (inches of water) is a pressure, but _NUM reads "1.1 in. w.g." as 1.1 inches of length,
# so a Pa submittal against an in. w.g. limit was never compared. Own path, behind SPECLOCK_CLEAR_GUARD:
# only a 'complies' row can change, and only to unsure.
_WG = re.compile(r"(\d[\d,]*(?:\.\d+)?)\s*(?:in(?:ch(?:es)?)?\.?\s*(?:w\.?\s?[gc]\.?|of\s+water(?:\s+(?:gauge|column))?)"
                 r"|iwg|iwc)(?![a-z])", re.I)
_WG_PA = 249.09
_PA = re.compile(r"(\d[\d,]*(?:\.\d+)?)\s*(kpa|pa)(?![a-z])", re.I)


def _pressures(text: str) -> list[float]:
    out = [float(n.replace(",", "")) * _WG_PA for n in _WG.findall(text or "")]
    for n, u in _PA.findall(_WG.sub(" ", text or "")):
        out.append(float(n.replace(",", "")) * (1e3 if u.lower() == "kpa" else 1))
    return out


def clear_conflict(f: Finding) -> Optional[str]:
    """Reason text when a 'complies' row's own quotes break a one-sided pressure limit given in in. w.g., else None."""
    if f.status != Status.complies or len(f.sources) < 2:
        return None
    spec = f.sources[0].quote
    if _RANGE.search(spec) or not _WG.search(spec) or not one_sided_limit(f):
        return None
    lim = _pressures(spec)
    got = _pressures(" ".join(s.quote for s in f.sources[1:]))
    if len(lim) != 1 or not got:
        return None
    hi = bool(_MAX.search(spec))
    bad = all(v > lim[0] * 1.005 for v in got) if hi else all(v < lim[0] * 0.995 for v in got)
    if bad:
        return ("pressure check: the submitted value breaks the in. w.g. limit after conversion to Pa "
                "(1 in. w.g. = 249 Pa); an engineer must confirm the number")
    return None
