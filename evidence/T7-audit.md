# T7 held-out audits (W4A, 2026-12-04)

## Vendor / product / model-string audit
Method: every free-text string the pipeline wrote on the held-out run (6,866 strings: requirement texts, reasons, bid lines)
was scanned for model-number-like tokens (letters+digits) and capitalised names (569 distinct candidates); each was looked up
in the full text of the 7 held-out input PDFs (case/space-insensitive, then alphanumeric-only).
Result: 13 candidates not found verbatim; 0 are invented vendors, products or model numbers.
| Flagged | Verdict |
|---|---|
| 152x152, MW19xMW19 | paraphrase of "152 by 152 mm MW19 by MW19" (UFGS 26 12 19 / 26 13 00 slab mesh) |
| SPDT | abbreviation of "single-pole, double-throw auxiliary contacts" (26 36 23) |
| 112.5-300kVA | range compressed from the 26 12 19 rating table rows (112.5 ... 300 kVA) |
| Coordinate Functional Acceptance Tests, Include WARNING, Paint ASTM, Prototype ATS, Provide Close, Submit ANSI, Submit O&M (Manuals), Treat | capitalised verb + term phrases; every term (ASTM, ATS, ANSI, O&M, WARNING) is in the inputs |
Violations: none. No vendor or manufacturer name appears in any output.

## Scorer change ae8b1e2 ("requirement similarity counts on any quote")
Change: alignment no longer drops a predicted quote from the requirement-similarity term when that quote also matches the
gold submittal text. Candidate pairs are unchanged; only which prediction a gold row is paired with changes.
Same predictions, old vs new scorer: pred-r2 40/63 = 0.635 -> 59/63 = 0.937; pred-r1 38/63 = 0.603 -> 54/63 = 0.857.
Example (fair): gold s3353-1 "Provide a UPS that complies ... FCC Part 15, Subclass B, Class A" (complies). The model's
complies finding quotes both the spec line and "FCC compliance FCC Part 15, Class A"; the old rule zeroed its similarity
because the quote also matched the submittal, and paired the gold row with an unrelated "missing" finding quoting only
"Provide a" -> scored wrong. New rule pairs it with the right finding -> right.
Counter-example: s3353-2 "Voltage [208][240][480]" (deviates) was right under the old rule and is missed under the new one.
Verdict: a fair alignment fix (seeded submittals reuse spec wording, so the old rule penalised correct pairings), but it
explains almost all of the T6 compliance gain (+0.25 to +0.30 from scoring alone). Residual risk: greedy pairing on loose
quote matches (>=0.6 token overlap, >=4 tokens) can still mis-pair rows in either direction.
