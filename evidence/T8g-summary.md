# Set 8 (heldout8, tag T8g): one run under PROTOCOL-AMENDMENT-2 (Wave 21A)

Set 8 is internal synthetic confirmation (programmatically injected deviations), not field validation.
Run once, never rerun. Published as it came out.

## Order kept
1. Clean tree at 10964da = tag speclock-frozen-v4. Hashes re-checked before access and equal to the amendment:
   src/ 879af47d...1fe6, prompts/ d61a6e3e...49d4b, score_protocol.py c2fded49...0a46, derive_precision.py 8173e61d...00dd,
   run_benchmark.py f1def0ae...dcfd, heldout_seal.py e2e471b9...150b, archive 76302e27...8ede4. Gate: T6-pass.json present,
   amendment2_committed() = True.
2. v1 run once: `run_benchmark.py --mode cloud --set heldout8`, SPECLOCK_ONLY_COMPLIANCE=1, SPECLOCK_PRED_DUMP set, every
   SPECLOCK_* flag unset (claude-sonnet-5-5, effort medium, verifier AB by code default). 2026-12-05 04:18:07Z to 04:29:17Z,
   rc 0, 904,524 tokens, $3.56, 670 s. Run summary: evidence/T8g-compliance-cloud.json.
   Two compliance batches failed inside the frozen pipeline (one model refusal, one invalid JSON after 2 attempts); the
   pipeline handled them as designed (not_returned 0). Not an infra failure; no rerun.
3. Candidate derived from v1's saved rows: `derive_precision.py derive --dump v1 --out cand --dedup --align`
   -> 24 pairs, 480 findings in, 480 reported, 0 merges, 0 alignment demotions (160 extracted requirements loaded).
   The candidate files are byte-identical to v1. Both hashed at 04:29:26Z, before sp-1 scoring: evidence/T8g-pred-hashes.txt
   (commit 8094e87).
4. Unsealed once through heldout_seal.py into a scratch dir; gold sha256 7a0f00bd...ebb7 matches T8g-gold.sha256.
   Scored with frozen score_protocol.py (sp-1 strict, no adjudication: 0 no-gold flags) and derive_precision.py compare/bands.
   Scratch dir deleted by exact path.

## Results (strict sp-1; gold 168 deviates of 408 pair rows, 480 rows with n/a)
| metric | v1 | candidate (DEDUP + ALIGN) |
|---|---|---|
| strict recall | 69.0% (116/168), Wilson 61.7-75.5% | same |
| strict precision | 100.0% (116/116 flags), Wilson 96.8-100.0% | same |
| false flags (on gold / duplicate / no-gold) | 0 / 0 / 0 | same |
| wrong-but-confident (conf >= 0.7) | 2 | 2 |
| citation failures (citations.check_source) | 0 | 0 |
| run_benchmark citation validity | 1169/1169 sources | n/a (same rows) |
| surfaced recall (flagged or handed off) | 98.8% (166/168), Wilson 95.8-99.7% | same |
| unsure answers (run_benchmark `unsure`) | 61 | same |
| true deviations lost vs v1 | - | 0 (gained 0) |
| accuracy by status | deviates 116/168, complies 194/204, missing 35/36 | same |

Raw vs processed: raw = the candidate's raw_findings (unchanged v1 rows) and processed = reported findings after DEDUP+ALIGN.
Both score identically (evidence/T8g-compare.json, compare_raw and compare_processed), because nothing merged or was demoted.

Paired (row by row, gold deviates): TP->TP 116, FN->FN 52, TP->FN 0, FN->TP 0 (evidence/T8g-paired.json).

Per trap kind (strict TP / gold deviates; v1 = candidate):
| trap | TP/gold | recall | Wilson 95% |
|---|---|---|---|
| plain | 31/33 | 93.9% | 80.4-98.3% |
| unit | 31/33 | 93.9% | 80.4-98.3% |
| table_vs_text | 22/34 | 64.7% | 47.9-78.5% |
| min_max | 20/34 | 58.8% | 42.2-73.6% |
| footnote | 12/34 | 35.3% | 21.5-52.1% |
No false flags in any trap kind, so per-trap precision is 100% throughout.

## Ship rule (PROTOCOL-AMENDMENT-2, evaluated once, literally)
(a) zero citation failures: 0, MET. (b) strict precision >= v1 + 5 points: 100.0% vs 100.0% (+0.0), NOT MET.
(c) <= 1 true deviation lost: 0, MET. (d) no rise in wrong-but-confident: 2 -> 2, MET.
=> **frozen v1 ships.** The bundle stays off by default. On set 8 it changed nothing: set 8 has one obligation per paragraph
and no redundant or misaligned flags, so neither DEDUP nor ALIGN had anything to act on.

## Frozen review bands on set 8 (deviates flags; k true / n; v1 = candidate)
| band | score range | k/n | strict precision | Wilson 95% | dev v1 (calibration-dev.md) |
|---|---|---|---|---|---|
| A | >= 0.90 | 55/55 | 100.0% | 93.5-100.0% | 78.0% (64.8-87.2%) |
| B | 0.70-0.90 | 55/55 | 100.0% | 93.5-100.0% | 60.3% (47.5-71.9%) |
| C | 0.50-0.70 | 6/6 | 100.0% | 61.0-100.0% | 43.8% (23.1-66.8%) |
| D | < 0.50 | 0/0 | n/a | n/a | n/a |
Reading: no band is wrong on set 8, so the bands cannot be told apart here (no ordering test possible); every band is at or
above its dev interval. The bands remain a review-queue order, not probabilities.

## Reading (plain)
- On this synthetic set v1 raised no false flag at all. Its weakness is recall: 52 deviations missed, 50 of them handed off
  as unsure (surfaced 166/168), so the reviewer still sees them. Footnote traps are the weakest kind (35%).
- Set 8 precision (100%) is far above set 7 (63.5%) and dev (65.3%); the difference is the set (clean one-obligation
  paragraphs, no sibling clauses), not the code. Do not quote 100% as a field number.

## Files
evidence/T8g-pred-hashes.txt, T8g-compliance-cloud.json/.md, T8g-protocol-v1.json, T8g-protocol-candidate.json,
T8g-compare.json, T8g-paired.json. Dumps and logs: build/w21a/ (v1/, cand/, raw/, *.log, *.sh). No edits to gold, scorer,
prompts or src.
