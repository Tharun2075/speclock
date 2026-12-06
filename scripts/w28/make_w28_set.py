#!/usr/bin/env python3
"""W28A generator: one fresh SYNTHETIC set of (spec PDF, submittal PDF) pairs with gold built by construction.

  make_w28_set.py --pools pools.json --out <set root> [--seed N]   (seed defaults to pools["seed"])

Writes <out>/docs/<doc>.pdf, <out>/gold/gold.json (requirements, submittal_pairs, complete_gold) and
<out>/manifest-hashes.json. The seed, topics, makers and value grid live only in the pools file, so a sealed
set's pools never sit in the repo. Gold comes from the builder, never from a model; every quote is checked
against the PDF text layer before scanning, and scanned pages are re-checked by scripts/w28/check_w28_scans.py.
All values invented. Stamp on every page: SYNTHETIC SAMPLE.
"""
import argparse, hashlib, io, json, random, re, sys
from pathlib import Path

import numpy as np
import pdfplumber
import pypdfium2 as pdfium
from PIL import Image
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import BaseDocTemplate, Frame, PageBreak, PageTemplate, Paragraph, Spacer, Table, TableStyle

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from make_scanned_fixtures import scan_page  # noqa: E402

STAMP = "SYNTHETIC SAMPLE - values invented for testing"
# name, unit, alt unit, alt factor (alt = unit * factor), lo, hi, decimals, direction
QTY = [
    ("design pressure", "psi", "kPa", 6.894757, 60, 400, 0, "min"),
    ("wall thickness", "in", "mm", 25.4, 0.5, 4.0, 2, "min"),
    ("airflow", "CFM", "L/s", 0.471947, 400, 9000, 0, "min"),
    ("rated capacity", "MBH", "kW", 0.293071, 40, 900, 0, "min"),
    ("sound level", "dB(A)", None, 0, 48, 82, 0, "max"),
    ("operating weight", "lb", "kg", 0.453592, 150, 4800, 0, "max"),
    ("flow rate", "GPM", "L/s", 0.06309, 20, 600, 0, "min"),
    ("seasonal efficiency", "%", None, 0, 78, 98, 1, "min"),
    ("service clearance", "in", "mm", 25.4, 12, 60, 0, "min"),
    ("full-load current", "A", None, 0, 12, 240, 0, "max"),
    ("design life", "years", None, 0, 10, 35, 0, "min"),
    ("static pressure drop", "in. w.g.", "Pa", 249.089, 0.3, 2.4, 1, "max"),
    ("coil face velocity", "fpm", "m/s", 0.00508, 300, 600, 0, "max"),
]
OPTS = [  # option name, (a, b)
    ("control voltage", ("24 V", "120 V")), ("service voltage", ("208 V", "480 V")),
    ("refrigerant", ("R-410A", "R-454B")), ("network protocol", ("BACnet MS/TP", "Modbus RTU")),
    ("housing colour", ("RAL 7035", "RAL 9003")), ("mounting", ("wall mounted", "floor mounted")),
    ("isolation valve type", ("butterfly", "ball")), ("power phase", ("single-phase", "three-phase")),
]
GN = [  # label, spec sentence template, compliant submittal text, deviating submittal texts
    ("enclosure rating", "All enclosures furnished under this Section shall be rated NEMA 4X.", ["NEMA 4X", "NEMA 4X, stainless steel"], ["NEMA 3R", "NEMA 12", "NEMA 1"]),
    ("conductor material", "All internal power conductors shall be copper.", ["copper", "stranded copper"], ["aluminum", "copper-clad aluminum"]),
    ("exterior finish", "All exterior steel shall carry a polyester powder coat of not less than 3 mils.", ["polyester powder coat, 3.5 mils", "polyester powder coat, 3 mils"], ["single-coat enamel, 1.5 mils", "polyester powder coat, 2 mils"]),
    ("warranty", "Every item furnished shall carry a manufacturer warranty of not less than {n} years.", ["{n} years", "{n1} years"], ["{d} years", "{d1} years"]),
    ("electrical listing", "All control panels shall be UL 508A listed.", ["UL 508A listed", "UL 508A listed panel"], ["CE marked only", "UL 61010 listed only"]),
    ("fasteners", "All fasteners shall be Type 316 stainless steel.", ["Type 316 stainless steel", "316 stainless"], ["zinc-plated carbon steel", "Type 304 stainless steel"]),
    ("seismic qualification", "All equipment shall be seismically qualified to IBC 2021 with component importance factor 1.5.", ["IBC 2021, Ip = 1.5", "IBC 2021 qualified, Ip 1.5"], ["IBC 2021, Ip = 1.0", "not seismically qualified"]),
    ("maximum ambient rating", "All equipment shall operate at ambient temperatures up to {t} deg F.", ["{t} deg F", "{t1} deg F"], ["{td} deg F", "{td1} deg F"]),
]


def norm(s):
    return re.sub(r"\s+", " ", s).strip()


def fnum(v, nd):
    return f"{v:.{nd}f}"


def quant(v, nd):
    return round(v, nd)


def cmp_ok(v, S, d):
    return v >= S if d == "min" else v <= S


def mk_val(rng, S, d, ok, nd, lo_m, hi_m, exact=0.0):
    """Value on the compliant (ok) or deviating side of S; exact = chance of landing exactly on S when ok."""
    if ok and rng.random() < exact:
        return S
    step = 10 ** -nd
    for _ in range(40):
        m = rng.uniform(lo_m, hi_m)
        sign = (1 if d == "min" else -1) * (1 if ok else -1)
        v = quant(S * (1 + sign * m), nd)
        if cmp_ok(v, S, d) == ok and v != S:
            return v
        lo_m, hi_m = lo_m * 1.3 + step, hi_m * 1.3 + step
    return quant(S + (1 if d == "min" else -1) * (1 if ok else -1) * step * 3, nd)


def phrase(rng, d, S, u, nd):
    v = f"{fnum(S, nd)} {u}"
    return rng.choice([f"shall be not less than {v}", f"shall be at least {v}", f"minimum {v}"] if d == "min"
                      else [f"shall not exceed {v}", f"shall be no more than {v}", f"maximum {v}"])


def cap(s):
    return s[0].upper() + s[1:]


class Spec:
    """Collects the text blocks of one spec section by zone; rows register where their quotes sit."""

    def __init__(self, topic, gov):
        self.topic, self.gov = topic, gov
        self.notes, self.sel, self.p2, self.tab, self.fn, self.refs = [], [], [], [], [], []
        self.add = {1: [], 2: []}
        self.n2 = [0, 0]

    def para_id(self):
        self.n2[1] += 1
        if self.n2[1] > 26:
            self.n2[0] += 1
            self.n2[1] = 1
        return f"2.{self.n2[0] + 2}.{chr(64 + self.n2[1])}"


def build_row(rng, spec, kind, ok, label, noun, ctx):
    """Return the gold row skeleton: spec quote, evidence list, submittal text, trap kind, status."""
    r = {"kind": kind, "status": "complies" if ok else "deviates", "label": label, "evidence": []}
    q = ctx["qty"]
    name, u, alt, fac, lo, hi, nd, d = q
    S = quant(rng.uniform(lo, hi), nd)
    sub_u = u
    pid = spec.para_id()
    if kind == "plain":
        sent = f"{cap(label)} {phrase(rng, d, S, u, nd)}."
        spec.p2.append((pid, sent)); r["spec_quote"] = sent
        v = mk_val(rng, S, d, ok, nd, 0.0, 0.03, 0.2) if ok and rng.random() < 0.3 else mk_val(rng, S, d, ok, nd, 0.06, 0.25, 0.1)
        r["sub"] = f"{fnum(v, nd)} {u}"
    elif kind == "min_max":
        sent = f"{cap(label)} {phrase(rng, d, S, u, nd)}."
        spec.p2.append((pid, sent)); r["spec_quote"] = sent
        # submittal states a range; the end that matters decides
        w = mk_val(rng, S, d, ok, nd, 0.01, 0.04, 0.25)
        inner = mk_val(rng, S, d, True, nd, 0.05, 0.12)
        a, b = sorted([w, inner])
        r["sub"] = f"{fnum(a, nd)} to {fnum(b, nd)} {u}"
    elif kind == "unit":
        if not alt:
            return None
        sent = f"{cap(label)} {phrase(rng, d, S, u, nd)}."
        spec.p2.append((pid, sent)); r["spec_quote"] = sent
        for _ in range(30):
            v = mk_val(rng, S, d, ok, nd, 0.05, 0.14)
            a = round(v * fac, 1 if v * fac < 100 else 0)
            if cmp_ok(a / fac, S, d) == ok and abs(a / fac - S) / S > 0.025:
                break
        r["sub"] = f"{fnum(a, 1 if v * fac < 100 else 0)} {alt}"
    elif kind == "general_note":
        g = ctx["gn"]
        gl, tmpl, okt, badt = g
        n = rng.randint(2, 10); t = rng.choice([104, 113, 122, 131]); sub = dict(n=n, n1=n + 1, d=max(1, n - rng.randint(1, 2)), t=t, t1=t + 9, td=t - rng.choice([9, 18]), td1=t - 27)
        sub["d1"] = max(0, sub["d"] - 1)
        if sub["d"] >= n:
            sub["d"] = n - 1; sub["d1"] = max(0, n - 2)
        sent = tmpl.format(**sub)
        spec.notes.append(sent); r["spec_quote"] = sent
        r["sub"] = rng.choice(okt if ok else badt).format(**sub)
        r["label"] = f"{noun} {gl}"
    elif kind == "cross_reference":
        tid = f"2.10.{len(spec.refs) + 1}"
        tsent = f"{tid} {cap(label)} for this item {phrase(rng, d, S, u, nd)}."
        spec.refs.append(tsent); r["spec_quote"] = tsent
        hop = rng.random() < 0.35
        if hop:
            mid = f"2.9.{len(spec.refs)}{chr(96 + len(spec.refs))}"
            m = f"{mid} {cap(label)}: values as stated in Paragraph {tid}."
            spec.refs.append(m)
            ref = f"{cap(label)}: refer to Paragraph {mid}."
            r["evidence"] += [m]
        else:
            ref = f"{cap(label)}: as required by Paragraph {tid}."
        spec.p2.append((pid, ref)); r["evidence"].insert(0, ref)
        v = mk_val(rng, S, d, ok, nd, 0.0, 0.03, 0.2) if ok and rng.random() < 0.3 else mk_val(rng, S, d, ok, nd, 0.06, 0.25, 0.1)
        r["sub"] = f"{fnum(v, nd)} {u}"
    elif kind == "addendum":
        base = f"{cap(label)} {phrase(rng, d, S, u, nd)}."
        spec.p2.append((pid, base)); r["evidence"].append(base)
        step = 1 if d == "min" else -1
        Y = quant(S * (1 + step * rng.uniform(0.10, 0.22)), nd)
        va = rng.choice(["v1", "v2", "v3"])
        old_v = f"{fnum(S, nd)} {u}"; y_v = f"{fnum(Y, nd)} {u}"
        item1 = f"Paragraph {pid} ({label}): delete the value {old_v} and substitute {y_v}."
        spec.add[1].append(item1)
        if va == "v1":
            r["spec_quote"] = item1; fin = Y
            v = mk_val(rng, Y, d, ok, nd, 0.0, 0.03, 0.2) if ok else mk_val(rng, S, d, True, nd, 0.0, 0.03, 0.0)
            if not ok and cmp_ok(v, Y, d):
                v = mk_val(rng, Y, d, False, nd, 0.02, 0.08)
        else:
            if va == "v2":  # tighter again
                Z = quant(Y * (1 + step * rng.uniform(0.08, 0.16)), nd)
            else:  # relaxed between base and Y
                Z = quant(S + (Y - S) * rng.uniform(0.35, 0.6), nd)
            item2 = f"Paragraph {pid} ({label}): delete the value {y_v} stated in Addendum No. 1 and substitute {fnum(Z, nd)} {u}."
            spec.add[2].append(item2); r["spec_quote"] = item2; r["evidence"].append(item1)
            if va == "v2":
                v = mk_val(rng, Z, d, ok, nd, 0.0, 0.03, 0.2) if ok else mk_val(rng, Y, d, True, nd, 0.0, 0.02, 0.0)
                if not ok and cmp_ok(v, Z, d):
                    v = mk_val(rng, Z, d, False, nd, 0.02, 0.06)
            else:  # relaxed: meets Z but not Y, compliant; deviating = below Z (e.g. meets only the base)
                if ok:
                    v = mk_val(rng, Z, d, True, nd, 0.0, 0.03, 0.3)
                    if cmp_ok(v, Y, d):  # keep the supersession visible: land between Z and Y
                        v = Z
                else:
                    v = mk_val(rng, Z, d, False, nd, 0.02, 0.08)
            r["status"] = ("complies" if cmp_ok(v, Z if va != "v1" else Y, d) else "deviates")
        if va == "v1":
            r["status"] = "complies" if cmp_ok(v, Y, d) else "deviates"
        r["sub"] = f"{fnum(v, nd)} {u}"
    elif kind == "spec_footnote":
        mk = ctx["fn_mark"]
        decoy = ok and rng.random() < 0.3
        row = f"{cap(label)}|{phrase(rng, d, S, u, nd)}|({mk})"
        spec.tab.append(row); r["evidence"].append(row)
        if decoy:
            fn = f"({mk}) Rated in accordance with the test standard named in Part 1 of this Section."
            r["spec_quote"] = row.replace("|", " ")
            v = mk_val(rng, S, d, True, nd, 0.0, 0.06, 0.2)
            spec.fn.append(fn); r["evidence"] = [fn]
            r["sub"] = f"{fnum(v, nd)} {u}"
        else:
            Y = quant(S * (1 + (1 if d == "min" else -1) * rng.uniform(0.10, 0.22)), nd)
            fn = f"({mk}) For this Project the {label} {phrase(rng, d, Y, u, nd).replace('shall be ', 'shall be ')}; this supersedes the tabulated value."
            spec.fn.append(fn); r["spec_quote"] = fn
            v = mk_val(rng, Y, d, ok, nd, 0.0, 0.03, 0.2) if ok else mk_val(rng, S, d, True, nd, 0.0, 0.03, 0.0)
            if not ok and cmp_ok(v, Y, d):
                v = mk_val(rng, Y, d, False, nd, 0.02, 0.08)
            r["status"] = "complies" if cmp_ok(v, Y, d) else "deviates"
            r["sub"] = f"{fnum(v, nd)} {u}"
    elif kind == "table_vs_text":
        strict = quant(S * (1 + (1 if d == "min" else -1) * rng.uniform(0.10, 0.22)), nd)
        loose = S
        if fnum(strict, nd) == fnum(loose, nd):
            return None  # rounding collapsed the two values; retry with another quantity
        # D: governing value is the strict one, submittal meets only the loose one. C: governing is the loose one.
        gov_val, other = (strict, loose) if not ok else (loose, strict)
        text_v, tab_v = (gov_val, other) if spec.gov == "text" else (other, gov_val)
        tsent = f"{cap(label)} {phrase(rng, d, text_v, u, nd)}."
        trow = f"{cap(label)}|{phrase(rng, d, tab_v, u, nd)}|"
        spec.p2.append((pid, tsent)); spec.tab.append(trow)
        gq = tsent if spec.gov == "text" else trow.replace("|", " ").strip()
        oq = trow.replace("|", " ").strip() if spec.gov == "text" else tsent
        r["spec_quote"] = gq; r["evidence"].append(oq)
        v = mk_val(rng, loose, d, True, nd, 0.0, 0.03, 0.2) if True else None
        if not ok:  # meets the loose value but not the strict one
            v = loose if cmp_ok(loose, strict, d) is False else v
            v = mk_val(rng, loose, d, True, nd, 0.0, 0.02, 0.4)
            if cmp_ok(v, strict, d):
                v = loose
        r["status"] = "complies" if cmp_ok(v, gov_val, d) else "deviates"
        r["sub"] = f"{fnum(v, nd)} {u}"
    elif kind == "unselected_option":
        on, (va, vb) = ctx["opt"]
        r["label"] = f"{noun} {on}"
        sent = f"{cap(r['label'])}: [Option A: {va}] [Option B: {vb}]; the option selected for this Project is given in Paragraph 1.4."
        sel = f"Paragraph {pid} ({r['label']}): Option {'B' if True else 'A'} ({vb}) is selected."
        spec.p2.append((pid, sent)); spec.sel.append(sel)
        r["spec_quote"] = sel; r["evidence"].append(sent)
        r["sub"] = (rng.choice([vb, f"{vb}, no alternates"]) if ok else rng.choice([va, f"{va} (standard unit)"]))
    else:
        raise ValueError(kind)
    return r


def styles():
    base = ParagraphStyle("b", fontName="Helvetica", fontSize=9.5, leading=12.5, spaceAfter=4)
    return base, ParagraphStyle("h", parent=base, fontName="Helvetica-Bold", fontSize=11, spaceBefore=6, spaceAfter=5), \
        ParagraphStyle("t", parent=base, fontName="Helvetica-Bold", fontSize=14, spaceAfter=8)


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def make_pdf(path, flow, title, total_hint=0):
    def deco(c, d):
        c.setFont("Helvetica", 7.5); c.setFillColor(colors.HexColor("#5C584F"))
        c.drawString(54, 30, f"{STAMP}  |  {title}")
        c.drawRightString(letter[0] - 54, 30, f"Page {d.page}")
        c.setFillColor(colors.black)
    doc = BaseDocTemplate(str(path), pagesize=letter, leftMargin=54, rightMargin=54, topMargin=54, bottomMargin=54, title=title)
    doc.addPageTemplates([PageTemplate(id="p", frames=[Frame(54, 48, letter[0] - 108, letter[1] - 100, id="f")], onPage=deco)])
    doc.build(flow)


def tbl(rows, widths, head, bold_head=True):
    t = Table([head] + rows, colWidths=widths)
    t.setStyle(TableStyle([("FONT", (0, 0), (-1, -1), "Helvetica", 8.5), ("FONT", (0, 0), (-1, 0), "Helvetica-Bold", 8.5),
                           ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#8F8879")), ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#E3E7EE")),
                           ("VALIGN", (0, 0), (-1, -1), "MIDDLE")]))
    return t


def spec_flow(spec, sec, project, title):
    b, h, t = styles()
    P = lambda s, st=b: Paragraph(esc(s), st)  # noqa: E731
    f = [P(f"SECTION {sec} - {spec.topic['title'].upper()}", t), P(f"Project: {project}", b), P("PART 1 - GENERAL", h),
         P("1.1 SUMMARY. This Section covers the equipment named in its title, furnished complete with accessories for the Project."),
         P("1.2 PRECEDENCE. Where the text of Part 2 and Table 2.9 state different values for the same item, the " + ("text" if spec.gov == "text" else "table") + " governs. Addenda supersede the base Section and any earlier Addendum where they conflict."),
         P("1.3 GENERAL NOTES", h)]
    f += [P(f"{chr(65 + i)}. {s}") for i, s in enumerate(spec.notes)]
    f += [P("1.4 PROJECT OPTION SELECTIONS", h)] + [P(s) for s in spec.sel]
    f += [PageBreak(), P("PART 2 - PRODUCTS", h), P("2.1 EQUIPMENT REQUIREMENTS", h)]
    f += [P(f"{pid} {s}") for pid, s in spec.p2]
    f += [PageBreak(), P("2.9 TABLE 2.9 - SCHEDULED PERFORMANCE", h)]
    if spec.tab:
        f.append(tbl([r.split("|") for r in spec.tab], [220, 230, 54], ["Item", "Requirement", "Note"]))
    f += [Spacer(1, 6)] + [P(s) for s in spec.fn]
    if spec.refs:
        f += [P("2.10 REFERENCED RATINGS", h)] + [P(s) for s in spec.refs]
    for k in (1, 2):
        if spec.add[k]:
            f += [PageBreak(), P(f"ADDENDUM NO. {k} - issued {['6 May', '24 May'][k - 1]} for this Section", t),
                  P("The items below revise the Section named above and supersede the base Section and any earlier Addendum.")]
            f += [P(f"Item {i + 1}. {s}") for i, s in enumerate(spec.add[k])]
    return f


def sub_flow(rows, maker, model, project, sec, topic, n):
    b, h, t = styles()
    P = lambda s, st=b: Paragraph(esc(s), st)  # noqa: E731
    f = [P(f"SUBMITTAL {n:02d} - PRODUCT DATA", t), P(f"Project: {project}", b), P(f"Specification Section: {sec} - {topic}", b),
         P(f"Manufacturer: {maker}", b), P(f"Model: {model}", b), P("Transmittal: product data for review. All values below are as shipped."),
         P("Prepared by the manufacturer's applications group. Data sheets referenced in the remarks column are available on request."), PageBreak()]
    for pg in range(0, len(rows), 7):
        f.append(P("PERFORMANCE AND CONSTRUCTION DATA", h))
        f.append(tbl([[f"{pg + i + 1}", r["sub_label"], r["sub"], f"DS-{100 + (pg + i) * 7 % 90}"] for i, r in enumerate(rows[pg:pg + 7])],
                     [34, 240, 170, 60], ["Ref", "Parameter", "Submitted value", "Remarks"]))
        f.append(PageBreak())
    f.append(P("MANUFACTURER STATEMENT", h)); f.append(P("The undersigned confirms that the data above describes the product offered. Signed by the applications manager."))
    return f


def page_texts(path):
    with pdfplumber.open(path) as p:
        return [norm(pg.extract_text() or "") for pg in p.pages]


def find_page(texts, quote):
    q = norm(quote)
    return [i + 1 for i, t in enumerate(texts) if q in t]


def shadow(img, rng):
    a = np.asarray(img, dtype=np.float32)
    h, w = a.shape
    yy, xx = np.mgrid[0:h, 0:w]
    ang = rng.uniform(0, 2 * np.pi)
    g = (xx / w - 0.5) * np.cos(ang) + (yy / h - 0.5) * np.sin(ang)
    mult = 1 - rng.uniform(0.15, 0.4) * np.clip(g * 2 + 0.3, 0, 1)
    cx, cy, r = rng.uniform(0.2, 0.8) * w, rng.uniform(0.2, 0.8) * h, rng.uniform(0.12, 0.3) * w
    blob = np.exp(-(((xx - cx) ** 2 + (yy - cy) ** 2) / (2 * r * r)))
    mult *= 1 - rng.uniform(0.0, 0.3) * blob
    return Image.fromarray(np.clip(a * mult, 0, 255).astype(np.uint8))


def scan_pdf(src, dst, pages, rng, dpi=200):
    """Rebuild src with the given 1-based pages replaced by photo-style scans (rotation, tilt, noise, blur, shadow)."""
    pdf = pdfium.PdfDocument(str(src))
    imgs, kept = [], []
    for n in pages:
        im = pdf[n - 1].render(scale=dpi / 72.0, grayscale=True).to_pil()
        rot = int(rng.choice([0, 0, 0, 0, 0, 0, 180, 90, 270]))
        out = scan_page(im, rot, float(rng.uniform(-2.0, 2.0)), float(rng.uniform(5, 13)), float(rng.uniform(0.6, 1.1)), rng)
        out = shadow(out, rng)
        imgs.append(out); kept.append((n, rot))
    buf = io.BytesIO()
    imgs[0].save(buf, "PDF", resolution=float(dpi), save_all=True, append_images=imgs[1:])
    buf.seek(0)
    sc = pdfium.PdfDocument(buf)
    new = pdfium.PdfDocument.new()
    idx = {n: i for i, (n, _) in enumerate(kept)}
    for n in range(1, len(pdf) + 1):
        if n in idx:
            new.import_pages(sc, [idx[n]])
        else:
            new.import_pages(pdf, [n - 1])
    new.save(str(dst))
    return dict(kept)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pools", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--seed", type=int); ap.add_argument("--keep-vector", action="store_true")
    a = ap.parse_args()
    pools = json.loads(Path(a.pools).read_text())
    seed = a.seed if a.seed is not None else pools["seed"]
    rng = random.Random(seed); nrng = np.random.default_rng(seed)
    out = Path(a.out); (out / "docs").mkdir(parents=True, exist_ok=True); (out / "gold").mkdir(exist_ok=True)
    tmpd = out / "_vector"; tmpd.mkdir(exist_ok=True)
    KINDS = ["plain", "general_note", "cross_reference", "addendum", "spec_footnote", "table_vs_text", "unit", "min_max", "unselected_option"]
    W = {"plain": 3, "min_max": 2, "unit": 2, "general_note": 2, "cross_reference": 2, "addendum": 2, "spec_footnote": 2, "table_vs_text": 2, "unselected_option": 2}
    nsub, ndev, nrows = pools["n_submittals"], pools["n_dev"], pools["n_rows"]
    topics, makers = pools["topics"], pools["makers"]
    gold = {"requirements": [], "submittal_pairs": [], "complete_gold": [], "set": pools["set"]}
    meta, pg_stats, dev_slot = [], {"pages": 0, "scanned": 0}, 0
    for i in range(nsub):
        topic = topics[i % len(topics)]
        maker = makers[(i * 5 + i // len(topics)) % len(makers)]
        model = f"{pools['model_prefix']}-{rng.randint(1000, 9899)}{rng.choice('ABCDEFGH')}"
        project = rng.choice(pools["projects"])
        spec = Spec(topic, rng.choice(["table", "text"]))
        devs = [KINDS[(dev_slot + j) % 9] for j in range(ndev)]; dev_slot += ndev
        while True:
            comp = rng.choices(list(W), weights=list(W.values()), k=nrows - ndev)
            allk = devs + comp
            if allk.count("general_note") <= 6 and allk.count("unselected_option") <= 5 and max(allk.count(k) for k in KINDS) <= 9:
                break
        plan = [(k, False) for k in devs] + [(k, True) for k in comp]
        rng.shuffle(plan)
        nouns = topic["nouns"][:]; qpool = [(n, q) for n in nouns for q in QTY]; rng.shuffle(qpool)
        gns, opts = rng.sample(GN, len(GN)), rng.sample(OPTS, len(OPTS))
        marks = iter("123456789")
        rows = []
        for k, ok in plan:
            for _try in range(20):
                noun, q = qpool.pop()
                if k == "unit" and not q[2]:
                    qpool.insert(0, (noun, q)); continue
                ctx = {"qty": q, "fn_mark": None}
                if k == "general_note":
                    if not gns:
                        break
                    ctx["gn"] = gns.pop()
                if k == "unselected_option":
                    if not opts:
                        break
                    ctx["opt"] = opts.pop()
                if k == "spec_footnote":
                    ctx["fn_mark"] = next(marks)
                snap = (list(spec.notes), list(spec.sel), list(spec.p2), list(spec.tab), list(spec.fn), list(spec.refs), {x: list(y) for x, y in spec.add.items()}, list(spec.n2))
                r = build_row(rng, spec, k, ok, f"{noun} {q[0]}", noun, ctx)
                if r:
                    break
            if not r:
                sys.exit(f"submittal {i}: could not build a {k} row")
            r["sub_label"] = r.get("label") if k in ("general_note", "unselected_option") else f"{noun} {q[0]}"
            rows.append(r)
        # trim marks/refs consistency: unused markers are fine
        sec = topic["sec"]; sd, sb = f"{pools['set']}-s{i + 1:02d}-spec", f"{pools['set']}-s{i + 1:02d}-submittal"
        sub_rows = rows[:]; rng.shuffle(sub_rows)
        make_pdf(tmpd / f"{sd}.pdf", spec_flow(spec, sec, project, topic["title"]), f"{sec} {topic['title']}")
        make_pdf(tmpd / f"{sb}.pdf", sub_flow(sub_rows, maker, model, project, sec, topic["title"], i + 1), f"Submittal {i + 1:02d} {maker}")
        st, sbt = page_texts(tmpd / f"{sd}.pdf"), page_texts(tmpd / f"{sb}.pdf")
        # scan plan: submittal fully scanned on 40% of items; spec fully scanned on 20%, addendum pages only on another 20%
        sc_sub = (i % 5) in (0, 2, 3)
        sc_spec = "all" if (i % 5) == 1 else ("tail" if (i % 5) == 3 else "none")
        if sc_spec == "all" and sc_sub:
            sc_spec = "none"
        add_pages = [j + 1 for j, t in enumerate(st) if "ADDENDUM NO." in t]
        spec_scan = list(range(1, len(st) + 1)) if sc_spec == "all" else (add_pages if sc_spec == "tail" else [])
        sub_scan = list(range(2, len(sbt) + 1)) if sc_sub else []
        for src, pages, dst, tag in ((sd, spec_scan, out / "docs" / f"{sd}.pdf", 1), (sb, sub_scan, out / "docs" / f"{sb}.pdf", 2)):
            if pages:
                scan_pdf(tmpd / f"{src}.pdf", dst, pages, np.random.default_rng(seed * 7 + i * 10 + tag))
            else:
                dst.write_bytes((tmpd / f"{src}.pdf").read_bytes())
        pg_stats["pages"] += len(st) + len(sbt); pg_stats["scanned"] += len(spec_scan) + len(sub_scan)
        for n, r in enumerate(rows):
            sp = find_page(st, r["spec_quote"]); sbp = find_page(sbt, r["sub_label"] + " " + r["sub"])
            if len(sp) != 1 or len(sbp) != 1:
                sys.exit(f"{sd}: quote not found exactly once on a page: {r['kind']} {r['spec_quote'][:60]!r} sp={sp} sub={sbp} {r['sub_label']!r} {r['sub']!r}")
            ev = []
            for e in r["evidence"]:
                e = e.replace("|", " ").strip()
                ep = find_page(st, e)
                if len(ep) != 1:
                    sys.exit(f"{sd}: evidence quote not found: {e[:60]!r} {ep}")
                ev.append({"page": ep[0], "quote": e})
            rid = f"W-{pools['set']}-{i + 1:02d}-{n + 1:02d}"
            subq = f"{r['sub_label']} {r['sub']}"
            scanned = sp[0] in spec_scan or sbp[0] in sub_scan or any(e["page"] in spec_scan for e in ev)
            row = {"spec_doc": sd, "submittal_doc": sb, "requirement_id": rid, "requirement_text": r["spec_quote"], "status": r["status"],
                   "spec_quote": r["spec_quote"], "submittal_quote": subq, "spec_page": sp[0], "submittal_page": sbp[0],
                   "evidence": ev, "trap": r["kind"], "scanned": bool(scanned), "maker": maker, "topic_sec": sec}
            gold["complete_gold"].append(row); gold["submittal_pairs"].append(row)
            gold["requirements"].append({"doc": sd, "quote": r["spec_quote"], "sources": [{"page": sp[0], "quote": r["spec_quote"]}] + ev, "id": rid, "trap": r["kind"]})
        meta.append({"i": i + 1, "sec": sec, "maker": maker, "model": model, "spec_pages": len(st), "sub_pages": len(sbt), "spec_scan": sc_spec, "sub_scan": sc_sub})
    (out / "gold" / "gold.json").write_text(json.dumps(gold, indent=1) + "\n")
    (out / "gold" / "meta.json").write_text(json.dumps(meta, indent=1) + "\n")
    if not a.keep_vector:
        for p in tmpd.glob("*.pdf"):
            p.unlink()
        tmpd.rmdir()
    rows = gold["complete_gold"]
    cnt = {k: [sum(r["trap"] == k for r in rows), sum(r["trap"] == k and r["status"] == "deviates" for r in rows)] for k in KINDS}
    print(json.dumps({"set": pools["set"], "rows": len(rows), "deviations": sum(r["status"] == "deviates" for r in rows),
                      "scanned_page_share": round(pg_stats["scanned"] / pg_stats["pages"], 3), "pages": pg_stats["pages"],
                      "scanned_rows": sum(r["scanned"] for r in rows), "kind[rows,dev]": cnt}))


if __name__ == "__main__":
    main()
