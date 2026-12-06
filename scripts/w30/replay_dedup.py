"""W30A: replay cached per-pair outputs through speclock.dedup (no model call), write a new dump, report counts."""
import argparse, json, sys
from pathlib import Path

from speclock.dedup import dedup_findings
from speclock.schemas import Finding

ap = argparse.ArgumentParser()
ap.add_argument("--src", type=Path, required=True)
ap.add_argument("--out", type=Path, required=True)
ap.add_argument("--conflicts", action="store_true")
a = ap.parse_args()
a.out.mkdir(parents=True, exist_ok=True)
log = []
for p in sorted(a.src.glob("*.json")):
    rows = json.loads(p.read_text())
    fs = [Finding.model_validate(r) for r in rows]
    kept, m = dedup_findings(fs, conflicts=a.conflicts)
    (a.out / p.name).write_text(json.dumps([f.model_dump(mode="json") for f in kept]))
    log += [{"pair": p.name, **x} for x in m]
(a.out.parent / (a.out.name + "-merges.json")).write_text(json.dumps(log, indent=1))
print(len(log), "merges")
