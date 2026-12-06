# Dev reliability by frozen review band (wave 20B)

What this is: for every `deviates` flag in the saved dev outputs (sets 4, 5, 6; set 7 not used), the share that is
strictly true under the frozen scorer `scripts/score_protocol.py` (sp-1, strict, no adjudication), grouped by the
model's review score. k = true flags, n = flags. Interval = Wilson score 95% (stdlib, `scripts/derive_precision.py`).

Bands were frozen in `src/speclock/confidence.py` (`REVIEW_BANDS`) before this table was computed:
A >= 0.90, B 0.70 to 0.90, C 0.50 to 0.70, D below 0.50. They order the review queue only.
The score is not a probability of being right, and no band is called "high confidence": band A was right
78% of the time on dev for v1, not 90%+. The viewer, MCP output and deck show the band, not the number as a chance.
The bands get validated once on set 8 under `evidence/PROTOCOL-AMENDMENT-2.md`.

Dev outputs: set 4 `build/w17a/d4-base`, set 5 `build/set5-dump`, set 6 `build/set6-dump`. Dev sets are synthetic,
small (124 flags pooled) and were used for selection, so these intervals are optimistic for new data.

Reproduce one cell: `.venv/bin/python scripts/derive_precision.py bands --gold <unsealed dev gold.json> --dump <dump>`.

## Frozen v1 (saved dev rows)

| band | score range | set 4 k/n | set 5 k/n | set 6 k/n | pooled n | pooled strict precision | Wilson 95% |
|---|---|---|---|---|---|---|---|
| A | 0.90 to 1.00 | 15/24 | 15/15 | 9/11 | 50 | 78.0% | 64.8% to 87.2% |
| B | 0.70 to 0.90 | 6/22 | 11/13 | 18/23 | 58 | 60.3% | 47.5% to 71.9% |
| C | 0.50 to 0.70 | 0/5 | 6/7 | 1/4 | 16 | 43.8% | 23.1% to 66.8% |
| D | below 0.50 | 0/0 | 0/0 | 0/0 | 0 | n/a | n/a |
| all | | | | | 124 | 65.3% | 56.6% to 73.1% |

## Candidate = v1 + SPECLOCK_DEDUP + SPECLOCK_ALIGN_GUARD (derived from the same saved rows)

| band | score range | set 4 k/n | set 5 k/n | set 6 k/n | pooled n | pooled strict precision | Wilson 95% |
|---|---|---|---|---|---|---|---|
| A | 0.90 to 1.00 | 16/20 | 15/15 | 9/10 | 45 | 88.9% | 76.5% to 95.2% |
| B | 0.70 to 0.90 | 5/14 | 11/13 | 18/22 | 49 | 69.4% | 55.5% to 80.5% |
| C | 0.50 to 0.70 | 0/4 | 6/7 | 1/4 | 15 | 46.7% | 24.8% to 69.9% |
| D | below 0.50 | 0/0 | 0/0 | 0/0 | 0 | n/a | n/a |
| all | | | | | 109 | 74.3% | 65.4% to 81.6% |

Reading: band ordering holds (A above B above C) for both v1 and the candidate; set 4 is the weak set in band B.
