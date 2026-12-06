"""W39B: run public CLI `check` (release defaults) on real unseen public PDF pairs.
usage: run_pairs.py PAIRS_DIR OUTDIR"""
import contextlib, io, json, sys, time
from pathlib import Path
root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root / "src"))
from speclock import cli, llm
PAIRS = {
 "p1-rtu-mo": ("mo-237416.13-spec", "carrier-48qe-24p"),
 "p2-rtu-tarrant": ("tt-237416.11-spec", "carrier-48hc-24p"),
 "p3-switch-mo": ("mo-262816-spec", "eaton-dh361udk"),
 "p4-vav-mo": ("mo-233600-spec", "titus-desv"),
 "p5-doorhw-mo": ("mo-087100-spec", "schlage-nd-106486"),
}
d = Path(sys.argv[1]); out = Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
for name, (s, u) in PAIRS.items():
    f = out / f"{name}.json"
    if f.exists(): continue
    llm.RUN_LOG.clear(); buf = io.StringIO(); err = io.StringIO(); t = time.time()
    try:
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(err):
            rc = cli.main(["check", str(d / f"{s}.pdf"), str(d / f"{u}.pdf")])
        txt = buf.getvalue(); i = txt.find("["); fnd = json.loads(txt[i:]) if i >= 0 else []; exc = None
    except BaseException as e:
        rc, fnd, exc = -1, [], repr(e)[:300]
    tot = llm.run_totals()
    f.write_text(json.dumps({"pair": name, "spec": s, "sub": u, "rc": rc, "exc": exc, "wall_s": round(time.time()-t, 1),
        "usd": round(tot["usd"], 4), "calls": tot["calls"], "stderr_tail": err.getvalue()[-300:], "findings": fnd}))
    print(name, rc, exc, round(time.time()-t), round(tot["usd"], 3), len(fnd), flush=True)
