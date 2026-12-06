| Run | Model run | Calls | Tokens | Cost (USD) | Seconds |
|---|---|---|---|---|---|
| demo: one package (extract + check + level) | yes | 58 | 377482 | 1.9488 | 209.22 |
|   stage extract_requirements | yes | - | - | - | 77.54 |
|   stage check_submittal | yes | - | - | - | 120.54 |
|   stage level_bids | yes | - | - | - | 11.14 |
| walkthrough s2623-1 (extract 1 section + check 10 requirements) | yes | 2 | 16883 | 0.0808 | 36.3 |
| T6-cloud: benchmark seeded | yes | - | 1156073 | 5.5359 | 558.3 |
| T7-cloud: benchmark heldout | yes | - | 261985 | 1.3485 | 150.7 |

Every tuning round with its measured cost: evidence/tuning-log.md
