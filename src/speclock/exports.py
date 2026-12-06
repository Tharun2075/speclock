"""Spreadsheet-safe CSV and a self-contained HTML report for SpecLock outputs.

CSV cells that are text and start with = + - @ tab or CR are prefixed with a single quote so a
spreadsheet never runs them as a formula (OWASP CSV injection). Numbers are written as numbers.
Colours are the BRAND.lock light tokens; no external fonts, scripts or images.
"""
from __future__ import annotations

import csv
import html
import io
from typing import Any, Iterable, Mapping

_RISKY = ("=", "+", "-", "@", "\t", "\r")


def csv_safe(v: Any) -> Any:
    if isinstance(v, str) and v.startswith(_RISKY):
        return "'" + v
    return v


def to_csv(header: list[str], rows: Iterable[Iterable[Any]]) -> str:
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow([csv_safe(h) for h in header])
    for r in rows:
        w.writerow([csv_safe(c) for c in r])
    return buf.getvalue()


def _split(f: Mapping, spec_doc: str | None) -> tuple[list, list]:
    src = f.get("sources") or []
    spec = [s for s in src if s["doc"] == spec_doc] if spec_doc else src[:1]
    sub = [s for s in src if s not in spec]
    return spec, sub


def findings_csv(findings: list[Mapping], spec_doc: str | None = None) -> str:
    rows = []
    for f in findings:
        spec, sub = _split(f, spec_doc)
        rows.append([f["requirement_id"], f["status"], f["confidence"], f["reason"],
                     spec[0]["page"] if spec else "", spec[0]["quote"] if spec else "",
                     sub[0]["page"] if sub else "", sub[0]["quote"] if sub else "",
                     (f.get("handoff") or {}).get("reason", ""),
                     (f.get("item_group") or {}).get("item_id", ""),
                     " | ".join(f"p{c['page']}: {c['quote']}" for c in (f.get("item_group") or {}).get("also_conflicts_with", []))])
    return to_csv(["requirement_id", "status", "confidence", "reason", "spec_page", "spec_quote",
                   "submittal_page", "submittal_quote", "handoff", "item_id", "also_conflicts_with"], rows)


def bid_csv(result: Mapping) -> str:
    rows = []
    for m in result["matrix"]:
        s = m["sources"][0]
        rows.append([m["bidder"], m["scope_item"], m["included"], m.get("price"), m.get("gap_price"),
                     m.get("condition") or "", s["doc"], s["page"], s["quote"]])
    return to_csv(["bidder", "scope_item", "included", "price", "gap_price_estimate", "condition",
                   "doc", "page", "quote"], rows)


_CSS = """:root{--bg:#F7F5EF;--surface:#FCFBF7;--ink:#14120F;--muted:#5C584F;--line:#8F8879;--accent:#3B4A63;--tint:#E3E7EE;--highlight:#CDD175;--success:#2F6B3E;--warn:#855A00;--error:#A3302A}
@media (prefers-color-scheme:dark){:root{--bg:#13110E;--surface:#1E1B17;--ink:#F3F0E8;--muted:#A9A397;--line:#6B655A;--accent:#C2CDE0;--tint:#252C38;--success:#7FC08E;--warn:#D9AE5C;--error:#F08C80}}
body{background:var(--bg);color:var(--ink);font:15px/1.5 Geist,system-ui,sans-serif;margin:0;padding:32px;max-width:1100px}
h1,h2{font-family:'Instrument Serif',Georgia,serif;font-weight:400;color:var(--accent)}h1{font-size:34px;margin:0 0 4px}
.meta{color:var(--muted);margin:0 0 24px}table{border-collapse:collapse;width:100%;background:var(--surface);margin:12px 0 28px}
th,td{border:1px solid var(--line);padding:6px 8px;vertical-align:top;text-align:left}th{background:var(--tint)}
q,.quote{font-family:'Geist Mono',ui-monospace,monospace;font-size:13px;display:block;border-left:3px solid var(--highlight);padding-left:8px}
.pg{color:var(--muted);font-size:13px}.s{font-weight:600;white-space:nowrap}.complies{color:var(--success)}.deviates,.missing{color:var(--error)}
.unsure{color:var(--warn)}.withheld{background:var(--tint);border-left:4px solid var(--warn);padding:4px 8px;margin-top:4px}
.est{color:var(--warn)}.num{text-align:right;white-space:nowrap}"""


def _e(x: Any) -> str:
    return html.escape("" if x is None else str(x))


def _cite(s: Mapping) -> str:
    return f'<span class="quote">&ldquo;{_e(s["quote"])}&rdquo;</span><span class="pg">{_e(s["doc"])}, page {_e(s["page"])}</span>'


def report_html(title: str, subtitle: str, findings: list[Mapping], leveling: Mapping | None = None,
                withheld: list[Mapping] | None = None) -> str:
    """withheld: [{requirement_id, dropped_quotes:[{page, quote, why}], note}] shown beside the findings."""
    wh = {w["requirement_id"]: w for w in (withheld or [])}
    out = [f"<!doctype html><html lang='en'><meta charset='utf-8'><title>{_e(title)}</title><style>{_CSS}</style><body>",
           f"<h1>{_e(title)}</h1><p class='meta'>{_e(subtitle)}</p><h2>Compliance findings</h2>",
           "<table><tr><th>Requirement</th><th>Status</th><th>Why</th><th>Citations (exact quote, page)</th></tr>"]
    for f in findings:
        cites = "".join(_cite(s) for s in f["sources"])
        w = wh.get(f["requirement_id"])
        if w:
            dq = "".join(f'<span class="quote">&ldquo;{_e(d["quote"])}&rdquo;</span><span class="pg">page {_e(d["page"])}: {_e(d["why"])}</span>'
                         for d in w["dropped_quotes"])
            cites += f'<div class="withheld"><b>Citation withheld.</b> {_e(w.get("note", ""))}{dq}</div>'
        ig = f.get("item_group") or {}
        if ig.get("role") == "primary":  # one submittal line rated by several paragraphs: siblings are listed, every row stays below
            if ig.get("also_conflicts_with"):
                cites += '<div class="pg"><b>Also conflicts with:</b></div>' + "".join(_cite(c) for c in ig["also_conflicts_with"])
            if ig.get("agrees_with"):
                cites += '<div class="pg"><b>Another paragraph rates this line complies:</b></div>' + "".join(_cite(c) for c in ig["agrees_with"])
        elif ig.get("role") == "sibling":
            cites += f'<div class="pg">Same submittal line as {_e(ig["primary"])} (item {_e(ig["item_id"])}).</div>'
        if f.get("handoff"):
            cites += f'<div class="pg">Hand-off to {_e(f["handoff"]["to"])}: {_e(f["handoff"]["reason"])}</div>'
        out.append(f"<tr><td>{_e(f['requirement_id'])}</td><td class='s {_e(f['status'])}'>{_e(f['status'])}"
                   f"<br><span class='pg'>conf {f['confidence']:.2f}</span></td><td>{_e(f['reason'])}</td><td>{cites}</td></tr>")
    out.append("</table>")
    if leveling:
        out.append("<h2>Bid leveling</h2><table><tr><th>Bidder</th><th class='num'>Stated total</th><th class='num'>Corrected total</th>"
                   "<th class='num'>Gap estimate</th><th class='num'>Leveled total</th></tr>")
        for t in leveling["totals"]:
            n = lambda v: "" if v is None else f"{v:,.2f}"
            out.append(f"<tr><td>{_e(t['bidder'])}</td><td class='num'>{n(t['stated_total'])}</td><td class='num'>{n(t['corrected_total'])}</td>"
                       f"<td class='num est'>{n(t['gap_estimate'])}</td><td class='num'>{n(t['leveled_total'])}</td></tr>")
        out.append("</table><table><tr><th>Bidder</th><th>Issue</th><th>Citation</th></tr>")
        for i in leveling["issues"]:
            out.append(f"<tr><td>{_e(i['bidder'])}</td><td><b>{_e(i['kind'])}</b>: {_e(i['reason'])}</td>"
                       f"<td>{''.join(_cite(s) for s in i['sources'])}</td></tr>")
        out.append("</table><p class='meta'>Gap amounts are estimates (median of the other bids), not quotes. "
                   "Award needs human approval.</p>")
    out.append("</body></html>")
    return "".join(out)
