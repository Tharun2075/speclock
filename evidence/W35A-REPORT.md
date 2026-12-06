# W35A scan-vision report
Branch w35-scanvision (wt/scanvision, from w34-g12), flag SPECLOCK_SCAN_VISION (off by default; =1 deviates-only mode). Not pushed. Mode 2 not tried.
Method: weak image-only pages get one sonnet-5-5 vision transcription (cached). A flag needs a quote that verifies against the vision text. A "complies" on a vision page becomes unsure.
Tuned on d12 only. h12 scan and g12 scan each measured once.

| set (scan) | strict recall | surfaced | strict prec | gold-row prec | false clears | unsure | cite valid | cost |
|---|---|---|---|---|---|---|---|---|
| h12 off -> on | 15.7% -> 84.3% (59/70) | 70% -> 94.3% | 0.69 -> 0.80 | 1.0 -> 0.95 | 1 -> 1 | 106 -> 97 /200 | 100% (419/419) | $0.90 -> $2.19 |
| g12 off -> on | 25.7% -> 78.6% (55/70) | 80% -> 92.9% | 0.82 -> 0.75 | 0.95 -> 0.96 | 1 -> 0 | 111 -> 105 /200 | 100% (442/442) | $1.09 -> $2.21 |
| d12 (tuning) | 19.1% -> 72.6% | | 0.86 -> 0.84 | 0.97 -> 0.98 | not computed | | 100% | $2.29 -> $5.16 |

(g12 off baseline had 18/70 strict.) Cost per package (10 pairs): about $0.22 per pair on, about $0.10 off, so +$1.1 to +$1.3 per 10 pairs.
Caveats: unsure rate is still about 50% of all rows (non-deviation rows stay unsure). Duplicate flags rise, so strict precision moves 0.75 to 0.80. SCANNED slice: h12 48/56, g12 44/56 caught.
r12: text path untouched. Diff vs w34-g12 touches pdf.py only inside `_apply_ocr` behind the flag, plus citations (vision_pages empty off), compliance guard (acts only on vision pages). With the flag off no behaviour changes. r12 not re-run.
Tests: 270 passed, 1 skipped (excl. known test_w30h_trust). Gates met (false clears <=1, cite 100%): recommend turning the flag on for scanned inputs.
Paths: w35a/score-h12s-on.txt, score-g12s-on.txt, score2-*.txt (d12), run-d12.sh, run-hg.sh, score_hg.py, logs w35a/*.log.
API spend about $11.8 of $15 (d12 $7.4 + h12/g12 $4.4). Log: w35a/h12s-on.log, g12s-on.log.
