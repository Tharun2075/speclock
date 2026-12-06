# Protocol amendment 3: candidate A vs candidate B, before any B dev run (Wave 23A)

Written 2026-12-05 (UTC) before any code of candidate B ran on dev sets 4-6, and before set 9 exists for this
worker. Base commit 091737c (HEAD at writing). Binding plan: build/ergo-w23/response.txt sections 2 and 3.
Sets 7 and 8 are burned selection evidence: no reruns, no row-level use. Set 9 is the sole clean confirmatory set.

## The two candidates (no third candidate)
- **A** = frozen v1 + SPECLOCK_DEDUP + SPECLOCK_ALIGN_GUARD (amendment 2 bundle). SPECLOCK_RESCUE stays OFF.
- **B** = A + one flag SPECLOCK_BUNDLE_B=1 (default OFF; turning it on also turns on dedup + align). B adds, on
  top of the frozen v1 rows:
  1. a context builder: footnotes/notes inlined, table header lines and units kept with the cited cell, internal
     cross-references ("see paragraph/table/note X") resolved one hop; a marker or reference that cannot be
     resolved, or resolves to more than one place, is recorded as a context problem and the row stays unsure;
  2. an atomic requirement representation (requirement id, clause text, applicability condition, bracket
     option state, value/unit, min/max, inclusivity, exact source span);
  3. a deterministic numeric/unit comparator (equivalent units, inclusive limits, explicit table/text values);
  4. bracket scoping (an explicitly unselected option is not applicable; an unresolved option choice goes to
     review, never to an automatic verdict);
  5. ONE bounded model adjudication pass over rows that are unsure after v1, only those, with the expanded local
     context. It returns per atom: applicability, conflict type, exact requirement quote and exact submittal
     quote. Auto-deviation only with verified applicability and verified citations plus either a comparator
     proof or a valid adjudicated conflict; auto-complies only when every applicable atom is resolved;
     everything else stays unsure with its hand-off.
  No gold-specific lookups, no embedded answers, no per-document branches, no trap-name switches. B is not the
  old rescue (no Opus, no sampling vote, no thresholds tuned on dev).

## How B is validated (dev sets 4-6 pooled; sets 1-3 only for debugging and unit fixtures)
- v1 rows = the saved frozen v1 outputs already used in amendment 2: set 4 build/w17a/d4-base, set 5
  build/set5-dump, set 6 build/set6-dump. B is computed from exactly these rows (paired by construction), the
  adjudicator being its only model calls (claude-sonnet-5-5, SPECLOCK_EFFORT medium), with
  `scripts/derive_bundle_b.py`, which calls the same `bundle_b.apply` the pipeline calls under the flag.
  A is derived from the same rows with `scripts/derive_precision.py derive --dedup --align`.
- At most two full validation runs of B on pooled sets 4-6. Run 2 happens only to fix a defect that is visible
  without gold (crash, unparsed replies, citation failures, spend); the last run is the decision run. No
  threshold tuning, no sweeps, no per-trap switches between runs.
- Raw predictions of every run are saved and sha256-hashed before scoring. Gold is unsealed only with
  scripts/heldout_seal.py into a scratch folder that is deleted by exact path after scoring. Scorer
  scripts/score_protocol.py sp-1 strict, unchanged.

## Exact ship rule (Ergo section 3, evaluated once at H16)
Select **B** only if pooled dev sets 4-6 show ALL of:
1. strict recall >= 70% AND at least 10 percentage points above v1;
2. strict precision >= 85%;
3. reviewer-surfaced recall >= 95%;
4. zero citation-verifier failures;
5. no increase in wrong-but-confident auto-compliance versus v1.
Otherwise select **A**. No third candidate. If B is not selected, its model adjudicator is removed from the
shipped artifact (the flag stays default OFF).

Definitions (fixed now):
- strict recall / strict precision = sp-1 strict (true_on_gold / gold deviates; true_on_gold / all flags).
- reviewer-surfaced recall = gold deviates rows aligned to a deviates finding or to an unsure finding that
  carries a hand-off (run_benchmark surfaced rule). It is reported SEPARATELY, with the hand-off rate, and is
  NEVER counted as a true positive or mixed into strict recall.
- wrong-but-confident auto-compliance = findings with status complies and confidence >= 0.7 aligned (sp-1
  one-to-one alignment) to a gold row whose status is not complies. The all-status wrong-but-confident count
  of run_benchmark is reported beside it.
- citation failures = cited quotes not found on their cited page (citations.check_source) over all reported
  findings. Zero citation failures means citation validity, not proof of correct applicability.
- Report: counts and percentages, Wilson 95% intervals, per-trap slices when the gold carries a trap field,
  autonomous strict metrics and surfaced recall as separate numbers, hand-off rate, citation failures.

## After selection
1. Freeze the selected artifact (code, prompts, flags, model id); tag `speclock-frozen-v5` only at that freeze.
2. Set 9 is run ONCE with the frozen artifact, raw predictions saved and hashed, then scored with unchanged sp-1.
3. Set 9 cannot trigger edits, flag changes, another run or a set 10. The outcome is reported as is.
4. The 80/85 anchor is claimed only if set 9 reaches both thresholds.
5. Set 9 is self-built synthetic internal evidence, not Kaya-held or field validation.

## Spend
Dev B runs: adjudicator calls only, capped with SPECLOCK_USD_CAP (worker cap about 15 USD in total).
