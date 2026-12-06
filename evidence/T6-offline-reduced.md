| Run | Extraction recall | Extraction precision | Comply/deviate/missing accuracy | Citation validity | Wrong but confident | Unsure | Bid-trap recall | Tokens | Cost | Time |
|---|---|---|---|---|---|---|---|---|---|---|
| T6 (offline) | 97% | 83% | 75% | 93% | 0 | 0 | 100% | 85380 | $0.00 | 588s |

Notes: extraction precision counts only predictions citing a page that carries gold labels (a hit on an unlabelled page is unknown, not wrong). Bid-trap recall excludes control rows (bids with nothing wrong); a control left unflagged is a true negative, reported as bid_controls in the JSON.
