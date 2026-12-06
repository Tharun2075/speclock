"""W37A: per-flag error table (replay, no model call). Every deviates flag gets one class.

  python scripts/w37/error_table.py --gold GOLD.json --dump DIR [--json OUT]

Classes: TP (aligned to a gold deviates row); CONFLICT_ON_COMPLIES (aligned to a gold complies row);
DUP_OF_CAUGHT (not aligned, best link is a gold deviates row another flag took);
DUP_ON_COMPLIES (not aligned, links only to gold complies rows); NO_GOLD (links to nothing).
Detail keys: same_req (shares requirement_id with the flag holding the linked gold row), trap (gold trap).
"""
from __future__ import annotations
import argparse, collections, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import score_protocol as sp  # noqa: E402


def table(gold: dict, dump: Path) -> list[dict]:
    rows = gold.get("complete_gold") or gold["submittal_pairs"]
    preds = sp._load_dump(gold, dump)
    out = []
    for key, pred in preds.items():
        gr = [g for g in rows if (g["spec_doc"], g["submittal_doc"]) == key]
        cand = sorted(((s, gi, pi) for gi, g in enumerate(gr) for pi, p in enumerate(pred)
                       if (s := sp._links(g, p)) > 0), reverse=True)
        match, used = {}, {}
        for _, gi, pi in cand:
            if gi not in match and pi not in used:
                match[gi], used[pi] = pi, gi
        for pi, p in enumerate(pred):
            if sp._st(p) != "deviates":
                continue
            rid = str(sp.rb._src(p, "requirement_id", ""))
            rec = {"pair": key[1], "pi": pi, "req": rid}
            if pi in used:
                g = gr[used[pi]]
                rec.update(cls="TP" if g["status"] == "deviates" else "CONFLICT_ON_COMPLIES",
                           trap=g.get("trap") or "none", gold_status=g["status"])
            else:
                links = sorted(((sp._links(g, p), gi) for gi, g in enumerate(gr) if sp._links(g, p) > 0), reverse=True)
                if not links:
                    rec.update(cls="NO_GOLD")
                else:
                    gi = links[0][1]
                    g = gr[gi]
                    taker = pred[match[gi]] if gi in match else None
                    rec.update(cls="DUP_OF_CAUGHT" if g["status"] == "deviates" else "DUP_ON_COMPLIES",
                               trap=g.get("trap") or "none", gold_status=g["status"],
                               same_req=bool(taker is not None and str(sp.rb._src(taker, "requirement_id", "")) == rid),
                               taker_status=sp._st(taker) if taker is not None else None)
            rec["quotes"] = [q[:90] for q in sp._quotes(p)][:3]
            rec["reason"] = str(sp.rb._src(p, "reason", ""))[:160]
            rec["conf"] = sp.rb._src(p, "confidence", None)
            out.append(rec)
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--gold", type=Path, required=True)
    ap.add_argument("--dump", type=Path, required=True)
    ap.add_argument("--json", type=Path)
    a = ap.parse_args()
    t = table(json.loads(a.gold.read_text()), a.dump)
    c = collections.Counter(r["cls"] for r in t)
    n = len(t)
    print("flags", n, {k: f"{v} ({v/n:.0%})" for k, v in c.most_common()})
    d = collections.Counter((r["cls"], r.get("trap"), r.get("same_req")) for r in t if r["cls"] != "TP")
    for k, v in d.most_common(14):
        print(" ", k, v)
    if a.json:
        a.json.write_text(json.dumps(t, indent=1, default=str))


if __name__ == "__main__":
    main()
