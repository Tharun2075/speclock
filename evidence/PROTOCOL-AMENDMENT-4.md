# Protocol amendment 4: candidate A frozen, one run on sealed set 9 (Wave 24A)

Written 2026-12-05 (UTC) before any SpecLock run on set 9 (heldout9, tag T9g). No set 9 row, label or prediction
has been seen. Binding plan: build/ergo-w23b/response.txt (option 2: OCR stays off the evaluation path), with
build/ergo-w23/response.txt section 3 and PROTOCOL-AMENDMENT-3.md.

## Ship rule outcome on dev (amendment 3, evaluated once)
Candidate A is selected because candidate B failed 3 of the 5 gates on pooled dev sets 4-6 (build/W23A-REPORT.md):
(1) strict recall 59.9%, +8.3 points over v1 (needed >= 70% and +10): FAIL; (2) strict precision 65.3% (needed
>= 85%): FAIL; (3) surfaced recall 78.3% (needed >= 95%): FAIL; (4) zero citation failures: pass; (5) no increase
in wrong-but-confident: pass. B's adjudicator is not part of the shipped artifact (SPECLOCK_BUNDLE_B stays unset).

## Amendment wording (Ergo W23b, filled in)
> "Candidate A, artifact hash ac01db976a77507d72d24c672283d4a224f4a947533e47dc181e8de373bfc0c9, will be evaluated
> unchanged on sealed set 9. The aggregate scanned-page profile was known before this amendment; no row-level
> outcomes or labels have been accessed. Set 9 will be executed once, with no subsequent edits or reruns. The primary
> analysis uses the existing frozen strict precision and recall definitions over all 600 gold rows and all 180
> deviations. No scanned rows are excluded or reclassified as out of scope. Every fail-closed/no-verdict result
> remains in the evaluation; an affected gold deviation counts as missed. Native-text and image-only slices, defined
> by the frozen page manifest, are secondary analyses and cannot replace the headline result. Automation coverage,
> engineer-routing rates, and citation validity will also be reported. Any OCR-enabled system is a different
> candidate and is outside this evaluation."

## Frozen artifact (candidate A)
- Code commit: 6d77392d543f70fd1b2396f2bb96cb69714ad399 (HEAD at writing; src/, prompts/, schemas/, scripts/,
  pyproject.toml clean against it). Tag `speclock-frozen-v5` is set on the commit that adds this file.
- Artifact hash = sha256 of `git ls-files src prompts schemas pyproject.toml | xargs shasum -a 256`:
  ac01db976a77507d72d24c672283d4a224f4a947533e47dc181e8de373bfc0c9.
  Parts (same method): src/ 410955cf25ca28f52c7c81d17d5b9016db142fee48d8596ebe0441299eb4ac6f;
  prompts/ d61a6e3e473e52a31dd73da970bf05e8f9faf85062b436f54ad1192e9d249d4b (unchanged since amendment 1);
  schemas/ 49113b23f4a5858d7a46a81ed8fb06cee95592f656c0518bc3cd5655b3c6007b.
- Model: claude-sonnet-5-5 for every model call (SPECLOCK_MAIN_MODEL / COMPLIANCE / VERIFY unset = default),
  SPECLOCK_EFFORT medium (default), verifier on (default), anthropic SDK 2.17.0, pdfplumber 0.11.11.
- Env flags SET: SPECLOCK_DEDUP=1, SPECLOCK_ALIGN_GUARD=1, SPECLOCK_ONLY_COMPLIANCE=1, SPECLOCK_PRED_DUMP=<dump>,
  SPECLOCK_USD_CAP=8 (spend guard only).
- Env flags UNSET (off): SPECLOCK_RESCUE, SPECLOCK_BUNDLE_B, SPECLOCK_ATOMIC, SPECLOCK_ATOMIC_SAFE, SPECLOCK_BRACKET,
  SPECLOCK_UNITS, SPECLOCK_OPTION_GUARD, SPECLOCK_RESOLVE, SPECLOCK_RECHECK, SPECLOCK_OFFLINE, SPECLOCK_OFFLINE_VERDICTS.
- No OCR: the parser is pdfplumber + pypdfium2 text extraction only; `grep -ri "ocr\|tesseract" src` finds nothing.
  There is no hidden fallback. Image-only pages are unsupported and fail closed. This limitation predates the run
  (W23C seal record, 2026-12-05); it is stated as a documented limitation, not a retroactive exclusion.

## Frozen evaluation inputs
- Sealed set 9 archive fable/sealed9/heldout9.tar.enc sha256 acc41584f997a2f29c058c5a7c8ded565af71527f5462b6665ee4080ae96791b
  (set manifest; contents per evidence/T9g-seal.md: 10 spec + 30 submittal PDFs, 150 pages).
- Gold sha256 629f30dd94efbb527343098d9c6efce2a855cb349987f059b50455986fd9bda2 (evidence/T9g-gold.sha256).
- Page manifest (slices): a submittal page is image-only when pdfplumber finds zero characters on it (no text
  layer); the seal record lists 40 such pages and 166 gold rows citing them. Scanned slice = gold rows whose
  submittal page is image-only; native slice = the rest.
- scripts/score_protocol.py (sp-1) c2fded49d26e71e0f01a281cc84592e2ffe72dd8fd71e42fb47367e6ddd30a46 (unchanged).
- scripts/run_benchmark.py 274639afbe55641cb4331ba8f79b82771c0b135491c3228b15708f8852115b78;
  scripts/heldout_seal.py dc977d02ffd74605999926a3f3a64bd08a5d9fc4de6ab8eea9d85b1af7919667;
  scripts/derive_precision.py 8173e61d48727fdeb27e98e6e0327cd92248156b7d44dccff094084572d400dd.
- Run script build/w24a/run.sh 95679cc130a5b9c15c464cee5540ceead7bfc1c3c91a7b97df61b042c7b2b63a; slice/report
  scorer build/w24a/score.py c063a6862e9ffb63c4837975e260a6b0b3b5f809fcd54946c220179c290d8346 (wraps sp-1; checked
  only on dev set 4, where it reproduces the W23A A numbers 21 TP / 38 flags).

## Procedure (once)
1. `scripts/run_benchmark.py --mode cloud --set heldout9` with the flags above, one run, all logs kept.
2. Raw predictions sha256-hashed (SHA256SUMS) and committed BEFORE any sp-1 scoring.
3. A technical crash (exception, network, API outage) may be resumed for the crashed part only, with no config
   change, and is reported. A bad result is never a reason to rerun.
4. Gold unsealed only with scripts/heldout_seal.py into a scratch folder, scored with sp-1 strict and score.py,
   folder deleted by exact path.
5. No edits, retries, threshold changes, row exclusions or metric changes after execution.

## Metric definitions (fixed now)
- Headline: sp-1 strict precision (true_on_gold / all deviates flags) and strict recall (caught / 180 gold
  deviates) over all 600 rows, Wilson 95%; deviation recall = strict recall.
- Automation coverage = gold rows whose one-to-one aligned finding is an automated verdict (complies, deviates,
  missing, not_applicable) / 600. Fail-closed = gold rows aligned to unsure or to no finding; also reported findings
  with status unsure (with and without hand-off).
- Hand-off (engineer-routing) rate = reported unsure findings carrying a hand-off / all reported findings.
- Surfaced recall = gold deviates aligned to a deviates finding or an unsure finding with a hand-off. Reported
  separately; never counted as a true positive or as detection.
- Citation validity = cited quotes found on their cited page (citations.check_source) / all cited sources.
- Wrong-but-confident = complies with confidence >= 0.7 aligned to a non-complies gold row; run_benchmark's
  all-status count reported beside it.
- Slices are secondary diagnostics. In the scanned slice zero automated verdicts are expected; precision with zero
  flags is reported as not applicable, never 100%. Routing to an engineer is not reported as detection.
- The 80/85 anchor is claimed only if set 9 reaches both thresholds. Set 9 is internal synthetic confirmation, not
  field validation.
