"""W39C: replay SPECLOCK_CLEAR_GUARD on a finished dump (no model calls) and audit its 'complies' rows.
usage: w39_clear_replay.py DUMP_IN DUMP_OUT   (OUT gets the guarded rows; audit lines go to stdout)"""
import json, os, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
os.environ["SPECLOCK_CLEAR_GUARD"] = "1"
from speclock.compliance import apply_clear_guard
from speclock.schemas import Finding, Requirement, Source

NUM = re.compile(r"\d[\d,]*(?:\.\d+)?")
EXC = re.compile(r"\bexceed|\bgreater than the|\babove the (max|limit)|\bbelow the (min|limit)|\bnot meet|\bdoes not\b|\bviolat|\bmismatch|\bfails?\b", re.I)
NEG = re.compile(r"(not|no|never) (to )?exceed|does not exceed|doesn't exceed|without exceed", re.I)

def main(src, dst):
    Path(dst).mkdir(parents=True, exist_ok=True)
    n = ch = 0
    flags = []
    for p in sorted(Path(src).glob("*.json")):
        rows = json.loads(p.read_text())
        if not isinstance(rows, list):
            Path(dst, p.name).write_text(p.read_text()); continue
        fs = [Finding(**r) for r in rows]
        reqs = [Requirement(id=f.requirement_id, section="x", paragraph="x", text=f.sources[0].quote if f.sources else "x",
                            category="other", sources=f.sources[:1] or [Source(doc="x", page=1, quote="x")]) for f in fs]
        out = apply_clear_guard(reqs, fs)
        for f, o, r in zip(fs, out, rows):
            if f.status.value == "complies":
                n += 1
                spec = f.sources[0].quote if f.sources else ""
                sub = " ".join(s.quote for s in f.sources[1:])
                why = []
                if EXC.search(f.reason) and not NEG.search(f.reason):
                    why.append("reason-negative-words")
                miss = [x for x in set(NUM.findall(spec)) if x not in sub.replace(",", "")]
                if len(f.sources) < 2:
                    why.append("no-submittal-quote")
                rn = set(NUM.findall(f.reason)) - set(NUM.findall(spec + " " + sub))
                if rn and len(rn) >= 2:
                    why.append("reason-numbers-not-in-quotes")
                if why:
                    flags.append((p.name, f.requirement_id, why, f.reason[:160], spec[:110], sub[:110]))
            if o.status != f.status:
                ch += 1
                print("FLIPPED", p.name, f.requirement_id, "|", f.sources[0].quote[:80], "|", f.sources[1].quote[:60])
        Path(dst, p.name).write_text(json.dumps([o.model_dump(mode="json") for o in out]))
    print(f"CLEARS n={n} flipped={ch} shortlist={len(flags)}")
    for fl in flags:
        print("SHORT", *fl, sep=" | ")

main(sys.argv[1], sys.argv[2])
