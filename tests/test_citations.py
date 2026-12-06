"""WP4 citation check: every quote must be on the cited page; misses are dropped (fail closed)."""
import json
import subprocess
import sys
from pathlib import Path

import pytest

from speclock import citations
from speclock.schemas import Finding, Requirement, Source, Status

ROOT = Path(__file__).resolve().parents[1]
RT = ROOT / "data" / "redteam"
INDEX = {("spec", 1): "Rated maximum voltage shall be 15 kV.\nCon-\nductor size",
         ("spec", 2): "Breakers shall be “drawout” type — UL 1066 listed."}


def _req(rid, quote, page=1, doc="spec"):
    return Requirement(id=rid, section="26 23 00", paragraph="2.1", text="t", category="other",
                       sources=[Source(doc=doc, page=page, quote=quote)])


def test_quote_found_on_cited_page():
    assert citations.check_source(Source(doc="spec", page=1, quote="Rated maximum voltage shall be 15 kV"), INDEX) is None


def test_quote_on_other_page_fails():
    assert "not found" in citations.check_source(Source(doc="spec", page=2, quote="Rated maximum voltage"), INDEX)


def test_unknown_doc_and_page():
    assert "unknown document" in citations.check_source(Source(doc="x", page=1, quote="Rated"), INDEX)
    assert "page 9" in citations.check_source(Source(doc="spec", page=9, quote="Rated"), INDEX)


def test_whitespace_and_typography_tolerated_but_not_words():
    ok = Source(doc="spec", page=2, quote='Breakers shall be "drawout" type - UL 1066  listed')
    assert citations.check_source(ok, INDEX) is None
    assert citations.check_source(Source(doc="spec", page=1, quote="Con-ductor size"), INDEX) is None
    bad = Source(doc="spec", page=2, quote="Breakers shall be fixed type")
    assert citations.check_source(bad, INDEX) is not None
    digit = Source(doc="spec", page=1, quote="Rated maximum voltage shall be 25 kV")
    assert citations.check_source(digit, INDEX) is not None


def test_verify_drops_and_logs(caplog):
    items = [_req("a", "Rated maximum voltage shall be 15 kV"), _req("b", "invented sentence")]
    res = citations.verify(items, INDEX)
    assert [r.id for r in res.kept] == ["a"]
    assert res.dropped[0]["id"] == "b" and not res.all_found
    assert "dropped b" in caplog.text


def test_verify_fails_closed_when_any_source_misses():
    f = Finding(requirement_id="a", status=Status.complies, confidence=0.9, reason="r",
                sources=[Source(doc="spec", page=1, quote="Rated maximum voltage"),
                         Source(doc="spec", page=1, quote="not there at all")])
    res = citations.verify([f], INDEX)
    assert res.kept == [] and res.checked == 2 and res.found == 1


def test_verify_on_real_pdf():
    idx = citations.index_pdf(RT / "voltage-vs-rating" / "spec.pdf", doc="spec")
    assert citations.verify([_req("v", "Rated maximum voltage shall be 15 kV.")], idx).all_found


def _run_script(tmp_path, payload):
    out = tmp_path / "out.json"
    out.write_text(json.dumps(payload))
    return subprocess.run([sys.executable, str(ROOT / "scripts" / "verify_citations.py"), str(out)],
                          capture_output=True, text=True)


def test_script_pass_and_fail(tmp_path):
    docs = {"spec": str(RT / "prompt-injection" / "spec.pdf"),
            "sub": str(RT / "prompt-injection" / "submittal.pdf")}
    good = {"docs": docs, "findings": [{"requirement_id": "x", "sources": [
        {"doc": "spec", "page": 1, "quote": "Conductor insulation shall be rated 90 degrees C."},
        {"doc": "sub", "page": 1, "quote": "Conductor insulation rating: 75 degrees C."}]}]}
    r = _run_script(tmp_path, good)
    assert r.returncode == 0, r.stdout
    assert "PASS" in r.stdout
    bad = dict(good, findings=[{"requirement_id": "y", "sources": [
        {"doc": "sub", "page": 1, "quote": "Conductor insulation rating: 90 degrees C."}]}])
    r = _run_script(tmp_path, bad)
    assert r.returncode == 1 and "MISS y" in r.stdout


def test_script_fails_without_sources(tmp_path):
    r = _run_script(tmp_path, {"docs": {"spec": str(RT / "voltage-vs-rating" / "spec.pdf")}, "findings": []})
    assert r.returncode == 1


# Wave 13A: multi-line quotes with "p<N>:" line labels inside (set 4 lost 53 answers to this).
LONG = {("spec", 58): "2.3 Ratings\nThe switchboard shall be rated 600 V, 3-phase,\n4-wire, 60 Hz, with a short-circuit\nwithstand rating of 65 kA sym-\nmetrical.",
        ("spec", 59): "2.4 Enclosure: NEMA 1 general purpose."}


def test_prefix_in_quote_is_normalized_and_kept():
    raw = "The switchboard shall be rated 600 V, 3-phase,\np58: 4-wire, 60 Hz, with a short-circuit\np58: withstand rating of 65 kA"
    why, clean = citations.resolve_source(Source(doc="spec", page=58, quote=raw), LONG)
    assert why is None and "p58" not in clean and clean.startswith("The switchboard shall be rated 600 V")
    lead = citations.resolve_source(Source(doc="spec", page=58, quote="p58: 2.3 Ratings p58: The switchboard"), LONG)
    assert lead[0] is None


def test_line_wrap_hyphenation_tolerated():
    assert citations.check_source(Source(doc="spec", page=58, quote="withstand rating of 65 kA symmetrical"), LONG) is None


def test_prefix_does_not_hide_substantive_mismatch():
    raw = "The switchboard shall be rated 480 V, 3-phase,\np58: 4-wire, 60 Hz"
    assert "not found" in citations.check_source(Source(doc="spec", page=58, quote=raw), LONG)
    digits = "withstand rating of 6-\np58: 5 kA"  # a hyphen between digits is not a line wrap
    assert "not found" in citations.check_source(Source(doc="spec", page=58, quote=digits), LONG)


def test_fabricated_quote_still_dropped():
    raw = "p58: The switchboard shall be fully rated p58: and service entrance labelled"
    assert "not found" in citations.check_source(Source(doc="spec", page=58, quote=raw), LONG)


def test_other_page_label_still_fails_closed():
    raw = "with a short-circuit withstand rating of 65 kA symmetrical. p59: 2.4 Enclosure"
    assert "not found" in citations.check_source(Source(doc="spec", page=58, quote=raw), LONG)


def test_verify_keeps_raw_and_normalized_in_log():
    raw = "rated 600 V, 3-phase,\np58: 4-wire, 60 Hz"
    res = citations.verify([_req("r1", raw, page=58)], LONG)
    assert [r.id for r in res.kept] == ["r1"] and not res.dropped
    assert res.normalized == [{"id": "r1", "doc": "spec", "page": 58, "raw": raw,
                               "normalized": "rated 600 V, 3-phase, 4-wire, 60 Hz"}]
    assert res.kept[0].sources[0].quote == "rated 600 V, 3-phase, 4-wire, 60 Hz"
    assert res.summary()["quotes_normalized"] == 1
