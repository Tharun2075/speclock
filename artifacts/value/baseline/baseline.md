# W30G baseline: manual vs SpecLock on 8 packages

Packages were picked before timing (selection.json, seed 3030): 6 text-layer (r12-s01 s03 s08 s10 s11 s20) and 2 scans (d12-s14, d12-s19). Text and scan are separate case studies.
Data is synthetic; error bar about +/-10 points. Eight packages is a small sample.

## What this is NOT
- **No human minutes were measured.** The manual reviews were done by an AI reviewer (a previous worker seat) that did not read gold or agent output. Its logged spans (timer_primary.jsonl, about 6-9 s active per package) are AI-reviewer spans, not a person's time. Making no hours-saved claim.
- **No double review exists** (r12-s01 and r12-s10 were selected for it; it was not done).
- **No manual review of the 2 scans exists**, so there is no manual-vs-machine comparison for scans.
- Human time to verify citations and resolve unsure rows was not measured.

## Machine (public entry `speclock check`, claude-sonnet-5-5, machine only)
| set | packages | gold deviations | strict recall (unsure = miss) | surfaced recall (deviates or unsure) | wall-clock median (range) | API cost median (range) |
|---|---|---|---|---|---|---|
| text-layer | 6 | 21 | 16/21 = 76% | 18/21 = 86% | 38.5 s (34.2-42.4) | $0.147 ($0.131-0.155) |
| scans | 2 | 14 | 0/14 = 0% | 12/14 = 86% | 66.6 s (60.6-72.5) | $0.074 ($0.073-0.074) |
Text-layer flags: 22 deviates, 16 on a gold deviation (strict precision 73%, from scores.json). Scans: 0 deviates flagged; every row came back unsure with a hand-off to the engineer of record (low-quality scan, send a better copy), so a human must read each one.

## Manual (AI reviewer, unverified time), text-layer only
Caught 18/21 gold deviations = 86%, flags 21, all 18 matched on gold rows (precision 86%). Matching used spec page plus parameter words (the sheets carry no quotes), so this is approximate.

## Reading
- On text-layer packages the machine's strict recall (76%) is below this manual sheet (86%) but its surfaced recall is equal (86%); the gap is rows withheld as unsure after a second quote check. Within the error bar, so no claim of better or worse.
- On scans the machine finds nothing it will commit to; it surfaces 86% as unsure. That is by design (fail closed) and costs human time we did not measure.
- Machine wall-clock and cost are measured; they are the only time and money numbers here.
Files: selection.json, timer_primary.jsonl, manual/, machine/, machine_run.log, scores.json (scripts/w30g_score.py).
