"""Input gate for every PDF path that reaches the parsers (W30H).

A path given by a caller (CLI argument or MCP tool argument) is resolved and must be a real PDF:
`%PDF-` magic bytes, size under MAX_BYTES, and (when SPECLOCK_DOC_ROOT is set) inside that folder after
symlinks are resolved. Anything else raises InputError before any text is read or sent to a model.
Page count is capped in parsers/pdf.py with the same error. Limits sit above the largest benchmark PDF
(11.8 MB, 142 pages); override with SPECLOCK_MAX_PDF_MB / SPECLOCK_MAX_PDF_PAGES.
"""
from __future__ import annotations

import os
from pathlib import Path


class InputError(ValueError):
    """A document path was refused. The message says why and what to do."""


def max_bytes() -> int:
    return int(float(os.environ.get("SPECLOCK_MAX_PDF_MB", "60")) * 1024 * 1024)


def max_pages() -> int:
    return int(os.environ.get("SPECLOCK_MAX_PDF_PAGES", "600"))


def check_pdf(path: str | Path, *, require_suffix: bool = False) -> Path:
    p = Path(path)
    try:
        real = p.resolve(strict=True)
    except (OSError, RuntimeError) as e:
        raise InputError(f"file not found: {path}") from e
    root = os.environ.get("SPECLOCK_DOC_ROOT")
    if root and not real.is_relative_to(Path(root).resolve()):
        raise InputError(f"path is outside SPECLOCK_DOC_ROOT: {path}. Fix: put the PDF inside that folder.")
    if not real.is_file():
        raise InputError(f"not a file: {path}")
    if require_suffix and real.suffix.lower() != ".pdf":
        raise InputError(f"not a .pdf file: {path}")
    size = real.stat().st_size
    if size > max_bytes():
        raise InputError(f"file too large ({size} bytes; limit {max_bytes()}): {path}. Fix: split it or raise SPECLOCK_MAX_PDF_MB.")
    with open(real, "rb") as f:
        head = f.read(1024)
    if b"%PDF-" not in head:
        raise InputError(f"not a PDF (no %PDF- header): {path}")
    return p
