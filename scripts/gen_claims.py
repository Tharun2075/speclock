#!/usr/bin/env python3
"""Generate claims/claims.json from the raw scorecards in evidence/.

Every number the README, SAFETY, JUDGE-START, START_HERE, judging/ and the deck
quote is read from this file (scripts/check_claims.py enforces the match).
Run: python scripts/gen_claims.py   (add --check to fail if the file is stale)
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EV = ROOT / "evidence"
OUT = ROOT / "claims" / "claims.json"


def load(name):
    return json.loads((EV / name).read_text())


def pct(k, n):
    return round(100 * k / n, 1)


def row(id, label, dataset, status, build, files, caught, gold, flags, true_flags, surfaced,
        false_clears, unsure, cites, caveats, extra=None):
    r = {
        "id": id, "label": label, "dataset": dataset, "status": status, "build": build,
        "evidence_files": files,
        "strict_recall": {"num": caught, "den": gold, "pct": pct(caught, gold)},
        "surfaced_recall": ({"num": surfaced, "den": gold, "pct": pct(surfaced, gold)} if surfaced is not None else None),
        "precision": ({"definition": "strict: true flags / all flags (duplicate and off-gold flags count as wrong)",
                       "num": true_flags, "den": flags, "pct": pct(true_flags, flags)} if flags else None),
        "false_clears": false_clears, "unsure": unsure,
        "citations": {"valid": cites[0], "checked": cites[1]},
        "caveats": caveats,
    }
    if extra:
        r.update(extra)
    return r


def score(name):
    """Parse an evidence/*-score-*.txt scorer printout into the numbers a row needs."""
    import re
    s = (EV / name).read_text()
    g = lambda pat: re.search(pat, s)
    m = g(r"strict recall [\d.]+ \((\d+)/(\d+)\)\s+surfaced recall [\d.]+ \((\d+)/(\d+)\)|strict recall [\d.]+ \((\d+)/(\d+)\)\s+surfaced recall ([\d.]+)")
    if "d12-on recall" in s:  # the development set printout is one line in a different format
        d = g(r"recall [\d.]+ (\d+)/(\d+) prec [\d.]+ flags (\d+) nogold \d+ usd ([\d.]+) cite .*?'checked': (\d+), 'valid': (\d+)")
        return dict(caught=int(d.group(1)), gold=int(d.group(2)), surfaced=None, flags=int(d.group(3)),
                    true=round(float(g(r"prec ([\d.]+)").group(1)) * int(d.group(3))), fc=None, unsure=None,
                    cites=(int(d.group(6)), int(d.group(5))), usd=float(d.group(4)), grp=98.0)
    caught, gold = int(m.group(1)), int(m.group(2))
    surfaced = round(float(g(r"surfaced recall ([\d.]+)").group(1)) * gold)
    fl = int(g(r"flags=(\d+)").group(1))
    true_flags = round(float(g(r"strict precision ([\d.]+)").group(1)) * fl)
    gr = g(r"gold-row precision ([\d.]+)")
    fc = int(g(r"false clears (\d+)").group(1))
    un = int(g(r"unsure (\d+)/\d+").group(1))
    ck = g(r"\((\d+)/(\d+)\)\s+cost usd ([\d.]+|None)")
    return dict(caught=caught, gold=gold, surfaced=surfaced, flags=fl, true=true_flags, fc=fc, unsure=un,
                cites=(int(ck.group(1)), int(ck.group(2))), usd=(None if ck.group(3) == "None" else float(ck.group(3))), grp=round(100 * float(gr.group(1)), 1))


def item_view(name):
    """Per-submittal-item precision beside the raw flag view (different definition, never replaces it)."""
    i = load(name)["item"]
    return {"definition": "one count per flagged submittal line: true items / flagged items; a line that the gold marks complies stays wrong",
            "num": i["true"], "den": i["items"], "pct": pct(i["true"], i["items"]), "flag_rows": i["flag_rows"],
            "evidence": "evidence/" + name}


def build():
    r12 = load("W29E-r12-result.json")
    s12 = r12["result"]["run-main"]["summary"]
    c12 = r12["result"]["extra"]["counts"]
    d12 = load("W29F-d12-dev.json")
    p9, rep9 = load("T9g-protocol-A.json")["summary"], load("T9g-report-A.json")
    a9 = rep9["slices"]["all"]
    cit9 = rep9["citations"]
    p7, c7 = load("T7g-protocol-baseline.json")["summary"], load("T7g-baseline.json")["summary"]
    p8, c8 = load("T8g-protocol-v1.json")["summary"], load("T8g-compliance-cloud.json")["summary"]
    r38 = load("W38A-r12-result.json")
    w31 = load("W33A-r12-result.json")
    rel, base = w31["release"], w31["baseline"]
    rs, bs = rel["summary"], base["summary"]
    h12t, h12s = load("W33A-h12-text.json"), load("W33A-h12-scan.json")
    REL = f"w33-release commit {w31['commit']}"
    prev = w31["previous_release"]
    PREV = f"w31-release commit {w31['previous_release_commit']}"

    def h(d, arm, id, label, dataset, status, build, files, caveats):
        x = d[arm]
        return row(id, label, dataset, status, build, files, x["strict_recall"][0], x["strict_recall"][1], x["flags"],
                   x["true_on_gold"], x["surfaced"][0], x["false_clears"], x["unsure"][0], tuple(x["citations"]), caveats,
                   {"gold_row_precision_pct": round(100 * x["gold_row_precision"], 1), "cost_usd": x["usd"],
                    **({"item_precision": item_view("W33A-item-h12.json")} if (d, arm) == (h12t, "release") else {})})
    W36 = "w36-release (w33-release defaults + SPECLOCK_SCAN_VISION=1; text path unchanged)"
    VIS = ("vision citations are checked against the model's own page transcription, so a quote can confirm itself; "
           "a 12-quote audit read on the page image found 12 of 12 on the page (n=12, evidence/W36A-vision-audit.md)")
    COST = "each scan package costs about +$1.2 per 10 pairs (about $0.22 per pair on, $0.10 off)"
    UNS = "unsure rows are still about 50% of all rows (non-deviation rows stay unsure)"

    def sv(id, label, dataset, status, build, f, caveats, report="W35A-REPORT.md"):
        x = score(f)
        return row(id, label, dataset, status, build, ["evidence/" + f, "evidence/" + report], x["caught"], x["gold"], x["flags"],
                   x["true"], x["surfaced"], x["fc"], x["unsure"], x["cites"], caveats,
                   {"gold_row_precision_pct": x["grp"], "cost_usd": x["usd"]})

    def g12row(id, label, dataset, status, build, f, caveats):
        x = score(f)
        return row(id, label, dataset, status, build, ["evidence/G12-results.json", "evidence/" + f], x["caught"], x["gold"], x["flags"],
                   x["true"], x["surfaced"], x["fc"], x["unsure"], x["cites"], caveats,
                   {"gold_row_precision_pct": x["grp"], "cost_usd": x["usd"]})
    W38R = "w38-release (w36-release + SPECLOCK_PRECISION=1 precedence resolver as a default)"
    PREC = ("the resolver only acts when the spec states which of the table or the paragraph governs (every synthetic spec does); "
            "a real spec without that clause is untouched and nothing folds (checked: evidence/W38A-REPORT-believe.md)")
    W40R = "w40-release (w38-release + SPECLOCK_SCAN_PRECISION=1 and SPECLOCK_CLEAR_GUARD=1 as defaults)"
    COST_RESCORE = "the w40 scores replay saved model outputs through the new rules (vision cache, no new model calls), so cost_usd 0.0 here means no new spend; scan vision costs about +$1.2 per 10 pairs (see the cost note)"
    SYN = "synthetic data; error bar about +/-10 points; one run, no tuning after the result; not a sealed holdout claim"
    rows = [
        g12row("g12t", "fresh holdout text, release defaults with the precedence resolver", "fresh holdout: 480 synthetic gold rows, 84 deviations, text PDFs, fresh pairs",
               "current release, fresh holdout, measured once after the resolver was tuned on tuning set 1 and tuning set 2 only (not sealed)", W38R, "W38A-score-g12-text.txt",
               [SYN, "fresh holdout was NOT tuned on: the resolver was tuned on tuning set 1 and tuning set 2 text and then run once on fresh holdout; strict precision 91.0% (78 flags, 71 true), recall unchanged at 84.5%; gold-row precision 97.3% (71/73)",
                PREC, "weak kind: general_note 6/10; zero false clears"]),
        g12row("g12t0", "fresh holdout text, release defaults before the precedence resolver (historical)", "fresh holdout: 480 synthetic gold rows, 84 deviations, text PDFs, fresh pairs",
               "historical, superseded by the resolver row; this is what SPECLOCK_PROFILE=baseline gives on text", "w33-release defaults, text path unchanged in w36", "G12-score-text.txt",
               ["superseded: strict precision 56.4% (126 flags, 55 duplicates or off-gold); the resolver row above removes 48 duplicate flags and loses no gold deviation", "weak kind: general_note 6/10; zero false clears"]),
        sv("g12sv", "fresh holdout scanned, release defaults with scan vision and scan precision (w40-release)", "fresh holdout: scanned submittal PDFs, 70 deviations, fresh pairs",
           "current release (scan vision, scan precision and clear guard on), fresh holdout, like-for-like re-score on the same dumps (not sealed)", W40R, "W40A-score-g12-scan-new.txt",
           [SYN, "strict precision 77.5% -> 90.2% like-for-like (W39D corrected scorer; the older 75.3% baseline came from a mis-indexed scorer), strict recall 78.6% unchanged, false clears 0, "
            "citations 435/435 valid (baseline 442/442: 7 duplicate sources merged)",
            "the scan fold is a rule written after reading fresh holdout scan errors, so 90.2% is a re-score of data it was developed beside, not a sealed claim",
            "strict recall 78.6% against 25.7% with vision off on the same pairs (historical row below)", UNS, COST_RESCORE, VIS], report="W39D-REPORT.md"),
        sv("g12svb", "fresh holdout scanned, scan vision, before scan precision (historical)", "fresh holdout: scanned submittal PDFs, 70 deviations, fresh pairs",
           "historical, what SPECLOCK_PROFILE=baseline gives with scan vision on", W36, "W40A-score-g12-scan-baseline.txt",
           [SYN, "superseded by the w40-release row above: strict precision 77.5% (corrected scorer), 71 flags", UNS, COST_RESCORE, VIS], report="W39D-REPORT.md"),
        sv("h12sv", "tuning set 2 scanned, release defaults with scan vision and scan precision (w40-release, tuned on)", "tuning set 2: scanned submittal PDFs, 70 deviations",
           "current release; tuning set 2 is where the scan fold and the clear guard were developed, so dev-grade, not held out", W40R, "W40A-score-h12-scan-new.txt",
           ["synthetic data; error bar about +/-10 points; TUNED ON tuning set 2", "strict precision 80% -> 89% (59/74 -> 59/66), strict recall 84.3% unchanged",
            "false clears 1: this dump was made before the clear guard existed, so it is not re-run with the guard (the guard would turn that clear into unsure)",
            UNS, COST_RESCORE, VIS], report="W39A-REPORT.md"),
        sv("h12svb", "tuning set 2 scanned, scan vision, before scan precision (historical)", "tuning set 2: scanned submittal PDFs, 70 deviations",
           "historical, same dump re-scored with the same scorer", W36, "W40A-score-h12-scan-baseline.txt",
           ["synthetic data; error bar about +/-10 points; strict precision 79.7% (59/74), superseded by the w40-release row above", "false clears 1", UNS, COST, VIS], report="W35A-REPORT.md"),
        sv("d12sv", "development set scanned, release defaults with scan vision (tuned on dev)", "development set: hard dev set, mostly scanned submittals, 168 deviations",
           "development data the vision method was tuned on, not a held-out claim", W36, "W35A-score-d12-scan-vision.txt",
           ["TUNED ON DEV: the vision method was tuned on development set, so 72.6% is a development number, not a held-out claim",
            "false clears and unsure were not measured on development set in this run", "surfaced recall was not reported per set on development set", COST, VIS]),
        row("r12", "tuning set 1, release defaults with the precedence resolver (w38-release)", "tuning set 1: 480 synthetic gold rows, 84 deviations, text PDFs",
            "current release, tuned on (resolver developed on tuning set 1 and tuning set 2 text), dev-grade (not sealed)", W38R,
            ["evidence/W38A-r12-result.json", "evidence/W38A-score-r12-text.txt"], r38["after"]["deviation_caught"], r38["after"]["deviation_gold"], r38["after"]["flags"],
            r38["after"]["true_on_gold"], r38["surfaced"], r38["false_clear"], r38["unsure"],
            (r38["citation"]["valid"], r38["citation"]["checked"]),
            ["synthetic data; error bar about +/-10 points", "TUNED ON: the resolver was built while looking at tuning set 1 and tuning set 2 text, so this is a development number; fresh holdout is the untuned one",
             "strict precision 89.0% (82 flags, 73 true), recall unchanged at 86.9% (73/84); the W33A release run had 106 flags, 28 duplicates; gold-row precision 93.6% (73/78)",
             "on the older w31a run the same resolver gives precision 95% (98 to 74 flags): a different base run, so recall and precision are quoted from the same W33A run here",
             PREC, "weak kinds: general_note 5/10"],
            {"gold_row_precision_pct": round(100 * r38["after"]["gold_row_precision"], 1), "cost_usd": r38["usd"], "rows": 480,
             "item_precision": item_view("W33A-item-r12.json")}),
        row("r12w33", "tuning set 1, w33-release before the precedence resolver (historical)", "tuning set 1: 480 synthetic gold rows, 84 deviations, text PDFs",
            "historical, superseded by the resolver row", REL,
            ["evidence/W33A-r12-result.json"], rs["deviation_caught"], rs["deviation_gold"], rs["flags"],
            rs["true_on_gold"], rel["counts"]["surfaced"], rel["counts"].get("false_clear", 0), rel["counts"]["unsure"],
            (rel["citation"]["valid"], rel["citation"]["checked"]),
            ["synthetic data; error bar about +/-10 points",
             "28 of 106 flags are duplicates of an already-caught deviation, so strict precision is 68.9% (w31-release run: 71.4%); gold-row precision is 93.6% (73/78, five flags on rows that comply: W-r12-11-16, 17-08, 17-14, 23-03, 23-08; w31-release run: 97.2%)",
             "weak kinds: general_note 5/10 (was 0/10, still below 10/10); precision 68.9% is NOT the 85% target",
             "against the previous w31-release run, addendum fell 9 to 7 and cross_reference 10 to 9 (more than 5 points): the missed rows came back unsure, surfaced recall held (9/9, 10/10), and the main baseline scored the same 7 and 9; the second pass only appends rows, so this is run-to-run model variance on one run each, and nothing was turned off",
             "zero false clears (main baseline had five on the same set)",
             "release defaults on: dedup, item grouping, units, ranges, complies gate, general-note second pass; notes, graph and adjudication off",
             "never pooled with set 9 or development set"],
            {"gold_row_precision_pct": round(100 * rs["gold_row_precision"], 1), "cost_usd": rel["usd"],
             "rows": rel["counts"]["rows"], "item_precision": item_view("W33A-item-r12.json")}),
        row("r12main", "tuning set 1, main baseline before release defaults (historical)", "tuning set 1: 480 synthetic gold rows, 84 deviations, text PDFs",
            "historical baseline, same set, same day model", "main commit ca0d8d3",
            ["evidence/W29E-r12-result.json"], s12["deviation_caught"], s12["deviation_gold"], s12["flags"],
            s12["true_on_gold"], c12["surfaced"], c12["wrong_confident"], c12["unsure"],
            (1047, 1047),
            ["superseded by the release row above; kept so the gain is visible on the same set",
             "25 of 85 flags are duplicates, strict precision 70.6%; gold-row precision 100% (60/60)",
             "five false clears: confident 'complies' on a gold deviation (W-r12-04-01, 05-12, 13-10, 15-16, 18-04)"],
            {"gold_row_precision_pct": round(100 * s12["gold_row_precision"], 1), "cost_usd": 3.487,
             "rows": c12["rows"]}),
        sv("h12t", "tuning set 2 text, release defaults with the precedence resolver", "tuning set 2: 480 synthetic gold rows, 84 deviations, text PDFs",
           "current release, tuned on (resolver developed on tuning set 1 and tuning set 2 text), dev-grade (not sealed)", W38R, "W38A-score-h12-text.txt",
           ["synthetic data; error bar about +/-10 points", "TUNED ON: the resolver was built while looking at tuning set 1 and tuning set 2 text, so this is a development number; fresh holdout is the untuned one",
            "strict precision 91.7% (84 flags, 77 true), recall unchanged at 91.7% (77/84); the W33A release run had 124 flags, 45 duplicates; gold-row precision 97.5%",
            "on the older w31a run the same resolver gives precision 93%: a different base run, so recall and precision are quoted from the same W33A run here",
            PREC, "weak kinds: general_note 6/10; false clears 1"], "W38A-REPORT-believe.md"),
        h(h12t, "release", "h12t0", "tuning set 2 text, w33-release before the precedence resolver (historical)", "tuning set 2: 480 synthetic gold rows, 84 deviations, text PDFs",
          "historical, superseded by the resolver row", REL, ["evidence/W33A-h12-text.json"],
          ["superseded: strict precision 62.1% because 45 of 124 flags duplicate an already-caught deviation", "false clears 1 (main baseline 6)"]),
        row("r12w31", "tuning set 1, w31-release defaults (previous release, historical)", "tuning set 1: 480 synthetic gold rows, 84 deviations, text PDFs",
            "historical previous release, same set", PREV, ["evidence/W33A-r12-result.json"],
            prev["summary"]["deviation_caught"], prev["summary"]["deviation_gold"], prev["summary"]["flags"], prev["summary"]["true_on_gold"],
            prev["counts"]["surfaced"], prev["counts"].get("false_clear", 0), prev["counts"]["unsure"],
            (prev["citation"]["valid"], prev["citation"]["checked"]),
            ["superseded by the w33-release row; general_note 0/10 and no second pass"],
            {"gold_row_precision_pct": round(100 * prev["summary"]["gold_row_precision"], 1), "cost_usd": prev["usd"], "rows": prev["counts"]["rows"]}),
        h(h12t, "previous_release", "h12tw31", "tuning set 2 text, w31-release defaults (previous release, historical)", "tuning set 2: 480 synthetic gold rows, 84 deviations, text PDFs",
          "historical previous release, same set", PREV, ["evidence/W33A-h12-text.json"], ["superseded by the w33-release row; general_note 0/10"]),
        h(h12s, "previous_release", "h12sw31", "tuning set 2 scanned, w31-release defaults (previous release, historical)", "tuning set 2: scanned submittal PDFs, 70 deviations",
          "historical previous release, same set", PREV, ["evidence/W33A-h12-scan.json"], ["superseded by the w33-release row"]),
        h(h12t, "baseline", "h12tmain", "tuning set 2 text, main baseline (historical)", "tuning set 2: 480 synthetic gold rows, 84 deviations, text PDFs",
          "historical baseline, same set", "main commit 051b6f5", ["evidence/W33A-h12-text.json"],
          ["superseded by the release row; kept for the same-set comparison", "six false clears"]),
        h(h12s, "release", "h12s", "tuning set 2 scanned, w33-release, scan vision off (historical)", "tuning set 2: scanned submittal PDFs, 70 deviations",
          "historical, superseded by the scan-vision row; this is what SPECLOCK_PROFILE=baseline gives on scans", REL, ["evidence/W33A-h12-scan.json"],
          h12s["release_caveats"] + ["scan vision off: strict recall 18.6% on scans; see the scan-vision row for the release default"]),
        h(h12s, "baseline", "h12smain", "tuning set 2 scanned, main baseline (historical)", "tuning set 2: scanned submittal PDFs, 70 deviations",
          "historical baseline, same set", "main commit 051b6f5", ["evidence/W33A-h12-scan.json"],
          ["superseded by the release row; kept for the same-set comparison"]),
        g12row("g12s0", "fresh holdout scanned, w33-release, scan vision off (historical)", "fresh holdout: scanned submittal PDFs, 70 deviations, fresh pairs",
               "historical, vision off, same pairs as the scan-vision row", "w33-release defaults, no vision", "G12-score-scan.txt",
               [SYN, "scan vision off: what SPECLOCK_PROFILE=baseline gives on scans; superseded by the scan-vision row"]),
        row("d12", "development set, main ca0d8d3 (not re-run on release)", "development set: hard dev set, mostly scanned submittals, 168 deviations",
            "development data, main build, not re-run on the release", f"main commit {r12['commit'][:7]}",
            ["evidence/W29F-d12-dev.json"], 29, 168, 35, 29, 120, None, None, (581, 581),
            ["development data used while tuning, not a held-out claim",
             "false clears and unsure rows were not measured on development set",
             "scanned slice: 7/140 deviations caught, 97/140 surfaced",
             "35 flags: 2 off-gold, 4 duplicates; gold-row precision 93.5%"],
            {"gold_row_precision_pct": 93.5}),
        row("set9", "Set 9, historical sealed result (older build, not current main)", "set 9: 600 gold rows, 180 deviations, 31% of submittal pages scanned",
            "historical sealed result, run once", "candidate A (no OCR), tag speclock-frozen-v5, older than main",
            ["evidence/T9g-protocol-A.json", "evidence/T9g-report-A.json", "evidence/T9g-compliance-cloud.json"],
            p9["deviation_caught"], p9["deviation_gold"], p9["flags"], p9["true_on_gold"], 117,
            a9["wbc_complies"], a9["unsure_rows"], (cit9["sources_checked"] - cit9["failures"], cit9["sources_checked"]),
            ["older build without OCR: the 0 found on scanned pages is a no-OCR result; OCR was added later and not re-scored on set 9",
             "wrong-but-confident 28 counts confident 'complies' on rows that do not comply; the all-status count is 185 and is a different measure",
             "did not meet the 80% recall / 85% precision target",
             "synthetic data; not field validation; never pooled with tuning set 1 or development set"],
            {"gold_row_precision_pct": round(100 * p9["gold_row_precision"], 1), "wrong_but_confident_all_status": 185}),
        row("set7", "Set 7, v1 (burned selection set)", "set 7: 70 gold deviations", "historical, burned after its run", "v1",
            ["evidence/T7g-protocol-baseline.json", "evidence/T7g-baseline.json"],
            p7["deviation_caught"], p7["deviation_gold"], p7["flags"], p7["true_on_gold"], c7["deviation_surfaced"],
            None, c7["unsure"], (c7["citation_validity"]["sources_valid"], c7["citation_validity"]["sources_checked"]),
            ["burned: used to select candidates", "wrong-but-confident (all-status) 27"]),
        row("set8", "Set 8, v1 (burned confirmation set, easier)", "set 8: 168 gold deviations, one requirement per paragraph",
            "historical, burned after its run", "v1",
            ["evidence/T8g-protocol-v1.json", "evidence/T8g-compliance-cloud.json"],
            p8["deviation_caught"], p8["deviation_gold"], p8["flags"], p8["true_on_gold"], c8["deviation_surfaced"],
            c8["wrong_but_confident"], c8["unsure"], (c8["citation_validity"]["sources_valid"], c8["citation_validity"]["sources_checked"]),
            ["easier set: 100% precision is not a headline"]),
    ]
    return {"generated_by": "scripts/gen_claims.py", "rule": "strict recall counts unsure as a miss; surfaced recall = deviates or unsure; "
            "synthetic data, error bar about +/-10 points; no time-saved or engineer-confirmed claims",
            "current_main": "r12", "rows": rows,
            "human_review_time": {"line": 'Human review time: not measured by us; published industry figures for professional reviewers (design-team reviewers, MEP engineers); vendor-written, not peer-reviewed (several vendors who sell AI review, not our measurement): BuildSync (2026-03-24) puts a complex equipment submittal (AHU, chiller, switchgear, RTU; 60+ characteristics) at 4-8+ hours and a simple one at 30 min-1.5 hours (https://buildsync.ai/resources/how-long-should-construction-submittals-take-to-review); the US DOE ASHRAE 90.1 submittal review manual V05 gives 1-2 hours (tier 1) up to 21+ hours (tier 5), but that is energy-code review, a loose fit; Buildcheck (2026-09-29) says specs allow 2-3 weeks for review and even a simple office renovation has 50-100 submittals. Unverified: Build-Review (2026-01-15) reports 30-40% first-pass rejection and 70+ page packages (site blocked our fetch). Not published: review hours for an RTU or switchgear alone, a human miss rate, novice versus expert time. A non-expert would be expected to take longer; this is our reasoning, not a published or measured figure. In our own practice run, one experienced reader spent about 10 minutes on a single spec line without reaching a verdict (n=1, not a benchmark).'},
            "real_document_trial": {
                "what": "5 real public spec + datasheet pairs the build had never seen; text layers only; no gold key; scans not covered",
                "pairs": 5, "crashes": 0, "findings": 512, "unsure": 150, "unsure_pct": pct(150, 512),
                "status_counts": {"missing": 319, "unsure": 150, "complies": 36, "deviates": 7},
                "citations": {"valid": 745, "checked": 747, "pct": pct(745, 747), "method": "independent exact-quote check with pdftotext on the cited page"},
                "read_audit": {"flags_true": 24, "flags_read": 25, "complies_true": 15, "complies_read": 15, "deviates_total": 7,
                               "reader": "one agent reader, owner column blank, small sample"},
                "cost_usd": 4.79, "wall_s": 460,
                "caveats": ["no gold key, so recall is not measured on real documents", "specs and sheets were trimmed to the relevant pages, so some missing rows come from trimmed content",
                            "scans are not covered in this trial", "human review time is not measured by us (published industry figures are in human_review_time)"],
                "evidence": ["evidence/W40A-realpdf-trial.md", "evidence/W40A-realpdf-summary.json", "evidence/W40A-realpdf-review-sheet.md"],
                "sources": "links only, B/realpdf/SOURCES.md (full repo only); the PDFs are never copied"},
            "clear_guard": {
                "what": "a Pa value against an in. w.g. limit was never compared; both tuning set 2 false clears had this one cause; the guard turns that clear into unsure",
                "flag": "SPECLOCK_CLEAR_GUARD=1 (release default)",
                "observed_gold_false_clears": {"g12_text": "0 observed in 342", "r12_text": "0 observed in 337", "g12_scan": "0 observed in 21"},
                "fired_on_g12_rows": 0,
                "caveat": "0 observed in n is not zero; the guard fired on 0 fresh holdout rows, so no held-out benefit is shown",
                "evidence": ["evidence/W40A-clear-guard.md"]}}


BEGIN, END = "<!-- CLAIMS-TABLE:BEGIN (generated by scripts/gen_claims.py --sync; edit claims/claims.json inputs, not this block) -->", "<!-- CLAIMS-TABLE:END -->"
DOCS = ["README.md", "START_HERE.md", "JUDGE-START.md", "SAFETY.md", "judging/metrics.md"]
SHORT_DOCS = {"START_HERE.md", "JUDGE-START.md"}  # six current rows first; older rows behind one link line
CURRENT_IDS = ["g12t", "g12sv", "h12sv", "d12sv", "r12", "h12t"]


def table_md(claims=None, short=False):
    claims = claims or build()
    if short:
        by = {r["id"]: r for r in claims["rows"]}
        claims = dict(claims, rows=[by[i] for i in CURRENT_IDS])
    L = ["| Row | Status | Build | Strict recall (unsure = miss) | Surfaced recall | Strict precision | False clears | Unsure | Citations valid |",
         "|---|---|---|---|---|---|---|---|---|"]
    for r in claims["rows"]:
        sr, su, pr = r["strict_recall"], r["surfaced_recall"], r["precision"]
        L.append("| {} | {} | {} | {}/{} = {}% | {} | {} | {} | {} | {}/{} |".format(
            r["label"], r["status"], r["build"], sr["num"], sr["den"], sr["pct"],
            f"{su['num']}/{su['den']} = {su['pct']}%" if su else "not measured",
            f"{pr['num']}/{pr['den']} = {pr['pct']}%" if pr else "n/a",
            r["false_clears"] if r["false_clears"] is not None else "not measured",
            r["unsure"] if r["unsure"] is not None else "not measured",
            r["citations"]["valid"], r["citations"]["checked"]))
    L.append("")
    L.append("Per-item view (one count per flagged submittal line, replay of the same dumps; a different definition, not a fix; "
             "the strict flag view above is the scored one): " + "; ".join(
                 "{} {}/{} = {}%".format(r["label"], r["item_precision"]["num"], r["item_precision"]["den"], r["item_precision"]["pct"])
                 for r in claims["rows"] if r.get("item_precision")))
    if short:
        L.append("")
        L.append("Older, historical, burned and sealed rows (set 9, sets 7 and 8, pre-resolver and pre-scan-precision runs): "
                 "[README.md, Current evidence](README.md#current-evidence).")
    return "\n".join(L)


def block(short=False):
    return f"{BEGIN}\n{table_md(short=short)}\n{END}"


def sync():
    import re
    for rel in DOCS:
        p = ROOT / rel
        if not p.exists():
            continue
        t = p.read_text()
        if BEGIN[:20] in t:
            t = re.sub(re.escape(BEGIN[:20]) + r".*?" + re.escape(END), lambda m, sh=(rel in SHORT_DOCS): block(sh), t, flags=re.S)
            p.write_text(t)
            print("synced", rel)


def main():
    if "--sync" in sys.argv:
        sync()
        return
    text = json.dumps(build(), indent=2) + "\n"
    if "--check" in sys.argv:
        sys.exit(0 if OUT.exists() and OUT.read_text() == text else "claims.json is stale. Fix: python scripts/gen_claims.py")
    OUT.write_text(text)
    print(f"wrote {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
