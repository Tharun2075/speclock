from speclock import adjudicate as A
from speclock.schemas import Status


def d(spec, sub):
    r = A.decide(spec, sub, [])
    return r[0] if r else None


def test_min_complies_and_deviates():
    assert d("2.2.A Casing design life minimum 29 years.", "casing design life 35 years") == Status.complies
    assert d("2.2.B Discharge pipe wall thickness minimum 1.95 in.", "discharge pipe wall thickness 1.90 in") == Status.deviates


def test_max_semantics():
    assert d("2.2.P Full-load current shall not exceed 63 A.", "full-load current 51 A") == Status.complies
    assert d("2.2.P Full-load current shall not exceed 63 A.", "full-load current 70 A") == Status.deviates


def test_unit_conversion():
    assert d("Wall thickness shall be not less than 25.4 mm.", "wall thickness 0.9 in") == Status.deviates


def test_unreadable_stays_unsure():
    assert d("Motor design life shall be at least 11 years.", "motor design life [?] years") is None


def test_flag_off_by_default(monkeypatch):
    monkeypatch.delenv("SPECLOCK_ADJUDICATE", raising=False)
    assert not A.on()
    monkeypatch.setenv("SPECLOCK_ADJUDICATE", "1")
    assert A.on()
