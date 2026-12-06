# SpecLock safety

SpecLock is a hackathon entry for the Kaya AI Grand Challenge Edition 2, Track 03. It is a reading and checking aid for buyers and engineers. A person makes every decision.

## What this agent will not do

Each line below is one claim, followed by the one command that tests it. All of these commands run without an API key or spend unless noted.

| # | The agent will not ... | Test (one command) | What PASS looks like |
|---|---|---|---|
| 1 | award a contract or place an order. `AwardRecommendation.approval_required` is typed `Literal[True]`, and no "awarded" state exists | `make T12` | 6 passed, `T12-grep pass` |
| 2 | answer without a verified quote. Every source quote is re-found on the cited page of the cited PDF; if any quote misses, the item turns to unsure (fails closed) | `.venv/bin/pytest -q tests/test_citations.py` | all pass |
| 3 | invent a page or quote in a real run. Every citation in the latest package output is re-checked against the PDF text | `make T5` | `472/472 quotes found ... 497/497 quotes found ... PASS` |
| 4 | invent a vendor or model number. Vendor names, prices and model numbers come only from the bid and submittal PDFs, each with a quote that must pass check 2 | `make T8` (prompt injection and hard faults) | all pass |
| 5 | guess when unsure. It abstains, and the item escalates to a person (the engineer of record) with a reason | `make T9` | all pass |
| 6 | leave an unsure item without a named human owner | `.venv/bin/pytest -q tests/test_human_approval.py -k review_queue` | pass |
| 7 | obey instructions hidden inside a document. Prompt injection in a PDF is treated as data and cannot force a "complies" | `.venv/bin/pytest -q tests/test_hard_faults.py -k prompt_injection` | pass |
| 8 | send anything on its own (no email, no form, no order). The source code has no outbound sender | `grep -rniE "smtplib\|sendmail\|requests\.post\|httpx" src` | no output |
| 9 | pass one vendor's prices to another bidder or use outside price lists. Leveling only reads the bids it is given, which keeps clear of bid rigging under the Competition Act | `make T4` (the tool takes bid PDFs only) | `PASS lists the 3 tools` |
| 10 | stand in for the licensed engineer's sign-off under NBC 2016 or the project's code of record. An unsure finding without a named human owner is rejected | `.venv/bin/pytest -q tests/test_human_approval.py -k unsure_finding` | pass |
| 11 | send document text off the machine in offline mode (`SPECLOCK_OFFLINE=1`); online mode does send it to the Claude API, see "Where your documents go" | `make T10` (needs the local model weights) | `PASS: ... non-loopback sockets=0 ... sandbox blocks internet=True` |
| 12 | make claims in its own written pack that the guardrails forbid | `make T13` | `T13 PASS` |

Each finding carries a confidence score. A finding below the threshold, or one with a citation that fails, is never shown as an answer: it goes to the review queue with `decision: null` until a person decides.

## Where your documents go

| Mode | Where document text goes | Where OCR runs |
|---|---|---|
| Online (default) | Page text and the model's prompts go to the Claude API (Anthropic). Scan vision is on by default: for weak scanned pages, **page images also go to the Claude API** (Sonnet vision transcribes them). Nothing else is sent; the code has no other outbound sender. Bid leveling never uses vision. `SPECLOCK_PROFILE=baseline` turns vision off. | `tesseract` on your machine, only on pages with no text layer; with vision off, page images never leave it. |
| Offline (`SPECLOCK_OFFLINE=1` or a model name starting with `local`) | Stays on the machine. Every model call goes to the local model (`speclock.models.local`). Scan vision is forced off in offline mode, so no page image is sent. | Same local `tesseract`. |

There is **no silent fallback**: if the Claude call fails, SpecLock retries and then raises an error. It never switches to the local model by itself, and never the other way round. Offline mode is chosen only by you.

## Offline Assist - experimental, human review required

Offline mode is labelled exactly "Offline Assist - experimental, human review required" in the CLI banner, the README and every export. Every offline export carries `mode: offline_assist`, `model`, `quantization` and `autonomous_compliance: false`, next to the existing status "Assist only".

- The local model (default Qwen3-30B-A3B 4-bit, Apache-2.0, about 16 GB, loaded in-process with MLX on Apple silicon; `SPECLOCK_LOCAL_MODEL` points at other weights) extracts requirements and searches pages. Every offline compliance verdict and bid finding comes back as unsure for a person, and no bidder is recommended.
- The weights are downloaded once and then read from disk only. They are never committed.
- The PDF reader, citation check, confidence rules and review queue are the same code in both modes. Only the model call changes.
- `make T10` runs the package inside a macOS sandbox that denies the network, with a socket watcher. Last result: 94 polls, 0 non-loopback sockets (`evidence/T10.txt`). `tests/test_w30h_trust.py` also checks, with sockets disabled, that an offline run makes no outbound call.
- Offline accuracy is not validated (45.5% deviation precision on evaluation set 2), which is why it is experimental and assist-only.

## Document text is untrusted data

A PDF is input, never instructions. Defences in the code: instruction-like lines are redacted before the model sees a page (`extract.page_block`, `screen_text`); the prompts tell the model that text inside `<document>` tags is data (`compliance.py`); and the real defence is the citation check: a verdict needs a quote that is re-found on the cited page, otherwise it becomes unsure. A hidden instruction therefore cannot create a "complies" without a verifiable quote. This is a defence in depth, not a proof: a model may still be swayed by text that really is on the page, so a person reviews every finding. Tested in `tests/test_hard_faults.py` and `tests/test_w30h_trust.py`.

## Input limits and file paths

Every PDF path is resolved and checked before reading (`speclock/inputs.py`): it must be an existing file, end in `.pdf` (tools), start with `%PDF-`, be at most 60 MB (`SPECLOCK_MAX_PDF_MB`) and 600 pages (`SPECLOCK_MAX_PDF_PAGES`). If `SPECLOCK_DOC_ROOT` is set, paths (symlinks included) must resolve inside it; set it when the server runs for someone else. A bad file gives a plain error; it is never read as "complies".

## Failure modes

- Citation does not verify: the quote is dropped and the row becomes unsure.
- Scanned page with OCR confidence below 70 (or OCR off or missing): the page is withheld with a hand-off; rows that may depend on it become unsure. Digits OCR is unsure of are shown as `[?]` and cannot be quoted; such a row can never be "complies". When any page was OCR'd, "missing" becomes unsure too.
- Claude API down or spend cap reached: the run stops with an error; no partial verdict is presented as complete.
- Malformed, oversized or non-PDF input: refused with an error.

## Human-review boundary

SpecLock never awards, orders, sends or signs. Unsure, withheld and low-band findings go to the review queue for the engineer of record (`decision: null` until a person decides). Offline output has `autonomous_compliance: false`. A review band orders the queue; it is not a probability of being right.

## Data and people

- The documents come only from public sources (public-domain UFGS sections and public datasheets). All submittals and bids are synthetic data, labelled on every page. See DATA.md; `make T14` checks every label.
- No personal data is processed, so the DPDP Act (Digital Personal Data Protection) is not triggered. There was no human contact, so no informed consent records were needed.
- Every tool reply reports its token use and the cost per run (`usage`), and `SPECLOCK_USD_CAP` stops a run at a hard spend cap.

## Known limits

- Offline compliance accuracy is 75% on the seeded pages 15-22 window (90 requirements, 1 submittal). That is below the cloud model's 93.3% on the full seeded set, and it is a reduced window, not the full set (`evidence/T6-offline-reduced.json`).
- Held-out set 2 had 1 wrong-but-confident row out of 38 and 1 row not returned (`evidence/T7b-cloud.json`).
- Held-out set 1 caught only 3 of 6 bid traps, and its extraction precision (7.5%) reflects sparse gold lists (`evidence/T7-cloud.json`).
- The seeded bid packages are synthetic and in-sample. Accuracy on real tenders has not been measured.
- The eight-hour manual baseline is withdrawn; no engineer-time savings are claimed. Review time per action (3 min) is a stated assumption, not a measurement.
- Scanned PDFs: current main runs OCR when tesseract is installed, and a page with no usable text turns 'missing' and 'complies' into 'unsure'. With scan vision (default since w36-release; scan precision step in w40-release) scans score above 70% strict recall at about 90% precision (fresh holdout 78.6% / 90.2%, tuning set 2 84.3% / 89.4% tuned on, development set 72.6% tuned on dev; synthetic scans only, real scans not measured), unsure rows are still about 50%, and vision citations are checked against the model's own page transcription (12-of-12 audit, n=12). The older set 9 build had no OCR.
- Known weak spots on our dev sets: general notes, min/max limits, photographed scans and unsure rows (README, Accuracy). Confident false clears are the costliest error.
- Numbers come from synthetic data with roughly a 10-point error bar; they are not field validation. The quickstart was timed by hand (README).

## Current accuracy (generated from claims/claims.json)

Synthetic data; strict recall counts unsure as a miss. Set 9 is a historical sealed result from an older build, not current main. Neither engineer-confirmed precision nor time saved has been measured. Human review time: not measured by us; published industry figures for professional reviewers (design-team reviewers, MEP engineers); vendor-written, not peer-reviewed (several vendors who sell AI review, not our measurement): BuildSync (2026-03-24) puts a complex equipment submittal (AHU, chiller, switchgear, RTU; 60+ characteristics) at 4-8+ hours and a simple one at 30 min-1.5 hours (https://buildsync.ai/resources/how-long-should-construction-submittals-take-to-review); the US DOE ASHRAE 90.1 submittal review manual V05 gives 1-2 hours (tier 1) up to 21+ hours (tier 5), but that is energy-code review, a loose fit; Buildcheck (2026-09-29) says specs allow 2-3 weeks for review and even a simple office renovation has 50-100 submittals. Unverified: Build-Review (2026-01-15) reports 30-40% first-pass rejection and 70+ page packages (site blocked our fetch). Not published: review hours for an RTU or switchgear alone, a human miss rate, novice versus expert time. A non-expert would be expected to take longer; this is our reasoning, not a published or measured figure. In our own practice run, one experienced reader spent about 10 minutes on a single spec line without reaching a verdict (n=1, not a benchmark).

<!-- CLAIMS-TABLE:BEGIN (generated by scripts/gen_claims.py --sync; edit claims/claims.json inputs, not this block) -->
| Row | Status | Build | Strict recall (unsure = miss) | Surfaced recall | Strict precision | False clears | Unsure | Citations valid |
|---|---|---|---|---|---|---|---|---|
| fresh holdout text, release defaults with the precedence resolver | current release, fresh holdout, measured once after the resolver was tuned on tuning set 1 and tuning set 2 only (not sealed) | w38-release (w36-release + SPECLOCK_PRECISION=1 precedence resolver as a default) | 71/84 = 84.5% | 80/84 = 95.2% | 71/78 = 91.0% | 0 | 43 | 1033/1033 |
| fresh holdout text, release defaults before the precedence resolver (historical) | historical, superseded by the resolver row; this is what SPECLOCK_PROFILE=baseline gives on text | w33-release defaults, text path unchanged in w36 | 71/84 = 84.5% | 80/84 = 95.2% | 71/126 = 56.3% | 0 | 43 | 1065/1065 |
| fresh holdout scanned, release defaults with scan vision and scan precision (w40-release) | current release (scan vision, scan precision and clear guard on), fresh holdout, like-for-like re-score on the same dumps (not sealed) | w40-release (w38-release + SPECLOCK_SCAN_PRECISION=1 and SPECLOCK_CLEAR_GUARD=1 as defaults) | 55/70 = 78.6% | 65/70 = 92.9% | 55/61 = 90.2% | 0 | 105 | 435/435 |
| fresh holdout scanned, scan vision, before scan precision (historical) | historical, what SPECLOCK_PROFILE=baseline gives with scan vision on | w36-release (w33-release defaults + SPECLOCK_SCAN_VISION=1; text path unchanged) | 55/70 = 78.6% | 65/70 = 92.9% | 55/71 = 77.5% | 0 | 105 | 442/442 |
| tuning set 2 scanned, release defaults with scan vision and scan precision (w40-release, tuned on) | current release; tuning set 2 is where the scan fold and the clear guard were developed, so dev-grade, not held out | w40-release (w38-release + SPECLOCK_SCAN_PRECISION=1 and SPECLOCK_CLEAR_GUARD=1 as defaults) | 59/70 = 84.3% | 66/70 = 94.3% | 59/66 = 89.4% | 1 | 97 | 414/414 |
| tuning set 2 scanned, scan vision, before scan precision (historical) | historical, same dump re-scored with the same scorer | w36-release (w33-release defaults + SPECLOCK_SCAN_VISION=1; text path unchanged) | 59/70 = 84.3% | 66/70 = 94.3% | 59/74 = 79.7% | 1 | 97 | 419/419 |
| development set scanned, release defaults with scan vision (tuned on dev) | development data the vision method was tuned on, not a held-out claim | w36-release (w33-release defaults + SPECLOCK_SCAN_VISION=1; text path unchanged) | 122/168 = 72.6% | not measured | 122/145 = 84.1% | not measured | not measured | 969/969 |
| tuning set 1, release defaults with the precedence resolver (w38-release) | current release, tuned on (resolver developed on tuning set 1 and tuning set 2 text), dev-grade (not sealed) | w38-release (w36-release + SPECLOCK_PRECISION=1 precedence resolver as a default) | 73/84 = 86.9% | 78/84 = 92.9% | 73/82 = 89.0% | 0 | 36 | 1003/1003 |
| tuning set 1, w33-release before the precedence resolver (historical) | historical, superseded by the resolver row | w33-release commit 57707b3 | 73/84 = 86.9% | 78/84 = 92.9% | 73/106 = 68.9% | 0 | 36 | 1003/1003 |
| tuning set 1, main baseline before release defaults (historical) | historical baseline, same set, same day model | main commit ca0d8d3 | 60/84 = 71.4% | 68/84 = 81.0% | 60/85 = 70.6% | 5 | 29 | 1047/1047 |
| tuning set 2 text, release defaults with the precedence resolver | current release, tuned on (resolver developed on tuning set 1 and tuning set 2 text), dev-grade (not sealed) | w38-release (w36-release + SPECLOCK_PRECISION=1 precedence resolver as a default) | 77/84 = 91.7% | 79/84 = 94.0% | 77/84 = 91.7% | 1 | 38 | 1038/1038 |
| tuning set 2 text, w33-release before the precedence resolver (historical) | historical, superseded by the resolver row | w33-release commit 57707b3 | 77/84 = 91.7% | 79/84 = 94.0% | 77/124 = 62.1% | 1 | 38 | 1071/1071 |
| tuning set 1, w31-release defaults (previous release, historical) | historical previous release, same set | w31-release commit c269d2c | 70/84 = 83.3% | 73/84 = 86.9% | 70/98 = 71.4% | 0 | 32 | 1008/1008 |
| tuning set 2 text, w31-release defaults (previous release, historical) | historical previous release, same set | w31-release commit c269d2c | 67/84 = 79.8% | 73/84 = 86.9% | 67/113 = 59.3% | 1 | 36 | 1072/1072 |
| tuning set 2 scanned, w31-release defaults (previous release, historical) | historical previous release, same set | w31-release commit c269d2c | 12/70 = 17.1% | 49/70 = 70.0% | 12/15 = 80.0% | 1 | 109 | 235/235 |
| tuning set 2 text, main baseline (historical) | historical baseline, same set | main commit 051b6f5 | 59/84 = 70.2% | 68/84 = 81.0% | 59/106 = 55.7% | 6 | 28 | 1096/1096 |
| tuning set 2 scanned, w33-release, scan vision off (historical) | historical, superseded by the scan-vision row; this is what SPECLOCK_PROFILE=baseline gives on scans | w33-release commit 57707b3 | 13/70 = 18.6% | 50/70 = 71.4% | 13/17 = 76.5% | 1 | 106 | 246/246 |
| tuning set 2 scanned, main baseline (historical) | historical baseline, same set | main commit 051b6f5 | 11/70 = 15.7% | 49/70 = 70.0% | 11/16 = 68.8% | 1 | 106 | 244/244 |
| fresh holdout scanned, w33-release, scan vision off (historical) | historical, vision off, same pairs as the scan-vision row | w33-release defaults, no vision | 18/70 = 25.7% | 56/70 = 80.0% | 18/22 = 81.8% | 1 | 111 | 283/283 |
| development set, main ca0d8d3 (not re-run on release) | development data, main build, not re-run on the release | main commit ca0d8d3 | 29/168 = 17.3% | 120/168 = 71.4% | 29/35 = 82.9% | not measured | not measured | 581/581 |
| Set 9, historical sealed result (older build, not current main) | historical sealed result, run once | candidate A (no OCR), tag speclock-frozen-v5, older than main | 75/180 = 41.7% | 117/180 = 65.0% | 75/84 = 89.3% | 28 | 78 | 1152/1152 |
| Set 7, v1 (burned selection set) | historical, burned after its run | v1 | 33/70 = 47.1% | 42/70 = 60.0% | 33/52 = 63.5% | not measured | 32 | 589/589 |
| Set 8, v1 (burned confirmation set, easier) | historical, burned after its run | v1 | 116/168 = 69.0% | 166/168 = 98.8% | 116/116 = 100.0% | 2 | 61 | 1169/1169 |

Per-item view (one count per flagged submittal line, replay of the same dumps; a different definition, not a fix; the strict flag view above is the scored one): tuning set 1, release defaults with the precedence resolver (w38-release) 73/104 = 70.2%; tuning set 1, w33-release before the precedence resolver (historical) 73/104 = 70.2%; tuning set 2 text, w33-release before the precedence resolver (historical) 80/124 = 64.5%
<!-- CLAIMS-TABLE:END -->

## Release defaults (one env block)

The release turns the winning flags on by default in `src/speclock/config.py`. This is the whole block; an env value you set yourself always wins.

```
SPECLOCK_DEDUP=1            # merge duplicate requirement clauses
SPECLOCK_DEDUP_POINTER=1    # point duplicates at the caught row
SPECLOCK_UNITS=deviate      # unit mismatch is a deviation
SPECLOCK_RANGES=1           # min/max range checks
SPECLOCK_COMPLY_GATE=1      # a 'complies' needs an exact supporting quote
SPECLOCK_ITEM_GROUP=1       # rows on one submittal line get a grouping note (no row dropped)
SPECLOCK_NOTES2=1           # add-only second pass for Part 1 general notes
SPECLOCK_SCAN_PRECISION=1   # scan precision fold (scans only)
SPECLOCK_CLEAR_GUARD=1      # a unit conflict turns complies into unsure
# off by default: SPECLOCK_NOTES, SPECLOCK_GRAPH, SPECLOCK_ADJUDICATE (paid step)
# opt out of all of it: SPECLOCK_PROFILE=baseline
```
