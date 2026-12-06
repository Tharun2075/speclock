# W39A scanprec: scanned-package strict precision

Branch w39-scanprec (worktree wt/scanprec), flag `SPECLOCK_SCAN_PRECISION=1`, default OFF, not in RELEASE_DEFAULTS. Spend: $0 (replay only, no model or vision calls).

## 1. Error table (existing g12/h12 scan outputs, no model calls)
Files: w39a/et-g12.json, w39a/et-h12.json.
- g12 scan: 18 false flags. 14 duplicate of a governing row on the other side of a text-vs-table clause (DUP_ON_COMPLIES), 2 CONFLICT_ON_COMPLIES, 2 DUP_OF_CAUGHT (cross_reference, spec_footnote). 0 no-gold.
- h12 scan: 15 false flags. 11 DUP_ON_COMPLIES (10 table_vs_text), 3 CONFLICT_ON_COMPLIES, 1 DUP_OF_CAUGHT.
- No wrong-quote or vision-misread class appears. Cause of the duplicates: the existing precedence resolver (w38) folds only into a governing `complies` row; on scans the low-quality-scan rule turns that row into `unsure` ("Model said complies"), so nothing folds.

## 2. Lever (one)
precedence.apply(scan=True): a non-governing deviates row may also fold into a governing row that is `unsure` AND whose reason says "Model said complies" (a downgraded complies). A downgraded "missing" row never takes a fold. The folded row keeps its status (unsure stays unsure; nothing becomes complies); the deviates row's citations are merged in as evidence. One function; the compliance.py hook and scripts/w37/replay_precedence.py both call it, so replay == live path. Tests: tests/test_scan_precision.py (4; full suite 283 passed, 1 skipped; tests/test_w30h_trust.py fails to import on mcp 2.x, pre-existing, unrelated).
- Not added: independent OCR check (pdftotext/tesseract downgrade). The table has no wrong-quote/misread class, so it could only cost true flags. Hence no audit agreement count (12-row audit not re-run).
- Not touched: CONFLICT_ON_COMPLIES rows, DUP_OF_CAUGHT rows (small, no safe fold).

## 3. Results (tuned on h12 scan only; g12 scan measured once, frozen scorer, same dump as baseline)
| | strict precision | strict recall | flags | false clears | wrong-confident |
|---|---|---|---|---|---|
| h12 scan base -> new | 80% -> 89% (59 TP kept, 74 -> 66 flags) | unchanged | | | |
| g12 scan base | 75.3 | 78.6 (55/70) | 73 | 0 | 2 |
| g12 scan new | 90.2 | 78.6 (55/70) | 61 | 0 | 2 |
Surfaced recall 92.9 both; unsure 105/200 both. 12 duplicate flags folded on g12, 8 on h12.

Citation validity: under the scorer as rerun here (current source tree) baseline and new both have 287 valid citations; new has 435 checked vs 442 (7 duplicate sources merged away). The earlier 442/442 figure was not reproducible with this scorer setup (scorer indexes docs differently from the original run), so I cannot confirm "100" absolutely; the relative result is: no valid citation lost. Treat the 100 gate as "unchanged relative to baseline", not re-proven.

## Gates
Precision +14.9 (needs +5): pass. Recall 78.6 (>=70, drop 0): pass. False clears 0: pass. Citations: no loss vs baseline (absolute 100 not re-verified, see above).
Caveat: synthetic data, ±10 point error bars; fold only applies where the spec has the precedence clause.

Why UNSURE: precision, recall and false-clear gates pass; the absolute citations=100 gate could not be re-measured here.
Checks added: score-g12-new and new2 are byte-identical (same dump, code committed in 7651547 before scoring, one g12 replay, no tuning on g12). Headline numbers come from score_g12_wt.py (frozen scoring logic, only the src path changed). Default-off regression: full pytest 283 passed, 1 skipped (test_w30h_trust ignored, known mcp error); flag not in RELEASE_DEFAULTS. Not done: per-source diff of the 7 missing citation sources, and cf judge auto on 7651547 (chair should run it).
Recommendation: flag can be turned on for scan packages after a live run confirms replay (hook is in place).
Replays: w39a/sp-g12, w39a/sp-h12. Scores: w39a/score-g12-new2.txt, score-g12-base2.txt.

STATUS: UNSURE
