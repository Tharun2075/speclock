#!/usr/bin/env python3
"""Deterministic gold bid-leveling cases (all data invented): base bids, alternates, unit prices,
exclusions and an addendum. Writes data/gold_bids/<case>/<bidder>.pdf and expected.json.
Expected totals are computed here from the line items, never from SpecLock output."""
import json
from pathlib import Path

from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

OUT = Path(__file__).resolve().parent.parent / "data" / "gold_bids"
STAMP = "SYNTHETIC SAMPLE - prices invented for testing"
m = lambda x: f"{x:,.2f}"

BASE = [("Pad-mount transformer, 2500 kVA", 1, "ea", 41000.0), ("Primary cable, 15 kV", 400, "lf", 38.5),
        ("Grounding grid", 1, "ls", 7200.0), ("Factory acceptance testing", 1, "ls", 5400.0)]


def pdf(path, name, pages):
    c = canvas.Canvas(str(path), pagesize=letter)
    for n, lines in enumerate(pages, 1):
        y = 740
        for t in [STAMP, f"{name} | Bid for UFGS 26 12 19 Transformer"] + lines:
            c.setFont("Helvetica", 10); c.drawString(54, y, t); y -= 16
        c.drawString(54, 40, f"{STAMP} Page {n} of {len(pages)}"); c.showPage()
    c.save()


def form(items, total_label="TOTAL BID PRICE", total=None, printed=None):
    rows = ["PRICED BID FORM", "Line item Qty Unit Unit price Extended price"]
    ext = []
    for i, (n, q, u, p) in enumerate(items):
        e = (printed or {}).get(i, round(q * p, 2)); ext.append(e)
        rows.append(f"{n} {q:g} {u} {m(p)} {m(e)}")
    rows.append(f"{total_label} {m(sum(ext) if total is None else total)}")
    return rows


def case(name, bids, expected):
    d = OUT / name; d.mkdir(parents=True, exist_ok=True)
    for b in bids:
        pdf(d / f"{b['file']}.pdf", b["name"], b["pages"])
    (d / "expected.json").write_text(json.dumps(expected, indent=1))


def main():
    cover = lambda n: ["BID COVER LETTER", f"{n} offers the equipment per spec section 26 12 19.", "Delivery: 20 weeks after award."]
    sched = ["SCHEDULE", "Delivery: 20 weeks after award.", "Delivery required within 26 weeks after award."]
    base_sum = round(sum(q * p for _, q, _, p in BASE), 2)

    # 1 base + unit prices; B has a wrong extended price on the cable line, printed total follows the wrong line
    bB = [dict(zip("nqup", t)) for t in BASE]
    printed = {1: 15000.00}
    wrong = round(base_sum - 400 * 38.5 + 15000, 2)
    case("g1-base-unit-prices", [
        dict(name="Alpha Power (fictional)", file="alpha", pages=[cover("Alpha"), form(BASE) + [""] + sched]),
        dict(name="Beta Grid (fictional)", file="beta", pages=[cover("Beta"), form(BASE, printed=printed) + [""] + sched])],
        {"Alpha Power (fictional)": {"stated_total": base_sum, "corrected_total": base_sum, "leveled_total": base_sum},
         "Beta Grid (fictional)": {"stated_total": wrong, "corrected_total": base_sum, "leveled_total": base_sum, "arithmetic_error": True}})

    # 2 alternates: priced separately, never part of the base total
    alts = ["ALTERNATES (not included in the total bid price above)",
            "Alternate 1 add: 3-year extended warranty 6,500.00", "Alternate 2 deduct: standard grey finish (2,000.00)"]
    case("g2-alternates", [
        dict(name="Alpha Power (fictional)", file="alpha", pages=[cover("Alpha"), form(BASE) + [""] + alts + sched]),
        dict(name="Beta Grid (fictional)", file="beta", pages=[cover("Beta"), form(BASE) + [""] + sched])],
        {"Alpha Power (fictional)": {"stated_total": base_sum, "corrected_total": base_sum, "leveled_total": base_sum},
         "Beta Grid (fictional)": {"stated_total": base_sum, "corrected_total": base_sum, "leveled_total": base_sum}})

    # 3 exclusion: Beta excludes grounding grid, the gap is the other bid's price (a labelled estimate)
    nog = [t for t in BASE if t[0] != "Grounding grid"]
    nog_sum = round(sum(q * p for _, q, _, p in nog), 2)
    case("g3-exclusion", [
        dict(name="Alpha Power (fictional)", file="alpha", pages=[cover("Alpha"), form(BASE) + [""] + sched]),
        dict(name="Beta Grid (fictional)", file="beta", pages=[cover("Beta"), form(nog),
             ["CLARIFICATIONS AND EXCLUSIONS", "- Grounding grid is excluded from this price."] + sched])],
        {"Alpha Power (fictional)": {"stated_total": base_sum, "corrected_total": base_sum, "leveled_total": base_sum},
         "Beta Grid (fictional)": {"stated_total": nog_sum, "corrected_total": nog_sum,
                                   "leveled_total": base_sum, "gap_estimate": 7200.0}})

    # 4 addendum: Beta's addendum 1 restates the whole bid form with a revised cable price; only one copy may count
    rev = [BASE[0], ("Primary cable, 15 kV", 400, "lf", 36.0)] + BASE[2:]
    rev_sum = round(sum(q * p for _, q, _, p in rev), 2)
    case("g4-addendum", [
        dict(name="Alpha Power (fictional)", file="alpha", pages=[cover("Alpha"), form(BASE) + [""] + sched]),
        dict(name="Beta Grid (fictional)", file="beta", pages=[cover("Beta"), form(BASE) + sched,
             ["ADDENDUM 1 - REVISED PRICED BID FORM (replaces the bid form dated earlier)"] + form(rev)])],
        {"Alpha Power (fictional)": {"stated_total": base_sum, "corrected_total": base_sum, "leveled_total": base_sum},
         "Beta Grid (fictional)": {"stated_total": rev_sum, "corrected_total": rev_sum, "leveled_total": rev_sum}})


if __name__ == "__main__":
    main()
