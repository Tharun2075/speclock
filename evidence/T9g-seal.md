# Sealed set 9 (heldout9, tag T9g): seal record (Wave 23C)

Written 2026-12-05, at sealing time. SpecLock inference has never been run on set 9.
Plan followed: build/ergo-w23/response.txt section 3. Set 9 is the sole clean confirmatory set.
Fallback size (24/480/168) was fixed before building and was not needed: the full target was met.

## Bundle
- Archive: fable/sealed9/heldout9.tar.enc (18,227,232 B), outside the repo.
- Archive sha256: acc41584f997a2f29c058c5a7c8ded565af71527f5462b6665ee4080ae96791b (also fable/sealed9/heldout9.sha256; `heldout_seal.py --set heldout9 verify` = OK).
- Gold sha256 (plaintext heldout9/gold/gold.json, locked before the relabel; unchanged after it because no row was adjudicated): 629f30dd94efbb527343098d9c6efce2a855cb349987f059b50455986fd9bda2 (also fable/sealed9/gold.sha256 and evidence/T9g-gold.sha256).
- Contents: heldout9/{annotation-rules.md, gold/gold.json, docs/*.pdf}: 10 spec PDFs and 30 submittal PDFs, 150 pages.
- Key: speclock-heldout9 (account chair). Stored in Bitwarden and the keychain via `secret-put --from-keychain`; both match. Never printed.
- Code hashes (all deleted after sealing):
  - gen9.py 2952a8fae8142f9aafb0334804d89bd3f8aad77f1400e32b914988fa6abe8dcd
  - sections9.py 6645f0b49ba7398c038ddd947d56665bf469da8be0c5fdd5d7ed950dee1a99c1
  - check9.py (second extraction pass) 68cb710043045432866ddd658cce42066106da58c05f0ce3d8bc3b551626eaad
  - relabel9.py (blind relabel) 737a1fc67f9f70d0a5dcc1d149f270fd9cfec210b8d8508f29acfed499fab9a6
  - compare9.py dd4a69eecf2fc368ad46f3fec751afe58356d4716e04d938ed583fbaceff7aba
  - annotation-rules.md 8bed539e1f516bb52449ec6cd9727da309e0bc577dac7038565fafb99f96bb22

## What is in it (all synthetic, every page stamped SYNTHETIC)
- Ten UFGS-style PART 2 extracts written for this set. None of these sections is used by sets 1-8, the seeded set or red-team data:
  22 13 29 submersible sewage pumps, 22 47 00 drinking fountains and water coolers, 23 36 00 air terminal units,
  23 37 13 diffusers, registers and grilles, 23 57 00 HVAC heat exchangers, 23 72 00 air-to-air energy recovery,
  23 84 13 humidifiers, 26 09 23 lighting control devices, 26 24 16 panelboards, 26 29 13 enclosed controllers.
- Each spec has 20 requirements and contains:
  - general notes;
  - a design basis;
  - multi-requirement paragraphs (3, 3, 4 and 2 requirements);
  - a cross-reference clause;
  - a bracketed option clause with a project-selection paragraph;
  - a listing clause and two conditional clauses;
  - Table 2-1, with units in the parameter column and a footnote that overrides one value for the project;
  - a final Addendum No. 1 page that revises one clause.
- 30 submittals: 3 per section, 30 new invented makers marked "(fictional)". There are three new structures, 10 of each:
  - A: prose, a parameter table, clarifications, and a scanned certificate;
  - B: a scanned data sheet with units in the column headers, prose, a compliance matrix (sometimes claims "Comply" on a failing value), and notes;
  - C: cover, prose, a table, a scanned factory test report, and scanned notes with the addendum acknowledgement.
- Scanned pages: 40 of the 130 submittal pages (30.8%) are image-only. Each was rendered at 200 dpi, rotated 0.4-1.6 degrees, given gaussian noise, speckle and blur, and saved as JPEG. 166 gold rows cite a scanned page.
- New seed (930517), new values and makers; built programmatically, not perturbed from set 8.

## Counts (gold is complete: 200 requirements x 3 submittals)
- 600 rows: deviates 180, complies 350, missing 30, not_applicable 40.
- 120 compliant near-misses:

  | Near-miss kind | Rows |
  |---|---|
  | inclusive-limit equality | 38 |
  | strict just-under | 4 |
  | equivalent unit | 15 |
  | wrong-requirement distractor | 16 |
  | other-model footnote | 16 |
  | unselected bracket | 10 |
  | General Note 3 alternative | 10 |
  | equivalent listing | 8 |
  | relaxing addendum | 3 |

- Deviates by trap:

  | Trap | Rows |
  |---|---|
  | plain | 29 |
  | min_max | 23 |
  | unit | 23 |
  | table_vs_text | 24 |
  | submittal footnote | 24 |
  | general_note | 20 |
  | cross_reference | 10 |
  | spec_footnote | 10 |
  | unselected_option | 10 |
  | addendum | 7 |

- Mix:
  - Rows from paragraphs holding 2-4 requirements: 360/600 (60%).
  - Rows needing a one-hop cross reference, general note, addendum or option selection: 150/600 (25%), or 180/600 (30%) counting the table footnote.

## Checks before sealing
- Generator self-check: pdfplumber on text pages, and tesseract psm 3 at 300 dpi on scanned pages. Every quote was found exactly once on its stated page, and table cells are unique on their page. Renders or scans that failed were redone; no gold row was patched.
- Second extraction pass (check9.py, independent): pdftotext on text pages; on image pages, pdfimages plus tesseract psm 6, 4 and 11.
  - 0 failures over 150 pages: the stamp is on 150/150 pages, every spec quote is found, and all 570 submittal quotes are found.
  - 7 scanned-page quotes matched only fuzzily: at least 85% of their tokens, or a match with spaces removed, because OCR reads "lb" as "Ib" and drops some unit spaces.
  - No pair has both its spec and submittal quotes quote-matching another pair's. 27 spec-clause look-alike pairs were left in on purpose; the scorer separates them by submittal quote and similarity.
- Blind relabel by claude-opus-5-5 (one call per submittal; it saw only the annotation rules, the two PDFs and the requirement ids with their clauses; never gold):
  - Status agreed on 600/600 rows, quote on 570/570, page on 570/570.
  - 0 disagreements, so 0 adjudicated. Cost $2.73.
- Test unseal through heldout_seal.py (the gate allowed it: T6-pass.json is present and PROTOCOL-AMENDMENT-3.md is committed) matched the plaintext exactly (diff -r clean). The test copy, the plaintext and the generators were then deleted by exact path.

## Gate
- `scripts/run_benchmark.py --set heldout9` (tag T9g) and `heldout_seal.py --set heldout9 unseal` refuse unless both hold:
  - evidence/T6-pass.json exists;
  - evidence/PROTOCOL-AMENDMENT-3.md exists, is committed, and is unchanged since its commit.
- tests/test_heldout9_gate.py covers the gate without decrypting.
- Known limit: the current parser (pdfplumber + pypdfium2) has no OCR. Until the OCR path lands, rows on the 40 scanned pages are unreadable to SpecLock, which then fails closed.
- Report set 9 as internal synthetic confirmation, not field validation.
