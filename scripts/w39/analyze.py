"""W39B: metrics + independent exact-quote check (pdftotext per page) + seeded sample. usage: analyze.py REALPDF_DIR"""
import json, random, re, subprocess, sys, collections
from pathlib import Path
R = Path(sys.argv[1]); T = str.maketrans({"‘":"'","’":"'","“":'"',"”":'"',"–":"-","—":"-"," ":" ","­":""})
def norm(s): return re.sub(r"\s+", "", re.sub(r"-\s*\n\s*", "-", s.translate(T))).lower()
cache = {}
def pages(doc):
    if doc not in cache:
        t = subprocess.run(["pdftotext", "-layout", str(R/"pairs"/f"{doc}.pdf"), "-"], capture_output=True, text=True).stdout
        cache[doc] = [norm(p) for p in t.split("\f")]
    return cache[doc]
rows, summ = [], []
for f in sorted((R/"out").glob("*.json")):
    d = json.loads(f.read_text()); c = collections.Counter(x["status"] for x in d["findings"]); ok = bad = 0
    for x in d["findings"]:
        for s in x["sources"]:
            p = pages(s["doc"]); pg = s["page"]
            hit = 1 <= pg <= len(p) and norm(s["quote"]) in p[pg-1]
            ok += hit; bad += (not hit)
        rows.append({**x, "pair": d["pair"]})
    summ.append({"pair": d["pair"], "rc": d["rc"], "wall_s": d["wall_s"], "usd": d["usd"], "n": len(d["findings"]), "status": dict(c), "quotes_ok": ok, "quotes_bad": bad})
print(json.dumps(summ, indent=1))
(R/"summary.json").write_text(json.dumps(summ))
rnd = random.Random(39)
flags = [r for r in rows if r["status"] in ("deviates","missing")]  # flag = deviates or missing (not-addressed)
comp = [r for r in rows if r["status"]=="complies"]
print("statuses overall", collections.Counter(r["status"] for r in rows))
dev=[r for r in flags if r["status"]=="deviates"]; oth=[r for r in flags if r["status"]!="deviates"]
sf = dev + rnd.sample(oth, 25-len(dev)); sc = rnd.sample(comp, 15)  # stratified: all 7 deviates + 18 random missing
json.dump({"flags": sf, "complies": sc}, open(R/"sample.json", "w"))
print(len(flags), len(comp), len(sf), len(sc))
