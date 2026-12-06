"""SpecLock MCP server (stdio): extract_requirements, check_submittal, level_bids.

Every tool returns one JSON object: {"result": ..., "confidence": 0..1, "sources": [...],
"handoffs": [...], "usage": {...}}. `result` uses the schemas in speclock.schemas.
Nothing here awards a contract or approves a submittal; unsure items carry a hand-off.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Optional

from mcp.server.fastmcp import FastMCP

from . import config, inputs, llm, pipeline
from .confidence import review_band
from .schemas import Requirement
from .store import Store

mcp = FastMCP("speclock")
STORE = Store()


def _usage(before: dict) -> dict:
    now = llm.run_totals()
    return {"calls": now["calls"] - before["calls"],
            "input_tokens": now["input_tokens"] - before["input_tokens"],
            "output_tokens": now["output_tokens"] - before["output_tokens"],
            "usd": round(now["usd"] - before["usd"], 6)}


def _assist(out: dict[str, Any]) -> dict[str, Any]:
    """Offline: stamp the reply with the Offline Assist fields. Online replies are unchanged."""
    info = config.offline_assist_info()
    if info:
        out.update(info)
    return out


def _ocr(out: dict[str, Any], paths: list[str]) -> dict[str, Any]:
    """Wave 25A: label OCR'd pages and hand off low-quality scans. Adds keys only when a page was OCR'd,
    so text-layer replies are unchanged."""
    from .parsers.ocr import pages_for
    pages = pages_for([Path(p).stem for p in paths])
    if not pages:
        return out
    out["ocr_pages"] = pages
    out["ocr_note"] = ("Pages labelled OCR were read from a scanned image; their quotes are verified against "
                       "the OCR text, and values OCR was unsure of show as [?]. Check the cited page image "
                       "before relying on a value. Pages with no usable text are never used for a verdict.")
    low = [p for p in pages if p["low_quality"]]
    out["handoffs"] = list(out.get("handoffs") or []) + [
        {"to": "document control", "reason": f"{p['doc']} page {p['page']}: {p.get('reason', '')}"} for p in low]
    if low:
        out["confidence"] = min(out.get("confidence", 0.2), 0.2)
    return out


def _need(path: str) -> str:
    """Refuse a path that is not a readable PDF (traversal, wrong type, too large) before anything is read."""
    inputs.check_pdf(path, require_suffix=True)
    return path


@mcp.tool()
def extract_requirements(spec_pdf: str, section: Optional[str] = None,
                         max_requirements: Optional[int] = None) -> dict[str, Any]:
    """Extract requirements (with page + exact quote) from a specification PDF.

    Items whose quote cannot be found on the cited page are dropped, never guessed.
    """
    before = llm.run_totals()
    reqs = pipeline.extract(_need(spec_pdf), section)
    if max_requirements:
        reqs = reqs[:max_requirements]
    STORE.put_requirements(reqs)
    return _ocr(_assist({
        "result": {"requirements": [r.model_dump(mode="json") for r in reqs]},
        # share of items that kept a verified citation is 1.0 by construction (fail closed);
        # an empty result is low confidence so a person looks at it
        "confidence": 0.9 if reqs else 0.2,
        "sources": [r.sources[0].model_dump() for r in reqs[:50]] or [],
        "handoffs": [] if reqs else [{"to": "engineer of record", "reason": "No requirement could be verified in this document."}],
        "usage": _usage(before),
    }), [spec_pdf])


@mcp.tool()
def check_submittal(spec_pdf: str, submittal_pdf: str, requirements: Optional[list[dict]] = None,
                    max_requirements: Optional[int] = None) -> dict[str, Any]:
    """Check a submittal PDF against a spec: complies / deviates / missing / unsure per requirement.

    Unsure or low-confidence findings carry a hand-off to a person. Pass `requirements` (from
    extract_requirements) to skip extraction.
    """
    before = llm.run_totals()
    _need(spec_pdf), _need(submittal_pdf)
    reqs = ([Requirement.model_validate(r) for r in requirements] if requirements
            else pipeline.extract(spec_pdf))
    if max_requirements:
        reqs = reqs[:max_requirements]
    full = pipeline.comply_full(spec_pdf, reqs, submittal_pdf)
    findings = full["findings"]
    STORE.put_requirements(reqs)
    STORE.put_findings(findings, run="mcp")
    conf = min((f.confidence for f in findings), default=0.0)
    result: dict[str, Any] = {"findings": [f.model_dump(mode="json") for f in findings]}
    if full["merges"]:  # SPECLOCK_DEDUP: the raw rows stay beside the merged report
        result["raw_findings"] = [f.model_dump(mode="json") for f in full["raw_findings"]]
        result["merges"] = full["merges"]
    if config.offline():
        result["status"] = config.ASSIST_ONLY_STATUS
        result.update(config.offline_assist_info())
    return _ocr({
        "result": result,
        "confidence": round(conf, 3),
        "confidence_meaning": "review-order score, shown as band " + review_band(conf) + "; not a probability",
        "sources": [s.model_dump() for f in findings[:50] for s in f.sources[:1]],
        "handoffs": [{"requirement_id": f.requirement_id, **f.handoff.model_dump()}
                     for f in findings if f.handoff],
        "usage": _usage(before),
    }, [spec_pdf, submittal_pdf])


@mcp.tool()
def level_bids(bid_pdfs: list[str]) -> dict[str, Any]:
    """Level 2-4 bid PDFs: scope matrix, exclusions, gap prices, arithmetic checks, recommendation.

    The recommendation is for human approval only; it is never an award.
    """
    before = llm.run_totals()
    if not 2 <= len(bid_pdfs) <= 4:
        raise ValueError("give between 2 and 4 bid PDFs")
    res = pipeline.level_full([_need(p) for p in bid_pdfs])
    rec = res.recommendation
    return _assist({
        "result": json.loads(res.model_dump_json()),
        "confidence": rec.confidence,
        "sources": [s.model_dump() for s in rec.sources],
        "handoffs": ([{"to": "buyer's authorised signatory",
                       "reason": "Approve or reject this recommendation; SpecLock does not award."}]),
        "usage": _usage(before),
    })


def main() -> None:
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
