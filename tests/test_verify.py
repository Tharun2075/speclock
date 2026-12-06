"""Wave 10: one verifier call per deviates flag; only "contradict" keeps the flag (stub backend, no API)."""
import pytest

from speclock import llm
from speclock.compliance import VERIFY_SYSTEM, parse_label, verify_deviations
from speclock.schemas import Finding, Requirement, Source, Status


def _req(rid, text):
    return Requirement(id=rid, section="26 29 23", paragraph=rid, text=text,
                       sources=[Source(doc="spec", page=1, quote=text)])


def _f(rid, status=Status.deviates, conf=0.93, reason="SECRET-RATIONALE"):
    return Finding(requirement_id=rid, status=status, confidence=conf, reason=reason,
                   sources=[Source(doc="spec", page=1, quote=f"spec quote {rid}"),
                            Source(doc="sub", page=2, quote=f"submittal quote {rid}")])


@pytest.fixture
def stub():
    seen = []

    def make(replies):
        def backend(system, user, model):
            seen.append((system, user, model))
            rid = user.split("spec quote ")[1].split("\n")[0]
            return replies[rid], 10, 1
        llm.set_backend(backend)
        return seen
    yield make
    llm.set_backend(None)


def test_labels_keep_or_demote(stub):
    seen = stub({"a": "contradict", "b": "not-contradict", "c": "cannot-tell", "d": "I think it deviates"})
    reqs = [_req(r, f"req {r}") for r in "abcde"]
    found = [_f("a"), _f("b"), _f("c"), _f("d"), _f("e", Status.complies)]
    labels = verify_deviations(reqs, found, "sub", mode="plain")
    assert labels == {0: "contradict", 1: "not-contradict", 2: "cannot-tell", 3: "cannot-tell"}
    assert [f.status for f in found] == [Status.deviates, Status.unsure, Status.unsure, Status.unsure, Status.complies]
    assert len(seen) == 4  # the complies row is never sent
    assert all(f.handoff is not None for f in found[1:4])


def test_prompt_is_frozen_and_hides_rationale(stub):
    seen = stub({"a": "contradict"})
    verify_deviations([_req("a", "Enclosure must be NEMA 1.")], [_f("a")], "sub", mode="plain")
    system, user, _ = seen[0]
    assert system == VERIFY_SYSTEM and system.startswith("You verify one alleged specification deviation")
    assert user == ("Requirement: Enclosure must be NEMA 1.\nSpecification quote: spec quote a\n"
                    "Submittal quote: submittal quote a")
    assert "SECRET-RATIONALE" not in user and "0.93" not in user


def test_backend_error_fails_closed(stub):
    def boom(system, user, model):
        raise RuntimeError("down")
    llm.set_backend(boom)
    found = [_f("a")]
    assert verify_deviations([_req("a", "x")], found, "sub", mode="plain") == {0: "cannot-tell"}
    assert found[0].status == Status.unsure


def test_parse_label():
    assert parse_label(" `Contradict`.\n") == "contradict"
    assert parse_label("not-contradict") == "not-contradict"
    assert parse_label("contradict because 5 < 6") == "cannot-tell"
    assert parse_label("") == "cannot-tell"
    assert parse_label("Both name the enclosure; 3R is not 1.\n\n**contradict**") == "contradict"
    assert parse_label("contradict\nor maybe cannot-tell?") == "cannot-tell"


def test_verify_default_on_and_env_off(monkeypatch):
    """Wave 11: the flag-check ships on; SPECLOCK_VERIFY=0 turns it off."""
    import importlib
    from speclock import compliance
    monkeypatch.delenv("SPECLOCK_VERIFY", raising=False)
    assert importlib.reload(compliance).VERIFY is True
    monkeypatch.setenv("SPECLOCK_VERIFY", "0")
    assert importlib.reload(compliance).VERIFY is False
    monkeypatch.delenv("SPECLOCK_VERIFY")
    importlib.reload(compliance)


# Wave 11: Ergo design (Prompt A, Prompt B on CANNOT_TELL, numeric fallback on UNRESOLVED).
from speclock.compliance import PROMPT_A, PROMPT_B, context_block, numeric_violation, parse_tagged


@pytest.fixture
def ab():
    seen = []

    def make(a_replies, b_replies=None):
        queues = {k: list(v) if isinstance(v, list) else [v] for k, v in a_replies.items()}
        bq = {k: list(v) if isinstance(v, list) else [v] for k, v in (b_replies or {}).items()}

        def backend(system, user, model):
            seen.append((system, user, model))
            rid = user.split("spec quote ")[1].split("\n")[0].strip()
            q = queues if system == PROMPT_A else bq
            return (q[rid].pop(0) if len(q[rid]) > 1 else q[rid][0]), 10, 1
        llm.set_backend(backend)
        return seen
    yield make
    llm.set_backend(None)


def test_ab_decision_rule(ab):
    seen = ab({"a": "why\nLABEL: CONTRADICT", "b": "LABEL: NO_CONTRADICT", "c": "LABEL: CANNOT_TELL",
               "d": "LABEL: CANNOT_TELL", "e": "LABEL: CANNOT_TELL"},
              {"c": "LABEL: CONFLICT", "d": "**LABEL: COMPLIANT**", "e": "LABEL: UNRESOLVED"})
    reqs = [_req(r, f"req {r}") for r in "abcde"]
    found = [_f(r) for r in "abcde"]
    labels = verify_deviations(reqs, found, "sub", mode="AB")
    assert labels[0] == "A:CONTRADICT" and labels[2] == "A:CANNOT_TELL B:CONFLICT"
    assert labels[4] == "A:CANNOT_TELL B:UNRESOLVED num:no"
    assert [f.status for f in found] == [Status.deviates, Status.unsure, Status.deviates, Status.unsure, Status.unsure]
    assert sum(1 for s, _, _ in seen if s == PROMPT_B) == 3  # B only after CANNOT_TELL
    assert all("SECRET-RATIONALE" not in u for _, u, _ in seen)


def test_variant_a_only_contradict_keeps(ab):
    seen = ab({"a": "LABEL: CANNOT_TELL", "b": "LABEL: CONTRADICT"})
    found = [_f("a"), _f("b")]
    verify_deviations([_req("a", "x"), _req("b", "y")], found, "sub", mode="A")
    assert [f.status for f in found] == [Status.unsure, Status.deviates]
    assert all(s == PROMPT_A for s, _, _ in seen)


def test_malformed_reply_is_retried_not_demoted(ab):
    seen = ab({"a": ["I ran out of tokens", "LABEL: CONTRADICT"]})
    found = [_f("a")]
    assert verify_deviations([_req("a", "x")], found, "sub", mode="AB") == {0: "A:CONTRADICT"}
    assert found[0].status == Status.deviates and len(seen) == 2


def test_parse_tagged():
    assert parse_tagged("x\nLABEL: CANNOT_TELL\n", ("CONTRADICT", "NO_CONTRADICT", "CANNOT_TELL")) == "CANNOT_TELL"
    assert parse_tagged("`LABEL: contradict`", ("CONTRADICT",)) == "CONTRADICT"
    assert parse_tagged("no label", ("CONTRADICT",)) is None


def test_numeric_fallback():
    r = Requirement(id="r", section="s", paragraph="p", text="Short-circuit rating shall be not less than 65 kA.",
                    parameter="short-circuit rating", value="65", unit="kA", sources=[Source(doc="spec", page=1, quote="q")])
    assert numeric_violation(r, "Short-circuit rating: 42 kA")
    assert not numeric_violation(r, "Short-circuit rating: 100 kA")
    assert not numeric_violation(r, "Weight 42 kg")  # other property and dimension
    e = Requirement(id="e", section="s", paragraph="p", text="Voltage shall be 480 V.", parameter="voltage",
                    value="480", unit="V", sources=[Source(doc="spec", page=1, quote="q")])
    assert numeric_violation(e, "Voltage 208 V") and not numeric_violation(e, "Voltage 480V")


def test_context_block_carries_page_text():
    r = _req("a", "Enclosure must be NEMA 1.")
    f = _f("a")
    idx = {("spec", 1): "PART 2 PRODUCTS. spec quote a. Table 1 Enclosure types.",
           ("sub", 2): "Model X-200 data sheet. submittal quote a. Rated 480 V."}
    out = context_block(r, f, "sub", idx)
    assert "Table 1 Enclosure types" in out and "Model X-200" in out and "SECRET" not in out
