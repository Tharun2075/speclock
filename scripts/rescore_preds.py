import json, sys
from pathlib import Path
sys.path.insert(0, "scripts"); sys.path.insert(0, "src")
import run_benchmark as rb
from speclock.schemas import Finding
from collections import Counter
base = rb.ROOT / "data" / "benchmark" / "seeded" / "submittals"
for tag in sys.argv[1:]:
    tot = Counter(); mc = Counter()
    for sd in sorted(base.iterdir()):
        g = json.loads((sd / "gold.json").read_text())
        p = Path(f"logs-w3a/{tag}/{sd.name}.json")
        fnd = [Finding.model_validate(x) for x in json.loads(p.read_text())]
        r = rb.score_compliance(fnd, g["labels"])
        for k in ("gold", "right", "wrong_but_confident", "unsure", "deviation_gold", "deviation_caught"): tot[k] += r[k]
        for m in r["misses"]: mc[(m["want"], m["got"])] += 1
    print(tag, "acc", round(tot["right"]/tot["gold"], 4), "devrec", round(tot["deviation_caught"]/tot["deviation_gold"], 4), "wbc", tot["wrong_but_confident"], "unsure", tot["unsure"], dict(mc))
