"""Run settings: model names, prices, retry limits. Override models by env."""
from __future__ import annotations

import os

# Wave 31 release profile: the flags that held up on r12/h12 are ON by default. One block, one switch.
# SPECLOCK_PROFILE=baseline turns the whole block off; any flag set in the environment wins over the default.
# Left OFF on purpose: SPECLOCK_NOTES (general-note scoping; slice drops not ruled out), SPECLOCK_GRAPH, SPECLOCK_ADJUDICATE (paid step).
RELEASE_DEFAULTS = {
    "SPECLOCK_DEDUP": "1",          # merge same-verdict same-value rows (reporting layer, raw rows kept)
    "SPECLOCK_DEDUP_POINTER": "1",  # pointer row folds into the row that carries the value
    "SPECLOCK_ITEM_GROUP": "1",     # W32A: rows on one submittal line get an item_group note (no row dropped, no status moved)
    "SPECLOCK_UNITS": "deviate",    # unit-conversion guard: broken one-sided limit -> deviates
    "SPECLOCK_RANGES": "1",         # typed min/max/range comparator
    "SPECLOCK_COMPLY_GATE": "1",    # complies stays clear only with evidence; else unsure/deviates
    "SPECLOCK_NOTES2": "1",         # W32B: add-only second pass for Part 1 general notes (r12 83.3->89.3, h12 79.8->86.9 strict recall)
    "SPECLOCK_SCAN_VISION": "1",    # W36: weak scanned pages re-read by Claude vision (scan strict recall h12 15.7->84.3, g12 25.7->78.6; +~$1.2 per 10 pairs; page images go to the model API)
    "SPECLOCK_PRECISION": "1",      # W38: spec's own precedence clause folds table-vs-paragraph duplicates (g12 text strict precision 56.4->91.0, recall unchanged, false clears 0; needs a precedence clause in the spec, else no fold)
    "SPECLOCK_SCAN_PRECISION": "1", # W40: on scans the same fold also takes a scan-downgraded "complies" row (g12 scan strict precision 77.5->90.2 like-for-like, recall 78.6 unchanged, false clears 0; h12 scan 80->89, tuned on)
    "SPECLOCK_CLEAR_GUARD": "1",    # W40: a complies row whose Pa value breaches an in. w.g. limit becomes unsure (both h12 false clears had this cause; fired on 0 g12 rows, so no held-out benefit shown)
}
if os.environ.get("SPECLOCK_PROFILE", "release") != "baseline":
    for _k, _v in RELEASE_DEFAULTS.items():
        os.environ.setdefault(_k, _v)

MAIN_MODEL = os.environ.get("SPECLOCK_MAIN_MODEL", "claude-sonnet-5-5")
CHEAP_MODEL = os.environ.get("SPECLOCK_CHEAP_MODEL", "claude-haiku-5-5")
# Model for the compliance step only (defaults to MAIN_MODEL).
COMPLIANCE_MODEL = os.environ.get("SPECLOCK_COMPLIANCE_MODEL", MAIN_MODEL)
# Model for the deviation flag-check (compliance.verify_deviations).
VERIFY_MODEL = os.environ.get("SPECLOCK_VERIFY_MODEL", MAIN_MODEL)
# Model for the second-pass resolver of unsure rows (compliance.resolve_unsure): the strongest Claude model.
RESOLVE_MODEL = os.environ.get("SPECLOCK_RESOLVE_MODEL", "claude-opus-5-5")

# USD per million tokens (input, output). Local models cost nothing.
PRICES_PER_MTOK: dict[str, tuple[float, float]] = {
    "claude-sonnet-5-5": (2.0, 10.0),
    "claude-haiku-5-5": (0.10, 0.50),
    "claude-opus-5-5": (4.0, 20.0),
}

WORKERS = int(os.environ.get("SPECLOCK_WORKERS", "6"))  # parallel model calls per stage
MAX_RETRIES = 1          # one retry after a bad JSON / schema reply
MAX_TOKENS = 16000
EFFORT = os.environ.get("SPECLOCK_EFFORT", "medium")  # low | medium | high
# Needed only for an org-wide key that is not scoped to one workspace.
WORKSPACE_ID = os.environ.get("SPECLOCK_WORKSPACE_ID", "")


def offline() -> bool:
    """True when every call must go to the local model hook."""
    return os.environ.get("SPECLOCK_OFFLINE", "") == "1"


# Offline (local model) compliance and bid verdicts are not validated: 45.5% deviation
# precision on held-out set 2 (evidence/T7b-offline.json). They abstain unless this is set.
OFFLINE_HOLDOUT_NOTE = "45.5% deviation precision on held-out set 2"


# Wave 20B: offline mode is assist only. Printed before any document is read and written on every export.
ASSIST_ONLY_STATUS = "Assist only: retrieval and citation support; no compliance verdicts"


def offline_verdicts_allowed() -> bool:
    """True only when the user opts in to unvalidated local-model verdicts."""
    return os.environ.get("SPECLOCK_OFFLINE_VERDICTS", "") == "1"


def contain_offline() -> bool:
    """True when offline verdicts must be turned into unsure hand-offs."""
    return offline() and not offline_verdicts_allowed()


def price(model: str, input_tokens: int, output_tokens: int) -> float:
    pin, pout = PRICES_PER_MTOK.get(model, (0.0, 0.0))
    return (input_tokens * pin + output_tokens * pout) / 1_000_000


OFFLINE_LABEL = "Offline Assist - experimental, human review required"


def offline_assist_info() -> dict | None:
    """Fields every export carries in offline mode; None online (online output shape is unchanged)."""
    if not offline():
        return None
    import re
    from .models import local
    name = local.model_name()
    m = re.search(r"(\d+)\s*-?bit", name, re.I)
    return {"mode": "offline_assist", "label": OFFLINE_LABEL, "model": name,
            "quantization": f"{m.group(1)}-bit" if m else "unknown",
            "autonomous_compliance": False}
