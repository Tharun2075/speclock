"""Wave 8: one submittal fact counts as one deviation (dedupe_deviations)."""
from speclock.compliance import dedupe_deviations
from speclock.schemas import Finding, Requirement, Source, Status


def _req(rid, text):
    return Requirement(id=rid, section="26 29 23", paragraph=rid, text=text,
                       sources=[Source(doc="spec", page=1, quote=text)])


def _dev(rid, quote, conf=0.8):
    return Finding(requirement_id=rid, status=Status.deviates, confidence=conf, reason="r",
                   sources=[Source(doc="spec", page=1, quote="x"), Source(doc="sub", page=1, quote=quote)])


def test_shared_quote_keeps_best_matching_requirement():
    reqs = [_req("enc", "Enclosure must be NEMA 250 Type 1."),
            _req("ul", "Provide UL certification documents for the assembly.")]
    q = "Enclosure is NEMA Type 3R, outdoor."
    found = [_dev("ul", q, 0.9), _dev("enc", q, 0.6)]
    assert dedupe_deviations(reqs, found, "sub") == [0]
    assert found[0].status == Status.unsure and found[0].handoff is not None
    assert found[1].status == Status.deviates


def test_restated_requirement_keeps_both_flags():
    reqs = [_req("a", "Efficiency must not be less than 96 percent at any speed."),
            _req("b", "Controller efficiency at any speed must not be less than 96 percent.")]
    q = "Controller efficiency is 94.5 percent."
    found = [_dev("a", q), _dev("b", q)]
    assert dedupe_deviations(reqs, found, "sub") == []
    assert all(f.status == Status.deviates for f in found)


def test_different_quotes_untouched():
    reqs = [_req("a", "Accel time 1 to 60 seconds."), _req("b", "Efficiency not less than 96 percent.")]
    found = [_dev("a", "0.1 to 30 seconds"), _dev("b", "94.5 percent")]
    assert dedupe_deviations(reqs, found, "sub") == []
