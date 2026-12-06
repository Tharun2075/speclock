# Dev false-flag audit (Wave 19B, 2026-12-05)

Scope: development sets 4, 5, 6 only (the only dev sets with saved flag-level outputs). Set 7 was not read, run or scored. No model was run. `scripts/score_protocol.py` (sp-1, last changed in commit d91acdf), `src`, prompts and gold are unchanged. These are mechanisms to disclose; they are not proof of what happened on set 7. Strict precision stays the headline metric and every flag below remains a false positive in it.

## 1. Re-score check (frozen scorer, saved outputs)
| set | output used | flags | TP | false flags | strict precision | recall | matches saved score |
|---|---|---|---|---|---|---|---|
| 4 | w17a/d4-base (frozen-baseline rerun) | 51 | 21 | 30 | 41.2% | 21/40 | matches w17a s-d4-base.json; original T7d (24/50, 48.0%) kept no dump |
| 5 | set5-dump (original T7e) | 35 | 32 | 3 | 91.4% | 32/47 | exact (T7e-protocol.json) |
| 6 | set6-dump (original T7f) | 38 | 28 | 10 | 73.7% | 28/70 | exact (T7f-protocol.json) |
| 4-6 pooled | | 124 | 81 | 43 | 65.3% | 81/157 | |

Wrong-but-confident reconstructed from the same outputs: 5 / 2 / 13, equal to `run_benchmark.score_compliance` on every set. Sets 1-3 keep only run-level counts (flags not saved): 5 flags/3 TP, 10/9, 7/6, so 4 false flags that cannot be classified.

Definition trap: the "about 90% dev precision" quoted in W17C is TP/(TP+false_on_gold) = 80/89 (gold-row precision). It leaves out duplicate and off-gold flags (set 4 baseline: 20 duplicates + 9 off-gold of 51). On the same dev outputs strict precision is 65.3% (81/124), close to set 7's 63.5% (33/52). Much of the apparent 90% to 63.5% drop is a change of definition, not a change of behaviour. Say strict on both or label gold-row precision.

## 2. Decomposition of the 43 false flags (exclusive categories)
Order of assignment: unsupported citation, look-alike, bracketed/option-not-selected, redundant copy, wrong requirement, right requirement/wrong verdict. Rules are in `build/w19b/audit4.py`; the two rule-flagged right-requirement rows were reassigned by reading (below).
| category | set 4 | set 5 | set 6 | pooled (of 43) |
|---|---|---|---|---|
| unsupported citation (a quote not on its cited page) | 0 | 0 | 0 | 0 |
| look-alike (flag on a gold look-alike complies row) | 0 | 0 | 0 | 0 |
| bracketed / option-not-selected (bracket in a quote, or gold n/a) | 5 | 2 | 3 | 10 |
| redundant copy of an already-caught gold deviation (verdict right, extra copy, one-to-one scoring counts it false) | 16 | 0 | 2 | 18 |
| wrong requirement, no gold row (off-gold) | 7 | 0 | 0 | 7 |
| wrong requirement, aligned to a sibling clause (flag fits a gold deviation that stayed uncaught: P6-2, 28, 259, 352, 354, 2.3.3-b) | 1 | 0 | 5 | 6 |
| wrong requirement, spurious best link (2.3.4.7 double vs single suction; P5-13 boiler type) | 1 | 1 | 0 | 2 |
| right requirement, wrong verdict | 0 | 0 | 0 | 0 |

Reading notes. Citations: all 124 flags have every quote verified on its page (0 unsupported). Sibling alignment: the flag states the 2-year prior-use or fire-listing clause but shares a quote with the neighbouring gold complies row, so the one-to-one pairing hands the flag to the wrong row and the true deviation row is also scored a miss (one event costs precision and recall). Off-gold set 4: its gold covers only requirements linked to rows, so 7 flags on real spec clauses (coupling type, cooler type, speed, transition type) cannot be scored and were not adjudicated (no model run). The 10 bracket/option rows are spec options the project did not select (boiler type, sprinkler K-factor, vacuum vs SF6), mostly confidence 0.6-0.8.

## 3. By generator and trap kind
| set | style | flags | TP | false | strict | gold-row | dominant cause |
|---|---|---|---|---|---|---|---|
| 4 | real UFGS specs, datasheet-based submittals, linked-row gold | 51 | 21 | 30 | 41.2% | 95.5% | redundant copies (16) and off-gold (7) |
| 5 | synthetic, complete gold | 35 | 32 | 3 | 91.4% | 100% | option-not-selected |
| 6 | synthetic, clause-level complete gold, 20 look-alike complies | 38 | 28 | 10 | 73.7% | 77.8% | sibling alignment (5), option n/a (3) |
Trap kind: gold rows with a trap tag that are not deviations (set 4: 15, set 5: 12, set 6: 20 look-alike) produced 0 false flags (0/47). All aligned false flags sit on trap-none rows. Deviations caught by trap kind, pooled: min-max 22/32, unit 15/32, table-vs-text 18/32, footnote 12/30, plain/none 14/31 (these are recall, shown only to place the false flags). On dev data a look-alike mixture does not explain false flags; set 7's own mixture was not examined.

## 4. Wrong-but-confident vs false flag (do not add or compare them)
- False flag: a finding with status deviates that is not aligned to a gold deviates row (strict precision numerator excludes it). Counts flags, any confidence, over complete gold including n/a rows.
- Wrong-but-confident (run_benchmark): a gold row in `submittal_pairs` whose aligned finding has a different status, is not unsure, and has confidence >= 0.7. Counts gold rows, in both directions.
- Overlap on dev: only a false flag aligned to a non-deviates gold row with confidence >= 0.7 is in both: set 4: 1, set 5: 0, set 6: 4 (5 of 43 false flags; 5 of 20 WBC rows). The other 15 WBC rows are not false flags: confident complies on a gold deviation (1+2+7 = 10, missed deviations) and confident missing (5). 38 false flags are not WBC (duplicates, off-gold, n/a rows, confidence < 0.7). So 27 WBC vs 19 false flags on set 7 are different quantities and need not nest.

## 5. Appendix diagnostic (not a second precision)
Right requirement, wrong verdict: 0 of 43 false flags (0 of 124 flags). The rule flagged 2; on reading both flags state a different requirement from the matched gold row. Nothing here changes strict precision.

## 6. To disclose, and what is not shown
Disclose: dev "90%" was gold-row precision; strict dev is 65.3% pooled. Strict scoring penalises redundant copies (18 of 43) and sibling alignment (6 of 43), where the verdict is plausibly right. Option-not-selected clauses (10) are a real model weakness. Not shown: the cause of set 7's 19 false flags; sets 1-3 flag detail; adjudication of off-gold flags.
Reproduce: `.venv/bin/python -I build/w19b/audit4.py <dir with unsealed sets 4-6 in u4/u5/u6>` after `scripts/heldout_seal.py unseal`.
