"""speclock command line: demo, extract, check, level.

`speclock demo` runs one data-center package (UPS spec section -> submittal check -> level 3 bids)
and writes evidence/demo-run.json with seconds, tokens and cost per stage.

Without ANTHROPIC_API_KEY the model stages cannot run. The demo then says so in the output and in
demo-run.json: requirements come from the saved gold set (labelled "cached"), the submittal check is
"skipped", and bid leveling runs for real (its checks are deterministic). Nothing is invented.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

from . import config, llm, pipeline
from .schemas import Requirement, Source
from .store import Store

ROOT = Path(__file__).resolve().parents[2]
DEMO = {
    "spec": ROOT / "data/downloads/ufgs-26-33-53.pdf",
    "section": "26 33 53",
    "cached_requirements": ROOT / "data/benchmark/seeded/requirements/ufgs-26-33-53.json",
    "submittal": ROOT / "data/benchmark/seeded/submittals/s3353-1/submittal.pdf",
    "bids": sorted((ROOT / "data/synthetic/bids/pkg-b-ups").glob("*.pdf")),
}


def _print(obj: object) -> None:
    print(json.dumps(obj, indent=2, ensure_ascii=False))


def assist_only_banner() -> None:
    """Offline mode: say what the run is before any document is read (stderr keeps JSON output clean)."""
    if config.offline():
        print(f"SpecLock {config.OFFLINE_LABEL}. {config.ASSIST_ONLY_STATUS}.", file=sys.stderr, flush=True)


def demo(args: argparse.Namespace) -> int:
    assist_only_banner()
    t_start = time.time()
    keyed = bool(os.environ.get("ANTHROPIC_API_KEY")) or config.offline()
    spec = DEMO["spec"]
    if args.spec_pages:   # trimmed sample for slow local models: keep only these pages of the spec
        import tempfile
        import pypdfium2 as pdfium
        lo, hi = (int(x) for x in args.spec_pages.split("-"))
        src = pdfium.PdfDocument(str(spec))
        dst = pdfium.PdfDocument.new()
        dst.import_pages(src, list(range(lo - 1, min(hi, len(src)))))
        spec = Path(tempfile.mkdtemp(prefix="speclock-trim-")) / spec.name
        dst.save(str(spec))
    store = Store()
    notes: list[str] = []
    stages: dict = {}
    reqs: list[Requirement] = []
    findings: list = []

    t0 = time.time()
    if keyed:
        reqs = pipeline.extract(str(spec), DEMO["section"])
        mode = "local model (offline)" if config.offline() else "live model"
    else:
        raw = json.loads(DEMO["cached_requirements"].read_text())["requirements"]
        keep = set(Source.model_fields)
        for r in raw:   # gold files carry extra keys (continues_to_page); the schema forbids them
            r["sources"] = [{k: v for k, v in x.items() if k in keep} for x in r["sources"]]
        reqs = [Requirement.model_validate(r) for r in raw]
        mode = "cached (no ANTHROPIC_API_KEY)"
        notes.append("extract_requirements: used saved gold requirements, not a model run")
    if keyed:
        extracted = len(reqs)
        reqs = pipeline.product_requirements(reqs)   # product data is checked against PART 2
        notes.append(f"extract_requirements: {extracted} extracted, {len(reqs)} in PART 2 PRODUCTS sent to the check")
    if args.max_requirements:
        reqs = reqs[: args.max_requirements]
    store.put_requirements(reqs)
    stages["extract_requirements"] = {"mode": mode, "requirements": len(reqs),
                                      "seconds": round(time.time() - t0, 2)}

    t0 = time.time()
    raw_extra: dict = {}
    if keyed:
        full = pipeline.comply_full(str(spec), reqs, str(DEMO["submittal"]))
        findings = full["findings"]
        if full["merges"]:
            raw_extra = {"raw_findings": [f.model_dump(mode="json") for f in full["raw_findings"]],
                         "merges": full["merges"]}
        store.put_findings(findings, run="demo")
        stages["check_submittal"] = {"mode": "live model", "findings": len(findings),
                                     "handed_off": len(store.review_queue()),
                                     "seconds": round(time.time() - t0, 2)}
    else:
        stages["check_submittal"] = {"mode": "skipped: no ANTHROPIC_API_KEY", "findings": 0, "seconds": 0}
        notes.append("check_submittal: skipped, needs a model key")

    t0 = time.time()
    lev = pipeline.level_full([str(p) for p in DEMO["bids"]], str(spec))
    stages["level_bids"] = {"mode": "deterministic scan" + (" + model" if keyed else ""),
                            "bids": len(DEMO["bids"]), "issues": len(lev.issues),
                            "seconds": round(time.time() - t0, 2)}

    tot = llm.run_totals()
    out = {
        "package": "data center UPS: UFGS 26 33 53, submittal s3353-1, 3 bids (pkg-b-ups)",
        "model_run": keyed,
        "seconds": round(time.time() - t_start, 2),
        "cost": {"calls": tot["calls"], "input_tokens": tot["input_tokens"],
                 "output_tokens": tot["output_tokens"], "usd": round(tot["usd"], 6)},
        "stages": stages,
        "notes": notes,
        "docs": {Path(spec).stem: str(spec), Path(DEMO["submittal"]).stem: str(DEMO["submittal"]),
                 **{Path(b).stem: str(b) for b in DEMO["bids"]}},
        "requirements": [r.model_dump(mode="json") for r in reqs],
        "findings": [f.model_dump(mode="json") for f in findings], **raw_extra,
        "review_queue": store.review_queue(),
        "leveling": lev.model_dump(mode="json"),
    }
    from .parsers.ocr import pages_for
    ocr_pages = pages_for(out["docs"])
    if ocr_pages:  # Wave 25A: OCR'd pages are labelled; key absent for text-layer runs
        out["ocr_pages"] = ocr_pages
    if config.offline():
        out = {"status": config.ASSIST_ONLY_STATUS, **config.offline_assist_info(), **out}
    path = Path(args.out) if args.out else ROOT / "evidence/demo-run.json"
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(out, indent=2, ensure_ascii=False))

    print(f"SpecLock demo: {out['package']}")
    if config.offline():
        print(f"  STATUS: {config.ASSIST_ONLY_STATUS}")
    for name, s in stages.items():
        print(f"  {name:22s} {s['mode']:34s} {s['seconds']:>7.1f}s")
    c = out["cost"]
    print(f"  total {out['seconds']}s, {c['calls']} model calls, "
          f"{c['input_tokens']}+{c['output_tokens']} tokens, ${c['usd']:.4f}")
    rec = lev.recommendation
    print(f"  bid recommendation (needs human approval): {rec.model_dump(mode='json').get('summary', rec.state)}")
    for n in notes:
        print("  NOTE", n)
    print(f"  wrote {path}")
    return 0


def check_export(findings: list) -> object:
    """Export of `speclock check`: a plain list online; offline it carries the assist-only status."""
    rows = [f.model_dump(mode="json") for f in findings]
    info = config.offline_assist_info()
    return {"status": config.ASSIST_ONLY_STATUS, **info, "findings": rows} if info else rows


def ocr_notice(*paths: str) -> None:
    """Wave 25A: name OCR'd and low-quality pages on stderr (stdout JSON stays as before)."""
    from .parsers.ocr import pages_for
    for p in pages_for([Path(x).stem for x in paths]):
        extra = f" NO USABLE TEXT: {p.get('reason', '')}" if p["low_quality"] else ""
        print(f"{p['label']} {p['doc']} page {p['page']} (confidence {p['confidence']}){extra}", file=sys.stderr)


def _check(args: argparse.Namespace) -> int:
    assist_only_banner()
    _print(check_export(pipeline.comply(args.spec_pdf, pipeline.extract(args.spec_pdf), args.submittal_pdf)))
    ocr_notice(args.spec_pdf, args.submittal_pdf)
    return 0


def _simple(fn):
    def run(args: argparse.Namespace) -> int:
        assist_only_banner()
        res = fn(args)
        ocr_notice(*[x for x in [getattr(args, "spec_pdf", None), *(getattr(args, "bids", None) or [])] if x])
        _print({"status": config.ASSIST_ONLY_STATUS, **config.offline_assist_info(), "result": res} if config.offline() else res)
        return 0
    return run


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="speclock")
    sub = p.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("demo", help="run the data-center package end to end")
    d.add_argument("--max-requirements", type=int, default=0, help="0 = all")
    d.add_argument("--spec-pages", default="", help="first-last page of the spec to use (trimmed sample for local models)")
    d.add_argument("--out", default="", help="write the run JSON here instead of evidence/demo-run.json")
    d.set_defaults(fn=demo)
    e = sub.add_parser("extract", help="extract requirements from a spec PDF")
    e.add_argument("spec_pdf"); e.add_argument("--section")
    e.set_defaults(fn=_simple(lambda a: [r.model_dump(mode="json") for r in pipeline.extract(a.spec_pdf, a.section)]))
    c = sub.add_parser("check", help="check a submittal against a spec")
    c.add_argument("spec_pdf"); c.add_argument("submittal_pdf")
    c.set_defaults(fn=_check)
    l = sub.add_parser("level", help="level 2-4 bid PDFs")
    l.add_argument("bids", nargs="+")
    l.set_defaults(fn=_simple(lambda a: pipeline.level_full(a.bids).model_dump(mode="json")))
    args = p.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
