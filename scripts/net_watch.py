#!/usr/bin/env python3
"""Run a command and log every non-loopback network socket it (or its children) opens.

usage: net_watch.py --log evidence/T10-netwatch.jsonl [--interval 0.5] -- <command...>
Polls `lsof -nP -i` for the command's process tree. Exit code: the command's, or 99 when any
non-loopback socket was seen. Writes one JSON line per new (pid, socket) plus a final summary line.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import time

LOOP = re.compile(r"(127\.\d+\.\d+\.\d+|\[?::1\]?|localhost)")


def tree(root: int) -> set[int]:
    out = subprocess.run(["ps", "-axo", "pid=,ppid="], capture_output=True, text=True).stdout
    kids: dict[int, list[int]] = {}
    for line in out.splitlines():
        p, pp = map(int, line.split())
        kids.setdefault(pp, []).append(p)
    seen, todo = set(), [root]
    while todo:
        p = todo.pop()
        if p not in seen:
            seen.add(p)
            todo += kids.get(p, [])
    return seen


def sockets(pids: set[int]) -> list[tuple[int, str, str]]:
    r = subprocess.run(["lsof", "-nP", "-i", "-a", "-p", ",".join(map(str, pids))],
                       capture_output=True, text=True)
    rows = []
    for line in r.stdout.splitlines()[1:]:
        f = line.split()
        if len(f) < 9:
            continue
        name = " ".join(f[8:])
        rows.append((int(f[1]), f[7], name))
    return rows


def is_loopback(name: str) -> bool:
    ends = re.split(r"->", re.sub(r"\s*\(.*\)$", "", name))
    # a socket is loopback only if every endpoint is loopback (or wildcard listen)
    return all(LOOP.match(e.rsplit(":", 1)[0]) or e.startswith("*:") for e in ends)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--log", required=True)
    ap.add_argument("--interval", type=float, default=0.5)
    ap.add_argument("cmd", nargs=argparse.REMAINDER)
    a = ap.parse_args()
    cmd = a.cmd[1:] if a.cmd and a.cmd[0] == "--" else a.cmd
    proc = subprocess.Popen(cmd)
    seen, polls, loop_n = set(), 0, 0
    with open(a.log, "w") as log:
        while proc.poll() is None:
            for pid, proto, name in sockets(tree(proc.pid)):
                if is_loopback(name):
                    loop_n += 1
                    continue
                if (pid, name) not in seen:
                    seen.add((pid, name))
                    log.write(json.dumps({"t": time.time(), "pid": pid, "proto": proto, "socket": name}) + "\n")
                    log.flush()
            polls += 1
            time.sleep(a.interval)
        log.write(json.dumps({"summary": True, "polls": polls, "loopback_seen": loop_n,
                              "non_loopback_sockets": len(seen), "cmd_rc": proc.returncode}) + "\n")
    return 99 if seen else proc.returncode


if __name__ == "__main__":
    sys.exit(main())
