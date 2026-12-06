"""Deterministic precision bundle (Wave 20B). No model calls. Each part has its own flag, default OFF.

SPECLOCK_DEDUP=1         reporting-layer merge. Findings with the same verdict, the same normalized
                         requirement value, the same applicability scope and the same bracket-option text,
                         that rest on at least one identical submittal quote, become one reported finding.
                         The merged finding keeps every distinct quote and location (spec and submittal).
                         The raw findings are never changed and stay in the output beside the merged list.
SPECLOCK_OPTION_GUARD=1  a "deviates" whose required value sits only inside bracketed spec options
                         ("[1800RPM] [_____]", "[50][_____] ms") rests on an option nobody selected, so it
                         becomes unsure with a hand-off. A requirement worded "selected ..." over an option
                         list is an ambiguous selection and also becomes unsure. Never a confident verdict.
SPECLOCK_ALIGN_GUARD=1   a "deviates" or "complies" must align exactly to its requirement: the id must be a
                         requirement of this check, its spec citation must be that requirement's own source,
                         and every number in the required value must appear in that requirement (text or
                         spec quote). A mismatch becomes unsure with a hand-off.

Unsure findings are review items for a person, never a verdict. Sources are kept unchanged.
"""
from __future__ import annotations

import os
import re
from typing import Optional

from .confidence import UNSURE_CAP, handoff
from .schemas import Finding, Requirement, Source, Status

FLAGS = ("SPECLOCK_DEDUP", "SPECLOCK_OPTION_GUARD", "SPECLOCK_ALIGN_GUARD")


def on(flag: str) -> bool:
    return os.environ.get(flag, "0") == "1"


_NUMRE = re.compile(r"\d[\d,]*(?:\.\d+)?")
_WORD = re.compile(r"[a-z]+")
_STOP = {"the", "and", "for", "with", "shall", "must", "not", "are", "from", "that", "this", "each", "all", "any",
         "per", "type", "provide", "provided", "include", "including", "than", "less", "more", "minimum", "maximum",
         "requires", "required", "require", "or", "of", "to", "in", "on", "by", "be", "as", "at", "an", "a", "is"}
_SCOPE = re.compile(r"\b(for|when|where|if|unless|under|below|above|over|during|on units|except)\b\s+([^,;()]+)", re.I)
_REQ = re.compile(r"requires\s+(.*?)(?:,\s*submittal states\b|$)", re.I | re.S)
_MEETS = re.compile(r"\bmeets\s+(.*?)(?:;|\s\(|$)", re.I | re.S)


def _num(s: str) -> str:
    s = s.replace(",", "").lstrip("0") or "0"
    s = "0" + s if s.startswith(".") else s
    return s.rstrip("0").rstrip(".") if "." in s else s


_NUMWORD = {"one": "1", "two": "2", "three": "3", "four": "4", "five": "5", "six": "6", "seven": "7",
            "eight": "8", "nine": "9", "ten": "10", "twelve": "12", "single": "1", "double": "2", "twice": "2"}
_NUMWORD_RE = re.compile(r"\b(" + "|".join(_NUMWORD) + r")\b", re.I)


def numbers(text: str) -> set[str]:
    """Numbers in a text, normalized (commas, leading zeros, trailing decimal zeros); number words count."""
    return {_num(m) for m in _NUMRE.findall(text or "")} | {_NUMWORD[w.lower()] for w in _NUMWORD_RE.findall(text or "")}


def words(text: str) -> set[str]:
    return {w for w in _WORD.findall((text or "").lower()) if len(w) >= 3 and w not in _STOP}


def required_value(f: Finding) -> Optional[str]:
    """The required value the verdict was decided on ("requires X" / "meets X" in the reason), else None."""
    first = f.reason or ""
    m = _REQ.search(first) if f.status == Status.deviates else _MEETS.search(first)
    return m.group(1).strip() if m else None


def _spec_doc(f: Finding) -> str:
    return f.sources[0].doc if f.sources else ""


def spec_quotes(f: Finding) -> list[str]:
    d = _spec_doc(f)
    return [s.quote for s in f.sources if s.doc == d]


def submittal_quotes(f: Finding) -> list[str]:
    d = _spec_doc(f)
    return [s.quote for s in f.sources if s.doc != d]


def _qkey(q: str) -> str:
    return " ".join(sorted(re.findall(r"[a-z0-9]+", q.lower())))


def brackets(text: str) -> list[str]:
    return [b.strip().lower() for b in re.findall(r"\[([^\[\]]*)\]", text or "")]


def outside_brackets(text: str) -> str:
    return re.sub(r"\[[^\[\]]*\]", " ", text or "")


def scope(value: str) -> tuple[str, ...]:
    return tuple(sorted(f"{a.lower()} {' '.join(sorted(words(b) | numbers(b)))}" for a, b in _SCOPE.findall(value or "")))


def norm_requirement(f: Finding) -> Optional[tuple]:
    """Normalized requirement value: its numbers when it has any, else its content words. None = unknown."""
    v = required_value(f)
    if not v:
        return None
    n = numbers(v)
    return ("n", tuple(sorted(n))) if n else ("w", tuple(sorted(words(v))))


def _demote(f: Finding, why: str) -> Finding:
    reason = f"{why}. Model said {f.status.value}: {f.reason}"[:1000]
    return Finding(requirement_id=f.requirement_id, status=Status.unsure,
                   confidence=min(f.confidence, UNSURE_CAP), reason=reason, sources=list(f.sources),
                   handoff=handoff(why))


# --------------------------------------------------------------------------- option guard
def option_reason(f: Finding, req: Optional[Requirement] = None) -> Optional[str]:
    """Reason text when a deviates verdict rests only on a bracketed option that is not selected, else None.
    It fires only when (1) the required value is found only inside bracketed options, or the requirement is
    worded "selected ...", AND (2) the submittal matches one of the listed options, so the verdict depends on
    which option the project selected. A value that violates every listed option keeps its verdict."""
    if f.status != Status.deviates:
        return None
    spec = " ".join(spec_quotes(f))
    opts = [b for b in brackets(spec) if re.search(r"[a-z0-9]", b)]
    if not opts:
        return None
    v = required_value(f) or ""
    rtext = (req.text if req else "") or ""
    inside_n = set().union(*(numbers(b) for b in opts))
    outside_n = numbers(outside_brackets(spec))
    inside_w = set().union(*(words(b) for b in opts))
    outside_w = words(outside_brackets(spec))
    n, w = numbers(v), words(v)
    gn, gw = n & (inside_n | outside_n), w & (inside_w | outside_w)
    if re.search(r"\bselected\b", v + " " + rtext, re.I):
        option_only = True
    elif n:
        option_only = bool(gn) and gn <= inside_n and not gn & outside_n
    else:
        option_only = bool(gw) and gw <= inside_w and not gw & outside_w
    if not option_only:
        return None
    sub = " ".join(submittal_quotes(f))
    sub_n, sub_w = numbers(sub), words(sub)
    hits = []
    for k, b in enumerate(opts):
        own_w = words(b) - set().union(*(words(o) for j, o in enumerate(opts) if j != k)) - outside_w
        if (numbers(b) and numbers(b) <= sub_n) or (own_w and own_w <= sub_w):
            hits.append(b)
    if not hits:
        return None
    return ("option guard: the requirement rests on bracketed spec options "
            f"({' | '.join('[' + b + ']' for b in opts)}) and the submittal matches option [{hits[0]}]; "
            "no selected option is stated, so an engineer must confirm which applies")


def option_guard(findings: list[Finding], reqs: dict[str, Requirement]) -> list[Finding]:
    out = []
    for f in findings:
        why = option_reason(f, reqs.get(f.requirement_id))
        out.append(_demote(f, why) if why else f)
    return out


# --------------------------------------------------------------------------- alignment guard
ALIGN_CITED = True   # the cited spec quote itself must show at least one number of the required value
def align_reason(f: Finding, req: Optional[Requirement], known: bool = True) -> Optional[str]:
    if f.status not in (Status.deviates, Status.complies):
        return None
    if req is None:
        return ("alignment guard: the finding's requirement id is not a requirement of this check" if known else None)
    if not str(f.requirement_id).startswith(str(req.section)) or not (req.paragraph and f"-{req.paragraph}-" in f"{f.requirement_id}-"):
        return "alignment guard: requirement id does not match its section and paragraph"
    own = {_qkey(s.quote) for s in req.sources}
    if req.sources and not ({_qkey(q) for q in spec_quotes(f)} & own):
        return "alignment guard: the spec citation is not this requirement's own source"
    v = required_value(f)
    if v:
        base = " ".join([req.text or "", req.value or "", *(s.quote for s in req.sources), *spec_quotes(f)])
        miss = numbers(v) - numbers(base)
        if miss:
            return ("alignment guard: required value " + ", ".join(sorted(miss)) + f" is not in requirement "
                    f"{req.id}; the verdict may belong to another clause")
        if ALIGN_CITED and f.status == Status.deviates:
            cited = numbers(" ".join(spec_quotes(f)))
            miss = numbers(v) - cited
            if numbers(v) and miss == numbers(v):
                return ("alignment guard: the cited spec text does not show the required value "
                        + ", ".join(sorted(miss)) + "; the clause behind the verdict must be confirmed")
    return None


def align_guard(findings: list[Finding], reqs: dict[str, Requirement]) -> list[Finding]:
    known = bool(reqs)
    out = []
    for f in findings:
        why = align_reason(f, reqs.get(f.requirement_id), known)
        out.append(_demote(f, why) if why else f)
    return out


# --------------------------------------------------------------------------- reporting-layer merge
def merge_key(f: Finding) -> Optional[tuple]:
    if f.status not in (Status.deviates, Status.complies):
        return None
    nr = norm_requirement(f)
    if nr is None or nr == ("w", ()) or not submittal_quotes(f):
        return None
    spec = " ".join(spec_quotes(f))
    return (f.status.value, nr, scope(required_value(f) or ""), tuple(brackets(spec)))


def dedup(findings: list[Finding]) -> tuple[list[Finding], list[dict]]:
    """Return (reported findings, merge records). The input list is not modified."""
    keys = [merge_key(f) for f in findings]
    parent = list(range(len(findings)))

    def root(i: int) -> int:
        while parent[i] != i:
            i = parent[i]
        return i
    for i in range(len(findings)):
        for j in range(i):
            if keys[i] is None or keys[i] != keys[j]:
                continue
            if {_qkey(q) for q in submittal_quotes(findings[i])} & {_qkey(q) for q in submittal_quotes(findings[j])}:
                parent[root(i)] = root(j)
    groups: dict[int, list[int]] = {}
    for i in range(len(findings)):
        groups.setdefault(root(i), []).append(i)
    out, merges = [], []
    for i in range(len(findings)):
        g = groups.get(i)
        if g is None:
            continue
        if len(g) == 1:
            out.append(findings[i])
            continue
        rep = max(g, key=lambda k: (findings[k].confidence, -k))
        r = findings[rep]
        seen, srcs = set(), []
        for k in [rep] + [k for k in g if k != rep]:
            for s in findings[k].sources:
                key = (s.doc, s.page, s.quote)
                if key not in seen:
                    seen.add(key)
                    srcs.append(Source(doc=s.doc, page=s.page, quote=s.quote))
        others = [findings[k].requirement_id for k in g if k != rep]
        out.append(Finding(requirement_id=r.requirement_id, status=r.status, confidence=r.confidence,
                           reason=f"{r.reason} [merged report: the same requirement value is restated in "
                                  f"{', '.join(others)}; same verdict, same submittal evidence]",
                           sources=srcs, handoff=r.handoff))
        merges.append({"kept": r.requirement_id, "merged": others, "raw_index": g})
    return out, merges


# --------------------------------------------------------------------------- one entry point
def apply(findings: list[Finding], requirements: Optional[list[Requirement]] = None,
          dedup_on: Optional[bool] = None, option_on: Optional[bool] = None,
          align_on: Optional[bool] = None) -> dict:
    """Apply the enabled flags in a fixed order: guards first, then the reporting merge.
    Returns {"findings": reported, "raw_findings": findings as given, "merges": [...], "flags": {...}}."""
    reqs = {r.id: r for r in (requirements or [])}
    flags = {"SPECLOCK_OPTION_GUARD": on("SPECLOCK_OPTION_GUARD") if option_on is None else option_on,
             "SPECLOCK_ALIGN_GUARD": on("SPECLOCK_ALIGN_GUARD") if align_on is None else align_on,
             "SPECLOCK_DEDUP": on("SPECLOCK_DEDUP") if dedup_on is None else dedup_on}
    raw = list(findings)
    cur = raw
    if flags["SPECLOCK_OPTION_GUARD"]:
        cur = option_guard(cur, reqs)
    if flags["SPECLOCK_ALIGN_GUARD"]:
        cur = align_guard(cur, reqs)
    merges: list[dict] = []
    if flags["SPECLOCK_DEDUP"]:
        cur, merges = dedup(cur)
    return {"findings": cur, "raw_findings": raw, "merges": merges, "flags": flags}


def any_on() -> bool:
    return any(on(f) for f in FLAGS)
