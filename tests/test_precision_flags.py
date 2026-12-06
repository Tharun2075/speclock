"""Wave 20B precision flags (SPECLOCK_DEDUP, SPECLOCK_OPTION_GUARD, SPECLOCK_ALIGN_GUARD) and the offline status."""
from __future__ import annotations

import json

import pytest

from speclock import cli, config, precision
from speclock.confidence import REVIEW_BANDS, handoff, review_band
from speclock.schemas import Finding, Requirement, Source, Status

SPEC, SUB = "spec", "sub"


def src(doc, quote, page=1):
    return Source(doc=doc, page=page, quote=quote)


def dev(rid, required, states, spec_q, sub_q, conf=0.8, page=2):
    return Finding(requirement_id=rid, status=Status.deviates, confidence=conf,
                   reason=f"voltage: requires {required}, submittal states {states} (model)",
                   sources=[src(SPEC, spec_q), src(SUB, sub_q, page)])


def comp(rid, value, spec_q, sub_q, conf=0.8):
    return Finding(requirement_id=rid, status=Status.complies, confidence=conf,
                   reason=f"voltage stated meets {value}", sources=[src(SPEC, spec_q), src(SUB, sub_q)])


def req(rid, para, text, quote, value=None):
    return Requirement(id=rid, section="26 23 00", paragraph=para, text=text, value=value, sources=[src(SPEC, quote)])


@pytest.fixture(autouse=True)
def _flags_off(monkeypatch):
    for f in (*precision.FLAGS, "SPECLOCK_OFFLINE"):
        monkeypatch.delenv(f, raising=False)


# ---------------------------------------------------------------- defaults
def test_flags_default_off_apply_is_identity():
    fs = [dev("26 23 00-2.1-a", "480 V", "208 V", "Rated 480 V", "208 V"),
          dev("26 23 00-2.2-a", "480 V", "208 V", "Rated 480 V", "208 V")]
    res = precision.apply(fs, [])
    assert not precision.any_on()
    assert set(res["flags"].values()) == {False}
    assert res["findings"] == fs and res["raw_findings"] == fs and res["merges"] == []


def test_env_flag_turns_on(monkeypatch):
    monkeypatch.setenv("SPECLOCK_DEDUP", "1")
    assert precision.on("SPECLOCK_DEDUP") and precision.any_on()
    assert precision.apply([], [])["flags"]["SPECLOCK_DEDUP"] is True


# ---------------------------------------------------------------- dedup
def test_dedup_merges_same_requirement_verdict_evidence_and_keeps_raw():
    a = dev("26 23 00-2.1-a", "480 V", "208 V", "Rated 480 V", "Voltage 208 V", conf=0.7)
    b = dev("26 23 00-2.4-b", "480 volts", "208 V", "Service is 480 volts", "Voltage 208 V", conf=0.9, page=5)
    raw = [a, b]
    res = precision.apply(raw, [], dedup_on=True)
    assert len(res["findings"]) == 1
    m = res["findings"][0]
    assert m.requirement_id == b.requirement_id                      # highest confidence kept
    quotes = {(s.doc, s.page, s.quote) for s in m.sources}
    assert {(s.doc, s.page, s.quote) for s in a.sources + b.sources} <= quotes   # every quote and location kept
    assert "merged report" in m.reason and a.requirement_id in m.reason
    assert res["raw_findings"] == [a, b] and raw == [a, b]           # raw list unchanged, beside merged
    assert res["merges"] == [{"kept": b.requirement_id, "merged": [a.requirement_id], "raw_index": [0, 1]}]


@pytest.mark.parametrize("other", [
    comp("x-2.4-b", "480 V", "Rated 480 V", "Voltage 208 V"),                           # different verdict
    dev("x-2.4-b", "600 V", "208 V", "Rated 600 V", "Voltage 208 V"),                   # different requirement
    dev("x-2.4-b", "480 V when indoors", "208 V", "Rated 480 V", "Voltage 208 V"),      # different scope
    dev("x-2.4-b", "480 V", "208 V", "Rated [480 V] [600 V]", "Voltage 208 V"),         # option text differs
    dev("x-2.4-b", "480 V", "208 V", "Rated 480 V", "Another quote 208 V"),             # no shared evidence
])
def test_dedup_never_merges_different(other):
    a = dev("x-2.1-a", "480 V", "208 V", "Rated 480 V", "Voltage 208 V")
    res = precision.apply([a, other], [], dedup_on=True)
    assert res["findings"] == [a, other] and res["merges"] == []


def test_dedup_leaves_unsure_alone():
    u = Finding(requirement_id="x", status=Status.unsure, confidence=0.3, reason="r",
                sources=[src(SPEC, "q"), src(SUB, "q2")], handoff=handoff("why"))
    assert precision.dedup([u, u]) == ([u, u], [])


# ---------------------------------------------------------------- option guard
def test_option_guard_demotes_unselected_option():
    f = dev("x", "1800 RPM", "3600 RPM", "Speed [1800 RPM] [3600 RPM]", "Motor 3600 RPM")
    out = precision.apply([f], [], option_on=True)["findings"][0]
    assert out.status == Status.unsure and out.handoff is not None
    assert out.reason.startswith("option guard") and out.sources == f.sources


def test_option_guard_keeps_value_outside_brackets_and_value_off_every_option():
    fixed = dev("x", "1800 RPM", "3600 RPM", "Speed 1800 RPM [blank]", "Motor 3600 RPM")
    neither = dev("x", "1800 RPM", "900 RPM", "Speed [1800 RPM] [3600 RPM]", "Motor 900 RPM")
    res = precision.apply([fixed, neither], [], option_on=True)["findings"]
    assert [x.status for x in res] == [Status.deviates, Status.deviates]


# ---------------------------------------------------------------- alignment guard
R = req("26 23 00-2.1-a", "2.1", "Rated 480 V", "Rated 480 V", "480 V")


def test_align_guard_keeps_aligned_finding():
    f = dev("26 23 00-2.1-a", "480 V", "208 V", "Rated 480 V", "208 V")
    assert precision.apply([f], [R], align_on=True)["findings"] == [f]


@pytest.mark.parametrize("f,why", [
    (dev("26 23 00-9.9-z", "480 V", "208 V", "Rated 480 V", "208 V"), "not a requirement"),
    (dev("26 23 00-2.1-a", "480 V", "208 V", "Some other clause 480 V", "208 V"), "own source"),
    (dev("26 23 00-2.1-a", "600 V", "208 V", "Rated 480 V", "208 V"), "600"),
])
def test_align_guard_demotes_mismatch(f, why):
    out = precision.apply([f], [R], align_on=True)["findings"][0]
    assert out.status == Status.unsure and out.handoff is not None and why in out.reason


def test_align_guard_id_section_mismatch():
    bad = req("26 23 00-2.1-a", "3.5", "Rated 480 V", "Rated 480 V")
    f = dev("26 23 00-2.1-a", "480 V", "208 V", "Rated 480 V", "208 V")
    assert "section and paragraph" in precision.align_reason(f, bad)


def test_align_guard_number_words_count():
    r = req("26 23 00-2.1-a", "2.1", "Provide three spare breakers", "Provide three spare breakers")
    f = dev("26 23 00-2.1-a", "3 spare breakers", "1 spare", "Provide three spare breakers", "1 spare")
    assert precision.align_reason(f, r) is None


# ---------------------------------------------------------------- trust: status text and bands
def test_assist_only_status_text():
    assert config.ASSIST_ONLY_STATUS == "Assist only: retrieval and citation support; no compliance verdicts"


def test_offline_export_and_banner(monkeypatch, capsys):
    f = dev("x", "480 V", "208 V", "Rated 480 V", "208 V")
    assert isinstance(cli.check_export([f]), list)
    cli.assist_only_banner()
    assert capsys.readouterr().err == ""
    monkeypatch.setenv("SPECLOCK_OFFLINE", "1")
    out = cli.check_export([f])
    assert out["status"] == config.ASSIST_ONLY_STATUS and out["findings"][0]["requirement_id"] == "x"
    json.dumps(out)
    cli.assist_only_banner()
    assert config.ASSIST_ONLY_STATUS in capsys.readouterr().err


def test_review_bands_frozen():
    assert REVIEW_BANDS == (("A", 0.9), ("B", 0.7), ("C", 0.5), ("D", 0.0))
    assert [review_band(x) for x in (0.95, 0.9, 0.75, 0.5, 0.1)] == ["A", "A", "B", "C", "D"]
