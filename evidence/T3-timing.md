# T3 clean-room and timing (2026-12-04T16:39:37+00:00, commit 9f98c18)

Fresh clone into a mktemp dir, README Quickstart commands only, ANTHROPIC_API_KEY unset.
4 commands, 23.6 s, pass=True. Temp dir deleted: True.

| command | rc | seconds | last line |
|---|---|---|---|
| `git clone -q <repo> speclock` | 0 | 0.5 |  |
| `make venv` | 0 | 10.1 | [notice] To update, run: /private/var/folders/zf/q9mj1yl568z5bnhv2_zq0xbm0000gn/T/speclock-cleanroom-l48tazcg/speclock/.venv/bin/python -m pip install --upgrade pip |
| `make data` | 0 | 9.3 | ok   trane-rthd-prc020m |
| `make test` | 0 | 3.6 | 84 passed in 3.07s |
| `make demo` | 0 | 165.7 |   wrote /private/var/folders/zf/q9mj1yl568z5bnhv2_zq0xbm0000gn/T/speclock-cleanroom-l48tazcg/speclock/evidence/demo-run.json |
| `make T5` | 0 | 4.4 | PASS |

End to end on the demo package (UFGS 26 33 53 + submittal s3353-1 + 3 bids), input to citation-verified output: **2.83 min** (170.1 s; pipeline 165.35 s), 60 model calls, 226,075 in + 129,031 out tokens, $1.74. 452 requirements, 452 findings, 4 handed off. Citations verified (make T5): True.

Not included in these times: the engineer's review of hand-offs and flagged deviations, and time lost to false flags. No manual baseline or engineer-time savings is claimed (the eight-hour guess is withdrawn; see CLAIMS.md V1-V4).
