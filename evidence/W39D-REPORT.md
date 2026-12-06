# W39D citecheck: why 287/442, and the answer

## Reason (exact)
The W39A scorer (w39a/score_g12_wt.py) put wt/scanprec/src first on sys.path, but score_protocol.py and run_benchmark.py do `sys.path.insert(0, ROOT/"src")` for the MAIN tree when imported, so `speclock` loaded from main speclock/src (W29F, no scan-vision code; PageIndex had no vision_pages). The g12 scan docs were then indexed with plain tesseract text, not the vision transcripts the run quoted from. 155 scan-page quotes failed (442-287). It was not a path/page-number issue and not the dumps.
Fix: use wt/scanprec/scripts AND src, assert `speclock.__file__` is the worktree, SPECLOCK_SCAN_VISION=1, SPECLOCK_VISION_CACHE = copy of build/w35a/vcache (139 transcripts, all hit; ANTHROPIC key unset, so no live call was possible). Committed as scripts/w39/score_g12_scan.py on w39-scanprec. Outputs: w39d/s2-rp.txt (baseline), w39d/s2-sp.txt (new), w39d/diff.txt.

## Numbers (g12 scan, same frozen logic)
| | valid citations | strict precision | flags | recall |
|---|---|---|---|---|
| baseline dump | 442/442 (100%) | 77.5 | 71 | 78.6 (55/70) |
| new dump (flag on) | 435/435 (100%) | 90.2 | 61 | 78.6 (55/70) |
Baseline 442/442 reproduces. Valid new vs baseline: 435 vs 442 absolute, rate 100% both.
Side finding: with the corrected code path baseline precision is 77.5 (71 flags), not the 75.3 (73 flags) in W39A/W36A; the +14.9 precision gain is +12.7 on like-for-like code (still over the +5 gate). Cause of the 2-flag baseline shift not chased (scripts identical; src differs). Recall, false clears, unsure unchanged.

## The 7 missing citation sources
All 7 are exact duplicates: the same (doc, page, quote) is carried by the surviving merged row in the new run (sources merged, per fold). Each pair was a DUP row (`2.2.x unsure` + `2.9-rN deviates`, or reverse):
- s01 p4 "914 MBH DS-129" (2.2.A-r1 / 2.9-r1); s01 p2 "237 psi DS-107" (2.2.N-r1 / 2.9-r6); s01 p3 "61 in DS-170" (2.2.S-r1 / 2.9-r8)
- s04 p2 "311 fpm DS-114" (2.2.C-r1 / 2.9-r1); s04 p4 "1.99 in DS-108" (2.2.D-r1 / 2.9-r2)
- s06 p3 "682 MBH DS-163" (2.2.R-r1 / 2.9-r8); s06 p4 "32 years DS-115" (2.2.T-r1 / 2.9-r9)
Each is still present in the new dump's source set, so no claim lost its citation; the only drop is the duplicate count (442 -> 435).

## Answer
SPECLOCK_SCAN_PRECISION loses 0 valid citations (0 invalid on either side; 7 duplicate copies merged). Citation gate: pass, 100% both. Not done: cf judge auto on 7651547 (chair). Spend $0, no model calls.
Caveat: 'still present' is by source-set membership over the whole new dump (diff.txt), not a per-row id mapping. vcache copy deleted; rerun needs a fresh copy of w35a/vcache.

STATUS: DONE
