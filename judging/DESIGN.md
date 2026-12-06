# SpecLock design tokens (source: deck/BRAND.lock, used verbatim)

**Light:** bg #F7F5EF, surface #FCFBF7, ink #14120F, muted #5C584F, line #8F8879, accent #3B4A63, tint #E3E7EE, highlight #CDD175.
**Dark:** bg #13110E, surface #1E1B17, ink #F3F0E8, muted #A9A397, line #6B655A, accent #C2CDE0, tint #252C38.
**Status (light / dark):** success #2F6B3E / #7FC08E, warn #855A00 / #D9AE5C, error #A3302A / #F08C80.
**Chart:** #5B6E90, #7C8A3A, #B0624A, #6F90B8, #8A7D6A.
**Type:** Instrument Serif (titles), Geist (body), Geist Mono (code). Body 15-17px on slides; tables 11.5-13px; report quotes and page refs 13px.

## One status mapping everywhere
complies = success; deviates and missing = error; unsure and engineer hand-off = warn.

## Where
| Surface | Tokens |
|---|---|
| Logo (deck/logo-mark.svg, viewer copy) | accent, surface, ink, highlight |
| judging/architecture.svg, workflow.svg | bg, surface, ink, accent, tint, line; warn for the engineer queue and unsure rows |
| Deck (deck/build_deck.py, CSS built from the lock) | light tokens, 1280x720, page numbers "n / 9" |
| report.html and exports (src/speclock/exports.py `_CSS`) | CSS variables, light, dark through prefers-color-scheme; status colours above; highlight for quote rule |
| Viewer (viewer/index.html) | same variables, light and dark |
| CSV exports | no colour |

Limits: the deck and the SVG diagrams are light only (the lock's dark set is used by the report and viewer). No colour outside the lock; `brand-check . --lock deck/BRAND.lock` passes.

Palette scope: the tokens above are SpecLock's own locked palette (`deck/BRAND.lock`) and apply on every surface: app, deck, docs and logo. The tokens on the score sheet (#FAFAF7, #17141C, #A200FF, IBM Plex Sans/Mono) are a brand proposal, not our lock; we did not re-skin to them.
