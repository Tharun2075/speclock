> **Archive.** This is the earlier long README, kept for history and for the client-config and tool-output details. Its older numbers are superseded: `claims/claims.json` and the table in [README.md](../README.md) govern. Set 9 here is a historical sealed result from an older build, not current main.

# SpecLock

**Kaya AI Grand Challenge Edition 2 · Track 03 · hackathon entry**

SpecLock reads a data-centre electrical or mechanical spec, checks a vendor submittal against it, and levels the bids, all through one MCP server.
What it is built around:
- **Exact-quote verification.** Every finding cites the page with an exact quote, and the quote is checked word for word against the PDF.
- **Fail-closed citations.** If no quote can be checked, the item is dropped or handed off: the agent flags rather than guesses.
- **Engineer escalation.** Uncertain items go to the engineer of record with the reason and both quotes, and bid leveling ends in a recommendation that needs human approval. Nothing is ever awarded.

**Submission details (placeholders are filled in the Devpost entry form; RULES.md: a repository link, a demo video of up to 5 minutes, 2 to 4 named members with affiliations):**
- Division and track: Professionals, Track 03 (Vertical Agents: spec compliance, bid leveling).
- Public repository: `https://github.com/Tharun2075/speclock`
- Team members and affiliations: Dr Tharun Reddy Kandukuri, THATCHED Ltd.
- Demo video (4 min 41 s, under the 5 minute limit): `https://youtu.be/kvoXtIEX9_8`; the file is `video/speclock-demo.mp4` (not committed, a replay of a recorded run). In it a stock MCP client (the official Python SDK, `video/film_client.py`) connects over stdio and lists the 3 tools.

**Judges, start here:** [JUDGE-START.md](JUDGE-START.md) (one page: lead result, evidence links, film summary). All links in one short file: [LINKS.md](LINKS.md).
- Evidence map per criterion: [evidence/JUDGE-PACKET.md](evidence/JUDGE-PACKET.md); all numbers: [CLAIMS.md](CLAIMS.md).
- Design: viewer, deck and film cards use only the approved brand lock (copy `deck/BRAND.lock`: bg #F7F5EF, ink #14120F, accent #3B4A63; Instrument Serif, Geist, Geist Mono). Proof: [evidence/BRAND-CHECK.md](evidence/BRAND-CHECK.md), `brand-check` PASS, exit 0.
- Film (script `video/VO.txt`): UL 1778 vs UL 924 caught with both quotes; a stock MCP client lists the 3 tools; extract, check, level on one package; unsure items go to the engineer; offline run with the network blocked (Assist only); the set 9 result below (candidate A, no OCR; 0 found on scanned pages; OCR added later and not scored on set 9); measured cost and runtime (no by-hand hours figure).

## Set 9 result (historical) (one source of truth: [CLAIMS.md](CLAIMS.md))

On sealed synthetic set 9, run once (30 submittals, 600 gold rows, 180 deviations; harder than our earlier sets, with 31% of submittal pages scanned images), candidate A (v1 + dedup + align guard, no OCR) found 75/180 deviations: strict recall 41.7% (Wilson 95% 34.7-49.0%), strict precision 89.3% (75/84, Wilson 80.9-94.3%), with 1152/1152 citations valid and 28 wrong-but-confident passes. On text pages it found 61.0% of deviations at 90.4% precision and surfaced 95.1% to a reviewer; on scanned pages it found 0, because candidate A had no OCR and wrongly answered 'missing'. This did not meet our recall >= 80% / precision >= 85% target and is not field validation.

After the set 9 run we added an OCR front-end and a rule that a page with no usable text turns 'missing' and 'complies' into 'unsure' (both merged on main). They were checked only on our dev text PDFs (output byte-identical) and on our own synthetic scans, and were NOT re-scored on set 9, so the set 9 numbers describe candidate A without OCR.

- **The 80/85 anchor is not met.** Recall is 41.7%, far below 80%. Precision (89.3%) is above 85% on this set, but the anchor needs both.
- **Scanned pages did not fail closed on set 9.** Of the 166 rows on scanned pages, candidate A answered 'missing' on 148 (wrong for all 148), 'complies' on 8 (7 of them real deviations) and 'deviates' on 1 (a false flag); only 5 went to a person. The weakest trap kinds were general notes 0/20, cross references 0/10, addenda 0/7 and spec footnotes 2/10 (`evidence/T9g-summary.md`).
- **"28 wrong-but-confident"** counts `complies` answers at confidence >= 0.7 on rows that do not comply (21 on text pages, 7 on scanned pages). The older all-status count used for sets 7 and 8 (any confident wrong answer, including 'missing') is 185 on set 9, so 28 is not comparable with set 7's 27.
- **How candidate A was chosen.** Candidate B (context builder, unit comparator, one adjudication pass over unsure rows) was built and failed its pre-committed dev gate (recall 59.9% vs 70% needed, precision 65.3% vs 85% needed), so candidate A shipped. A was frozen as tag `speclock-frozen-v5` and run once under `evidence/PROTOCOL-AMENDMENT-4.md`, with prediction hashes committed before scoring. Spend: $3.09.
- **Sets 7 and 8 are burned** selection and confirmation evidence: set 7 (v1: recall 47.1%, precision 63.5%) and set 8, an easier set (v1: recall 69.0%, precision 100%), whose 100% precision is not a headline (`evidence/T7g-summary.md`, `evidence/T8g-summary.md`).
- An experimental "rescue" step (`claude-opus-5-5`) reached 55.7% recall and 66.1% precision on set 7, below the 85% bar, so it **stays disabled**.
- Development figures (sets 1-6, all looked at) are kept apart below and never pooled with sets 7-9: v1 on dev sets 4-6 pooled: about 51% recall (80/157), strict precision 65.3% (81/124; gold-row precision 89.9%, 80/89, a looser measure that leaves out duplicate and off-gold flags; evidence/dev-fp-audit.md).
- Customer value is unmeasured: we claim no time saving and no ROI (see "Value" below).
- Full numbers: `evidence/T9g-summary.md` (set 9), `evidence/T7g-summary.md` (set 7), `evidence/T8g-summary.md` (set 8), `evidence/calibration-dev.md` (review bands).

## Accuracy: release build (w33-release) with main baselines on the same sets

Source: [evidence/W33A-r12-result.json](evidence/W33A-r12-result.json), [evidence/W33A-h12-text.json](evidence/W33A-h12-text.json), [evidence/W33A-h12-scan.json](evidence/W33A-h12-scan.json) (release and main baseline, same sets, one run each) and [evidence/W29F-d12-dev.json](evidence/W29F-d12-dev.json) (development set, main, not re-run). The set 9 historical result above is a different build (candidate A, no OCR); rows are never pooled.

| Set / arm | Strict recall | Surfaced | Strict precision | Gold-row precision | Confident false clears | Unsure | Citations valid |
|---|---|---|---|---|---|---|---|
| **tuning set 1** release | 73/84 = 86.9% | 78/84 = 92.9% | 73/82 = 89.0% (68.9% before the resolver; tuned on) | 93.6% | 0 | 36 of 480 | 1003/1003 |
| tuning set 1 main baseline | 60/84 = 71.4% | 68/84 = 81.0% | 60/85 = 70.6% | 100% | 5 | 29 of 480 | 1047/1047 |
| **tuning set 2 text** release | 77/84 = 91.7% | 79/84 = 94.0% | 77/84 = 91.7% (62.1% before the resolver; tuned on) | n/a | 1 | 38 of 480 | 1038/1038 |
| tuning set 2 text main baseline | 59/84 = 70.2% | 68/84 = 81.0% | 59/106 = 55.7% | 100% | 6 | 28 of 480 | 1096/1096 |
| **tuning set 2 scanned** release (10 pairs) | 13/70 = 18.6% | 50/70 = 71.4% | 13/17 = 76.5% | 86.7% | 1 | 106 of 200 | 246/246 |
| tuning set 2 scanned main baseline | 11/70 = 15.7% | 49/70 = 70.0% | 11/16 = 68.8% | 100% | 1 | 106 of 200 | 244/244 |
| **development set** (hard dev set, main, not re-run) | 29/168 = 17.3% | 120/168 = 71.4% | 82.9% | not measured | not measured | not measured | 581/581 |

- Synthetic data, one run per arm, 84 deviations per text set: error bar about +/-10 points. On tuning set 1, addendum rows fell 9 to 7 and cross-reference 10 to 9 against the w31 run (the missed rows came back unsure; the main baseline scored the same 7 and 9): run-to-run variance on one run each. Cost per text set about $3.3 to $3.7.
- The 80/85 target is met on synthetic scans too after scan precision (fresh holdout scan 78.6/90.2, tuning set 2 scan 84.3/89.4 tuned on); on text (tuning set 1 89.0%, tuning set 2 91.7%, both tuned on; fresh holdout 91.0%, one run) after the precedence resolver folded duplicate flags (before: 68.9%, 62.1%, 56.3%). The precedence resolver depends on the spec stating which of the table or the paragraph governs (every synthetic spec does; a real spec without that clause is left untouched and nothing folds). Not met on scans.
- **Known weak spots:** general notes 5/10 on tuning set 1 (was 0/10) and photographed scans (18.6% strict).
- We claim no engineer-confirmed precision and no time saved.
- Human review time: not measured by us; published industry figures for professional reviewers (design-team reviewers, MEP engineers); vendor-written, not peer-reviewed (several vendors who sell AI review, not our measurement): BuildSync (2026-03-24) puts a complex equipment submittal (AHU, chiller, switchgear, RTU; 60+ characteristics) at 4-8+ hours and a simple one at 30 min-1.5 hours (https://buildsync.ai/resources/how-long-should-construction-submittals-take-to-review); the US DOE ASHRAE 90.1 submittal review manual V05 gives 1-2 hours (tier 1) up to 21+ hours (tier 5), but that is energy-code review, a loose fit; Buildcheck (2026-09-29) says specs allow 2-3 weeks for review and even a simple office renovation has 50-100 submittals. Unverified: Build-Review (2026-01-15) reports 30-40% first-pass rejection and 70+ page packages (site blocked our fetch). Not published: review hours for an RTU or switchgear alone, a human miss rate, novice versus expert time. A non-expert would be expected to take longer; this is our reasoning, not a published or measured figure. In our own practice run, one experienced reader spent about 10 minutes on a single spec line without reaching a verdict (n=1, not a benchmark).

## Run candidate A, and what is on by default

Candidate A as evaluated on set 9 is tag `speclock-frozen-v5` with two flags set (it has no OCR code):

```
git checkout speclock-frozen-v5
SPECLOCK_DEDUP=1 SPECLOCK_ALIGN_GUARD=1 make demo     # or put both in the MCP server "env" block
```

On `main` the code also has the OCR front-end and the no-usable-text rule, added after set 9 and not scored on it. Defaults on `main`:
- `SPECLOCK_DEDUP` and `SPECLOCK_ALIGN_GUARD` are **off** by default; set both to `1` to get candidate A's checks.
- `SPECLOCK_OCR` is **on** by default, but only runs when the `tesseract` binary is installed (`brew install tesseract`); `SPECLOCK_OCR=0` turns it off.
- The no-usable-text rule is always on: with OCR off or unavailable, a submittal page with no text layer turns that submittal's 'missing' and 'complies' rows into 'unsure' with a hand-off.
- The OCR-unread-number rule (W27A, after set 9, not scored on it) is always on: when OCR withholds a number it is unsure of (shown as `[?]`) in a requirement or submittal quote, that row can never be 'complies'; it becomes 'unsure' with the reason "OCR could not read a number". Text-layer pages are never affected.
- The OCR-missing rule (W27A, same status) is always on: when any submittal page was read by OCR, a 'missing' row becomes 'unsure' with a hand-off, because OCR can drop whole lines of a photographed or shadowed page. Text-layer submittals are never affected.
- So `main` with `SPECLOCK_DEDUP=1 SPECLOCK_ALIGN_GUARD=1` gives the model byte-identical input to candidate A on text-only PDFs (W25A parity check, `evidence/W25A-parity-dev.json`; model runs still vary) and different input and rules on scanned PDFs.

## Trust (read first)

Offline mode is **Assist only: retrieval and citation support; no compliance verdicts.** That status is printed before any upload and written into every export. With `SPECLOCK_OFFLINE=1` the open-weight model on the machine still extracts requirements and searches pages, but every offline compliance verdict and every offline bid finding comes back as unsure and goes to the engineer of record, and no bidder is recommended. The reason is accuracy: on evaluation set 2 the local model's deviation precision was 45.5% (10 of 22 flags right), too low to trust, so we hand the item to a person instead of giving an unvalidated answer. Details in "Offline mode" below.

**Review bands, not probabilities.** Every finding shows a review band, A (score >= 0.90), B (0.70-0.90), C (0.50-0.70) or D (< 0.50), frozen before scoring. The band orders the review queue; it is not a chance of being right. Dev reliability for v1 (sets 4-6 pooled, strict precision of deviates flags; `evidence/calibration-dev.md`):

| Band | Dev v1 true/flags | Strict precision (Wilson 95%) | Set 8 v1 (`evidence/T8g-summary.md`) |
|---|---|---|---|
| A | 39/50 | 78.0% (64.8-87.2%) | 55/55 |
| B | 35/58 | 60.3% (47.5-71.9%) | 55/55 |
| C | 7/16 | 43.8% (23.1-66.8%) | 6/6 |
| D | 0/0 | n/a | 0/0 |

On dev the bands sort (A above B above C). On set 8 every band was right, so set 8 cannot show sorting; it only shows no band fell below its dev interval.

## Quickstart (4 commands, no API key needed)

Needs `python3.11`, `make`, `git` and `curl` on the PATH. For scanned (image-only) PDFs also install `tesseract` (macOS: `brew install tesseract`; Debian/Ubuntu: `apt install tesseract-ocr`); without it, scanned pages are labelled NO TEXT and their rows go to a person as unsure.

```
git clone https://github.com/Tharun2075/speclock speclock && cd speclock
make venv      # Python 3.11 venv + package
make data      # downloads the public UFGS sections and datasheets (DATA.md)
make test      # 200 unit tests (1 skipped), no model calls (the clean-room log below is an earlier run)
```

A fifth command, `python3 deck/build_deck.py --heldout`, rebuilds the evaluation-sets table from the evidence files (checked on a fresh clone 2026-12-05: identical to the table below).

Clean-room timing, automated by `make T3` (fresh clone into an empty temp dir, these 4 commands only, `ANTHROPIC_API_KEY` unset, temp dir deleted after): clone 0.5 s, venv 10.1 s, data 9.3 s, tests 3.6 s, 23.6 s in total (84 passed). With a key, the same script then runs `make demo` and `make T5`: input to citation-verified output took 2.8 min (170 s), 60 model calls, 355,106 tokens, $1.74 (evidence/T3-timing.md). These are machine times only: the engineer's review of hand-offs and flags, and time lost to false flags, are not included.

Optional next steps:
- `make T4`: starts the MCP server over stdio, connects a real MCP client, lists the 3 tools and calls each one. No key needed (evidence/T4.txt).
- `make demo`: one full data-centre UPS package through all three tools. It needs `ANTHROPIC_API_KEY` and costs about $1.75-1.95 over 165-209 s (runs vary).

## Connect an MCP client

`make mcp-run` starts the server on stdio. For any MCP client config (Claude Desktop, Cursor, etc.):

```json
{ "mcpServers": { "speclock": { "command": "/path/to/speclock/.venv/bin/python",
  "args": ["-m", "speclock.mcp_server"], "env": { "PYTHONPATH": "/path/to/speclock/src",
  "ANTHROPIC_API_KEY": "sk-ant-..." } } } }
```

`extract_requirements` and `check_submittal` need `ANTHROPIC_API_KEY` in that `env` block (or in the environment the client starts the server from); without it they return a clean tool error. `level_bids` and listing the tools work without a key.

Every tool returns the same JSON envelope: `{result, confidence, sources, handoffs, usage}`. `confidence` is a review-order score, shown to people as band A to D; it is not a probability of being right (dev reliability per band: `evidence/calibration-dev.md`). Another agent (for example a procurement agent such as Amber) can consume it without parsing any prose. The JSON Schemas are in `schemas/`.

## The three tools, all run on one package

The example package is a data-centre UPS: UFGS 26 33 53, submittal s3353-1 and 3 bids (pkg-b-ups). The outputs below are trimmed from a recorded run (`evidence/demo-run.json`), shown as a replay, not live. Total: 209 s, 58 model calls, 377,482 tokens, $1.95.

**1. `extract_requirements(spec_pdf, section=None, max_requirements=None)`**: 472 requirements in 77.5 s. A second logged run on the same package (`evidence/W29C-three-tool-run.json`, 155 s, 60 calls, $1.76) gave 459 PART 2 requirements, so counts vary a little from run to run.
```json
{"id": "26 33 53-2.1-r4", "standard": "UL 1778",
 "source": {"page": 16, "quote": "Provide a UPS system that conforms to UL 1778 and consists of UPS module, battery system, battery protective device, [system"}}
```

**2. `check_submittal(spec_pdf, submittal_pdf, requirements=None)`**: 472 findings in 120.5 s; 7 went to a person.
```json
{"status": "deviates", "confidence": 0.9, "reason": "requires UL 1778, submittal states UL 924",
 "submittal_source": {"page": 1, "quote": "The UPS system conforms to UL 924 and consists of module, battery, and bypass."}}
{"handoff": {"to": "engineer of record", "decision": null}}
```

**3. `level_bids(bid_pdfs)`** (2-4 PDFs): 3 bids and 12 issues in 11.1 s. The vendor names are fictional.
```json
{"totals": [{"vendor": "Example Power Systems LLC (fictional)", "total": 245500, "lead_weeks": 22},
            {"vendor": "Placeholder Energy Co. (fictional)", "total": 247000, "lead_weeks": 23},
            {"vendor": "Sample UPS Corp. (fictional)", "stated": 240800, "corrected": 246800, "lead_weeks": 20}],
 "issue": {"kind": "exclusion", "quote": "Our price assumes start-up and commissioning by others."},
 "recommendation": {"vendor": "Example Power Systems LLC (fictional)", "state": "recommendation_for_human_approval",
                    "approval_required": true, "approver": "buyer's authorised signatory"}}
```

`AwardRecommendation.approval_required` is typed `Literal[True]`, and no "awarded" state exists anywhere. `make T12` checks both.

## Accuracy, every run (read from evidence files; rebuild with `python3 deck/build_deck.py --markdown`)

Sets 1-6 are development data: we looked at each of them, and sets 4-6 were used to tune Wave 17 and to pick candidate A. Set 9 (candidate A, no OCR) is the set 9 historical result above. Sets 7 and 8 are burned selection and confirmation sets (v1); set 8 is easier. In this table "Wrong but confident" is the all-status count (any confident wrong answer), so set 9 shows 185 here; the 28 in the lead counts confident `complies` on non-complying rows only. "Citations valid" here includes extraction citations (set 9: 1377/1377; compliance citations alone 1152/1152).

| Run | Set size | Extraction recall | Compliance accuracy | Deviations caught (gold) | Deviations surfaced (flagged or unsure) | Deviation precision (true/flagged) | Bid traps caught | Wrong but confident | Unsure | Citations valid | Extraction precision | Not returned | Cost | Time |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Seeded set (in-sample) | 1144 req / 6 subm (63 rows) / 9 traps | 92.2% | 93.3% | 95.7% (23) | not measured | 73.3% (22/30) | 9/9 | 0 | 3 | 3528/3647 | 79.5% | 0 | $5.54 | 558 s |
| Evaluation set 1, earlier run | 36 req / 1 subm (7 rows) / 6 traps | 100.0% | 100.0% | 100.0% (3) | not measured | 50.0% (3/6) | 3/6 | 0 | 0 | 973/977 | 7.5% | 0 | $1.35 | 151 s |
| Evaluation set 1, rerun (Wave 7A) | 36 req / 1 subm (7 rows) / 6 traps | 100.0% | 100.0% | 100.0% (3) | not measured | 60.0% (3/5) | 6/6 | 0 | 0 | 965/980 | 26.3% | 0 | $1.35 | 150 s |
| Evaluation set 2, earlier run | 117 req / 4 subm (38 rows) / 8 traps | 96.6% | 84.4% | 90.0% (10) | not measured | 69.2% (9/13) | 8/8 | 1 | 4 | 334/366 | 87.9% | 1 | $0.36 | 78 s |
| Evaluation set 2, rerun (Wave 7A, flag-check off) | 117 req / 4 subm (38 rows) / 8 traps | 94.9% | 87.2% | 100.0% (10) | not measured | 76.9% (10/13) | 8/8 | 0 | 4 | 328/360 | 89.3% | 1 | $0.49 | 129 s |
| Evaluation set 2, Wave 11 regression (flag-check on, looked at before) | 117 req / 4 subm (38 rows) / 8 traps | 94.9% | 84.7% | 90.0% (10) | 10/10 | 90.0% (9/10) | 8/8 | 0 | 5 | 321/353 | 89.3% | 1 | $0.45 | 95 s |
| Evaluation set 3, Wave 11 (sealed, run once, only 7 gold deviations) | 16 req / 2 subm (20 rows) / 0 traps | 100.0% | 90.9% | 85.7% (7) | 6/7 | 85.7% (6/7) | n/a (no bids) | 0 | 1 | 417/417 | 33.3% | 0 | $0.69 | 92 s |
| Evaluation set 4 (sealed, run once, then burned) | 75 req / 8 subm (96 rows) / 0 traps | 97.1% | 74.0% | 60.0% (40) | 38/40 | 48.0% (24/50) | n/a (no bids) | 1 | 19 | 6599/6599 | 22.7% | 4 | $11.58 | 975 s |
| Evaluation set 5 (sealed, run once, complete gold; now dev data) | 132 req / 8 subm (198 rows) / 0 traps | 98.6% | 82.5% | 68.1% (47) | 44/47 | 91.4% (32/35) | n/a (no bids) | 2 | 23 | 693/693 | 94.9% | 6 | $1.68 | 280 s |
| Evaluation set 6 (sealed, run once, frozen, clause-level gold; now dev data) | 251 req / 10 subm (255 rows) / 0 traps | 94.3% | 49.8% | 40.0% (70) | 46/70 | 73.7% (28/38) | n/a (no bids) | 13 | 35 | 858/858 | 93.7% | 69 | $2.27 | 382 s |
| Set 7 selection set, v1 (sealed, run once; burned) | 160 req / 10 subm (320 rows) / 0 traps | 89.8% | 36.5% | 47.1% (70) | 42/70 | 63.5% (33/52) | n/a (no bids) | 27 | 32 | 589/589 | 100.0% | 116 | $1.81 | 345 s |
| Set 8 confirmation set, v1 (sealed, run once; easier; burned) | 160 req / 24 subm (408 rows) / 0 traps | 100.0% | 84.6% | 69.0% (168) | 166/168 | 100.0% (116/116) | n/a (no bids) | 2 | 61 | 1169/1169 | 100.0% | 0 | $3.56 | 670 s |
| Set 9, historical sealed result: candidate A, no OCR (sealed, run once; 31% scanned submittal pages) | 200 req / 30 subm (600 rows) / 0 traps | 100.0% | 55.2% | 41.7% (180) | 117/180 | 89.3% (75/84) | n/a (no bids) | 185 | 78 | 1377/1377 | 90.2% | 4 | $3.09 | 636 s |
| Offline mode, seeded pages 15-22 only | 90 req / 1 subm (8 rows) / 2 traps | 96.7% | 75.0% | 66.7% (3) | not measured | 50.0% (2/4) | 2/2 | 0 | 0 | 220/237 | 82.9% | 2 | $0.00 | 588 s |
| Offline mode, full seeded set (in-sample) | 1144 req / 6 subm (63 rows) / 9 traps | 87.5% | 75.9% | 73.9% (23) | not measured | 24.3% (17/70) | 9/9 | 6 | 5 | 4573/4665 | 72.0% | 2 | $0.00 | 11615 s |
| Offline mode, evaluation set 2 | 117 req / 4 subm (38 rows) / 8 traps | 94.0% | 78.9% | 100.0% (10) | not measured | 45.5% (10/22) | 6/8 | 3 | 4 | 331/358 | 75.0% | 1 | $0.00 | 553 s |

Source files: evidence/T6-cloud.json, evidence/T7-prev-cloud.json, evidence/T7-cloud.json, evidence/T7b-prev-cloud.json, evidence/T7b-cloud.json, evidence/T7b-w11-cloud.json, evidence/T7c-cloud.json, evidence/T7d-cloud.json, evidence/T7e-cloud.json, evidence/T7f-cloud.json, evidence/T7g-baseline.json, evidence/T8g-compliance-cloud.json, evidence/T9g-compliance-cloud.json, evidence/T6-offline-reduced.json, evidence/T6-offline.json, evidence/T7b-offline.json.

Sources: `evidence/T6-cloud.json` (seeded), `evidence/T6-compliance-cloud.json` (seeded, Wave 8), `evidence/T7-prev-cloud.json` and `evidence/T7-cloud.json` (evaluation set 1, earlier run and rerun), `evidence/T7b-prev-cloud.json` and `evidence/T7b-cloud.json` (evaluation set 2, earlier run and Wave 7A rerun), `evidence/T7b-w11-cloud.json` (evaluation set 2, Wave 11 regression run), `evidence/T7c-cloud.json` (held-out 3, Wave 11, sealed, run once), `evidence/T6-offline-reduced.json` (offline, pages 15-22), `evidence/T6-offline.json` (offline, full seeded set), `evidence/T7b-offline.json` (offline, evaluation set 2), `evidence/T7d-cloud.json` and `evidence/T7d-protocol-diagnostic.json` (evaluation set 4), `evidence/T7e-cloud.json` and `evidence/T7e-protocol.json` (evaluation set 5).
"Deviation precision" counts every finding flagged deviates: true = the flag sits on a gold deviates row; a flag on a requirement with no gold row counts as wrong. Seeded and earlier-run figures come from the same per-item counts already stored in those files (no rerun). "Deviations caught" is strict recall: the gold deviation was flagged deviates. "Deviations surfaced" also counts a gold deviation the tool handed to the engineer as unsure (the engineer still sees it); it was first measured in Wave 11.

**Development results, kept apart from the set 9 historical result.** Sets 5 and 6 were each sealed and run once, then used as development data in Wave 17. Set 5 (complete gold): strict recall 68.1% (32 of 47; Wilson 95% 53.8% to 79.6%), strict precision 91.4% (32 of 35). Set 6 (clause-level gold): strict recall 40.0% (28 of 70; Wilson 95% 29.3% to 51.7%), strict precision 73.7% (28 of 38). v1 pooled over dev sets 4-6: about 51% recall (80/157), strict precision 65.3% (81/124) beside gold-row precision 89.9% (80/89); gold-row precision leaves out duplicate and off-gold flags (evidence/dev-fp-audit.md). Of the 43 dev false flags, 18 are redundant copies of an already-caught deviation, 10 bracketed options, 15 wrong requirement, 0 look-alike, 0 unsupported citation. Rescue (experimental) on dev sets 4-6: 65.6% recall (103/157), gold-row precision 90.4% (strict not measured). These are never pooled with sets 7-9 and are not the set 9 historical result.

**Set 7 terms.** False flags (19 on set 7) are `deviates` flags on gold rows that are not deviations; strict precision = true flags / all flags. Wrong-but-confident (27) counts any aligned answer of complies or deviates at confidence >= 0.7 that is wrong, so it also counts confident misses; the two counts overlap and do not add.

**Set 6, all figures** (`evidence/T7f-cloud.json`): surfaced recall 65.7% (46 of 70; safety metric, see below), wrong but confident 13, unsure 35, not returned 69 of 255 rows, citations 858 of 858, extraction recall 94.3% and precision 93.7%, compliance 49.8% as the scorer prints it over 255 rows (rows right 131 of 255 = 51.4%), $2.27, 382 s.

**Why set 6 was lower than set 5: a granularity mismatch, so 68% to 40% is not like-for-like** (`evidence/W15A-set6-diagnosis.md`, read after the run, no rerun). Set 6 gold is written clause by clause: 251 gold requirements, often single clauses of one sentence or one bracketed UFGS option. The pipeline extracted 180 requirements, one per sentence. The scorer matches one prediction to one gold row, so when one extracted requirement covers several gold clauses, only one clause gets the answer; 133 of the 255 gold rows share their best prediction with another gold row. Of the 69 not-returned rows, 60 are these merged rows (45 complies, 14 deviates, 1 missing). 7 rows were never extracted at all (4 complies, 2 deviates, 1 missing); those are real extraction misses, counted as misses, not recovered. 1 more row had quotes that did not match; 0 were dropped by the citation check and 0 by API errors. Set 5 gold was written at our granularity, so its 68.1% and set 6's 40.0% measure different things.

**Diagnostic only, not counted.** Post-hoc many-to-one rescoring, not a strict or independent unseen-set result, gave recall 36/70 = 51%. It lets one prediction answer every gold clause it covers. We worked it out after seeing set 6, so it does not count toward the 80% anchor and is not a headline (`evidence/W15A-set6-diagnosis.md`).

**How the set 6 counts fit together.** The 251 gold requirements pair with the 2 submittals of their spec section; a pair is scored only where its gold status is not not_applicable, which leaves 255 rows. "Not returned 69 of 255" counts rows, not requirements (the diagnosis repro gets 68; the difference is tie order in matching). Wrong but confident is 13 as the scorer prints it (wrong answer at confidence 0.7 or more). The diagnosis sorts its own repro's 14 such rows into alignment artefact 7, bracket-option 4 and real model error 3 (two unit errors, one footnote); the repro and the scorer differ by one row at the 0.7 threshold, so the categories overlap the scorer's 13 and do not add to it. "Citations 858 of 858" means each quote the run returned was found on the page it cites (`scripts/verify_citations.py`, fail closed). It does not check that the quote supports the verdict, or that the verdict is right.

**Limits and future work.** The diagnosis names three fixes: clause-atomic extraction, a rule for bracketed UFGS options, and a unit and number recheck before "complies". Wave 17 then built them behind flags on dev data (sets 4-6); all stay off by default, and the one candidate (rescue) failed the set 7 precision bar. Also: the Wave 14A second-pass resolver failed its dev gate and stays off; a 10-row gold spot-check on set 6 found 0 of 10 clearly wrong and 1 debatable, judged from quotes and reasons, not re-read from the PDF, so it is limited assurance; all submittals are synthetic; no manual baseline is claimed (the earlier eight-hour guess is withdrawn).

**What a buyer gets: reviewer triage and an audit trail, with human sign-off.** SpecLock does not decide compliance on its own. It sorts rows into flagged, handed off as unsure, and passed, each with a page and an exact quote the reviewer can open. Every bid recommendation carries `approval_required: true` (typed `Literal[True]`); the buyer's authorised signatory signs. We claim no time saving beyond the measured machine times in `evidence/T3-timing.json` and `evidence/T11-cost-table.md`; the engineer's review time is not measured.

**Surfaced recall is a safety metric, not the headline.** "Surfaced" counts a gold deviation that was either flagged deviates or handed to the engineer as unsure (set 9, candidate A: 117 of 180 = 65.0% overall, 117 of 123 = 95.1% on text pages, 0 of 57 on scanned pages; burned set 7, v1: 42 of 70 = 60.0%; dev set 5: 44 of 47 = 93.6%; dev set 6: 46 of 70 = 65.7%). It says how few deviations slip past without a person looking; it does not say the tool found them on its own.

**Fail-closed citations by design.** When the model cannot tie a finding to an exact quote, or the flag-check cannot confirm a contradiction, the row becomes unsure with a hand-off to the engineer. That is why strict recall sits well below surfaced recall, and why precision stays high. This did **not** cover unreadable pages on set 9: candidate A had no OCR, read scanned pages as empty and answered 'missing' on 148 of their 166 rows. The no-usable-text rule on `main` now routes such rows to a person, but it was added after set 9 and is not scored on it.

**Run-to-run noise is about 8 points.** Reruns with no code, prompt or data change moved evaluation set 2 strict recall from 90% to 100% and precision from 69.2% to 76.9%, and evaluation set 1 precision from 50% to 60% (Wave 7A, below). Read any single-run figure with that spread and with the Wilson intervals in the table.

### Evaluation sets, side by side (only sets 3, 8 and 9 were sealed and run once before any look; the others were looked at or used in development) (rebuild with `python3 deck/build_deck.py --heldout`)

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
| 9 | historical sealed result: sealed, run once, candidate A (v1 + dedup + align guard), no OCR; 31% of submittal pages scanned, 0 found there; not field validation | 41.7% (75/180; 34.7%-49.0%) | 89.3% (75/84) | gold-row 97.4% (75/77); 0 no-gold flags, 7 duplicates | 65.0% (117/180) | 55.2% / 331/600 = 55.2% | 185 | 78 / 4 | 1377/1377 | evidence/T9g-compliance-cloud.json, evidence/T9g-protocol-A.json |

Set 1 was looked at after its run (burned). Set 2 was looked at before Wave 11, so its rows are regression checks only. Set 3 is sealed and was run once, but has only 7 gold deviations, so one flag moves each figure by 12 to 14 points. Set 4 was sealed and run once, then burned when its dropped-quote defect was found by reading its output (below); its 48.0% precision as scored counts 25 flags on requirements with no gold row as wrong, and its gold-row precision is 96.0% (24 of 25). Sets 5 and 6 were sealed and run once, then became development data in Wave 17. Set 7 is a burned selection set (run once, v1). Set 8 was sealed and run once under the committed `evidence/PROTOCOL-AMENDMENT-2.md`; it is easier (one requirement per paragraph, no duplicates), so its 100% precision is not a headline. Set 9 is the set 9 historical result: candidate A run once under `evidence/PROTOCOL-AMENDMENT-4.md`; 40 of its 130 submittal pages are scanned images, where candidate A (no OCR) found 0 of 57 deviations.

**Wave 8 (precision fix, partial).** Two changes, tuned on the seeded set only: a checker rule that counts one submittal line as one deviation (when several flags rest on the same submittal quote, the requirement that best matches it keeps the flag; the others go to the engineer as unsure), and a prompt rule to compare the same item only. A replay on the saved earlier seeded answers predicted 91.7% precision; the live seeded run gave 75.9% (22 of 29), up from 73.3%, with deviation recall unchanged at 95.7%. The new run made different false flags, which the rule does not catch (different submittal lines, a temperature limit misread, a material standard). **Still below the 85% target.** Evaluation set 3 (UFGS 26 29 23 drives, 2 synthetic submittals, 7 planted deviations, 10 clean rows) is built and sealed but **not yet run**: the seeded run used $5.88 of the $6 wave budget. Wave 8 has no held-out result.

**Run-to-run difference (Wave 7A).** Both evaluation sets were rerun once to add the precision column, with no prompt, model, checker or data change (`evidence/tuning-log.md`, Wave 7A). The model output still varied between runs: evaluation set 1 bid traps caught went from 3/6 to 6/6, extraction precision from 7.5% to 26.3%, deviation precision from 50.0% to 60.0%; evaluation set 2 compliance accuracy went from 84.4% to 87.2%, deviation recall from 90.0% to 100.0%, deviation precision from 69.2% to 76.9%, wrong-but-confident from 1 to 0. One run per set is not enough to call these gains; treat the spread between the two rows as the run-to-run noise on these small sets.

**Evaluation set 4 had the dropped-quote defect and is no longer blind (Wave 13A).** Its run lost 53 requirement answers at the fail-closed citation check: on long spec pages the model copied the "p58:" line labels into multi-line quotes, so true quotes no longer matched the page and were dropped. That run is not a valid accuracy result, and because the defect was found by looking at its output, set 4 is no longer blind and is not used as a sealed claim. The fix (a prompt line telling the model to copy the words without the line labels, and a quote normalizer that strips only those labels and line-wrap breaks and still drops any quote whose words differ from the page) was built and tested on the seeded dev set and unit fixtures only (`evidence/tuning-log.md`, Wave 13A).

Per-status compliance on evaluation set 2 (Wave 7A rerun, pooled rows): complies 19/19, deviates 10/10, missing 4/5, gold "unsure" 0/4 (an unsure answer is a hand-off and never counted as right).

"Wrong but confident" means a wrong answer given with confidence at or above the threshold. "Unsure" means the item was handed to a person, and it is counted separately. The deviations are seeded deviations with gold labels. The bid traps are hidden exclusions, arithmetic errors, missing line items, lead-time breaches and ratings below the requirement (DATA.md). Seven separate red-team fixtures, prompt injection among them, run in `make T8`.
The first offline row covers only the seeded window of pages 15-22 (one submittal). The full seeded offline run (in-sample, 11615 s, $0) and the evaluation set 2 offline run sit below the cloud rows on compliance (75.9% and 78.9%) and deviation precision (24.3% and 45.5%), so offline mode sits beside the cloud model rather than replacing it.

**Wave 10 (flag-check step, target missed).** A second Sonnet call reread each deviates flag with only the requirement and the two quotes, and kept the flag only on the label `contradict`. On the 29 saved seeded flags (dev set, before: 22 true, 7 false, 75.9% precision, 95.7% recall) it kept 16 true and 1 false (94.1% precision, 69.6% recall); a second identical run kept 17 true and 1 false (94.4%, 73.9%). The dev target was at least 21 true and at most 2 false, so it failed. Caveats: this Sonnet model rejects a temperature setting, so no temperature was sent and runs vary; the label is read from the reply's last line because the model writes reasons first. The plan's next change (exact unit matching) was not built: none of the 7 false seeded flags is a unit mismatch. Target not met on dev/regression; set 3 not run; no unseen-document estimate. Wave 10 shipped the step switched off; Wave 11 below turns it on.

**Wave 11 (flag-check on, recovery design).** The flag-check now runs by default (`SPECLOCK_VERIFY=0` turns it off). It uses two questions on Sonnet. Question A asks whether the submittal quote contradicts the requirement (`CONTRADICT`, `NO_CONTRADICT` or `CANNOT_TELL`). On `CANNOT_TELL`, question B asks with more context (`CONFLICT`, `COMPLIANT` or `UNRESOLVED`); `UNRESOLVED` keeps the flag only if a plain numeric check finds a number outside the limit. A reply that cannot be read is retried 3 times and then becomes unsure. A dropped flag is never deleted: it goes to the engineer as an unsure hand-off. Dev set: the 29 saved seeded flags (in-sample, looked at before; before the check: 22 true, 7 false). Gate: every run at least 21 true and at most 2 false. All 12 runs are reported, none picked (`evidence/W11-verify-dev-runs.json`): question A only on Sonnet, 3 runs: 17/1, 15/1, 15/1 true/false (strict recall 65.2% to 73.9%), gate failed. A then B on Sonnet, 3 runs: 21/2 each time (91.3% precision, 91.3% strict recall, 95.7% surfaced), gate passed. Opus 5.5 was also tried as the checker: A only 14/2, 16/2, 15/2; A then B 19/3, 21/3, 19/3, gate failed every run, at about 2.6 times the cost. Frozen: A then B on Sonnet. Flag-check cost on the dev set: about $0.43 per run of 29 flags. Then, with nothing changed, evaluation set 2 ran once as regression and evaluation set 3 ran once sealed (table above). Set 2 against its Wave 7A run: false flags 3 to 1, true flags 10 to 9 (one moved to unsure). Our stop rule said "stop if true flags fall"; they fell by one, and we report it as measured rather than retune on that set. Full runs with the check on: set 2 $0.45 and 95 s, set 3 $0.69 and 92 s (all model calls counted).

## Models, cost per run and time per run (`evidence/T11-cost-table.md`)

| Mode | Model | Licence | Run | Cost per run | Time per run |
|---|---|---|---|---|---|
| Cloud (main) | Claude Sonnet 5.5 | commercial API | one package: extract + check + level | $1.95 | 209 s |
| Cloud (main) | Claude Sonnet 5.5 | commercial API | walkthrough: 1 section + 10 checks | $0.08 | 36 s |
| Cloud (main) | Claude Sonnet 5.5 | commercial API | seeded benchmark | $5.54 | 558 s |
| Cloud, rescue (experimental, disabled) | Claude Opus 5.5 (`claude-opus-5-5`, effort high, 2 samples) | commercial API | set 7 rescue derivation | $1.12 | - |
| Offline | Qwen3-30B-A3B 4-bit MLX (in-process, ~16 GB) | Apache-2.0 | seeded pages 15-22 | $0.00 | 588 s |

Value, measured and not estimated. We withdrew our earlier eight-hour manual baseline: nobody independent and qualified ever timed a manual run, so it was a guess and we make no engineer-time-savings claim. What we measured on the demo package (UFGS 26 33 53, submittal s3353-1, 3 bids; timed clean-room run, `make T3`): 78 pages read (66 spec, 3 submittal, 9 bid), 452 findings, 3 flagged deviations, 4 abstentions handed to the engineer, 15 bid issues, so 22 reviewer actions. End-to-end SpecLock machine runtime was 170 s (2.8 min), 60 model calls, $1.74 (an earlier run took 209 s for $1.95). Review time is not measured: as a stated assumption we count 3 minutes per reviewer action for triage and hand-off (22 x 3 = 66 min), so about 69 minutes end to end on this package, assumed. The 3 flags here are seeded true deviations, so no false-flag time is in that figure; on set 7, 19 of 52 flags were false and each one costs a reviewer's time. To compare with your own process, run `python3 scripts/value_calc.py --pages <pages> --manual-min-per-page <your minutes> --rate <your hourly rate> --reviewer-actions <n>`: you enter manual minutes per page and your labour rate, review time is always counted on the SpecLock side, and it prints plain numbers (`tests/test_value_calc.py`). It has no built-in manual figure.
Every tuning round and its measured cost is in `evidence/tuning-log.md`. `SPECLOCK_USD_CAP` sets a hard spend cap per run.

## Offline mode

`SPECLOCK_OFFLINE=1` routes every model call to the open-weight model loaded in-process with MLX. `make T10` runs the package inside a sandbox with the network denied and watched. The latest result is "PASS: run rc=0, completed=True, non-loopback sockets=0 (polls=94), sandbox blocks internet=True" (`evidence/T10.txt`). No data leaves the machine, which suits air-gapped sites and CERT-In-minded operators.

**Offline = Assist only: retrieval and citation support; no compliance verdicts.** Offline compliance is not equivalent to online. On evaluation set 2 the local model's deviation precision was 45.5% (10 of 22 flags right, `evidence/T7b-offline.json`) with 3 wrong-but-confident answers and 78.9% compliance accuracy, against 9 of 10 flags right, 0 wrong-but-confident and 84.7% for the Wave 11 cloud run on the same set. So from Wave 12 every offline compliance verdict and every offline bid finding abstains: it comes back as unsure with a hand-off to the engineer of record and the reason "offline mode: ... not validated", and no bidder is recommended. The citations and the local model's raw answer stay in the reason, so the engineer can still search and read them. Requirement extraction and page search stay on. `SPECLOCK_OFFLINE_VERDICTS=1` shows the raw local verdicts, at your own risk. The offline rows in the accuracy table were measured before this gate and are kept as they were. Tests: `tests/test_offline_containment.py`.

## Honesty notes

- On sealed synthetic set 9, run once (30 submittals, 600 gold rows, 180 deviations; harder than our earlier sets, with 31% of submittal pages scanned images), candidate A (v1 + dedup + align guard, no OCR) found 75/180 deviations: strict recall 41.7% (Wilson 95% 34.7-49.0%), strict precision 89.3% (75/84, Wilson 80.9-94.3%), with 1152/1152 citations valid and 28 wrong-but-confident passes. On text pages it found 61.0% of deviations at 90.4% precision and surfaced 95.1% to a reviewer; on scanned pages it found 0, because candidate A had no OCR and wrongly answered 'missing'. This did not meet our recall >= 80% / precision >= 85% target and is not field validation.
- After the set 9 run we added an OCR front-end and a rule that a page with no usable text turns 'missing' and 'complies' into 'unsure' (both merged on main). They were checked only on our dev text PDFs (output byte-identical) and on our own synthetic scans, and were NOT re-scored on set 9, so the set 9 numbers describe candidate A without OCR.
- Candidate B (context builder, unit comparator, one adjudication pass over unsure rows) was built and failed its pre-committed dev gate (recall 59.9% vs 70% needed, precision 65.3% vs 85% needed), so candidate A shipped. Sets 7 and 8 are burned selection and confirmation evidence: set 7 (v1: recall 47.1%, precision 63.5%) and set 8, an easier set (v1: recall 69.0%, precision 100%), whose 100% precision is not a headline.
- The precision bundle (`SPECLOCK_DEDUP` + `SPECLOCK_ALIGN_GUARD`) is part of candidate A but still off by default in code; set both to 1 (see "Run candidate A"). `SPECLOCK_OPTION_GUARD` was dropped (lost 3 true deviations on dev). Rescue stays off. The many-to-one rescoring of set 6 (51%) is diagnostic only and is not counted.
- Models: entry model `claude-sonnet-5-5` (extraction, compliance, flag-check); the experimental rescue step defaults to `claude-opus-5-5` and is disabled in the historical set 9 configuration.
- Wave 14A tried a second-pass resolver (one more call on the strongest model for every unsure row). It failed its dev gate on all 3 runs (it added 3 to 4 false flags per run for 1 to 2 rows made right), so it stays off by default (`evidence/tuning-log.md`, Wave 14A; `evidence/W14A-resolve-dev-runs.json`). The unsure rows it was meant to cut remain a hand-off to the engineer.
- All submittals in the seeded and evaluation sets are synthetic, written against real public specs (DATA.md); no real project submittal was used. The eight-hour manual baseline we once guessed is withdrawn; review time per action (3 min) is a stated assumption, not a measurement.
- Evaluation set 1 was looked at after its run. It is labelled "disclosed, not tuned on": no prompt or checker change was made because of it.
- Run 1 of evaluation set 2 (T7b) was a scorer bug, not a model failure. The scorer ran only the first submittal pair but scored it against all 38 gold rows. That run is kept as `evidence/T7b-run1-scorer-fault.json` and described in `evidence/tuning-log.md`. Run 2 is the result reported above; nothing in the prompt, model or checker changed between the two runs.
- Scorer change `ae8b1e2` ("requirement similarity counts on any quote") carried most of the seeded compliance gain. See `evidence/T7-audit.md`.
- The seeded bids for the bid-package and transformer cases are synthetic data and in-sample.
- Evaluation set 1 extraction precision (7.5% earlier run, 26.3% rerun) is low because its gold lists are sparse: a correct requirement with no gold row counts against precision.

## Data sources

The documents are public sources: public-domain UFGS spec sections and public manufacturer datasheets, downloaded by `make data` and never committed. Every submittal and bid is synthetic data, marked SYNTHETIC SAMPLE on every page. Full list and licences: [DATA.md](DATA.md). No personal data is processed, so the DPDP Act (Digital Personal Data Protection) is not triggered. There was no human contact, so no informed consent records were needed.

## Built here

The PDF reader was written fresh for this entry on open-source libraries (pdfplumber, pypdfium2; tesseract OCR added after set 9, `src/speclock/parsers/ocr.py`), in `src/speclock/parsers/`. No code from earlier projects was reused. The guardrails and test commands are in [SAFETY.md](SAFETY.md).

## What this agent will not do

- It gives no final engineering approval. Every result is a draft for a licensed engineer; bid leveling only recommends and always waits for a person.
- It does not guarantee that every deviation is found. On sealed set 9 it caught 41.7% (75/180) and found 0 on scanned pages (`evidence/T9g-summary.md`). Treat a clean result as "nothing flagged", not "nothing wrong".
- It never clears a row when decision-critical evidence is unreadable. Such a row becomes `unsure` and goes to a person, or the answer is withheld.
- It never invents vendors, products, model numbers or citations. A citation that is not an exact quote on its page is dropped (fail closed).
- "Unsure" is a review state, not a detection. It is not counted as a caught deviation in any recall figure.
- In cloud mode the document content is sent to the model provider. Use offline mode (Assist only) for documents that must not leave the machine.
- It makes no hours-saved claim. We measured run time and cost, not engineer time.
- Per-slice and per-trap tables show overlapping slices of the same rows; do not sum them.

## Boundaries

- Each finding carries a review score (band A to D, orders the review queue, not a probability). Below the threshold, the agent escalates to a person (the engineer of record) instead of answering.
- SpecLock never stands in for the licensed engineer's sign-off under NBC 2016 (National Building Code of India) or the project's code of record.
- Bid leveling only reads the bids given to it. It never passes one vendor's prices to another, which keeps clear of bid rigging under the Competition Act.
- Human approval is required for any purchase decision.
- Scanned pages (code on `main`, added after set 9, NOT scored on set 9 or on real scans; on set 9 candidate A had no OCR and scanned pages did not fail closed). A scanned page with no text layer is OCR'd (tesseract, when installed; `SPECLOCK_OCR=0` turns it off) and labelled "OCR". If OCR confidence is below 70, or OCR is off, the page counts as unreadable: every missing or complies row that could depend on it becomes unsure with "low-quality scan, send a better copy" (or "no text layer") and goes to a person. A number that OCR read with low confidence is shown as [?] and cannot be quoted. OCR can still misread a value with high confidence, so check cited values on OCR pages against the page image.

## Credit

Built as a hackathon entry participating in the Kaya AI Grand Challenge Edition 2 (Track 03). The host has not reviewed this entry. The challenge host's name, colours and logo are not used for branding.

Licence: MIT.
