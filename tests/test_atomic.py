"""Clause-atomic splitting (SPECLOCK_ATOMIC): exact substrings, no invented text, citations still fail closed."""
from speclock import atomic, citations
from speclock.compliance import Quote, ReqResult, to_finding
from speclock.confidence import FieldCheck
from speclock.schemas import Requirement, Source, Status

PAGE = ("Provide a disconnect switch with a padlock hasp. The switch must be rated 600 V; "
        "the enclosure must be NEMA 3R and sized for the conductors.[ Gaskets must be neoprene.]")


def req(quote, rid="S-2.1-a", value=None):
    return Requirement(id=rid, section="26 00 00", paragraph="2.1", text="switch rule", value=value,
                       sources=[Source(doc="spec", page=1, quote=quote)])


def test_children_are_exact_substrings_and_cover_each_obligation():
    parts = atomic.clauses(PAGE)
    assert len(parts) >= 4
    assert all(p in PAGE for p in parts)
    assert "Gaskets must be neoprene." in parts           # outer brackets dropped, quote kept
    assert any(p.startswith("with a padlock") for p in parts)


def test_single_obligation_is_not_split():
    for q in ("Panelboards must be rated 225 A.", "Breakers complying with UL 489.",
              "Provide copper bus bars.", "See No. 5 drawing for details."):
        assert atomic.clauses(q) == [q]


def test_no_split_inside_brackets_and_no_short_fragments():
    q = "Switch must be[ fused, with fuses mounted on a frame][ non-fused] and rated 15 kV."
    parts = atomic.clauses(q)
    assert parts[0].startswith("Switch must be[ fused, with fuses mounted on a frame][ non-fused]")
    assert all(len(p.split()) >= 3 for p in parts)


def test_split_dedupes_and_keeps_value_on_its_clause():
    rs = atomic.split([req(PAGE, value="600 V"), req("The switch must be rated 600 V", rid="S-2.1-b")])
    quotes = [r.sources[0].quote for r in rs]
    assert len(quotes) == len({q.lower() for q in quotes})
    assert len({r.id for r in rs}) == len(rs)
    for r in rs:
        assert r.sources[0].quote in PAGE
        assert (r.value == "600 V") == ("600 V" in r.sources[0].quote)


def test_children_verify_on_the_spec_page():
    idx = {("spec", 1): PAGE}
    for r in atomic.split([req(PAGE)]):
        assert citations.resolve_source(r.sources[0], idx)[0] is None


def test_fabricated_submittal_quote_stays_unsure():
    r = atomic.split([req(PAGE)])[0]
    res = ReqResult(requirement_id=r.id, status="complies", confidence=0.95, addressed=True,
                    fields=[FieldCheck(field="rating", required="600 V", stated=["600 V"], result="match", quote_pages=[1])],
                    quotes=[Quote(page=1, quote="Switch rated 600 V, NEMA 3R, neoprene gaskets.")])
    f, audit = to_finding(r, res, "sub", {("sub", 1): "Model DS-30 disconnect, 240 V, NEMA 1."})
    assert f.status == Status.unsure
    assert audit["dropped_quotes"]


def _req(quote, rid="R1"):
    from speclock.schemas import Requirement, Source
    return Requirement(id=rid, section="21 13 13", paragraph="2.5", text=quote, category="general",
                       sources=[Source(doc="spec", page=3, quote=quote)])


def test_extend_completes_a_cut_sentence_from_the_page():
    from speclock import atomic
    page = "Assemblies must have current\nlisting by the authority. Each check valve must have a drain."
    out = atomic.extend([_req("Assemblies must have current")], {("spec", 3): page})
    assert out[0].sources[0].quote == "Assemblies must have current listing by the authority."


def test_extend_leaves_complete_missing_or_ambiguous_quotes_alone():
    from speclock import atomic
    page = "Units must be red. Units must be red. Valves must be brass."
    for q in ["Valves must be brass.", "Units must be", "Pumps must be"]:
        assert atomic.extend([_req(q)], {("spec", 3): page})[0].sources[0].quote == q


def test_relative_clause_after_and_is_its_own_obligation():
    from speclock import atomic
    q = ("Provide materials that are standard products of a manufacturer regularly engaged in "
         "their manufacture and that essentially duplicate items in satisfactory use for two years.")
    parts = atomic.clauses(q)
    assert len(parts) == 2 and all(p in q for p in parts)


def test_sibling_clauses_keep_their_own_deviation():
    from speclock.compliance import dedupe_deviations
    from speclock.schemas import Finding
    q = ("Branch breakers must be bolt-on molded case units with copper bus connections; "
         "the enclosure must be NEMA 250 Type 1 painted steel with hinged lockable doors.")
    kids = atomic.split([req(q, rid="S-1")])
    assert len(kids) >= 2 and atomic.siblings(kids[0], kids[-1])
    other = req("Provide UL certification documents for the assembly.", rid="S-9")
    assert not atomic.siblings(kids[0], other)
    sub = "Plug-in breakers in a NEMA Type 3R enclosure."

    def dev(rid):
        return Finding(requirement_id=rid, status=Status.deviates, confidence=0.8, reason="r",
                       sources=[Source(doc="spec", page=1, quote="x"), Source(doc="sub", page=1, quote=sub)])
    found = [dev(k.id) for k in kids]
    dedupe_deviations(kids, found, "sub")
    assert all(f.status == Status.deviates for f in found)
