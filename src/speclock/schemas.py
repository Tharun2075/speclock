"""Shared data contracts. Every agent reads and writes these; schemas/*.json is generated from them.

Design rules enforced here, not by convention:
- every Finding cites at least one Source (document, page, exact quote);
- confidence is a number in [0, 1];
- an `unsure` finding, or one below the hand-off threshold, must carry a hand-off;
- an AwardRecommendation is always `approval_required=True` and there is no "awarded" state.
"""
from __future__ import annotations

from enum import Enum
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

HANDOFF_THRESHOLD = 0.5


class Source(BaseModel):
    model_config = ConfigDict(extra="forbid")
    doc: str = Field(..., min_length=1, description="Document id or file name as given in the input.")
    page: int = Field(..., ge=1, description="1-based page number in that document.")
    quote: str = Field(..., min_length=1, description="Exact text copied from that page.")


class Requirement(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str = Field(..., description="Stable id, e.g. '26 23 00-2.3.1-a'.")
    section: str = Field(..., description="Spec section number, e.g. '26 23 00'.")
    paragraph: str = Field(..., description="Paragraph number in the spec, e.g. '2.3.1'.")
    text: str = Field(..., min_length=1)
    category: Optional[str] = Field(None, description="e.g. rating, voltage, short-circuit, testing, submittal.")
    parameter: Optional[str] = None
    value: Optional[str] = None
    unit: Optional[str] = None
    sources: list[Source] = Field(..., min_length=1)


class Status(str, Enum):
    complies = "complies"
    deviates = "deviates"
    missing = "missing"
    unsure = "unsure"


class Handoff(BaseModel):
    model_config = ConfigDict(extra="forbid")
    to: str = Field("engineer of record", description="Role that must decide.")
    reason: str = Field(..., min_length=1)


class ItemGroup(BaseModel):
    """Wave 32A: rows rating one submittal line are one item. Additive; status and sources of every row stay as they were."""
    model_config = ConfigDict(extra="forbid")
    item_id: str
    role: Literal["primary", "sibling"]
    primary: str = Field(..., description="requirement_id of the row that carries the item.")
    also_conflicts_with: list[Source] = Field(default_factory=list, description="Spec citations of sibling deviates rows (primary only).")
    agrees_with: list[Source] = Field(default_factory=list, description="Spec citations of sibling complies rows (primary only).")


class Finding(BaseModel):
    model_config = ConfigDict(extra="forbid")
    requirement_id: str
    status: Status
    confidence: float = Field(..., ge=0.0, le=1.0)
    reason: str = Field(..., min_length=1)
    sources: list[Source] = Field(..., min_length=1, description="Spec and submittal citations; never empty.")
    handoff: Optional[Handoff] = None
    item_group: Optional[ItemGroup] = None

    @model_validator(mode="after")
    def _handoff_when_unsure(self) -> "Finding":
        if (self.status == Status.unsure or self.confidence < HANDOFF_THRESHOLD) and self.handoff is None:
            raise ValueError("unsure or low-confidence findings must carry a hand-off to a human")
        return self


class BidLine(BaseModel):
    model_config = ConfigDict(extra="forbid")
    bidder: str = Field(..., description="Bidder label as written in the bid (synthetic in our samples).")
    scope_item: str
    included: Literal["included", "excluded", "conditional", "not_stated"]
    price: Optional[float] = Field(None, ge=0, description="Price as stated in the bid; None when not stated.")
    currency: Optional[str] = None
    condition: Optional[str] = None
    gap_price: Optional[float] = Field(None, ge=0, description="Estimate to cover an excluded/missing item; labelled as estimate.")
    sources: list[Source] = Field(..., min_length=1)
    version: int = Field(1, ge=1, description="Compare-and-set version for concurrent edits.")


class AwardRecommendation(BaseModel):
    """A recommendation for human approval. There is deliberately no 'awarded' or 'final' state."""
    model_config = ConfigDict(extra="forbid")
    recommended_bidder: Optional[str] = None
    state: Literal["recommendation_for_human_approval"] = "recommendation_for_human_approval"
    approval_required: Literal[True] = True
    approver_role: str = "buyer's authorised signatory"
    reasons: list[str] = Field(..., min_length=1)
    sources: list[Source] = Field(..., min_length=1)
    confidence: float = Field(..., ge=0.0, le=1.0)

    @field_validator("approval_required", mode="before")
    @classmethod
    def _always_true(cls, v):
        if v is not True:
            raise ValueError("approval_required is always True; SpecLock never awards")
        return v


ALL_MODELS = {m.__name__: m for m in (Source, Requirement, Handoff, Finding, BidLine, AwardRecommendation)}
