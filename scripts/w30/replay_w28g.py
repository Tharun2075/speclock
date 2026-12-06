"""python replay_w28g.py WT DEVDIR DUMP OUTDUMP: w28g number step only (model step stubbed, no cost) on a saved dump."""
import json, sys
from pathlib import Path
wt, dev, dump, out = (Path(a).resolve() for a in sys.argv[1:5])
sys.path.insert(0, str(wt / "src"))
from speclock import adjudicate, citations
from speclock.schemas import Finding, Requirement
adjudicate.model_verdict = lambda *a, **k: None
out.mkdir(exist_ok=True); chg = []
for f in sorted(dump.glob("*.json")):
    fnd = [Finding.model_validate(x) for x in json.loads(f.read_text())]
    sp, sb = fnd[0].sources[0].doc, None
    docs = sorted({s.doc for x in fnd for s in x.sources})
    idx = {}
    for d in docs:
        p = dev / "docs" / f"{d}.pdf"
        if p.exists(): idx = citations.merge(idx, citations.index_pdf(p, d))
    reqs = [Requirement(id=x.requirement_id, section="0", paragraph="0", text=x.sources[0].quote or "x", sources=[x.sources[0]]) for x in fnd]
    new = adjudicate.apply(reqs, fnd, "", idx, idx, usage=None, audit=[], model=None)
    for a, b in zip(fnd, new):
        if a.status != b.status: chg.append((a.requirement_id, a.status.value, b.status.value))
    (out / f.name).write_text(json.dumps([x.model_dump(mode="json") for x in new]))
print(chg, len(chg))
