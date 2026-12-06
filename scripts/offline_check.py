#!/usr/bin/env python3
"""One command: run the offline package with the network denied and watched; print PASS or FAIL.

PASS = (a) the run exited 0 and wrote its JSON, (b) net_watch saw zero non-loopback sockets,
(c) a probe inside the same sandbox profile could NOT reach the internet (proves the wall works).
Logs: evidence/T10-run.log, evidence/T10-netwatch.jsonl, evidence/T10-probe.txt, evidence/T10.txt
usage: offline_check.py [--max-requirements N]
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EV = ROOT / "evidence"
PY = str(ROOT / ".venv/bin/python")
SB = str(ROOT / "scripts/offline.sb")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-requirements", type=int, default=6)
    ap.add_argument("--spec-pages", default="15-22", help="trimmed spec sample (8 pages of PART 2); '' = whole spec (hours on a local model)")
    a = ap.parse_args()
    EV.mkdir(exist_ok=True)
    env = {**os.environ, "SPECLOCK_OFFLINE": "1", "HF_HUB_OFFLINE": "1", "PYTHONPATH": str(ROOT / "src")}
    env.pop("ANTHROPIC_API_KEY", None)
    probe = subprocess.run(["sandbox-exec", "-f", SB, "/usr/bin/curl", "-s", "-m", "6", "-o", "/dev/null",
                            "-w", "%{http_code}", "https://example.com"], capture_output=True, text=True)
    blocked = probe.returncode != 0 or probe.stdout.strip() in ("000", "")
    (EV / "T10-probe.txt").write_text(f"curl https://example.com inside sandbox: rc={probe.returncode} "
                                      f"http={probe.stdout.strip() or '-'} blocked={blocked}\n")
    out = EV / "T10-run.json"
    cmd = [PY, str(ROOT / "scripts/net_watch.py"), "--log", str(EV / "T10-netwatch.jsonl"), "--",
           "sandbox-exec", "-f", SB, PY, "-m", "speclock.cli", "demo", "--out", str(out)]
    if a.spec_pages:
        cmd += ["--spec-pages", a.spec_pages]
    if a.max_requirements:
        cmd += ["--max-requirements", str(a.max_requirements)]
    with open(EV / "T10-run.log", "w") as lg:
        rc = subprocess.run(cmd, env=env, stdout=lg, stderr=subprocess.STDOUT, cwd=ROOT).returncode
    watch = [json.loads(x) for x in (EV / "T10-netwatch.jsonl").read_text().splitlines() if x.strip()]
    summ = next((w for w in watch if w.get("summary")), {})
    outbound = [w for w in watch if not w.get("summary")]
    ran = out.exists() and json.loads(out.read_text()).get("model_run") is True
    ok = rc == 0 and ran and not outbound and blocked
    msg = (f"{'PASS' if ok else 'FAIL'}: run rc={rc}, completed={ran}, non-loopback sockets={len(outbound)} "
           f"(polls={summ.get('polls')}), sandbox blocks internet={blocked}")
    (EV / "T10.txt").write_text(msg + "\n")
    print(msg)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
