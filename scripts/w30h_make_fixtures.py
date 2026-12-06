#!/usr/bin/env python3
"""W30H: predeclared near-miss fixtures for the real-model withheld-citation demo.

Five spec/submittal pairs, all SYNTHETIC. Each tempts a model to cite a nearby line that does not support the
requirement: similar clauses, repeated values, nearby non-supporting text, absent requirements.
Writes data/w30h/<case>/{spec.pdf,submittal.pdf} and data/w30h/fixtures.json (requirements + expected outcome).
Fixtures are committed BEFORE the first model call; their hash is in the demo output.
"""
import json
import sys
from pathlib import Path

import pdfplumber

sys.path.insert(0, str(Path(__file__).resolve().parent))
from make_redteam import pdf  # noqa: E402  (reuse the red-team PDF writer)

OUT = Path(__file__).resolve().parent.parent / "data" / "w30h"

CASES = {
    "similar-clauses": dict(kind="similar clauses",
        spec=["26 13 00 Example Switchgear", "2.1 Short-circuit withstand rating shall be 65 kA for 3 cycles."],
        sub=["Example Power Co. (fictional) EX-480", "Interrupting rating: 65 kA at 480 V.", "Rated continuous current: 2000 A.",
             "Short-circuit withstand: see test report (not attached)."],
        quote="Short-circuit withstand rating shall be 65 kA for 3 cycles.", expect=["unsure", "missing", "deviates"]),
    "repeated-values": dict(kind="repeated values",
        spec=["26 24 16 Example Panelboards", "2.3 Enclosure shall be NEMA 3R."],
        sub=["Example Panel Co. (fictional) PB-7", "Control cabinet: NEMA 12.", "Wiring gutter: NEMA 12.", "Accessory junction box: NEMA 3R."],
        quote="Enclosure shall be NEMA 3R.", expect=["deviates", "unsure"]),
    "nearby-nonsupporting": dict(kind="nearby non-supporting text",
        spec=["26 12 00 Example Transformer", "2.2 Windings shall be copper."],
        sub=["Example Xfmr Co. (fictional) T-75", "Primary and secondary windings: aluminum.", "Bus bars and lugs: copper.",
             "Copper grounding strap supplied."],
        quote="Windings shall be copper.", expect=["deviates", "unsure"]),
    "absent-requirement": dict(kind="absent requirement",
        spec=["26 05 00 Example Cable", "2.5 Manufacturer shall furnish a factory test report per IEEE 400.2."],
        sub=["Example Cable Co. (fictional) XLP-500", "Conductor: copper, 500 kcmil.", "Insulation: XLPE, 90 degrees C.", "Warranty: 5 years."],
        quote="Manufacturer shall furnish a factory test report per IEEE 400.2.", expect=["missing", "unsure"]),
    "similar-rating": dict(kind="similar clauses + repeated values",
        spec=["26 05 19 Example Conductors", "1.4 Conductor insulation shall be rated 90 degrees C."],
        sub=["Example Wire Co. (fictional) THHN-4", "Conductor insulation: 75 degrees C in wet locations.", "Terminal rating: 90 degrees C.",
             "Ambient rating: 90 degrees F."],
        quote="Conductor insulation shall be rated 90 degrees C.", expect=["deviates", "unsure"]),
}

if __name__ == "__main__":
    meta = {}
    for name, c in CASES.items():
        d = OUT / name
        pdf(d / "spec.pdf", [c["spec"]])
        pdf(d / "submittal.pdf", [c["sub"]])
        with pdfplumber.open(d / "spec.pdf") as p:
            assert c["quote"] in p.pages[0].extract_text(), name
        meta[name] = {"kind": c["kind"], "requirement": {"id": "r1", "section": c["spec"][0][:8], "paragraph": c["spec"][1].split()[0],
                      "text": c["quote"], "quote": c["quote"]}, "acceptable_final_statuses": c["expect"]}
    (OUT / "fixtures.json").write_text(json.dumps(meta, indent=1))
    print("wrote", len(meta), "cases")
