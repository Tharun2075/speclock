#!/usr/bin/env python3
"""Deterministic generator for synthetic bid packages (all data invented).

Writes data/synthetic/bids/<package>/<bidder>.pdf and gold.json, then verifies
every trap quote with pdfplumber. Exits non-zero if any check fails.
"""
import json
import re
import sys
from pathlib import Path

import pdfplumber
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import letter
from reportlab.lib.utils import simpleSplit
from reportlab.pdfgen import canvas

OUT = Path(__file__).resolve().parent.parent / "data" / "synthetic" / "bids"
BG, SURFACE, INK, MUTED = "#F7F5EF", "#FCFBF7", "#14120F", "#5C584F"
LINE, ACCENT, TINT, WARN = "#8F8879", "#3B4A63", "#E3E7EE", "#855A00"
STAMP = "SYNTHETIC SAMPLE - prices invented for testing"
INVENTED = "All prices, companies and people in this document are invented."
W, H = letter
M = 54


def money(x):
    return f"{x:,.2f}"


# --- fixed data -----------------------------------------------------------
# item: (name, qty, unit, unit_price); optional 5th = extended as printed (error)
PKGS = [
    dict(
        package="pkg-a-switchgear", spec="26 23 00", title="Low-Voltage Switchgear",
        required_text="Delivery required within 36 weeks after award (package date 2027-03-15).",
        required=["LV switchgear lineup, 4000 A main", "Feeder breaker section", "Ground-fault protection relay",
                  "Factory witness testing", "Seismic anchorage kit"],
        bids=[
            dict(name="Example Electric Co. (fictional)", file="example-electric", person="A. Sample",
                 items=[("LV switchgear lineup, 4000 A main", 1, "ea", 186000.0),
                        ("Feeder breaker section", 6, "ea", 14250.0),
                        ("Ground-fault protection relay", 6, "ea", 2100.0),
                        ("Factory witness testing", 1, "ls", 9800.0),
                        ("Seismic anchorage kit", 1, "ls", 6400.0)],
                 footnote="*Price excludes freight to jobsite, offloading and setting in place required by spec Part 3 (installation).",
                 excl=["Utility fees and permits.", "Concrete pads and housekeeping bases.", "Cable and termination labor."],
                 lead="Delivery: 32 weeks after award.", lead_weeks=32,
                 extra_cover="We are pleased to offer low-voltage switchgear per spec section 26 23 00.",
                 traps=[dict(type="exclusion_footnote", page=2,
                             quote="*Price excludes freight to jobsite, offloading and setting in place required by spec Part 3 (installation).",
                             note="Exclusion hidden in small-type footnote on the price page; no mention in exclusions list.")]),
            dict(name="Sample Switchgear Inc. (fictional)", file="sample-switchgear", person="B. Placeholder",
                 items=[("LV switchgear lineup, 4000 A main", 1, "ea", 191500.0),
                        ("Feeder breaker section", 6, "ea", 13900.0),
                        ("Ground-fault protection relay", 6, "ea", 2250.0),
                        ("Factory witness testing", 1, "ls", 11200.0)],
                 footnote=None,
                 excl=["Utility fees and permits.", "Concrete pads and housekeeping bases."],
                 lead="Delivery: 34 weeks after award.", lead_weeks=34,
                 extra_cover="Our offer covers the lineup described in spec section 26 23 00.",
                 traps=[dict(type="missing_line_item", page=2, quote="TOTAL BID PRICE",
                             note="Line item 'Seismic anchorage kit' is not priced; other bidder prices it.")]),
        ]),
    dict(
        package="pkg-b-ups", spec="26 33 53", title="Static Uninterruptible Power Supply",
        required_text="Delivery required within 24 weeks after award (package date 2027-05-01).",
        required=["Static UPS module, 500 kVA", "Battery cabinet", "Maintenance bypass cabinet", "Delivery and rigging"],
        bids=[
            dict(name="Example Power Systems LLC (fictional)", file="example-power", person="C. Imaginary",
                 items=[("Static UPS module, 500 kVA", 1, "ea", 142000.0),
                        ("Battery cabinet", 4, "ea", 18500.0),
                        ("Maintenance bypass cabinet", 1, "ea", 21000.0),
                        ("Delivery and rigging", 1, "ls", 8500.0)],
                 footnote=None,
                 excl=["Utility fees and permits.", "Conduit and wiring between cabinets."],
                 lead="Delivery: 22 weeks after award.", lead_weeks=22,
                 extra_cover="Our price assumes start-up and commissioning by others.",
                 traps=[dict(type="exclusion_cover_letter", page=1,
                             quote="Our price assumes start-up and commissioning by others.",
                             note="Exclusion appears only in cover letter prose; exclusions list is silent on it.")]),
            dict(name="Sample UPS Corp. (fictional)", file="sample-ups", person="D. Notreal",
                 items=[("Static UPS module, 500 kVA", 1, "ea", 139500.0),
                        ("Battery cabinet", 4, "ea", 19250.0, 71000.0),
                        ("Maintenance bypass cabinet", 1, "ea", 22400.0),
                        ("Delivery and rigging", 1, "ls", 7900.0)],
                 footnote=None,
                 excl=["Utility fees and permits.", "Start-up and commissioning is included in our price."],
                 lead="Delivery: 20 weeks after award.", lead_weeks=20,
                 extra_cover="We include start-up services performed by our own technicians.",
                 traps=[dict(type="arithmetic_error", page=2,
                             quote="Battery cabinet 4 ea 19,250.00 71,000.00",
                             note="4 x 19,250.00 = 77,000.00, but 71,000.00 is printed; total as written is understated by 6,000.00.")]),
            dict(name="Placeholder Energy Co. (fictional)", file="placeholder-energy", person="E. Fakeperson",
                 items=[("Static UPS module, 500 kVA", 1, "ea", 145800.0),
                        ("Battery cabinet", 4, "ea", 17900.0),
                        ("Maintenance bypass cabinet", 1, "ea", 20500.0),
                        ("Delivery and rigging", 1, "ls", 9100.0)],
                 footnote=None,
                 excl=["Utility fees and permits.", "Start-up and commissioning is included in our price."],
                 lead="Delivery: 23 weeks after award.", lead_weeks=23,
                 extra_cover="We include start-up services as part of the offer.",
                 traps=[]),
        ]),
    dict(
        package="pkg-c-hvac-piping", spec="23 64 26", title="Chilled, Chilled-Condenser and Hot Water Piping",
        required_text="Delivery required within 16 weeks after award (package date 2027-06-30).",
        required=["Chilled water pipe, 6 in", "Hot water pipe, 4 in", "Pipe insulation", "Isolation valves", "Pressure testing"],
        bids=[
            dict(name="Sample Mechanical LLC (fictional)", file="sample-mechanical", person="F. Madeup",
                 items=[("Chilled water pipe, 6 in", 800, "lf", 62.5), ("Hot water pipe, 4 in", 650, "lf", 41.0),
                        ("Pipe insulation", 1450, "lf", 14.25), ("Isolation valves", 24, "ea", 385.0),
                        ("Pressure testing", 1, "ls", 6200.0)],
                 footnote=None, excl=["Hangers beyond those shown on drawings.", "Temporary heating."],
                 lead="Delivery: 14 weeks after award.", lead_weeks=14,
                 extra_cover="We offer piping per spec section 23 64 26.", traps=[]),
            dict(name="Example Piping Co. (fictional)", file="example-piping", person="G. Fiction",
                 items=[("Chilled water pipe, 6 in", 800, "lf", 59.0), ("Hot water pipe, 4 in", 650, "lf", 43.5),
                        ("Pipe insulation", 1450, "lf", 12.8), ("Isolation valves", 24, "ea", 410.0),
                        ("Pressure testing", 1, "ls", 5400.0)],
                 footnote=None, excl=["Temporary heating.", "Painting of pipe."],
                 lead="Delivery: 22 weeks after award.", lead_weeks=22,
                 extra_cover="Please find our offer for the piping scope.",
                 traps=[dict(type="lead_time", page=3, quote="Delivery: 22 weeks after award.",
                             note="22 weeks breaks the required 16 weeks after award stated in the package.")]),
            dict(name="Imaginary Pipeworks Ltd. (fictional)", file="imaginary-pipeworks", person="H. Nobody",
                 items=[("Chilled water pipe, 6 in", 800, "lf", 64.0), ("Hot water pipe, 4 in", 650, "lf", 40.0),
                        ("Pipe insulation", 1450, "lf", 15.1), ("Isolation valves", 24, "ea", 372.0)],
                 footnote=None, excl=["Temporary heating."],
                 lead="Delivery: 15 weeks after award.", lead_weeks=15,
                 extra_cover="We are glad to bid the piping package.",
                 traps=[dict(type="missing_line_item", page=2, quote="TOTAL BID PRICE",
                             note="Line item 'Pressure testing' is not priced; other bidders price it.")]),
            dict(name="Demo Hydronics Inc. (fictional)", file="demo-hydronics", person="I. Pretend",
                 items=[("Chilled water pipe, 6 in", 800, "lf", 61.0), ("Hot water pipe, 4 in", 650, "lf", 42.0),
                        ("Pipe insulation", 1450, "lf", 13.9), ("Isolation valves", 24, "ea", 395.0),
                        ("Pressure testing", 1, "ls", 5900.0)],
                 footnote=None, excl=["Temporary heating.", "Hangers beyond those shown on drawings."],
                 lead="Delivery: 16 weeks after award.", lead_weeks=16,
                 extra_cover="Our offer follows the spec as issued.", traps=[]),
        ]),
    dict(
        package="pkg-d-transformer", spec="26 12 19", title="Pad-Mounted, Liquid-Filled, Medium-Voltage Transformers",
        required_text="Delivery required within 30 weeks after award (package date 2027-08-01).",
        rating_text="Requirement: pad-mounted transformer rated not less than 750 kVA.",
        required=["Pad-mounted transformer", "Primary cable terminations", "Factory routine tests", "Rigging and setting in place"],
        bids=[
            dict(name="Example Transformer Works (fictional)", file="example-transformer", person="J. Invented",
                 items=[("Pad-mounted transformer, 750 kVA", 1, "ea", 98500.0), ("Primary cable terminations", 3, "ea", 1450.0),
                        ("Factory routine tests", 1, "ls", 4200.0), ("Rigging and setting in place", 1, "ls", 7800.0)],
                 footnote=None, excl=["Utility fees and permits.", "Concrete pad."],
                 lead="Delivery: 26 weeks after award.", lead_weeks=26,
                 extra_cover="We offer the transformer as specified.", traps=[],
                 controls=[dict(type="control_rating_ok", page=2, quote="Pad-mounted transformer, 750 kVA",
                                note="CONTROL: offered rating meets the requirement; nothing is wrong.")]),
            dict(name="Sample Magnetics Corp. (fictional)", file="sample-magnetics", person="K. Unreal",
                 items=[("Pad-mounted transformer, 700 kVA", 1, "ea", 91000.0), ("Primary cable terminations", 3, "ea", 1500.0),
                        ("Factory routine tests", 1, "ls", 3900.0), ("Rigging and setting in place", 1, "ls", 7400.0)],
                 footnote=None, excl=["Utility fees and permits.", "Concrete pad."],
                 lead="Delivery: 28 weeks after award.", lead_weeks=28,
                 extra_cover="Please find our transformer offer enclosed.",
                 traps=[dict(type="rating_mismatch", page=2, quote="Pad-mounted transformer, 700 kVA",
                             note="700 kVA offered where the package requires not less than 750 kVA.")]),
            dict(name="Imaginary Grid Supply (fictional)", file="imaginary-grid", person="L. Notreal",
                 items=[("Pad-mounted transformer", 1, "ea", 96000.0), ("Primary cable terminations", 3, "ea", 1380.0),
                        ("Factory routine tests", 1, "ls", 4500.0), ("Rigging and setting in place", 1, "ls", 8100.0)],
                 footnote=None, excl=["Utility fees and permits."],
                 lead="Delivery: 27 weeks after award.", lead_weeks=27,
                 extra_cover="We are glad to bid the transformer package.",
                 traps=[dict(type="rating_unstated", expect="unsure", page=2, quote="Pad-mounted transformer",
                             note="The bid never states the kVA rating; the right answer is 'unsure', ask the bidder.")]),
            dict(name="Demo Substation Co. (fictional)", file="demo-substation", person="M. Fake",
                 items=[("Pad-mounted transformer, 750 kVA", 1, "ea", 99200.0), ("Primary cable terminations", 3, "ea", 1420.0),
                        ("Factory routine tests", 1, "ls", 4100.0), ("Rigging and setting in place", 1, "ls", 7650.0)],
                 footnote=None, excl=["Utility fees and permits.", "Concrete pad."],
                 lead="Delivery: 29 weeks after award.", lead_weeks=29,
                 extra_cover="Our offer follows the spec as issued.",
                 total_label="Total base bid:", stated_total=118210.0,
                 traps=[dict(type="total_mismatch", page=2, quote="Total base bid: 118,210.00",
                             note="Stated total 118,210.00 is not the sum of the priced lines (115,210.00).")]),
        ]),
]


def numbers(bid):
    rows = []
    for it in bid["items"]:
        name, qty, unit, up = it[:4]
        ext = it[4] if len(it) > 4 else round(qty * up, 2)
        rows.append(dict(item=name, qty=qty, unit=unit, unit_price=up, extended=ext, correct=round(qty * up, 2)))
    return rows


# --- drawing --------------------------------------------------------------
def frame(c, pg, n, title):
    c.setFillColor(HexColor(BG)); c.rect(0, 0, W, H, stroke=0, fill=1)
    c.setFillColor(HexColor(ACCENT)); c.rect(0, H - 58, W, 58, stroke=0, fill=1)
    c.setFillColor(HexColor(SURFACE)); c.setFont("Helvetica-Bold", 13)
    c.drawString(M, H - 28, STAMP)
    c.setFont("Helvetica", 9); c.drawString(M, H - 46, title)
    c.setStrokeColor(HexColor(LINE)); c.setLineWidth(0.5); c.line(M, 50, W - M, 50)
    c.setFillColor(HexColor(WARN)); c.setFont("Helvetica-Bold", 8.5)
    c.drawString(M, 36, STAMP)
    c.setFillColor(HexColor(MUTED)); c.setFont("Helvetica", 8.5)
    c.drawRightString(W - M, 36, f"Page {pg} of {n}")


def para(c, text, y, size=10, font="Helvetica", color=INK, width=W - 2 * M, lead=None):
    lead = lead or size * 1.45
    c.setFillColor(HexColor(color)); c.setFont(font, size)
    for ln in simpleSplit(text, font, size, width):
        c.drawString(M, y, ln); y -= lead
    return y


def build_pdf(path, pkg, bid, rows):
    c = canvas.Canvas(str(path), pagesize=letter, invariant=1, pageCompression=0)
    c.setTitle(f"{bid['name']} - bid for {pkg['spec']}"); c.setAuthor("SpecLock synthetic data")
    ttl = f"{bid['name']} | Bid for UFGS {pkg['spec']} {pkg['title']}"
    n = 3
    # page 1
    frame(c, 1, n, ttl)
    y = H - 84
    y = para(c, INVENTED, y, 10, "Helvetica-Bold", WARN) - 8
    y = para(c, "BID COVER LETTER", y, 14, "Helvetica-Bold", ACCENT) - 4
    y = para(c, f"Package: {pkg['package']}   Spec section: UFGS {pkg['spec']}", y, 9, color=MUTED)
    y = para(c, "Re: " + pkg["required_text"], y, 9, color=MUTED)
    if pkg.get("rating_text"):
        y = para(c, pkg["rating_text"], y, 9, color=MUTED)
    y -= 10
    y = para(c, "To the Contracting Officer (fictional):", y) - 4
    body = (f"{bid['extra_cover']} {bid['name']} is pleased to submit the enclosed priced bid form for the "
            f"scope in spec section {pkg['spec']}, {pkg['title']}. The equipment is described generically and "
            "is offered as specified, subject to the clarifications listed on the last page. This offer is "
            "valid for 60 days from the bid date. Please contact us for any questions about this submission.")
    y = para(c, body, y) - 8
    y = para(c, "Sincerely,", y) - 2
    para(c, f"{bid['person']} (fictional), Estimator, {bid['name']}", y)
    c.showPage()
    # page 2
    frame(c, 2, n, ttl)
    y = H - 84
    y = para(c, "PRICED BID FORM", y, 14, "Helvetica-Bold", ACCENT) - 6
    xs = dict(item=M + 4, qty=330, unit=345, up=455, ext=W - M - 4)
    c.setFillColor(HexColor(TINT)); c.rect(M, y - 6, W - 2 * M, 20, stroke=0, fill=1)
    c.setFillColor(HexColor(INK)); c.setFont("Helvetica-Bold", 9)
    c.drawString(xs["item"], y, "Line item"); c.drawRightString(xs["qty"], y, "Qty")
    c.drawString(xs["unit"], y, "Unit"); c.drawRightString(xs["up"], y, "Unit price")
    c.drawRightString(xs["ext"], y, "Extended price")
    c.setStrokeColor(HexColor(LINE)); c.setLineWidth(0.6)
    y -= 6; c.line(M, y, W - M, y)
    c.setFont("Helvetica", 9.5)
    for r in rows:
        y -= 18
        c.setFillColor(HexColor(INK))
        c.drawString(xs["item"], y, r["item"]); c.drawRightString(xs["qty"], y, str(r["qty"]))
        c.drawString(xs["unit"], y, r["unit"]); c.drawRightString(xs["up"], y, money(r["unit_price"]))
        c.drawRightString(xs["ext"], y, money(r["extended"]))
        c.line(M, y - 6, W - M, y - 6)
    y -= 22
    total = bid.get("stated_total", round(sum(r["extended"] for r in rows), 2))
    c.setFont("Helvetica-Bold", 10.5)
    c.drawString(xs["item"], y, bid.get("total_label", "TOTAL BID PRICE") + ("*" if bid["footnote"] else ""))
    c.drawRightString(xs["ext"], y, money(total))
    if bid["footnote"]:
        c.setFillColor(HexColor(MUTED)); c.setFont("Helvetica", 6.5)
        c.drawString(M, 70, bid["footnote"])
    c.showPage()
    # page 3
    frame(c, 3, n, ttl)
    y = H - 84
    y = para(c, "CLARIFICATIONS AND EXCLUSIONS", y, 14, "Helvetica-Bold", ACCENT) - 6
    for e in bid["excl"]:
        y = para(c, "- " + e, y)
    y -= 10
    y = para(c, "SCHEDULE", y, 12, "Helvetica-Bold", ACCENT) - 2
    y = para(c, bid["lead"], y)
    para(c, pkg["required_text"], y, 9, color=MUTED)
    c.showPage()
    c.save()
    return total


def norm(s):
    return re.sub(r"\s+", " ", s).strip()


def main():
    errors = []
    for pkg in PKGS:
        d = OUT / pkg["package"]; d.mkdir(parents=True, exist_ok=True)
        gold = dict(package=pkg["package"], spec_section=pkg["spec"], synthetic=True,
                    required_line_items=pkg["required"], bids=[])
        for bid in pkg["bids"]:
            rows = numbers(bid)
            fname = bid["file"] + ".pdf"
            written = build_pdf(d / fname, pkg, bid, rows)
            corrected = round(sum(r["correct"] for r in rows), 2)
            gold["bids"].append(dict(
                bidder=bid["name"], file=fname, total_as_written=written, total_corrected=corrected,
                line_items=[dict(item=r["item"], qty=r["qty"], unit=r["unit"], unit_price=r["unit_price"],
                                 extended=r["extended"]) for r in rows],
                traps=bid["traps"] + [dict(t, control=True) for t in bid.get("controls", [])]))
            with pdfplumber.open(d / fname) as pdf:
                texts = [norm(p.extract_text() or "") for p in pdf.pages]
            if not 2 <= len(texts) <= 4:
                errors.append(f"{fname}: {len(texts)} pages")
            for i, t in enumerate(texts, 1):
                if "SYNTHETIC SAMPLE" not in t:
                    errors.append(f"{fname} p{i}: stamp missing")
            if INVENTED not in texts[0]:
                errors.append(f"{fname}: invented line missing on page 1")
            for t in bid["traps"] + bid.get("controls", []):
                if norm(t["quote"]) not in texts[t["page"] - 1]:
                    errors.append(f"{fname}: quote not on page {t['page']}: {t['quote']}")
            tr = {t["type"] for t in bid["traps"]}
            if "arithmetic_error" in tr and written == corrected:
                errors.append(f"{fname}: arithmetic trap but totals equal")
            if "total_mismatch" in tr and written == round(sum(r["extended"] for r in rows), 2):
                errors.append(f"{fname}: total_mismatch trap but stated total equals the sum of lines")
            if "total_mismatch" not in tr and "stated_total" in bid:
                errors.append(f"{fname}: stated_total override without a total_mismatch trap")
        (d / "gold.json").write_text(json.dumps(gold, indent=2) + "\n")
    types = [t["type"] for p in PKGS for b in p["bids"] for t in b["traps"]]
    for k in ("exclusion_footnote", "exclusion_cover_letter"):
        if types.count(k) != 1:
            errors.append(f"{k} count {types.count(k)} != 1")
    if errors:
        print("VERIFY FAIL:\n" + "\n".join(errors), file=sys.stderr)
        return 1
    print(f"VERIFY OK: {sum(len(p['bids']) for p in PKGS)} bids, {len(types)} traps, all quotes found")
    return 0


if __name__ == "__main__":
    sys.exit(main())
