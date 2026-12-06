| Run | Extraction recall | Extraction precision | Comply/deviate/missing accuracy | Deviation recall | Deviation precision (true/flagged) | Citation validity | Wrong but confident | Unsure | Bid-trap recall | Tokens | Cost | Time |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| T7 (cloud) | 100% | 26% | 100% | 100% | 60% (3/5) | 98% | 0 | 0 | 100% | 263830 | $1.35 | 150s |

Notes: extraction precision counts only predictions citing a page that carries gold labels (a hit on an unlabelled page is unknown, not wrong). Bid-trap recall excludes control rows (bids with nothing wrong); a control left unflagged is a true negative, reported as bid_controls in the JSON. Deviation precision = flagged deviations aligned to a gold deviates row / all findings flagged deviates (a flag on a requirement with no gold row counts as wrong).
