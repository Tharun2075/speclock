# SpecLock demo film: story and shot map

Length 4:00 (239.8 s; limit 5:00; W32C), 1080p. Voice text: VO.txt (one sentence per line). Numbers only from claims/claims.json (w36-release) and the real run in run/.
Build: `pdf_crops.py` (repo .venv), `make_shots.py` (playwright), `make_audio.py`, `make_film.py`, then `house-captions <in> --out <out> --brand deck/BRAND.lock`.
Structure: hook | problem | why it matters | what we built | proof | close.

## Story
- Person: a procurement engineer with a spec section, a vendor submittal and several bids.
- Situation: today they read every line by hand and compare.
- Turn: one line missed (weather module 3092 lb against a 2748 lb limit) and the wrong equipment is bought.
- Payoff: SpecLock catches it with page and exact quote, hands unsure items to a person, recommends a bidder but never awards, and the film states its limits plainly.

## Shot map
| Scene | Shots | Claim | Source |
|---|---|---|---|
| S0 hook | S0a | 3092 lb vs 2748 lb, both quotes | run/check_submittal.json |
| S1 problem | S1a, S1b | hand comparison; one miss buys wrong equipment | none (no hours figure) |
| S2 tools | S2a | 3 tools; page, quote, confidence, hand-off | src/speclock/mcp_server.py |
| S3 client | S3a | stock MCP client over stdio; replay of real run | run/session.txt |
| S4 extract | S4a | 25 requirements | run/session.txt |
| S5 check | S5a-S5d | 22 findings: 14 comply, 5 deviate, 3 unsure | run/check_submittal.json |
| S6 unsure | S6a, S6b | -3 A item unsure, 3 handoffs | run/check_submittal.json |
| S7 bids | S7a-S7c | 4 x 19,250 = 77,000 vs 71,000; 240,800 to 246,800; 12 issues | run/level_bids.json |
| S8 approval | S8a, S8b | recommendation for human approval; approval_required True | run/level_bids.json |
| S9 proof | S9a, S9b | strict recall 86.9 % (73/84), surfaced 92.9 %, precision 89.0 % (target 85 met on text), 0 false clears (main 5), 1003/1003 citations, h12 91.7 / 91.7, g12 text 84.5 % / 91.0 % | claims/claims.json (r12) |
| S10 limits | S10a, S10b | scans with vision 78.6 % / 90.2 % (older 75.3 mis-indexed) (g12; was 18.6 % off), unsure ~50 %, +$1.2/10 pairs, 12/12 audit, general notes 5/10, Offline Assist experimental, synthetic +-10 | claims/claims.json (g12sv, h12s) |
| S11 close | S11a | tagline, MIT, end-screen zones | LICENSE |

All submittals and bids are SYNTHETIC; the spec is a public UFGS section. Run cost about $0.19 (run/usage.jsonl).
