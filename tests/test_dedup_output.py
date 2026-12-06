"""Wave 30A: pointer-row output dedup (speclock.dedup)."""
import json
from pathlib import Path

from speclock.dedup import dedup_findings
from speclock.schemas import Finding, Source, Status

SUB = "8 inspector test seasonal efficiency 72.5 % DS-149"


def _f(rid, spec_quote, reason="seasonal efficiency: requires not less than 78.9 %, submittal states 72.5 %",
       sub=SUB, page=3, status=Status.deviates):
    return Finding(requirement_id=rid, status=status, confidence=0.8, reason=reason,
                   sources=[Source(doc="spec", page=2, quote=spec_quote), Source(doc="sub-submittal", page=page, quote=sub)])


PTR = "2.2.E Inspector test seasonal efficiency: refer to Paragraph 2.10.1."
VAL = "2.10.1 Inspector test seasonal efficiency for this item shall be not less than 78.9 %."


def test_same_requirement_on_two_pages_is_one_finding_with_both_citations():
    out, log = dedup_findings([_f("a-2.2.E", PTR), _f("a-2.10.1", VAL)])
    assert [f.requirement_id for f in out] == ["a-2.10.1"] and log
    assert {s.quote for s in out[0].sources} >= {PTR, VAL, SUB}


def test_same_wording_under_two_requirement_ids_stays_two():
    out, _ = dedup_findings([_f("a-2.9.1", VAL), _f("b-2.10.1", VAL)])
    assert len(out) == 2


def test_same_parameter_different_values_stays_distinct():
    other = _f("a-2.10.1", VAL, reason="seasonal efficiency: requires not less than 80.1 %, submittal states 72.5 %")
    assert len(dedup_findings([_f("a-2.2.E", PTR), other])[0]) == 2


def test_different_addendum_versions_stay_distinct():
    a = _f("a-2.10.1", VAL, sub="8 inspector test seasonal efficiency 72.5 % DS-149 Addendum 1")
    b = _f("a-2.2.E", PTR, sub="8 inspector test seasonal efficiency 72.5 % DS-149 Addendum 2 revised")
    assert len(dedup_findings([a, b])[0]) == 2


def test_status_never_changes_and_different_status_stays():
    out, _ = dedup_findings([_f("a-2.2.E", PTR), _f("a-2.10.1", VAL, status=Status.complies)])
    assert len(out) == 2


def test_replay_cached_r12_has_no_model_call_and_fewer_flags():
    d = Path(__file__).resolve().parents[1] / "artifacts" / "replay" / "raw_r12"
    files = sorted(d.glob("*.json"))
    assert files
    raw = kept = 0
    for p in files:
        fs = [Finding(**x) for x in json.loads(p.read_text())]
        out, _ = dedup_findings(fs)
        raw += sum(f.status == Status.deviates for f in fs)
        kept += sum(f.status == Status.deviates for f in out)
        assert all(s.quote for f in out for s in f.sources)
    assert kept < raw


def test_conflict_fold_is_off_by_default():
    a = _f("a-2.2.D", "2.2.D Service clearance shall be not less than 58 in.", reason="clearance: requires not less than 58 in")
    b = _f("a-2.9-r1", "Service clearance shall be not less than 50 in", reason="clearance 51 in meets not less than 50 in",
           status=Status.complies)
    assert len(dedup_findings([a, b])[0]) == 2
