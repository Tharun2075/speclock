"""Abstain rule: turn per-field checks into a status, a confidence and a hand-off.

The model reports what each field requires and what the submittal states; the
decision below is deterministic so the abstain behaviour never depends on the
model's own mood:
  - a rating field with conflicting stated values   -> unsure
  - a rating field not stated while the
    requirement is otherwise addressed              -> unsure
  - any other field stated with a non-compliant
    value anywhere (table cell, note, footnote)     -> deviates
  - non-rating fields not stated, others matching   -> complies
  - addressed but no field stated at all            -> missing
  - evidence needs a document that was not supplied -> unsure (two-hop)
  - any field stated and different                  -> deviates
  - nothing about the requirement in the submittal  -> missing
  - a "match" on a qualified value (e.g. "15 kV class",
    "nominal") the spec does not use                 -> unsure
  - every field stated and matching                 -> complies
Every unsure result gets confidence < 0.5 and a hand-off to the engineer of record.
"""
from __future__ import annotations

import re
from typing import Literal, Optional

from pydantic import BaseModel, Field

from speclock.schemas import HANDOFF_THRESHOLD, Handoff, Status

ENGINEER = "engineer of record"
UNSURE_CAP = 0.4          # confidence ceiling for any unsure result (< HANDOFF_THRESHOLD)

# Words that make a stated value a class / nominal / approximate value, not the rated one.
# Fields whose conflict or absence the engineer of record must settle (ratings are safety values).
_RATING = re.compile(r"rating|rated|voltage|volt|\bkv\b|current|amp|\bka\b|interrupt|short.?circuit|withstand"
                     r"|capacity|\bkva\b|\bkw\b|horsepower|\bhp\b|pressure", re.I)  # temperature is a service condition, not a rating
_QUALIFIER = re.compile(r"\b(class|nominal|approx\w*|typical|about|up to|similar|equivalent|or equal)\b", re.I)


class FieldCheck(BaseModel):
    """One checked field of one requirement, e.g. voltage or short-circuit rating."""
    field: str = Field(..., description="Field name, e.g. 'voltage', 'rating', 'standard'.")
    required: str = Field(..., description="Value the spec requires, as written.")
    stated: list[str] = Field(default_factory=list, description="Every value the submittal states for this field.")
    result: Literal["match", "mismatch", "not_stated", "conflict"]
    quote_pages: list[int] = Field(default_factory=list)


class Decision(BaseModel):
    status: Status
    confidence: float
    reason: str
    handoff: Optional[Handoff] = None


def handoff(reason: str) -> Handoff:
    return Handoff(to=ENGINEER, reason=f"Needs a decision by the {ENGINEER}: {reason}")


def decide(
    fields: list[FieldCheck],
    model_status: Status | str | None = None,
    model_confidence: float = 0.5,
    missing_documents: list[str] | None = None,
    addressed: bool | None = None,
) -> Decision:
    """Deterministic status from field checks. model_* are used only as a fallback."""
    conf = max(0.0, min(1.0, float(model_confidence)))
    # A stated field means the submittal speaks to the requirement, whatever the model's flag says.
    addressed = bool(addressed) or any(f.stated for f in fields) or (
        addressed is None and model_status not in (None, "missing", Status.missing))
    # A field "conflicts" if the model says so or if it saw more than one distinct value.
    conflicting = [f for f in fields if f.result == "conflict"
                   or len({_n(v) for v in f.stated}) > 1]
    conflicts = [f for f in conflicting if is_rating(f)]
    unstated = [f for f in fields if f.result == "not_stated" or not f.stated]
    rating_unstated = [f for f in unstated if is_rating(f)]
    # A non-rating field stated two ways, one of them flagged, is a deviation: any non-compliant value counts.
    mismatched = [f for f in fields if f not in conflicts and f.stated
                  and (f.result == "mismatch" or (f.result == "conflict"))]

    def unsure(reason: str) -> Decision:
        c = min(conf, UNSURE_CAP)
        return Decision(status=Status.unsure, confidence=c, reason=reason, handoff=handoff(reason))

    if conflicts:
        f = conflicts[0]
        return unsure(f"conflicting {f.field} values in the submittal: {', '.join(f.stated)}; required {f.required}")
    if missing_documents:
        return unsure("evidence depends on a document that was not supplied: " + ", ".join(missing_documents))
    if fields and addressed and rating_unstated and not mismatched:
        names = ", ".join(f.field for f in rating_unstated)
        return unsure(f"submittal addresses the item but does not state {names}")
    if mismatched:
        f = mismatched[0]
        return Decision(status=Status.deviates, confidence=max(conf, 0.6),
                        reason=f"{f.field}: requires {f.required}, submittal states {', '.join(f.stated)}")
    if fields and (not addressed or not any(f.stated for f in fields)):
        return Decision(status=Status.missing, confidence=max(conf, 0.6),
                        reason="the submittal does not address this requirement")
    qualified = [f for f in fields if f.result == "match" and any(
        set(m.lower() for m in _QUALIFIER.findall(v)) - set(m.lower() for m in _QUALIFIER.findall(f.required))
        for v in f.stated)]
    if qualified:
        f = qualified[0]
        return unsure(f"{f.field}: submittal states {', '.join(f.stated)}, a qualified value, "
                      f"while the spec requires {f.required}")
    matched = [f for f in fields if f.result == "match" and f.stated]
    if matched and all(f.result == "match" or f in unstated for f in fields):
        rest = [f.field for f in unstated]
        return Decision(status=Status.complies, confidence=max(conf, 0.6),
                        reason="; ".join(f"{f.field} {f.stated[0]} meets {f.required}" for f in matched)
                        + (f"; not stated (not a rating): {', '.join(rest)}" if rest else ""))
    # No field breakdown: fall back to the model's call, still honouring the threshold.
    st = Status(model_status) if model_status else Status.unsure
    if st == Status.unsure or conf < HANDOFF_THRESHOLD:
        return unsure("model could not decide with enough confidence")
    return Decision(status=st, confidence=conf, reason="model judgement without field breakdown")


def is_rating(f: FieldCheck) -> bool:
    return bool(_RATING.search(f.field))


def _n(v: str) -> str:
    return "".join(v.lower().split())


# Wave 20B: the 0-1 score is a review-order score, not a probability. It is shown only as a frozen band.
# Cut points frozen 2026-12-05 before the dev reliability table was computed: 0.5 = hand-off threshold,
# 0.7 = run_benchmark CONFIDENT, 0.9. Measured strict precision per band: evidence/calibration-dev.md.
REVIEW_BANDS = (("A", 0.9), ("B", 0.7), ("C", 0.5), ("D", 0.0))
BAND_NOTE = "review band (orders the review queue; not a probability of being right)"


def review_band(score: float) -> str:
    """Frozen band letter for a 0-1 review score: A >= 0.9, B >= 0.7, C >= 0.5, D below (handed off)."""
    for name, cut in REVIEW_BANDS:
        if float(score) >= cut:
            return name
    return "D"
