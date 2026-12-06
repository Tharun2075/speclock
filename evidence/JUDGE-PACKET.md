# SpecLock judge evidence packet

Short version first: [../JUDGE-START.md](../JUDGE-START.md). Brand proof: [BRAND-CHECK.md](BRAND-CHECK.md).

One row per score-sheet criterion: the file that holds the number, the command that makes it, and the number.
Every number here is copied from `CLAIMS.md`. The product is built around **exact-quote verification, fail-closed citations and engineer escalation**.

**Shipping result:** On sealed synthetic set 9, run once (30 submittals, 600 gold rows, 180 deviations; harder than our earlier sets, with 31% of submittal pages scanned images), candidate A (v1 + dedup + align guard, no OCR) found 75/180 deviations: strict recall 41.7% (Wilson 95% 34.7-49.0%), strict precision 89.3% (75/84, Wilson 80.9-94.3%), with 1152/1152 citations valid and 28 wrong-but-confident passes. On text pages it found 61.0% of deviations at 90.4% precision and surfaced 95.1% to a reviewer; on scanned pages it found 0, because candidate A had no OCR and wrongly answered 'missing'. This did not meet our recall >= 80% / precision >= 85% target and is not field validation.

After the set 9 run we added an OCR front-end and a rule that a page with no usable text turns 'missing' and 'complies' into 'unsure' (both merged on main). They were checked only on our dev text PDFs (output byte-identical) and on our own synthetic scans, and were NOT re-scored on set 9, so the set 9 numbers describe candidate A without OCR.

Candidate B (context builder, unit comparator, one adjudication pass over unsure rows) was built and failed its pre-committed dev gate (recall 59.9% vs 70% needed, precision 65.3% vs 85% needed), so candidate A shipped. Sets 7 and 8 are burned selection and confirmation evidence: set 7 (v1: recall 47.1%, precision 63.5%) and set 8, an easier set (v1: recall 69.0%, precision 100%), whose 100% precision is not a headline. The recall >= 80% / precision >= 85% anchor is **not met**. Sets 1-6 are development data (all looked at; sets 4-6 used to tune Wave 17 and to choose candidate A) and are never pooled with sets 7-9.

Candidate A = v1 + `SPECLOCK_DEDUP=1` + `SPECLOCK_ALIGN_GUARD=1` (tag `speclock-frozen-v5`, no OCR). The two precision flags stay off by default in code on `main`; README "Run candidate A" gives the exact command. `SPECLOCK_OPTION_GUARD` was dropped (lost 3 true deviations on dev); rescue stays off.

Two wrong-but-confident counts: the lead's 28 counts confident `complies` on a non-complying row (`evidence/T9g-report-A.json`); the scorer's all-status count, used for set 7's 27, is 185 on set 9 (`wbc_all_run_benchmark`). They are not comparable.

Review bands (A >= 0.90, B 0.70-0.90, C 0.50-0.70, D < 0.50) order the review queue and are not probabilities. Dev v1 (sets 4-6 pooled, `evidence/calibration-dev.md`): A 39/50 = 78.0% (Wilson 64.8-87.2%), B 35/58 = 60.3% (47.5-71.9%), C 7/16 = 43.8% (23.1-66.8%). Set 8: A 55/55, B 55/55, C 6/6, so set 8 cannot show sorting.

## Criterion map

| Criterion (weight) | What proves it | File | Command | Number |
|---|---|---|---|---|
| Accuracy (40): shipping result | Set 9, sealed, run once, candidate A (no OCR); 31% of submittal pages scanned | `evidence/T9g-summary.md`, `evidence/T9g-protocol-A.json`, `evidence/T9g-report-A.json`, `evidence/T9g-compliance-cloud.json` | not re-run | strict recall 41.7% (75/180, Wilson 34.7-49.0%), strict precision 89.3% (75/84, Wilson 80.9-94.3%), citations 1152/1152, wrong-but-confident 28 (complies-only; all-status 185), surfaced 65.0% (117/180); text pages recall 61.0%, precision 90.4%, surfaced 95.1%; scanned pages 0/57 (no OCR, answered 'missing'); target 80/85 not met |
| Accuracy: candidate selection | A vs B on dev under pre-committed gates | `evidence/W23A-dev-AB.json`, `evidence/PROTOCOL-AMENDMENT-3.md` | not re-run | B: dev recall 59.9%, precision 65.3%: failed; A shipped |
| Accuracy: burned set 7 (selection, v1) | Set 7 sealed, run once | `evidence/T7g-summary.md`, `evidence/T7g-protocol-baseline.json`, `evidence/T7g-baseline.json` | not re-run | strict recall 47.1% (33/70), strict precision 63.5% (33/52), wrong-but-confident 27 (all-status), surfaced 60.0% (42/70), 589/589 citations |
| Accuracy: burned set 8 (confirmation, v1, easier; 100% precision not a headline) | Set 8 sealed, run once under amendment 2 | `evidence/T8g-summary.md`, `evidence/T8g-protocol-v1.json`, `evidence/T8g-compliance-cloud.json` | not re-run | strict recall 69.0% (116/168, CI 61.7-75.5%), strict precision 100% (116/116), wrong-but-confident 2, 1169/1169 citations, surfaced 166/168 |
| Accuracy: development (kept apart) | Sets 5 and 6 first runs, now dev data; v1 dev 4-6 pooled recall 80/157 = 51.0%, strict precision 65.3% (81/124), gold-row precision 89.9% (80/89) | `evidence/dev-fp-audit.md`, `evidence/T7e-cloud.json`, `evidence/T7e-protocol.json`, `evidence/T7f-cloud.json`, `evidence/T7f-protocol.json`, `evidence/W15A-set6-diagnosis.md` | not re-run | set 6: strict recall 40.0% (28/70, Wilson 95% 29.3%-51.7%); strict precision 73.7% (28/38, Wilson 58.0%-85.0%), gold-row 77.8% (28/36); surfaced 65.7% (46/70). Set 5: strict recall 68.1% (32/47, Wilson 95% 53.8%-79.6%); strict precision 91.4% (32/35), protocol precision about 100% (1 no-gold flag adjudicated true); surfaced 93.6% (44/47, safety metric); silently passed 3/47 |
| Accuracy: no fabricated citations | Fail-closed quote check on the run's output | `evidence/T7g-summary.md`, `evidence/T7e-cloud.json`, `evidence/T7d-cloud.json`, `evidence/T7c-cloud.json` `citation_validity`; `evidence/T5.txt` | `make T5` | set 9: 1152/1152 compliance quotes (1377/1377 with extraction); set 7: 589/589, verify_citations 10/10 pairs PASS; set 6: 858/858 quotes found (resolve only: quote on cited page, not verdict right); set 5: 693/693; set 4: 6599/6599; set 3: 417/417; demo: 472/472 requirement and 497/497 finding quotes found, PASS |
| Accuracy: wrong-confident apart from unsure | Scorer counts a wrong answer at confidence >= 0.7 separately (`scripts/run_benchmark.py:33`) | `evidence/T7e-cloud.json` | as above | set 6: wrong-but-confident 13, unsure 35, not returned 69/255 rows (60 from clause-level gold merging); set 5: 2, 23, 6 |
| Customer value (30): all 3 tools on one package | Demo package UFGS 26 33 53 + submittal s3353-1 + 3 bids (recorded runs; the film shows a replay) | `evidence/demo-run.json`, `evidence/T3-demo-run.json` | `make demo` | see T3 below |
| Customer value: agent-consumable JSON | One envelope `{result, confidence, sources, handoffs, usage}`, JSON Schemas in `schemas/` | `evidence/T4.txt` | `make T4` | T4 PASS: real MCP client lists 3 tools, calls each |
| Customer value: timed run plus cost | Clean-room clone, demo, then citation check, timed by script | `evidence/T3-timing.json`, `evidence/T3-timing.md` | `make T3` | demo input to citation-verified output 2.83 min (170 s), 60 model calls, 226,075 in + 129,031 out tokens, $1.74; 452 requirements, 452 findings, 4 handed off; T5 PASS. Excludes engineer review and false-flag time |
| Trustworthiness (20): confidence, unsure, hand-off | Every finding carries confidence; below threshold it becomes unsure with a hand-off | `tests/test_abstain.py` | `make T9` | set 6: 35 unsure hand-offs (18 of them gold deviations); set 5: 23 (12 gold deviations); set 3: 1; set 2: 5 |
| Trustworthiness: review bands, not probabilities | Dev per-band strict precision and set 8 check | `evidence/calibration-dev.md`, `evidence/T8g-summary.md` | not re-run | dev A 78.0% (39/50), B 60.3% (35/58), C 43.8% (7/16); set 8 A 55/55, B 55/55, C 6/6 (cannot show sorting) |
| Trustworthiness: offline open-weight mode beside cloud | Offline rows in the README accuracy table; offline status is Assist only: retrieval and citation support; no compliance verdicts | `evidence/T7b-offline.json`, `tests/test_offline_containment.py`, `evidence/T10.txt` | `make T10`; `.venv/bin/pytest -q tests/test_offline_containment.py` | offline set 2: deviation precision 45.5% (10/22), 3 wrong-confident; network sockets 0 |
| Trustworthiness: "will not do" | README "Boundaries" and "Honesty notes"; `approval_required` is `Literal[True]` | `README.md`, `evidence/T12.txt` | `make T12` | no award state; forbidden-wording grep pass |
| Build quality (10): fresh clone in < 5 commands | README Quickstart run in an empty temp dir, key unset | `evidence/T3-timing.json` | `make T3` | 4 commands (git clone, make venv, make data, make test), 23.6 s, 84 passed, key unset, temp dir deleted, PASS |
| Build quality: tests, no baked answers | Unit tests make no model calls; claims checked against evidence | `evidence/T13.txt` | `make test`, `make T13` | 200 passed, 1 skipped (W27A); T13 PASS |
| Design consistency (3) | Viewer, deck and film cards use only the approved brand lock tokens (copy `deck/BRAND.lock`) and its fonts Instrument Serif / Geist / Geist Mono | [`evidence/BRAND-CHECK.md`](BRAND-CHECK.md), `evidence/T16.txt` | `brand-check . --lock <lock> --exclude .venv`, `make T16` | brand-check PASS, exit 0, 0 violations in 807 colour literals; T16 PASS |

## Results, kept apart

**Dev (Wave 11, flag-check design; in-sample, looked at before).** 29 saved seeded flags, 23 gold deviations (`evidence/W11-verify-dev-runs.json`). Gate: every run at least 21 true and at most 2 false flags. All 12 runs reported:
- A only, Sonnet: TP/FP/FN 17/1/6, 15/1/8, 15/1/8 (failed).
- A then B, Sonnet: 21/2/2 three times (passed; frozen). Unsure 3 per run, ~$0.43 per run.
- A only, Opus: 14/2/9, 16/2/7, 15/2/8. A then B, Opus: 19/3/4, 21/3/2, 19/3/4 (all failed).

**Shipping result: set 9 (sealed, run once, candidate A, no OCR)** (`evidence/T9g-summary.md`, seal `evidence/T9g-seal.md`). 30 synthetic submittals, 600 gold rows, 180 gold deviations; 40 of 130 submittal pages (30.8%) are scanned images.
- On sealed synthetic set 9, run once (30 submittals, 600 gold rows, 180 deviations; harder than our earlier sets, with 31% of submittal pages scanned images), candidate A (v1 + dedup + align guard, no OCR) found 75/180 deviations: strict recall 41.7% (Wilson 95% 34.7-49.0%), strict precision 89.3% (75/84, Wilson 80.9-94.3%), with 1152/1152 citations valid and 28 wrong-but-confident passes. On text pages it found 61.0% of deviations at 90.4% precision and surfaced 95.1% to a reviewer; on scanned pages it found 0, because candidate A had no OCR and wrongly answered 'missing'. This did not meet our recall >= 80% / precision >= 85% target and is not field validation.
- Scanned pages did not fail closed: of 166 scanned-page rows candidate A answered 'missing' on 148 (all wrong), 'complies' on 8 (7 real deviations), 'deviates' on 1 (false); only 5 went to unsure.
- After the set 9 run we added an OCR front-end and a rule that a page with no usable text turns 'missing' and 'complies' into 'unsure' (both merged on main). They were checked only on our dev text PDFs (output byte-identical) and on our own synthetic scans, and were NOT re-scored on set 9, so the set 9 numbers describe candidate A without OCR.
- Run cost $3.09, 636 s. No rerun, tuning, prompt, gold or scorer change after access.

**Burned set 7 (selection set, sealed, run once, v1)** (`evidence/T7g-summary.md`). 10 synthetic submittal pairs, 320 gold rows, 70 gold deviations. v1 found 33/70: strict recall 47.1%, strict precision 63.5%, wrong-but-confident 27 (all-status), 589/589 citations. Rescue (experimental, disabled): 39/70 = 55.7% recall, 66.1% precision, failed the 85% bar. Set 8 (burned confirmation, easier): v1 recall 69.0%, precision 100%, not a headline.

**Development: set 5 (first and only run, complete gold; now dev data)** (`evidence/T7e-cloud.json`, protocol `evidence/T7e-protocol.json`). 132 requirements, 8 synthetic submittals, 198 rows, 47 gold deviations, no bid traps.
- Strict recall 68.1% (32/47 flagged deviates; Wilson 95% 53.8%-79.6%). Below the 80% target.
- Strict precision 91.4% (32/35); protocol precision about 100% (the 3 off-gold flags are 1 no-gold flag adjudicated true and 2 duplicates).
- Surfaced recall 93.6% (44/47): flagged or handed off as unsure. A safety metric (how few slip past a person), not the headline. Silently passed: 3/47.
- Compliance 82.5% as the scorer prints it (mean over the 8 submittals); over all rows 165/198 = 83.3%.
- Extraction recall 98.6%, precision 94.9%. Wrong-but-confident 2, unsure 23, not returned 6. Citations 693/693. 392,320 tokens, $1.68, 281 s.

**Development: set 6 (first and only run, frozen pipeline, resolver off; now dev data)** (`evidence/T7f-cloud.json`, protocol `evidence/T7f-protocol.json`, diagnosis `evidence/W15A-set6-diagnosis.md`). 251 gold requirements, 10 synthetic submittals, 255 rows, 70 gold deviations.
- Strict recall 40.0% (28/70; Wilson 95% 29.3%-51.7%). Strict precision 73.7% (28/38; Wilson 95% 58.0%-85.0%); gold-row precision 77.8% (28/36: 28 true, 8 false on gold rows, 2 duplicates, 0 off gold).
- Surfaced recall 65.7% (46/70), safety metric. Wrong-but-confident 13, unsure 35, not returned 69/255. Citations 858/858. Extraction recall 94.3%, precision 93.7%. Compliance 49.8% (scorer, mean over submittals); rows right 131/255 = 51.4%. $2.27, 382 s.

**Why set 6 is lower: a granularity mismatch, so 68% to 40% is not like-for-like** (`evidence/W15A-set6-diagnosis.md`, read after the run, no rerun). Set 6 gold is written clause by clause: 251 gold requirements, often single clauses of one sentence or one bracketed UFGS option. The pipeline extracted 180 requirements, one per sentence. The scorer matches one prediction to one gold row, so when one extracted requirement covers several gold clauses, only one clause gets the answer; 133 of the 255 gold rows share their best prediction with another gold row. Of the 69 not-returned rows, 60 are these merged rows (45 complies, 14 deviates, 1 missing). 7 rows were never extracted at all (4 complies, 2 deviates, 1 missing); those are real extraction misses, counted as misses, not recovered. 1 more row had quotes that did not match; 0 were dropped by the citation check and 0 by API errors. Set 5 gold was written at our granularity, so its 68.1% and set 6's 40.0% measure different things.

**Diagnostic only, not counted.** Post-hoc many-to-one rescoring, not a strict or independent unseen-set result, gave recall 36/70 = 51%. It lets one prediction answer every gold clause it covers. We worked it out after seeing set 6, so it does not count toward the 80% anchor and is not a headline (`evidence/W15A-set6-diagnosis.md`).

**How the set 6 counts fit together.** The 251 gold requirements pair with the 2 submittals of their spec section; a pair is scored only where its gold status is not not_applicable, which leaves 255 rows. "Not returned 69 of 255" counts rows, not requirements (the diagnosis repro gets 68; the difference is tie order in matching). Wrong but confident is 13 as the scorer prints it (wrong answer at confidence 0.7 or more). The diagnosis sorts its own repro's 14 such rows into alignment artefact 7, bracket-option 4 and real model error 3 (two unit errors, one footnote); the repro and the scorer differ by one row at the 0.7 threshold, so the categories overlap the scorer's 13 and do not add to it. "Citations 858 of 858" means each quote the run returned was found on the page it cites (`scripts/verify_citations.py`, fail closed). It does not check that the quote supports the verdict, or that the verdict is right.

**Limits and future work.** The diagnosis names three fixes: clause-atomic extraction, a rule for bracketed UFGS options, and a unit and number recheck before "complies". Wave 17 built them behind flags on dev data only; all stay off by default, the rescue step failed the set 7 precision bar, and candidate B failed its dev gate. Also: the Wave 14A second-pass resolver failed its dev gate and stays off; a 10-row gold spot-check on set 6 found 0 of 10 clearly wrong and 1 debatable, judged from quotes and reasons, not re-read from the PDF, so it is limited assurance; all submittals are synthetic; no manual baseline is claimed (the earlier eight-hour guess is withdrawn).

**Held-out sets side by side** (`python3 deck/build_deck.py --heldout`):

| Set | Status | Strict recall (Wilson 95%) | Strict precision | Other precision view | Surfaced recall (safety metric) | Compliance (scorer / rows right) | Wrong but confident | Unsure / not returned | Citations valid | Source |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | burned: looked at after its run | 100.0% (3/3; 43.8%-100.0%) | 60.0% (3/5) | - | not measured | 100.0% / 7/7 = 100.0% | 0 | 0 / 0 | 965/980 | evidence/T7-cloud.json |
| 2 | regression only: looked at before | 90.0% (9/10; 59.6%-98.2%) | 90.0% (9/10) | - | 100.0% (10/10) | 84.7% / 32/38 = 84.2% | 0 | 5 / 1 | 321/353 | evidence/T7b-w11-cloud.json |
| 3 | sealed, run once; only 7 gold deviations | 85.7% (6/7; 48.7%-97.4%) | 85.7% (6/7) | - | 85.7% (6/7) | 90.9% / 18/20 = 90.0% | 0 | 1 / 0 | 417/417 | evidence/T7c-cloud.json |
| 4 | sealed, run once, then burned; dev data | 60.0% (24/40; 44.6%-73.7%) | 48.0% (24/50) | gold-row 96.0% (24/25); 25 no-gold flags not adjudicated | 95.0% (38/40) | 74.0% / 71/96 = 74.0% | 1 | 19 / 4 | 6599/6599 | evidence/T7d-cloud.json, evidence/T7d-protocol-diagnostic.json |
| 5 | sealed, run once, complete gold; now dev data (Wave 17 tuning) | 68.1% (32/47; 53.8%-79.6%) | 91.4% (32/35) | protocol 100.0% (1 no-gold flag adjudicated true, 2 duplicates) | 93.6% (44/47) | 82.5% / 165/198 = 83.3% | 2 | 23 / 6 | 693/693 | evidence/T7e-cloud.json, evidence/T7e-protocol.json |
| 6 | sealed, run once, clause-level gold; now dev data (Wave 17 tuning) | 40.0% (28/70; 29.3%-51.7%) | 73.7% (28/38) | gold-row 77.8% (28/36); 0 no-gold flags, 2 duplicates | 65.7% (46/70) | 49.8% / 131/255 = 51.4% | 13 | 35 / 69 | 858/858 | evidence/T7f-cloud.json, evidence/T7f-protocol.json |
| 7 | burned selection set: sealed, run once, v1 | 47.1% (33/70; 35.9%-58.7%) | 63.5% (33/52) | same as strict (0 no-gold flags, 0 duplicates) | 60.0% (42/70) | 36.5% / 128/320 = 40.0% | 27 | 32 / 116 | 589/589 | evidence/T7g-baseline.json, evidence/T7g-protocol-baseline.json |
| 8 | burned confirmation set: sealed, run once, v1; easier (one requirement per paragraph), 100% precision not a headline | 69.0% (116/168; 61.7%-75.5%) | 100.0% (116/116) | same as strict (0 no-gold flags, 0 duplicates) | 98.8% (166/168) | 84.6% / 345/408 = 84.6% | 2 | 61 / 0 | 1169/1169 | evidence/T8g-compliance-cloud.json, evidence/T8g-protocol-v1.json |
| 9 | SHIPPING RESULT: sealed, run once, candidate A (v1 + dedup + align guard), no OCR; 31% of submittal pages scanned, 0 found there; not field validation | 41.7% (75/180; 34.7%-49.0%) | 89.3% (75/84) | gold-row 97.4% (75/77); 0 no-gold flags, 7 duplicates | 65.0% (117/180) | 55.2% / 331/600 = 55.2% | 185 | 78 / 4 | 1377/1377 | evidence/T9g-compliance-cloud.json, evidence/T9g-protocol-A.json |

Set 1 burned (looked at after its run). Set 2 regression only. Set 3 sealed, run once, only 7 gold deviations. Set 4 sealed, run once, then burned (dropped-quote defect found by reading its output, Wave 13A); its 48.0% precision as scored counts 25 flags with no gold row as wrong, gold-row precision 96.0% (24/25).

**Run-to-run noise is about 8 points**: identical reruns moved set 2 recall 90% -> 100% and precision 69.2% -> 76.9%, set 1 precision 50% -> 60% (README, Wave 7A). Read single-run numbers with that spread and the Wilson intervals.

**Fail-closed citations:** a finding without an exact quote, or a flag the flag-check cannot confirm, becomes unsure with a hand-off to the engineer, never a guess. This is why strict recall is well below surfaced recall and precision stays high. It did **not** cover unreadable pages on set 9: candidate A had no OCR and answered 'missing' on scanned pages. The OCR front-end and no-usable-text rule on `main` were added after set 9 and are not scored on it.

**Regression: held-out set 2, looked at before (Wave 11, run once with nothing changed)** (`evidence/T7b-w11-cloud.json`). 117 requirements, 4 submittals, 38 rows.
- Confusion (right/gold): complies 19/19, deviates 9/10, unsure 0/4, missing 4/5.
- Deviation precision 90.0% (9/10), recall 90.0%, surfaced (flagged or unsure) 10/10.
- Wrong-but-confident 0, unsure 5, not returned 1. Bid traps 8/8.
- Citations resolve: 321/353 (90.9%). 97,453 tokens, $0.45, 95 s.

**Sealed, small: held-out set 3 (Wave 11, first and only run)** (`evidence/T7c-cloud.json`). UFGS 26 29 23 drives, 16 requirements, 2 synthetic submittals, 20 rows, 7 planted deviations, no bid traps.
- Confusion (right/gold): complies 10/10, deviates 6/7, missing 2/3.
- Deviation precision 85.7% (6 of 7 flags right; the false flag is on a requirement outside the gold list), recall 85.7%.
- Wrong-but-confident 0, wrong at low confidence 1, unsure 1.
- Citations resolve: 417/417. Extraction recall 100%, precision 33.3% (sparse gold list). 146,682 tokens, $0.69, 92 s.

**In-sample, for context only:** seeded set (`evidence/T6-cloud.json`), tuned on; not an estimate of unseen documents.

## Citations: resolve versus support

We measure **resolve** only: the quoted text is found on the cited page (`scripts/verify_citations.py`, fail closed). We do **not** measure **support**, whether the quote actually backs the verdict. The failure below is a resolved citation that does not support the verdict.

## One real failure (sealed set 3)

Row `26 29 23-2.1-r2`. Gold: deviates. SpecLock said: complies, at confidence below 0.7.
The spec asks for an input breaker "in accordance with UL 489 with a minimum of 10,000 amps symmetrical". The submittal note says "UL 489 listed with 5,000 amps symmetrical interrupting". The model matched "UL 489" and missed the rating. Its citation quotes the spec line, so the quote resolves, but it does not support "complies". An engineer reading the hand-off text would catch it; the tool did not.
Second miss: `26 29 23-2.1-r10`, gold missing, returned unsure (handed off).

## Exact versions

- Code: tag the commit of this file (`git log -1 -- evidence/JUDGE-PACKET.md`). Wave 11 results were produced at commit `f9408ee`.
- Shipping code: candidate A, tag `speclock-frozen-v5` (v1 + `SPECLOCK_DEDUP=1` + `SPECLOCK_ALIGN_GUARD=1`, no OCR), the code scored on set 9. `speclock-frozen-v3` is v1 (sets 7 and 8). `main` adds OCR (on when tesseract is installed) and the no-usable-text rule, not scored on set 9.
- Models: entry model `claude-sonnet-5-5` (main, compliance and flag-check); experimental rescue step (disabled) defaults to `claude-opus-5-5`; cheap steps `claude-haiku-5-5` (`src/speclock/config.py`, env `SPECLOCK_MAIN_MODEL`). Offline: Qwen3-30B-A3B 4-bit MLX. Sonnet rejects a temperature setting, so none is sent and runs vary.
- Prompts live in code: flag-check `PROMPT_A` and `PROMPT_B` in `src/speclock/compliance.py`. Git blob ids at commit `f9408ee`: `compliance.py` 07ff13b643, `extract.py` c0a02e55c2, `leveling.py` e0297f779e. Wave 12 commit `a0c7321` changes only the offline gate (`compliance.py` 22ce8f050f, `leveling.py` 2f8ea56099); cloud prompts are unchanged.

## Limits

- Shipping result on set 9: 41.7% recall, 89.3% precision (candidate A, no OCR); the recall >= 80% / precision >= 85% anchor was not met. 0 of 57 deviations on scanned pages found. Not field validation: submittals are synthetic and it is one run.
- OCR and the no-usable-text rule were added after set 9, checked only on dev text PDFs (byte-identical) and our own synthetic scans, and not re-scored on set 9 or on real scans.
- Set 6 gold is clause-level and the scorer matches one-to-one: 60 of its 69 not-returned rows are clauses merged into one extracted requirement, so set 5 to set 6 is not like-for-like. The 51% many-to-one rescoring is diagnostic only and not counted.
- No further tuning on any seen set; the OCR build needs a new sealed set and a newly frozen protocol before it can be claimed.
- Set 6 gold spot-check: 0/10 clearly wrong, 1 debatable, judged from quotes and reasons, not re-read from the PDF; limited assurance.
- Customer value is reviewer triage and auditability with human sign-off (`approval_required` always true); no autonomous-compliance claim.
- Wave 14A second-pass resolver for unsure rows failed its dev gate on all 3 runs (more false flags than rows made right) and stays off (`evidence/tuning-log.md`, `evidence/W14A-resolve-dev-runs.json`); the 23 unsure rows on set 5 and 35 on set 6 remain hand-offs.
- All submittals are synthetic, written against real public UFGS specs. Set 3 is small (20 rows, 7 deviations): one flag moves its precision by about 14 points.
- Set 2 was looked at before the Wave 11 run; it is regression, not held-out evidence.
- No bid traps in sets 3, 4 or 5; bid-trap figures come from set 2 (looked at before) and the in-sample seeded set.
- Citation support is not measured (see above).
- The eight-hour manual baseline is withdrawn (never timed by an independent qualified reviewer). No engineer-time savings, savings multiple or ROI is claimed. Value is shown as measured SpecLock runtime (CLAIMS.md V1-V4: 170 s, 78 pages, 452 findings, 3 flagged, 4 abstentions, 22 reviewer actions) plus a stated review-time assumption (3 min per action) and a calculator, `scripts/value_calc.py`, where the customer enters manual minutes per page and labour rate.
- Offline mode is Assist only: retrieval and citation support; no compliance verdicts (status printed before upload and carried in every export, `src/speclock/config.py` `ASSIST_ONLY_STATUS`), because on held-out set 2 the local model's deviation precision was 45.5% (10 of 22 flags right).
- Sets 7 and 8 are burned. Set 8 is easier (one requirement per paragraph, no duplicates, generator-clean); its 100% precision is not a headline.
- The precision bundle is part of candidate A but off by default in code; set both flags to reproduce A. Bands are review order, not probabilities.
