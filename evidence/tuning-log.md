# T6 tuning log (seeded set only; held-out sealed set never opened)

## Round 1 (cloud, claude-sonnet-5-5, medium effort)
- extraction recall 46%, precision 76%; compliance accuracy 38%, deviation recall 52%; bid recall 50%; citation validity 3%
- 18 wrong-but-confident, 11 unsure (gold has 0 unsure), 8 not returned; cost $2.28, 290 s, 525k tokens
- Misses read: extraction merged list items and skipped PART 1/3 items; compliance abstained on every non-rating unstated field.
## Fixes after round 1 (general, no gold content)
- scorer: citation index by document stem (3% was a scorer bug); bid scorer now reads flagged issues, not only the matrix (offline check: 6/6 traps found); extraction cache key pointed at a missing prompt path, so prompt edits never re-ran.
- extract.md: one requirement per sentence / list item, all parts of a section; quotes start at the item. Chunks 24k -> 12k chars.
- confidence.decide: abstain (unsure) only for rating-type fields (conflict or unstated); other conflicts with a failing value -> deviates; unstated non-rating fields with others matching -> complies; nothing stated -> missing. T9 abstain tests still pass (45/45).
- compliance.md: list only fields the spec names; spec options; a non-compliant note/footnote/cell is a mismatch; silence is missing.

## Round 2 (2026-12-04) - crashed
- make T6 died on a mid-stream `APIStatusError: Internal server error`; no score. Spend not recorded (est. <= USD 2.3).
- Fix: `_claude` retries mid-stream 5xx/429 up to 4 times; usage ledger (SPECLOCK_USAGE_LOG) writes every call to disk.

## Round 2b (2026-12-04)
- extraction recall 92.18% (precision 73.0%); compliance accuracy 65.15%; deviation recall 65.22%; bid trap recall 100%; citation validity 97.78%.
- cost USD 3.850074 (ledger), 377.4 s.
- misses: complies->missing 9, deviates->missing 5, complies->unsure 4, deviates->complies 2, missing->deviates 1, deviates->unsure 1.
- Reading: the submittal text reaches the model in full. Many "missing" rows were scorer misalignment: token overlap >= 0.6 made
  "threaded fittings ... B16.3" match the "threaded valves ... B1.20.1" prediction, and one prediction served several gold rows.

## Fixes after round 2b
- scorer: one-to-one alignment, best score first (id > spec+submittal quote > spec quote > submittal quote, ties by token Jaccard).
- scorer: misses now carry gold text/quote and predicted quote; SPECLOCK_PRED_DUMP keeps predictions for offline rescoring.
- confidence: "temperature" no longer counts as a rating field (service condition); electrical ratings and pressure still abstain when unstated.

## Round 3 (2026-12-04)
- extraction recall 92.18% (precision 73.0%, extraction cached); compliance accuracy 66.82%; deviation recall 69.57%; 15 wrong-but-confident, 3 unsure; bids 100%; citation validity 97.73%.
- cost USD 3.8352 (ledger). Predictions kept in logs-w3a/pred-r3/.
- Reading: with one-to-one alignment, most misses are "missing" on a predicted requirement that bundles several items:
  the model sets addressed=false when one bundled item (e.g. welded joints, flared fittings) is not in the submittal.
- Fix: addressed is true whenever any field is stated (confidence.decide); prompt says a bundled requirement is judged on the items stated,
  unmentioned items are not_stated fields. Electrical ratings and pressure still abstain when unstated (trust over score).

## Round 4 (2026-12-04)
- Change: confidence.decide treats a requirement as addressed when any field is stated; prompt rule 3 says bundled requirements are judged on stated items.
- Result: extraction recall 92.18% (prec 73.0%), compliance 65.46%, deviation recall 65.22%, wrong-but-confident 14, unsure 3, bids 100%, citations 97.79%. Cost $4.267, 488.6 s.
- Misses (22): complies->missing 8, deviates->missing 7, complies->deviates 4, complies->unsure 2, deviates->unsure 1.
- Reading: no gain over round 3 (66.82%), so the difference is run-to-run noise. "missing" still makes up 15 of 22 misses. The fix in decide() did not reach them, so the model is returning status=missing directly with no stated fields. Next lever: split bundled requirements at extraction (one obligation per row), or a second pass that re-reads the submittal for each row marked missing before accepting it.
- Ledger total after round 4: $11.95 of the $25 cap.

## Round 5 (2026-12-04) - crashed
- Mid-stream 500 not retried: the error carried HTTP 200 of the open stream, so the retry guard re-raised it. Fix: stop only on real 4xx; compliance batch fails closed on any error. Spend $1.29 lost (ledger $13.24).

## Round 5b (2026-12-04) - stopped by per-run cap
- Change: a second look at every "missing" verdict in half-size batches (general note, no answers).
- Result: the per-run $6 cap was hit inside compliance, and 56 batches failed closed to unsure. Offline rescore of the saved predictions (logs-w3a/pred-r5b, scripts/rescore_preds.py): accuracy 41.3%, deviation recall 30.4%, unsure 28, wrong-but-confident 7. The run is invalid as a measure of the recheck.
- Lesson: most spec rows are rightly unaddressed by any one submittal, so a recheck of all "missing" rows re-sends the whole submittal many times (cost about 2x). The recheck is now off by default (SPECLOCK_RECHECK=1 turns it on). A cheaper form is to recheck only rows whose spec paragraph matches the submittal's scope.
- Ledger total: $19.34 of $25. Tuning stopped here; the $5.66 left is not enough for a clean round of a new idea plus a safety margin.

# Wave 3B

## W3B round 0 (2026-12-04) - offline rescore, scorer alignment fix (no API spend)
- Finding: the compliance scorer refused a prediction's quote as requirement-text evidence when that quote also matched the gold submittal quote. The seeded submittals often repeat the spec wording, so the right prediction scored only 0.5 and lost its gold row to a wrong neighbour. Example: gold "Socket-welded fittings must conform to ASME B16.11." (complies) was paired with the "flared fittings ... ASME B16.26" prediction (missing) instead of the correct complies row.
- Change: scripts/run_benchmark.py score_compliance now counts requirement-text similarity on any quote (one-line change in the alignment score). No prompt, model or gold change.
- Offline rescore of saved wave-3A predictions (scripts/rescore_preds.py):
  - pred-r3: accuracy 66.7% -> 93.65%, deviation recall 69.6% -> 95.65%, wrong-but-confident 15 -> 3, unsure 3 -> 1.
  - pred-r4: accuracy 65.1% -> 92.06%, deviation recall 65.2% -> 95.65%, wrong-but-confident 14 -> 2, unsure 1.
- Remaining pred-r4 misses (5 of 63): complies->missing x2, complies->unsure x1 (bracketed options in the spec line), deviates->missing x1 (voltage option list), complies->deviates x1 (bypass-transfer wording).
- Lesson: wave 3A's "missing" problem was mostly the scorer, not the model. Needs one fresh live T6 to confirm.

## W3B round 1 (2026-12-04) - live T6, round-4 settings + fixed scorer: PASS (thin)
- Change: none beyond round 0 (scorer fix). Extraction cached, recheck off, Sonnet compliance.
- Result: extraction recall 92.18% (prec 73.0%), compliance 85.76%, deviation recall 95.65%, wrong-but-confident 2, unsure 5, bids 100%, citations 97.76%. Cost $3.960, 449.9 s. evidence/T6-pass.json written. Preds logs-w3b/pred-r1, log logs-w3b/t6-r1.log.
- Misses (9): one s2623-2 batch returned no rows for 10 requirements ("no usable model answer"), giving 4 wrong unsure rows; plus complies->missing x3, deviates->missing x1 (voltage option list), complies->unsure x1 (bracketed options).
- Lesson: a skipped batch is a reliability fault, not a judgment. Next: retry unanswered rows once in half-size batches (src/speclock/compliance.py); rows still unanswered stay unsure.

## W3B round 2 (2026-12-04) - live T6 with the unanswered-row retry: PASS
- Change: compliance.py retries rows the model skipped once, in half-size batches (no prompt or model change).
- Result: extraction recall 92.18% (prec 73.0%), compliance 93.48%, deviation recall 95.65%, wrong-but-confident 2, unsure 1, bids 100%, citations 97.74%. Cost $4.070, 421.1 s. Preds logs-w3b/pred-r2.
- Remaining misses (4): complies->unsure x1 (a spec line with bracketed options next to the cited standard), deviates->missing x1 (voltage option list, submittal value not matched to an option), complies->missing x2 (the submittal states the item in other words than the spec).
- Wave 3B ledger: $8.03.
- Next: lever 4, Opus 5.5 on the compliance step only (new SPECLOCK_COMPLIANCE_MODEL setting; extraction stays on Sonnet and cached), for the cost vs accuracy comparison.

## W3B round 3 (2026-12-04) - lever 4: Opus 5.5 on the compliance step only
- Change: SPECLOCK_COMPLIANCE_MODEL=claude-opus-5-5 (extraction unchanged, cached Sonnet output).
- Result: extraction 92.18%, compliance 93.33%, deviation recall 95.65%, wrong-but-confident 1, unsure 3, bids 100%, citations 97.77%. Cost $9.248, 560.7 s. Preds logs-w3b/pred-r3-opus.
- Versus round 2 (Sonnet): accuracy 93.48% vs 93.33%, wrong-but-confident 2 vs 1, cost $4.07 vs $9.25 (2.3x), time 421 s vs 561 s.
- Decision: keep Sonnet (the cheaper model passes; Opus buys one fewer confident error for 2.3x cost). evidence/T6-pass.json and T6-cloud.json restored to the round-2 Sonnet run; Opus copies in logs-w3b/.
- Wave 3B ledger: $17.28.

## W3B wrap-up (2026-12-04)
- make demo (live, Sonnet): 209.2 s, 58 calls, 377,482 tokens, $1.949 (evidence/demo-run.json). T5 on it: PASS (472/472 requirement quotes, 497/497 finding quotes). T11 rebuilt from measured usage (evidence/T11-cost-table.md). pytest 45 passed.
- evidence/T6-cloud.md restored to the round-2 Sonnet row (the Opus run had overwritten it).
- Wave 3B ledger final: about $19.23 (logs-w3b/usage.jsonl).

# Wave 5A (2026-12-04)
- Why: the first held-out run (T7) showed gaps: no bid sum-vs-total check, no rating-vs-spec check, a scorer that counted clean control bids as traps and counted precision on pages with no gold labels. That sealed set is now burned for claims.
- Changes (general, no gold text in code or prompts): leveling.py adds a stated-total vs line-item-sum check (page + quote) and a rating vs spec requirement check (lower rating = deviation, unstated = unsure; only the spec sets the requirement, conflicting values = unsure). Scorer: control bids count as true negatives, traps match only their own bid file, extraction precision counts only predictions citing a gold-labelled page (table note added). New seeded SYNTHETIC SAMPLE package pkg-d-transformer (4 bids: 700 vs 750 kVA, unstated rating, wrong stated total, one clean control). 54 unit tests pass.
- T6 cloud (Sonnet, seeded): extraction recall 92.18%, precision 79.54% (labelled pages only; was 73% over all pages, so part of the rise is the new definition, not the model), compliance 93.33%, deviation recall 95.65%, wrong-but-confident 0, unsure 3, bid-trap recall 100% (incl. 3 new transformer traps), control 1/1 true negative, citation validity 97% (one quote dropped by the citation check). Every bar passes; evidence/T6-pass.json refreshed 2026-12-04T11:23:43Z.
- Cost: 1,156,073 tokens, $5.54, 558 s (round 2 was $4.07 / 421 s; more bids plus the new checks). Log build/w5a-T6.log.
- T5: PASS (472/472 requirement quotes, 497/497 finding quotes). T11 rebuilt from measured usage.
- Wave 5A ledger: $5.54.

# Wave 5C (chair): held-out set 2 (T7b)
- Run 1 (2026-12-04): compliance 26%, 20 "not returned". Cause: scorer ran only the first submittal pair but scored against all 38 gold rows (harness bug, not model). Cost $0.27. File: T7b-run1-scorer-fault.json (kept, disclosed).
- Fix: run_benchmark.py runs every (spec, submittal) pair. No prompt, model or checker change after seeing run 1. Run 2 = the reported T7b result.

## Wave 7A (2026-12-04): deviation precision metric, held-out reruns

- Metric-addition reruns only: no prompt, model, checker or data change. The scorer (`scripts/run_benchmark.py`) gained deviation precision (flagged deviates aligned to a gold deviates row / all findings flagged deviates; a flag with no gold row counts as wrong), flagged and gold counts, and compliance accuracy split per gold status. Unit tests in `tests/test_benchmark_runner.py`.
- T6 not rerun. Its precision (73.3%, 22/30) and the earlier held-out figures come from per-item counts already stored in the files (deviation_caught / deviation_predicted, identical under the one-to-one alignment).
- Previous results kept as `evidence/T7-prev-cloud.json|md` and `evidence/T7b-prev-cloud.json|md`.
- T7 (`make T7 MODE=cloud`, held-out set 1): rc=0, $1.35, 150 s. Deviation precision 60.0% (3/5); earlier run 50.0% (3/6). Bid traps 6/6 (earlier 3/6). Extraction precision 26.3% (earlier 7.5%).
- T7b (`--set heldout2`, held-out set 2): rc=0, $0.49, 129 s. Deviation precision 76.9% (10/13); earlier run 69.2% (9/13). Compliance 87.2% (84.4%), deviation recall 100% (90%), wrong-but-confident 0 (1).
- Total spend this wave: $1.83 of a $3.00 cap.
- Finding: precision is below the 85% target on every set; the tool over-flags (recall 100% on both held-out reruns). Reported as measured.
- Finding: identical inputs gave different outputs between runs (held-out set 1 bid traps 3/6 vs 6/6). The gap between earlier run and rerun is run-to-run noise, not a gain.
- Scorer fix during this wave: the first version of the per-status split counted an "unsure" answer as right on gold "unsure" rows, which disagreed with the main scorer. Fixed (an unsure answer is never right) and tested; the stored per-status split in T7b-cloud.json was corrected the same way (gold "unsure": 0/4 right). No other field changed.

## Wave 8 (2026-12-04): deviation precision fix
- Grouped the 8 seeded false flags (W5A run): most were several requirements flagged on one submittal line, and comparisons of a different item.
- GENERATOR: `compliance.dedupe_deviations` keeps one deviation per shared submittal quote (best requirement-word match, then confidence); the others become unsure with a hand-off. A spec that repeats the same rule (word overlap >= 0.5) keeps both flags. Prompt rule 5 gains "same item only". Tuned on the seeded set only. Tests: tests/test_dedupe.py.
- Offline replay on the saved W5A seeded answers: precision 73.3% -> 91.7% (22/24), deviation recall unchanged.
- Live seeded run (compliance step only, `SPECLOCK_ONLY_COMPLIANCE=1`): precision 75.9% (22/29), deviation recall 95.7% (22/23), compliance 93.3%, wrong-but-confident 1, unsure 1. $5.88, 540 s. Log build/w8/t6-w8.log. Kept: precision up, recall not down. Gain is small and within run-to-run noise.
- The 7 remaining false flags sit on different submittal lines (no shared quote), so the dedupe rule cannot reach them.
- Held-out set 3 built from never-used public sources (UFGS 26 29 23; Yaskawa HV600 and FP605 flyers for product facts) with 2 synthetic submittals: 16 requirements, 20 rows (7 deviates, 10 complies, 3 missing). Sealed: fable/sealed3, sha256 8b8fe9a1...724b1e. NOT RUN: the wave budget ($6) is spent.

## Wave 10 (2026-12-04): flag-check step (dev gate missed)

- Plan: one Sonnet call per deviates flag with a frozen prompt (requirement, spec quote, submittal quote; no rationale, no confidence). Keep deviates only on `contradict`; `not-contradict`, `cannot-tell`, an unreadable reply or an API error demote the row to unsure with a hand-off. Code: `compliance.verify_deviations`, tests `tests/test_verify.py` (stub client).
- Dev gate (29 saved W8 seeded flags, gold deviations 23): TP >= 21 and FP <= 2.
- Before: TP 22, FP 7, FN 1; precision 75.9%, recall 95.7%.
- Run 1: TP 16, FP 1, FN 7; precision 94.1%, recall 69.6%; labels 17 contradict, 11 cannot-tell, 1 not-contradict; 29 calls, $0.10. `evidence/W10-verify-dev-run1.json`.
- Run 2 (same code, raw replies kept): TP 17, FP 1, FN 6; precision 94.4%, recall 73.9%; $0.10. Every non-contradict was the model's own label, not a parse miss. `evidence/W10-verify-dev-run2.json`.
- Gate missed on both runs (TP short; FP met).
- Deviations from the plan: the Sonnet 5.5 API rejects `temperature` (400 "Extra inputs are not permitted"), so no temperature is sent and runs differ (16 vs 17 TP). The model writes reasons before the label, so the label is read from the last non-empty line; the prompt text is unchanged.
- Next-ranked change (#2, exact quantity/unit matching) not built: the 7 false flags are NEMA 3R vs 1, UL listing, FCC subclass, 120 vs 110 degC limit, galvanic isolation, ASME B16.18, ASTM A53 vs B42; none is a unit mismatch, so it cannot bring FP to 2. No full seeded rerun was spent on it.
- Set-2 regression not run (gate failed). Held-out set 3 not run, still sealed.
- Target not met on dev/regression; set 3 not run; no unseen-document estimate.
- Shipped: the step is off by default (`SPECLOCK_VERIFY=1` turns it on); all README rows are without it.
- Offline rows added to README and deck: full seeded (`evidence/T6-offline.json`, in-sample) extraction recall 87.6% (0.8755; the table rounds to 87.5%), extraction precision 72.0%, compliance 75.9%, deviation recall 73.9%, wrong-but-confident 6, citations 98.0%, 11615 s, $0; held-out set 2 (`evidence/T7b-offline.json`) recall 94.0%, compliance 78.9%, deviation recall 100%, deviation precision 45.5% (10/22), wrong-but-confident 3, bid traps 6/8 (75%).

## Wave 11 (2026-12-04): flag-check on, recovery design, sealed set 3 run once

- Step 1: flag-check default ON (`SPECLOCK_VERIFY=0` turns it off). New scorer metric `surfaced_deviation_recall` = gold deviations flagged deviates or handed over as unsure / gold deviations. Unit tests in `tests/test_verify.py`.
- Step 2 design (build/ergo-w10/r2/response.txt): question A (`CONTRADICT` / `NO_CONTRADICT` / `CANNOT_TELL`); on `CANNOT_TELL` question B with context (`CONFLICT` / `COMPLIANT` / `UNRESOLVED`); `UNRESOLVED` keeps the flag only when the numeric check finds a value outside the limit; unreadable reply retried 3 times, then unsure. A dropped flag becomes an unsure hand-off.
- Dev set: 29 saved W8 seeded flags (in-sample, looked at before). Before: TP 22, FP 7, FN 1; precision 75.9%, recall 95.7%. Gate per run: TP >= 21 and FP <= 2. All runs reported (`evidence/W11-verify-dev-runs.json`; raw replies for one run in `evidence/W11-verify-dev-AB-sonnet-1-raw.json`).
- Variant A (Sonnet 5.5), 3 runs: TP/FP 17/1, 15/1, 15/1; recall 73.9%, 65.2%, 65.2%; ~$0.30 each. Gate failed (TP short). Losses were true flags labelled `CANNOT_TELL`.
- Variant A+B (Sonnet 5.5), 3 runs: 21/2, 21/2, 21/2; precision 91.3%, strict recall 91.3%, surfaced 95.7%; ~$0.43 each. Gate passed on every run.
- Strongest model check (Opus 5.5, run in parallel because Sonnet missed on A): A 14/2, 16/2, 15/2; A+B 19/3, 21/3, 19/3; ~$0.77 and ~$1.13 per run. Gate failed every run. Not used.
- Frozen: A+B on Sonnet 5.5 (`SPECLOCK_VERIFY_MODE=AB`, `SPECLOCK_VERIFY_MODEL` unset).
- Step 3, frozen pipeline end to end, one run each, nothing changed between or after:
  - Held-out set 3 (sealed, first and only run; 16 req, 2 submittals, 20 rows, 7 gold deviations): precision 85.7% (6/7), strict recall 85.7% (6/7), surfaced 6/7, wrong-but-confident 0, unsure 1, compliance 90.9%, citations 417/417, $0.69, 92 s. `evidence/T7c-cloud.json`.
  - Held-out set 2 (regression, looked at before; 38 rows, 10 gold deviations): precision 90.0% (9/10), strict recall 90.0% (9/10), surfaced 10/10, wrong-but-confident 0, unsure 5, compliance 84.7%, citations 321/353, $0.45, 95 s. `evidence/T7b-w11-cloud.json`. Against the W7A run (TP 10, FP 3): FP fell by 2, TP fell by 1 (that deviation went to unsure). The plan's stop rule ("stop if TP falls") was crossed by one; reported as measured, no retune on set 2.
- Sample sizes are small: 7 gold deviations on set 3 means one flag moves precision or recall by 12-14 points. The set 3 result meets the 85% precision / 80% recall bar on this one run; it is not a proven rate on unseen documents.
- Decrypted set 2 and set 3 copies and prediction dumps deleted after the runs.

## Wave 13A (2026-12-04): dropped-quote fix and unsure study, dev data only

- Data used: seeded dev set (`build/w8/pred-w8`, 29 flags, 23 gold deviations), `evidence/W11-verify-dev-runs.json` and unit fixtures. No sealed or held-out set was opened or run.
- (a) Dropped-quote defect. Held-out set 4 lost 53 requirement answers at the fail-closed citation check because the model copied "p58:" line labels into multi-line quotes on long pages. Fixes:
  - Prompt: `prompts/extract.md` and `prompts/compliance.md` now say to copy only the words, without the "p<N>:" labels, also across lines.
  - Normalizer (`citations.resolve_source`, extending the existing verifier): the raw quote is tried first. Only on failure are whole-token labels for the cited page removed, and line-wrap hyphenation and whitespace are then tolerated. The quote must still be found word for word on the cited page; any other difference (a changed number, a fabricated sentence, another page's label) still drops it.
  - Logging: the raw and normalized quotes are kept in the extract report and the compliance audit (`normalized_quotes`).
  - Tests: 6 new tests in `tests/test_citations.py` (prefix normalized, hyphen wrap, substantive mismatch drops, fabricated quote drops, wrong-page label drops, raw and normalized quotes logged). 90 tests pass.
- (b) Unsure study. On dev, 6 flags end at Prompt B UNRESOLVED; 5 are correctly not deviations, and only 1 is a gold deviation (s2623-1 26 23 00-2.2.2.2-r2). That row is lost because the submittal contradicts itself (p1 "Type 2B" vs the p2 table "Type 1B"), not because of units or missing context. The "14 of 40" figure comes from held-out data and was not inspected.
  - Tried v1 (a PROMPT_B line: judge every property the requirement names; a self-inconsistent submittal is CONFLICT): TP 22/22/22, FP 4/4/3. Gate FAIL: it turned the UL-listing and pipe-nipple rows into false flags.
  - Tried v2 (only "two different values for the same property of the same item, one violating" is CONFLICT): TP 22/21/21, FP 2/3/2. Gate FAIL on run 2.
  - Decision: no change passed the gate on all 3 runs, so PROMPT_B is unchanged. All 6 runs, with their labels, are in `evidence/W13A-verify-dev-runs.json`. Cost $2.49.
- Held-out set 4 is no longer blind (README, Honesty notes area).

## Wave 14A (2026-12-04): second-pass resolver for unsure rows (dev gate failed, off)

- Data used: seeded dev set only (`build/w8/pred-w8`, 6 submittals, 23 gold deviations). No sealed or held-out set was opened or run.
- Design: after the flag-check, every row still `unsure` gets one more call to the strongest model (`SPECLOCK_RESOLVE_MODEL`, default Opus 5.5). The call sees the spec page with the pages next to it and the cited submittal pages, or the whole submittal when it is short. It answers COMPLIES / DEVIATES / STILL_UNSURE with a verbatim spec quote and a verbatim submittal quote. A changed verdict is kept only when both quotes pass the existing fail-closed citation check (`citations.resolve_source`). Otherwise the row stays unsure with its hand-off. One frozen prompt (sha256 `83b0ad01f1aa`), no row-specific rules. Switch `SPECLOCK_RESOLVE` (`compliance.RESOLVE`). Unit tests in `tests/test_resolve.py` (12, including fabricated spec and submittal quotes, a quote on the wrong page and an API error, all of which stay unsure).
- Dev gate (every run TP >= 21 and FP <= 2 after the resolver), 3 runs, each on top of a fresh AB flag-check run:
  - Before the resolver (after flag-check): TP/FP 21/2, 22/3, 21/2.
  - After the resolver: TP/FP 22/5, 22/6, 22/6. **Gate FAIL on every run** (FP).
  - Unsure rows sent: 42, 40, 42. Became right: 2, 1, 2. Became wrong (new false flags): 3, 3, 4. Neutral (no gold row, complies): 2, 1, 1. Still unsure: 35 each.
  - The right moves: the self-contradicting Type 2B/1B row (s2623-1 2.2.2.2-r2) flagged deviates in 2 of 3 runs, and one complies row. The wrong moves repeat across runs (s3353-2 2.4.7-r1, s6426-2 2.5.2-r5, s2623-2 2.5.2.1-r1/r2): the model finds two real quotes and calls a mismatch that is not a gold deviation, so the citation check cannot stop it.
- Decision: `SPECLOCK_RESOLVE` default stays `0` (off). The code and tests stay for a later design; no prompt retune was tried (one frozen prompt per the plan). Runs and per-row moves are in `evidence/W14A-resolve-dev-runs.json`. Cost $4.76 (verify $1.27, resolve $3.50).

## Wave 14C (2026-12-04): public docs retold after sealed set 5 (no run, no code change to scoring)

- Data used: saved evidence files only (`evidence/T7-cloud.json`, `T7b-w11-cloud.json`, `T7c-cloud.json`, `T7d-cloud.json`, `T7d-protocol-diagnostic.json`, `T7e-cloud.json`, `T7e-protocol.json`). No pipeline run, no sealed set opened, no prompt or scorer change.
- Headline moved from sealed set 3 (7 gold deviations) to sealed set 5 (47, complete gold): strict recall 68.1% (32/47, Wilson 95% 53.8%-79.6%), strict precision 91.4% (32/35). The 80% recall target is stated as not demonstrated on a blind set.
- Surfaced recall (93.6%, 44/47) is shown only as a safety metric with its definition. Compliance is shown both ways: scorer mean over submittals 82.5%, rows 165/198 = 83.3%.
- Changed: README accuracy section and honesty notes, `evidence/JUDGE-PACKET.md`, deck (`deck/build_deck.py`: new held-out slide 6, set 4 and set 5 rows, `--heldout` table; 9 slides).
- Held-out table (`python3 deck/build_deck.py --heldout`):

| Set | Status | Strict recall (Wilson 95%) | Strict precision | Other precision view | Surfaced recall (safety metric) | Compliance (scorer / rows right) | Wrong but confident | Unsure / not returned | Citations valid | Source |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | burned: looked at after its run | 100.0% (3/3; 43.8%-100.0%) | 60.0% (3/5) | - | not measured | 100.0% / 7/7 = 100.0% | 0 | 0 / 0 | 965/980 | evidence/T7-cloud.json |
| 2 | regression only: looked at before | 90.0% (9/10; 59.6%-98.2%) | 90.0% (9/10) | - | 100.0% (10/10) | 84.7% / 32/38 = 84.2% | 0 | 5 / 1 | 321/353 | evidence/T7b-w11-cloud.json |
| 3 | sealed, run once; only 7 gold deviations | 85.7% (6/7; 48.7%-97.4%) | 85.7% (6/7) | - | 85.7% (6/7) | 90.9% / 18/20 = 90.0% | 0 | 1 / 0 | 417/417 | evidence/T7c-cloud.json |
| 4 | sealed, run once, then burned | 60.0% (24/40; 44.6%-73.7%) | 48.0% (24/50) | gold-row 96.0% (24/25); 25 no-gold flags not adjudicated | 95.0% (38/40) | 74.0% / 71/96 = 74.0% | 1 | 19 / 4 | 6599/6599 | evidence/T7d-cloud.json, evidence/T7d-protocol-diagnostic.json |
| 5 | sealed, run once, complete gold (headline) | 68.1% (32/47; 53.8%-79.6%) | 91.4% (32/35) | protocol 100.0% (1 no-gold flag adjudicated true, 2 duplicates) | 93.6% (44/47) | 82.5% / 165/198 = 83.3% | 2 | 23 / 6 | 693/693 | evidence/T7e-cloud.json, evidence/T7e-protocol.json |
| 6 | pending, run once by 2026-12-06 | pending | pending | pending | pending | pending | pending | pending | pending | - |

## Wave 16A (2026-12-04): public docs after sealed set 6 (no run, no scoring change)

- Data used: `evidence/T7f-cloud.json`, `evidence/T7f-protocol.json` (set 6, sealed, run once, frozen pipeline, resolver off) and `evidence/W15A-set6-diagnosis.md` (read after the run). No pipeline run, no prompt, threshold or scorer change.
- Changed: README accuracy section, `evidence/JUDGE-PACKET.md`, deck (`deck/build_deck.py` adds the set 6 rows; headline is sets 5 and 6 together).
- Set 6: strict recall 40.0% (28/70, Wilson 95% 29.3%-51.7%), strict precision 73.7% (28/38, Wilson 58.0%-85.0%), gold-row 77.8% (28/36), surfaced 65.7% (46/70), wrong-but-confident 13, unsure 35, not returned 69/255, citations 858/858, $2.27, 382 s. Misses 80% recall and 85% precision.
- 60 of 69 not-returned rows come from clause-level gold vs one-to-one matching (180 extracted vs 251 gold); 7 never extracted, counted as misses. Many-to-one rescoring 36/70 = 51% is diagnostic only.
- Not done (freeze): clause-atomic extraction, bracket-option rule, unit recheck. Any gain needs a fresh sealed set.

| Set | Status | Strict recall (Wilson 95%) | Strict precision | Other precision view | Surfaced recall (safety metric) | Compliance (scorer / rows right) | Wrong but confident | Unsure / not returned | Citations valid | Source |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | burned: looked at after its run | 100.0% (3/3; 43.8%-100.0%) | 60.0% (3/5) | - | not measured | 100.0% / 7/7 = 100.0% | 0 | 0 / 0 | 965/980 | evidence/T7-cloud.json |
| 2 | regression only: looked at before | 90.0% (9/10; 59.6%-98.2%) | 90.0% (9/10) | - | 100.0% (10/10) | 84.7% / 32/38 = 84.2% | 0 | 5 / 1 | 321/353 | evidence/T7b-w11-cloud.json |
| 3 | sealed, run once; only 7 gold deviations | 85.7% (6/7; 48.7%-97.4%) | 85.7% (6/7) | - | 85.7% (6/7) | 90.9% / 18/20 = 90.0% | 0 | 1 / 0 | 417/417 | evidence/T7c-cloud.json |
| 4 | sealed, run once, then burned | 60.0% (24/40; 44.6%-73.7%) | 48.0% (24/50) | gold-row 96.0% (24/25); 25 no-gold flags not adjudicated | 95.0% (38/40) | 74.0% / 71/96 = 74.0% | 1 | 19 / 4 | 6599/6599 | evidence/T7d-cloud.json, evidence/T7d-protocol-diagnostic.json |
| 5 | sealed, run once, complete gold (headline with set 6) | 68.1% (32/47; 53.8%-79.6%) | 91.4% (32/35) | protocol 100.0% (1 no-gold flag adjudicated true, 2 duplicates) | 93.6% (44/47) | 82.5% / 165/198 = 83.3% | 2 | 23 / 6 | 693/693 | evidence/T7e-cloud.json, evidence/T7e-protocol.json |
| 6 | sealed, run once, frozen, clause-level gold (headline with set 5) | 40.0% (28/70; 29.3%-51.7%) | 73.7% (28/38) | gold-row 77.8% (28/36); 0 no-gold flags, 2 duplicates | 65.7% (46/70) | 49.8% / 131/255 = 51.4% | 13 | 35 / 69 | 858/858 | evidence/T7f-cloud.json, evidence/T7f-protocol.json |

## Wave 17A (2026-12-05): clause-atomic split, bracket options, unit check (DEV data, flags default OFF)

- Dev data, disclosed: sets 4, 5 and 6 (all already run once and burned) plus the seeded set were used to tune and gate this wave. Numbers below are DEV numbers, not held-out evidence. Set 7 was not touched.
- One frozen prompt set; no row-specific rules, no examples or expected answers in prompts or code. Scorer untouched (`scripts/score_protocol.py`, strict one-to-one sp-1).
- (a) `SPECLOCK_ATOMIC=1` (`src/speclock/atomic.py`): deterministic span-grounded split of a requirement into independently testable sibling clauses (exact quotes, deduplicated) plus a conservative missed-clause pass; `compliance.dedupe_deviations` keeps each sibling's own finding.
- (b) `SPECLOCK_BRACKET=1` (`src/speclock/guards.py`): an "[a][b]" option list is read with every option; if the option changes the verdict the row becomes unsure with both quotes.
- (c) `SPECLOCK_UNITS=1` (`src/speclock/guards.py`): deterministic fail-safe unit conversion check before a "complies" stands; a mismatch or unreadable unit demotes to unsure.
- Paired strict results, atomic+units vs frozen baseline (TP / FP / recall): set 4 23/0/57.5% vs 21/1/52.5%; set 5 29/1/61.7% vs 32/0/68.1% (REGRESSION -3 TP); set 6 35/3/50.0% vs 28/8/40.0% (set-6 strict precision 87.5%, gold-row 92.1%). Pooled recall 87/157 = 55.4% vs 81/157 = 51.6%.
- Citations: sets 4/5/6 100% verified (7523/7523, 846/846, 1011/1011), 0 fabricated. Offline with all flags on: rc 0, 0 non-loopback sockets, gated to unsure.
- Seeded gate (TP>=21, FP<=2): atomic+units 20 caught / 5 false flags = FAIL; frozen baseline same day 22 caught / 3 false flags (also over FP<=2, so the seeded FP gate fails before any W17A change; the TP drop is atomic). Two misses are the seeded scorer pairing the gold row with the sibling that complies; extra flags are sibling clauses of one gold row.
- Bracket guard: set-6 replay 28 -> 27 TP, no gain. Units guard: no strict change on any set.
- Decision: all three flags stay default OFF. Targets (pooled recall >=80%, precision >=85%, no per-set recall regression) NOT met. Logs and dumps: build/w17a/ (scratch, not committed).

## Wave 17C (2026-12-05): recall-safe atomic + rescue of rule-held unsure rows (gates failed, both off)

- Data used: seeded dev set and held-out sets 4, 5, 6 (dev), unsealed only via scripts/heldout_seal.py into a scratch dir deleted afterwards. Set 7 not touched.
- `SPECLOCK_ATOMIC_SAFE=1` (`pipeline.sibling_flags`): the whole-requirement findings stay exactly as the frozen baseline gives them; only requirements whose whole finding is complies or unsure are split into sibling clauses, and only sibling deviates/missing rows are added. A first version also split missing parents (about 1,025 extra sibling-missing rows); fixed before the scored runs. Test: `tests/test_atomic_safe.py`.
- `SPECLOCK_RESCUE=1` (`compliance.rescue_one`): rows left unsure by a named rule (verifier demotion, absent document, conflict) get a second look by the same model at higher effort with both quotes shown; 2 samples must both say DEVIATES with a REQUIRED/STATED pair that passes `check_resolution`, else the row stays unsure. Differs from W14A: only rule-held rows, one-way (unsure to deviates), 2/2 agreement, same model.
- Miss classes before (pooled 4-6, 74 misses of 157): unsure 38 (verifier 12, absent doc 8, conflict 7, dedupe 6, other 5), alignment 15, wrong complies 13, missing+sibling 3, not extracted 3.
- Held-out 4/5/6 strict TP/FP (gold 40/47/70), baseline (w17a dumps) vs both flags: 21/1 -> 26/0, 32/0 -> 39/0, 27/8 -> 40/13. Pooled recall 80/157 = 51.0% -> 105/157 = 66.9%; precision TP/(TP+FP) 89.9% -> 89.0%. No per-set regression. Citations 100%.
- Same run split: whole rows only 22/32/29; + siblings 23/32/30 (FP +2 on set 6); + rescue 26/39/40 (FP +1). Rescue gives about +20 TP, siblings about +2.
- Seeded gate (TP >= 21, FP <= 2, 3 runs): baseline TP 22/22/22, FP 2/2/3 (the baseline itself misses FP <= 2 in 1 of 3). Both flags: TP 22/22/22, FP 4/2/4 -> FAIL (sibling rows add 1-2 FP; the one rescued seeded row, s2623-2 2.5.2.1-r2, is a false flag also seen in W14A).
- Decision: both flags stay default 0. Recall target 80% not met. Runs in build/w17c (sr*, h*, so*).
- Rescue only (siblings off), held-out from the same run with sibling rows stripped: 25/0, 39/0, 39/11 -> pooled recall 103/157 = 65.6%, precision 90.4%. Seeded 3 fresh runs: TP 22/22/22, FP 2/3/2, 0 rows rescued, the same as the baseline spread (2/2/3). Still a strict FAIL (FP 3 in one run), so the flag stays off; the FP 3 is not caused by rescue. This is the candidate for the next gate (more seeded runs or a gate on mean FP).

## Wave 18A (2026-12-05): set 7 selection run, v1 vs rescue-only (no tuning after access)

- Protocol written and hashed before access: `evidence/PROTOCOL-AMENDMENT.md` (commit 29d951a, tag speclock-frozen-v3). Run once; full numbers in `evidence/T7g-summary.md`.
- v1: strict recall 47.1% (33/70), strict precision 63.5% (33/52), wrong-but-confident 27, false flags 19, 0 citation failures.
- Rescue-only (experimental, `claude-opus-5-5`): 55.7% (39/70), 66.1% (39/59), wrong-but-confident 27, 0 citation failures.
- Selection rule: (b) precision >= 85% not met, so **v1 ships** and rescue stays disabled. The recall >= 80% / precision >= 85% anchor and the original round-6 rule were not met for either version.
- Set 7 is now a selection set. No rerun, tuning, prompt, gold or scorer change after access.

## Wave 19A (2026-12-05): public docs from one claims sheet (no run, no code change to src, prompts, scorer or gold)

- New `CLAIMS.md` (repo root) is the single source for every public number; README, `evidence/JUDGE-PACKET.md`, deck (`deck/build_deck.py`, 10 slides) and the film copy from it.
- Lead sentence everywhere: "On our one-time sealed synthetic selection set (10 submittals, 320 gold rows and 70 deviations), shipping v1 found 33/70 deviations: recall 47.1%, precision 63.5%, with 27 wrong-but-confident outcomes and zero citation failures. This did not meet our recall >= 80% / precision >= 85% target and is not field validation."
- Development figures kept apart and never pooled with set 7: v1 dev sets 4-6 pooled 80/157 = 51.0% recall, strict precision 65.3% (81/124), gold-row precision 89.9% (80/89); rescue dev sets 4-6 103/157 = 65.6%, gold-row precision 90.4% (strict not measured). The W17C "precision" figures above are gold-row precision (evidence/dev-fp-audit.md).
- Deck: held-out table gains the set 7 row (marked SHIPPING RESULT); sets 4-6 relabelled as dev data; new slide 5 "Evidence and limits". Film: old accuracy scene (sets 5 and 6) replaced by one "Evidence and limits" card voicing the lead sentence; demo scenes labelled as a replay of a recorded run.
- Model disclosure corrected: rescue default model is `claude-opus-5-5`; entry model `claude-sonnet-5-5`.
- No further prompt, model, threshold or rescue tuning (Ergo W19 decision).

## Wave 20B (2026-12-05): deterministic precision flags, review bands, offline Assist only (dev data only)

- New flags, all default OFF: `SPECLOCK_DEDUP`, `SPECLOCK_OPTION_GUARD`, `SPECLOCK_ALIGN_GUARD` (`scripts/derive_precision.py` derives them from saved predictions, no model calls).
- Dev sets 4-6 pooled, v1: strict precision 65.3% (81/124) -> 74.3% (81/109) with DEDUP + ALIGN_GUARD, wrong-but-confident 20 -> 17, 0 true deviations lost. OPTION_GUARD dropped: it lost 3 true deviations. Rescue stays off.
- Review bands A-D frozen and labelled "not probabilities"; dev per-band strict precision in `evidence/calibration-dev.md`: A 39/50 78.0%, B 35/58 60.3%, C 7/16 43.8%.
- Offline status: "Assist only: retrieval and citation support; no compliance verdicts" (`src/speclock/config.py` `ASSIST_ONLY_STATUS`), printed before upload and in every export.
- `evidence/PROTOCOL-AMENDMENT-2.md` committed before set 8 was run: candidate = v1 + DEDUP + ALIGN_GUARD; it ships only if on set 8 it has zero citation failures, strict precision at least 5 points above v1, at most one true deviation lost and no increase in wrong-but-confident.

## Wave 20C/20D (2026-12-05): set 8 sealed; value claim reworked

- Set 8 (heldout8, T8g) generated and sealed: 24 submittals, 480 gold rows, 168 deviations (`evidence/T8g-seal.md`, `evidence/T8g-gold.sha256`).
- Eight-hour manual baseline withdrawn; value is measured runtime (170 s, 78 pages, 22 reviewer actions) plus `scripts/value_calc.py`.

## Wave 21A (2026-12-05): set 8 run once under PROTOCOL-AMENDMENT-2 (no tuning after access)

- Prediction hashes committed before scoring (`evidence/T8g-pred-hashes.txt`).
- v1: strict recall 69.0% (116/168, CI 61.7-75.5%), strict precision 100% (116/116, CI 96.8-100%), wrong-but-confident 2, 0 citation failures, surfaced 166/168.
- DEDUP + ALIGN_GUARD bundle: identical to v1 (+0.0 precision), so the ship rule failed; **v1 ships** and the bundle stays off by default, experimental.
- Bands on set 8: A 55/55, B 55/55, C 6/6, so set 8 cannot show sorting.
- Set 8 is easier than set 7 (one requirement per paragraph, no duplicates, generator-clean): internal synthetic confirmation, not field validation. Realistic precision stays set 7 63.5% and dev 4-6 pooled 65.3%.

## Wave 22A (2026-12-05): final sync of public docs and film (no run, no change to src, prompts, scorer or gold)

- CLAIMS.md gains the set 8 sentence and a "Precision bundle, review bands and offline status" section; README, LINKS.md (new), JUDGE-START, JUDGE-PACKET, DEVPOST-STORY and the deck (10 slides) copy from it.
- Film: S1 now "78 pages for one package", S10 adds the set 8 line, S11 says 170 s and 22 reviewer items with review time not measured; only S1, S10 and S11 re-voiced (el-daniel). Film 293 s.

## Wave 23A/23C (2026-12-05): candidate A vs B on dev; set 9 built and sealed

- `evidence/PROTOCOL-AMENDMENT-3.md` committed before any candidate B dev run. Candidate B (`SPECLOCK_BUNDLE_B`: context builder, atoms, unit comparator, bracket scoping, one adjudication pass over unsure rows) on pooled dev sets 4-6: strict recall 59.9% (94/157; gate >= 70%), strict precision 65.3% (94/144; gate >= 85%), surfaced 78.3% (gate >= 95%): failed gates 1-3. **Candidate A ships** (v1 + DEDUP + ALIGN_GUARD; dev precision 74.3%) (`evidence/W23A-dev-AB.json`).
- Set 9 (heldout9, T9g) generated and sealed: 30 submittals, 600 gold rows, 180 deviations, 40 of 130 submittal pages scanned images (`evidence/T9g-seal.md`).

## Wave 24A (2026-12-05): set 9 run once with candidate A (no tuning after access)

- `evidence/PROTOCOL-AMENDMENT-4.md` committed and tagged `speclock-frozen-v5` (ca64a99) before the run; prediction hashes committed before scoring. One run, $3.09, 636 s.
- Candidate A, no OCR: strict recall 41.7% (75/180, Wilson 34.7-49.0%), strict precision 89.3% (75/84, Wilson 80.9-94.3%), 1152/1152 citations valid, 28 wrong-but-confident (complies-only; all-status 185). Text pages: recall 61.0%, precision 90.4%, surfaced 95.1%. Scanned pages: 0 of 57 found; 148 of 166 rows answered 'missing'. 80/85 anchor NOT met.
- Scorer slice fix (field `page` vs `submittal_page`); predictions and headline numbers unchanged.

## Wave 25A (2026-12-05): OCR front-end and no-usable-text rule (after set 9; dev text PDFs and own synthetic scans only)

- `src/speclock/parsers/ocr.py` (tesseract CLI, on by default when installed; `SPECLOCK_OCR=0` off). `low_quality_scan()`: a page with no usable text turns `missing` and `complies` into `unsure` with a hand-off. Merged on main (710833f).
- Checks: text-layer output byte-identical on dev sets 4-6 and repo PDFs (`evidence/W25A-parity-dev.json`); own synthetic scanned fixtures pass. NOT re-scored on set 9; no number in the lead comes from this code.

## Wave 26A (2026-12-05): public docs and film moved to the set 9 lead (no run, no change to src, prompts, scorer, gold or predictions)

- CLAIMS.md rewritten around the set 9 lead, the OCR status sentence and the A-shipped / B-failed sentence; sets 7 and 8 relabelled as burned selection and confirmation sets. README, JUDGE-START, JUDGE-PACKET, DEVPOST-STORY, LINKS and the deck copy from it; README gains "Run candidate A, and what is on by default".
- Earlier claims that scanned pages fail closed are corrected: on set 9 they did not.
- Film: only S10 changed (card and voice, el-daniel, 396 credits). Film 283 s.
