"""W30G: run the public CLI `check` on the baseline packages; log machine wall-clock and API cost per package.
usage: w30g_machine_runs.py OUTDIR  (reads artifacts/value/baseline/selection.json)"""
import contextlib, io, json, sys, time
from pathlib import Path
root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "src"))
from speclock import cli, llm
B = Path("/Users/thar/.workflow/scratch/contests/kaya-ai-grand-challenge-edition-2/build")
DOCS = {"r12": B / "w29b/data/r12/docs", "d12": B / "w28a/data/dev/docs"}
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
sel = json.loads((root / "artifacts/value/baseline/selection.json").read_text())
for pkg in sel["text"] + sel["scan"]:
    f = out / f"{pkg}.json"
    if f.exists(): continue
    d = DOCS[pkg[:3]]
    spec, sub = str(d / f"{pkg}-spec.pdf"), str(d / f"{pkg}-submittal.pdf")
    llm.RUN_LOG.clear(); buf = io.StringIO(); t = time.time()
    with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(io.StringIO()):
        rc = cli.main(["check", spec, sub])
    sec = time.time() - t; tot = llm.run_totals()
    txt = buf.getvalue(); i = txt.find("["); 
    f.write_text(json.dumps({"pkg": pkg, "rc": rc, "wall_s": round(sec, 1), "usd": round(tot["usd"], 4),
                             "calls": tot["calls"], "findings": json.loads(txt[i:])}))
    print(pkg, rc, round(sec), round(tot["usd"], 3), flush=True)
