# Protocol amendment 2: deterministic precision bundle, before set 8 (Wave 20B)

Written 2026-12-05 (UTC) before any access to set 8 (heldout8, tag T8g). Set 8 has never been unsealed or run.
Base commit c2cadab (W20C seal of set 8). This file is committed with the flag code; tag on that commit:
speclock-frozen-v4. Set 8 unseal and run_benchmark --set heldout8 refuse until this file is committed unchanged.

## Flags (all default OFF; no model calls; code src/speclock/precision.py)
- SPECLOCK_DEDUP: reporting-layer merge. Findings with the same verdict, same normalized requirement value, same
  applicability scope and same bracket-option text that rest on an identical submittal quote become one reported
  finding keeping every distinct quote and location. Raw findings stay unchanged beside it (`raw_findings`, `merges`).
- SPECLOCK_OPTION_GUARD: a deviates resting only on an unselected bracketed spec option becomes unsure + hand-off.
- SPECLOCK_ALIGN_GUARD: a deviates/complies must align exactly to its requirement (id is a requirement of this
  check, id matches section and paragraph, spec citation is the requirement's own source, required numbers are in
  the requirement, and for deviates the cited spec text shows the required value); a mismatch becomes unsure + hand-off.

## Dev selection (saved outputs of sets 4-6 only; frozen sp-1 strict; set 7 not used)
| variant | set 4 TP/FP/FN, prec, WBC | set 5 | set 6 | true dev. lost |
|---|---|---|---|---|
| v1 | 21/30/19, 41.2%, 5 | 32/3/15, 91.4%, 2 | 28/10/42, 73.7%, 13 | - |
| DEDUP alone | 21/22/19, 48.8%, 5 | unchanged | unchanged | 0 |
| OPTION alone | 21/28/19, 42.9%, 5 | 30/3/17, 90.9%, 2 | 27/10/43, 73.0%, 13 | 3 |
| ALIGN alone | 21/25/19, 45.7%, 4 | unchanged | 28/8/42, 77.8%, 11 | 0 |
| DEDUP + ALIGN | 21/17/19, 55.3%, 4 | 32/3/15, 91.4%, 2 | 28/8/42, 77.8%, 11 | 0 |
| all three | 21/15/19, 58.3%, 4 | 30/3/17, 90.9%, 2 | 27/8/43, 77.1%, 11 | 3 |
Pooled DEDUP + ALIGN: TP 81 -> 81, flags 124 -> 109, strict precision 65.3% -> 74.3% (+9.0 points), WBC 20 -> 17,
citation failures 0 and 0. OPTION_GUARD is DROPPED: it costs 3 true deviations on dev (sets 5 and 6 treat bracketed
defaults as selected). Dev numbers are selection numbers on synthetic sets, not a forecast for set 8.

## Versions compared on set 8
- v1 = frozen v1 behaviour: code at speclock-frozen-v4 with every flag off (SPECLOCK_DEDUP, SPECLOCK_OPTION_GUARD,
  SPECLOCK_ALIGN_GUARD, SPECLOCK_RESCUE, SPECLOCK_ATOMIC, SPECLOCK_ATOMIC_SAFE, SPECLOCK_BRACKET, SPECLOCK_UNITS unset).
  Settings as amendment 1: claude-sonnet-5-5, SPECLOCK_EFFORT medium, verifier on (AB), SPECLOCK_ONLY_COMPLIANCE=1, cloud.
- Candidate = v1 + SPECLOCK_DEDUP + SPECLOCK_ALIGN_GUARD. It is deterministic, so it is computed from v1's saved set 8
  rows, never from a second model run:
  `scripts/derive_precision.py derive --dump <v1 set 8 dump> --out <cand> --dedup --align`.

## How it runs (once, no reruns)
1. v1: `scripts/run_benchmark.py --mode cloud --set heldout8` with SPECLOCK_PRED_DUMP set. One run.
2. Candidate derived as above. Both folders sha256-hashed before scoring.
3. `scripts/derive_precision.py compare --gold <set 8 gold> --base <v1> --cand <cand> --docs <set 8 docs>` (frozen
   sp-1 strict via score_protocol.py, run_benchmark wrong-but-confident at 0.7, citation failures via
   citations.check_source). Raw and processed (merged) results are both published, with Wilson 95% intervals.
4. `derive_precision.py bands` for both: validates the frozen review bands (evidence/calibration-dev.md) once.

## Ship rule (mechanical, evaluated once)
Ship the candidate ONLY IF on set 8 all hold: (a) zero citation failures; (b) strict precision at least 5 points
above v1; (c) at most one true deviation lost (gold deviates rows caught by v1 and not by the candidate);
(d) no increase in wrong-but-confident. Otherwise keep frozen v1. Publish the outcome and every number either way.

## Labels fixed now
- Set 7 stays a selection set (looked at in W18A); it is never called untouched validation.
- Set 8 is internal synthetic confirmation (programmatically injected deviations), not field validation.
- Review bands A >= 0.90, B 0.70-0.90, C 0.50-0.70, D < 0.50 order the review queue; they are not probabilities.
- No tuning, prompt, flag, gold or scorer change after the first set 8 access.

## Hashes (method of amendment 1: sha256 of `git ls-files <dir> | xargs shasum -a 256`)
- src/: 879af47d49aea01e646d827a3adb6cf55b0b3d3a293845a9420f2a81e74d1fe6
- prompts/: d61a6e3e473e52a31dd73da970bf05e8f9faf85062b436f54ad1192e9d249d4b (unchanged since amendment 1)
- scripts/score_protocol.py: c2fded49d26e71e0f01a281cc84592e2ffe72dd8fd71e42fb47367e6ddd30a46 (unchanged since amendment 1)
- scripts/derive_precision.py: 8173e61d48727fdeb27e98e6e0327cd92248156b7d44dccff094084572d400dd
- scripts/run_benchmark.py: f1def0ae03f92c44d4332d7b66c647f85e25c9985866a8648c9bb42fc912dcfd
- scripts/heldout_seal.py: e2e471b95938c8d68245f568b997e98023988ed87fb31edc509f49bdd75c150b
- Sealed set 8 archive fable/sealed8/heldout8.tar.enc: 76302e2722ee8740f2bd0745bc4368c23fdc161c7b0a3c4d76c9db7848b8ede4
