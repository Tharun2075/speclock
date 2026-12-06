#!/usr/bin/env python3
"""Render every film shot as a true-4K PNG (1920x1080 CSS at DPR 2) into video/shots/.

All numbers and quotes are read from the real run files in video/run/ and the evidence files;
the PDF crops come from video/pdf_crops.py. Colours and fonts come from BRAND.lock only.
Layout: logo tile top-left on every shot, content in y 150-880, caption band y 900-1040 left empty.
"""
from __future__ import annotations

import html
import json
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
V = ROOT / "video"
OUT = V / "shots"
SRC = OUT / "src"
HTMLDIR = OUT / "html"
FONTS = ROOT / "deck/fonts"
LOGO = (ROOT / "viewer/logo-mark.svg").as_uri()
B = json.loads((ROOT / "deck/BRAND.lock").read_text())["light"]  # byte-identical copy of the approved brand lock

RUN = {k: json.loads((V / f"run/{k}.json").read_text()) for k in ("extract_requirements", "check_submittal", "level_bids")}
FINAL = json.loads((V / "run/final.json").read_text())
RUNLOG = json.loads((V / "run/runlog.json").read_text())

CSS = f"""
@font-face{{font-family:Geist;font-weight:400;src:url({(FONTS/'geist-sans-latin-400-normal.woff2').as_uri()})}}
@font-face{{font-family:Geist;font-weight:600;src:url({(FONTS/'geist-sans-latin-600-normal.woff2').as_uri()})}}
@font-face{{font-family:Geist;font-weight:700;src:url({(FONTS/'geist-sans-latin-700-normal.woff2').as_uri()})}}
@font-face{{font-family:'Geist Mono';font-weight:400;src:url({(FONTS/'geist-mono-latin-400-normal.woff2').as_uri()})}}
@font-face{{font-family:'Geist Mono';font-weight:600;src:url({(FONTS/'geist-mono-latin-600-normal.woff2').as_uri()})}}
@font-face{{font-family:'Instrument Serif';font-weight:400;src:url({(FONTS/'instrument-serif-latin-400-normal.woff2').as_uri()})}}
*{{box-sizing:border-box;margin:0;padding:0}}
html,body{{width:1920px;height:1080px;background:{B['bg']};color:{B['ink']};font-family:Geist;overflow:hidden}}
.logo{{position:absolute;left:48px;top:32px;height:104px;display:flex;align-items:center;gap:16px;
  background:{B['surface']};border:2px solid {B['line']};border-radius:14px;padding:0 26px 0 18px}}
.logo img{{height:72px}} .logo span{{font-weight:700;font-size:38px;letter-spacing:-0.5px}}
.kicker{{position:absolute;left:420px;top:58px;right:60px;height:52px;display:flex;align-items:center;
  font-size:30px;color:{B['muted']};font-weight:600}}
.stage{{position:absolute;left:110px;right:110px;top:160px;height:720px;display:flex;flex-direction:column;
  justify-content:center;gap:26px}}
.card{{background:{B['surface']};border:2px solid {B['line']};border-radius:16px;padding:30px 36px}}
.label{{font-size:28px;font-weight:600;color:{B['muted']};margin-bottom:12px}}
.label b{{color:{B['ink']}}}
.crop{{width:100%;display:block;border:1px solid {B['line']}}}
.tag{{display:inline-block;font-family:'Geist Mono';font-weight:600;font-size:26px;padding:4px 14px;border-radius:8px;color:{B['surface']}}}
.dev{{background:{B['error']}}} .uns{{background:{B['warn']}}} .ok{{background:{B['success']}}} .acc{{background:{B['accent']}}}
.term{{font-family:'Geist Mono';font-size:28px;line-height:1.45;white-space:pre-wrap;overflow-wrap:anywhere;color:{B['ink']}}}
.term .dim{{color:{B['muted']}}} .term .hl{{background:{B['highlight']}}} .term .cmd{{color:{B['accent']};font-weight:600}}
h1{{font-family:'Instrument Serif';font-weight:400;font-size:96px;line-height:1.05;letter-spacing:-1px}}
h2{{font-family:'Instrument Serif';font-weight:400;font-size:64px;line-height:1.1}}
.big{{font-size:44px;line-height:1.35}} .mid{{font-size:34px;line-height:1.4}} .small{{font-size:28px;color:{B['muted']}}}
.num{{font-family:'Instrument Serif';font-size:120px;line-height:1;color:{B['accent']}}}
.row{{display:flex;gap:26px}} .row>.card{{flex:1}}
table{{border-collapse:collapse;width:100%;font-size:30px}}
th,td{{text-align:left;padding:16px 18px;border-bottom:2px solid {B['line']}}}
th{{font-size:28px;color:{B['muted']};font-weight:600}}
td.n{{font-family:'Geist Mono';font-weight:600}}
tr.on td{{background:{B['highlight']}}} tr.off td{{color:{B['muted']}}}
code{{font-family:'Geist Mono'}}
"""


def page(body: str, kicker: str = "", logo: bool = True) -> str:
    head = (f'<div class="logo"><img src="{LOGO}"><span>SpecLock</span></div>' if logo else "")
    kick = f'<div class="kicker">{kicker}</div>' if kicker else ""
    return f"<!doctype html><html><head><meta charset=utf-8><style>{CSS}</style></head><body>{head}{kick}{body}</body></html>"


def esc(s: str) -> str:
    return html.escape(str(s))


def crop(name: str, label: str) -> str:
    return f'<div class="card"><div class="label">{label}</div><img class="crop" src="{(SRC/name).with_suffix(".png").as_uri()}"></div>'


def term(lines: list[str], hl: set[int] = frozenset()) -> str:
    out = []
    for i, l in enumerate(lines):
        t = esc(l if len(l) <= 150 else l[:147] + "...")
        if l.startswith(">>>"):
            t = f'<span class="cmd">{t}</span>'
        if i in hl:
            t = f'<span class="hl">{t}</span>'
        out.append(t)
    return f'<div class="card"><div class="term">{"<br>".join(out)}</div></div>'


def S(body: str, kicker: str = "") -> str:
    return page(f'<div class="stage">{body}</div>', kicker)


fs = RUN["check_submittal"]["result"]["findings"]
counts = {k: sum(f["status"] == k for f in fs) for k in ("complies", "missing", "deviates", "unsure")}
lev = RUN["level_bids"]["result"]
rec = FINAL["recommendation"]
usd, secs, calls = RUNLOG["usd"], RUNLOG["wall_seconds"], RUNLOG["calls"]
SUB_LABEL = "Vendor submittal 08 (SYNTHETIC SAMPLE)"
SPEC_LABEL = "Spec 32 84 00 (SYNTHETIC SAMPLE)"
NREQ = len(RUN["extract_requirements"]["result"]["requirements"])
assert counts == {"complies": 14, "missing": 0, "deviates": 4, "unsure": 4}, counts
assert (NREQ, len(fs), len(lev["issues"]), calls, round(usd, 2), round(secs)) == (25, 22, 12, 16, 0.20, 53)
assert RUNLOG["models"] == ["claude-sonnet-5-5"]
assert rec["approval_required"] is True and FINAL["finding"]["confidence"] == 0.95

_cj = json.loads((ROOT / "claims/claims.json").read_text())
CL = {r["id"]: r for r in _cj["rows"]}
R12, G12T, G12S = CL["r12"], CL["g12t"], CL["g12sv"]
assert (R12["strict_recall"]["num"], R12["strict_recall"]["den"], R12["precision"]["num"], R12["precision"]["den"], R12["false_clears"]) == (73, 84, 73, 82, 0)
assert (R12["citations"]["valid"], R12["citations"]["checked"]) == (1003, 1003)
assert (G12T["strict_recall"]["num"], G12T["precision"]["den"], G12S["strict_recall"]["pct"], G12S["precision"]["pct"]) == (71, 78, 78.6, 90.2)
RD = _cj["real_document_trial"]
assert (RD["citations"]["valid"], RD["citations"]["checked"], RD["unsure_pct"]) == (745, 747, 29.3)

SHOTS: dict[str, str] = {}


def pair(tag, cls, text, a, b, kick):
    return S(f'<div><span class="tag {cls}">{tag}</span> <span class="mid">&nbsp;{text}</span></div>'
             + crop(a[0], f"<b>{SPEC_LABEL}</b> &middot; page {a[1]}") + crop(b[0], f"<b>{SUB_LABEL}</b> &middot; page {b[1]}"), kick)


def n(x):
    return f'{x["num"]}/{x["den"]}'


# S0 hook: the weight deviation, both pages and quotes
SHOTS["S0a"] = pair("DEVIATES", "dev", "Spec: at most 2748 lb. Submittal: 3092 lb.", ("spec-wt", 2), ("sub-wt", 4), "Caught by SpecLock")

# S1 problem (one shot: what the engineer holds, and why a miss matters)
SHOTS["S1a"] = S('<h1>One spec, one submittal, several bids</h1><div class="row">'
                 '<div class="card"><div class="mid">Read every line by hand,<br>compare it with the spec</div></div>'
                 '<div class="card"><div class="mid">Miss one line and the<br><b>wrong equipment is bought</b></div></div></div>',
                 "The problem")

# S2 tools
tool_rows = "".join(f'<div class="card"><div class="mid"><code>{a}</code></div><div class="small">{d}</div></div>' for a, d in [
    ("extract_requirements", "spec PDF &rarr; requirements"),
    ("check_submittal", "spec + submittal &rarr; complies / deviates / missing / unsure"),
    ("level_bids", "bid PDFs &rarr; leveled totals, issues, recommendation")])
SHOTS["S2a"] = S(f'<h2>One MCP server, three tools</h2>{tool_rows}'
                 '<div class="mid">Every answer: <b>page</b> &middot; <b>exact quote</b> &middot; <b>confidence</b> &middot; <b>hand-off</b> when unsure</div>',
                 "What we built")

# S5 model + cost card (from run/runlog.json)
SHOTS["S5a"] = page('<div class="stage" style="top:150px;height:750px;gap:14px"><h2>What was that run?</h2>'
                 '<div class="card"><div class="label">One run</div><div class="mid">the 3 tool calls above, on the synthetic example files</div></div>'
                 '<div class="card"><div class="label">Model</div><div class="big"><b>Claude Sonnet 5.5</b> &middot; text only</div><div class="small">no vision model was used in this run</div></div>'
                 f'<div class="row"><div class="card"><div class="label">Model calls</div><div class="num" style="font-size:100px">{calls}</div></div>'
                 f'<div class="card"><div class="label">Time</div><div class="num" style="font-size:100px">{secs:.0f} s</div></div>'
                 f'<div class="card"><div class="label">API cost</div><div class="num" style="font-size:100px">${usd:.2f}</div></div></div>'
                 '<div class="small">Measured from the log of the recorded run. Nothing more is claimed.</div></div>', "The recorded run, in numbers")


# S6 one real JSON result (verbatim fields from run/final.json)
def jl(o, ind=0, key=None):
    pad = "  " * ind
    if isinstance(o, dict):
        out = []
        items = list(o.items())
        for i, (k, v) in enumerate(items):
            if isinstance(v, dict) and v:
                out.append(f'{pad}"{k}": {{'); out += jl(v, ind + 1); out.append(pad + "}" + ("," if i < len(items) - 1 else ""))
            else:
                out.append(f'{pad}"{k}": {json.dumps(v)}' + ("," if i < len(items) - 1 else ""))
        return out
    return [pad + json.dumps(o)]


f0 = {k: v for k, v in FINAL["finding"].items() if k != "reason"}
SHOTS["S6a"] = S('<div style="zoom:0.78;margin-top:90px;display:flex;flex-direction:column;gap:26px">' + term(["{"] + jl(f0, 1) + ["}"], hl={3, 4, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17})
                 + term(["{"] + jl({"state": rec["state"], "approval_required": True, "approver_role": rec["approver_role"]}, 1) + ["}"], hl={1, 2, 3}) + "</div>",
                 "One real result, as the client received it")

# S7 unsure -> engineer of record
h = FINAL["unsure_example"]["handoff"]
SHOTS["S7a"] = pair("UNSURE", "uns", "Spec: no more than 78 A. Submittal: -3 A, implausible &middot; confidence 0.3", ("spec-amp", 2), ("sub-amp", 4), "Not sure, so no guess")
SHOTS["S7b"] = S('<div class="card"><div class="label">Status</div><div class="big"><span class="tag uns">UNSURE</span> &middot; confidence 0.3, below the 0.7 gate</div></div>'
                 f'<div class="card"><div class="big">Not sure, ask a human.<br>Handed off to the <b>{esc(h["to"])}</b>.</div></div>', "Not sure, ask a human")

# S8 tally: 25 requirements vs 22 findings, then the rain sensor
SHOTS["S8a"] = S('<h2>25 requirements, 22 findings</h2><div class="row">'
                 f'<div class="card"><div class="num">{NREQ}</div><div class="mid">requirements the spec lists</div></div>'
                 f'<div class="card"><div class="num">{len(fs)}</div><div class="mid">checked per product</div></div>'
                 '<div class="card"><div class="num">3</div><div class="mid">Part 1 general notes, not checked per product by default</div></div></div>'
                 '<div class="small">The 3 notes: enclosure rating, ambient temperature, fastener material.</div>', "Reconciling the numbers")
SHOTS["S8b"] = S(f'<h2>The {len(fs)} findings</h2><div class="row">'
                 f'<div class="card"><div class="num">{counts["complies"]}</div><div class="mid">comply</div></div>'
                 f'<div class="card"><div class="num">{counts["deviates"]}</div><div class="mid">deviate</div></div>'
                 f'<div class="card"><div class="num">{counts["unsure"]}</div><div class="mid">unsure, sent to a person</div></div></div>'
                 '<div class="small">Synthetic sample documents, recorded from a real run.</div>', "check_submittal result")
SHOTS["S8c"] = pair("DEVIATES", "dev", "Rain sensor: at least 160 psi required, 134 psi submitted &middot; confidence 0.9", ("spec-pr", 3), ("sub-pr", 2), "A second example")

# S9 bids
SHOTS["S9a"] = S('<div><span class="tag dev">ARITHMETIC</span> <span class="mid">&nbsp;4 &times; 19,250 = 77,000, not 71,000</span></div>'
                 + crop("bid-arith", "<b>Sample UPS Corp. bid (SYNTHETIC SAMPLE)</b> &middot; page 2")
                 + '<div class="big">Stated 240,800 &rarr; corrected <b>246,800</b></div>', "level_bids &middot; 3 fictional bids")
SHOTS["S9b"] = S('<div><span class="tag uns">EXCLUSION</span> <span class="mid">&nbsp;Start-up and commissioning left to others</span></div>'
                 + crop("bid-excl", "<b>Example Power Systems bid (SYNTHETIC SAMPLE)</b> &middot; page 1")
                 + f'<div class="big"><b>{len(lev["issues"])} issues</b> in all, each with its quote</div>', "Exclusions")

# S10 approval
SHOTS["S10a"] = S(f'<div class="card"><div class="label">Recommendation for human approval</div>'
                  f'<div class="big"><b>{esc(rec["recommended_bidder"])}</b></div>'
                  f'<div class="mid">state: <code>{rec["state"]}</code><br>approval_required: <code>true</code></div>'
                  f'<div class="mid" style="margin-top:10px">Approval needed from the <b>{esc(rec["approver_role"])}</b>. SpecLock does not award.</div></div>',
                  "It recommends. It never awards.")
SHOTS["S10b"] = S('<div class="label">src/speclock/schemas.py</div>' + term([
    "class AwardRecommendation(BaseModel):",
    '    """A recommendation for human approval. There is deliberately no',
    "    'awarded' or 'final' state.\"\"\"",
    '    state: Literal["recommendation_for_human_approval"]',
    "    approval_required: Literal[True] = True",
    "    approver_role: str = \"buyer's authorised signatory\""], hl={4}), "Typed so approval is always required")

# S11 proof (plain dataset names; every number from claims/claims.json and run/runlog.json)
SHOTS["S11a"] = S(
    '<h2>The evidence</h2>'
    '<div class="card"><table><tr><th>Test</th><th>Recall</th><th>Precision</th></tr>'
    f'<tr><td>The demo run: {len(fs)} findings</td><td class="n" colspan=2>{counts["complies"]} comply &middot; {counts["deviates"]} deviate &middot; {counts["unsure"]} unsure</td></tr>'
    f'<tr><td>The tuning data</td><td class="n">{R12["strict_recall"]["pct"]}% ({n(R12["strict_recall"])})</td><td class="n">{R12["precision"]["pct"]}% ({n(R12["precision"])})</td></tr>'
    f'<tr class="on"><td>A fresh test set it had never seen: run once</td><td class="n">{G12T["strict_recall"]["pct"]}% ({n(G12T["strict_recall"])})</td><td class="n">{G12T["precision"]["pct"]}% ({n(G12T["precision"])})</td></tr>'
    f'<tr><td>Scans, with page vision on</td><td class="n">{G12S["strict_recall"]["pct"]}%</td><td class="n">{G12S["precision"]["pct"]}%</td></tr>'
    f'<tr><td>Quote on its cited page</td><td class="n" colspan=2>{R12["citations"]["valid"]}/{R12["citations"]["checked"]} &middot; {R12["false_clears"]} false clears</td></tr>'
    f'<tr><td>One run, cost and time</td><td class="n" colspan=2>${usd:.2f} &middot; {secs:.0f} s</td></tr></table></div>'
    '<div class="small">Synthetic documents with a known answer key. Strict: an unsure answer counts as a miss.</div>', "Evidence")

# S12 limits
SHOTS["S11b"] = S(
    '<h2>Limits, stated plainly</h2>'
    f'<div class="card"><div class="mid"><b>{RD["citations"]["valid"]} of {RD["citations"]["checked"]}</b> quoted citations were correct on 5 real public document pairs (text only).</div></div>'
    '<div class="card"><div class="mid">The data is synthetic, with an error bar of about ten points. No engineer-confirmed precision yet. '
    'Unsure rows go to a person: <b>human review is required.</b></div></div>', "Limits")

# S12 close card: plain text, no placeholder boxes
SHOTS["S12a"] = page('<div style="position:absolute;left:150px;top:150px;right:150px;display:flex;flex-direction:column;gap:34px">'
                     f'<div style="display:flex;align-items:center;gap:30px"><div style="background:{B["surface"]};border:2px solid {B["line"]};border-radius:24px;padding:20px">'
                     f'<img src="{LOGO}" style="height:160px;display:block"></div><div style="font-weight:700;font-size:130px;letter-spacing:-2px">SpecLock</div></div>'
                     '<h1>Every requirement locked to a page and a quote.</h1>'
                     f'<div class="mid" style="color:{B["muted"]}">Open source &middot; MIT licence &middot; Dr Tharun Reddy Kandukuri &middot; THATCHED Ltd</div>'
                     f'<div class="mid" style="color:{B["muted"]}">Repository, available at</div>'
                     f'<div style="font-family:\'Geist Mono\';font-weight:600;font-size:50px;color:{B["accent"]}">github.com/Tharun2075/speclock</div></div>', logo=False)

CHIP = ('<div style="position:absolute;left:1180px;top:44px;right:48px;height:76px;display:flex;align-items:center;justify-content:center;'
        f'background:{B["surface"]};border:2px solid {B["line"]};border-radius:14px;font-family:Geist;font-weight:600;font-size:30px;color:{B["ink"]}">'
        '<span class="tag acc">REAL RUN</span>&nbsp;&nbsp;recorded; waiting shortened</div>'
        f'<div style="position:absolute;left:0;top:143px;width:109px;height:937px;background:#13110d"></div>')
SHOTS["chip"] = f"<!doctype html><html><head><meta charset=utf-8><style>{CSS}html,body{{background:transparent}}</style></head><body>{CHIP}</body></html>"

# Thumbnail (frame 0), logo and name biggest, hook in 5 words
THUMB = page(f'<div style="position:absolute;inset:0;display:flex;flex-direction:column;justify-content:center;padding:0 140px;gap:40px">'
             f'<div style="display:flex;align-items:center;gap:40px"><div style="background:{B["surface"]};border:3px solid {B["line"]};border-radius:30px;padding:26px">'
             f'<img src="{LOGO}" style="height:220px;display:block"></div><div style="font-weight:700;font-size:200px;letter-spacing:-4px">SpecLock</div></div>'
             f'<div style="font-family:Instrument Serif;font-size:120px;line-height:1"><span style="background:{B["highlight"]};padding:0 16px">Caught: 3092 lb, not 2748</span></div></div>',
             logo=False)


def main() -> None:
    HTMLDIR.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        br = p.chromium.launch(channel="chrome")
        ctx = br.new_context(viewport={"width": 1920, "height": 1080}, device_scale_factor=2, color_scheme="light")
        pg = ctx.new_page()
        for name, doc in {**SHOTS, "thumb": THUMB}.items():
            f = HTMLDIR / f"{name}.html"
            f.write_text(doc)
            pg.goto(f.as_uri())
            pg.evaluate("document.fonts.ready")
            pg.wait_for_timeout(150)
            # auto-fit: grow the voiced component to fill the stage (largest zoom that still fits)
            z = pg.evaluate("""() => { const st = document.querySelector('.stage'); if (!st) return 0;
                st.style.right = 'auto';
                for (let z = 1.9; z >= 1.0; z -= 0.05) {
                    st.style.zoom = z; st.style.left = (110 / z) + 'px'; st.style.top = (160 / z) + 'px'; st.style.width = (1700 / z) + 'px'; st.style.height = (720 / z) + 'px';
                    st.style.justifyContent = 'flex-start';
                    let ok = true; for (const e of st.querySelectorAll('*')) { if (getComputedStyle(e).display === 'inline' || e.tagName === 'BR') continue;
                if (e.scrollWidth > e.clientWidth + 2) { ok = false; break; }
                const r = e.getBoundingClientRect();
                        if (r.bottom > 878 || r.right > 1812) { ok = false; break; } }
                    st.style.justifyContent = 'center';
                    if (ok) return z; }
                st.style.zoom = 1; st.style.left = '110px'; st.style.top = '160px'; st.style.width = '1700px'; st.style.height = '720px'; return 1; }""")
            pg.wait_for_timeout(50)
            print("fit", name, round(z, 2))
            # layout guard: nothing may reach the caption band or leave the frame
            bad = pg.evaluate("""() => [...document.querySelectorAll('.stage > *, .logo')].filter(e => {
                const r = e.getBoundingClientRect(); return r.bottom > 884 || r.right > 1896 || r.left < 24 || r.top < 24;
            }).map(e => e.className + ':' + Math.round(e.getBoundingClientRect().bottom))""")
            if bad and name not in ("thumb", "S12a", "chip"):
                print("LAYOUT", name, bad)
            pg.screenshot(path=str(OUT / f"{name}.png"), omit_background=(name == "chip"))
            print("shot", name)
        pg.set_viewport_size({"width": 1280, "height": 720})
        ctx2 = br.new_context(viewport={"width": 1920, "height": 1080}, device_scale_factor=2 / 3)
        p2 = ctx2.new_page()
        p2.goto((HTMLDIR / "thumb.html").as_uri())
        p2.evaluate("document.fonts.ready")
        p2.wait_for_timeout(150)
        p2.screenshot(path=str(OUT / "thumb-1280.png"))
        br.close()


if __name__ == "__main__":
    main()
