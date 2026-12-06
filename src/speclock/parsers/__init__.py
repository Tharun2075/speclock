"""PDF reading for SpecLock. Written fresh for this entry on open-source libraries
(pdfplumber, pypdfium2); every output piece carries its page number so findings can cite it."""
from .pdf import Line, Page, Table, numbered_paragraphs, read_pdf

__all__ = ["Line", "Page", "Table", "read_pdf", "numbered_paragraphs"]
