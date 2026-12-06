#!/usr/bin/env python3
"""Wave 23A: candidate B on SAVED frozen v1 rows (protocol amendment 3).

derive --dump DIR --docs PDFDIR --out DIR [--no-llm] [--max-batches N]
    DIR = a SPECLOCK_PRED_DUMP folder of frozen v1 (heldout-compliance-<sub>.json per pair, heldout-all.json with
    the extracted requirements). PDFDIR = the set's document PDFs (spec and submittal pages for the context
    builder and the citation verifier; no gold is read). For every pair this calls the same bundle_b.apply the
    pipeline calls under SPECLOCK_BUNDLE_B=1, then the align guard and the dedup merge (B turns both on), then the
    fail-closed citation verifier. Writes OUT/heldout-compliance-<sub>.json (reported), OUT/raw-compliance-<sub>.json
    (before dedup), OUT/bundle-b-notes.json and OUT/usage.json.
    --no-llm runs the deterministic layers only (adjudication skipped, rows stay unsure): a gold-free dry run.
    Spend is capped by SPECLOCK_USD_CAP (llm honours it per process).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from speclock import bundle_b, citations, config, llm, precision  # noqa: E402
from speclock.compliance import unsure_finding  # noqa: E402
from speclock.schemas import Finding  # noqa: E402

sys.path.insert(0, str(ROOT / "scripts"))
from derive_precision import requirements_of  # noqa: E402


def derive(dump: Path, docs: Path, out: Path, no_llm: bool = False, max_batches: int | None = None) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    reqs = requirements_of(dump)
    by_id = {r.id: r for r in reqs}
    index: citations.PageIndex = {}
    for pdf in sorted(docs.glob("*.pdf")):
        index.update(citations.index_pdf(pdf, pdf.stem))
    usage = llm.Usage(model=config.COMPLIANCE_MODEL)
    if no_llm:
        bundle_b.BATCH_LIMIT = 0
    elif max_batches is not None:
        bundle_b.BATCH_LIMIT = max_batches
    stats = {"pairs": 0, "rows": 0, "changed": {}, "status_v1": {}, "status_b": {}, "citation_dropped": 0}
    notes_all = {}
    for f in sorted(dump.glob("heldout-compliance-*.json")):
        sub = f.name[len("heldout-compliance-"):-len(".json")]
        v1 = [Finding.model_validate(x) for x in json.loads(f.read_text())]
        pair_reqs = [by_id[x.requirement_id] for x in v1 if x.requirement_id in by_id]
        rows, notes = bundle_b.apply(pair_reqs, v1, sub, index, usage=usage, model=config.COMPLIANCE_MODEL)
        rows = precision.apply(rows, pair_reqs, dedup_on=False, option_on=False, align_on=True)["findings"]
        res = citations.verify(rows, index)
        dropped = {d["id"] for d in res.dropped}
        stats["citation_dropped"] += len(dropped)
        rows = [x if x.requirement_id not in dropped or x.requirement_id not in by_id
                else unsure_finding(by_id[x.requirement_id], "a citation could not be verified") for x in rows]
        reported, merges = precision.dedup(rows)
        (out / f.name).write_text(json.dumps([x.model_dump(mode="json") for x in reported]))
        (out / f"raw-compliance-{sub}.json").write_text(json.dumps([x.model_dump(mode="json") for x in rows]))
        notes_all[sub] = {"notes": notes, "merges": merges}
        stats["pairs"] += 1
        stats["rows"] += len(v1)
        for a, b in zip(v1, rows):
            stats["status_v1"][a.status.value] = stats["status_v1"].get(a.status.value, 0) + 1
            stats["status_b"][b.status.value] = stats["status_b"].get(b.status.value, 0) + 1
            if a.status != b.status:
                k = f"{a.status.value}->{b.status.value}"
                stats["changed"][k] = stats["changed"].get(k, 0) + 1
    (out / "bundle-b-notes.json").write_text(json.dumps(notes_all, indent=1))
    stats["usage"] = usage.to_dict()
    stats["run_totals"] = llm.run_totals()
    (out / "usage.json").write_text(json.dumps(stats, indent=1))
    return stats


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("derive")
    d.add_argument("--dump", type=Path, required=True)
    d.add_argument("--docs", type=Path, required=True)
    d.add_argument("--out", type=Path, required=True)
    d.add_argument("--no-llm", action="store_true")
    d.add_argument("--max-batches", type=int)
    a = ap.parse_args()
    print(json.dumps(derive(a.dump, a.docs, a.out, a.no_llm, a.max_batches)))


if __name__ == "__main__":
    main()
