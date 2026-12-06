"""python score_dump.py WT DEVDIR DUMP -> strict recall/precision, false clears, status flips on complies gold rows (frozen sp-1 scorer)"""
import json, sys, collections
from pathlib import Path
wt, dev, dump = (Path(a).resolve() for a in sys.argv[1:4])
sys.path.insert(0, str(wt / "scripts")); sys.path.insert(0, str(wt / "src"))
import score_protocol as sp
gold = json.loads((dev / "gold/gold.json").read_text())
preds = sp._load_dump(gold, dump); res = sp.score_run(gold, preds); s = res["summary"]
pairs = collections.defaultdict(list)
for g in gold["complete_gold"]: pairs[(g["spec_doc"], g["submittal_doc"])].append(g)
fc, fa, unsure_c, unsure_d, conf = 0, 0, 0, 0, 0
sl = collections.defaultdict(lambda: [0, 0])
for key, gr in pairs.items():
    pred = preds[key]; cand = sorted(((x, gi, pi) for gi, g in enumerate(gr) for pi, p in enumerate(pred) if (x := sp._links(g, p)) > 0), reverse=True)
    m, used = {}, set()
    for _, gi, pi in cand:
        if gi not in m and pi not in used: m[gi] = pi; used.add(pi)
    for gi, g in enumerate(gr):
        st = sp._st(pred[m[gi]]) if gi in m else None
        if g["status"] == "deviates":
            if st == "complies": fc += 1; print("FALSE CLEAR", g["requirement_id"], g.get("trap"))
            if st == "deviates": sl[g.get("trap") or "none"][0] += 1
            sl[g.get("trap") or "none"][1] += 1
            if st == "unsure": unsure_d += 1
        elif g["status"] == "complies":
            if st == "deviates": fa += 1
            if st == "unsure": unsure_c += 1
print({k: s[k] for k in ("strict_recall", "deviation_caught", "deviation_gold", "strict_precision", "flags", "no_gold")})
print("false_clears", fc, "false_alarms_on_complies", fa, "unsure_on_complies", unsure_c, "unsure_on_dev", unsure_d)
print({k: f"{v[0]}/{v[1]}" for k, v in sorted(sl.items())})
