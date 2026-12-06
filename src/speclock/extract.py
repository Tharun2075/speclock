"""Requirement extraction: spec PDF pages -> list[Requirement] with verified quotes.

The model reads page chunks (lines prefixed "p<N>:") and returns requirements
with an exact quote; every quote is checked against the page it cites and
requirements whose quote is not found are dropped (fail closed).
"""
from __future__ import annotations

import logging
import os
import re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, Optional

from pydantic import BaseModel, Field

from speclock import citations, config, llm
from speclock.schemas import Requirement, Source
from speclock.state import screen_text

log = logging.getLogger("speclock.extract")
PROMPTS = Path(__file__).resolve().parents[2] / "prompts"

KINDS = ["rating", "voltage", "short-circuit", "standard", "testing", "submittal",
         "material", "installation", "warranty", "other"]


def prompt(name: str) -> str:
    return (PROMPTS / f"{name}.md").read_text()


class RawReq(BaseModel):
    paragraph: str
    text: str
    kind: str = "other"
    parameter: Optional[str] = None
    value: Optional[str] = None
    unit: Optional[str] = None
    page: int
    quote: str


class RawReqs(BaseModel):
    requirements: list[RawReq] = Field(default_factory=list)


def page_block(pages: list[Any], doc: str, screen: bool = True) -> tuple[str, list]:
    """Render pages as 'p<N>: line' text; instruction-like lines are redacted and returned."""
    out, hits = [], []
    for p in pages:
        text = p.text
        # Wave 25A: OCR'd pages carry one marker line (text-layer pages are rendered exactly as before)
        if getattr(p, "low_quality", False):
            out.append(f"[page {p.page}: no usable text ({getattr(p, 'unreadable_reason', '') or 'low-quality scan'}); "
                       "nothing on this page can be quoted or relied on]")
        elif getattr(p, "text_source", "") == "ocr":
            out.append(f"[page {p.page}: OCR text of a scanned image; quote it exactly as shown, misreads included]")
        if screen:
            text, h = screen_text(doc, p.page, text)
            hits.extend(h)
        out.extend(f"p{p.page}: {ln}" for ln in text.splitlines() if ln.strip())
    return "\n".join(out), hits


def chunks(pages: list[Any], max_chars: Optional[int] = None) -> list[list[Any]]:
    if max_chars is None:  # a small local model answers in short windows so the JSON fits its output cap
        max_chars = int(os.environ.get("SPECLOCK_CHUNK_CHARS", "4000" if config.offline() else "12000"))
    out, cur, size = [], [], 0
    for p in pages:
        n = len(p.text)
        if cur and size + n > max_chars:
            out.append(cur)
            cur, size = [], 0
        cur.append(p)
        size += n
    if cur:
        out.append(cur)
    return out


def section_of(pages: list[Any]) -> str:
    for p in pages[:3]:
        m = re.search(r"SECTION\s+(\d{2}\s?\d{2}\s?\d{2})", p.text)
        if m:
            d = re.sub(r"\D", "", m.group(1))
            return f"{d[:2]} {d[2:4]} {d[4:]}"
    return "unknown"


def extract(pages: list[Any], doc: str, section: Optional[str] = None,
            model: Optional[str] = None) -> tuple[list[Requirement], dict]:
    """Extract requirements. Returns (requirements, report) with dropped-quote and cost details."""
    section = section or section_of(pages)
    index = citations.index_pages(pages, doc=doc)
    usage = llm.Usage(model=model or config.MAIN_MODEL)
    reqs: list[Requirement] = []
    counters: dict[str, int] = {}
    hits_all = []
    jobs = []
    for part in chunks(pages):
        block, hits = page_block(part, doc)
        hits_all.extend(hits)
        jobs.append(f"Specification section {section}, document {doc}.\n<document>\n{block}\n</document>")
    sysm = prompt("extract")
    def run_window(user):
        try:
            return llm.complete_json(sysm, user, RawReqs, model=model)
        except llm.LLMError as e:  # a window the model cannot answer yields no requirements (recall drops, nothing is invented)
            return None, str(e)[:200]
    with ThreadPoolExecutor(max_workers=config.WORKERS) as pool:
        outs = list(pool.map(run_window, jobs))
    failed_windows = [o[1] for o in outs if o[0] is None]
    outs = [o for o in outs if o[0] is not None]
    for raw, u in outs:
        usage.add(u)
        for r in raw.requirements:
            para = r.paragraph.strip().rstrip(".") or "0"
            counters[para] = counters.get(para, 0) + 1
            reqs.append(Requirement(
                id=f"{section}-{para}-r{counters[para]}", section=section, paragraph=para,
                text=r.text, category=r.kind if r.kind in KINDS else "other",
                parameter=r.parameter, value=r.value, unit=r.unit,
                sources=[Source(doc=doc, page=r.page, quote=r.quote)],
            ))
    res = citations.verify(reqs, index)
    report = {"section": section, "doc": doc, "extracted": len(reqs), "kept": len(res.kept),
              "dropped": [{"id": d["id"], "failures": d["failures"]} for d in res.dropped],
              "normalized_quotes": res.normalized,
              "failed_windows": failed_windows, "injection_hits": [h.__dict__ for h in hits_all], "usage": usage.to_dict()}
    return res.kept, report
