#!/usr/bin/env python3
"""Make image-only "scanned" copies of PDF pages for the OCR tests (Wave 25A).

Each page is rendered, turned (right-angle rotation plus a small tilt), given speckle noise and a
light blur, and saved as an image-only PDF (no text layer). Deterministic for a given seed.

  make_scanned_fixtures.py IN.pdf OUT.pdf [--pages 1,2] [--rotate 0,90] [--tilt 1.5]
                           [--noise 18] [--blur 0.6] [--dpi 200] [--seed 7]
--bad makes a deliberately unreadable copy (low dpi, heavy noise and blur) for the fail-closed test.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pypdfium2
from PIL import Image, ImageFilter


def scan_page(img: Image.Image, rotate: int, tilt: float, noise: float, blur: float,
              rng: np.random.Generator) -> Image.Image:
    im = img.convert("L")
    if tilt:
        im = im.rotate(tilt, expand=True, fillcolor=255)
    if rotate:
        im = im.rotate(-rotate, expand=True, fillcolor=255)  # clockwise, like a page fed sideways
    arr = np.asarray(im, dtype=np.float32)
    if noise:
        arr = arr + rng.normal(0, noise, arr.shape)
        speck = rng.random(arr.shape) < 0.002
        arr[speck] = 0
    im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    if blur:
        im = im.filter(ImageFilter.GaussianBlur(blur))
    return im


def make(src: Path, out: Path, pages: list[int] | None, rotations: list[int], tilt: float,
         noise: float, blur: float, dpi: int, seed: int) -> list[int]:
    rng = np.random.default_rng(seed)
    pdf = pypdfium2.PdfDocument(str(src))
    nums = pages or list(range(1, len(pdf) + 1))
    imgs = []
    for i, n in enumerate(nums):
        img = pdf[n - 1].render(scale=dpi / 72.0, grayscale=True).to_pil()
        rot = rotations[i % len(rotations)] if rotations else 0
        t = tilt if i % 2 == 0 else -tilt
        imgs.append(scan_page(img, rot, t, noise, blur, rng))
    pdf.close()
    out.parent.mkdir(parents=True, exist_ok=True)
    imgs[0].save(out, "PDF", resolution=float(dpi), save_all=True, append_images=imgs[1:])
    return nums


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("out")
    ap.add_argument("--pages", default="")
    ap.add_argument("--rotate", default="0")
    ap.add_argument("--tilt", type=float, default=1.5)
    ap.add_argument("--noise", type=float, default=18)
    ap.add_argument("--blur", type=float, default=0.6)
    ap.add_argument("--dpi", type=int, default=200)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--bad", action="store_true")
    a = ap.parse_args()
    if a.bad:
        a.dpi, a.noise, a.blur, a.tilt = 60, 90, 2.0, 0
    pages = [int(x) for x in a.pages.split(",") if x]
    rots = [int(x) for x in a.rotate.split(",") if x]
    nums = make(Path(a.src), Path(a.out), pages, rots, a.tilt, a.noise, a.blur, a.dpi, a.seed)
    print(f"{a.out}: {len(nums)} scanned page(s) from {a.src} {nums}")


if __name__ == "__main__":
    main()
