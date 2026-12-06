# "Wrong but confident": one name, two counts (W30A, 2026-12-05)

Recomputed from row-level `misses` in `evidence/T{7g-baseline,8g-compliance-cloud,9g-compliance-cloud}.json`
(per run id: heldout7, heldout8, heldout9). Confident = model confidence >= 0.7 (`CONFIDENT` in `scripts/run_benchmark.py`).
Row-level misses carry no confidence field, so the confident share is taken from each pair's `wrong_but_confident` sum.

| Run | Wrong rows (not unsure) | All-status wrong-but-confident (README table) | Wrong answered `complies` | of which gold = not complying |
|---|---|---|---|---|
| heldout7 (v1) | 44 | 27 | 6 | 6 |
| heldout8 (v1) | 2 | 2 | 2 | 2 |
| heldout9 (cand. A, no OCR) | 187 | 185 | 29 | 29 (28 at confidence >= 0.7) |

heldout9 wrong answers by (gold -> answer): complies->missing 96, deviates->missing 49, not_applicable->complies 16,
deviates->complies 12, not_applicable->missing 11, missing->complies 1, complies->deviates 1, missing->deviates 1.

## Definitions (use these words)
- **Confident wrong, all-status** (`wrong_but_confident` in the benchmark JSON and the README table): any wrong answer
  (complies, deviates, missing, not_applicable) at confidence >= 0.7. Set 9 = 185. Comparable across sets 7, 8, 9 (27, 2, 185).
- **Confident false clear** (the lead number): a `complies` answer at confidence >= 0.7 on a row whose gold is not `complies`.
  Set 9 = 28 (29 such rows, 1 below 0.7; 21 on text pages, 7 on scanned pages). This is the safety-relevant count: a reviewer would skip it.
- 156 of the 185 on set 9 are `missing` answers (148 of them on scanned pages with no OCR), which are wrong but not a false clear.
  Candidate A had no OCR; the later "no text -> unsure" rule turns those into unsure.
- The two counts are not comparable. Set 9's 28 must not be set beside set 7's 27 (all-status). The like-for-like false-clear count on
  set 7 is not recoverable from rows (no confidence per row); its upper bound is 6 (wrong `complies` rows).
