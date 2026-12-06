# W38A believe-check: what the precedence resolver folds

Tool: scripts/w38/believe_check.py (replays the resolver, lists every folded row, aligns it to gold one-to-one). Listings: evidence/W38A-folds-{r12,h12,g12}.json.

| set (text) | rows folded | on a gold complies row | note |
|---|---|---|---|
| r12 | 24 | 24 | 2 rows not aligned to gold, twins of deviations already caught |
| h12 | 41 | 40 | 1 row weakly (0.5) linked to a deviates row but best-linked (2.5) to a complies row: correct |
| g12 | 48 | 48 | 3 rows not aligned to gold |

Fold count equals the drop in flags. Strict recall is unchanged on every set (no gold deviation lost). g12 is 71/84 before and after, every slice identical.
No-clause test: with "governs" replaced by "applies" in every spec (24 specs each on g12 and r12), the resolver folded 0 rows. A real spec without a precedence clause is untouched.
The h12 and r12 rows in the claims use the W33A release dumps replayed through the resolver (recall and precision from one run). The W37A figures 95% (r12) and 93% (h12) come from the older w31a dumps with lower recall; both are in evidence/W38A-r12-result.json notes.
