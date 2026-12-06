"""Active-time logger. python value_timer.py LOG REVIEWER PKG start|pause|resume|stop|sum
Appends one JSON line per event (epoch seconds). `sum` prints active seconds per package."""
import json, sys, time
from pathlib import Path
def active(events):
    tot, t0 = 0.0, None
    for e in events:
        if e["ev"] in ("start", "resume"): t0 = e["t"]
        elif e["ev"] in ("pause", "stop") and t0 is not None: tot += e["t"] - t0; t0 = None
    return round(tot, 1)
def main(a):
    log = Path(a[0])
    if a[-1] == "sum":
        ev = [json.loads(l) for l in log.read_text().splitlines()] if log.exists() else []
        out = {}
        for e in ev: out.setdefault((e["reviewer"], e["pkg"]), []).append(e)
        for (r, p), es in sorted(out.items()): print(r, p, active(es))
        return
    with log.open("a") as f:
        f.write(json.dumps({"t": round(time.time(), 2), "reviewer": a[1], "pkg": a[2], "ev": a[3]}) + "\n")
if __name__ == "__main__": main(sys.argv[1:])
