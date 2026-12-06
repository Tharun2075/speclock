#!/usr/bin/env python3
"""Independent audit of W28 gold. Sonnet reads RENDERED PAGE IMAGES only (never gold status or quotes) and judges each
submittal line itself; we then compare its status with gold. Disagreements are generator-bug candidates, never edited
into gold.
  audit_w28.py prep <set root> <work dir>      render pages (PNG 110 dpi) + one brief per submittal
  audit_w28.py compare <set root> <work dir>   read answers/*.json, print disagreement rate (counts only)
"""
import json, sys
from pathlib import Path
import pypdfium2 as pdfium

BRIEF = """You are an independent compliance auditor. Nobody can answer questions; decide and finish.
Files (page images, one PNG per page, some are scanned/rotated/shadowed photos; read them with the Read tool):
SPEC pages: {spec}
SUBMITTAL pages: {sub}
The spec may contain: general notes, a precedence clause, selections between options, tables with footnotes, cross-references
to other paragraphs, and Addendum pages that supersede earlier text (the later addendum wins). Apply the spec's own rules.
For EACH submittal line item below, decide whether the submitted value complies with the governing spec requirement.
Equality at a limit complies. Convert units when needed. Items:
{items}
Write ONLY a JSON file at {out} : a list of objects
{{"id": "<id>", "status": "complies"|"deviates"|"unsure", "spec_page": <int>, "submittal_page": <int>, "spec_quote": "<exact governing text>", "why": "<=20 words"}}
Stop after at most 30 tool calls. End your message with STATUS: DONE.
"""


def main():
    mode, root, work = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3])
    gold = json.loads((root / "gold" / "gold.json").read_text())["complete_gold"]
    subs = {}
    for r in gold:
        subs.setdefault((r["spec_doc"], r["submittal_doc"]), []).append(r)
    if mode == "prep":
        (work / "briefs").mkdir(parents=True, exist_ok=True); (work / "answers").mkdir(exist_ok=True)
        for (sd, sb), rows in subs.items():
            imgs = {}
            for d in (sd, sb):
                pdf = pdfium.PdfDocument(str(root / "docs" / f"{d}.pdf")); imgs[d] = []
                for i in range(len(pdf)):
                    f = work / "img" / f"{d}-p{i + 1}.png"; f.parent.mkdir(exist_ok=True)
                    if not f.exists():
                        pdf[i].render(scale=110 / 72.0, grayscale=True).to_pil().save(f)
                    imgs[d].append(str(f))
            items = "\n".join(f'- id {r["requirement_id"]}: submittal line "{r["submittal_quote"]}"' for r in rows)
            (work / "briefs" / f"{sb}.md").write_text(BRIEF.format(spec=" ".join(imgs[sd]), sub=" ".join(imgs[sb]), items=items,
                                                                    out=work / "answers" / f"{sb}.json"))
        print(len(subs), "briefs")
    else:
        tot = dis = unsure = missing = pgd = 0; by = {}
        for (sd, sb), rows in subs.items():
            f = work / "answers" / f"{sb}.json"
            ans = {}
            if f.exists():
                try:
                    ans = {a["id"]: a for a in json.loads(f.read_text())}
                except Exception:
                    ans = {}
            for r in rows:
                tot += 1; a = ans.get(r["requirement_id"])
                if not a:
                    missing += 1; continue
                if a["status"] == "unsure":
                    unsure += 1
                if a["status"] != r["status"]:
                    dis += 1; b = by.setdefault(r["trap"], [0, 0]); b[0] += 1
                    print("DIS", r["requirement_id"], r["trap"], "gold", r["status"], "audit", a["status"], "|", str(a.get("why"))[:80])
                if a.get("spec_page") != r["spec_page"]:
                    pgd += 1
        print(json.dumps({"rows": tot, "missing": missing, "unsure": unsure, "status_disagree": dis,
                          "rate": round(dis / max(1, tot - missing), 4), "spec_page_disagree": pgd, "by_trap": by}))


main()
