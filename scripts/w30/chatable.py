"""Classify every deviation miss and false clear by primary cause -> artifacts/forensics/ChaTable.md.
Heuristic, rule-based on row-level fields (no model call). Usage: chatable.py OUT.md"""
import collections, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import score_protocol as sp

B = Path("/Users/thar/.workflow/scratch/contests/kaya-ai-grand-challenge-edition-2/build")
SETS = {"r12": (B / "w29b/data/r12/gold/gold.json", B / "w29b/run-main/dump"),
        "d12": (B / "w28a/data/dev/gold/gold.json", B / "w29a-full/dump")}
CAUSES = ["extraction", "applicability", "retrieval", "comparison", "OCR", "citation", "adjudication"]
APPLIC = {"unselected_option", "addendum", "general_note", "spec_footnote"}


def cause(g, st):
    """st = aligned finding status or None (no finding aligned to the gold row)."""
    trap = g.get("trap") or "none"
    if g.get("scanned"):
        return "OCR"  # submittal page is an image; any miss or false clear there is read-side first
    if st is None:
        return "extraction" if trap in ("none", "table_vs_text") else "retrieval"
    if st == "unsure":
        return "adjudication"  # model or guard escalated to a person instead of deciding
    if st == "complies":
        if trap in APPLIC or trap == "cross_reference":
            return "applicability" if trap in APPLIC else "retrieval"
        return "comparison"
    if st == "missing":
        return "retrieval"  # looked for the item and did not find it
    return "citation" if st == "deviates" else "comparison"


out = ["# ChaTable: primary cause of every miss and false clear (W30A, 2026-12-05)", "",
       "Rule-based, from row-level scorer alignment (sp-1); no model call. Cause is the first stage that can explain the row:",
       "scanned page -> OCR; no aligned finding -> extraction (plain/table rows) or retrieval (trap rows); `unsure` -> adjudication;",
       "`complies` on addendum/general note/footnote/unselected option -> applicability, on cross reference -> retrieval, else comparison;",
       "`missing` -> retrieval; a `deviates` on the wrong spec paragraph -> citation. Heuristic, not a hand audit; error bar of the labels is unmeasured.", ""]
for name, (gp, dp) in SETS.items():
    gold = json.loads(gp.read_text()); preds = sp._load_dump(gold, dp)
    pairs = {}
    for g in gold["complete_gold"]: pairs.setdefault((g["spec_doc"], g["submittal_doc"]), []).append(g)
    miss = collections.Counter(); clear = collections.Counter(); bytrap = collections.defaultdict(collections.Counter)
    for key, gr in pairs.items():
        pred = preds.get(key, [])
        cand = sorted(((x, gi, pi) for gi, g in enumerate(gr) for pi, p in enumerate(pred) if (x := sp._links(g, p)) > 0), reverse=True)
        m, used = {}, set()
        for _, gi, pi in cand:
            if gi not in m and pi not in used: m[gi] = pi; used.add(pi)
        for gi, g in enumerate(gr):
            st = sp._st(pred[m[gi]]) if gi in m else None
            if g["status"] == "deviates" and st != "deviates":
                c = cause(g, st); miss[c] += 1; bytrap[g.get("trap") or "none"][c] += 1
            elif g["status"] not in ("complies", "deviates") and st == "complies":
                clear[cause(g, st)] += 1  # `complies` on a gold n/a or missing row; `complies` on a deviates row is a miss above
    dm = sum(miss.values())
    out += [f"## {name}: {dm} deviation misses ({gold['set']}, {sum(len(v) for v in pairs.values())} gold rows)", "",
            "| Cause | Deviation misses | False clears on other non-complying rows |", "|---|---|---|"]
    out += [f"| {c} | {miss[c]} | {clear[c]} |" for c in CAUSES] + ["", "By trap kind (deviation misses):", ""]
    out += [f"- {t}: " + ", ".join(f"{c} {n}" for c, n in cs.most_common()) for t, cs in sorted(bytrap.items())] + [""]
Path(sys.argv[1]).write_text("\n".join(out) + "\n")
print("\n".join(out))
