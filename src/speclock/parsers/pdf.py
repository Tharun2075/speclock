"""Page-span PDF reader.

read_pdf(path) yields one Page per PDF page with
  - lines:  text lines with their bounding box (points, top-left origin)
  - tables: tables as row lists, found by a cascade (ruled lines first, then text alignment)
Pages with no text layer fall back to pypdfium2 text, flagged via Page.text_source; a page that still
has no real text is OCR'd when SPECLOCK_OCR is on (see parsers/ocr.py).
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterator, Optional, Sequence

import pdfplumber
import pypdfium2

from .. import inputs

from .ocr import (LOW_QUALITY_MSG, MIN_IMAGE_COVER, NO_TEXT_MSG, enabled as ocr_enabled, has_real_text,
                  ocr_page, register, register_no_text)

LINES_SETTINGS = {"vertical_strategy": "lines", "horizontal_strategy": "lines"}
TEXT_SETTINGS = {
    "vertical_strategy": "text",
    "horizontal_strategy": "text",
    "min_words_vertical": 3,
    "min_words_horizontal": 2,
    "snap_tolerance": 3,
    "join_tolerance": 3,
}
_NUM = re.compile(r"\d")
# word gap scaled to font size: fixed 3pt tolerance glues words in tight vendor tables
WORD_OPTS = {"x_tolerance_ratio": 0.15}


@dataclass
class Line:
    text: str
    page: int
    x0: float
    top: float
    x1: float
    bottom: float


@dataclass
class Table:
    page: int
    rows: list[list[str]]
    bbox: tuple[float, float, float, float]
    strategy: str  # "lines" | "text"

    @property
    def n_rows(self) -> int:
        return len(self.rows)


@dataclass
class Page:
    doc: str
    page: int  # 1-based
    width: float
    height: float
    lines: list[Line] = field(default_factory=list)
    tables: list[Table] = field(default_factory=list)
    text_source: str = "pdfplumber"  # or "pypdfium2" when no positioned chars exist, "ocr" for OCR'd pages
    ocr_confidence: Optional[float] = None  # 0-100 page confidence, OCR'd pages only
    low_quality: bool = False  # image page with no usable text (OCR off, or OCR under the floor): fail closed
    unreadable_reason: str = ""  # why low_quality is set (shown in hand-offs)
    vision: bool = False  # SPECLOCK_SCAN_VISION: the lines are a Claude vision transcript, not tesseract

    @property
    def text(self) -> str:
        return "\n".join(l.text for l in self.lines)


def _clean_rows(raw: Sequence[Sequence[Optional[str]]]) -> list[list[str]]:
    rows = []
    for r in raw:
        cells = [(c or "").replace("\n", " ").strip() for c in r]
        if any(cells):
            rows.append(cells)
    return rows


def _useful(rows: list[list[str]], min_rows: int, need_numbers: bool) -> bool:
    if len(rows) < min_rows or max(len(r) for r in rows) < 2:
        return False
    filled = [r for r in rows if sum(1 for c in r if c) >= 2]
    if len(filled) < min_rows:
        return False
    if need_numbers:
        numeric = sum(1 for r in filled if any(_NUM.search(c) for c in r[1:]))
        return numeric >= max(2, len(filled) // 3)
    return True


def _cell_text(t, words) -> list[list[Optional[str]]]:
    """Fill cells with whole words (by word centre) so a value is never cut between columns."""
    raw = []
    for row in t.rows:
        cells = []
        for c in row.cells:
            if c is None:
                cells.append(None)
                continue
            x0, top, x1, bottom = c
            inside = [w for w in words
                      if x0 <= (w["x0"] + w["x1"]) / 2 < x1 and top <= (w["top"] + w["bottom"]) / 2 < bottom]
            inside.sort(key=lambda w: (round(w["top"]), w["x0"]))
            cells.append(" ".join(w["text"] for w in inside))
        raw.append(cells)
    return raw


def _tables(pg) -> list[Table]:
    """Cascade: ruled tables first; if none, text-aligned tables that carry numbers."""
    out: list[Table] = []
    words = pg.extract_words(**WORD_OPTS)
    for t in pg.find_tables(LINES_SETTINGS):
        rows = _clean_rows(_cell_text(t, words))
        if rows and _useful(rows, 2, need_numbers=False):
            out.append(Table(pg.page_number, rows, tuple(t.bbox), "lines"))
    if out:
        return out
    for t in pg.find_tables(TEXT_SETTINGS):
        rows = _clean_rows(_cell_text(t, words))
        if rows and _useful(rows, 3, need_numbers=True):
            out.append(Table(pg.page_number, rows, tuple(t.bbox), "text"))
    return out


def _lines(pg) -> list[Line]:
    out = []
    for d in pg.extract_text_lines(layout=False, strip=True, return_chars=False, **WORD_OPTS):
        txt = d["text"].strip()
        if txt:
            out.append(Line(txt, pg.page_number, d["x0"], d["top"], d["x1"], d["bottom"]))
    return out


def _pdfium_lines(pdf: pypdfium2.PdfDocument, index: int) -> list[Line]:
    page = pdf[index]
    w, h = page.get_size()
    txt = page.get_textpage().get_text_range()
    rows = [s.strip() for s in txt.splitlines() if s.strip()]
    # no positions from this path: spread lines evenly so ordering survives
    step = h / max(len(rows), 1)
    return [Line(s, index + 1, 0.0, i * step, w, (i + 1) * step) for i, s in enumerate(rows)]


def _image_cover(pg) -> float:
    area = float(pg.width) * float(pg.height) or 1.0
    cover = 0.0
    for im in pg.images:
        w = max(0.0, min(float(im["x1"]), float(pg.width)) - max(float(im["x0"]), 0.0))
        h = max(0.0, min(float(im["bottom"]), float(pg.height)) - max(float(im["top"]), 0.0))
        cover += w * h
    return min(1.0, cover / area)


def _apply_ocr(page: Page, path: Path, doc: str, vision: bool = True) -> None:
    """Replace an image-only page's (empty) text with OCR text; a low-confidence or empty read keeps no text."""
    res = ocr_page(path, page.page)
    register(doc, page.page, res)
    page.text_source = "ocr"
    page.ocr_confidence = round(res.confidence, 1)
    page.low_quality = res.low_quality or res.words == 0
    if page.low_quality:
        page.unreadable_reason = f"{LOW_QUALITY_MSG} (OCR confidence {page.ocr_confidence})"
    page.lines = [] if page.low_quality else [
        Line(l.text, page.page, l.x0, l.top, l.x1, l.bottom) for l in res.lines]
    from .. import scan_vision
    if vision and scan_vision.mode():
        scan_vision.reread(page, path, res)


def _no_text(page: Page, doc: str) -> None:
    """OCR off (or tesseract missing): an image page with no real text is flagged, never read as empty."""
    page.low_quality = True
    page.unreadable_reason = NO_TEXT_MSG
    register_no_text(doc, page.page)


def read_pdf(path: str | Path, pages: Optional[Sequence[int]] = None,
             with_tables: bool = True, vision: bool = True) -> Iterator[Page]:
    """Yield Page objects (1-based page numbers). `pages` limits to the given 1-based pages.
    vision=False keeps tesseract text only (bid leveling: prices and totals are never read from a vision transcript)."""
    path = Path(path)
    inputs.check_pdf(path)
    doc = path.stem
    wanted = set(pages) if pages else None
    pdfium = None
    try:
        pdf_cm = pdfplumber.open(path)
    except Exception as e:  # truncated or malformed file: stop with a plain error, never guess
        raise inputs.InputError(f"could not read PDF ({type(e).__name__}): {path}. Fix: send a complete copy.") from e
    with pdf_cm as pdf:
        if len(pdf.pages) > inputs.max_pages():
            raise inputs.InputError(f"too many pages ({len(pdf.pages)}; limit {inputs.max_pages()}): {path}. "
                                    "Fix: split it or raise SPECLOCK_MAX_PDF_PAGES.")
        for pg in pdf.pages:
            n = pg.page_number
            if wanted and n not in wanted:
                continue
            page = Page(doc, n, float(pg.width), float(pg.height))
            page.lines = _lines(pg)
            if not page.lines:
                pdfium = pdfium or pypdfium2.PdfDocument(str(path))
                page.lines = _pdfium_lines(pdfium, n - 1)
                page.text_source = "pypdfium2"
            if not has_real_text(page.text) and _image_cover(pg) >= MIN_IMAGE_COVER:
                if ocr_enabled():
                    _apply_ocr(page, path, doc, vision)
                else:
                    _no_text(page, doc)
            if with_tables:
                page.tables = _tables(pg)
            pg.flush_cache()
            yield page
    if pdfium is not None:
        pdfium.close()


# UFGS tailoring brackets may precede a heading number: "[2.2.2.4", "][2.2.2.5", "]2.2.3"
_PARA = re.compile(r"^[\[\]]*(?:PART\s+\d\b|(\d+\.\d+(?:\.\d+)*)\s+[A-Z\"'(])")


def numbered_paragraphs(pages: Sequence[Page]) -> list[tuple[str, int, str]]:
    """Numbered spec paragraph headings (e.g. '2.3.1 Circuit Breakers') -> (number, page, line).
    Lines sitting inside a found table are skipped so ratings tables are not read as headings."""
    out = []
    for p in pages:
        boxes = [t.bbox for t in p.tables]
        for l in p.lines:
            m = _PARA.match(l.text)
            if not m or not m.group(1):
                continue
            if any(b[0] - 1 <= l.x0 and l.x1 <= b[2] + 1 and b[1] - 1 <= l.top and l.bottom <= b[3] + 1
                   for b in boxes):
                continue
            out.append((m.group(1), p.page, l.text))
    return out
