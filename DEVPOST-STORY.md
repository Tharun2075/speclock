# SpecLock: Devpost story text (paste-ready; every number copied from CLAIMS.md)

Tagline: Every requirement locked to a page and a quote.

## Inspiration (hook)

The spec says UL 1778. The submittal says UL 924. On a data-centre UPS package that one line decides whether the right equipment gets bought, and today an engineer finds it by reading every line by hand.

## The problem, and why it matters

A procurement engineer gets a spec section of many pages, a vendor submittal and several bids. They compare them line by line under schedule pressure. A missed deviation or an unpriced exclusion shows up late, as cost or delay. An AI answer without a source is no use to the engineer of record: every claim has to point at a page they can open.

## What it does (what we built)

SpecLock is one MCP server with three tools: `extract_requirements`, `check_submittal` and `level_bids`. It is built around three ideas:

- **Exact-quote verification.** Every finding cites a page and an exact quote, and the quote is checked word for word against the PDF.
- **Fail-closed citations.** If a quote is not found on the cited page, the item is dropped or handed off. The agent flags rather than guesses.
- **Engineer escalation.** Every finding carries a review band (A to D, a queue order, not a probability); an uncertain row goes to the engineer of record with the reason and both quotes. Bid leveling ends in a recommendation typed so that human approval is always required. Nothing is ever awarded.

Every tool returns one JSON envelope (`result, confidence, sources, handoffs, usage`), so another agent can consume it. An offline mode runs an open-weight model on the machine with the network blocked. Offline is Assist only: retrieval and citation support; no compliance verdicts, because the local model was not accurate enough (45.5% deviation precision on set 2).

## How we built it

Python, pdfplumber and pypdfium2 for the PDF reader (tesseract OCR and, since w36, Sonnet page-image vision for scanned pages, both added after the set 9 run and not scored on it), the official MCP Python SDK, and Claude models through the commercial API: entry model `claude-sonnet-5-5` for extraction, compliance and the flag-check; `claude-haiku-5-5` for cheap steps. An experimental rescue step (default model `claude-opus-5-5`) exists in the code but is **disabled** in the shipping configuration. Offline: Qwen3-30B-A3B 4-bit MLX (Apache-2.0). Specs are public UFGS sections; every submittal and bid is synthetic and marked SYNTHETIC SAMPLE.

## Proof: evidence and limits

On sealed synthetic set 9, run once (30 submittals, 600 gold rows, 180 deviations; harder than our earlier sets, with 31% of submittal pages scanned images), candidate A (v1 + dedup + align guard, no OCR) found 75/180 deviations: strict recall 41.7% (Wilson 95% 34.7-49.0%), strict precision 89.3% (75/84, Wilson 80.9-94.3%), with 1152/1152 citations valid and 28 wrong-but-confident passes. On text pages it found 61.0% of deviations at 90.4% precision and surfaced 95.1% to a reviewer; on scanned pages it found 0, because candidate A had no OCR and wrongly answered 'missing'. This did not meet our recall >= 80% / precision >= 85% target and is not field validation.

- After the set 9 run we added an OCR front-end and a rule that a page with no usable text turns 'missing' and 'complies' into 'unsure' (both merged on main). They were checked only on our dev text PDFs (output byte-identical) and on our own synthetic scans, and were NOT re-scored on set 9, so the set 9 numbers describe candidate A without OCR.
- Candidate B (context builder, unit comparator, one adjudication pass over unsure rows) was built and failed its pre-committed dev gate (recall 59.9% vs 70% needed, precision 65.3% vs 85% needed), so candidate A shipped. Candidate A is v1 plus two precision checks: merge duplicate flags, and require each flag to cite its own requirement and numbers.
- Sets 7 and 8 are burned selection and confirmation evidence: set 7 (v1: recall 47.1%, precision 63.5%) and set 8, an easier set (v1: recall 69.0%, precision 100%), whose 100% precision is not a headline.
- Review bands are a queue order, not probabilities. On dev, v1 band A flags were right 78.0% of the time (39/50), B 60.3% (35/58), C 43.8% (7/16).
- Our recall >= 80% / precision >= 85% anchor is **not met**.
- Development figures are kept apart and never pooled with sets 7-9: v1 on dev sets 4-6 pooled: about 51% recall (80/157), strict precision 65.3% (81/124). An earlier "about 90%" dev figure was gold-row precision (80/89), a looser measure that leaves out duplicate and off-gold flags.
- Valid citations mean every quote was found on its page; they do not prove each verdict is right. That is why a person signs every row.
- The demo in our 4 min 41 s video is a replay of a recorded run, not a live session; its evidence card shows the set 9 result, the scanned-page miss on that older build and the OCR status.

## Customer value

Machine time for one package in our timed clean-room run: 170 s, 60 model calls, $1.74. The run read 78 pages and returned 452 findings: 3 flagged deviations and 4 abstentions handed to the engineer, plus 15 bid issues, so 22 reviewer actions. Review time is not measured; we assume 3 minutes per action (about 66 minutes), so roughly 69 minutes end to end, an assumption. We withdrew our earlier eight-hour by-hand guess and claim no engineer-time savings, no time-saving multiple and no ROI. A small calculator (`scripts/value_calc.py`) lets a buyer enter their own manual minutes per page and labour rate, with review time included. What a buyer gets today is reviewer triage and an audit trail: flagged rows, unsure rows handed to the engineer, and a page and quote behind each one.

Newest measurement (release defaults, OCR on, Sonnet only): on tuning set 1, a synthetic set of ordinary text-layer PDFs (24 pairs, 480 rows, 84 deviations, one scored run, dev-grade; error bar about +/-10 points), strict recall was 86.9% (73/84) against 71.4% for the main build on the same set, strict precision 89.0% (73/82; 68.9% before the precedence resolver, which we tuned on tuning set 1 and tuning set 2) and all 1003 citations valid; 0 confident false clears (main: 5). On tuning set 2 text, a second synthetic set, strict recall went from 70.2% to 91.7% (77/84), precision 91.7% (62.1% before the resolver, tuned on), 1 false clear (main: 6). On scanned pages we added scan vision (Sonnet reads weak pages as images, on by default since w36-release; `SPECLOCK_PROFILE=baseline` turns it off): strict recall 78.6% at 90.2% precision on fresh holdout after scan precision (w40-release, like-for-like re-score; the old 75.3% came from a mis-indexed scorer), a fresh holdout run once (text on fresh holdout: 84.5% at 91.0%, run once, not tuned on; 56.3% before the resolver), 84.3% at 89.4% on tuning set 2 (tuned on), and 72.6% on development set, which we tuned on. Vision off was 18.6% on tuning set 2. Unsure rows are still about 50%, each scan package costs about +$1.2 per 10 pairs, and vision citations are checked against the model's own page transcription (a 12-quote audit read on the page image: 12 of 12, n=12). Page images go to the model API. Precision 85 is met on text and on the synthetic scan sets. A false-clear guard (default on) turns a unit conflict into unsure: 0 observed in 342 fresh holdout and 337 tuning set 1 text clears, fired on 0 fresh holdout rows. Real-document trial: 5 public spec and datasheet pairs, text layers only, no gold key, 512 findings, 29% unsure, citations 745/747, 24 of 25 flags true on a one-reader audit, $4.79; scans not covered; review time per action still assumed. The precedence resolver depends on the spec stating which of the table or the paragraph governs (every synthetic spec does; a real spec without that clause is left untouched and nothing folds). Gold-row precision on tuning set 1 is 93.6%. Known limits: general notes (5/10) and scans. We claim no engineer-confirmed precision and no time saved. Files: evidence/W33A-r12-result.json, evidence/W33A-h12-text.json, evidence/W33A-h12-scan.json, evidence/W35A-REPORT.md, evidence/W36A-vision-audit.md.

## Challenges

Honest scoring. Our development numbers were higher than each sealed set; we report the sealed run as the result and did not rerun or tune after opening it. Set 9 exposed a gap we had not tested: nearly a third of its submittal pages were scanned images, and the shipped build had no OCR, so it answered 'missing' there instead of handing the row to a person. We added OCR and a no-usable-text rule afterwards and say plainly that they are not scored on set 9.

## What's next (close)

No more tuning on data we have seen. A next version (clause-atomic extraction, unsure-row rescue) needs a new sealed set and a newly frozen protocol before it can be claimed, then a pilot with a buyer team on their own documents under the DPDP Act.

SpecLock. Every requirement locked to a page and a quote. Open source, MIT licence. A hackathon entry participating in the Kaya AI Grand Challenge Edition 2 (Track 03); the host has not reviewed it.
