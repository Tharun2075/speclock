**Fresh holdout g12 (one run, not sealed f12).** A new synthetic set with new seeds, topics, projects and makers (no PDF, gold pair or submittal quote shared with r12, h12, dev or val). The release build was run once with its defaults and no change afterwards. Gold was frozen and committed before any model call.

| g12 (one run) | text, 24 pairs, 84 deviations | scans, 10 pairs, 70 deviations |
|---|---|---|
| strict recall (unsure = miss) | 84.5% (71/84) | 25.7% (18/70) |
| surfaced recall (deviates or unsure) | 95.2% (80/84) | 80.0% (56/70) |
| strict precision | 56.4% (126 flags) | 81.8% (22 flags) |
| precision on gold rows | 97.3% (71/73) | 94.7% (18/19) |
| false clears | 0 | 1 |
| unsure rate | 9.0% | 55.5% |
| citations valid | 1065/1065 | 283/283 |

Text recall is lower than on h12 (91.7%); precision target of 85% is not met on text. general_note stays the weakest slice (6 of 10 caught). The spec sentences of 66 general-note rows (15 distinct) come from a fixed list of 15 shared across all sets.
