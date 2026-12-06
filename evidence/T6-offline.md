| Run | Extraction recall | Extraction precision | Comply/deviate/missing accuracy | Citation validity | Wrong but confident | Unsure | Bid-trap recall | Tokens | Cost | Time |
|---|---|---|---|---|---|---|---|---|---|---|
| T6 (offline) | 88% | 72% | 76% | 98% | 6 | 5 | 100% | 1357342 | $0.00 | 11615s |

Notes: extraction precision counts only predictions citing a page that carries gold labels (a hit on an unlabelled page is unknown, not wrong). Bid-trap recall excludes control rows (bids with nothing wrong); a control left unflagged is a true negative, reported as bid_controls in the JSON.
