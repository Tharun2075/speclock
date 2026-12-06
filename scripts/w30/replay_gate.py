"""Offline replay of the comply gate on a saved dump (zero cost): python replay_gate.py WT DEVDIR DUMP OUTDUMP"""
import json, sys
from pathlib import Path
wt, dev, dump, out = (Path(a).resolve() for a in sys.argv[1:5])
sys.path.insert(0, str(wt / "src"))
from speclock import comply_gate, citations
from speclock.schemas import Finding
out.mkdir(parents=True, exist_ok=True)
chg = []
for f in sorted(dump.glob("heldout-compliance-*.json")):
    sb = f.stem.replace("heldout-compliance-", ""); sp = sb.replace("-submittal", "-spec")
    fnd = [Finding.model_validate(x) for x in json.loads(f.read_text())]
    sub_idx = citations.index_pdf(dev / "docs" / f"{sb}.pdf", sb)
    spec_idx = citations.index_pdf(dev / "docs" / f"{sp}.pdf", sp)
    idx = citations.merge(spec_idx, sub_idx)
    new = comply_gate.apply([], fnd, sb, idx, spec_idx)
    for a, b in zip(fnd, new):
        if a.status != b.status: chg.append((a.requirement_id, a.status.value, b.status.value, b.reason[:110]))
    out.joinpath(f.name).write_text(json.dumps([x.model_dump(mode="json") for x in new]))
for c in chg: print(c)
print(len(chg), "changed")
