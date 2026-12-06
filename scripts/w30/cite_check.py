"""python cite_check.py WT DEVDIR DUMP: rows whose every citation verifies on its page (citations.verify)."""
import json, sys
from pathlib import Path
wt, dev, dump = (Path(a).resolve() for a in sys.argv[1:4])
sys.path.insert(0, str(wt / "src"))
from speclock import citations
kept = tot = 0
for f in sorted(dump.glob("*.json")):
    rows = json.loads(f.read_text()); idx = {}
    for d in {s["doc"] for x in rows for s in x["sources"]}:
        p = dev / "docs" / f"{d}.pdf"
        if p.exists(): idx = citations.merge(idx, citations.index_pdf(p, d))
    r = citations.verify(rows, idx)
    tot += len(rows); kept += len(r.kept)
print("rows with all citations verified:", kept, "/", tot)
