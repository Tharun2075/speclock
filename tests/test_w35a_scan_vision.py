"""W35A: vision re-read of weak scanned pages is fail closed and off by default."""
from types import SimpleNamespace

from speclock import scan_vision
from speclock.citations import index_pages
from speclock.parsers.pdf import Line, Page
from speclock.schemas import Finding, Requirement, Source, Status
from speclock.compliance import unsure_finding

REQ = Requirement(id="r1", section="26", paragraph="1", text="Rated 480 V",
                  sources=[Source(doc="spec", page=1, quote="Rated 480 V")])
SUB = Source(doc="sub", page=1, quote="Voltage 480 V")
KEYS = {("sub", 1)}


def fnd(status):
    if status == Status.unsure:
        return unsure_finding(REQ, "x", [SUB])
    return Finding(requirement_id="r1", status=status, confidence=0.9, reason="r", sources=[REQ.sources[0], SUB])


def test_flag_off(monkeypatch):
    monkeypatch.delenv("SPECLOCK_SCAN_VISION", raising=False)
    assert scan_vision.mode() == 0


def test_complies_on_vision_page_becomes_unsure(monkeypatch):
    monkeypatch.setenv("SPECLOCK_SCAN_VISION", "1")
    out = scan_vision.guard_complies([REQ], [fnd(Status.complies)], KEYS)
    assert out[0].status == Status.unsure and out[0].handoff


def test_deviates_and_missing_untouched(monkeypatch):
    monkeypatch.setenv("SPECLOCK_SCAN_VISION", "1")
    for st in (Status.deviates, Status.missing):
        assert scan_vision.guard_complies([REQ], [fnd(st)], KEYS)[0].status == st


def test_complies_on_text_page_untouched(monkeypatch):
    monkeypatch.setenv("SPECLOCK_SCAN_VISION", "1")
    assert scan_vision.guard_complies([REQ], [fnd(Status.complies)], {("other", 1)})[0].status == Status.complies


def test_mode2_needs_numbers_in_raw_tesseract(monkeypatch):
    monkeypatch.setenv("SPECLOCK_SCAN_VISION", "2")
    scan_vision._RAW[("sub", 1)] = "Voltage 4B0 V"
    assert scan_vision.guard_complies([REQ], [fnd(Status.complies)], KEYS)[0].status == Status.unsure
    scan_vision._RAW[("sub", 1)] = "Voltage 480 V"
    assert scan_vision.guard_complies([REQ], [fnd(Status.complies)], KEYS)[0].status == Status.complies


def test_reread_replaces_lines_and_index_marks_vision(monkeypatch, tmp_path):
    monkeypatch.setenv("SPECLOCK_SCAN_VISION", "1")
    monkeypatch.setattr(scan_vision, "transcribe", lambda p, n, r: ["Voltage 480 V", "Fault 65 kA"])
    pg = Page("sub", 1, 612.0, 792.0)
    pg.text_source = "ocr"
    pg.low_quality = True
    res = SimpleNamespace(confidence=40.0, rotation=0, lines=[SimpleNamespace(text="V[?]ltage")])
    scan_vision.reread(pg, tmp_path / "x.pdf", res)
    assert pg.vision and not pg.low_quality and "Fault 65 kA" in pg.text
    idx = index_pages([pg], "sub")
    assert ("sub", 1) in idx.vision_pages and ("sub", 1) in idx.ocr_pages


def test_reread_failure_keeps_tesseract(monkeypatch, tmp_path):
    monkeypatch.setenv("SPECLOCK_SCAN_VISION", "1")
    def boom(*a): raise RuntimeError("cap")
    monkeypatch.setattr(scan_vision, "transcribe", boom)
    pg = Page("sub", 1, 612.0, 792.0)
    pg.lines = [Line("keep", 1, 0, 0, 1, 1)]
    res = SimpleNamespace(confidence=40.0, rotation=0, lines=[SimpleNamespace(text="keep")])
    scan_vision.reread(pg, tmp_path / "x.pdf", res)
    assert not pg.vision and pg.text == "keep"


def test_merge_keeps_vision_pages():
    from speclock import citations
    pg = Page("sub", 1, 612.0, 792.0)
    pg.text_source = "ocr"
    pg.vision = True
    pg.lines = [Line("Voltage 480 V", 1, 0, 0, 1, 1)]
    assert ("sub", 1) in citations.merge({}, index_pages([pg], "sub")).vision_pages


def test_read_pdf_vision_false_skips_reread(monkeypatch):
    """W36: bid leveling reads with vision=False, so a vision transcript never supplies prices or totals."""
    import inspect
    from speclock import leveling
    from speclock.parsers import pdf
    assert inspect.signature(pdf.read_pdf).parameters["vision"].default is True
    assert "vision=False" in inspect.getsource(leveling.parse_bid)
    called = []
    monkeypatch.setenv("SPECLOCK_SCAN_VISION", "1")
    monkeypatch.setattr(scan_vision, "reread", lambda *a, **k: called.append(1))
    monkeypatch.setattr(pdf, "ocr_page", lambda *a, **k: type("R", (), {"confidence": 95, "low_quality": False, "words": 3, "lines": []})())
    monkeypatch.setattr(pdf, "register", lambda *a, **k: None)
    pdf._apply_ocr(pdf.Page("d", 1, 1.0, 1.0), None, "d", vision=False)
    assert not called
    pdf._apply_ocr(pdf.Page("d", 1, 1.0, 1.0), None, "d")
    assert called


def test_offline_mode_disables_vision(monkeypatch):
    from speclock import scan_vision
    monkeypatch.setenv("SPECLOCK_SCAN_VISION", "1")
    monkeypatch.setenv("SPECLOCK_OFFLINE", "1")
    assert scan_vision.mode() == 0
