# False-clear guard (W39C, summarised in W40A)
Both h12 false clears had one cause: a Pa value against an "in. w.g." limit was never compared (the unit guard read "in. w.g." as inches of length). The model said complies even when its own reason said "exceeds".
The guard (SPECLOCK_CLEAR_GUARD=1, on by default in the release) turns such a clear into unsure. It never makes a row complies.
Observed gold false clears among auto-clears (frozen scorer, 0 observed in n; this is not proof of zero):
- g12 text: 0 observed in 342 clears. r12 text: 0 observed in 337. g12 scan: 0 in 21.
- h12 text 1 in 351 and h12 scan 1 in 23 (the two cases the guard was built from, so tuned on).
The guard fired on 0 rows of g12 text and scan, so NO held-out benefit is shown. It is a fix for the one cause found on h12.
Full audit: B/W39C-REPORT.md (repo only).
