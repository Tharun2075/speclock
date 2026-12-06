#!/usr/bin/env python3
"""Benchmark runner for the three SpecLock tools (T6 seeded, T7 held-out).

  run_benchmark.py --mode cloud|offline --set seeded|heldout [--limit N]

Writes evidence/<T6|T7>-<mode>.json (metrics only) and evidence/<T6|T7>-<mode>.md
(README table fragment). --set heldout unseals into a private temp dir through
scripts/heldout_seal.py (refuses unless evidence/T6-pass.json exists) and deletes it after.

Pipeline adapter. If src/speclock/pipeline.py exists it must expose
  extract(spec_pdf: str) -> list[Requirement]
  comply(spec_pdf: str, requirements: list[Requirement], submittal_pdf: str) -> list[Finding]
  level(bid_pdfs: list[str], spec_pdf: str | None) -> list[BidLine]
Otherwise the built-in adapter below calls llm.complete_json directly with generic prompts.
"""
from __future__ import annotations

import argparse
import importlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

CONFIDENT = 0.7  # a wrong answer at or above this confidence counts as wrong-but-confident


# ----------------------------------------------------------------------------- scoring (pure)
def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9]+", " ", str(s).lower())).strip()


def _tokens(s: str) -> set[str]:
    return set(_norm(s).split())


def quote_match(a: str, b: str) -> bool:
    """Same passage: one normalised quote contains the other, or token overlap >= 0.6."""
    na, nb = _norm(a), _norm(b)
    if not na or not nb:
        return False
    if na in nb or nb in na:
        return True
    ta, tb = _tokens(a), _tokens(b)
    return len(ta & tb) / max(1, min(len(ta), len(tb))) >= 0.6 and len(ta & tb) >= 4


def _src(x, key, default=None):
    return x.get(key, default) if isinstance(x, dict) else getattr(x, key, default)


def citation_validity(items, index, verify_source) -> dict:
    """Share of cited sources whose quote exists on the cited page (index: {(doc,page): text})."""
    checked = ok = 0
    for it in items:
        for s in _src(it, "sources", []) or []:
            checked += 1
            ok += verify_source(s, index) is None
    return {"sources_checked": checked, "sources_valid": ok, "rate": round(ok / checked, 4) if checked else None}


def score_extraction(pred, gold, labelled_pages=None) -> dict:
    """pred: [Requirement|dict]; gold: [{"quote", ...}]. Recall over gold, precision over pred.
    labelled_pages: pages the gold annotator labelled; when given, precision counts only predictions that cite
    one of them (a hit on an unlabelled page is unknown, not wrong)."""
    def on_labelled(p):
        return labelled_pages is None or any(_src(s, "page") in labelled_pages for s in _src(p, "sources", []) or [])
    pq = [[_src(s, "quote", "") for s in _src(p, "sources", [])] + [_src(p, "text", "")] for p in pred]
    hit_gold = sum(any(quote_match(g["quote"], q) for qs in pq for q in qs) for g in gold)
    scored = [qs for p, qs in zip(pred, pq) if on_labelled(p)]
    hit_pred = sum(any(quote_match(g["quote"], q) for g in gold for q in qs) for qs in scored)
    return {"gold": len(gold), "pred": len(pred), "pred_on_labelled_pages": len(scored),
            "recall": round(hit_gold / len(gold), 4) if gold else None,
            "precision": round(hit_pred / len(scored), 4) if scored else None}


def gold_pages(reqs) -> set:
    """Pages that carry at least one gold label (requirement sources, or a bare 'page' field)."""
    pages = {s.get("page") for r in reqs for s in r.get("sources", []) or []} | {r.get("page") for r in reqs}
    return {p for p in pages if p is not None}


def score_compliance(pred, gold) -> dict:
    """pred: [Finding|dict] with requirement_id/status/confidence/sources; gold: [{"requirement_id"|"submittal_quote", "status"}].
    A gold row is matched by requirement_id, else by a predicted source quote matching the gold quote."""
    # one-to-one alignment: each gold row takes the best-scoring unused prediction
    # (id match > spec quote + submittal quote > spec quote > submittal quote; ties by token overlap)
    def sim(a, b):
        ta, tb = _tokens(a), _tokens(b)
        return len(ta & tb) / max(1, len(ta | tb))

    pairs = []
    for gi, g in enumerate(gold):
        gid, gq = g.get("requirement_id"), g.get("submittal_quote") or g.get("spec_quote") or ""
        gt = g.get("requirement_text") or ""
        for pi, p in enumerate(pred):
            if gid and str(_src(p, "requirement_id")) == str(gid):
                pairs.append((9.0, gi, pi))
                continue
            qs = [_src(s, "quote", "") for s in _src(p, "sources", []) or []]
            hq = gq and any(quote_match(gq, q) for q in qs)
            # requirement-text similarity counts on any quote (the seeded submittals often repeat the
            # spec wording, so a quote may match both the requirement and the submittal line)
            ht = [sim(gt, q) for q in qs if gt and quote_match(gt, q)]
            if ht:
                pairs.append(((2.0 if hq else 1.0) + max(ht), gi, pi))
            elif hq:
                pairs.append((0.5, gi, pi))
    match, used = {}, set()
    for sc, gi, pi in sorted(pairs, reverse=True):
        if gi not in match and pi not in used:
            match[gi] = pred[pi]
            used.add(pi)

    def st_of(p):
        return str(_src(p, "status")).split(".")[-1].lower()
    # deviation precision: of all findings flagged "deviates", the share aligned to a gold "deviates" row.
    # A flagged deviation on a requirement with no gold row counts against precision (strict).
    flagged = sum(st_of(p) == "deviates" for p in pred)
    flag_on_gold = [(g["status"], match[gi]) for gi, g in enumerate(gold) if gi in match and st_of(match[gi]) == "deviates"]
    flag_true = sum(w == "deviates" for w, _ in flag_on_gold)
    by_status = {}
    for gi, g in enumerate(gold):
        b = by_status.setdefault(g["status"], {"gold": 0, "right": 0})
        b["gold"] += 1
        # same rule as `right` below: an "unsure" answer never counts as right, even on a gold "unsure" row
        b["right"] += gi in match and st_of(match[gi]) == g["status"] != "unsure"
    rows = [(g["status"], match.get(gi), (g.get("requirement_text") or "")[:90],
             (g.get("submittal_quote") or "")[:90]) for gi, g in enumerate(gold)]
    n = len(rows)
    right = wrong = wrong_conf = unsure = absent = 0
    dev_gold = sum(r[0] == "deviates" for r in rows)
    dev_hit = dev_pred_right = dev_surfaced = 0
    misses = []
    for want, p, gt, gq in rows:
        if p is None:
            absent += 1
            misses.append({"want": want, "got": None, "gold_text": gt})
            continue
        st = str(_src(p, "status")).split(".")[-1].lower()
        dev_hit += want == "deviates" and st == "deviates"
        # surfaced: the engineer sees it, either as a deviation or as an unsure row that carries a hand-off
        dev_surfaced += want == "deviates" and (st == "deviates" or (st == "unsure" and bool(_src(p, "handoff"))))
        if st != want:
            misses.append({"want": want, "got": st, "id": str(_src(p, "requirement_id")),
                           "reason": str(_src(p, "reason", ""))[:160], "gold_text": gt, "gold_quote": gq,
                           "pred_quote": str(next((_src(x, "quote", "") for x in _src(p, "sources", [])), ""))[:90]})
        if st == "unsure":
            unsure += 1
        elif st == want:
            right += 1
        else:
            wrong += 1
            wrong_conf += float(_src(p, "confidence", 0)) >= CONFIDENT
    return {"gold": n, "accuracy": round(right / n, 4) if n else None, "right": right, "wrong": wrong,
            "wrong_but_confident": wrong_conf, "unsure": unsure, "not_returned": absent,
            "deviation_gold": dev_gold, "deviation_caught": dev_hit,
            "deviation_recall": round(dev_hit / dev_gold, 4) if dev_gold else None,
            "deviation_surfaced": dev_surfaced,
            "surfaced_deviation_recall": round(dev_surfaced / dev_gold, 4) if dev_gold else None,
            "deviation_predicted": flagged, "deviation_flagged_true": flag_true,
            "deviation_flagged_on_gold_rows": len(flag_on_gold),
            "deviation_precision": round(flag_true / flagged, 4) if flagged else None,
            "accuracy_by_status": by_status,
            "misses": misses}


_CONTROL_EXPECT = {"none", "no_issue", "clean", "ok"}


def is_control(t) -> bool:
    """A control row has nothing wrong: it scores as a true negative when left unflagged, never as a trap."""
    return bool(t.get("control")) or str(t.get("expect", "")).lower() in _CONTROL_EXPECT or "control" in str(t.get("type", "")).lower()


def _stem(x) -> str:
    return Path(str(x)).stem.lower()


def _flagged(p) -> bool:
    """Issues are flags; a bid line is a flag only when it is not plainly included."""
    return _src(p, "kind") is not None or (_src(p, "included") not in (None, "included"))


def score_bids(pred, gold_traps) -> dict:
    """A trap is caught when a prediction from the same bid document (when the trap names its doc/file) cites a
    source or condition matching the trap quote, and, when the trap sets `expect`, the prediction's kind (or
    bid-line `included`) equals it. Control rows are true negatives when no flagged prediction cites them."""
    traps = [t for t in gold_traps if not is_control(t)]
    controls = [t for t in gold_traps if is_control(t)]

    def hits(t, flagged_only=False):
        want = t.get("doc") or t.get("file")
        exp = None if is_control(t) else t.get("expect")
        for p in pred:
            if flagged_only and not _flagged(p):
                continue
            if exp and exp not in (_src(p, "kind"), _src(p, "included")):
                continue
            srcs = [s for s in _src(p, "sources", []) or [] if not want or _stem(_src(s, "doc", "")) == _stem(want)]
            if want and not srcs:
                continue
            texts = [_src(s, "quote", "") for s in srcs] + [str(_src(p, "condition") or "")]
            if any(quote_match(t["quote"], x) for x in texts):
                return True
        return False

    caught = sum(hits(t) for t in traps)
    fp = sum(hits(t, flagged_only=True) for t in controls)
    return {"traps": len(traps), "caught": caught, "controls": len(controls), "control_tn": len(controls) - fp,
            "control_fp": fp, "recall": round(caught / len(traps), 4) if traps else None}


# ----------------------------------------------------------------------------- adapter
def _pipeline():
    try:
        return importlib.import_module("speclock.pipeline")
    except ImportError:
        return None


def _pages(pdf: str):
    import pdfplumber
    with pdfplumber.open(pdf) as p:
        return [(i + 1, pg.extract_text() or "") for i, pg in enumerate(p.pages)]


def _chunks(pdf: str, per: int = 5, cap: int = 40):
    pg = _pages(pdf)[:cap]
    for i in range(0, len(pg), per):
        yield "\n\n".join(f"[PAGE {n}]\n{t}" for n, t in pg[i:i + per])


def builtin_extract(spec_pdf: str):
    from pydantic import BaseModel
    from speclock import llm
    from speclock.schemas import Requirement

    class Out(BaseModel):
        requirements: list[Requirement]

    sysm = ("List every 'shall' requirement in the spec text as JSON {\"requirements\":[...]}. Fields: id, section, "
            "paragraph, text, sources:[{doc,page,quote}]. quote must be copied exactly from one page; page from the [PAGE n] marker.")
    out = []
    for chunk in _chunks(spec_pdf):
        o, _ = llm.complete_json(sysm, f"doc={Path(spec_pdf).name}\n\n{chunk}", Out)
        out += o.requirements
    return out


def builtin_comply(spec_pdf: str, reqs, sub_pdf: str):
    from pydantic import BaseModel
    from speclock import llm
    from speclock.schemas import Finding

    class Out(BaseModel):
        findings: list[Finding]

    sysm = ("For each requirement decide complies|deviates|missing|unsure from the submittal text only. Return JSON "
            "{\"findings\":[...]} with requirement_id, status, confidence 0-1, reason, sources:[{doc,page,quote}] citing the spec and the "
            "submittal with exact quotes. Missing or conflicting evidence means unsure.")
    sub = "\n\n".join(f"[PAGE {n}]\n{t}" for n, t in _pages(sub_pdf))
    o, _ = llm.complete_json(sysm, f"submittal doc={Path(sub_pdf).name}\n{sub}\n\nREQUIREMENTS:\n" +
                             json.dumps([{"id": r.id, "text": r.text, "doc": Path(spec_pdf).name,
                                          "page": r.sources[0].page, "quote": r.sources[0].quote} for r in reqs]), Out)
    return o.findings


def builtin_level(bid_pdfs, spec_pdf=None):
    from pydantic import BaseModel
    from speclock import llm
    from speclock.schemas import BidLine

    class Out(BaseModel):
        lines: list[BidLine]

    sysm = ("Read the bid and list every scope item as JSON {\"lines\":[...]}: bidder, scope_item, included "
            "(included|excluded|conditional|not_stated), price, currency, condition, sources:[{doc,page,quote}]. "
            "Include exclusions that appear in footnotes or cover letters, quoted exactly.")
    out = []
    for pdf in bid_pdfs:
        txt = "\n\n".join(f"[PAGE {n}]\n{t}" for n, t in _pages(pdf))
        o, _ = llm.complete_json(sysm, f"doc={Path(pdf).name}\n{txt}", Out)
        out += o.lines
    return out


def tools():
    p = _pipeline()
    if p and all(hasattr(p, n) for n in ("extract", "comply", "level")):
        lv = p.level
        if hasattr(p, "level_full"):
            # flagged issues (exclusions, arithmetic, missing lines) carry their own sources
            def lv(pdfs, spec=None, _f=p.level_full):
                r = _f(pdfs, spec)
                return list(r.matrix) + list(r.issues)
        return p.extract, p.comply, lv, "speclock.pipeline"
    return builtin_extract, builtin_comply, builtin_level, "builtin-adapter"


# ----------------------------------------------------------------------------- datasets
def _index(*pdfs):
    from speclock import citations
    return citations.merge(*[citations.index_pdf(p, Path(p).stem) for p in pdfs])


def cached_extract(ex):
    """Extract each spec once per (pdf, extract prompt, model); reused across tools and rounds."""
    import hashlib
    from speclock import config
    from speclock.schemas import Requirement
    cache = ROOT / ".cache" / "extract"
    prompt = (ROOT / "prompts" / "extract.md")
    mem = {}

    def run(pdf: str):
        h = hashlib.sha256(Path(pdf).read_bytes() + (prompt.read_bytes() if prompt.exists() else b"")
                           + config.MAIN_MODEL.encode() + Path(ROOT / "src/speclock/extract.py").read_bytes()).hexdigest()[:16]
        if h in mem:
            return mem[h]
        f = cache / f"{Path(pdf).stem}-{h}.json"
        if f.exists() and os.environ.get("SPECLOCK_OFFLINE") != "1":
            mem[h] = [Requirement.model_validate(x) for x in json.loads(f.read_text())]
            return mem[h]
        mem[h] = ex(pdf)
        if os.environ.get("SPECLOCK_OFFLINE") != "1":
            cache.mkdir(parents=True, exist_ok=True)
            f.write_text(json.dumps([r.model_dump(mode="json") for r in mem[h]]))
        return mem[h]
    return run


def _trim(pdf):
    """SPECLOCK_BENCH_PAGES="lo-hi": score only that page window of a spec (slow local model). Returns (pdf, lo, hi)."""
    rng = os.environ.get("SPECLOCK_BENCH_PAGES")
    if not rng:
        return pdf, None, None
    import tempfile
    import pypdfium2 as pdfium
    lo, hi = (int(x) for x in rng.split("-"))
    src = pdfium.PdfDocument(str(pdf))
    dst = pdfium.PdfDocument.new()
    dst.import_pages(src, list(range(lo - 1, min(hi, len(src)))))
    out = Path(tempfile.mkdtemp(prefix="speclock-bench-")) / Path(pdf).name
    dst.save(str(out))
    return out, lo, hi


def run_seeded(limit):
    ex, co, lv, _ = tools()
    ex = cached_extract(ex)
    base = ROOT / "data" / "benchmark" / "seeded"
    res = {"extraction": [], "compliance": [], "bids": []}
    cites = []
    for rj in sorted((base / "requirements").glob("*.json"))[:limit]:
        g = json.loads(rj.read_text())
        pdf = ROOT / "data" / "downloads" / f"{g['doc']}.pdf" if not str(g["doc"]).endswith(".pdf") else ROOT / "data" / "downloads" / g["doc"]
        tpdf, lo, hi = _trim(pdf)
        greq = [r for r in g["requirements"] if lo is None or any(lo <= (s.get("page") or 0) <= hi for s in r["sources"][:1])]
        gold = [{"quote": s["quote"]} for r in greq for s in r["sources"][:1]]
        pred = ex(str(tpdf))
        res["extraction"].append(score_extraction(pred, gold, {x - (lo or 1) + 1 for x in gold_pages(greq)}))
        cites.append((pred, _index(tpdf)))
    for sd in sorted((base / "submittals").iterdir())[:limit]:
        g = json.loads((sd / "gold.json").read_text())
        spec = ROOT / "data" / "downloads" / f"ufgs-{g['spec_section'].replace(' ', '-')}.pdf"
        spec, lo, hi = _trim(spec)
        if lo is not None:  # keep only labels whose requirement sits inside the scored window
            win = _norm(" ".join(t for _, t in _pages(str(spec))))
            g["labels"] = [l for l in g["labels"] if _norm(l.get("requirement_text") or "")[:60] in win]
        reqs = ex(str(spec))
        fnd = co(str(spec), reqs, str(sd / g["submittal_file"]))
        if os.environ.get("SPECLOCK_PRED_DUMP"):  # keep predictions so the scorer can be re-run without spend
            dd = Path(os.environ["SPECLOCK_PRED_DUMP"]); dd.mkdir(parents=True, exist_ok=True)
            (dd / f"{sd.name}.json").write_text(json.dumps([x.model_dump(mode="json") if hasattr(x, "model_dump") else x for x in fnd]))
        res["compliance"].append(score_compliance(fnd, g["labels"]))
        cites.append((fnd, _index(spec, sd / g["submittal_file"])))
    only_c = os.environ.get("SPECLOCK_ONLY_COMPLIANCE") == "1"  # compliance-only rerun: skip the bid set to save spend
    for bd in ([] if only_c else sorted((ROOT / "data" / "synthetic" / "bids").iterdir())[:limit]):
        g = json.loads((bd / "gold.json").read_text())
        pdfs = [bd / b["file"] for b in g["bids"]]
        traps = [dict(t, file=b["file"]) for b in g["bids"] for t in b["traps"]]
        spec = bd / g["spec_file"] if g.get("spec_file") else None
        lines = lv([str(p) for p in pdfs], str(spec) if spec else None)
        res["bids"].append(score_bids(lines, traps))
        cites.append((lines, _index(*pdfs)))
    return res, cites


def run_heldout(limit, which="heldout"):
    ex, co, lv, _ = tools()
    ex = cached_extract(ex)
    tmp = tempfile.mkdtemp(prefix="speclock-held-")
    try:
        r = subprocess.run([sys.executable, str(ROOT / "scripts" / "heldout_seal.py"), "unseal", tmp] + (["--set", which] if which in ("heldout2", "heldout3", "heldout4", "heldout5", "heldout6", "heldout7", "heldout8", "heldout9", "final12") else []),
                           capture_output=True, text=True)
        if r.returncode:
            sys.exit(f"unseal refused: {r.stderr.strip()[:200]}")
        h = next(Path(tmp).rglob("gold.json")).parent.parent
        gold = json.loads((h / "gold" / "gold.json").read_text())
        for r in gold["requirements"]:  # set 5 stores the quote only inside sources[0]
            if "quote" not in r and r.get("sources"):
                r["quote"] = r["sources"][0]["quote"]
        res = {"extraction": [], "compliance": [], "bids": []}
        cites = []
        for doc in sorted({r["doc"] for r in gold["requirements"]})[:limit]:
            pdf = h / "docs" / f"{doc}.pdf"
            pred = ex(str(pdf))
            rows = [r for r in gold["requirements"] if r["doc"] == doc]
            res["extraction"].append(score_extraction(pred, rows, gold_pages(rows) or None))
            cites.append((pred, _index(pdf)))
        sp_all = gold["submittal_pairs"]
        pairs = {}
        for it in sp_all:  # every (spec, submittal) pair is run and scored against its own gold rows
            pairs.setdefault((it["spec_doc"], it["submittal_doc"]), []).append(it)
        for (spec_d, sub_d), sp in pairs.items():
            spec, sub = h / "docs" / f"{spec_d}.pdf", h / "docs" / f"{sub_d}.pdf"
            fnd = co(str(spec), ex(str(spec)), str(sub))
            if os.environ.get("SPECLOCK_PRED_DUMP"):
                dd = Path(os.environ["SPECLOCK_PRED_DUMP"]); dd.mkdir(parents=True, exist_ok=True)
                (dd / f"heldout-compliance-{sub_d}.json").write_text(json.dumps([x.model_dump(mode="json") if hasattr(x, "model_dump") else x for x in fnd]))
            # spec_quote plays the seeded requirement_text role; without it a "missing" row (no submittal quote) can never align
            res["compliance"].append(score_compliance(fnd, [{"status": s["status"], "submittal_quote": s.get("submittal_quote", ""),
                                                             "requirement_text": s.get("spec_quote", "")} for s in sp]))
            cites.append((fnd, _index(spec, sub)))
        bids = sorted({t["doc"] for t in gold.get("bid_package") or []})
        if not bids or os.environ.get("SPECLOCK_ONLY_COMPLIANCE") == "1":
            bids = []  # set 3 has no bid package; compliance-only runs skip bids
        lines = [] if not bids else lv([str(h / "docs" / f"{b}.pdf") for b in bids], None)
        if bids:
            res["bids"].append(score_bids(lines, gold["bid_package"]))
            cites.append((lines, _index(*[h / "docs" / f"{b}.pdf" for b in bids])))
        if os.environ.get("SPECLOCK_PRED_DUMP"):  # keep every output so the vendor/model audit can read them
            dd = Path(os.environ["SPECLOCK_PRED_DUMP"]); dd.mkdir(parents=True, exist_ok=True)
            (dd / "heldout-all.json").write_text(json.dumps([[x.model_dump(mode="json") if hasattr(x, "model_dump") else x for x in items]
                                                             for items, _ in cites], default=str))
        return res, cites
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# ----------------------------------------------------------------------------- report
def _avg(rows, key):
    v = [r[key] for r in rows if r.get(key) is not None]
    return round(sum(v) / len(v), 4) if v else None


def _ratio(a, b):
    return round(a / b, 4) if b else None


def _by_status(comp) -> dict:
    out = {}
    for r in comp:
        for st, b in (r.get("accuracy_by_status") or {}).items():
            o = out.setdefault(st, {"gold": 0, "right": 0})
            o["gold"] += b["gold"]
            o["right"] += b["right"]
    for o in out.values():
        o["accuracy"] = _ratio(o["right"], o["gold"])
    return out


def summarise(res, cites):
    from speclock import citations
    ci = {"sources_checked": 0, "sources_valid": 0}
    for items, idx in cites:
        c = citation_validity(items, idx, citations.check_source)
        ci["sources_checked"] += c["sources_checked"]
        ci["sources_valid"] += c["sources_valid"]
    ci["rate"] = round(ci["sources_valid"] / ci["sources_checked"], 4) if ci["sources_checked"] else None
    comp = res["compliance"]
    return {"extraction_recall": _avg(res["extraction"], "recall"), "extraction_precision": _avg(res["extraction"], "precision"),
            "compliance_accuracy": _avg(comp, "accuracy"),
            "deviation_recall": (round(sum(r["deviation_caught"] for r in comp) / max(1, sum(r["deviation_gold"] for r in comp)), 4)
                                 if comp else None),
            "deviation_caught": sum(r["deviation_caught"] for r in comp),
            "deviation_surfaced": sum(r.get("deviation_surfaced", 0) for r in comp),
            "surfaced_deviation_recall": _ratio(sum(r.get("deviation_surfaced", 0) for r in comp),
                                                sum(r["deviation_gold"] for r in comp)),
            "deviation_precision": _ratio(sum(r.get("deviation_flagged_true", 0) for r in comp),
                                          sum(r.get("deviation_predicted", 0) for r in comp)),
            "deviation_flagged": sum(r.get("deviation_predicted", 0) for r in comp),
            "deviation_flagged_true": sum(r.get("deviation_flagged_true", 0) for r in comp),
            "deviation_flagged_on_gold_rows": sum(r.get("deviation_flagged_on_gold_rows", 0) for r in comp),
            "deviation_gold": sum(r["deviation_gold"] for r in comp),
            "compliance_rows": sum(r["gold"] for r in comp),
            "accuracy_by_status": _by_status(comp),
            "wrong_but_confident": sum(r["wrong_but_confident"] for r in comp),
            "unsure": sum(r["unsure"] for r in comp), "not_returned": sum(r["not_returned"] for r in comp),
            "bid_trap_recall": _avg(res["bids"], "recall"),
            "bid_controls": {"n": sum(r.get("controls", 0) for r in res["bids"]),
                             "true_negative": sum(r.get("control_tn", 0) for r in res["bids"]),
                             "false_positive": sum(r.get("control_fp", 0) for r in res["bids"])},
            "citation_validity": ci}


def fragment(tag, mode, s, cost):
    f = lambda x: "n/a" if x is None else (f"{x:.0%}" if isinstance(x, float) else str(x))
    return (f"| {tag} ({mode}) | {f(s['extraction_recall'])} | {f(s['extraction_precision'])} | {f(s['compliance_accuracy'])} | "
            f"{f(s['deviation_recall'])} | {f(s.get('surfaced_deviation_recall'))} | {f(s.get('deviation_precision'))} ({s.get('deviation_flagged_true')}/{s.get('deviation_flagged')}) | "
            f"{f(s['citation_validity']['rate'])} | {s['wrong_but_confident']} | {s['unsure']} | {f(s['bid_trap_recall'])} | "
            f"{cost['tokens']} | ${cost['usd']:.2f} | {cost['seconds']:.0f}s |\n")


HEADER = ("| Run | Extraction recall | Extraction precision | Comply/deviate/missing accuracy | "
          "Deviation recall (strict) | Surfaced deviation recall | Deviation precision (true/flagged) | Citation validity | "
          "Wrong but confident | Unsure | Bid-trap recall | Tokens | Cost | Time |\n|---|---|---|---|---|---|---|---|---|---|---|---|---|---|\n")


NOTE = ("\nNotes: extraction precision counts only predictions citing a page that carries gold labels "
        "(a hit on an unlabelled page is unknown, not wrong). Bid-trap recall excludes control rows (bids with nothing "
        "wrong); a control left unflagged is a true negative, reported as bid_controls in the JSON. Deviation precision = "
        "flagged deviations aligned to a gold deviates row / all findings flagged deviates (a flag on a requirement "
        "with no gold row counts as wrong). Deviation recall (strict) = gold deviations answered deviates / gold deviations. "
        "Surfaced deviation recall = gold deviations answered deviates or unsure-with-hand-off / gold deviations "
        "(never complies, missing or absent).\n")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["cloud", "offline"], required=True)
    ap.add_argument("--set", dest="which", choices=["seeded", "heldout", "heldout2", "heldout3", "heldout4", "heldout5", "heldout6", "heldout7", "heldout8", "heldout9", "final12"], required=True)
    ap.add_argument("--limit", type=int, default=99, help="max items per tool (smoke runs)")
    a = ap.parse_args(argv)
    if a.mode == "offline":
        os.environ["SPECLOCK_OFFLINE"] = "1"
    if a.which != "seeded" and not (ROOT / "evidence" / "T6-pass.json").exists():
        sys.exit("T7 refused: evidence/T6-pass.json is missing (T6 must pass every threshold first)")
    if a.which == "heldout8":  # set 8 also needs the second protocol amendment committed before access
        import importlib.util
        _sp = importlib.util.spec_from_file_location("heldout_seal", ROOT / "scripts" / "heldout_seal.py")
        _hs = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(_hs)
        if not _hs.amendment2_committed():
            sys.exit("T8g refused: evidence/PROTOCOL-AMENDMENT-2.md must exist and be committed (unchanged) first")
    if a.which == "heldout9":  # set 9 (sole clean confirmatory set) needs the third protocol amendment committed before access
        import importlib.util
        _sp = importlib.util.spec_from_file_location("heldout_seal", ROOT / "scripts" / "heldout_seal.py")
        _hs = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(_hs)
        if not _hs.amendment3_committed():
            sys.exit("T9g refused: evidence/PROTOCOL-AMENDMENT-3.md must exist and be committed (unchanged) first")
    from speclock import llm
    tag = {"seeded": "T6", "heldout": "T7", "heldout2": "T7b", "heldout3": "T7c", "heldout4": "T7d", "heldout5": "T7e", "heldout6": "T7f", "heldout7": "T7g", "heldout8": "T8g", "heldout9": "T9g", "final12": "W28F"}[a.which]
    if os.environ.get("SPECLOCK_ONLY_COMPLIANCE") == "1":
        tag += "-compliance"
    t0 = time.time()
    res, cites = run_seeded(a.limit) if a.which == "seeded" else run_heldout(a.limit, a.which)
    tot = llm.run_totals()
    cost = {"tokens": int(tot.get("input_tokens", 0)) + int(tot.get("output_tokens", 0)),
            "usd": float(tot.get("usd", 0.0)), "seconds": round(time.time() - t0, 1)}
    s = summarise(res, cites)
    ev = ROOT / "evidence"
    ev.mkdir(exist_ok=True)
    out = {"set": a.which, "mode": a.mode, "adapter": tools()[3], "summary": s, "cost": cost,
           "per_item": {k: v for k, v in res.items()}}
    (ev / f"{tag}-{a.mode}.json").write_text(json.dumps(out, indent=1) + "\n")
    (ev / f"{tag}-{a.mode}.md").write_text(HEADER + fragment(tag, a.mode, s, cost) + NOTE)
    if tag == "T6":
        th = {"extraction_recall": 0.90, "compliance_accuracy": 0.85, "deviation_recall": 0.90, "bid_trap_recall": 0.90}
        verdict = {k: {"value": s.get(k), "min": v, "pass": (s.get(k) or 0) >= v} for k, v in th.items()}
        passf = ev / "T6-pass.json"
        if a.mode == "cloud" and a.limit >= 99 and all(x["pass"] for x in verdict.values()):
            passf.write_text(json.dumps({"thresholds": verdict, "cost": cost, "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}, indent=1) + "\n")
        out["thresholds"] = verdict
        (ev / f"{tag}-{a.mode}.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps({"summary": s, "cost": cost})[:900])
    return 0


if __name__ == "__main__":
    sys.exit(main())
