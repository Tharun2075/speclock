"""g12 scorer: h12 frozen logic (copied from h12/private/score_impl.py), paths -> g12; adds gold-row precision.
usage: score_g12.py <dump-dir|run-dir> [text|scan] [setname=g12]   (setname h12 re-scores h12 for definition check)"""
import json, sys, collections
from pathlib import Path
B = Path("/Users/thar/.workflow/scratch/contests/kaya-ai-grand-challenge-edition-2/build")
SET = sys.argv[3] if len(sys.argv) > 3 else "g12"
H = B / SET
sys.path.insert(0, str(B / "wt/scanprec/scripts")); sys.path.insert(0, str(B / "wt/scanprec/src"))
import score_protocol as sp, run_benchmark as rb
import speclock; assert "wt/scanprec" in speclock.__file__, speclock.__file__
from speclock import citations
arg = Path(sys.argv[1]); dump = arg / "dump" if (arg / "dump").is_dir() else arg
files = sorted(dump.glob("heldout-compliance-*.json"))
kind = sys.argv[2] if len(sys.argv) > 2 else "text"
gold = json.loads((H / "private" / kind / "gold/gold.json").read_text()); rows = gold["complete_gold"]
DOCS = H / "docs"
pairs = {}
for g in rows: pairs.setdefault((g["spec_doc"], g["submittal_doc"]), []).append(g)
preds = sp._load_dump(gold, dump)
res = sp.score_run(gold, preds); s = res["summary"]
sl = collections.defaultdict(lambda: [0, 0, 0]); c = collections.Counter()
for key, gr in pairs.items():
    pred = preds[key]
    cand = sorted(((x, gi, pi) for gi, g in enumerate(gr) for pi, p in enumerate(pred) if (x := sp._links(g, p)) > 0), reverse=True)
    m, used = {}, set()
    for _, gi, pi in cand:
        if gi not in m and pi not in used: m[gi] = pi; used.add(pi)
    for gi, g in enumerate(gr):
        ps = sp._st(pred[m[gi]]) if gi in m else "NONE"; gs = g["status"]; c["rows"] += 1
        if ps == "unsure": c["unsure"] += 1
        if ps in ("deviates", "complies") and ps != gs: c["wrong_confident"] += 1
        if ps == "deviates": c["flag_on_gold"] += 1; c["flag_on_gold_ok"] += gs == "deviates"
        if gs == "deviates" and ps == "complies": c["false_clear"] += 1
        if gs != "deviates": continue
        caught = ps == "deviates"; surf = ps in ("deviates", "unsure")
        for t in [g.get("trap") or "none"] + (["SCANNED"] if g.get("scanned") else []):
            sl[t][0] += 1; sl[t][1] += caught; sl[t][2] += surf
t = [0, 0]
for (sd, sb), pr in preds.items():
    r = rb.citation_validity(pr, rb._index(DOCS / f"{sd}.pdf", DOCS / f"{sb}.pdf"), citations.check_source)
    t[0] += r["sources_checked"]; t[1] += r["sources_valid"]
cost = None
for p in (arg / "cost.json", arg.parent / "cost.json"):
    if p.exists(): cost = round(json.loads(p.read_text())["final"]["usd"], 3); break
g_, cg = s["deviation_gold"], s["deviation_caught"]; sf = sum(v[2] for k, v in sl.items() if k not in ("SCANNED",))
print(f"{SET}[{kind}] pairs={len(pairs)} rows={c['rows']} deviation_gold={g_}")
print(f"strict recall {s['strict_recall']} ({cg}/{g_})  surfaced recall {round(sf/g_,3) if g_ else None} ({sf}/{g_})")
print(f"strict precision {s['strict_precision']} flags={s['flags']} no_gold_flags={s['no_gold']}")
print(f"gold-row precision {round(c['flag_on_gold_ok']/c['flag_on_gold'],4) if c['flag_on_gold'] else None} ({c['flag_on_gold_ok']}/{c['flag_on_gold']})")
print(f"false clears {c['false_clear']}  wrong-confident {c['wrong_confident']}  unsure {c['unsure']}/{c['rows']} ({round(c['unsure']/c['rows'],3)})")
print(f"citation validity {round(t[1]/t[0],4) if t[0] else None} ({t[1]}/{t[0]})  cost usd {cost}")
print("slices caught/surfaced/gold:", {k: f"{v[1]}/{v[2]}/{v[0]}" for k, v in sorted(sl.items())})
