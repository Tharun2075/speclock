# Withheld-citation demo (W30H)

Real model `claude-sonnet-5-5`, current verifier, 5 predeclared near-miss cases
(`data/w30h/`, generator `scripts/w30h_make_fixtures.py`, runner `scripts/w30h_citation_demo.py`).
Synthetic data, 5 cases: an illustration, not an accuracy estimate (about +/-10 points at best).

- fixture hash 761cc4b12512..., config hash 741275827bd3... (full values in `final.json`), fixtures commit c81c0bc
- real run: 10 model calls, USD 0.0742. Final statuses: similar-clauses=unsure, repeated-values=deviates,
  nearby-nonsupporting=deviates, absent-requirement=missing, similar-rating=deviates.
- Result: the model produced NO unsupported quote on these cases (`dropped_quotes` empty everywhere), so there was
  nothing real to withhold. We did not fabricate one. The passing run is shown as is.
- The withhold path is covered separately by an INJECTED fault test, not a model error:
  `tests/test_w30h_trust.py::test_INJECTED_fabricated_quote_is_withheld_and_row_unsure`.
- Files: `raw_log.jsonl` (every model call), `usage.jsonl`, `final.json`.
