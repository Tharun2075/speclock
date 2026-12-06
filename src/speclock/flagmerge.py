"""Wave 32A: group findings per submittal item.

Several spec paragraphs can rate one submittal line (text vs table, a pointer row, an addendum). Each row stays,
with its own status and citations; this only adds an `item_group` note. The primary row of an item is its most
confident deviates row (else the first row) and lists the sibling spec citations as `also_conflicts_with`
(deviates siblings) and `agrees_with` (complies siblings). Nothing is dropped and no status moves.
"""
from __future__ import annotations

import hashlib

from .dedup import _is_sub, _spec, _sub_key
from .schemas import Finding, ItemGroup, Source, Status

def on() -> bool:
    import os
    return os.environ.get("SPECLOCK_ITEM_GROUP", "0") == "1"


_RATED = (Status.deviates, Status.complies)


def item_key(f: Finding):
    return _sub_key(f)


def _item_id(key) -> str:
    return "item-" + hashlib.sha1(repr(key).encode()).hexdigest()[:8]


def _cite(f: Finding) -> list[Source]:
    sp = _spec(f)
    return [sp] if sp else []


def annotate(findings: list[Finding]) -> list[Finding]:
    """Same rows, same order; rows that share a submittal item gain an item_group note."""
    findings = [f.model_copy(update={"item_group": None}) if f.item_group else f for f in findings]
    groups: dict = {}
    for i, f in enumerate(findings):
        k = item_key(f) if f.status in _RATED else None
        if k is not None:
            groups.setdefault(k, []).append(i)
    out = list(findings)
    for k, idx in groups.items():
        if len(idx) < 2:
            continue
        devs = [i for i in idx if findings[i].status == Status.deviates]
        prim = max(devs, key=lambda i: (findings[i].confidence, -i)) if devs else idx[0]
        pf, iid = findings[prim], _item_id(k)
        conf = [s for i in devs if i != prim for s in _cite(findings[i])]
        agree = [s for i in idx if findings[i].status == Status.complies and i != prim for s in _cite(findings[i])]
        out[prim] = pf.model_copy(update={"item_group": ItemGroup(item_id=iid, role="primary", primary=pf.requirement_id,
                                                                 also_conflicts_with=conf, agrees_with=agree)})
        for i in idx:
            if i != prim:
                out[i] = findings[i].model_copy(update={"item_group": ItemGroup(item_id=iid, role="sibling", primary=pf.requirement_id)})
    return out


def items(findings: list[Finding]) -> list[dict]:
    """One row per flagged item (an item with at least one deviates row), raw rows untouched."""
    ann = annotate(findings)
    seen, rows = {}, []
    for f in ann:
        if f.status != Status.deviates:
            continue
        key = f.item_group.item_id if f.item_group else f.requirement_id + "|" + repr(item_key(f))
        if key in seen:
            continue
        seen[key] = 1
        g = f.item_group
        rows.append({"item_id": key, "requirement_id": f.requirement_id, "primary": g.primary if g else f.requirement_id,
                     "n_rows": 1 + (len(g.also_conflicts_with) + len(g.agrees_with) if g else 0)})
    return rows
