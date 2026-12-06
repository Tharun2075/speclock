# SpecLock claims sheet (source of truth; Wave 19A, value rows 20D, set 8 21A, sync 22A, set 9 lead and OCR status Wave 26A, 2026-12-05)

Every public number (README, JUDGE-PACKET, JUDGE-START, deck, film, Devpost story, tuning log) is copied from this table.
A number not in this table does not go into a public file. Repo copy: speclock/CLAIMS.md (identical to build/CLAIMS.md).
Paths are relative to the speclock repo root. Every number is labelled with its set, its candidate and its run.

## Lead (product first, then the shipping result)

Product lead: **exact-quote verification, fail-closed citations and engineer escalation.** Every finding cites a page and an
exact quote that is checked against the PDF; a quote that is not found is dropped, never guessed; an uncertain row goes to the
engineer of record; a bid recommendation always needs human approval.

Lead accuracy sentence (copy verbatim; Wave 26A):

> "On sealed synthetic set 9, run once (30 submittals, 600 gold rows, 180 deviations; harder than our earlier sets, with 31% of submittal pages scanned images), candidate A (v1 + dedup + align guard, no OCR) found 75/180 deviations: strict recall 41.7% (Wilson 95% 34.7-49.0%), strict precision 89.3% (75/84, Wilson 80.9-94.3%), with 1152/1152 citations valid and 28 wrong-but-confident passes. On text pages it found 61.0% of deviations at 90.4% precision and surfaced 95.1% to a reviewer; on scanned pages it found 0, because candidate A had no OCR and wrongly answered 'missing'. This did not meet our recall >= 80% / precision >= 85% target and is not field validation."

OCR status sentence (copy verbatim beside the lead):

> "After the set 9 run we added an OCR front-end and a rule that a page with no usable text turns 'missing' and 'complies' into 'unsure' (both merged on main). They were checked only on our dev text PDFs (output byte-identical) and on our own synthetic scans, and were NOT re-scored on set 9, so the set 9 numbers describe candidate A without OCR."

Selection sentence (copy verbatim):

> "Candidate B (context builder, unit comparator, one adjudication pass over unsure rows) was built and failed its pre-committed dev gate (recall 59.9% vs 70% needed, precision 65.3% vs 85% needed), so candidate A shipped. Sets 7 and 8 are burned selection and confirmation evidence: set 7 (v1: recall 47.1%, precision 63.5%) and set 8, an easier set (v1: recall 69.0%, precision 100%), whose 100% precision is not a headline."

Film/voice form (S10, 396 characters): "On sealed set 9, run once: 30 synthetic submittals, 180 deviations, nearly a third of submittal pages scanned. The shipped build found 75: recall 41.7 percent, precision 89.3 percent, every citation valid. On text pages, recall was 61 percent. On scanned pages, zero: that build had no OCR. OCR came later and is not scored on set 9. Our 80 percent recall target is not met. Not field validation."

## Shipping result: set 9 (sealed, run once, candidate A, no OCR; Wave 24A)

| # | Claim | Number | Source file |
|---|---|---|---|
| N1 | Set 9 size | 30 submittal pairs (10 specs), 600 gold rows, 180 gold deviations; 40 of 130 submittal pages (30.8%, "31%") are image-only scans; 166 gold rows (57 deviations) cite a scanned page | evidence/T9g-seal.md; evidence/T9g-summary.md |
| N2 | Why harder | 10 trap kinds incl. general notes, cross references, addenda, spec footnotes, unselected options, plus scanned pages | evidence/T9g-seal.md; evidence/T9g-summary.md |
| N3 | Candidate A strict recall | 41.7% (75/180), Wilson 95% 34.7-49.0% | evidence/T9g-protocol-A.json (strict_recall 0.4167); evidence/T9g-report-A.json |
| N4 | Candidate A strict precision | 89.3% (75/84 flags: 2 false on gold, 7 duplicates, 0 no-gold), Wilson 95% 80.9-94.3% | evidence/T9g-protocol-A.json (strict_precision 0.8929) |
| N5 | Citations valid | 1152/1152 cited sources found on their page (0 failures; incl. extraction 1377/1377) | evidence/T9g-summary.md; evidence/T9g-compliance-cloud.json |
| N6 | Wrong-but-confident passes | 28 (answered complies at confidence >= 0.7 on a gold row that does not comply; 21 text pages, 7 scanned) | evidence/T9g-report-A.json (wbc_complies 28) |
| N7 | All-status confident wrong answers (run_benchmark definition used for set 7's 27) | 185 (counts confident wrong 'missing' answers too, most of them on scanned pages); not comparable with N6 | evidence/T9g-compliance-cloud.json (wrong_but_confident 185) |
| N8 | Surfaced recall (flagged or handed off; safety metric, never a TP) | 65.0% (117/180), Wilson 57.8-71.6% | evidence/T9g-summary.md |
| N9 | Automation coverage / hand-off rate | 86.3% (518/600 rows with an automated verdict) / 12.2% (82/674 reported findings handed off) | evidence/T9g-summary.md |
| N10 | Text-page slice (434 rows, 123 deviations; secondary; overlapping slice, do not sum with N11 or per-trap rows) | recall 61.0% (75/123, Wilson 52.2-69.1%), precision 90.4% (75/83, 82.1-95.0%), surfaced 95.1% (117/123) | evidence/T9g-summary.md; evidence/T9g-report-A.json |
| N11 | Scanned slice (166 rows, 57 deviations; secondary; overlapping slice, do not sum) | 0 caught, 0 surfaced. Candidate A had no OCR and answered 'missing' on 148 rows (wrong for all 148), 'complies' on 8 (7 on real deviations), 'deviates' on 1 (false); only 5 went to unsure. These pages did NOT fail closed | evidence/T9g-summary.md |
| N12 | Anchor 80% recall / 85% precision | NOT met (recall 41.7% < 80%) | evidence/T9g-summary.md |
| N13 | Weakest trap kinds (TP/gold) | general_note 0/20, cross_reference 0/10, addendum 0/7, spec_footnote 2/10 | evidence/T9g-summary.md |
| N14 | Run and spend | one run 2026-12-05 11:07-11:18Z, rc 0, no resume, no rerun; 751,218 tokens, $3.09; prediction hashes committed before scoring (4974e0e) | evidence/T9g-summary.md; evidence/T9g-pred-hashes.txt |
| N16 | Scorer columns in the README/deck tables (same run) | compliance 55.2% (331/600 rows right), gold-row precision 97.4% (75/77), extraction recall 100.0% / precision 90.2%, unsure 78, not returned 4, 636 s | evidence/T9g-compliance-cloud.json; evidence/T9g-protocol-A.json |
| N15 | Protocol | committed before the run: evidence/PROTOCOL-AMENDMENT-4.md (tag speclock-frozen-v5, artifact hash ac01db97...c0c9); any OCR-enabled system is a different candidate, outside this evaluation | evidence/PROTOCOL-AMENDMENT-4.md |

## Candidate selection (dev sets 4-6 pooled, before set 9; Wave 23A)

| # | Claim | Number | Source file |
|---|---|---|---|
| A1 | Candidate A = frozen v1 + SPECLOCK_DEDUP + SPECLOCK_ALIGN_GUARD (deterministic, no extra model calls) | dev strict recall 51.6% (81/157), strict precision 74.3% (81/109) | build/W23A-REPORT.md; evidence/W23A-dev-AB.json |
| A2 | Candidate B (SPECLOCK_BUNDLE_B: context builder, atoms, unit comparator, bracket scoping, one adjudication pass over unsure rows) | dev strict recall 59.9% (94/157; needed >= 70% and +10 points), strict precision 65.3% (94/144; needed >= 85%), surfaced 78.3% (needed >= 95%): FAILED gates 1-3 | evidence/W23A-dev-AB.json; evidence/PROTOCOL-AMENDMENT-3.md |
| A3 | Outcome | A shipped and was frozen for set 9; B stays in the code, default OFF, not part of the shipped artifact | evidence/PROTOCOL-AMENDMENT-4.md |

## Historical: main build (ca0d8d3, OCR on, Sonnet only, no flags): tuning set 1 and development set (W29E, W29F; 2026-12-05); superseded by the W31 rows below

Not the shipping tag (candidate A, set 9). A different build on different sets: never pooled with set 9.

| # | Claim | Number | Source file |
|---|---|---|---|
| X1 | tuning set 1: synthetic ordinary text-layer PDFs, 24 pairs, 480 rows, 84 deviations (17.5%); one scored run, nothing tuned after seeing it; error bar about +/-10 points; answer key audit disagreed on 2/480 rows | strict recall 71.4% (60/84), surfaced 81.0% (68/84) | evidence/W29E-r12-result.json |
| X2 | tuning set 1 precision | strict 70.6% (60 of 85 flags; the 25 extra flags are duplicates on rows already caught); gold-row precision 100%; 0 false alarms | evidence/W29E-r12-result.json |
| X3 | tuning set 1 safety | 5 confident false clears; 29 unsure rows (6.0%); citations 1047/1047 valid | evidence/W29E-r12-result.json |
| X4 | development set: hard development set (looked at, not held out); 83% of deviations on photographed scanned pages; 35% deviations; not like-for-like with tuning set 1 | strict recall 17.3% (29/168), surfaced 71.4% (120/168), strict precision 82.9%, citations 581/581 | evidence/W29F-d12-dev.json |
| X5 | Known limits (tuning set 1 caught/gold) | general notes 0/10, min/max 2/9; photographed scans (development set 17.3%) | evidence/W29E-r12-result.json, evidence/W29F-d12-dev.json |
| X6 | Not claimed | engineer-confirmed precision; time saved; "held-out" for development set | n/a |
| X7 | Human review time | not measured by us; industry figures only: BuildSync 2026-03-24 (complex equipment submittal 4-8+ h, simple 30 min-1.5 h), US DOE ASHRAE 90.1 manual V05 (1-2 to 21+ h, energy-code review, loose fit), Buildcheck 2026-09-29 (2-3 weeks allowed, 50-100 submittals on a simple office renovation); several vendors who sell AI review, not our measurement; not published: RTU or switchgear alone, human miss rate, novice versus expert time; Build-Review 30-40% first-pass rejection UNVERIFIED | claims/claims.json (human_review_time) |

## OCR front-end (added AFTER the set 9 run; Wave 25A, merged on main 710833f; NOT scored on set 9)

| # | Claim | Number | Source file |
|---|---|---|---|
| R1 | What it is | tesseract OCR on pages with almost no text layer and >= 25% image cover; digits read below 85 confidence shown as [?]; pages below 70 confidence withheld | src/speclock/parsers/ocr.py |
| R2 | No-usable-text rule | if any submittal page has no usable text (OCR off, or OCR confidence < 70), every 'missing' and 'complies' row becomes 'unsure' with a hand-off; 'deviates' rows are unchanged | src/speclock/compliance.py low_quality_scan(); tests/test_ocr.py |
| R3 | Text-PDF parity | page text, tables, prompt page block and citation index byte-identical with OCR off, OCR on and the pre-change code (dev sets 4-6: 39 PDFs, 342 pages; repo PDFs: 40 PDFs, 531 pages) | evidence/W25A-parity-dev.json; evidence/W25A-parity-repo.json |
| R4 | Our own synthetic scans | 6 seeded submittals, 18 pages, 3 scan variants: gold quotes resolved 39/51, 34/51, 35/51 | evidence/W25A-ocr-regression.json |
| R5 | Not measured | no rerun on set 9 or any sealed set; no real phone or copier scans; a value can still be misread with high confidence | build/W25A-REPORT.md |
| R6 | Defaults on main | SPECLOCK_OCR on (only when tesseract is installed; SPECLOCK_OCR=0 turns it off); SPECLOCK_DEDUP and SPECLOCK_ALIGN_GUARD still OFF by default, so candidate A needs both set to 1 | src/speclock/parsers/ocr.py ocr_enabled(); src/speclock/precision.py |

## Burned evidence: set 7 (selection set, sealed, run once, v1)

| # | Claim | Number | Source file |
|---|---|---|---|
| C1 | Set 7 size | 10 submittal pairs, 320 gold rows, 70 gold deviations | evidence/T7g-summary.md; evidence/T7g-baseline.json (compliance_rows 320, deviation_gold 70) |
| C2 | v1 strict recall | 47.1% (33/70) | evidence/T7g-protocol-baseline.json (strict_recall 0.4714) |
| C3 | v1 strict precision | 63.5% (33/52 flags) | evidence/T7g-protocol-baseline.json (strict_precision 0.6346) |
| C4 | v1 false flags on gold rows | 19 (52 flags - 33 true; 0 duplicate, 0 no-gold) | evidence/T7g-protocol-baseline.json (false_on_gold 19) |
| C5 | v1 wrong-but-confident (run_benchmark all-status) | 27 | evidence/T7g-baseline.json (wrong_but_confident 27) |
| C6 | v1 citation failures | 0 (589/589 quotes found; verify_citations 10/10 pairs PASS) | evidence/T7g-summary.md |
| C7 | v1 surfaced recall (safety metric, flagged or handed off) | 60.0% (42/70) | evidence/T7g-baseline.json (surfaced_deviation_recall 0.6) |
| C8 | v1 unsure hand-offs / not returned | 32 / 116 | evidence/T7g-baseline.json |
| C9 | Rescue (experimental, disabled) strict recall / precision on set 7 | 55.7% (39/70) / 66.1% (39/59) | evidence/T7g-protocol-candidate.json |
| C10 | Rescue vs v1, paired | +6 TP, 0 lost, 1 extra non-true flag (a duplicate); WBC 27 | evidence/T7g-summary.md; evidence/T7g-paired.json |
| C11 | Selection rule (hashed before access) | (a) +6 TP MET; (b) precision >= 85%: 66.1% NOT MET; (c) 0 citation failures MET; (d) WBC 27 <= 29 MET -> v1 kept over rescue | evidence/PROTOCOL-AMENDMENT.md; evidence/T7g-summary.md |
| C12 | Original targets | 80% recall / 85% precision anchor NOT met (either version) | evidence/T7g-summary.md |
| C13 | Spend on set 7 | $1.81 v1 run, $1.12 rescue derivation | evidence/T7g-summary.md |

## Burned evidence: set 8 (confirmation set, sealed, run once, v1; easier; never pooled)

| # | Claim | Number | Source file |
|---|---|---|---|
| S1 | Set 8 size | 24 submittal pairs, 480 gold rows (408 without n/a), 168 gold deviations | evidence/T8g-seal.md; evidence/T8g-summary.md |
| S2 | v1 strict recall | 69.0% (116/168), Wilson 95% 61.7-75.5% | evidence/T8g-protocol-v1.json (strict_recall 0.6905) |
| S3 | v1 strict precision | 100.0% (116/116 flags), Wilson 95% 96.8-100.0%; not a headline | evidence/T8g-protocol-v1.json (strict_precision 1.0) |
| S4 | v1 wrong-but-confident | 2 | evidence/T8g-compliance-cloud.json; evidence/T8g-compare.json |
| S5 | v1 citation failures | 0 (1169/1169 sources valid) | evidence/T8g-compare.json; evidence/T8g-compliance-cloud.json |
| S6 | v1 surfaced recall (flagged or handed off) | 98.8% (166/168) | evidence/T8g-compliance-cloud.json |
| S7 | Per trap strict recall (v1) | plain 31/33, unit 31/33, table_vs_text 22/34, min_max 20/34, footnote 12/34  (overlapping slices: a row can sit in several; do not sum) | evidence/T8g-paired.json |
| S8 | Precision bundle (DEDUP + ALIGN, derived from v1 rows) | identical to v1: 0 merges, 0 demotions, 0 lost, 0 gained | evidence/T8g-compare.json; evidence/T8g-summary.md |
| S9 | Ship rule (PROTOCOL-AMENDMENT-2) | precision +0.0 points (needs +5) NOT MET -> v1 kept at that point | evidence/PROTOCOL-AMENDMENT-2.md; evidence/T8g-summary.md |
| S10 | Review bands on set 8 (v1) | A 55/55, B 55/55, C 6/6, D 0/0 (bands not separable here) | evidence/T8g-summary.md |
| S11 | Spend on set 8 | $3.56 v1 run (904,524 tokens); bundle derivation $0 | evidence/T8g-compliance-cloud.json |

Set 8 is easier (one requirement per paragraph, no duplicates, generator-clean); its 100% precision is not a field or headline number.

## Precision bundle, review bands and offline status (Wave 20B; set 8 check 21A; set 9 as part of candidate A 24A)

| # | Claim | Number | Source file |
|---|---|---|---|
| P1 | Precision bundle (SPECLOCK_DEDUP + SPECLOCK_ALIGN_GUARD, deterministic, no model calls) on dev sets 4-6 pooled | strict precision 65.3% -> 74.3% (81/124 -> 81/109 flags), wrong-but-confident 20 -> 17, 0 true deviations lost, 0 citation failures | evidence/calibration-dev.md; evidence/PROTOCOL-AMENDMENT-2.md |
| P2 | Precision bundle on set 8 | +0.0 points (0 merges, 0 demotions) | evidence/T8g-summary.md |
| P2b | Precision bundle status now | part of candidate A (shipped, frozen for set 9); still OFF by default in code: set SPECLOCK_DEDUP=1 SPECLOCK_ALIGN_GUARD=1 | evidence/PROTOCOL-AMENDMENT-4.md; src/speclock/precision.py |
| P3 | SPECLOCK_OPTION_GUARD | DROPPED on dev: it lost 3 true deviations | evidence/PROTOCOL-AMENDMENT-2.md |
| P4 | Rescue step | stays OFF (experimental, disabled; failed the set 7 85% precision bar) | CLAIMS C9-C11 |
| B1 | Review bands (frozen before scoring: A >= 0.90, B 0.70-0.90, C 0.50-0.70, D < 0.50); a review-queue order, not a probability | dev v1 pooled strict precision per band: A 39/50 78.0% (Wilson 64.8-87.2%), B 35/58 60.3% (47.5-71.9%), C 7/16 43.8% (23.1-66.8%), D 0/0 | evidence/calibration-dev.md |
| B2 | Review bands on set 8 (v1) | A 55/55, B 55/55, C 6/6, D 0/0: set 8 cannot show sorting | evidence/T8g-summary.md; CLAIMS S10 |
| O1 | Offline mode status | "Assist only: retrieval and citation support; no compliance verdicts" (printed before upload, carried in every export); reason: offline deviation precision 45.5% (10/22) on evaluation set 2 | src/speclock/config.py ASSIST_ONLY_STATUS; evidence/T7b-offline.json; tests/test_precision_flags.py |
| F1 | Demo film | under 5:00, replay of a recorded run; S10 card and voice show the set 9 lead (candidate A, no OCR) and the OCR status; no by-hand hours figure | video/VO.txt; video/make_shots.py; video/make_film.py |

## Development results (scoped; never pooled with sets 7, 8 or 9, never the shipping result)

Sets 1-6 are all development data (each was looked at; sets 4-6 were used to tune Wave 17 and to pick candidate A over B).

| # | Claim | Number | Source file |
|---|---|---|---|
| D1 | v1 on dev sets 4-6, pooled | about 51% recall (80/157 = 51.0%); strict precision 65.3% (81/124 flags), gold-row precision 89.9% (80/89) | evidence/dev-fp-audit.md section 1; evidence/PROTOCOL-AMENDMENT.md |
| D2 | Rescue on dev sets 4-6, pooled | 65.6% recall (103/157), gold-row precision 90.4% (103/114); strict precision not measured | evidence/PROTOCOL-AMENDMENT.md; evidence/tuning-log.md Wave 17C |
| D3 | Per-set v1 first runs (sets 1-6) | as in the README evaluation-sets table (sets 5/6: 68.1% / 40.0% recall, 91.4% / 73.7% precision) | evidence/T7*-cloud.json; `python3 deck/build_deck.py --heldout` |
| D5 | Dev false flags, v1 sets 4-6 (43 of 124 flags) | 18 redundant copies of an already-caught deviation, 10 bracketed / option-not-selected, 15 wrong requirement, 0 look-alike, 0 unsupported citation | evidence/dev-fp-audit.md section 2 |
| D4 | Rescue seeded gate | TP 22/22/22, FP 2/3/2: strict FAIL (FP <= 2) | evidence/PROTOCOL-AMENDMENT.md "Seeded smoke" |

## Definitions

- Strict recall = gold deviations answered `deviates` / all gold deviations. Strict precision = true flags / all `deviates` flags (duplicates and off-gold flags count as wrong). Strict precision is the only headline precision.
- Wrong-but-confident on set 9 (28) = an answer of `complies` at confidence >= 0.7 on a gold row that does not comply (fixed in PROTOCOL-AMENDMENT-4). The older run_benchmark count (any wrong automated answer at >= 0.7, used for set 7's 27 and set 8's 2) is 185 on set 9, because it also counts the confident wrong 'missing' answers on scanned pages. Never compare 28 with 27.
- False flag (19 on set 7): a `deviates` flag on a gold row that is not a deviation.
- Gold-row precision (dev only, never a headline): true flags / (true flags + false flags on gold rows); it leaves out duplicate and off-gold flags.
- Citation failure: a cited quote not found on the cited page. Zero failures means quotes resolve; it does not prove the verdict is right.
- Surfaced: flagged `deviates` or handed to the engineer as `unsure`. A safety metric, never counted as detection.

## Models and versions (disclosure)

| # | Claim | Value | Source file |
|---|---|---|---|
| M1 | Entry / main model (extraction, compliance, flag-check) | claude-sonnet-5-5, effort medium | src/speclock/config.py; evidence/PROTOCOL-AMENDMENT-4.md |
| M2 | Rescue (experimental, disabled by default) model | claude-opus-5-5 (config.RESOLVE_MODEL default), effort high, 2/2 samples | evidence/PROTOCOL-AMENDMENT.md |
| M3 | Cheap steps | claude-haiku-5-5 | src/speclock/config.py |
| M4 | Offline model | Qwen3-30B-A3B 4-bit MLX (Apache-2.0) | README.md offline section |
| M5 | Shipping code | candidate A, tag speclock-frozen-v5 (ca64a99): v1 + SPECLOCK_DEDUP=1 + SPECLOCK_ALIGN_GUARD=1, no OCR code. main (merge 710833f) adds the OCR front-end and the no-usable-text rule on top; that combination is unscored on any sealed set. Earlier tags: frozen-v3 (v1), frozen-v4 (v1 with the precision flags added, all off) | evidence/PROTOCOL-AMENDMENT-4.md; git tags |

## Customer value (no ROI, no multiple, no engineer baseline; Wave 20D)

Customer value is unmeasured. The eight-hour engineer baseline and every engineer-time-savings claim are WITHDRAWN: no independent qualified reviewer ever timed a manual run. Replaced by measured SpecLock numbers and a calculator the customer fills with their own minutes and rate (scripts/value_calc.py).

| # | Claim | Number | Source file |
|---|---|---|---|
| V1 | Demo package, measured end-to-end machine runtime (timed clean-room run, input to citation-verified output) | 170 s (2.83 min), 60 model calls, $1.74 | evidence/T3-timing.md; evidence/T3-timing.json |
| V2 | Demo package, pages reviewed by SpecLock | 78 pages: 66 spec + 3 submittal + 9 bid (3 bids of 3 pages) | data/downloads/ufgs-26-33-53.pdf (66); submittal.pdf (3); data/synthetic/bids/pkg-b-ups/*.pdf (3 x 3) |
| V3 | Demo package outcome counts (timed run): findings / flagged deviations / abstentions / bid issues | 452 / 3 / 4 / 15; reviewer actions = 3 + 4 + 15 = 22 | evidence/T3-demo-run.json |
| V4 | Review time, stated ASSUMPTION (not measured): 3 min per reviewer action | 22 actions x 3 min = 66 min; machine 2.8 min; about 69 min end to end, assumed | scripts/value_calc.py (defaults); this file |
| V5 | Cost table, one package (earlier run, kept for the cost table) | $1.95, 209 s, 58 calls | evidence/T11-cost-table.md; evidence/demo-run.json |
| V6 | Film run (a recorded run, shown as a replay) | 156 s tool time, 59 model calls, $1.75 | video/run/usage.jsonl; video/run/session.txt |
| V7 | Calculator: customer enters manual minutes per page and labour rate; review time always counted on the SpecLock side; no default manual figure | scripts/value_calc.py; tests/test_value_calc.py | scripts/value_calc.py |

## Do not say

- That scanned or image-only pages failed closed on set 9 (they did not: candidate A answered 'missing'), or that the OCR front-end or the no-usable-text rule is validated on set 9 or on real scans.
- That v1 is the shipping configuration now (candidate A shipped), or that any build reached the 80/85 anchor.
- Set 7 or set 8 as fresh, unseen or validation data (both are burned); set 8's 100% precision as a headline or field number.
- Set 9's 28 wrong-but-confident next to set 7's 27 as if they were the same measure.
- A second number called "precision" next to the headline; that review bands are probabilities.
- That rescue or candidate B is shipped, validated or superior.
- That offline mode gives compliance verdicts (it is Assist only).
- An eight-hour (or any) engineer manual baseline, engineer-time savings, ROI, "10x", or any time-saving multiple; any maker-attribution tagline naming the model vendor.

## Current release (w31-release, release defaults, Sonnet only): tuning set 1, tuning set 2 text, tuning set 2 scanned (W31A; 2026-12-05)

One scored run per arm, dev-grade, not sealed; error bar about +/-10 points; main baselines on the same sets are in the table in README.md.

| # | Claim | Number | Source file |
|---|---|---|---|
| Y1 | tuning set 1 release | strict recall 70/84 = 83.3% (main 71.4%), surfaced 73/84, strict precision 70/98 = 71.4%, gold-row precision 97.2%, 0 false clears (main 5), citations 1008/1008 | evidence/W31A-r12-result.json |
| Y2 | tuning set 2 text release | strict recall 67/84 = 79.8% (main 70.2%), strict precision 59.3%, gold-row precision 98.5%, 1 false clear (main 6), citations 1072/1072 | evidence/W31A-h12-text.json |
| Y3 | tuning set 2 scanned release | strict recall 12/70 = 17.1% (main 15.7%), strict precision 80%, 1 false clear (main 1), citations 235/235; scans not solved | evidence/W31A-h12-scan.json |
| Y4 | 80/85 target | not met: no row has both 80% recall and 85% precision | claims/claims.json |
