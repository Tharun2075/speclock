#!/usr/bin/env python3
"""T3: clean-room install and end-to-end timing, README commands only.

Clones this repo (HEAD, committed files only) into a fresh `mktemp -d` dir and runs the README
Quickstart commands there with ANTHROPIC_API_KEY unset: make venv, make data, make test.
With --demo it then runs the README's optional `make demo` (key needed) and `make T5`
(fail-closed citation check), timing input -> verified output and reading tokens and cost from
the run JSON. Writes evidence/T3-timing.json and evidence/T3-timing.md, then deletes exactly
the temp dir it made.

The timing is machine time only. It does NOT include the engineer's review of hand-offs and
flags, nor the time lost to false flags.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EV = ROOT / "evidence"


def run(cmd: str, cwd: Path, env: dict, log) -> dict:
    t = time.monotonic()
    p = subprocess.run(cmd, shell=True, cwd=cwd, env=env, stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT, text=True)
    secs = round(time.monotonic() - t, 1)
    log.write(f"$ {cmd}\n{p.stdout}\n[rc={p.returncode} {secs}s]\n")
    tail = [l for l in p.stdout.strip().splitlines() if l.strip()][-1:] or [""]
    print(f"{cmd}: rc={p.returncode} {secs}s  {tail[0][:100]}", flush=True)
    return {"cmd": cmd, "rc": p.returncode, "seconds": secs, "last_line": tail[0][:200]}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--demo", action="store_true", help="also run make demo + make T5 (needs a key)")
    a = ap.parse_args()

    base = {k: v for k, v in os.environ.items()
            if not k.startswith(("ANTHROPIC_", "SPECLOCK_", "VIRTUAL_ENV", "PYTHON"))}
    tmp = Path(tempfile.mkdtemp(prefix="speclock-cleanroom-"))
    clone = tmp / "speclock"
    head = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, text=True,
                          capture_output=True).stdout.strip()
    steps, demo = [], None
    log = open(tmp / "clean-room.log", "w")
    try:
        t0 = time.monotonic()
        steps.append(run(f"git clone -q {ROOT} speclock", tmp, base, log))
        for c in ("make venv", "make data", "make test"):
            if steps[-1]["rc"] != 0:
                break
            steps.append(run(c, clone, base, log))
        install_s = round(time.monotonic() - t0, 1)
        ok = all(s["rc"] == 0 for s in steps) and len(steps) == 4

        if a.demo and ok:
            key = subprocess.run(["secret-get", "glasshouse-api", "glasshouse"], text=True,
                                 capture_output=True).stdout.strip()
            if not key:
                print("no key from secret-get; skipping demo", file=sys.stderr)
            else:
                env = dict(base, ANTHROPIC_API_KEY=key,
                           SPECLOCK_WORKSPACE_ID=os.environ.get("SPECLOCK_WORKSPACE_ID",
                                                                "wrkspc_01Mt8CRAhENgX71a2s53fUii"))
                t1 = time.monotonic()
                d = run("make demo", clone, env, log)
                v = run("make T5", clone, base, log) if d["rc"] == 0 else None
                e2e = round(time.monotonic() - t1, 1)
                steps += [s for s in (d, v) if s]
                rj = clone / "evidence/demo-run.json"
                j = json.loads(rj.read_text()) if rj.exists() else {}
                c = j.get("cost", {})
                demo = {
                    "input": j.get("docs"), "model_run": j.get("model_run"),
                    "pipeline_seconds": j.get("seconds"),
                    "input_to_verified_seconds": e2e, "input_to_verified_minutes": round(e2e / 60, 2),
                    "calls": c.get("calls"), "input_tokens": c.get("input_tokens"),
                    "output_tokens": c.get("output_tokens"), "usd": c.get("usd"),
                    "requirements": len(j.get("requirements") or []),
                    "findings": len(j.get("findings") or []),
                    "handed_off": len(j.get("review_queue") or []),
                    "citations_verified": bool(v and v["rc"] == 0),
                    "stages": {k: {"seconds": s.get("seconds"), "usd": s.get("usd")}
                               for k, s in (j.get("stages") or {}).items()},
                }
                if demo["input"]:  # paths inside the deleted temp dir -> repo-relative
                    demo["input"] = {k: str(Path(p).relative_to(clone)) if str(p).startswith(str(clone)) else p
                                     for k, p in demo["input"].items()}
                if rj.exists():
                    shutil.copy(rj, EV / "T3-demo-run.json")
        log.close()
        shutil.copy(tmp / "clean-room.log", EV / "T3-clean-room.log")
    finally:
        shutil.rmtree(tmp)  # exactly the dir mkdtemp made, nothing else

    out = {
        "test": "T3", "when": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "commit": head, "temp_dir_deleted": not tmp.exists(),
        "readme_commands": 4, "install_and_test_seconds": install_s,
        "install_and_test_pass": ok, "steps": steps, "demo": demo,
        "not_included": ["engineer review of hand-offs and flagged deviations",
                         "time lost to false flags"],
        "manual_baseline": "withdrawn: no manual baseline or engineer-time savings claimed; see CLAIMS.md V1-V4 and scripts/value_calc.py",
    }
    out["pass"] = ok and (demo is None or (all(s["rc"] == 0 for s in steps) and demo["citations_verified"]))
    (EV / "T3-timing.json").write_text(json.dumps(out, indent=2) + "\n")
    md = [f"# T3 clean-room and timing ({out['when']}, commit {head})", "",
          f"Fresh clone into a mktemp dir, README Quickstart commands only, ANTHROPIC_API_KEY unset.",
          f"{len([s for s in steps if s['cmd'].startswith(('git', 'make venv', 'make data', 'make test'))])} commands, "
          f"{install_s} s, pass={ok}. Temp dir deleted: {out['temp_dir_deleted']}.", "",
          "| command | rc | seconds | last line |", "|---|---|---|---|"]
    md += [f"| `{s['cmd'].replace(str(ROOT), '<repo>')}` | {s['rc']} | {s['seconds']} | {s['last_line'].replace('|', '/')} |"
           for s in steps]
    if demo:
        md += ["", f"End to end on the demo package (UFGS 26 33 53 + submittal s3353-1 + 3 bids), input to "
               f"citation-verified output: **{demo['input_to_verified_minutes']} min** "
               f"({demo['input_to_verified_seconds']} s; pipeline {demo['pipeline_seconds']} s), "
               f"{demo['calls']} model calls, {demo['input_tokens']:,} in + {demo['output_tokens']:,} out tokens, "
               f"${demo['usd']:.2f}. {demo['requirements']} requirements, {demo['findings']} findings, "
               f"{demo['handed_off']} handed off. Citations verified (make T5): {demo['citations_verified']}."]
    md += ["", "Not included in these times: the engineer's review of hand-offs and flagged deviations, "
           "and time lost to false flags. No manual baseline or engineer-time savings is claimed "
           "(the eight-hour guess is withdrawn; see CLAIMS.md V1-V4)."]
    (EV / "T3-timing.md").write_text("\n".join(md) + "\n")
    print(f"T3 pass={out['pass']} -> evidence/T3-timing.md")
    return 0 if out["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
