# Protocol amendment for sealed set 7 (Wave 18A)

Written 2026-12-05T02:10Z, before any access to set 7 (heldout7, tag T7g). Set 7 has never been unsealed or run.
Base code: commit 2c9f319 (W17C) plus this file and scripts/derive_rescue.py. Tag on this commit: speclock-frozen-v3.

## Original rule (round 6, approved before the dev work)
The new version ships only if it passes dev AND, on set 7, strict sp-1 recall >= 80%, precision >= 85% and zero
fabricated citations; otherwise the old version (tag speclock-frozen-v1) ships.

## Why it is amended
Dev results after round 6 (sets 4-6, already looked at, one run each, about 3 TP of run noise): baseline pooled strict
recall 80/157 = 51.0%, precision 89.9%; rescue-only 103/157 = 65.6%, precision 90.4%, no per-set recall regression,
0 fabricated citations. The miss ledger puts the recall ceiling near 70% even if every unsure row were fixed, so the
80% anchor is very unlikely on set 7 for either version. This is a post-dev relaxation of the ship rule, made and
hashed before set 7 is touched, and reviewed by the external reviewer (round 7: approve with changes; all changes
are applied below). It is not a pass of the original rule, and it is not claimed as one.

## Versions compared
- Baseline = frozen v1 behaviour: code at this commit with every new flag off (SPECLOCK_RESCUE, SPECLOCK_ATOMIC,
  SPECLOCK_ATOMIC_SAFE, SPECLOCK_BRACKET, SPECLOCK_UNITS unset; SPECLOCK_RESOLVE=0, SPECLOCK_RECHECK=0 defaults).
  Diff dd67743 (v1) -> 2c9f319 in src/ adds only flag-gated code, plus a sibling test in dedupe that needs the
  atomic split marker and is a no-op with the flags off.
- Candidate = rescue-only: SPECLOCK_RESCUE=1, SPECLOCK_ATOMIC_SAFE off, every other flag off.
- Frozen settings for both: main model claude-sonnet-5-5 (config default), SPECLOCK_EFFORT medium, verifier on
  (mode AB), SPECLOCK_ONLY_COMPLIANCE=1, cloud mode. Rescue calls use the code default config.RESOLVE_MODEL
  (claude-opus-5-5) at effort high, 2/2 samples, exactly as in the W17C dev runs; this is stated, not changed.

## How the runs are made (once each, no reruns)
1. Baseline: scripts/run_benchmark.py --mode cloud --set heldout7 with SPECLOCK_PRED_DUMP set (one run).
2. Candidate, paired: scripts/derive_rescue.py derive applies the SPECLOCK_RESCUE=1 branch of compliance.check
   (compliance.rescue_unsure, then the same final citation pass) to the baseline's saved final rows, using the
   cached extraction of the same run. So the candidate equals the baseline plus one-way rescues. Known
   difference from a fresh rescue run: a held-back row whose own citation failed in the final pass is not a rescue
   candidate here; their number is reported. Mechanics checked on dev set 4 before this file (21 -> 26 TP).
3. Both prediction folders are sha256-hashed before score_protocol.py runs on either.
4. Scoring: scripts/score_protocol.py --adjudicate (sp-1, unchanged; blind Opus adjudication kept in its own
   column, never merged into strict numbers), run_benchmark scoring for the same dumps, verify_citations.py per pair.

## Definitions fixed now
- Strict sp-1, one-to-one alignment, scorer score_protocol.py unchanged (hash below).
- Strict recall = gold deviates rows aligned to a deviates finding / gold deviates rows.
- Strict precision = true_on_gold flags / all flags (all findings with status deviates).
- Wrong-but-confident = a finding aligned to a gold row, answered complies or deviates with confidence >= 0.7, and
  wrong; exactly as run_benchmark.score_compliance counts it (CONFIDENT = 0.7).
- Citation failure = any cited quote not found on the cited page (verify_citations.py / citations.check_source).
- Ties retain v1.

## Selection rule (mechanical, evaluated once)
Ship rescue-only ONLY IF, on set 7, all four hold:
  (a) its strict recall is at least 4 TP higher than the baseline's;
  (b) its strict precision >= 85%;
  (c) zero citation failures;
  (d) its wrong-but-confident count <= the baseline's + 2.
Otherwise ship v1. Every criterion is reported with its numbers. The 80% recall anchor is reported plainly as met
or not met for both versions; if not met, the original round-6 rule is also reported as not met.

## After the look
No reruns, tuning, prompt, gold or scorer change after the first set 7 access. Set 7 becomes a selection set, not
untouched validation; any later claim of untouched validation needs a new sealed set.

## Seeded smoke (reported as is)
Seeded gate TP >= 21, FP <= 2 over 3 runs: baseline TP 22/22/22, FP 2/2/3; rescue-only TP 22/22/22, FP 2/3/2.
Both versions exceeded FP 2 once, so the original seeded gate failed for both. Mean FP (2.33 each) is
descriptive only and is never claimed as a pass.

## Hashes (at this commit)
- Sealed set 7 archive fable/sealed7/heldout7.tar.enc: 926c5719f8e2395a6af453d7a753c9dfe296a4c8f85335c7cee54f31bb29e9f3 (matches heldout7.sha256)
- src/ (sha256 of `git ls-files src | xargs shasum -a 256`): fc27045ad1a64b7d9353936cc06610b3927974ea743f931fd41698341629bada
- prompts/ (same method): d61a6e3e473e52a31dd73da970bf05e8f9faf85062b436f54ad1192e9d249d4b
- scripts/score_protocol.py: c2fded49d26e71e0f01a281cc84592e2ffe72dd8fd71e42fb47367e6ddd30a46
- scripts/run_benchmark.py: 8045c8cc467d2029a23afbb122e634630acb4dd98b30ff127d058a3995d0fa12
- scripts/heldout_seal.py: cca1d5a4e4140b4de043f695d0fcacf362a12c9bd4b2c137f917eba64dc86f89
- scripts/derive_rescue.py: 654c3cb77d226d8f469a040230acf63f2a03c1120226a0c9eeab66398425044f
- scripts/verify_citations.py: f53a49e7e631ef21568c23396e4404757dcd490cb50da29642f700dc74d02158
