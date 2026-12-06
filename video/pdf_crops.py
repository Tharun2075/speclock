#!/usr/bin/env python3
"""Render highlighted crops of the source PDFs for the film (run with the project .venv)."""
import json, sys
from pathlib import Path
import pypdfium2 as pdfium
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "video/shots/src"
DOCS = ROOT / "examples/docs"
SPEC = DOCS / "r12-s08-spec.pdf"
SUB = DOCS / "r12-s08-submittal.pdf"
BIDS = DOCS
S = 8  # render scale, px per pt
HL = (205, 209, 117, 150)  # BRAND highlight #CDD175

# name: (pdf, page, fragments to highlight, extra pt above, extra pt below)
CROPS = {
    "spec-wt": (SPEC, 2, ["operating weight shall not exceed 2748 lb"], 14, 14),
    "sub-wt": (SUB, 4, ["weather module operating weight 3092 lb"], 14, 14),
    "spec-pr": (SPEC, 3, ["design pressure shall be at least 160 psi"], 14, 14),
    "sub-pr": (SUB, 2, ["rain sensor input design pressure 134 psi"], 14, 14),
    "spec-col": (SPEC, 1, ["Paragraph 2.2.I"], 14, 14),
    "sub-col": (SUB, 3, ["housing colour RAL 7035"], 14, 14),
    "spec-amp": (SPEC, 2, ["no more than 78 A"], 14, 14),
    "sub-amp": (SUB, 4, ["full-load current -3 A"], 14, 14),
    "bid-arith": (BIDS / "sample-ups.pdf", 2, ["Battery cabinet"], 40, 40),
    "bid-excl": (BIDS / "example-power.pdf", 1, ["start-up and commissioning by others"], 14, 14),
}


OUT.mkdir(parents=True, exist_ok=True)


def crop(name, pdf, pno, frags, up, down):
    doc = pdfium.PdfDocument(str(pdf))
    page = doc[pno - 1]
    W, H = page.get_size()
    tp = page.get_textpage()
    rects = []
    for fr in frags:
        se = tp.search(fr, match_case=False)
        hit = se.get_next()
        if not hit:
            sys.exit(f"{name}: '{fr}' not found on page {pno}")
        i, n = hit
        for k in range(tp.count_rects(i, n)):
            rects.append(tp.get_rect(k))
    img = page.render(scale=S).to_pil().convert("RGBA")
    ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    for l, b, r, t in rects:
        d.rectangle([l * S - 6, (H - t) * S - 6, r * S + 6, (H - b) * S + 6], fill=HL)
    img = Image.alpha_composite(img, ov).convert("RGB")
    top = max(t for l, b, r, t in rects) + up
    bot = min(b for l, b, r, t in rects) - down
    # find text column bounds from all chars on the page
    xs = [tp.get_charbox(c) for c in range(tp.count_chars())]
    left = max(0, min(x[0] for x in xs) - 10)
    right = min(W, max(x[2] for x in xs) + 10)
    box = (int(left * S), int((H - top) * S), int(right * S), int((H - bot) * S))
    img.crop(box).save(OUT / f"{name}.png")
    print(name, box, f"{(right-left):.0f}x{(top-bot):.0f} pt")


for k, v in CROPS.items():
    crop(k, *v)
