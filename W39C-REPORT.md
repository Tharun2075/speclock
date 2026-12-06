# W39C falseclear report
Branch w39-falseclear (off w38-release), worktree build/wt/falseclear. No push. f12 untouched. Gold never in prompts. No model calls (all replays on finished dumps).

## 1. Reproduction (h12, existing outputs)
Two false clears reproduce from the dumps with the frozen scorer (`scripts/w30/score_dump.py`):
- text W-h12-23-17 (unit): spec "Strainer static pressure drop shall not exceed 2.1 in. w.g." vs submittal "548 Pa" (= 2.2 in. w.g.). Model says complies.
- scan W-h12s-10-04 (unit): spec "not exceed 1.1 in. w.g." vs "299 Pa DS-122" (= 1.2 in. w.g.). Model says complies.
Mechanism: a Pa value against an "in. w.g." limit. The release unit guard reads "in. w.g." as a length in inches, so it never compares. The model clears even when its own reason says "exceeds".

## 2. Regression tests
tests/test_w39c_clear_guard.py (7 tests): both cases, flag off keeps complies, flag on gives unsure with >=2 sources, ok rows untouched (equal, under, over-min, Pa vs max), deviates untouched, min breach and kPa fire, release unit_conflict returns None on the scan case. Full suite: 286 passed, 1 skipped (test_w30h_trust ignored: mcp 2.x import error, environmental, same as baseline).

## 3. Audit of auto-clears (complies rows)
Two separate counts. (a) is mechanical over ALL clears, scored by the frozen scorer: a gold false clear = gold says deviation, model said complies. (b) is a hand-read of a heuristic shortlist (reason with negative words, reason numbers absent from the quotes, supersession or addendum text), NOT of all clears, so it is a lower bound.
(a) gold false clears, k in n clears:
- h12 text (w33a/run-h12text): 1 in 351 (W-h12-23-17, unit)
- h12 scan (w35a/h12s-on): 1 in 23 (W-h12s-10-04, unit); older w33a/run-h12scan: 1 in 23
- g12 text (w34a/run-g12text): 0 in 342
- g12 scan (w35a/g12s-on): 0 in 21; older w34a/run-g12scan: 1 in 34 (W-g12s-02-18, spec_footnote)
- r12 text (w33a/run-r12, gold at w29b/data/r12): 0 in 337
(b) quote-support failures (cited quote does not carry the whole requirement), k in m hand-read:
 h12 text 55 read of 351; g12 text 57 of 342; r12 text 68 of 337; scan 3-6 per set of 21-34.
 Observed, by id (all pass the real requirement by value, so none is a gold false clear):
 - h12-s01 23 52 16-2.9-r1: quote 3.28 in (1), footnote supersession (3.66) not in submittal; 3.73 passes both.
 - h12-s07 22 11 19-2.9-r1: quote 3.71, reason uses 4.48; 4.54 passes both.
 - g12-s13 08 71 00-2.9-r1: quote 114 GPM (1), superseding 128 not in quote; 131 passes both.
 - g12 22 47 00-2.2.C-r1: quote 250 GPM, addendum 300; 309 passes both.
 - r12-s20 23 21 23-2.2.P-r1: quote 1.55 in, Addendum 1 1.86; 1.90 passes both.
 - g12 scan W-g12s-02-18 (older dump): footnote override cleared wrongly; this one IS a gold false clear and a quote-support failure.
 Ruled out as supported: h12-s15 2.9-r4, h12-s22 2.9-r2, h12-s23 2.9-r1, g12-s24 2.9-r5, r12-s03 22 11 23-2.9-r1 (the quote itself states the superseding value).
 Totals: 5 quote-support failures that are correct by value plus 1 gold false clear (older dump) observed among ~180 hand-read clears. Not read: the rest of the ~1,100 clears.
 "exceeds" on a minimum limit is normal model wording, not an error. Correct pressure clears are left alone (74.7 Pa vs 0.4 in. w.g. = 0.30).
 The multi-clause-spec heuristic was not implemented (removed from the script); only the negative-word, number-mismatch and no-submittal-quote checks ran.

## 4. Fix: SPECLOCK_CLEAR_GUARD (default OFF, unchanged)
guards.clear_conflict + compliance.apply_clear_guard, last step in check() before contain_offline. Fires only when status is complies, >=2 sources, spec has an in. w.g. limit one-sided with a single value, and every submittal pressure (Pa/kPa/w.g.) breaches it by >0.5%. Result is unsure (never deviates).
Replay (post-pipeline dump, no model calls):
| set | false clears | strict recall | precision | flipped rows |
|---|---|---|---|---|
| h12 text | 1 -> 0 | .9167 -> .9167 | .621 -> .621 | 1 (the known row) |
| h12 scan (w35a) | 1 -> 0 | .8429 -> .8429 | .7973 -> .7973 | 1 (the known row) |
| h12 scan (w33a) | 1 -> 0 | .1857 -> .1857 | .7647 -> .7647 | 1 |
| g12 text (once) | 0 -> 0 | .8452 -> .8452 | .5635 -> .5635 | 0 |
| g12 scan (w34a old) | 1 -> 1 | .2571 -> .2571 | .8182 -> .8182 | 0 |
| g12 scan (w35a) | 0 -> 0 | .7857 -> .7857 | .7534 -> .7534 | 0 |
| r12 text | 0 -> 0 | .869 -> .869 | .6887 -> .6887 | 0 of 337 |
Caveats: the guard was built from the h12 failures, so h12 is the training set, not evidence. g12 is the only held-out check and the guard fired on zero rows there: no harm, no demonstrated benefit. g12 scan was replayed on two dumps (old and current), no tuning between. Replay is post-pipeline (after dedup and precedence); an in-pipeline run was not done (no model calls allowed).
Decision: the criteria are met (false clears did not rise, recall and precision unchanged), but the evidence is 2 rows from one mechanism (w.g. vs Pa), so the flag stays OFF by default. Turning it on is a one-line env change and costs nothing on the sets tested. The wider issue (footnote overrides cleared, W-g12s-02-18) has no general mechanism found.

## Files
src/speclock/guards.py, src/speclock/compliance.py, tests/test_w39c_clear_guard.py, scripts/w39_clear_replay.py.

STATUS: DONE
