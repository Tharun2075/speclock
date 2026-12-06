"""W37A: replay the precedence resolver over a dump folder (no model call) and write a new dump folder.
  python scripts/w37/replay_precedence.py --docs DOCS_DIR --dump IN --out OUT"""
import argparse, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from speclock import precedence
from speclock.parsers.pdf import read_pdf
from speclock.schemas import Finding

ap = argparse.ArgumentParser(); ap.add_argument("--docs", type=Path, required=True)
ap.add_argument("--dump", type=Path, required=True); ap.add_argument("--out", type=Path, required=True)
a = ap.parse_args(); a.out.mkdir(parents=True, exist_ok=True)
tot = 0
for f in sorted(a.dump.glob("*.json")):
    rows = json.loads(f.read_text())
    sub = f.stem.split("compliance-")[-1]
    spec = a.docs / (sub.replace("-submittal", "-spec") + ".pdf")
    fs = [Finding(**r) for r in rows]
    new, log = precedence.apply(fs, precedence.page_text(read_pdf(str(spec))), scan=precedence.scan_on())
    tot += len(log)
    (a.out / f.name).write_text(json.dumps([x.model_dump(mode="json") for x in new]))
print("folds", tot)
