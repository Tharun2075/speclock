# Set 9 (heldout9, T9g): candidate A, one sealed run (Wave 24A)

Label: clean internal synthetic confirmation, not field validation. Image-only pages are unsupported (no OCR).
The plan said they fail closed; on this run they mostly did NOT (see "Scanned slice").

## What ran
- Candidate A = frozen v1 + SPECLOCK_DEDUP + SPECLOCK_ALIGN_GUARD, every other flag off, claude-sonnet-5-5, effort
  medium, no OCR. Tag speclock-frozen-v5 (ca64a99), artifact hash ac01db97...c0c9 (PROTOCOL-AMENDMENT-4.md).
- One run, 2026-12-05 11:07-11:18Z, rc 0, no crash, no resume, no rerun. 751,218 tokens, 3.09 USD.
- Predictions hashed and committed before scoring (4974e0e, T9g-pred-hashes.txt). Gold sha 629f30dd... matched.
- Scorer: frozen sp-1 strict (T9g-protocol-A.json) plus build/w24a/score.py (T9g-report-A.json).
- Scoring note: the slice scorer first read the submittal page from `submittal_page`. Set 9 gold stores it as
  `page`, so the first pass put 0 rows in the scanned slice (166 expected). The field lookup was fixed and a status
  breakdown was added, then scoring was repeated (unseal via heldout_seal.py each time, deleted by exact path).
  Predictions, sp-1 and the headline were untouched. The page manifest agrees with gold's own scanned flag on 600/600 rows.

## Headline (all 600 rows, all 180 deviations; sp-1 strict)
| metric | value | Wilson 95% |
|---|---|---|
| strict recall = deviation recall | 41.7% (75/180) | 34.7-49.0% |
| strict precision | 89.3% (75/84 flags: 2 false on gold, 7 duplicates, 0 no-gold) | 80.9-94.3% |
| surfaced recall (separate, never counted as TP) | 65.0% (117/180) | 57.8-71.6% |
| automation coverage (gold rows with an automated verdict) | 86.3% (518/600) | |
| fail-closed / no verdict | 82 gold rows (78 unsure, 4 no finding); 82 reported unsure findings, all with hand-off; run_benchmark not_returned 4 | |
| hand-off (engineer-routing) rate | 12.2% (82/674 reported findings) | |
| exact-quote citation validity | 1152/1152 sources valid, 0 failures (run_benchmark incl. extraction: 1377/1377) | |
| wrong-but-confident (complies >= 0.7 on a non-complies row) | 28 (native 21, scanned 7); run_benchmark all-status 185 | |
80/85 anchor: NOT met (recall 41.7% < 80%; precision 89.3% >= 85%).

## Per trap kind (gold deviations: TP / surfaced / of which on scanned pages)
plain 29: 18/20/8 | table_vs_text 24: 10/17/7 | footnote 24: 14/20/4 | min_max 23: 13/18/5 | unit 23: 11/13/6 |
general_note 20: 0/6/14 | cross_reference 10: 0/6/4 | spec_footnote 10: 2/3/6 | unselected_option 10: 7/9/1 | addendum 7: 0/5/2

## Slices (secondary diagnostics; they do not replace the headline)
- Native-text slice (434 rows, 123 deviations): recall 61.0% (75/123, 52.2-69.1%); precision 90.4% (75/83,
  82.1-95.0%); surfaced 95.1% (117/123); automated verdicts 361/434 (83.2%); 73 rows unsure; WBC 21.
- Scanned slice (166 rows on the 40 image-only pages, 57 deviations): 0 deviations caught, 0 surfaced.
  Automated verdicts 157/166, NOT zero: the pipeline answered "missing" on 148 rows (95 gold complies, 48 gold
  deviates, 5 not applicable), "complies" on 8 (7 of them gold deviations), "deviates" on 1 (gold complies).
  Only 5 rows went to unsure with a hand-off; 4 had no finding. One flag, false: precision 0% (0/1, 0-79.4%),
  not "N/A" and not 100%.
- Plain reading: unreadable pages are reported as "missing evidence" rather than routed as unreadable. "missing"
  tells the engineer the submittal lacks the item, which is wrong for all 148 of these rows (gold has no missing row on a scanned page). The 7 confident
  "complies" on real deviations are the worst case. Under the protocol nothing is changed after this run.

## Compare (one line)
Set 9 A: recall 41.7%, precision 89.3% | set 8 (v1 = A, identical): 69.0% (116/168), 100.0% | set 7 v1: 47.1%, 63.5%.
