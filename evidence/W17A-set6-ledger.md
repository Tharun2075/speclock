# W17A — set 6 ledger reconciliation (T7f-cloud, baseline dump set6-dump)
Method: the official scorer `run_benchmark.score_compliance`, per (spec, submittal) pair exactly as in the run, on the saved set 6 predictions; alignment re-traced with the same pairing code to label each row. No pipeline run, scorer untouched.
- Official scorer on the dump: not_returned 69, wrong_but_confident 13, unsure 35 = the reported T7f numbers exactly (pred order reversed gives the same, so pred order is not the cause).
- The W15A numbers (68 / 14) came from W15A's own re-implementation of the alignment, which paired one row differently: P6-256 (gold complies, SF6 puffer interrupter). Official: it aligns to its own correct "complies" finding. W15A repro: it took the sibling "deviates" finding (26 11 16-2.2.1.7-r6) and became wrong-but-confident, which freed a "missing" row.
## not_returned = 69 (official)
- Merged into a sibling's finding (a candidate prediction exists, one-to-one alignment gave it to another gold row): 61 = complies 45 + deviates 14 + missing 2.
- No candidate prediction at all: 8 = complies 4 + deviates 2 (P6-118, P6-335) + missing 2. W15A split these as 7 never extracted + 1 extracted with non-matching quotes; both have no alignable prediction.
- 61 + 8 = 69. (W15A 60 + 7 + 1 = 68: its extra "missing" merge row is the one P6-256 freed.)
## wrong_but_confident = 13 (official, conf >= 0.7)
- Alignment artefact 6: P6-1, P6-27, P6-350, P6-353, P6-23, P6-425 (W15A's 7 minus P6-256).
- Bracket-option reading 4: P6-39, P6-43, P6-112, P6-233.
- Real model error 3: P6-86, P6-398, P6-82.
- 6 + 4 + 3 = 13. (W15A 7 + 4 + 3 = 14 is its repro count, with P6-256 included.)
