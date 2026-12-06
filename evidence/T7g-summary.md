# Set 7 (T7g): baseline v1 vs rescue-only, one look

Protocol: evidence/PROTOCOL-AMENDMENT.md, commit 29d951a, tag speclock-frozen-v3, written before set 7 access.
Run 2026-12-05 02:09-02:16Z, once. Main model claude-sonnet-5-5; rescue calls claude-opus-5-5 at effort high, 2/2.
Paired: the candidate was derived from the baseline's saved final rows (scripts/derive_rescue.py), so the only
possible change is a one-way rescue. 26 rows were rescue candidates, 7 were rescued. 0 baseline rows were
"citation could not be verified", so the known difference from a fresh rescue run did not occur.
Both prediction folders were hashed at 02:16:15Z before any scoring (evidence/T7g-pred-hashes.txt).
Gold: 320 clause-level rows over 10 submittal pairs, 70 deviates.

## Strict sp-1 (score_protocol.py, unchanged)
| version | TP / gold deviates | strict recall | flags | strict precision | false_on_gold | duplicate | no_gold |
|---|---|---|---|---|---|---|---|
| baseline v1 | 33/70 | 47.1% | 52 | 63.5% | 19 | 0 | 0 |
| rescue-only | 39/70 | 55.7% | 59 | 66.1% | 19 | 1 | 0 |
No flag needed blind adjudication (0 no_gold in both), so protocol precision equals gold-row precision
(63.5% / 67.2%).

## Paired transitions (gold deviates rows)
TP->TP 33, FN->TP 6, TP->FN 0, FN->FN 31. Non-true flags: 19 -> 20 (1 new, a duplicate of a gold row; 0 removed).

## Other numbers (run_benchmark scoring of the same dumps)
| version | wrong-but-confident | surfaced recall | unsure | not returned | citations |
|---|---|---|---|---|---|
| baseline v1 | 27 | 42/70 = 60.0% | 32 | 116 | 589/589 valid; verify_citations 10/10 pairs PASS |
| rescue-only | 27 | 43/70 = 61.4% | 26 | 116 | 466/466 valid (findings only); verify_citations 10/10 pairs PASS |

## Per trap (gold deviates rows, strict TP baseline -> candidate)
unit 9 -> 10 of 14; plain 4 -> 5 of 14; min_max 2 -> 3 of 14; footnote 8 -> 10 of 14; table_vs_text 10 -> 11 of 14.

## Selection rule, evaluated mechanically
- (a) "strict recall at least 4 TP higher than the baseline's": 39 - 33 = +6. MET.
- (b) "strict precision >= 85%": 66.1%. NOT MET.
- (c) "zero citation failures": 0 failures. MET.
- (d) "wrong-but-confident <= baseline + 2": 27 <= 29. MET.
Result: (b) fails, so **v1 ships**. Rescue-only is not shipped.
80% recall anchor: NOT met (baseline 47.1%, rescue-only 55.7%). The original round-6 rule is also not met
(recall and precision both below their bars) for either version.

## Notes
- Strict precision fell well below the dev numbers (about 90%) for both versions: 19 flags sit on gold rows
  that are not deviates. This was not tuned or re-run; set 7 is now a selection set, not untouched validation.
- Spend: baseline run $1.81, rescue derivation $1.12, plus blind adjudication calls (none needed).
