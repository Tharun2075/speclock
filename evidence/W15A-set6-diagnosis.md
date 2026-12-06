# W15A set 6 diagnosis (copy of the Wave 15A worker report, read-only post-hoc analysis of evidence/T7f-cloud.json; no rerun, no tuning)

# W15A — set 6 diagnosis (read-only; nothing in src/prompts/scoring/gold changed; no pipeline run)
Inputs: speclock/evidence/T7f-cloud.json, T7f-protocol.json, set6-dump/, gold heldout6 + heldout5 (unsealed to scratch, deleted). Repro of scorer alignment gives 68 not_returned (reported 69; 1 row off from tie order).
## 1. 69 not_returned — almost all a granularity/alignment artefact, not lost output
- Pipeline extracted 180 reqs vs 251 gold (21-13-13 27/46, 23-30-00 36/57, 26-11-16 49/68, 26-51-00 36/54; 21-30-00 32/26). Findings per pair = extracted count, citations 858/858 → no drops.
- Merged (pred exists but one-to-one scorer gave it to a sibling gold row from the same sentence): 60 (complies 45, deviates 14, missing 1).
- Never extracted: 7 (complies 4, deviates 2 [P6-118 table_vs_text bracket list, P6-335 min_max], missing 1). Extracted but quotes don't match: 1 (missing).
- Citation-check drop: 0. API/limit/timeout error: 0 (w14-set6.log 891 B, 0 error/fail/429/timeout lines; MAX_TOKENS 16000, retry-at-half-batch, no truncation seen).
- Root: set 6 gold is clause-level (sentences split into fragments, many with UFGS [a][b] options); 133/255 gold rows share their best pred with another gold row. Set 5 gold matched our granularity (extraction gold/pred 35/51, 39/38, 35/35, 23/23; 6 not_returned).
## 2. Wrong-but-confident (13 reported; 14 at conf>=0.7 in repro)
- Alignment artefact, 7: P6-1, P6-27, P6-256, P6-350, P6-353 (a correct flag about a sibling clause landed on a complies/missing row); P6-23, P6-425 (a "missing" finding about another req aligned to a complies row).
- Bracket-option reading, 4 (P6-39, P6-43 plain; P6-112 min_max; P6-233 plain): spec lists [opt1][opt2]; gold assumes the first option (assumed_option), model reads "any listed option" → complies. Gold convention vs model; arguably gold-debatable.
- Real model error, 3: P6-86 unit (computed 80,000 h ≈ 9.1 yr then said meets 10 yr), P6-398 unit (m/s vs ft/s), P6-82 footnote (ignored note limiting charger).
## 3. False flags and misses by trap
- Flags on non-deviates gold rows (repro 7): all 7 have a deviates or missing sibling in the same sentence → merge artefacts, 0 genuine false positives. Plus 2 duplicates.
- Deviates caught by trap (set 6): min_max 7/13, footnote 6/13, table_vs_text 6/14, unit 5/14, plain 4/16. Missed 42: not_returned 16, unsure 18, complies 8.
- Trap mix, set 6 vs set 5 deviates: plain 23% vs 15%, unit 20% vs 21%, table_vs_text 20% vs 21%, min_max 19% vs 23%, footnote 19% vs 19%. Mix is similar → trap mix does not explain the drop; plain (mostly bracket options) is the weakest at 4/16.
- Many-to-one what-if (one pred may serve sibling rows): deviations caught 36/70 (51%) vs 28/70; 2 deviates rows have no candidate.
## 4. Structure vs set 5
- Gold reqs/spec ~50 vs ~33; 255 pairs vs 198; set 5 gold had no trap-free bracket-option rows. Limits (MAX_TOKENS, VERIFY 4000, RESOLVE 6000, batching, builtin 40-page cap not on this path) did not truncate.
## Gold spot-check (10 random set-6 rows, seed 615)
- 0/10 clearly wrong; 1/10 debatable (P6-43: deviates only under the "first bracket option" convention). Rate 0% clear, 10% convention-dependent. Caveat: my pdftotext quote lookup failed (path), so labels were judged on quotes+why, not re-read from PDF.
## Fixes (max 3, by impact = items × fail rate; each needs a fresh unseen set to validate)
1. Clause-atomic extraction: split compound sentences and each requirement-bearing clause into its own requirement (~60 not_returned + 7 artefact flags/WBC, ~67 rows). Needs a fresh set.
2. Bracketed-option rule: when a spec keeps [a][b] editor options, treat the first/selected option as required (or return unsure with both readings), never "any option meets" (~4 WBC + part of 16 plain misses). Needs a fresh set.
3. Unit/number recheck before "complies": force explicit conversion and compare in the verify step (P6-86, P6-398; unit 5/14 caught; plus 18 deviates→unsure). Needs a fresh set.
(Scorer note, not a fix to apply: one-to-one alignment penalises granularity mismatch; a many-to-one view would read 51% recall.)
