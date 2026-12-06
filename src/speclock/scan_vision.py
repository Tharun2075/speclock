"""Wave 35A: re-read weak scanned pages with Claude vision (flag SPECLOCK_SCAN_VISION, a release default since W36; SPECLOCK_PROFILE=baseline opts out).

A page tesseract read badly (low confidence, or a digit word withheld as "[?]") is transcribed again from
the page image, in bands so the image is never downscaled, with no requirement in the prompt. The
transcript replaces the tesseract lines for that page, so the normal pipeline reads it and the citation
verifier checks quotes against the SAME transcript (the page stays an OCR page, ocr_fold applies).

Fail closed. Mode 1 (SPECLOCK_SCAN_VISION=1): vision text may produce "deviates" rows (they still need a
verified quote); a "complies" row citing a vision page becomes unsure; "missing" on an OCR page is already
unsure (ocr_missing_unsure). Mode 2 (=2): a complies row on a vision page survives only when every number
in its requirement quote is in its submittal quote AND in the raw tesseract text of that page.
A transcript that is empty or mostly "[?]" is discarded and the tesseract lines stay.
Transcripts are cached on disk by (pdf sha256, page, model): re-scoring costs nothing."""
from __future__ import annotations

import base64  # noqa: F401
import hashlib
import io
import os
import re
from pathlib import Path
from typing import Any, Optional

MODEL = os.environ.get("SPECLOCK_VISION_MODEL", "claude-sonnet-5-5")
DPI = 200
BAND_PX = 760
OVERLAP_PX = 40
MAX_EDGE = 1568
WEAK_CONF = float(os.environ.get("SPECLOCK_VISION_WEAK_CONF", "85"))
MAX_UNREADABLE = 0.15
UNREADABLE = "[?]"

SYSTEM = ("You transcribe scanned construction-submittal pages. Copy the text exactly as printed, line by line, "
          "in reading order, including numbers, units, model numbers and table cells (separate cells with two "
          "spaces). Never correct, summarise or guess. Write [?] for any word or number you cannot read with "
          "certainty. Output only the transcript.")
USER = ("Transcribe each image. The images are consecutive horizontal bands of one page and may overlap by a few "
        "pixels: do not repeat a line that is cut by a band edge. Start each band with a line `=== BAND n ===`.")

_RAW: dict[tuple[str, int], str] = {}  # (doc, page) -> raw tesseract text, for the mode-2 number guard
_NUM = re.compile(r"\d+(?:[.,]\d+)*")


def mode() -> int:
    from . import config
    if config.offline():  # page images must never leave the machine in offline mode
        return 0
    v = os.environ.get("SPECLOCK_SCAN_VISION", "").strip().lower()
    if v in ("", "0", "off", "false", "no"):
        return 0
    return 2 if v == "2" else 1


def _cache_dir() -> Path:
    return Path(os.environ.get("SPECLOCK_VISION_CACHE") or (Path.home() / ".cache" / "speclock-vision"))


def _sha(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()[:24]


def is_weak(page: Any, res: Any) -> bool:
    if page.low_quality or res.confidence < WEAK_CONF:
        return True
    return any(UNREADABLE in l.text for l in res.lines)


def _bands(path: Path, page_no: int, rotation: int) -> list[bytes]:
    import pypdfium2
    from PIL import Image
    from .parsers.ocr import _TURN
    doc = pypdfium2.PdfDocument(str(path))
    try:
        img = doc[page_no - 1].render(scale=DPI / 72.0, grayscale=True).to_pil().convert("L")
    finally:
        doc.close()
    if rotation:
        img = img.transpose(_TURN[rotation])
    if img.width > MAX_EDGE:
        s = MAX_EDGE / img.width
        img = img.resize((MAX_EDGE, max(1, int(img.height * s))), Image.Resampling.LANCZOS)
    out, top = [], 0
    while top < img.height:
        bot = min(img.height, top + BAND_PX)
        buf = io.BytesIO()
        img.crop((0, top, img.width, bot)).save(buf, format="PNG")
        out.append(buf.getvalue())
        if bot >= img.height:
            break
        top = bot - OVERLAP_PX
    return out


def _clean(text: str) -> list[str]:
    lines, prev = [], None
    for raw in text.splitlines():
        s = raw.strip()
        if not s or re.fullmatch(r"=+\s*BAND\s*\d+\s*=+", s, re.I):
            continue
        if s == prev:
            continue
        lines.append(s)
        prev = s
    return lines


def transcribe(path: Path, page_no: int, rotation: int) -> Optional[list[str]]:
    from . import llm
    cdir = _cache_dir()
    cf = cdir / f"{_sha(path)}_{page_no}_{MODEL}.txt"
    if cf.exists():
        text = cf.read_text(encoding="utf-8")
    else:
        text, _ = llm.complete_vision(SYSTEM, USER, _bands(path, page_no, rotation), model=MODEL, max_tokens=8000)
        cdir.mkdir(parents=True, exist_ok=True)
        tmp = cf.with_suffix(".tmp")
        tmp.write_text(text, encoding="utf-8")
        tmp.replace(cf)
    lines = _clean(text)
    words = " ".join(lines).split()
    if not words or sum(UNREADABLE in w for w in words) / len(words) > MAX_UNREADABLE:
        return None
    return lines


def reread(page: Any, path: Path, res: Any) -> None:
    """Swap a weak OCR page's lines for the vision transcript. Any failure keeps the tesseract result."""
    if not is_weak(page, res):
        return
    _RAW[(page.doc, page.page)] = "\n".join(l.text for l in res.lines)
    try:
        lines = transcribe(Path(path), page.page, res.rotation)
    except Exception:  # fail closed: budget cap, network, refusal, bad render
        return
    if not lines:
        return
    from .parsers.pdf import Line
    h = max(page.height, 1.0) if hasattr(page, "height") else 1000.0
    w = getattr(page, "width", 612.0)
    step = h / (len(lines) + 1)
    page.lines = [Line(t, page.page, 0.0, i * step, w, (i + 1) * step) for i, t in enumerate(lines)]
    page.vision = True
    page.low_quality = False
    page.unreadable_reason = ""


def _nums(s: str) -> set[str]:
    return {n.replace(",", "") for n in _NUM.findall(s or "")}


def guard_complies(requirements: list, findings: list, vision_pages, audit: Optional[list] = None) -> list:
    """Vision text never clears a requirement by itself (see module doc)."""
    keys = set(vision_pages or ())
    if not keys:
        return findings
    from .compliance import unsure_finding
    from .schemas import Status
    reqs = {r.id: r for r in requirements}
    m = mode()
    out = []
    for i, f in enumerate(findings):
        req = reqs.get(f.requirement_id)
        subs = [s for s in f.sources if (s.doc, s.page) in keys]
        if f.status == Status.complies and req is not None and subs:
            ok = False
            if m == 2:
                need = _nums(" ".join(s.quote for s in req.sources[:1]))
                ok = bool(need) and all(
                    need <= _nums(s.quote) and need <= _nums(_RAW.get((s.doc, s.page), "")) for s in subs)
            if not ok:
                if audit is not None and i < len(audit):
                    audit[i]["decided"] = "unsure (complies rested on a vision-read page)"
                f = unsure_finding(req, "Scanned page re-read by vision; a vision read alone cannot clear a "
                                        "requirement, an engineer must check. Model said complies.", f.sources[1:])
        out.append(f)
    return out
