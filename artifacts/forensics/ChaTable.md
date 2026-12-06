# ChaTable: primary cause of every miss and false clear (W30A, 2026-12-05)

Rule-based, from row-level scorer alignment (sp-1); no model call. Cause is the first stage that can explain the row:
scanned page -> OCR; no aligned finding -> extraction (plain/table rows) or retrieval (trap rows); `unsure` -> adjudication;
`complies` on addendum/general note/footnote/unselected option -> applicability, on cross reference -> retrieval, else comparison;
`missing` -> retrieval; a `deviates` on the wrong spec paragraph -> citation. Heuristic, not a hand audit; error bar of the labels is unmeasured.

## r12: 24 deviation misses (r12, 480 gold rows)

| Cause | Deviation misses | False clears on other non-complying rows |
|---|---|---|
| extraction | 0 | 0 |
| applicability | 1 | 0 |
| retrieval | 11 | 0 |
| comparison | 4 | 0 |
| OCR | 0 | 0 |
| citation | 0 | 0 |
| adjudication | 8 | 0 |

By trap kind (deviation misses):

- addendum: applicability 1, adjudication 1
- cross_reference: adjudication 1
- general_note: retrieval 10
- min_max: adjudication 5, comparison 2
- unit: comparison 2
- unselected_option: adjudication 1, retrieval 1

## d12: 139 deviation misses (d12, 480 gold rows)

| Cause | Deviation misses | False clears on other non-complying rows |
|---|---|---|
| extraction | 0 | 0 |
| applicability | 0 | 0 |
| retrieval | 2 | 0 |
| comparison | 2 | 0 |
| OCR | 132 | 0 |
| citation | 0 | 0 |
| adjudication | 3 | 0 |

By trap kind (deviation misses):

- addendum: OCR 15, adjudication 1
- cross_reference: OCR 14
- general_note: OCR 14, retrieval 2, adjudication 1
- min_max: OCR 15
- plain: OCR 14
- spec_footnote: OCR 15
- table_vs_text: OCR 15
- unit: OCR 15, comparison 2
- unselected_option: OCR 15, adjudication 1


Note: d12 dump is w29a-full (pre-OCR run); 132 of 139 misses sit on scanned pages, so d12 is an OCR story. r12 (w29b/run-main, post-OCR) is the current-main picture. False clears here = `complies` on gold deviates rows (counted as misses, cause by trap) plus the separate column for n/a or missing gold rows.
