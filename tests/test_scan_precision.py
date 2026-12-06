"""W39A: scan-precision fold. Governing row may be a scan-downgraded complies; never becomes complies."""
from speclock import precedence
from speclock.schemas import Finding, Source, Status

CLAUSE = "Where the text and Table 2.3 disagree, the text governs."


def _f(rid, status, spec_q, reason, sub_q="AHU 1 airflow 500 L/s DS-114"):
    return Finding.model_construct(requirement_id=rid, status=status, confidence=0.8, reason=reason,
                   sources=[Source(doc="s-spec", page=1, quote=spec_q), Source(doc="s-submittal", page=2, quote=sub_q)])


def _pair(gov_status, gov_reason):
    gov = _f("13-2.2.B-r1", gov_status, "2.2.B airflow shall be at least 1000 CFM", gov_reason)
    tab = _f("13-2.3-r4", Status.deviates, "airflow minimum 1200 CFM", "airflow: requires 1200 CFM, submittal states 1000")
    return [gov, tab]


def test_fold_into_scan_downgraded_complies():
    out, log = precedence.apply(_pair(Status.unsure, "Scanned page re-read. Model said complies."), CLAUSE, scan=True)
    assert len(out) == 1 and log
    assert out[0].status == Status.unsure and len(out[0].sources) == 3


def test_never_complies():
    out, _ = precedence.apply(_pair(Status.unsure, "Model said complies."), CLAUSE, scan=True)
    assert all(f.status != Status.complies for f in out)


def test_missing_turned_unsure_not_folded():
    out, log = precedence.apply(_pair(Status.unsure, "Scanned page re-read. Model said missing."), CLAUSE, scan=True)
    assert len(out) == 2 and not log


def test_flag_off_no_change(monkeypatch):
    monkeypatch.delenv("SPECLOCK_SCAN_PRECISION", raising=False)
    out, log = precedence.apply(_pair(Status.unsure, "Model said complies."), CLAUSE)
    assert len(out) == 2 and not log
    assert not precedence.scan_on()
