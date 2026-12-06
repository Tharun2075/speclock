"""End-to-end glue: spec section -> requirements -> submittal check -> bid leveling.

Every function returns schema objects (or JSON-ready dicts) and never decides an
award: leveling ends in a recommendation that a person must approve.
"""
from __future__ import annotations

import time
from pathlib import Path
from typing import Any, Optional

from . import compliance, config, leveling, llm
from .extract import extract as _extract
from .parsers.pdf import read_pdf
from .schemas import AwardRecommendation, BidLine, Finding, Requirement, Status
from .store import Store


def _doc(path: str | Path) -> str:
    return Path(path).stem


def extract(spec_pdf: str, section: Optional[str] = None) -> list[Requirement]:
    reqs, _report = _extract(list(read_pdf(spec_pdf)), _doc(spec_pdf), section=section)
    return reqs


def product_requirements(requirements: list[Requirement]) -> list[Requirement]:
    """A product-data submittal is checked against PART 2 PRODUCTS (paragraphs 2.x).
    Part 1 (submittal procedures) and Part 3 (installation) cannot be shown by product data.
    Falls back to every requirement when the spec does not use the three-part format.
    SPECLOCK_SCOPE=all checks everything."""
    import os
    if os.environ.get("SPECLOCK_SCOPE", "products") == "all":
        return requirements
    part2 = [r for r in requirements if str(r.paragraph or "").strip().startswith("2.")]
    if os.environ.get("SPECLOCK_NOTES") == "1" and part2:  # W30B: Part 1 general notes apply to Part 2 products
        from . import notes
        part2 = [r for r in requirements if r in part2 or notes.is_general_note(r)]
    return part2 or requirements


def comply(spec_pdf: str, requirements: list[Requirement], submittal_pdf: str) -> list[Finding]:
    """Reported findings (merged when SPECLOCK_DEDUP=1). comply_full also returns the raw rows."""
    return comply_full(spec_pdf, requirements, submittal_pdf)["findings"]


def comply_full(spec_pdf: str, requirements: list[Requirement], submittal_pdf: str) -> dict[str, Any]:
    """{"findings": reported, "raw_findings": unchanged rows, "merges": [...]}. Without SPECLOCK_DEDUP the
    reported list is the raw list."""
    from . import precision
    raw = _comply_raw(spec_pdf, requirements, submittal_pdf)
    if not (precision.on("SPECLOCK_DEDUP") or precision.on("SPECLOCK_BUNDLE_B")):
        return {"findings": raw, "raw_findings": raw, "merges": []}
    merged, merges = precision.dedup(raw)
    return {"findings": merged, "raw_findings": raw, "merges": merges}


def _comply_raw(spec_pdf: str, requirements: list[Requirement], submittal_pdf: str) -> list[Finding]:
    import os
    _all_reqs = requirements
    requirements = product_requirements(requirements)
    spec_pages = list(read_pdf(spec_pdf))
    from . import citations
    safe = os.environ.get("SPECLOCK_ATOMIC_SAFE") == "1"
    if os.environ.get("SPECLOCK_ATOMIC") == "1" and not safe:
        from . import atomic
        requirements = atomic.split(atomic.extend(
            requirements, citations.index_pages(spec_pages, doc=_doc(spec_pdf))))
    sub_pages = list(read_pdf(submittal_pdf))
    findings, _report = compliance.check(
        requirements, sub_pages, _doc(submittal_pdf),
        spec_index=citations.index_pages(spec_pages, doc=_doc(spec_pdf)))
    from . import notes2
    if notes2.on():  # W32B: general notes as an add-only second pass
        findings = findings + notes2.add_flags(
            list(_all_reqs), findings, sub_pages, _doc(submittal_pdf),
            spec_index=citations.index_pages(spec_pages, doc=_doc(spec_pdf)))
    if safe:
        findings = findings + sibling_flags(requirements, findings, spec_pages, sub_pages, spec_pdf, submittal_pdf)
    return findings


def sibling_flags(requirements: list[Requirement], findings: list[Finding], spec_pages: list[Any],
                  sub_pages: list[Any], spec_pdf: str, submittal_pdf: str) -> list[Finding]:
    """Recall-safe atomic (SPECLOCK_ATOMIC_SAFE=1): the whole-requirement findings stay exactly as they are.
    Only a requirement whose whole finding is complies or unsure is split into sibling clauses, and only sibling
    findings that say deviates or missing are added on top, so no row the whole check caught can be lost."""
    from . import atomic, citations
    whole = {f.requirement_id: f.status for f in findings}
    open_ids = {rid for rid, st in whole.items() if st in (Status.complies, Status.unsure)}
    kids = [c for c in atomic.split(atomic.extend(requirements, citations.index_pages(spec_pages, doc=_doc(spec_pdf))))
            if c.id not in whole and c.id[-1:].isalpha() and c.id[:-1] in open_ids]
    if not kids:
        return []
    extra, _ = compliance.check(kids, sub_pages, _doc(submittal_pdf),
                                spec_index=citations.index_pages(spec_pages, doc=_doc(spec_pdf)))
    return [f for f in extra if f.status in (Status.deviates, Status.missing)]


def level_full(bid_pdfs: list[str], spec_pdf: Optional[str] = None) -> leveling.LevelingResult:
    return leveling.level_bids(bid_pdfs, spec_pdf=spec_pdf)


def level(bid_pdfs: list[str], spec_pdf: Optional[str] = None) -> list[BidLine]:
    return level_full(bid_pdfs, spec_pdf).matrix


def run_package(spec_pdf: str, submittal_pdf: str, bid_pdfs: list[str], section: Optional[str] = None,
                requirements: Optional[list[Requirement]] = None, store: Optional[Store] = None,
                max_requirements: Optional[int] = None) -> dict[str, Any]:
    """One package end to end. Returns a JSON-ready dict with per-stage seconds and cost."""
    store = store or Store()
    stages: dict[str, Any] = {}
    before = llm.run_totals()

    def mark(name: str, t0: float, **extra: Any) -> None:
        now = llm.run_totals()
        stages[name] = {"seconds": round(time.time() - t0, 2),
                        "usd": round(now["usd"] - before["usd"] - sum(s.get("usd", 0) for s in stages.values()), 6),
                        **extra}

    t0 = time.time()
    if requirements is None:
        requirements = extract(spec_pdf, section)
    if max_requirements:
        requirements = requirements[:max_requirements]
    store.put_requirements(requirements)
    mark("extract_requirements", t0, requirements=len(requirements))

    t0 = time.time()
    full = comply_full(spec_pdf, requirements, submittal_pdf)
    findings = full["findings"]
    store.put_findings(findings, run="package")
    mark("check_submittal", t0, findings=len(findings),
         handed_off=len(store.review_queue()))

    t0 = time.time()
    result = level_full(bid_pdfs, spec_pdf)
    mark("level_bids", t0, bids=len(bid_pdfs), issues=len(result.issues))

    tot = llm.run_totals()
    return {
        "requirements": [r.model_dump(mode="json") for r in requirements],
        "findings": [f.model_dump(mode="json") for f in findings],
        **({"raw_findings": [f.model_dump(mode="json") for f in full["raw_findings"]], "merges": full["merges"]}
           if full["merges"] or full["raw_findings"] is not full["findings"] else {}),
        **({"status": config.ASSIST_ONLY_STATUS} if config.offline() else {}),
        "review_queue": store.review_queue(),
        "leveling": result.model_dump(mode="json"),
        "stages": stages,
        "cost": {k: (round(tot[k] - before[k], 6) if isinstance(tot[k], float) else tot[k] - before[k])
                 for k in ("calls", "input_tokens", "output_tokens", "usd")},
    }


def recommendation(result: leveling.LevelingResult) -> Optional[AwardRecommendation]:
    return result.recommendation
