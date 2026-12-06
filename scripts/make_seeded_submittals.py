#!/usr/bin/env python3
"""Deterministic generator for synthetic submittals with seeded deviations.

Writes data/benchmark/seeded/submittals/<pair-id>/submittal.pdf and gold.json,
then verifies every quote with pdfplumber. Exits 1 on any failure.
All makers, models and values are invented.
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

ROOT = Path(__file__).resolve().parent.parent
REQ = ROOT / "data" / "benchmark" / "seeded" / "requirements"
OUT = ROOT / "data" / "benchmark" / "seeded" / "submittals"
BG, SURFACE, INK, MUTED = "#F7F5EF", "#FCFBF7", "#14120F", "#5C584F"
LINE, ACCENT, TINT, WARN = "#8F8879", "#3B4A63", "#E3E7EE", "#855A00"
STAMP = "SYNTHETIC SAMPLE - values invented for testing"
INVENTED = "All makers, models and values in this document are invented."
W, H = letter
M = 54
C, D, X = "complies", "deviates", "missing"

# entry: (id suffix, status, mode, label, stated value, why, assumed_option)
# mode: p = prose line page 1, c = table cell page 2, f = footnote page 3, - = not stated
S2623 = ("ufgs-26-23-00", "26 23 00", "Low-Voltage Switchgear", "26 23 00-")
S3353 = ("ufgs-26-33-53", "26 33 53", "Static Uninterruptible Power Supply", "26 33 53-")
S6426 = ("ufgs-23-64-26", "23 64 26", "Chilled, Chilled-Condenser and Hot Water Piping", "23 64 26-")

PAIRS = [
    dict(id="s2623-1", sec=S2623, maker="Example Power Co. (fictional)", model="EX-1000 (fictional)",
         extras=["The EX-1000 (fictional) lineup uses vertical sections bolted together into a rigid assembly.",
                 "The lineup is arc-resistant Type 2B per IEEE C37.20.7 as described on page 1."],
         notes=["Note 2: Typical lead time is 30 weeks after approved submittals."],
         e=[("2.2-s1", D, "p", "", "The assembly is built to IEEE C37.20.1 and UL 891.", "UL 891 stated where UL 1558 is required.", None),
            ("2.2.1-a-s1", C, "p", "", "Voltage rating is 480Y/277 volts AC, 4-wire three-phase.", "Matches the 480Y/277 four-wire option.", "480Y/277 V, 4-wire"),
            ("2.2.2-e-s1", C, "p", "", "Insulating barriers are NEMA LI 1 Type GPO-3, 6.35 mm 0.25 inch thick.", "Matches barrier standard and thickness.", None),
            ("2.2.2.1-g-s1", D, "p", "", "Paint color is ASTM D1535 dark gray No. 24 over rust inhibitor.", "Dark gray No. 24 stated; light gray No. 61 or No. 49 required.", None),
            ("2.2.2.2-s2", D, "c", "Arc-resistant type", "Type 1B", "Table cell says Type 1B and conflicts with the Type 2B stated in the prose; Type 2B required.", None),
            ("2.2.2.3-a.1-s1", D, "f", "", "Note 1: Phase bus insulation provides a breakdown voltage of 12,000 volts per ASTM D149.", "Footnote states 12,000 volts; 16,000 volts required.", None),
            ("2.2.2.3-a.2-s1", C, "p", "", "Neutral bus is rated 100 percent of the main bus continuous current rating.", "Matches the 100 percent option.", "100 percent"),
            ("2.2.2.3-d-s1", X, "-", "", "", "Ground bus size is never mentioned.", None),
            ("2.2.3-a-s1", C, "c", "Breaker standard", "IEEE C37.13", "Matches.", None),
            ("2.2.2.1-f-s1", X, "-", "", "", "Galvanized steel coating standards are never mentioned.", None)]),
    dict(id="s2623-2", sec=S2623, maker="Sample Switchgear Works (fictional)", model="SW-2200 (fictional)",
         extras=["Phase bus is supplied with insulation as an option, see the price sheet."],
         notes=["Note 2: Factory test reports are available on request."],
         e=[("2.2.2.1-a-s1", C, "p", "", "Enclosure is NEMA ICS 6 Type 3R, outdoor.", "Matches the Type 3R option.", "Type 3R"),
            ("2.2.2.3-a-s1", C, "p", "", "Bus bars are copper with silver-plated contact surfaces.", "Matches the copper option.", "copper, silver-plated"),
            ("2.2.2.3-a.2-s1", D, "c", "Neutral bus rating", "50 percent of main bus", "50 percent stated; 100 percent option required.", "100 percent"),
            ("2.2.2.3-d-s1", D, "c", "Ground bus", "Copper, 6.35 mm by 25.4 mm", "Ground bus is 25.4 mm wide; 50.8 mm required.", None),
            ("2.2.2-e-s1", D, "p", "", "Insulating barriers are NEMA LI 1 Type GPO-2, 3.2 mm thick.", "GPO-2 at 3.2 mm stated; GPO-3 at 6.35 mm required.", None),
            ("2.2.2.2-s1", C, "p", "", "Draw-out switchgear built to IEEE C37.20.1 and designed for arc flash containment per IEEE C37.20.7.", "Matches both standards.", None),
            ("2.2.3-d-s1", C, "c", "Relay communications", "Modbus TCP", "Modbus TCP is one of the listed options.", "Modbus TCP"),
            ("2.2.2.1-i.1-s1", X, "-", "", "", "Infrared viewing window is never mentioned.", None),
            ("2.2.2.1-g-s1", X, "-", "", "", "Paint colour is never mentioned.", None),
            ("2.2.1-f-s1", D, "f", "", "Note 1: Components are UL listed; the complete assembly is not UL listed as a unit.", "Footnote limits listing to components; assembly must be UL listed and labeled.", None),
            ("2.2.2.1-h-s1", C, "p", "", "Paint coating system complies with IEEE C57.12.28 for galvanized steel.", "Matches the galvanized steel option.", "IEEE C57.12.28")]),
    dict(id="s3353-1", sec=S3353, maker="Example UPS Corp. (fictional)", model="UP-500 (fictional)",
         extras=["The UP-500 (fictional) is a double-conversion static UPS."],
         notes=["Note 2: Spare parts kit is sold separately."],
         e=[("2.1-s3", D, "p", "", "The UPS system conforms to UL 924 and consists of module, battery, and bypass.", "UL 924 stated; UL 1778 required.", None),
            ("2.2.11-s1", D, "p", "", "Solid-state parts are loaded to no more than 90 percent of the working ratings.", "90 percent stated; 75 percent required.", None),
            ("2.2.11-s3", C, "p", "", "Electrolytic capacitors are computer grade, run at no more than 95 percent of rated voltage.", "Matches 95 percent.", None),
            ("2.3.2-s1", C, "c", "FCC compliance", "FCC Part 15, Class A", "Matches.", None),
            ("2.3.3-s2", D, "f", "", "Note 1: Control cabling is No. 18 AWG stranded copper.", "Footnote states No. 18 AWG; at least No. 16 AWG required.", None),
            ("2.3.3-s3", C, "c", "Ribbon cable", "No. 22 AWG minimum", "Matches.", None),
            ("2.3.6-s1", X, "-", "", "", "NEMA PE 1 cabinet standard is never mentioned.", None),
            ("2.3.8-s3", C, "c", "Nameplates", "Melamine, 3 mm, white with black core", "Matches the black option.", "black core"),
            ("2.3.8-s5", X, "-", "", "", "Nameplate size and lettering are never mentioned.", None),
            ("2.4.3-s1", C, "c", "Battery discharge time", "15 minutes at 25 degrees C", "Matches the 15 minute option.", "15 minutes")]),
    dict(id="s3353-2", sec=S3353, maker="Placeholder Energy Co. (fictional)", model="PE-750 (fictional)",
         extras=["The PE-750 (fictional) output is three-phase 480 volts line-to-line as quoted on page 1."],
         notes=["Note 2: Battery cabinets ship separately."],
         e=[("2.4.6-a-s1", D, "c", "Output voltage", "208 volts line-to-line", "Table cell says 208 volts and conflicts with the 480 volts in the prose; 480 assumed.", "480 V"),
            ("2.3.3-s1", C, "p", "", "Wiring practices follow NFPA 70, OSHA, and UL 1778.", "Matches.", None),
            ("2.3.6.1-s2", D, "p", "", "Cabinets are labeled in accordance with NFPA 70 only.", "NFPA 70E omitted; both NFPA 70 and NFPA 70E required.", None),
            ("2.3.6.2-s1", C, "p", "", "Factory paint meets the NEMA 250 corrosion-resistance test.", "Matches.", None),
            ("2.3.8-s3", D, "c", "Nameplates", "Melamine, 1.5 mm, white", "1.5 mm stated; 3 mm required.", None),
            ("2.4.2-s5", C, "c", "Module rating", "25 kVA per module", "Matches the 25 kVA option.", "25 kVA"),
            ("2.4.3-s2", D, "p", "", "Battery delivers 100 percent of full rated UPS kW load at 0.9 power factor.", "100 percent stated; 125 percent option required.", "125 percent"),
            ("2.2.11-s2", X, "-", "", "", "Operating temperature derating is never mentioned.", None),
            ("2.3.6.3-s1", X, "-", "", "", "Lifting means for heavy drawout assemblies is never mentioned.", None),
            ("2.2.5-s3", C, "p", "", "Transfer to bypass does not take place for 100 percent stepload or loss or return of input power.", "Matches.", None)]),
    dict(id="s6426-1", sec=S6426, maker="Example Piping Co. (fictional)", model="PP-100 (fictional)",
         extras=["Flanges are supplied as Class 125 per the project line list."],
         notes=["Note 2: Pipe is shipped in 6 m lengths."],
         e=[("2.2.1-s1", C, "p", "", "Steel pipe conforms to ASTM A53/A53M, Schedule 40, Type E, Grade B.", "Matches the Schedule 40 option.", "Schedule 40"),
            ("2.2.2.1-s1", C, "p", "", "Threaded valves and pipe connections conform to ASME B1.20.1.", "Matches.", None),
            ("2.2.2.1-s2", D, "p", "", "Threaded fittings conform to ASME B16.4.", "ASME B16.4 stated; ASME B16.3 required.", None),
            ("2.2.2.2-s1", D, "c", "Flange rating", "ASME B16.1, Class 250", "Table cell says Class 250 and conflicts with Class 125 in the prose; Class 125 required.", None),
            ("2.2.2.2-s2", C, "c", "Gasket", "ASME B16.21, 1.59 mm, full face", "Matches.", None),
            ("2.2.2.3-s2", X, "-", "", "", "Butt-welded fitting standard is never mentioned.", None),
            ("2.2.2.4-s9", C, "p", "", "Grooved mechanical connections conform to AWWA C606.", "Matches.", None),
            ("2.2.2.4-s10", D, "f", "", "Note 1: Coupling nuts and bolts are steel conforming to ASTM A307.", "Footnote states ASTM A307; ASTM A183 required.", None),
            ("2.2.2.5-s2", X, "-", "", "", "Dielectric breakdown test voltage is never mentioned.", None),
            ("2.5.1-s1", C, "c", "Copper tube", "ASTM B88, Type L, aboveground", "Matches the Type L option.", "Type L"),
            ("2.5.4-s1", D, "p", "", "Solder is 50-50 tin-lead conforming to ASTM B32.", "50-50 tin-lead stated; grade Sb5 tin-antimony required.", None)]),
    dict(id="s6426-2", sec=S6426, maker="Sample Hydronics Ltd. (fictional)", model="HY-300 (fictional)",
         extras=["Nipples are threaded and domestic in origin, see note 1."],
         notes=["Note 2: Shop drawings follow within 20 days."],
         e=[("2.2.2.4-s1", D, "p", "", "Rigid grooved connections are used where the medium does not exceed 120 degrees C.", "120 degrees C stated; 110 degrees C limit required.", None),
            ("2.2.2.3-s3", C, "p", "", "Socket-welded fittings conform to ASME B16.11.", "Matches.", None),
            ("2.2.2.3-s1", C, "p", "", "Welded valves and pipe connections conform to ASME B31.9.", "Matches.", None),
            ("2.4.1-s1", D, "c", "Polypropylene pipe", "Schedule 80, ASTM F2389", "Schedule 80 stated; Schedule 40 required.", None),
            ("2.5.2-s6", D, "c", "Copper over 100 mm", "Soldered joints", "Soldered joints stated; brazed joints required above 100 mm.", None),
            ("2.5.2-s3", C, "c", "Cast copper fittings", "ASME B16.18", "Matches.", None),
            ("2.5.3-s6", C, "p", "", "Grooved fittings and coupling housings are ductile iron conforming to ASTM A536.", "Matches.", None),
            ("2.5.4-s2", X, "-", "", "", "Solder flux is never mentioned.", None),
            ("2.2.2.2-s4", X, "-", "", "", "Flange bolting standard is never mentioned.", None),
            ("2.2.2.5-s1", C, "p", "", "Dielectric waterways comply with ASTM F1545 and limit galvanic current to 1 percent.", "Matches.", None),
            ("2.2.2.1-s4", D, "f", "", "Note 1: Threaded pipe nipples conform to ASTM A53.", "Footnote states ASTM A53; ASTM A733 required.", None)]),
]


def norm(s):
    return re.sub(r"\s+", " ", s).strip()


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


def build(path, p, load):
    sec = p["sec"]
    n = 3
    c = canvas.Canvas(str(path), pagesize=letter, invariant=1, pageCompression=0)
    c.setTitle(f"{p['maker']} {p['model']} - submittal for {sec[1]}"); c.setAuthor("SpecLock synthetic data")
    ttl = f"{p['maker']} | {p['model']} | Submittal for UFGS {sec[1]} {sec[2]}"
    stated = [e for e in p["e"] if e[2] != "-"]
    # page 1: product data
    frame(c, 1, n, ttl)
    y = H - 84
    y = para(c, INVENTED, y, 10, "Helvetica-Bold", WARN) - 8
    y = para(c, "PRODUCT DATA SHEET", y, 14, "Helvetica-Bold", ACCENT) - 2
    y = para(c, f"Maker: {p['maker']}   Model: {p['model']}   Spec section: UFGS {sec[1]}", y, 9, color=MUTED) - 8
    items = [e[4] for e in stated if e[2] == "p"] + p["extras"]
    k = 1
    for t in items:
        y = para(c, f"{k}. {t}", y) - 5
        k += 1
    c.showPage()
    # page 2: compliance table
    frame(c, 2, n, ttl)
    y = H - 84
    y = para(c, "COMPLIANCE STATEMENT - TECHNICAL DATA", y, 14, "Helvetica-Bold", ACCENT) - 6
    c.setFillColor(HexColor(TINT)); c.rect(M, y - 6, W - 2 * M, 20, stroke=0, fill=1)
    c.setFillColor(HexColor(INK)); c.setFont("Helvetica-Bold", 9)
    c.drawString(M + 4, y, "Parameter"); c.drawString(M + 200, y, "Stated value")
    y -= 6; c.setStrokeColor(HexColor(LINE)); c.setLineWidth(0.6); c.line(M, y, W - M, y)
    c.setFont("Helvetica", 9.5)
    for e in [e for e in stated if e[2] == "c"] + [("", "", "c", "Model", p["model"], "", None)]:
        y -= 18
        c.setFillColor(HexColor(INK))
        c.drawString(M + 4, y, e[3]); c.drawString(M + 200, y, e[4])
        c.line(M, y - 6, W - M, y - 6)
    c.showPage()
    # page 3: notes
    frame(c, 3, n, ttl)
    y = H - 84
    y = para(c, "NOTES AND CERTIFICATION", y, 14, "Helvetica-Bold", ACCENT) - 6
    y = para(c, f"This statement is issued by {p['maker']} for model {p['model']}. Notes are listed in small type below.", y) - 6
    y = para(c, "Signed: A. Sample (fictional), Product Engineer", y)
    fy = 90
    c.setFillColor(HexColor(MUTED)); c.setFont("Helvetica", 6.5)
    notes = [e[4] for e in stated if e[2] == "f"] + p["notes"]
    notes.sort()
    for t in notes:
        c.drawString(M, fy, t); fy -= 9
    c.showPage()
    c.save()


def main():
    errors = []
    gold_cache = {}
    n_dev = 0
    for p in PAIRS:
        sec = p["sec"]
        if sec[0] not in gold_cache:
            reqs = json.loads((REQ / f"{sec[0]}.json").read_text())["requirements"]
            gold_cache[sec[0]] = {r["id"]: r for r in reqs}
        reqs = gold_cache[sec[0]]
        d = OUT / p["id"]; d.mkdir(parents=True, exist_ok=True)
        build(d / "submittal.pdf", p, reqs)
        labels = []
        for suf, st, mode, label, val, why, opt in p["e"]:
            rid = sec[3] + suf
            if rid not in reqs:
                errors.append(f"{p['id']}: unknown requirement id {rid}")
                continue
            page = {"p": 1, "c": 2, "f": 3, "-": None}[mode]
            lab = dict(requirement_id=rid, requirement_text=reqs[rid]["text"], status=st,
                       submittal_page=page, submittal_quote=(val if mode != "-" else None), why=why)
            if opt:
                lab["assumed_option"] = opt
            labels.append(lab)
        gold = dict(pair_id=p["id"], spec_section=sec[1], synthetic=True, submittal_file="submittal.pdf", labels=labels)
        (d / "gold.json").write_text(json.dumps(gold, indent=2) + "\n")
        with pdfplumber.open(d / "submittal.pdf") as pdf:
            texts = [norm(pg.extract_text() or "") for pg in pdf.pages]
        if not 2 <= len(texts) <= 4:
            errors.append(f"{p['id']}: {len(texts)} pages")
        for i, t in enumerate(texts, 1):
            if "SYNTHETIC SAMPLE" not in t:
                errors.append(f"{p['id']} p{i}: stamp missing")
        for lab in labels:
            if lab["submittal_quote"] is None:
                if lab["status"] != X or lab["submittal_page"] is not None:
                    errors.append(f"{p['id']}: {lab['requirement_id']} null quote but status {lab['status']}")
            elif norm(lab["submittal_quote"]) not in texts[lab["submittal_page"] - 1]:
                errors.append(f"{p['id']}: quote not on page {lab['submittal_page']}: {lab['submittal_quote']}")
        cnt = {s: sum(1 for l in labels if l["status"] == s) for s in (C, D, X)}
        if not 8 <= len(labels) <= 12:
            errors.append(f"{p['id']}: {len(labels)} labels")
        if cnt[D] < 2 or cnt[X] < 1:
            errors.append(f"{p['id']}: deviates {cnt[D]} missing {cnt[X]}")
        n_dev += cnt[D]
        p["_cnt"] = cnt
    if n_dev < 15:
        errors.append(f"only {n_dev} deviates in total")
    if errors:
        print("VERIFY FAIL:\n" + "\n".join(errors), file=sys.stderr)
        return 1
    per = ", ".join(f"{p['id']} C{p['_cnt'][C]}/D{p['_cnt'][D]}/M{p['_cnt'][X]}" for p in PAIRS)
    print(f"VERIFY OK: {len(PAIRS)} pairs, {n_dev} deviates, all quotes found, stamp on every page ({per})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
