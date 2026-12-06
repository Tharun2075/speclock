"""Wave 25A: OCR for scanned pages, OCR-aware citation check, fail closed on pages with no usable text."""
from __future__ import annotations

import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from speclock import citations  # noqa: E402
from speclock.compliance import low_quality_scan  # noqa: E402
from speclock.extract import page_block  # noqa: E402
from speclock.parsers import ocr  # noqa: E402
from speclock.parsers.pdf import Line, Page, read_pdf  # noqa: E402
from speclock.schemas import Finding, Requirement, Source, Status  # noqa: E402

SUB = ROOT / "data/benchmark/seeded/submittals/s3353-1"
needs_tess = pytest.mark.skipif(shutil.which("tesseract") is None, reason="tesseract not installed")


# ---- OCR confusion folding (fixed list) and the verifier ----

def test_ocr_fold_fixed_list():
    f = citations.ocr_fold
    assert f("50 Ib") == f("50 lb") == f("50 1b") == "50 lb"
    assert f("12 lbs") == f("12 Ibs") and f("5 lbf") == f("5 |bf")
    assert f("ﬁre ﬂow") == "fire flow"
    assert f("Note 1b") == "Note 1b"          # "1b" without a number before it is left alone
    assert f("100 A") == "100 A" and f("l00") == "l00"  # digits are never folded


def _idx(text: str, ocr_page: bool) -> citations.PageIndex:
    idx = citations.PageIndex({("sub", 1): text})
    if ocr_page:
        idx.ocr_pages.add(("sub", 1))
    return idx


def test_fold_applies_only_on_ocr_pages():
    src = {"doc": "sub", "page": 1, "quote": "Weight 50 lb per unit"}
    assert citations.check_source(src, _idx("Weight 50 Ib per unit", ocr_page=True)) is None
    assert citations.check_source(src, _idx("Weight 50 Ib per unit", ocr_page=False)) is not None


def test_ocr_page_still_rejects_other_differences():
    idx = _idx("Rated 480Y/277 volts, 65 kA", ocr_page=True)
    for q in ("Rated 480/277 volts", "Rated 480Y/277 volts, 85 kA", "Rated 277Y/480 volts"):
        assert citations.check_source({"doc": "sub", "page": 1, "quote": q}, idx) is not None


def test_merge_keeps_ocr_pages():
    a = _idx("x", ocr_page=True)
    m = citations.merge({("spec", 2): "y"}, a)
    assert ("sub", 1) in m.ocr_pages and ("spec", 2) not in m.ocr_pages


def test_index_marks_ocr_pages():
    p = Page("d", 1, 612, 792, [Line("hello", 1, 0, 0, 1, 1)], text_source="ocr")
    q = Page("d", 2, 612, 792, [Line("hi", 2, 0, 0, 1, 1)])
    idx = citations.index_pages([p, q])
    assert idx.ocr_pages == {("d", 1)}


def test_low_confidence_digit_words_are_withheld():
    tsv = "level\tpage_num\tblock_num\tpar_num\tline_num\tword_num\tleft\ttop\twidth\theight\tconf\ttext\n" \
          "5\t1\t1\t1\t1\t1\t10\t10\t50\t20\t96\tBus\n" \
          "5\t1\t1\t1\t1\t2\t70\t10\t50\t20\t40\t635mm\n" \
          "5\t1\t1\t1\t1\t3\t130\t10\t50\t20\t95\t480V\n"
    lines, conf, words = ocr._parse_tsv(tsv, 72 / 300)
    assert lines[0].text == "Bus [?] 480V" and words == 3


# ---- fail closed on pages with no usable text (OCR on or off) ----

def _req(i: str) -> Requirement:
    return Requirement(id=i, section="26 33 53", paragraph="2.1", text="Provide X.",
                       sources=[Source(doc="spec", page=1, quote="Provide X.")])


def _find(i: str, st: Status) -> Finding:
    extra = [Source(doc="sub", page=1, quote="X is provided.")] if st in (Status.complies, Status.deviates) else []
    return Finding(requirement_id=i, status=st, confidence=0.9 if st != Status.unsure else 0.3, reason="r",
                   sources=[Source(doc="spec", page=1, quote="Provide X.")] + extra,
                   handoff=None if st != Status.unsure else {"to": "engineer", "reason": "r"})


def test_unreadable_page_turns_missing_and_complies_unsure():
    reqs = [_req("a"), _req("b"), _req("c")]
    fs = [_find("a", Status.missing), _find("b", Status.complies), _find("c", Status.deviates)]
    good = Page("sub", 1, 612, 792, [Line("X is provided.", 1, 0, 0, 1, 1)])
    bad = Page("sub", 2, 612, 792, [], low_quality=True, unreadable_reason=ocr.NO_TEXT_MSG)
    out = low_quality_scan(reqs, fs, [good, bad])
    assert [f.status for f in out] == [Status.unsure, Status.unsure, Status.deviates]
    assert all(f.handoff for f in out[:2]) and "no text layer" in out[0].reason
    assert low_quality_scan(reqs, fs, [good]) == fs  # all pages readable: nothing changes


def test_ocr_unread_number_never_complies():
    """W27A: OCR withheld the standard number ("listed to UL [?]"), so 'complies' must become unsure."""
    from speclock.compliance import OCR_UNREAD_REASON, ocr_unread_values
    spec_q = "B. Units shall be listed to UL. [?]"
    req = Requirement(id="r1", section="23 81 23", paragraph="2.1.B", text="Units shall be listed to UL.",
                      sources=[Source(doc="spec", page=1, quote=spec_q)])
    sub_req = Requirement(id="r2", section="23 81 23", paragraph="2.1.E", text="Power supply 460 V.",
                          sources=[Source(doc="spec", page=1, quote="E. Unit power supply shall be 460 V.")])

    def comp(rid, spec_quote, sub_quote, status=Status.complies):
        return Finding(requirement_id=rid, status=status, confidence=0.9, reason="r",
                       sources=[Source(doc="spec", page=1, quote=spec_quote),
                                Source(doc="sub", page=1, quote=sub_quote)])
    fs = [comp("r1", spec_q, "Unit is listed to UL 60335-2-40 only."),            # spec side unread
          comp("r2", "E. Unit power supply shall be 460 V.", "Power supply: [?] V, 3-phase."),  # submittal side
          comp("r2", "E. Unit power supply shall be 460 V.", "Power supply: 460 V, 3-phase."),  # readable: kept
          comp("r1", spec_q, "Unit is listed to UL 60335-2-40 only.", Status.deviates)]  # deviates kept
    out = ocr_unread_values([req, sub_req], fs, {("spec", 1), ("sub", 1)})
    assert [f.status for f in out] == [Status.unsure, Status.unsure, Status.complies, Status.deviates]
    assert OCR_UNREAD_REASON in out[0].reason and out[0].handoff and out[1].handoff
    # text-layer pages (not OCR'd) are never touched, even if "[?]" appears literally
    assert ocr_unread_values([req, sub_req], fs, set()) == fs
    assert ocr_unread_values([req, sub_req], fs, {("other", 1)}) == fs


def test_partly_read_ocr_page_never_missing():
    """W27A: a photo page OCR'd with good confidence but missing lines must not yield 'missing'."""
    from speclock.compliance import ocr_missing_unsure
    reqs = [_req("a"), _req("b"), _req("c")]
    fs = [_find("a", Status.missing), _find("b", Status.complies), _find("c", Status.deviates)]
    text = Page("sub", 1, 612, 792, [Line("X is provided.", 1, 0, 0, 1, 1)])
    ocrp = Page("sub", 2, 612, 792, [Line("ind level: 74 ABA at 7", 1, 0, 0, 1, 1)])
    ocrp.text_source = "ocr"
    out = ocr_missing_unsure(reqs, fs, [text, ocrp])
    assert [f.status for f in out] == [Status.unsure, Status.complies, Status.deviates]
    assert out[0].handoff and "read by OCR" in out[0].reason
    assert ocr_missing_unsure(reqs, fs, [text]) == fs  # text-layer submittal: nothing changes


def test_page_block_marks_unreadable_and_ocr_pages():
    bad = Page("sub", 2, 612, 792, [], low_quality=True, unreadable_reason=ocr.LOW_QUALITY_MSG)
    o = Page("sub", 3, 612, 792, [Line("Rated 600 V", 3, 0, 0, 1, 1)], text_source="ocr")
    t = Page("sub", 1, 612, 792, [Line("Rated 480 V", 1, 0, 0, 1, 1)])
    block, _ = page_block([t, bad, o], "sub")
    assert block.splitlines()[0] == "p1: Rated 480 V"  # text-layer pages render as before
    assert "page 2: no usable text (low-quality scan" in block and "page 3: OCR text" in block


# ---- scanned fixtures made from a dev PDF ----

@pytest.fixture(scope="module")
def scans(tmp_path_factory):
    from make_scanned_fixtures import make
    d = tmp_path_factory.mktemp("scans")
    good, bad = d / "sub-scan.pdf", d / "sub-bad.pdf"
    make(SUB / "submittal.pdf", good, None, [90, 0, 180], 1.5, 18, 0.6, 200, seed=7)
    make(SUB / "submittal.pdf", bad, [1], [0], 0, 90, 2.0, 60, seed=7)
    return good, bad


def test_scanned_pdf_has_no_text_layer(scans, monkeypatch):
    monkeypatch.setenv("SPECLOCK_OCR", "0")
    pages = list(read_pdf(scans[0]))
    assert all(p.low_quality and not p.lines and p.unreadable_reason == ocr.NO_TEXT_MSG for p in pages)


@needs_tess
def test_scanned_fixture_regression(scans, monkeypatch):
    """Rotated, tilted, noisy scans: OCR'd, gold quotes mostly resolve, and no OCR line verifies unless the
    verifier finds it on that OCR page (a quote from another page never resolves)."""
    monkeypatch.setenv("SPECLOCK_OCR", "1")
    pages = list(read_pdf(scans[0]))
    assert [p.text_source for p in pages] == ["ocr"] * 3
    assert all(p.ocr_confidence and p.ocr_confidence >= ocr.OCR_MIN_CONF and not p.low_quality for p in pages)
    idx = citations.index_pages(pages, doc="sub")
    import json
    gold = [g for g in json.loads((SUB / "gold.json").read_text())["labels"] if g.get("submittal_quote")]
    ok = sum(citations.check_source({"doc": "sub", "page": g["submittal_page"], "quote": g["submittal_quote"]}, idx) is None
             for g in gold)
    assert ok >= 0.6 * len(gold), f"{ok}/{len(gold)} gold quotes resolve on the OCR text"
    # a quote copied from one OCR page never verifies when cited on another page (no cross-page leaks)
    p1 = next(l.text for l in pages[0].lines if len(l.text) > 30 and "SYNTHETIC" not in l.text and "Example" not in l.text)
    assert citations.check_source({"doc": "sub", "page": 1, "quote": p1}, idx) is None
    assert citations.check_source({"doc": "sub", "page": 3, "quote": p1}, idx) is not None
    reg = {r["page"]: r for r in ocr.pages_for([scans[0].stem])}
    assert reg[1]["label"] == "OCR" and reg[1]["rotation"] == 270


@needs_tess
def test_bad_scan_fails_closed(scans, monkeypatch):
    monkeypatch.setenv("SPECLOCK_OCR", "1")
    (p,) = list(read_pdf(scans[1]))
    assert p.text_source == "ocr" and p.low_quality and not p.lines
    assert ocr.LOW_QUALITY_MSG in p.unreadable_reason


def test_text_layer_pdf_untouched(monkeypatch):
    monkeypatch.setenv("SPECLOCK_OCR", "1")
    pages = list(read_pdf(SUB / "submittal.pdf"))
    assert all(p.text_source == "pdfplumber" and not p.low_quality and p.ocr_confidence is None for p in pages)
    assert ocr.pages_for(["submittal"]) == []
