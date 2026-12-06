"""W17A guards: bracket options and unit recheck only ever turn a verdict into unsure;
fabricated quotes stay unsure through the atomic split and the final citation pass."""
from speclock import atomic, citations, guards
from speclock.compliance import apply_guards
from speclock.schemas import Finding, Requirement, Source, Status


def _req(quote, rid="r1"):
    return Requirement(id=rid, section="00 00 00", paragraph="1.1", text="t", category="other",
                       sources=[Source(doc="spec", page=1, quote=quote)])


def _f(status, spec_q, sub_q, rid="r1"):
    return Finding(requirement_id=rid, status=status, confidence=0.9, reason="model",
                   sources=[Source(doc="spec", page=1, quote=spec_q), Source(doc="sub", page=1, quote=sub_q)])


def test_bracket_options_found():
    assert guards.option_groups("Finish shall be [brushed steel][white enamel].") == [["brushed steel", "white enamel"]]
    assert guards.option_groups("Use [one] option only.") == []


def test_bracket_turns_deviates_and_complies_unsure(monkeypatch):
    spec = "Housing finish shall be [brushed aluminum] [powder coated black]."
    for st in (Status.deviates, Status.complies):
        f = _f(st, spec, "Finish: powder coated black")
        assert guards.bracket_split(f)
        monkeypatch.setenv("SPECLOCK_BRACKET", "1")
        out = apply_guards([_req(spec)], [f])[0]
        assert out.status == Status.unsure and len(out.sources) >= 2  # both quotes kept


def test_bracket_off_by_default(monkeypatch):
    monkeypatch.delenv("SPECLOCK_BRACKET", raising=False)
    monkeypatch.delenv("SPECLOCK_UNITS", raising=False)
    spec = "Housing finish shall be [brushed aluminum] [powder coated black]."
    f = _f(Status.deviates, spec, "Finish: powder coated black")
    assert apply_guards([_req(spec)], [f])[0].status == Status.deviates


def test_units_dual_unit_merge_and_conflict():
    v = guards.values("not less than 1.44 kilopascal (kPa) 30 psf")
    assert len(v) == 2 and all(d == "Pa" for d, _ in v)
    spec = "Design wind load not less than 1.44 kPa (30 psf)."
    assert guards.unit_conflict(_req(spec), _f(Status.complies, spec, "Rated 25 psf"))
    assert guards.unit_conflict(_req(spec), _f(Status.complies, spec, "Rated 1.5 kPa")) is None


def test_units_min_phrase_range_and_converted_ok():
    spec = "Panel thickness not less than 2 inches."
    assert guards.unit_conflict(_req(spec), _f(Status.complies, spec, "Thickness 51 mm")) is None
    assert guards.unit_conflict(_req(spec), _f(Status.complies, spec, "Thickness 40 mm"))
    cond = "Provide demand defrost on units below 35 kW."
    assert guards.unit_conflict(_req(cond), _f(Status.complies, cond, "Capacity 26 kW")) is None
    rng = "Voltage range 100 to 240 V."
    assert guards.unit_conflict(_req(rng), _f(Status.complies, rng, "Input 12 V")) is None


def test_units_never_touch_deviates(monkeypatch):
    monkeypatch.setenv("SPECLOCK_UNITS", "1")
    spec = "Panel thickness not less than 2 inches."
    f = _f(Status.deviates, spec, "Thickness 40 mm")
    assert apply_guards([_req(spec)], [f])[0].status == Status.deviates


def test_fabricated_quote_stays_unsure_through_atomic_split():
    index = {("spec", 1): "Switch shall have a stainless handle. Enclosure shall be painted grey."}
    fake = _req("Switch shall have a bronze handle. Enclosure shall be painted blue.")
    reqs = atomic.split(atomic.extend([fake], index))
    assert len(reqs) == 2
    findings = [_f(Status.complies, r.sources[0].quote, "anything", rid=r.id) for r in reqs]
    res = citations.verify(findings, {**index, ("sub", 1): "anything"})
    assert {d["id"] for d in res.dropped} == {r.id for r in reqs}  # check() turns every dropped one unsure


def test_unit_deviate_mode(monkeypatch):
    from speclock import compliance
    spec = "Operating weight shall be no more than 3511 lb."
    f = _f(Status.complies, spec, "operating weight 1814 kg")
    monkeypatch.setenv("SPECLOCK_UNITS", "deviate")
    out = compliance.apply_guards([_req(spec)], [f])[0]
    assert out.status == Status.deviates and out.sources == f.sources and out.handoff is None
    monkeypatch.setenv("SPECLOCK_UNITS", "1")
    assert compliance.apply_guards([_req(spec)], [f])[0].status == Status.unsure
    ok = _f(Status.complies, spec, "operating weight 1500 kg")
    monkeypatch.setenv("SPECLOCK_UNITS", "deviate")
    assert compliance.apply_guards([_req(spec)], [ok])[0].status == Status.complies
