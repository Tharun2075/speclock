"""Wave 32A: per-submittal-item precision view, beside (never instead of) the raw per-flag precision.

Replays a SPECLOCK_PRED_DUMP folder with no model call. The raw view is the frozen scorer (score_protocol.py)
on the rows as dumped. The item view groups rows that rate one submittal line (flagmerge.annotate) and counts
each item with at least one deviates row once. An item is `true` when any of its deviates rows links to a gold
deviates row, `gold_complies` when its deviates rows link only to gold complies rows (a spec paragraph conflict
the gold calls fine), `no_gold` when they link to nothing. The two precisions answer different questions; the
raw one is the scorer's definition and is never hidden.

  python scripts/item_precision.py --gold GOLD.json --dump DIR [--out ANNOTATED_DIR] [--json FILE]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import score_protocol as sp  # noqa: E402
from speclock import flagmerge  # noqa: E402
from speclock.schemas import Finding, Status  # noqa: E402


def replay(gold: dict, dump: Path, out: Path | None = None) -> dict:
    rows = gold.get("complete_gold") or gold["submittal_pairs"]
    raw = sp._load_dump(gold, dump)
    ann = {}
    for key, preds in raw.items():
        fs = [Finding(**p) for p in preds]
        a = flagmerge.annotate(fs)
        assert [x.status for x in a] == [x.status for x in fs] and len(a) == len(fs), "flagmerge moved a status or dropped a row"
        ann[key] = [x.model_dump(mode="json") for x in a]
        if out:
            out.mkdir(parents=True, exist_ok=True)
            (out / f"heldout-compliance-{key[1]}.json").write_text(json.dumps(ann[key]))
    r_raw, r_ann = sp.score_run(gold, raw), sp.score_run(gold, ann)
    cnt = {"true": 0, "gold_complies": 0, "no_gold": 0}
    flags_rows = 0
    for key, preds in ann.items():
        gr = [g for g in rows if (g["spec_doc"], g["submittal_doc"]) == key]
        groups: dict = {}
        for p in preds:
            if p["status"] != "deviates":
                continue
            flags_rows += 1
            ig = p.get("item_group")
            groups.setdefault(ig["item_id"] if ig else "solo-" + p["requirement_id"] + str(len(groups)), []).append(p)
        for ps in groups.values():
            hits = []
            for p in ps:
                sc = [(sp._links(g, p), g) for g in gr]
                sc = [x for x in sc if x[0] > 0]
                if sc:
                    hits.append(max(sc, key=lambda x: x[0])[1]["status"])
            cnt["true" if "deviates" in hits else "gold_complies" if hits else "no_gold"] += 1
    n = sum(cnt.values())
    return {"raw": r_raw["summary"], "annotated": r_ann["summary"],
            "item": {"flag_rows": flags_rows, "items": n, **cnt, "item_precision": round(cnt["true"] / n, 4) if n else None}}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--gold", type=Path, required=True)
    ap.add_argument("--dump", type=Path, required=True)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--json", type=Path)
    a = ap.parse_args()
    res = replay(json.loads(a.gold.read_text()), a.dump, a.out)
    keys = ["strict_precision", "strict_recall", "surfaced_recall", "gold_row_precision", "flags", "true_on_gold", "false_on_gold", "duplicate", "no_gold"]
    for k in ("raw", "annotated"):
        print(k, {x: res[k].get(x) for x in keys if x in res[k]})
    print("item", res["item"])
    if a.json:
        a.json.write_text(json.dumps(res, indent=1, default=str))


if __name__ == "__main__":
    main()
