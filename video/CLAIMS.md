# CLAIMS: every voiced claim, its source, the number (spoken = on screen)

Paths relative to repo root. run/ = video/run/ (footage run for this film, not committed). Release numbers come only from claims/claims.json.

| Scene | Voiced claim | Number | Source |
|---|---|---|---|
| S0 | Weight limit 2748 lb vs submittal 3092 lb | 2748 / 3092 | run/check_submittal.json |
| S2 | MCP server, three tools | 3 | src/speclock/mcp_server.py |
| S4 | Requirements extracted | 25 | run/session.txt |
| S5 | Findings; comply / deviate / unsure | 22; 14 / 5 / 3 | run/check_submittal.json |
| S5 | Rain sensor 134 psi vs at least 160; colour RAL 7035 vs RAL 9003 | - | run/check_submittal.json |
| S6 | Unsure items handed to engineer of record | 3 | run/check_submittal.json |
| S7 | Battery cabinets printed 71,000, true 4 x 19,250 | 77,000 | run/level_bids.json |
| S7 | Total stated / leveled | 240,800 / 246,800 | run/level_bids.json |
| S7 | Issues in all | 12 | run/level_bids.json |
| S8 | recommendation_for_human_approval; approval_required; approver buyer's authorised signatory | True | run/level_bids.json |
| S9 | Strict recall (unsure = miss), r12, 480 gold rows | 86.9 % (73/84) | claims/claims.json |
| S9 | Surfaced recall | 92.9 % (78/84) | claims/claims.json |
| S9 | Citations with quote on page | 1003/1003 | claims/claims.json |
| S9 | False clears (release r12 = 0; main baseline = 5) | 0 | claims/claims.json |
| S9 | Second text set h12 (tuned on): recall / precision | 91.7 % (77/84) / 91.7 % (77/84) | claims/claims.json (h12t) |
| S9 | Strict precision, target 85 % met on text (tuned on; 68.9 % before the precedence resolver) | 89.0 % (73/82) | claims/claims.json |
| S9 | Fresh holdout text, one run, not tuned on: recall / precision | 84.5 % (71/84) / 91.0 % (71/78) | claims/claims.json (g12t) |
| S10 | Scanned pages, vision on (g12 fresh holdout): strict recall / precision | 78.6 % (55/70) / 90.2 % (55/61), like for like; older 75.3 was a mis-indexed scorer | claims/claims.json (g12sv) |
| S10 | Scans with vision off (historical, h12) | 18.6 % (13/70) | claims/claims.json (h12s) |
| S10 | Unsure scan rows about 50 %; about +$1.2 per 10 pairs; 12 of 12 vision quotes right on the page image (n=12); page images go to the model API | - | evidence/W36A-vision-audit.md, evidence/W35A-REPORT.md |
| S10 | General notes / min-max weak | 5/10 (was 0/10) ; 7/9 | claims/claims.json |
| S10 | Offline Assist experimental, human review required; synthetic, error bar about 10 points | - | README.md |
| S3-S8 | REPLAY badge: shots are a recorded real run | cost about $0.19 | run/usage.jsonl |
| S11 | MIT licence | MIT | LICENSE |

Resolved: release r12 = 0 false clears; main baseline = 5. README, deck and film all say so.
| S10 | Real public PDFs: 5 pairs, text layers only, no gold key; 512 findings, 29.3 % unsure; citations 745/747; agent audit 24/25 flags true (one reader); scans not covered; review time per action still ASSUMED | - | claims/claims.json (real_document_trial) |
| S10 | False-clear guard: 0 observed in 342 g12 text clears (337 r12); fired on 0 g12 rows, so no held-out benefit shown | - | claims/claims.json (clear_guard) |
