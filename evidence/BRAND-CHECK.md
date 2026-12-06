# Brand check: PASS (exit code 0)

- Date: 2026-12-05 (re-run in W26A)
- Command (repo root): `brand-check . --lock <brand dir>/BRAND.lock --exclude .venv`
- Output: `brand-check: PASS kaya-ai-grand-challenge-edition-2 v1 (118 files, 807 colour literals, 0.44s)`
- Exit code: 0 (JSON form: `"violations": 0, "problems": []`)
- Lock: the approved brand lock (`status: approved`, version 1). `deck/BRAND.lock` is a byte-identical copy (sha256 prefix a4615cfb4d033139 for both).

## The approved lock (verbatim tokens)

| Token | Light | Dark |
|---|---|---|
| bg | #F7F5EF | #13110E |
| surface | #FCFBF7 | #1E1B17 |
| ink | #14120F | #F3F0E8 |
| muted | #5C584F | #A9A397 |
| line | #8F8879 | #6B655A |
| accent | #3B4A63 | #C2CDE0 |
| tint | #E3E7EE | #252C38 |
| highlight | #CDD175 | #CDD175 |
| success / warn / error | #2F6B3E / #855A00 / #A3302A | #7FC08E / #D9AE5C / #F08C80 |

Chart: #5B6E90 #7C8A3A #B0624A #6F90B8 #8A7D6A. Type: display Instrument Serif, body Geist, mono Geist Mono.

The earlier brand proposal for this entry used these same tokens; it is superseded by the approved lock above.
No surface uses #A200FF, #17141C, #FAFAF7 or IBM Plex: `git grep -n -i -E "A200FF|17141C|FAFAF7|Plex"` finds nothing outside this file.

## Surface by surface

| Surface | Colours | Fonts |
|---|---|---|
| Viewer `viewer/index.html` | 26 hex values, all lock tokens (light, dark, chart) | Geist, Instrument Serif, Geist Mono |
| Deck `deck/speclock.html` / `deck/speclock.pdf` | 9 hex values, all light lock tokens | embedded fonts (pdffonts): Geist, Geist Mono, Instrument Serif only |
| Film cards `video/make_shots.py` | no hex literals; every colour is read from `deck/BRAND.lock` (the lock copy) | Geist, Geist Mono, Instrument Serif from `deck/fonts/` |
| README | no images or badges; text only | n/a |

Not a brand surface: the synthetic vendor PDFs under `data/` (made by `scripts/make_*.py`) imitate third-party vendor documents. They use lock colours but the PDF base font Helvetica, on purpose, so they look like a vendor's paperwork and not like SpecLock. They are test inputs; changing them would change the gold data.
