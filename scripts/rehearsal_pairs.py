#!/usr/bin/env python3
"""W27A: fresh synthetic spec + submittal pairs (never in any dev or sealed set) for a judge-like rehearsal.

Three pairs, values and deviations drawn from --seed so each rehearsal gets PDFs the pipeline has never seen:
  native  - switchboard spec + submittal, text layer
  scanned - CRAH spec + submittal, both image-only, rotated 90/180/270, tilted, noisy
  photo   - generator spec (text layer) + submittal shot "by phone": perspective, shadow, blur, JPEG
Every requirement is answered in the submittal (no genuine 'missing'); gold.json lists the expected status.
Usage: make_fresh_pairs.py OUT_DIR --seed N --repo CLONE
"""
from __future__ import annotations

import argparse
import io
import json
import random
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer

# (key, spec sentence, complying submittal sentence, deviating submittal sentence)
SWB = ("26 24 13", "SWITCHBOARDS", "Switchboard SWB-{n}", [
    ("ul891", "Switchboards shall be listed and labeled to UL 891.",
     "Switchboard is listed and labeled to UL 891.", "Switchboard is built to IEC 61439-2; no UL 891 listing is offered."),
    ("volt", "Rated system voltage shall be 480Y/277 V, 3-phase, 4-wire, 60 Hz.",
     "System voltage: 480Y/277 V, 3-phase, 4-wire, 60 Hz.", "System voltage: 208Y/120 V, 3-phase, 4-wire, 60 Hz."),
    ("bus", "Main bus shall be rated not less than 4000 A continuous.",
     "Main bus rating: 4000 A continuous.", "Main bus rating: 3200 A continuous."),
    ("sccr", "Short-circuit current rating shall be not less than 65 kA symmetrical at 480 V.",
     "Short-circuit current rating: 65 kA symmetrical at 480 V.", "Short-circuit current rating: 42 kA symmetrical at 480 V."),
    ("busmat", "Bus bars shall be tin-plated copper.",
     "Bus bar material: tin-plated copper.", "Bus bar material: aluminum."),
    ("encl", "Enclosure shall be NEMA 1 general purpose, front accessible.",
     "Enclosure: NEMA 1 general purpose, front accessible.", "Enclosure: NEMA 1 general purpose, front and rear accessible only."),
    ("trip", "Main breaker shall have an electronic trip unit with LSIG functions.",
     "Main breaker trip unit: electronic, LSIG functions.", "Main breaker trip unit: thermal-magnetic, fixed trip."),
    ("spd", "Provide an integral surge protective device rated 200 kA per phase, listed to UL 1449 4th Edition.",
     "Integral surge protective device: 200 kA per phase, UL 1449 4th Edition.", "Integral surge protective device: 100 kA per phase, UL 1449 3rd Edition."),
    ("paint", "Exterior finish shall be ANSI 61 light gray.",
     "Exterior finish: ANSI 61 light gray.", "Exterior finish: ANSI 49 medium gray."),
    ("ir", "Provide infrared inspection windows at each main bus connection.",
     "Infrared inspection windows provided at each main bus connection.", "Infrared inspection windows: not provided."),
])
CRAH = ("23 81 23", "COMPUTER ROOM AIR HANDLERS", "Computer Room Air Handler CRAH-{n}", [
    ("cap", "Net sensible cooling capacity shall be not less than 150 kW at 35 C return air.",
     "Net sensible cooling capacity: 150 kW at 35 C return air.", "Net sensible cooling capacity: 120 kW at 35 C return air."),
    ("ul1995", "Units shall be listed to UL 1995.",
     "Unit is listed to UL 1995.", "Unit is listed to UL 60335-2-40 only."),
    ("fan", "Supply fans shall be EC plug fans with variable speed control.",
     "Supply fans: EC plug fans, variable speed.", "Supply fans: belt-driven centrifugal, constant speed."),
    ("filt", "Filters shall be MERV 13, 100 mm deep.",
     "Filters: MERV 13, 100 mm deep.", "Filters: MERV 8, 50 mm deep."),
    ("volt", "Unit power supply shall be 460 V, 3-phase, 60 Hz.",
     "Power supply: 460 V, 3-phase, 60 Hz.", "Power supply: 208 V, 3-phase, 60 Hz."),
    ("sound", "Sound pressure level shall not exceed 72 dBA at 2 m.",
     "Sound pressure level: 70 dBA at 2 m.", "Sound pressure level: 79 dBA at 2 m."),
    ("ctl", "Controls shall communicate over BACnet/IP.",
     "Controls protocol: BACnet/IP.", "Controls protocol: Modbus RTU only."),
    ("coil", "Chilled water coil shall be copper tube with aluminum fins, rated 1724 kPa.",
     "Chilled water coil: copper tube, aluminum fins, 1724 kPa.", "Chilled water coil: copper tube, aluminum fins, 1034 kPa."),
])
GEN = ("26 32 13", "ENGINE GENERATORS", "Diesel Generator Set GEN-{n}", [
    ("kw", "Generator set shall be rated not less than 2000 kW standby at 0.8 power factor.",
     "Standby rating: 2000 kW at 0.8 power factor.", "Standby rating: 1750 kW at 0.8 power factor."),
    ("ul2200", "Generator set shall be listed to UL 2200.",
     "Generator set is listed to UL 2200.", "Generator set: UL 2200 listing not offered."),
    ("epa", "Engine shall be EPA Tier 2 certified for emergency stationary use.",
     "Engine: EPA Tier 2 certified, emergency stationary.", "Engine: EPA Tier 1 certified."),
    ("volt", "Output shall be 480Y/277 V, 3-phase, 60 Hz.",
     "Output: 480Y/277 V, 3-phase, 60 Hz.", "Output: 600 V, 3-phase, 60 Hz."),
    ("tank", "Provide a sub-base fuel tank sized for 24 hours at full load.",
     "Sub-base fuel tank: 24 hours at full load.", "Sub-base fuel tank: 8 hours at full load."),
    ("sound", "Sound level shall not exceed 75 dBA at 7 m.",
     "Sound level: 74 dBA at 7 m.", "Sound level: 85 dBA at 7 m."),
    ("iso", "Transient performance shall meet ISO 8528-5 class G3.",
     "Transient performance: ISO 8528-5 class G3.", "Transient performance: ISO 8528-5 class G2."),
    ("heat", "Provide a thermostatically controlled jacket water heater.",
     "Jacket water heater: thermostatically controlled.", "Jacket water heater: not included."),
])


def build_pdf(path: Path, title: str, blocks: list[tuple[str, list[str]]], per_page: int) -> None:
    ss = getSampleStyleSheet()
    story = [Paragraph(title, ss["Title"])]
    n = 0
    for head, lines in blocks:
        story += [Spacer(1, 8), Paragraph(head, ss["Heading2"])]
        for ln in lines:
            story.append(Paragraph(ln, ss["BodyText"]))
            n += 1
            if per_page and n % per_page == 0:
                story.append(PageBreak())
    SimpleDocTemplate(str(path), pagesize=letter).build(story)


def pair(out: Path, name: str, spec_def, rng: random.Random, n_dev: int) -> dict:
    num, sect, item, rows = spec_def
    devs = set(rng.sample([r[0] for r in rows], n_dev))
    tag = rng.randint(100, 999)
    spec_lines = [f"{chr(65 + i)}. {r[1]}" for i, r in enumerate(rows)]
    build_pdf(out / f"{name}-spec.pdf", f"SECTION {num} {sect} (synthetic W27A test spec {tag})", [
        ("PART 1 GENERAL", ["1.1 SUMMARY. This section covers the equipment named in the title. Submit product data "
                            "showing compliance with each requirement in Part 2."]),
        ("PART 2 PRODUCTS", ["2.1 EQUIPMENT"] + spec_lines),
        ("PART 3 EXECUTION", ["3.1 Install per manufacturer's instructions. Field test before energizing."]),
    ], per_page=6)
    sub_lines = [r[3] if r[0] in devs else r[2] for r in rows]
    rng.shuffle(sub_lines)
    build_pdf(out / f"{name}-submittal.pdf", f"PRODUCT DATA SUBMITTAL: {item.format(n=tag)} (fictional vendor)", [
        ("Submittal for spec section " + num, ["Submitted by Example Equipment Co. (fictional). "
                                                  "Technical data follows."]),
        ("Technical data", sub_lines),
    ], per_page=5)
    return {r[0]: {"expected": "deviates" if r[0] in devs else "complies", "spec": r[1],
                   "submittal": r[3] if r[0] in devs else r[2]} for r in rows}


def photo(src: Path, dst: Path, seed: int) -> None:
    """Phone-photo-like copy: 150 dpi, perspective, uneven shadow, blur, JPEG, noise. Image-only PDF."""
    import pypdfium2
    rs = np.random.default_rng(seed)
    pdf = pypdfium2.PdfDocument(str(src))
    imgs = []
    for i in range(len(pdf)):
        im = pdf[i].render(scale=150 / 72).to_pil().convert("L")
        w, h = im.size
        pad = int(0.06 * w)
        canvas = Image.new("L", (w + 2 * pad, h + 2 * pad), 120)  # desk around the sheet
        canvas.paste(im, (pad, pad))
        W, H = canvas.size
        d = 0.035 * W
        # perspective: top edge narrower than bottom (phone held at a slight angle)
        # PIL QUAD corner order: upper-left, lower-left, lower-right, upper-right (source coordinates)
        quad = (d, rs.uniform(0, d / 2), 0, H - rs.uniform(0, d / 2), W, H, W - d * 0.6, 0)
        im = canvas.transform((W, H), Image.QUAD, quad, resample=Image.BICUBIC, fillcolor=110)
        im = im.rotate(rs.uniform(-2.5, 2.5), expand=False, fillcolor=110)
        arr = np.asarray(im, dtype=np.float32)
        yy, xx = np.mgrid[0:H, 0:W]
        shade = 0.55 + 0.45 * np.clip((xx / W) * 0.7 + (yy / H) * 0.5, 0, 1)  # dark top-left corner
        arr = arr * shade + rs.normal(0, 7, arr.shape)
        im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.1))
        buf = io.BytesIO()
        im.save(buf, "JPEG", quality=55)
        imgs.append(Image.open(io.BytesIO(buf.getvalue())).convert("L"))
    pdf.close()
    imgs[0].save(dst, "PDF", resolution=150.0, save_all=True, append_images=imgs[1:])


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--repo", required=True)
    a = ap.parse_args()
    sys.path.insert(0, str(Path(a.repo) / "scripts"))
    from make_scanned_fixtures import make
    out = Path(a.out)
    (out / "src").mkdir(parents=True, exist_ok=True)
    rng = random.Random(a.seed)
    gold = {"native": pair(out, "native", SWB, rng, 3)}
    gold["scanned"] = pair(out / "src", "scanned", CRAH, rng, 3)
    make(out / "src/scanned-spec.pdf", out / "scanned-spec.pdf", None, [90, 0, 270, 180], 1.5, 16, 0.6, 200, seed=a.seed)
    make(out / "src/scanned-submittal.pdf", out / "scanned-submittal.pdf", None, [270, 180, 90], 2.0, 20, 0.7, 200,
         seed=a.seed + 1)
    gold["photo"] = pair(out, "photo", GEN, rng, 3)
    (out / "photo-submittal.pdf").rename(out / "src/photo-submittal.pdf")
    photo(out / "src/photo-submittal.pdf", out / "photo-submittal.pdf", a.seed + 2)
    (out / "gold.json").write_text(json.dumps(gold, indent=2))
    print(json.dumps({k: sorted(x for x, v in g.items() if v["expected"] == "deviates") for k, g in gold.items()}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
