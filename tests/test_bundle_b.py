"""Wave 23A candidate B (SPECLOCK_BUNDLE_B): context builder, comparator, bracket scoping, adjudication gates."""
from __future__ import annotations

import json

import pytest

from speclock import bundle_b as B
from speclock import llm
from speclock.confidence import handoff
from speclock.schemas import Finding, Requirement, Source, Status

SPEC, SUB = "spec", "sub"
SPEC_P2 = """2.2 TRANSFORMERS
A. Efficiency shall be 98 percent minimum at 35 percent load.
B. Sound level shall not exceed 45 dBA.
C. Insulation class: see Note 1.
Notes
Note 1: Insulation shall be 220 C class with 115 C rise.
2.3 CONTROLLER
A. Controller as specified in Paragraph 2.2."""
SUB_P1 = """# Item Submitted data
1 Efficiency at 35 percent load 97.6 percent
2 Sound level 44 dBA
3 Taps, 15 kVA unit: see note 2.
Notes
Note 2: Taps are not provided on the 15 kVA unit."""
INDEX = {(SPEC, 2): SPEC_P2, (SUB, 1): SUB_P1}


def req(rid, quote, value=None, page=2):
    return Requirement(id=rid, section="26 22 00", paragraph="2.2", text=quote, value=value,
                       sources=[Source(doc=SPEC, page=page, quote=quote)])


def unsure(r, sub_q="Sound level 44 dBA"):
    return Finding(requirement_id=r.id, status=Status.unsure, confidence=0.3, reason="not sure", handoff=handoff("open"),
                   sources=[r.sources[0], Source(doc=SUB, page=1, quote=sub_q)])


@pytest.fixture(autouse=True)
def _off(monkeypatch):
    monkeypatch.delenv("SPECLOCK_BUNDLE_B", raising=False)
    monkeypatch.setattr(B, "BATCH_LIMIT", None)
    yield
    llm.set_backend(None)


def test_flag_default_off():
    assert B.on() is False


# ------------------------------------------------------------------ comparator
@pytest.mark.parametrize("required,stated,want", [
    ("efficiency 98 percent minimum", "97.6 percent", "violates"),
    ("efficiency 98 percent minimum", "98 percent", "meets"),          # inclusive minimum
    ("not exceed 45 dBA", "45 dBA", "meets"),                           # inclusive maximum
    ("less than 45 dBA", "45 dBA", "violates"),                         # exclusive maximum
    ("minimum 30 psig", "200 kPa", "violates"),                         # equivalent units
    ("minimum 30 psig", "207 kPa", "meets"),
    ("minimum 30 psig", "206 kPa", "unknown"),                          # rounding edge across units: no proof
    ("208 to 240 V", "230 V", "meets"),
    ("208 to 240 V", "480 V", "violates"),
    ("pipe 25 mm (1 in) minimum", "0.75 in", "violates"),               # dual units count as one value
    ("rated 480 V", "Sound 44 dBA", "unknown"),                         # no value of the same dimension
])
def test_compare(required, stated, want):
    assert B.compare(required, stated)[0] == want


def test_compare_header_unit():
    assert B.compare("capacity 100 kVA minimum", "75", header="Item | Rating (kVA)")[0] == "violates"


# ------------------------------------------------------------------ context builder
def test_note_inlined_and_header_kept():
    c = B.build_context(INDEX, SUB, 1, "Taps, 15 kVA unit: see note 2.", paragraph=False)
    assert not c.problems
    assert any("not provided" in t for _, t in c.notes)
    assert c.header and "Submitted data" in c.header


def test_spec_note_and_xref():
    c = B.build_context(INDEX, SPEC, 2, "Insulation class: see Note 1.", own_section="26 22 00")
    assert any("220 C" in t for _, t in c.notes)
    x = B.build_context(INDEX, SPEC, 2, "Controller as specified in Paragraph 2.2.", own_section="26 22 00")
    assert not x.problems and x.xrefs and "98 percent" in x.xrefs[0][2]


def test_missing_and_ambiguous_context_is_a_problem():
    idx = {(SUB, 1): "Voltage: see note 4.\nNotes\nNote 1: x y z."}
    assert any("note '4'" in p for p in B.build_context(idx, SUB, 1, "Voltage: see note 4.", False).problems)
    idx2 = {(SUB, 1): "Voltage: see note 1.", (SUB, 2): "Note 1: rated 480 V.", (SUB, 3): "Note 1: rated 208 V."}
    assert any("more than once" in p for p in B.build_context(idx2, SUB, 1, "Voltage: see note 1.", False).problems)
    idx3 = {(SPEC, 1): "A. Pumps as specified in Paragraph 9.9."}
    assert B.build_context(idx3, SPEC, 1, "Pumps as specified in Paragraph 9.9.").problems


# ------------------------------------------------------------------ bracket scoping
def test_option_state():
    assert B.option_state("Voltage shall be 480 V.") == "none"
    assert B.option_state("Voltage shall be [480 V] [208 V].") == "unresolved"
    assert B.option_state("Voltage shall be [480 V] [208 V].", "[x] 480 V") == "selected"
    assert B.option_state("Voltage shall be [480 V] [208 V].", "[ ] 480 V\n[ ] 208 V") == "unselected"


def test_atoms_carry_bounds():
    r = req("r1", "Efficiency shall be 98 percent minimum at 35 percent load.")
    a = B.atoms(r)
    assert a and a[0].option == "none" and a[0].bound is None  # two percent values: no single limit
    a2 = B.atoms(req("r2", "Sound level shall not exceed 45 dBA."))
    assert a2[0].bound.hi is not None and a2[0].bound.hi_incl


# ------------------------------------------------------------------ adjudication gates
def _backend(rows):
    return lambda s, u, m: (json.dumps({"rows": rows}), 10, 10)


def test_deviation_needs_comparator_proof_and_verified_quotes():
    r = req("r1", "Sound level shall not exceed 45 dBA.")
    llm.set_backend(_backend([{"row": "r1", "atoms": [{
        "atom": "sound", "applicable": "yes", "verdict": "deviates", "conflict_type": "numeric",
        "required_value": "45 dBA", "stated_value": "44 dBA",
        "requirement_page": 2, "requirement_quote": "Sound level shall not exceed 45 dBA.",
        "submittal_page": 1, "submittal_quote": "Sound level 44 dBA"}]}]))
    out, notes = B.apply([r], [unsure(r)], SUB, INDEX)
    assert out[0].status == Status.unsure          # comparator says 44 <= 45: no deviation
    assert "contradicts" in notes[0]["note"]


def test_feature_conflict_from_footnote_deviates():
    r = req("r1", "Efficiency shall be 98 percent minimum at 35 percent load.")
    llm.set_backend(_backend([{"row": "r1", "atoms": [{
        "atom": "efficiency", "applicable": "yes", "verdict": "deviates", "conflict_type": "numeric",
        "required_value": "98 percent", "stated_value": "97.6 percent",
        "requirement_page": 2, "requirement_quote": "Efficiency shall be 98 percent minimum",
        "submittal_page": 1, "submittal_quote": "Efficiency at 35 percent load 97.6 percent"}]}]))
    out, _ = B.apply([r], [unsure(r, "Efficiency at 35 percent load 97.6 percent")], SUB, INDEX)
    assert out[0].status == Status.deviates
    assert "requires 98 percent, submittal states 97.6 percent" in out[0].reason
    assert all(s.page in (1, 2) for s in out[0].sources)


def test_fabricated_quote_stays_unsure():
    r = req("r1", "Sound level shall not exceed 45 dBA.")
    llm.set_backend(_backend([{"row": "r1", "atoms": [{
        "atom": "sound", "applicable": "yes", "verdict": "deviates", "conflict_type": "numeric",
        "required_value": "45 dBA", "stated_value": "52 dBA",
        "requirement_page": 2, "requirement_quote": "Sound level shall not exceed 45 dBA.",
        "submittal_page": 1, "submittal_quote": "Sound level measured at 52 dBA"}]}]))
    out, notes = B.apply([r], [unsure(r)], SUB, INDEX)
    assert out[0].status == Status.unsure and "not be verified" in notes[0]["note"]


def test_quote_from_another_requirement_is_not_applicable_proof():
    r = req("r1", "Sound level shall not exceed 45 dBA.")
    llm.set_backend(_backend([{"row": "r1", "atoms": [{
        "atom": "eff", "applicable": "yes", "verdict": "deviates", "conflict_type": "numeric",
        "required_value": "98 percent", "stated_value": "97.6 percent",
        "requirement_page": 2, "requirement_quote": "Efficiency shall be 98 percent minimum",
        "submittal_page": 1, "submittal_quote": "Efficiency at 35 percent load 97.6 percent"}]}]))
    out, notes = B.apply([r], [unsure(r)], SUB, INDEX)
    assert out[0].status == Status.unsure and "governing context" in notes[0]["note"]


def test_excluded_feature_needs_exclusion_words():
    r = req("r1", "Insulation class: see Note 1.")
    llm.set_backend(_backend([{"row": "r1", "atoms": [{
        "atom": "taps", "applicable": "yes", "verdict": "deviates", "conflict_type": "excluded",
        "required_value": "220 C class", "stated_value": "Taps are not provided",
        "requirement_page": 2, "requirement_quote": "Insulation shall be 220 C class with 115 C rise.",
        "submittal_page": 1, "submittal_quote": "Note 2: Taps are not provided on the 15 kVA unit."}]}]))
    out, _ = B.apply([r], [unsure(r)], SUB, INDEX)
    # the requirement quote is the inlined note (governing context) and the submittal states an exclusion
    assert out[0].status == Status.deviates


def test_complies_needs_every_atom():
    r = req("r1", "Sound level shall not exceed 45 dBA.")
    llm.set_backend(_backend([{"row": "r1", "atoms": [{
        "atom": "sound", "applicable": "yes", "verdict": "complies", "conflict_type": "none",
        "required_value": "45 dBA", "stated_value": "44 dBA",
        "requirement_page": 2, "requirement_quote": "Sound level shall not exceed 45 dBA.",
        "submittal_page": 1, "submittal_quote": "Sound level 44 dBA"}]}]))
    out, _ = B.apply([r], [unsure(r)], SUB, INDEX)
    assert out[0].status == Status.complies
    llm.set_backend(_backend([{"row": "r1", "atoms": [{"atom": "sound", "applicable": "unclear",
                                                       "verdict": "complies"}]}]))
    out, _ = B.apply([r], [unsure(r)], SUB, INDEX)
    assert out[0].status == Status.unsure


def test_complies_demoted_when_comparator_proves_violation():
    r = req("r1", "Efficiency shall be 98 percent minimum")
    v1 = Finding(requirement_id="r1", status=Status.complies, confidence=0.9, reason="meets",
                 sources=[r.sources[0], Source(doc=SUB, page=1, quote="Efficiency at 35 percent load 97.6 percent")])
    llm.set_backend(_backend([]))
    out, notes = B.apply([r], [v1], SUB, INDEX)
    assert out[0].status in (Status.unsure,) and out[0].handoff is not None
    assert any("complies -> unsure" in n["note"] for n in notes)


def test_failed_call_fails_closed():
    def boom(s, u, m):
        raise RuntimeError("down")
    llm.set_backend(boom)
    r = req("r1", "Sound level shall not exceed 45 dBA.")
    out, notes = B.apply([r], [unsure(r)], SUB, INDEX)
    assert out[0].status == Status.unsure


def test_only_unsure_rows_are_adjudicated():
    calls = []
    def be(s, u, m):
        calls.append(u)
        return json.dumps({"rows": []}), 1, 1
    llm.set_backend(be)
    r = req("r1", "Sound level shall not exceed 45 dBA.")
    dev = Finding(requirement_id="r1", status=Status.deviates, confidence=0.9, reason="requires 45 dBA, submittal states 50 dBA",
                  sources=[r.sources[0], Source(doc=SUB, page=1, quote="Sound level 44 dBA")])
    B.apply([r], [dev], SUB, INDEX)
    assert calls == []


def test_unit_superscript_is_not_a_note_and_tolerance_is_not_a_limit():
    assert B.note_refs("Area 12 ft² per unit") == []
    assert B.note_refs("Rated 480 V¹") == ["¹"]
    assert B.bound("Voltage adjust range must be plus or minus 5.0 percent of nominal.") is None
    assert B.compare("provide 60 seconds of cranking", "75 seconds", exact_proof=False)[0] == "unknown"
