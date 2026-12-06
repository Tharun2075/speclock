#!/usr/bin/env python3
"""Wave 20B: apply the deterministic precision flags to SAVED prediction dumps (no model calls), and compare.

derive  --dump DIR --out DIR [--dedup] [--option] [--align]
        DIR = a SPECLOCK_PRED_DUMP folder (heldout-compliance-<sub>.json per pair, heldout-all.json with the
        extracted requirements). Writes the reported findings to OUT/heldout-compliance-<sub>.json and keeps the
        raw rows unchanged beside them in OUT/raw-compliance-<sub>.json, plus OUT/merges.json.
compare --gold GOLD.json --base DIR --cand DIR [--label NAME] [--docs PDFDIR]
        Frozen scorer (scripts/score_protocol.py sp-1, strict, no adjudication) on both folders, plus
        run_benchmark.score_compliance wrong-but-confident, plus true deviations lost (gold deviates rows caught
        by base and not by cand, row by row); --docs also counts citation failures. Prints one JSON line.
bands   --gold GOLD.json --dump DIR
        Deviates flags per frozen review band (confidence.REVIEW_BANDS): n and strict true_on_gold.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
_spec = importlib.util.spec_from_file_location("_sp", ROOT / "scripts" / "score_protocol.py")
sp = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(sp)
rb = sp.rb

from speclock import precision  # noqa: E402
from speclock.schemas import Finding, Requirement  # noqa: E402


def requirements_of(dump: Path) -> list[Requirement]:
    allf = dump / "heldout-all.json"
    if not allf.exists():
        return []
    out = []
    for items in json.loads(allf.read_text()):
        for x in items:
            if isinstance(x, dict) and "id" in x and "text" in x and "sources" in x:
                try:
                    out.append(Requirement.model_validate(x))
                except Exception:
                    pass
    return out


def derive(dump: Path, out: Path, dedup: bool, option: bool, align: bool) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    reqs = requirements_of(dump)
    stats = {"pairs": 0, "raw": 0, "reported": 0, "merges": 0, "demoted": 0}
    merges_all = {}
    for f in sorted(dump.glob("heldout-compliance-*.json")):
        raw = [Finding.model_validate(x) for x in json.loads(f.read_text())]
        res = precision.apply(raw, reqs, dedup_on=dedup, option_on=option, align_on=align)
        sub = f.name[len("heldout-compliance-"):]
        (out / f.name).write_text(json.dumps([x.model_dump(mode="json") for x in res["findings"]]))
        (out / f"raw-compliance-{sub}").write_text(json.dumps([x.model_dump(mode="json") for x in res["raw_findings"]]))
        merges_all[sub] = res["merges"]
        stats["pairs"] += 1
        stats["raw"] += len(raw)
        stats["reported"] += len(res["findings"])
        stats["merges"] += len(res["merges"])
        stats["demoted"] += sum(1 for x in res["findings"] if x.reason.startswith(("option guard", "alignment guard")))
    (out / "merges.json").write_text(json.dumps({"flags": {"dedup": dedup, "option": option, "align": align},
                                                 "merges": merges_all}, indent=1))
    return stats


def _caught(gold: dict, preds: dict) -> set:
    """Gold deviates rows (pair, index) aligned to a deviates finding, same one-to-one rule as sp-1."""
    rows = gold.get("complete_gold") or gold["submittal_pairs"]
    pairs: dict = {}
    for g in rows:
        pairs.setdefault((g["spec_doc"], g["submittal_doc"]), []).append(g)
    got = set()
    for key, gr in pairs.items():
        pred = preds.get(key, [])
        cand = sorted(((s, gi, pi) for gi, g in enumerate(gr) for pi, p in enumerate(pred)
                       if (s := sp._links(g, p)) > 0), reverse=True)
        match, used = {}, set()
        for _, gi, pi in cand:
            if gi not in match and pi not in used:
                match[gi] = pi
                used.add(pi)
        for gi, g in enumerate(gr):
            if g["status"] == "deviates" and gi in match and sp._st(pred[match[gi]]) == "deviates":
                got.add((key, gi, g.get("id") or g.get("requirement_id") or g.get("submittal_quote", "")[:40]))
    return got


def _wbc(gold: dict, preds: dict) -> int:
    n = 0
    pairs: dict = {}
    for s in gold["submittal_pairs"]:
        pairs.setdefault((s["spec_doc"], s["submittal_doc"]), []).append(s)
    for key, rows in pairs.items():
        n += rb.score_compliance(preds.get(key, []), [{"status": s["status"], "submittal_quote": s.get("submittal_quote", ""),
                                                      "requirement_text": s.get("spec_quote", "")} for s in rows])["wrong_but_confident"]
    return n


def metrics(gold: dict, dump: Path) -> tuple[dict, set]:
    preds = sp._load_dump(gold, dump)
    s = sp.score_run(gold, preds, False)["summary"]
    caught = _caught(gold, preds)
    tp, flags = s["true_on_gold"], s["flags"]
    return {"tp": tp, "fp": flags - tp, "fn": s["deviation_gold"] - s["deviation_caught"], "flags": flags,
            "strict_precision": s["strict_precision"], "strict_recall": s["strict_recall"],
            "deviation_gold": s["deviation_gold"], "wrong_but_confident": _wbc(gold, preds)}, caught


def citation_failures(dump: Path, docs: Path) -> int:
    """Cited quotes not found on their cited page, over every reported finding (citations.check_source)."""
    from speclock import citations
    idx: dict = {}
    for pdf in docs.glob("*.pdf"):
        idx.update(citations.index_pdf(pdf, pdf.stem))
    bad = 0
    for f in dump.glob("heldout-compliance-*.json"):
        for x in json.loads(f.read_text()):
            bad += sum(1 for s in Finding.model_validate(x).sources if citations.check_source(s, idx))
    return bad


def compare(gold_path: Path, base: Path, cand: Path, label: str = "", docs: Path | None = None) -> dict:
    gold = json.loads(gold_path.read_text())
    b, cb = metrics(gold, base)
    c, cc = metrics(gold, cand)
    if docs:
        b["citation_failures"], c["citation_failures"] = citation_failures(base, docs), citation_failures(cand, docs)
    return {"label": label, "base": b, "cand": c, "true_deviations_lost": len(cb - cc),
            "true_deviations_gained": len(cc - cb),
            "lost_rows": sorted(str(x[2]) for x in cb - cc),
            "wbc_change": c["wrong_but_confident"] - b["wrong_but_confident"]}


def wilson(k: int, n: int, z: float = 1.959964) -> tuple[float, float] | None:
    """Wilson score 95% interval for k successes in n (stdlib only)."""
    if not n:
        return None
    p = k / n
    den = 1 + z * z / n
    mid = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return max(0.0, mid - half), min(1.0, mid + half)


def band_counts(gold: dict, dump: Path) -> dict:
    """Per frozen review band (confidence.REVIEW_BANDS): deviates flags n and strict true_on_gold k (sp-1)."""
    from speclock.confidence import REVIEW_BANDS, review_band
    preds = sp._load_dump(gold, dump)
    rows = gold.get("complete_gold") or gold["submittal_pairs"]
    pairs: dict = {}
    for g in rows:
        pairs.setdefault((g["spec_doc"], g["submittal_doc"]), []).append(g)
    out = {b: [0, 0] for b, _ in REVIEW_BANDS}
    for key, gr in pairs.items():
        pred = preds.get(key, [])
        flags, _ = sp.classify_pair(pred, gr)
        devs = [p for p in pred if sp._st(p) == "deviates"]
        for p, f in zip(devs, flags, strict=True):
            b = review_band(float(rb._src(p, "confidence", 0.0) or 0.0))
            out[b][0] += 1
            out[b][1] += f["class"] == "true_on_gold"
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("derive")
    d.add_argument("--dump", type=Path, required=True)
    d.add_argument("--out", type=Path, required=True)
    d.add_argument("--dedup", action="store_true")
    d.add_argument("--option", action="store_true")
    d.add_argument("--align", action="store_true")
    c = sub.add_parser("compare")
    c.add_argument("--gold", type=Path, required=True)
    c.add_argument("--base", type=Path, required=True)
    c.add_argument("--cand", type=Path, required=True)
    c.add_argument("--label", default="")
    c.add_argument("--docs", type=Path, help="folder of the set's PDFs: also count citation failures")
    bd = sub.add_parser("bands")
    bd.add_argument("--gold", type=Path, required=True)
    bd.add_argument("--dump", type=Path, required=True)
    a = ap.parse_args()
    if a.cmd == "bands":
        print(json.dumps(band_counts(json.loads(a.gold.read_text()), a.dump)))
    elif a.cmd == "derive":
        print(json.dumps(derive(a.dump, a.out, a.dedup, a.option, a.align)))
    else:
        print(json.dumps(compare(a.gold, a.base, a.cand, a.label, a.docs)))


if __name__ == "__main__":
    main()
