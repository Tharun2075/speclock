"""OCR for scanned / image-only PDF pages (SPECLOCK_OCR, Wave 25A).

A page is OCR'd only when its text layer has no real text (fewer than MIN_TEXT_CHARS letters
or digits after the pdfplumber and pypdfium2 reads). Pages with a real text layer are never
touched, so text-layer results stay byte-identical with OCR on or off.

Per OCR'd page:
  1. rasterise at 300 dpi (pypdfium2, already a dependency),
  2. fix orientation with tesseract OSD (`--psm 0`); when OSD cannot decide, the four
     right-angle turns are tried and the one with the best word confidence is kept,
  3. deskew small tilts: projection-profile search over +-6 degrees (Pillow), bicubic rotation,
     applied when the tilt is 0.5 degrees or more (a tilted page otherwise splits lines),
  4. OCR with tesseract (`--psm 4`, TSV output) -> Lines with word confidence,
  5. page confidence = character-weighted mean word confidence (0-100); a word with a digit read
     under DIGIT_MIN_CONF is replaced by "[?]" so a misread value can never be quoted.
Pages under OCR_MIN_CONF are LOW QUALITY: their text is withheld (no quote can cite them, no
verdict can rest on them) and the run carries the hand-off LOW_QUALITY_MSG.

Tools: tesseract (Apache-2.0) as a command line program; no new Python packages.
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import tempfile
import threading
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from PIL import Image  # Pillow comes with pdfplumber

DPI = 300
MIN_TEXT_CHARS = 20          # fewer letters/digits than this in the text layer = no real text
OCR_MIN_CONF = float(os.environ.get("SPECLOCK_OCR_MIN_CONF", "70"))
OCR_LANG = os.environ.get("SPECLOCK_OCR_LANG", "eng")
LOW_QUALITY_MSG = "low-quality scan, send a better copy"
NO_TEXT_MSG = "scanned page with no text layer and OCR is off (SPECLOCK_OCR=0); send a text PDF or turn OCR on"
# A word that carries a digit and was read with less confidence than this is withheld as "[?]":
# measured on the scanned fixtures, it catches 24 of 26 misread values and hides 26 of 516 good ones.
DIGIT_MIN_CONF = float(os.environ.get("SPECLOCK_OCR_DIGIT_CONF", "85"))
UNREADABLE_WORD = "[?]"
MIN_IMAGE_COVER = 0.25       # an image-only page: images cover at least this share of the page
_ALNUM = re.compile(r"[A-Za-z0-9]")


def enabled() -> bool:
    """SPECLOCK_OCR=0 turns OCR off; default on (Wave 25A, after tests passed)."""
    return os.environ.get("SPECLOCK_OCR", "1") != "0" and available()


def available() -> bool:
    return shutil.which("tesseract") is not None


def has_real_text(text: str) -> bool:
    return len(_ALNUM.findall(text or "")) >= MIN_TEXT_CHARS


@dataclass
class OcrLine:
    text: str
    x0: float
    top: float
    x1: float
    bottom: float
    confs: tuple = ()  # per-word confidence, same order as the words in text


@dataclass
class OcrPage:
    lines: list[OcrLine]
    confidence: float      # 0-100, character-weighted mean word confidence
    rotation: int          # degrees clockwise applied to make the page upright
    skew: float            # degrees of deskew applied (counter-clockwise)
    words: int

    @property
    def low_quality(self) -> bool:
        # a page with no words at all is blank, not a bad scan
        return self.words > 0 and self.confidence < OCR_MIN_CONF


# (path, size, mtime_ns, page) -> OcrPage. The pipeline reads the same PDF several times.
_CACHE: dict[tuple, OcrPage] = {}
_LOCK = threading.Lock()
# doc stem -> {page: info} for labelling output ("OCR") and hand-offs.
_REGISTRY: dict[str, dict[int, dict]] = {}


def _key(path: Path, page: int) -> tuple:
    st = path.stat()
    return (str(path.resolve()), st.st_size, st.st_mtime_ns, page, DPI, OCR_LANG)


def register(doc: str, page: int, res: OcrPage) -> None:
    with _LOCK:
        _REGISTRY.setdefault(doc, {})[page] = {
            "doc": doc, "page": page, "label": "OCR", "confidence": round(res.confidence, 1),
            "low_quality": res.low_quality or res.words == 0, "rotation": res.rotation, "skew": res.skew}
        if res.low_quality or res.words == 0:
            _REGISTRY[doc][page]["reason"] = f"{LOW_QUALITY_MSG} (OCR confidence {round(res.confidence, 1)})"


def register_no_text(doc: str, page: int) -> None:
    with _LOCK:
        _REGISTRY.setdefault(doc, {})[page] = {
            "doc": doc, "page": page, "label": "NO TEXT", "confidence": None, "low_quality": True,
            "reason": NO_TEXT_MSG}


def pages_for(docs) -> list[dict]:
    """OCR page records for the given doc stems (empty when none was OCR'd)."""
    out = []
    for d in docs:
        out.extend(v for _, v in sorted(_REGISTRY.get(d, {}).items()))
    return out


def _tess(img_path: str, *args: str, timeout: int = 180) -> str:
    r = subprocess.run(["tesseract", img_path, "stdout", "-l", OCR_LANG, *args],
                       capture_output=True, text=True, timeout=timeout)
    return r.stdout


def _osd_rotation(img_path: str) -> Optional[int]:
    r = subprocess.run(["tesseract", img_path, "stdout", "--psm", "0"],
                       capture_output=True, text=True, timeout=120)
    m = re.search(r"Rotate:\s*(\d+)", r.stdout)
    c = re.search(r"Orientation confidence:\s*([\d.]+)", r.stdout)
    if not m or not c or float(c.group(1)) < 2.0:
        return None
    return int(m.group(1)) % 360


def _deskew_angle(img: Image.Image) -> float:
    """Tilt estimate: the angle whose row-ink profile is sharpest (text lines run level). Pillow only."""
    scale = 1500 / max(img.size)
    small = img.resize((max(1, int(img.width * scale)), max(1, int(img.height * scale))),
                       Image.Resampling.BILINEAR)
    ink = small.point(lambda v: 255 if v < 140 else 0)
    best, best_score = 0.0, -1.0
    for a in [x / 4 for x in range(-24, 25)]:
        rot = ink.rotate(a, resample=Image.Resampling.BILINEAR, fillcolor=0)
        prof = rot.resize((1, rot.height), Image.Resampling.BOX).tobytes()  # mean ink per row (mode L)
        score = sum((prof[i + 1] - prof[i]) ** 2 for i in range(len(prof) - 1))
        if score > best_score:
            best, best_score = a, score
    return best


# clockwise turn by r degrees (PIL names turns counter-clockwise); lossless
_TURN = {90: Image.Transpose.ROTATE_270, 180: Image.Transpose.ROTATE_180, 270: Image.Transpose.ROTATE_90}


def _parse_tsv(tsv: str, scale: float) -> tuple[list[OcrLine], float, int]:
    rows = [r.split("\t") for r in tsv.splitlines()[1:]]
    groups: dict[tuple, list] = {}
    num = den = 0.0
    words = 0
    for r in rows:
        if len(r) < 12 or r[0] != "5":
            continue
        txt = r[11].strip()
        if not txt:
            continue
        conf = float(r[10])
        if conf < DIGIT_MIN_CONF and re.search(r"\d", txt):
            txt = UNREADABLE_WORD  # never pass on a value OCR is unsure of
        left, top, w, h = (int(r[i]) for i in (6, 7, 8, 9))
        groups.setdefault((int(r[2]), int(r[3]), int(r[4])), []).append((left, top, w, h, txt, conf))
        n = len(txt)
        if conf >= 0:
            num += conf * n
            den += n
        words += 1
    lines = []
    for _, ws in sorted(groups.items(), key=lambda kv: (min(w[1] for w in kv[1]), min(w[0] for w in kv[1]))):
        ws.sort(key=lambda w: w[0])
        x0 = min(w[0] for w in ws); top = min(w[1] for w in ws)
        x1 = max(w[0] + w[2] for w in ws); bottom = max(w[1] + w[3] for w in ws)
        lines.append(OcrLine(" ".join(w[4] for w in ws), x0 * scale, top * scale, x1 * scale, bottom * scale,
                             tuple(w[5] for w in ws)))
    return lines, (num / den if den else 0.0), words


def _ocr_image(img, tmp: str) -> tuple[list[OcrLine], float, int]:
    p = os.path.join(tmp, "page.png")
    img.save(p)
    return _parse_tsv(_tess(p, "--psm", "4", "--dpi", str(DPI), "tsv"), 72.0 / DPI)


def ocr_page(pdf_path: str | Path, page: int) -> OcrPage:
    """OCR one 1-based page. Cached per file version."""
    import pypdfium2

    path = Path(pdf_path)
    key = _key(path, page)
    with _LOCK:
        hit = _CACHE.get(key)
    if hit is not None:
        return hit
    doc = pypdfium2.PdfDocument(str(path))
    try:
        img = doc[page - 1].render(scale=DPI / 72.0, grayscale=True).to_pil().convert("L")
    finally:
        doc.close()
    with tempfile.TemporaryDirectory(prefix="speclock-ocr-") as tmp:
        raw = os.path.join(tmp, "raw.png")
        img.save(raw)
        rot = _osd_rotation(raw)
        tries = [rot] if rot is not None else [0, 90, 180, 270]
        best: Optional[OcrPage] = None
        for r in tries:
            im = img.transpose(_TURN[r]) if r else img  # lossless right-angle turn
            skew = _deskew_angle(im)
            if abs(skew) >= 0.5:
                im = im.rotate(skew, resample=Image.Resampling.BICUBIC, expand=True, fillcolor=255)
            lines, conf, words = _ocr_image(im, tmp)
            cand = OcrPage(lines, conf, r, skew, words)
            if best is None or (cand.confidence, cand.words) > (best.confidence, best.words):
                best = cand
            if rot is None and words and conf >= OCR_MIN_CONF + 15:
                break  # upright and clean: no need to try the other turns
    assert best is not None
    with _LOCK:
        _CACHE[key] = best
    return best
