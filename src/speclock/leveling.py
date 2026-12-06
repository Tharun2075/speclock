"""Bid leveling: 2-4 bid PDFs -> scope matrix, exclusions/conditions, gap prices, arithmetic checks,
sourced reasons and an AwardRecommendation that always needs a human.

Two layers:
- deterministic: priced-form rows, totals and lead times are read with regexes from the parsed pages;
- model (optional): finds exclusions, conditions and assumptions anywhere (cover letter, footnotes),
  and reads line items when the form layout is not a plain table. Without a key a keyword scan runs instead.
Every reason cites (doc, page, quote). A quote that is not found on its page is dropped (fail closed);
a finding left without a source is not reported.
"""
from __future__ import annotations

import json
import os
import re
import statistics
import time
from pathlib import Path
from typing import Callable, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

from . import config
from .parsers.pdf import Page, read_pdf
from .schemas import AwardRecommendation, BidLine, Source

CompleteJSON = Callable[[str, str], dict]  # (system, user) -> parsed JSON object

_WS = re.compile(r"\s+")
_ROW = re.compile(
    r"^(?P<item>.+?)\s+(?P<qty>\d[\d,]*(?:\.\d+)?)\s+(?P<unit>[A-Za-z]{1,6})\s+"
    r"(?P<unit_price>[\d,]+\.\d\d)\s+(?P<ext>[\d,]+\.\d\d)$"
)
_TOTAL = re.compile(r"^(?:GRAND\s+)?TOTAL(?:\s+BID)?(?:\s+PRICE)?\b.*?(?P<amt>[\d,]+\.\d\d)\s*$", re.I)
# looser forms for bid sheets that are not a plain 5-column table: "$1,234", "1,234.00 USD", "Total base bid: $14,000"
_AMT = r"(?:\$\s?\d[\d,]*(?:\.\d\d)?|\d{1,3}(?:,\d{3})+(?:\.\d\d)?|\d+\.\d\d)"
_TOTAL_LOOSE = re.compile(r"^(?:\w+\s+){0,3}?(?:grand\s+|base\s+)?total\b(?!\s+of\s+\d)[^\d$]{0,40}" + r"(?P<amt>" + _AMT + r")\s*(?:USD)?\s*[*.]?$", re.I)
_TOTAL_SKIP = re.compile(r"\b(sub-?total|tax|alternate|allowance|per\s+(?:unit|each)|unit\s+price)\b", re.I)
_NOT_LINE = re.compile(r"\b(sub-?total|tax|vat|page\s+\d|alternate|allowance|unit price|extended|total)\b", re.I)
_LOOSE_ROW = re.compile(r"^(?P<item>.*?[A-Za-z].*?)\s+(?:(?P<qty>\d[\d,]*(?:\.\d+)?)\s+(?P<unit>[A-Za-z]{1,6})\s+(?P<up>" + _AMT
                        + r")\s+)?(?P<ext>" + _AMT + r")\s*(?:USD)?\s*\*?$", re.I)
# ratings / sizes: "750 kVA", "4000 A", "6 in", "480V", "25 HP"
_UNITS = {"kva": "kVA", "mva": "MVA", "kw": "kW", "mw": "MW", "kv": "kV", "v": "V", "vac": "V", "a": "A", "amp": "A", "amps": "A",
          "hp": "HP", "ton": "ton", "tons": "ton", "gpm": "GPM", "cfm": "CFM", "kaic": "kAIC", "ka": "kA", "psi": "psi",
          "psig": "psi", "hz": "Hz", "in": "in", "inch": "in", "mm": "mm", "mbh": "MBH", "btuh": "BTUH", "kwh": "kWh", "ah": "Ah"}
_RATING = re.compile(r"(?<![\w.])(?P<v>\d{1,3}(?:,\d{3})+|\d+(?:\.\d+)?)\s?-?\s?(?P<u>" + "|".join(sorted(_UNITS, key=len, reverse=True))
                     + r")\b(?!\s*(?:after|from|days|weeks))", re.I)
_REQ_WORDS = re.compile(r"\b(required|requires|shall|specified|specification requires|minimum|not less than|at least|must)\b", re.I)
_MIN_WORDS = re.compile(r"\b(minimum|not less than|at least|or (?:greater|larger|more))\b", re.I)
_MAX_WORDS = re.compile(r"\b(maximum|not (?:more|greater) than|at most|or less)\b", re.I)
_DELIVERY = re.compile(r"Delivery(?: time)?:\s*(\d+)\s*weeks", re.I)
_REQUIRED = re.compile(r"required within\s*(\d+)\s*weeks", re.I)
_EXCL_WORDS = re.compile(
    r"\b(exclud\w*|exclusion\w*|not included|by others|not in (?:our|this) (?:price|scope)|"
    r"assum\w+|subject to|provided that|allowance|unless|except\w*|clarification\w*)\b", re.I)
_POSITIVE = re.compile(r"^(?!.*(?:not included|exclud)).*\b(?:is|are) included\b|included in our price", re.I)
_STOP = {"and", "the", "of", "for", "in", "to", "a", "an", "by", "our", "is", "are", "with", "on", "at"}


def norm(s: str) -> str:
    return _WS.sub(" ", s.replace("’", "'").replace("“", '"').replace("”", '"')).strip().lower()


def _money(s: str) -> float:
    return float(s.replace(",", "").replace("$", "").replace(" ", ""))


def _tokens(s: str) -> set[str]:
    return {t for t in re.findall(r"[a-z0-9]+", s.lower()) if t not in _STOP and len(t) > 2}


# ---------------------------------------------------------------- data model
class ParsedItem(BaseModel):
    model_config = ConfigDict(extra="forbid")
    item: str
    qty: Optional[float] = None
    unit: Optional[str] = None
    unit_price: Optional[float] = None
    extended: Optional[float] = None
    source: Source


class Clause(BaseModel):
    """An exclusion, condition or assumption found in a bid."""
    model_config = ConfigDict(extra="forbid")
    kind: Literal["exclusion", "condition"]
    text: str
    scope_item: Optional[str] = None  # canonical scope item it removes or limits, when it names one
    source: Source


class ParsedBid(BaseModel):
    model_config = ConfigDict(extra="forbid")
    bidder: str
    file: str
    items: list[ParsedItem] = Field(default_factory=list)
    stated_total: Optional[float] = None
    total_source: Optional[Source] = None
    lead_weeks: Optional[int] = None
    required_weeks: Optional[int] = None
    schedule_source: Optional[Source] = None
    rating_lines: list[Source] = Field(default_factory=list)  # lines that state a value with a unit (kVA, A, HP, ...)
    clauses: list[Clause] = Field(default_factory=list)
    n_pages: int = 0


class Issue(BaseModel):
    model_config = ConfigDict(extra="forbid")
    kind: Literal["arithmetic_error", "exclusion", "condition", "missing_line", "schedule_breach", "estimate",
                  "rating_mismatch", "unsure"]
    bidder: str
    reason: str
    amount: Optional[float] = None
    is_estimate: bool = False
    confidence: float = Field(..., ge=0.0, le=1.0)
    sources: list[Source] = Field(..., min_length=1)


class BidTotals(BaseModel):
    model_config = ConfigDict(extra="forbid")
    bidder: str
    stated_total: Optional[float]
    computed_total: Optional[float] = Field(None, description="Sum of line extended prices as printed.")
    corrected_total: Optional[float] = Field(None, description="Sum of qty x unit price.")
    gap_estimate: float = Field(0.0, description="Estimated cost of excluded or missing items; an estimate, not a quote.")
    leveled_total: Optional[float] = Field(None, description="corrected_total + gap_estimate; comparable across bids.")
    lead_weeks: Optional[int] = None
    required_weeks: Optional[int] = None


class LevelingResult(BaseModel):
    model_config = ConfigDict(extra="forbid")
    scope_items: list[str]
    matrix: list[BidLine]
    totals: list[BidTotals]
    issues: list[Issue]
    recommendation: AwardRecommendation
    notes: list[str] = Field(default_factory=list)


# ---------------------------------------------------------------- reading
def _page_text(p: Page) -> str:
    return _WS.sub(" ", p.text)


def quote_on_page(pages: list[Page], page: int, quote: str) -> bool:
    """Fail-closed local check: the quote must appear on that page (whitespace/case-insensitive)."""
    if not quote or not (1 <= page <= len(pages)):
        return False
    return norm(quote) in norm(pages[page - 1].text)


def _find_quote(pages: list[Page], quote: str, hint: Optional[int] = None) -> Optional[int]:
    order = ([hint] if hint else []) + [p.page for p in pages if p.page != hint]
    for n in order:
        if quote_on_page(pages, n, quote):
            return n
    return None


def _bidder_name(pages: list[Page], fallback: str) -> str:
    for ln in (pages[0].lines if pages else []):
        m = re.match(r"^(.+?)\s*\|\s*Bid for", ln.text)
        if m:
            return m.group(1).strip()
    return fallback


def _loose_item(m: re.Match, src: Source) -> ParsedItem:
    up = _money(m["up"]) if m["up"] else None
    return ParsedItem(item=m["item"].strip(" .:-|$"), qty=_money(m["qty"]) if m["qty"] else None, unit=m["unit"],
                      unit_price=up, extended=_money(m["ext"]), source=src)


def _loose_total(t: str) -> Optional[re.Match]:
    if _TOTAL_SKIP.search(t):
        return None
    return _TOTAL.match(t) or _TOTAL_LOOSE.match(t)


def parse_rows(doc: str, pages: list[Page]) -> tuple[list[ParsedItem], Optional[float], Optional[Source]]:
    items: list[ParsedItem] = []
    total, tsrc, strict_total = None, None, False
    for p in pages:
        for ln in p.lines:
            t_ = ln.text.strip()
            m = _ROW.match(t_)
            if m and not _TOTAL.match(t_):
                items.append(ParsedItem(
                    item=m["item"].strip(), qty=_money(m["qty"]), unit=m["unit"], unit_price=_money(m["unit_price"]),
                    extended=_money(m["ext"]), source=Source(doc=doc, page=p.page, quote=t_)))
                continue
            t = _TOTAL.match(t_)
            if t:
                total, tsrc, strict_total = _money(t["amt"]), Source(doc=doc, page=p.page, quote=t_), True
    if tsrc is None:  # totals written as "Total base bid: $14,000" or "TOTAL ..... 14,000 USD"
        for p in pages:
            for ln in p.lines:
                t = _loose_total(ln.text.strip())
                if t:
                    total, tsrc = _money(t["amt"]), Source(doc=doc, page=p.page, quote=ln.text.strip())
    if not items and tsrc is not None:
        items = _loose_rows(doc, pages, tsrc)
    return items, total, tsrc


def _loose_rows(doc: str, pages: list[Page], tsrc: Source) -> list[ParsedItem]:
    """Priced lines that are not a 5-column table: lines above the stated total, on its page, that end in a money amount."""
    out: list[ParsedItem] = []
    p = next(p for p in pages if p.page == tsrc.page)
    for ln in p.lines:
        t = ln.text.strip()
        if t == tsrc.quote:
            break
        if _NOT_LINE.search(t) or _REQ_WORDS.search(t) or t.startswith(("SYNTHETIC SAMPLE", "All prices, companies")):
            continue
        m = _LOOSE_ROW.match(t)
        if m and len(m["item"].strip()) >= 3:
            out.append(_loose_item(m, Source(doc=doc, page=p.page, quote=t)))
    return out


def _unit(u: str) -> str:
    return _UNITS[u.lower()]


def rating_lines(doc: str, pages: list[Page]) -> list[Source]:
    out = []
    for p in pages:
        for ln in p.lines:
            t = ln.text.strip()
            if _RATING.search(t) and not t.startswith(("SYNTHETIC SAMPLE", "All prices, companies")):
                out.append(Source(doc=doc, page=p.page, quote=t))
    return out


def parse_schedule(doc: str, pages: list[Page]):
    lead = req = None
    src = None
    for p in pages:
        for ln in p.lines:
            m = _DELIVERY.search(ln.text)
            if m and lead is None:
                lead, src = int(m.group(1)), Source(doc=doc, page=p.page, quote=ln.text.strip())
            r = _REQUIRED.search(ln.text)
            if r:
                req = int(r.group(1))
    return lead, req, src


def _segments(p: Page) -> list[str]:
    """Sentences of a page, built per line so a footnote that lacks a final stop is not glued to the line above."""
    segs, cur = [], ""
    for l in p.lines:
        t = l.text.strip()
        if not t or t.startswith("SYNTHETIC SAMPLE") or "| Bid for" in t or t.startswith("All prices, companies"):
            continue
        if t.isupper() and len(t) < 40:
            if cur:
                segs.append(cur)
                cur = ""
            continue
        if cur and (t.startswith(("*", "-", "•")) or cur.endswith((".", ";", ":", "*"))) :
            segs.append(cur)
            cur = ""
        cur = f"{cur} {t}".strip()
    if cur:
        segs.append(cur)
    out = []
    for sg in segs:
        out += [x for x in re.split(r"(?<=[.;])\s+(?=[A-Z])", sg) if x]
    return out


def scan_clauses(doc: str, pages: list[Page]) -> list[Clause]:
    """No-model fallback: every sentence or bullet that carries exclusion/assumption wording, on any page."""
    out: list[Clause] = []
    for p in pages:
        flat = _page_text(p)
        # bullets first (their own lines), then sentences of prose
        bullets = [l.text.strip() for l in p.lines if l.text.strip().startswith(("-", "•"))]
        in_excl = False
        for l in p.lines:
            t = l.text.strip()
            if re.match(r"^(CLARIFICATIONS|EXCLUSIONS|QUALIFICATIONS|NOTES?)\b", t, re.I):
                in_excl = True
                continue
            if t.isupper() and len(t) > 3:
                in_excl = False
            if in_excl and t.startswith(("-", "•")) and not _POSITIVE.search(t):
                out.append(Clause(kind="exclusion", text=t.lstrip("-•* ").strip(),
                                  source=Source(doc=doc, page=p.page, quote=t)))
        for s in _segments(p):
            if not _EXCL_WORDS.search(s) or len(s) > 300:
                continue
            if any(norm(s) in norm(b) or norm(b) in norm(s) for b in bullets):
                continue
            if _POSITIVE.search(s):
                continue
            if re.search(r"valid for|subject to the clarifications listed", s, re.I):
                continue
            kind = "exclusion" if re.search(r"exclud|by others|not included|not in (?:our|this)", s, re.I) else "condition"
            out.append(Clause(kind=kind, text=s.strip(), source=Source(doc=doc, page=p.page, quote=s.strip())))
    return out


SYSTEM = (
    "You read one contractor bid for a construction package and report only what the pages say. "
    "Return JSON: {\"items\":[{\"item\",\"qty\",\"unit\",\"unit_price\",\"extended\",\"page\",\"quote\"}],"
    "\"clauses\":[{\"kind\":\"exclusion\"|\"condition\",\"text\",\"page\",\"quote\"}],"
    "\"lead_weeks\":int|null}. items = priced line items. clauses = EVERY exclusion, assumption, condition, "
    "'by others' remark or qualification anywhere (cover letter, footnotes, clarifications). "
    "quote must be copied exactly from one page; never invent. Positive statements ('included') are not clauses."
)


def _model_clauses(bid_doc: str, pages: list[Page], complete: CompleteJSON) -> tuple[list[Clause], list[ParsedItem]]:
    body = "\n\n".join(f"=== PAGE {p.page} ===\n{p.text}" for p in pages)
    data = complete(SYSTEM, f"Bid file: {bid_doc}\n\n{body}")
    clauses, items = [], []
    for c in data.get("clauses", []):
        pg = _find_quote(pages, c.get("quote", ""), c.get("page"))
        if pg is None or c.get("kind") not in ("exclusion", "condition"):
            continue  # fail closed
        clauses.append(Clause(kind=c["kind"], text=c["quote"],  # text comes from the verified quote, never the model's words
                              source=Source(doc=bid_doc, page=pg, quote=c["quote"])))
    for it in data.get("items", []):
        pg = _find_quote(pages, it.get("quote", ""), it.get("page"))
        m = _ROW.match(it.get("quote", "").strip()) if pg else None
        if m is None:
            lm = _LOOSE_ROW.match(it.get("quote", "").strip()) if pg else None
            q = it.get("quote", "").strip()
            if lm and not _NOT_LINE.search(q) and not _loose_total(q):
                items.append(_loose_item(lm, Source(doc=bid_doc, page=pg, quote=q)))
            continue  # numbers must be read from the quoted line itself, not taken from the model
        items.append(ParsedItem(item=m["item"].strip(), qty=_money(m["qty"]), unit=m["unit"], unit_price=_money(m["unit_price"]),
                                extended=_money(m["ext"]), source=Source(doc=bid_doc, page=pg, quote=it["quote"].strip())))
    return clauses, items


def parse_bid(path: str | Path, complete: Optional[CompleteJSON] = None) -> ParsedBid:
    path = Path(path)
    pages = list(read_pdf(path, with_tables=False, vision=False))
    doc = path.name
    items, total, tsrc = parse_rows(doc, pages)
    lead, req, ssrc = parse_schedule(doc, pages)
    clauses: list[Clause] = []
    if complete is not None:
        mclauses, mitems = _model_clauses(doc, pages, complete)
        clauses = mclauses
        if not items:
            items = mitems
    # the keyword scan always runs and is merged: a model that misses or is steered away from an exclusion cannot hide it
    clauses = scan_clauses(doc, pages) + clauses  # scanner first: on a duplicate its (stricter) kind wins
    return ParsedBid(bidder=_bidder_name(pages, path.stem), file=doc, items=items, stated_total=total, total_source=tsrc,
                     lead_weeks=lead, required_weeks=req, schedule_source=ssrc, clauses=_dedupe(clauses), n_pages=len(pages),
                     rating_lines=rating_lines(doc, pages))


def _dedupe(cs: list[Clause]) -> list[Clause]:
    seen, out = set(), []
    for c in cs:
        k = (c.source.page, norm(c.source.quote)[:80])
        if k not in seen:
            seen.add(k)
            out.append(c)
    return out


# ---------------------------------------------------------------- leveling
def _canon(items: list[str]) -> list[str]:
    """Canonical scope item names: first spelling seen wins; near-duplicates (token Jaccard >= 0.6) merge."""
    canon: list[str] = []
    for it in items:
        if not any(_same(it, c) for c in canon):
            canon.append(it)
    return canon


def _same(a: str, b: str) -> bool:
    if norm(a) == norm(b):
        return True
    ta, tb = _tokens(a), _tokens(b)
    return bool(ta and tb) and len(ta & tb) / len(ta | tb) >= 0.6


def _clause_target(c: Clause, scope: list[str]) -> Optional[str]:
    """Which scope item an exclusion text names: best token overlap over the clause text."""
    ct = _tokens(c.text)
    best, score = None, 0.0
    for s in scope:
        st = _tokens(s)
        if not st:
            continue
        ov = len(ct & st) / len(st)
        if ov > score:
            best, score = s, ov
    return best if score > 0.5 else None


def level(parsed: list[ParsedBid], required_items: Optional[list[str]] = None,
          spec_lines: Optional[list[Source]] = None) -> LevelingResult:
    if not 2 <= len(parsed) <= 4:
        raise ValueError("level_bids needs 2 to 4 bids")
    names = [b.bidder for b in parsed]
    if len(set(names)) != len(names):
        for i, b in enumerate(parsed):
            b.bidder = f"{b.bidder} [{b.file}]"
    scope = _canon(list(required_items or []) + [i.item for b in parsed for i in b.items])
    issues: list[Issue] = []
    matrix: list[BidLine] = []
    est: dict[str, dict[str, float]] = {}  # bidder -> item -> gap price

    # ranges of others' prices per scope item
    price_of: dict[tuple[str, str], tuple[ParsedItem, float]] = {}
    for b in parsed:
        for it in b.items:
            s = next(c for c in scope if _same(c, it.item))
            if it.qty and it.unit_price is not None:
                price_of[(b.bidder, s)] = (it, round(it.qty * it.unit_price, 2))
            elif it.extended is not None:
                price_of[(b.bidder, s)] = (it, it.extended)

    def others(bidder: str, item: str) -> list[float]:
        return [v[1] for (bn, s), v in price_of.items() if s == item and bn != bidder]

    for b in parsed:
        for c in b.clauses:
            c.scope_item = _clause_target(c, scope)
        excluded = {c.scope_item: c for c in b.clauses if c.kind == "exclusion" and c.scope_item}
        cond = {c.scope_item: c for c in b.clauses if c.kind == "condition" and c.scope_item}
        gap_sum = 0.0
        # comprehensive clauses with no scope target are still reported
        for s in scope:
            have = price_of.get((b.bidder, s))
            ex = excluded.get(s)
            cn = cond.get(s)
            if ex is not None or have is None:
                rng = others(b.bidder, s)
                gap = round(statistics.median(rng), 2) if rng else None
                src = ex.source if ex else (b.total_source or b.items[0].source if b.items else None)
                if src is None:
                    continue
                if ex is None:
                    reason = f"'{s}' is not priced in this bid (not stated)."
                else:
                    reason = f"'{s}' is excluded: {ex.text}"
                if gap is not None:
                    reason += (f" Gap estimate {gap:,.2f} = median of the other bids' price "
                               f"(range {min(rng):,.2f} to {max(rng):,.2f}); an estimate, not a quote.")
                    gap_sum += gap
                    est.setdefault(b.bidder, {})[s] = gap
                issues.append(Issue(kind="exclusion" if ex else "missing_line", bidder=b.bidder, reason=reason,
                                    amount=gap, is_estimate=gap is not None,
                                    confidence=0.9 if ex else 0.8, sources=[src]))
                matrix.append(BidLine(bidder=b.bidder, scope_item=s, included="excluded" if ex else "not_stated",
                                      price=have[1] if have else None, currency="USD", gap_price=gap,
                                      condition=ex.text if ex else None, sources=[src]))
            else:
                it, ext = have
                matrix.append(BidLine(bidder=b.bidder, scope_item=s, included="conditional" if cn else "included",
                                      price=ext, currency="USD", condition=cn.text if cn else None, sources=[it.source]))
                if cn:
                    issues.append(Issue(kind="condition", bidder=b.bidder, reason=f"'{s}' is conditional: {cn.text}",
                                        confidence=0.8, sources=[cn.source]))
        # clauses that name no scope item: report so a human reads them
        for c in b.clauses:
            if c.scope_item is None:
                issues.append(Issue(kind=c.kind, bidder=b.bidder, confidence=0.7,
                                    reason=f"{c.kind.capitalize()} not tied to a priced line (price impact unknown): {c.text}",
                                    sources=[c.source]))

        # arithmetic
        # one line per scope item (the last copy wins, as in price_of), so an addendum that restates the form is not summed twice
        kept = [price_of[(b.bidder, s)][0] for s in scope if (b.bidder, s) in price_of]
        printed = round(sum(i.extended or 0 for i in kept), 2) if b.items else None
        corrected = round(sum(price_of[(b.bidder, s)][1] for s in scope if (b.bidder, s) in price_of), 2) if b.items else None
        for it in b.items:
            if it.qty and it.unit_price is not None and it.extended is not None:
                exp = round(it.qty * it.unit_price, 2)
                if abs(exp - it.extended) > 0.01:
                    issues.append(Issue(
                        kind="arithmetic_error", bidder=b.bidder, amount=round(exp - it.extended, 2), confidence=0.97,
                        reason=(f"'{it.item}': {it.qty:g} x {it.unit_price:,.2f} = {exp:,.2f}, but {it.extended:,.2f} is printed "
                                f"(difference {exp - it.extended:,.2f})."), sources=[it.source]))
        if b.stated_total is not None and printed is not None and abs(b.stated_total - printed) > 0.01 and b.total_source:
            issues.append(Issue(kind="arithmetic_error", bidder=b.bidder, amount=round(printed - b.stated_total, 2), confidence=0.95,
                                reason=f"Printed total {b.stated_total:,.2f} differs from the sum of printed lines {printed:,.2f}.",
                                sources=[b.total_source]))
        # ratings: the spec is the only authority when given; a bid cannot supply the requirement it is judged by.
        # Without a spec, requirement wording restated in the package's bid documents is used, and a conflict
        # between copies is reported as 'unsure' below instead of being skipped.
        spec_reqs = requirement_lines(spec_lines or [], from_spec=True)
        reqs = spec_reqs or [s for o in parsed for s in requirement_lines(o.rating_lines)]
        issues += rating_issues(b, reqs)
        if b.lead_weeks and b.required_weeks and b.lead_weeks > b.required_weeks and b.schedule_source:
            issues.append(Issue(kind="schedule_breach", bidder=b.bidder, confidence=0.95,
                                reason=f"Delivery {b.lead_weeks} weeks is later than the {b.required_weeks} weeks required.",
                                sources=[b.schedule_source]))
        b._tot = BidTotals(bidder=b.bidder, stated_total=b.stated_total, computed_total=printed, corrected_total=corrected,  # type: ignore[attr-defined]
                           gap_estimate=round(gap_sum, 2), lead_weeks=b.lead_weeks, required_weeks=b.required_weeks,
                           leveled_total=round(corrected + gap_sum, 2) if corrected is not None else None)

    totals = [b._tot for b in parsed]  # type: ignore[attr-defined]
    rec = _recommend(parsed, totals, issues)
    notes = []
    if any(i.is_estimate for i in issues):
        notes.append("Gap prices are estimates (median of the other bids) and must be confirmed with the bidder.")
    return LevelingResult(scope_items=scope, matrix=matrix, totals=totals, issues=issues, recommendation=rec, notes=notes)


def _recommend(parsed: list[ParsedBid], totals: list[BidTotals], issues: list[Issue]) -> AwardRecommendation:
    cand = [t for t in totals if t.leveled_total is not None]
    ok = [t for t in cand if not any(i.kind == "schedule_breach" and i.bidder == t.bidder for i in issues)]
    pool = ok or cand
    anchor = next((b.total_source or b.items[0].source for b in parsed if b.items or b.total_source), None)
    if not pool or anchor is None:
        return AwardRecommendation(
            recommended_bidder=None, reasons=["No bid could be priced from the documents; a person must review them."],
            sources=[Source(doc=parsed[0].file, page=1, quote=parsed[0].file)] if False else [_first_source(parsed)],
            confidence=0.0)
    best = min(pool, key=lambda t: t.leveled_total)
    src_of = {b.bidder: b for b in parsed}[best.bidder]
    reasons = [f"{best.bidder} has the lowest leveled total {best.leveled_total:,.2f} "
               f"(corrected {best.corrected_total:,.2f} plus gap estimates {best.gap_estimate:,.2f}) among bids that meet the schedule."]
    for t in sorted(cand, key=lambda t: t.leveled_total):
        reasons.append(f"{t.bidder}: stated {t.stated_total if t.stated_total is not None else 'n/a'}, leveled {t.leveled_total:,.2f}.")
    for i in issues:
        if i.kind == "schedule_breach" and i.bidder != best.bidder:
            reasons.append(f"{i.bidder} was set aside: {i.reason}")
    reasons.append("This is a recommendation only. A named human approver must review the flagged issues and decide.")
    srcs = [src_of.total_source or src_of.items[0].source] + [s for i in issues if i.bidder == best.bidder for s in i.sources][:3]
    spread = [t.leveled_total for t in pool]
    close = len(spread) > 1 and (sorted(spread)[1] - sorted(spread)[0]) / max(sorted(spread)[0], 1) < 0.03
    conf = 0.8 - (0.15 if best.gap_estimate else 0) - (0.15 if close else 0) - (0.1 if not ok else 0)
    return AwardRecommendation(recommended_bidder=best.bidder, reasons=reasons, sources=srcs, confidence=round(max(conf, 0.1), 2))


def _first_source(parsed: list[ParsedBid]) -> Source:
    for b in parsed:
        for c in b.clauses:
            return c.source
    return Source(doc=parsed[0].file, page=1, quote="(no readable text)")


# ---------------------------------------------------------------- ratings: offered value vs the value the spec asks for
_GENERIC = _STOP | {"rated", "rating", "required", "requires", "shall", "minimum", "maximum", "least", "less", "than", "not",
                    "specified", "specification", "must", "provide", "furnish", "install", "supply", "each", "lot", "unit",
                    "units", "per", "type", "size", "capacity", "item", "bid", "price", "total", "lump", "sum", "be", "new",
                    "base", "one", "all", "complete", "including", "included", "only", "nominal"} | set(_UNITS)


def _subject(line: str) -> set[str]:
    """What a line is about: its words minus numbers, units and filler."""
    bare = _RATING.sub(" ", line)
    return {t for t in _tokens(bare) if t not in _GENERIC and not t.isdigit() and not re.match(r"^\d", t)}


def _values(line: str) -> list[tuple[float, str]]:
    return [(_money(m["v"]), _unit(m["u"])) for m in _RATING.finditer(line)]


def requirement_lines(sources: list[Source], from_spec: bool = False) -> list[Source]:
    return [s for s in sources if from_spec or _REQ_WORDS.search(s.quote)]


def rating_issues(b: "ParsedBid", reqs: list[Source]) -> list[Issue]:
    """Flag a bid line whose rating differs from the one requirement it answers; 'unsure' when the bid states no rating."""
    out: list[Issue] = []
    offers = [s for s in b.rating_lines if not _REQ_WORDS.search(s.quote)]
    item_lines = [i.source for i in b.items]
    seen = set()
    for off in offers:
        subj = _subject(off.quote)
        if not subj:
            continue
        for unit in {u for _, u in _values(off.quote)}:
            got = [v for v, u in _values(off.quote) if u == unit]
            match = [r for r in reqs if r.quote != off.quote and subj & _subject(r.quote)
                     and any(u == unit for _, u in _values(r.quote))]
            want = {v for r in match for v, u in _values(r.quote) if u == unit}
            if (off.quote, unit) in seen or not want:
                continue
            if len(want) > 1:  # copies of the requirement disagree: say so, never pick one
                seen.add((off.quote, unit))
                vals = ", ".join(f"{v:g} {unit}" for v in sorted(want))
                firsts = list({v: r for r in match for v, u in _values(r.quote) if u == unit}.values())[:2]
                out.append(Issue(kind="unsure", bidder=b.bidder, confidence=0.5, sources=[off] + firsts,
                                 reason=f"Requirement copies disagree ({vals}); unsure which applies. Confirm against the spec."))
                continue
            need = want.pop()
            cands = [r for r in match if any(v == need and u == unit for v, u in _values(r.quote))]
            req = next((r for r in cands if r.doc == off.doc), cands[0])  # cite the bid's own copy when it has one
            if _MIN_WORDS.search(req.quote):
                bad, low = all(v < need for v in got), True
            elif _MAX_WORDS.search(req.quote):
                bad, low = all(v > need for v in got), False
            else:
                bad, low = all(v != need for v in got), all(v < need for v in got)
            if bad:
                seen.add((off.quote, unit))
                shown = ", ".join(f"{v:g} {unit}" for v in got)
                out.append(Issue(kind="rating_mismatch", bidder=b.bidder, confidence=0.9 if low else 0.6,
                                 reason=f"Offered {shown} where {need:g} {unit} is required.", sources=[off, req]))
    # priced items whose requirement names a rating the bid never states
    stated_units = {u for s in offers for _, u in _values(s.quote)}
    for src in item_lines:
        subj = _subject(src.quote)
        if not subj or _values(src.quote):
            continue
        rel = sorted((r for r in reqs if subj & _subject(r.quote)), key=lambda r: r.doc != src.doc)
        for r in rel:
            units = {u for _, u in _values(r.quote)}
            single = all(len({v for q in rel for v, uu in _values(q.quote) if uu == u}) == 1 for u in units)
            if single and units and not (units & stated_units) and ("unsure", src.quote) not in seen:
                seen.add(("unsure", src.quote))
                out.append(Issue(kind="unsure", bidder=b.bidder, confidence=0.5, sources=[src, r],
                                 reason=(f"The requirement asks for a rating in {', '.join(sorted(units))}; this bid does not "
                                         "state one for this line. Unsure: confirm the rating with the bidder.")))
    return out


# ---------------------------------------------------------------- default model call + entry point
def default_complete(model: Optional[str] = None) -> Optional[CompleteJSON]:
    """JSON completion through speclock.llm (usage lands in llm.RUN_LOG); None when no key is set."""
    if not os.environ.get("ANTHROPIC_API_KEY"):
        return None
    from . import llm
    from pydantic import BaseModel, ConfigDict

    class _Free(BaseModel):
        model_config = ConfigDict(extra="allow")

    def run(system: str, user: str) -> dict:
        obj, _usage = llm.complete_json(system, user, _Free, model=model)
        return obj.model_dump()

    return run


USAGE: list[dict] = []


def level_bids(paths: list[str | Path], complete: Optional[CompleteJSON] = None, use_model: bool = True,
               required_items: Optional[list[str]] = None, spec_pdf: Optional[str | Path] = None) -> LevelingResult:
    if complete is None and use_model:
        complete = default_complete()
    parsed = [parse_bid(p, complete) for p in paths]
    spec_lines = None
    if spec_pdf:
        spec_lines = rating_lines(Path(spec_pdf).name, list(read_pdf(Path(spec_pdf), with_tables=False, vision=False)))
    res = level(parsed, required_items, spec_lines)
    return contain_offline(res) if config.contain_offline() else res


OFFLINE_BID_REASON = ("offline mode: bid findings from the local model are not validated "
                      f"({config.OFFLINE_HOLDOUT_NOTE} for deviations); a person must check this item.")


def contain_offline(res: LevelingResult) -> LevelingResult:
    """Offline containment: every bid issue becomes unsure and the award recommendation abstains."""
    issues = [i if i.kind == "unsure" else i.model_copy(update={
        "kind": "unsure", "confidence": min(i.confidence, 0.3),
        "reason": f"{OFFLINE_BID_REASON} Local reading ({i.kind}): {i.reason}"}) for i in res.issues]
    rec = res.recommendation.model_copy(update={
        "recommended_bidder": None, "confidence": 0.0,
        "reasons": [OFFLINE_BID_REASON + " No bidder is recommended offline."] + list(res.recommendation.reasons)})
    notes = list(res.notes) + ["Offline mode: extraction and search only; verdicts abstain "
                               "(set SPECLOCK_OFFLINE_VERDICTS=1 to see raw local verdicts)."]
    return res.model_copy(update={"issues": issues, "recommendation": rec, "notes": notes})
