# DIAGNOSTIC (not for tuning): score protocol sp-1 on the saved set 4 run (T7d)

Source: evidence/T7d-cloud.json (saved run_benchmark result, flags only). Nothing was re-run and nothing was tuned on it.
Command: `.venv/bin/python scripts/score_protocol.py --from-summary evidence/T7d-cloud.json --out evidence/T7d-protocol-diagnostic.json`

| number | value |
|---|---|
| deviation flags | 50 |
| precision as scored (run_benchmark) | 0.48 (24/50) |
| strict precision (protocol) | 0.48 (24/50), same number |
| gold-row precision | 0.96 (24/25 flags that sit on a gold row) |
| flags on no gold row | 25 |
| adjudicated-true / adjudicated-false / unclear | 0 / 0 / 0 |
| unadjudicated | 25 |
| protocol precision | n/a (25 flags unadjudicated) |
| bounds if the 25 were judged | 0.48 (all false) to 0.98 (all true) |
| strict recall | 0.60 (24/40) |

Why unadjudicated: the T7d result keeps quotes only for gold rows the run missed. The 25 flags that matched no gold row were never written to disk, so the blind adjudicator has nothing to read. Getting them would mean running the pipeline on set 4 again, and this diagnostic does not do that.
The one false flag on a gold row: gold says complies, the pipeline says deviates on "working pressure: requires 1204 kPa, submittal states 8.6 bar (=860 kPa)". This may be a gold error. It is noted here only, and the gold was not changed.
For set 5 and later runs: set SPECLOCK_PRED_DUMP so every finding is saved, then run `score_protocol.py --gold <gold.json> --dump <dir> --adjudicate`.
