# Gold requirement lists: how they were made and hand-checked

Made by `scripts/build_gold_requirements.py` from `pdftotext -layout` (a different extractor
from our own reader, so the gold does not copy our parser's faults). Counts on 2026-12-04:
UFGS 26 23 00 = 362, 26 33 53 = 406, 23 64 26 = 376 requirement rows.

## Rule
- PART 2 and PART 3 only. UFGS editor notes (asterisk rule + "NOTE:") are skipped.
- A row is one sentence with "must"/"shall", or one that starts with an imperative verb
  (Provide, Install, Equip, ...). In PART 2, a sentence with a number, a bracketed option or
  a blank (`[_____]`) also counts, and so does a lettered list item longer than 4 words,
  because UFGS writes product values without "shall" ("Voltage [208][480] volts line-to-line").
- Ids are `<section>-<paragraph>[-<item>]-s<n>`, e.g. `26 23 00-2.2.3-d.1-s1`.

## Pages checked by eye against the rendered page
| Page | Rows | Result |
|---|---|---|
| 26 23 00 p20 | 24 | All requirement sentences found. Item titles ("Protective relay.") are left out. |
| 23 64 26 p20 | 14 | All found. The first draft cut "Cast copper alloy fittings..." at a page break; fixed by joining text across pages. |
| 26 33 53 p25 | 7 | The first draft found 0 rows: the page is all value items with no "shall". Fixed by the PART 2 value rule; all 7 items now present. |

## Automatic check
Every row's quote is found verbatim (whitespace-normalised) in pdftotext's text of its page,
except rows that straddle a page break (marked `continues_to_page`, 32 rows) and one row
(`26 23 00-2.2.7-d.3-s1`) whose tail sits after a page break that the joiner did not mark.

## Known limits
- Bracketed options are kept as printed (`[208][240]`); a project spec would pick one.
- Imperative verbs outside the list (e.g. "Arrange", "Paint") are missed unless the sentence
  also says must/shall or is a PART 2 value item.
- Only 3 pages were checked by eye; the rest is the rule plus the automatic quote check.
- UFGS 23 64 26 is also a held-out document in the parser kill test; the gold here comes from
  pdftotext, not from our reader, so the two uses do not share extraction.
