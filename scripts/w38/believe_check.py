"""W38A believe-check: list every row the precedence resolver folds and align it to gold (no model call).
  python scripts/w38/believe_check.py --gold G.json --docs DIR --dump DIR --label NAME [--json OUT]
A folded row aligned (or best-linked) to a gold deviates row would be a hidden real deviation."""
import argparse, collections, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
import score_protocol as sp  # noqa: E402
from speclock import precedence  # noqa: E402
from speclock.parsers.pdf import read_pdf  # noqa: E402
from speclock.schemas import Finding  # noqa: E402

ap = argparse.ArgumentParser(); ap.add_argument("--gold", type=Path, required=True); ap.add_argument("--docs", type=Path, required=True)
ap.add_argument("--dump", type=Path, required=True); ap.add_argument("--label", default="set"); ap.add_argument("--json", type=Path); ap.add_argument("--strip-clause", action="store_true", help="delete the word governs from spec text: a spec with no precedence clause")
a = ap.parse_args()
gold = json.loads(a.gold.read_text()); grows = gold.get("complete_gold") or gold["submittal_pairs"]
preds = sp._load_dump(gold, a.dump)
res = []; noclause = 0
for (sd, sb), pred in sorted(preds.items()):
    gr = [g for g in grows if (g["spec_doc"], g["submittal_doc"]) == (sd, sb)]
    fs = [Finding(**r) for r in pred]
    spec = precedence.page_text(read_pdf(str(a.docs / f"{sd}.pdf")))
    if a.strip_clause:
        spec = spec.replace("governs", "applies")
    if precedence.clause(spec) is None:
        noclause += 1
    new, _ = precedence.apply(fs, spec)
    keep = {id(x) for x in new}
    folded = [i for i, f in enumerate(fs) if id(f) not in keep and f.status.value == "deviates"]  # kept governing rows are copies (merged sources), not folds
    cand = sorted(((s, gi, pi) for gi, g in enumerate(gr) for pi, p in enumerate(pred) if (s := sp._links(g, p)) > 0), reverse=True)
    match, used = {}, {}
    for _, gi, pi in cand:
        if gi not in match and pi not in used:
            match[gi], used[pi] = pi, gi
    for pi in folded:
        p = pred[pi]
        links = sorted(((sp._links(g, p), gi) for gi, g in enumerate(gr) if sp._links(g, p) > 0), reverse=True)
        gi = used.get(pi, links[0][1] if links else None)
        g = gr[gi] if gi is not None else None
        res.append(dict(pair=sb, pi=pi, req=str(sp.rb._src(p, "requirement_id", "")), aligned=pi in used,
                        gold_status=g["status"] if g else "NO_GOLD", trap=(g.get("trap") or "none") if g else "-",
                        any_deviates_link=any(gr[x]["status"] == "deviates" for _, x in links),
                        quote=sp._quotes(p)[0][:80] if sp._quotes(p) else ""))
c = collections.Counter((r["gold_status"], r["aligned"]) for r in res)
print(f"{a.label}: pairs={len(preds)} specs_without_clause={noclause} folded_rows={len(res)}")
print("  by (gold_status, aligned_one_to_one):", dict(c))
bad = [r for r in res if r["gold_status"] == "deviates" or r["any_deviates_link"]]
print(f"  folded rows linked to a gold deviates row: {len(bad)}")
for r in bad: print("   ", r)
if a.json: a.json.write_text(json.dumps(res, indent=1))
