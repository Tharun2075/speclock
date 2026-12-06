"""Fail-closed citation check: every (doc, page, quote) must exist in the parsed input.

verify(findings, spans) keeps an item only when ALL its sources are found on the
cited page of the cited document; everything else is dropped and logged.
Matching ignores whitespace, line breaks, soft hyphens, line-wrap hyphenation,
typographic quote/dash variants and the cited page's own "p<N>:" line labels;
it never ignores letters, digits or word order.

OCR'd pages (SPECLOCK_OCR, parsers/ocr.py) are verified against the SAME OCR text the model read,
with the exact-quote rule unchanged. On those pages only, a short fixed list of OCR confusions is
folded on both sides (ocr_fold): ligatures (ff, fi, fl, ffi, ffl), whitespace, and I / l / 1 / |
inside the pound-unit tokens lb, lbs, lbf (after a number: "50 Ib", "50 1b"; alone: "Ib/ft").
Nothing else is folded; a quote with any other difference fails.
"""
from __future__ import annotations

import json
import logging
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable, Mapping

log = logging.getLogger("speclock.citations")

_TRANS = str.maketrans({
    "‘": "'", "’": "'", "“": '"', "”": '"',
    "–": "-", "—": "-", "−": "-", " ": " ", "­": "",
    "ﬁ": "fi", "ﬂ": "fl",
})
_WS = re.compile(r"\s+")


def norm(s: str) -> str:
    """Canonical form for matching; also drops the space at a line-end hyphen break."""
    s = s.translate(_TRANS)
    s = re.sub(r"-\s*\n\s*", "-", s)
    return _WS.sub(" ", s).strip()


def _squash(s: str) -> str:
    """Whitespace-free form: tolerates line breaks inside table cells and words."""
    return _WS.sub("", s.translate(_TRANS))


class PageIndex(dict):
    """(doc, page) -> page text. Built from parser Pages or a plain mapping.
    `ocr_pages` holds the keys whose text came from OCR (verified with ocr_fold too)."""

    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self.ocr_pages: set[tuple[str, int]] = set()
        self.vision_pages: set[tuple[str, int]] = set()  # OCR pages whose text is a vision transcript


def index_pages(pages: Iterable[Any], doc: str | None = None) -> PageIndex:
    """Index parser Pages. `doc` overrides Page.doc (several inputs share a file stem)."""
    idx = PageIndex()
    for p in pages:
        parts = [p.text] + [" ".join(c for c in row) for t in getattr(p, "tables", []) for row in t.rows]
        key = (doc or p.doc, p.page)
        idx[key] = "\n".join(parts)
        if getattr(p, "text_source", "") == "ocr":
            idx.ocr_pages.add(key)
            if getattr(p, "vision", False):
                idx.vision_pages.add(key)
    return idx


def index_pdf(path: str | Path, doc: str | None = None) -> PageIndex:
    from speclock.parsers.pdf import read_pdf

    return index_pages(read_pdf(path), doc=doc or Path(path).stem)


def merge(*indexes: Mapping[tuple[str, int], str]) -> PageIndex:
    out = PageIndex()
    for i in indexes:
        out.update(i)
        out.ocr_pages |= getattr(i, "ocr_pages", set())
        out.vision_pages |= getattr(i, "vision_pages", set())
    return out


def _as_index(spans: Any) -> PageIndex:
    if isinstance(spans, dict):
        return spans
    return index_pages(spans)


# Wave 13A: the model reads pages as "p<N>: line" text, so a quote that runs over several lines can
# carry the line labels inside it ("... rated p58: 600 V ..."). Only the cited page's own label is
# removed; a label of another page means the quote joins two pages and still fails.
_WRAP_HYPHEN = re.compile(r"(?<=[A-Za-z])-[ \t]*\n\s*(?=[a-z])")


def strip_page_labels(quote: str, page: int) -> str:
    """Remove the "p<page>:" line labels the prompt format adds; nothing else."""
    return re.sub(rf"(?:^|(?<=\s))[pP]{int(page)}:(?=\s|$)", " ", quote)


def _dehyphen(s: str) -> str:
    """Whitespace-free form with line-wrap hyphenation joined ("compli-\nance" -> "compliance")."""
    return _squash(_WRAP_HYPHEN.sub("", s.translate(_TRANS)))


def _on_page(q: str, text: str, ocr: bool = False) -> bool:
    if norm(q) in norm(text) or _squash(q) in _squash(text) or _dehyphen(q) in _dehyphen(text):
        return True
    return ocr and _dehyphen(ocr_fold(q)) in _dehyphen(ocr_fold(text))


# OCR confusions folded on OCR'd pages only (fixed list, see module doc).
_OCR_LIG = str.maketrans({"ﬀ": "ff", "ﬁ": "fi", "ﬂ": "fl", "ﬃ": "ffi", "ﬄ": "ffl"})
_OCR_LB_NUM = re.compile(r"(?<=\d)(\s*)[Il1|](bs?|bf)(?![A-Za-z0-9])")
_OCR_LB_WORD = re.compile(r"(?<![A-Za-z0-9])[I|](bs?|bf)(?![A-Za-z0-9])")


def ocr_fold(s: str) -> str:
    """Fold the fixed OCR confusion list (ligatures; I/l/1/| in lb, lbs, lbf); whitespace is
    already ignored by the matcher."""
    s = s.translate(_OCR_LIG)
    s = _OCR_LB_NUM.sub(lambda m: m.group(1) + "l" + m.group(2), s)
    return _OCR_LB_WORD.sub(lambda m: "l" + m.group(1), s)


def resolve_source(src: Any, index: PageIndex) -> tuple[str | None, str | None]:
    """(why it failed or None, normalized quote when page labels had to be removed, else None).

    Raw quote first; then the quote without its "p<page>:" labels. Line-wrap whitespace and
    hyphenation are tolerated on both tries. Any other difference fails (fail closed)."""
    doc, page, quote = _get(src, "doc"), _get(src, "page"), _get(src, "quote")
    if not quote or not str(quote).strip():
        return "empty quote", None
    text = index.get((doc, page))
    if text is None:
        if not any(d == doc for d, _ in index):
            return f"unknown document {doc!r}", None
        return f"page {page} not in {doc!r}", None
    ocr = (doc, page) in getattr(index, "ocr_pages", ())
    if _on_page(str(quote), text, ocr):
        return None, None
    stripped = strip_page_labels(str(quote), page)
    if stripped != str(quote) and norm(stripped) and _on_page(stripped, text, ocr):
        return None, norm(stripped)
    return f"quote not found on {doc} p{page}", None


def check_source(src: Any, index: PageIndex) -> str | None:
    """None when the quote is on the cited page, else the reason it failed."""
    return resolve_source(src, index)[0]


def _get(obj: Any, key: str):
    return obj.get(key) if isinstance(obj, dict) else getattr(obj, key, None)


def _set_quote(src: Any, quote: str) -> None:
    if isinstance(src, dict):
        src["quote"] = quote
    else:
        src.quote = quote


@dataclass
class VerifyResult:
    kept: list = field(default_factory=list)
    dropped: list = field(default_factory=list)   # [{"item": ..., "failures": [...]}]
    normalized: list = field(default_factory=list)  # [{"id", "doc", "page", "raw", "normalized"}]
    checked: int = 0
    found: int = 0

    @property
    def all_found(self) -> bool:
        return self.checked == self.found

    def summary(self) -> dict:
        return {"sources_checked": self.checked, "sources_found": self.found,
                "items_kept": len(self.kept), "items_dropped": len(self.dropped),
                "quotes_normalized": len(self.normalized)}


def verify(findings: Iterable[Any], spans: Any) -> VerifyResult:
    """Keep items whose every source verifies; drop and log the rest (fail closed).

    findings: Finding / Requirement / BidLine objects or dicts with a "sources" list.
    spans: a PageIndex or an iterable of parser Pages.
    """
    index = _as_index(spans)
    res = VerifyResult()
    for item in findings:
        sources = _get(item, "sources") or []
        failures = []
        for s in sources:
            res.checked += 1
            why, fixed = resolve_source(s, index)
            if why is None:
                res.found += 1
                if fixed is not None:  # keep the clean quote on the item, the raw one in the log
                    res.normalized.append({"id": _get(item, "requirement_id") or _get(item, "id"),
                                           "doc": _get(s, "doc"), "page": _get(s, "page"),
                                           "raw": str(_get(s, "quote")), "normalized": fixed})
                    _set_quote(s, fixed)
            else:
                failures.append({"doc": _get(s, "doc"), "page": _get(s, "page"),
                                 "quote": str(_get(s, "quote"))[:200], "why": why})
        if not sources:
            failures.append({"why": "no sources"})
        if failures:
            ident = _get(item, "requirement_id") or _get(item, "id") or _get(item, "scope_item")
            log.warning("citation check dropped %s: %s", ident, json.dumps(failures)[:500])
            res.dropped.append({"item": item, "id": ident, "failures": failures})
        else:
            res.kept.append(item)
    return res
