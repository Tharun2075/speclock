# Sealed set 8 (heldout8, tag T8g): seal record (Wave 20C)

Written 2026-12-05, at sealing time. SpecLock inference has never been run on set 8. Plan followed: build/ergo-w20/response.txt section 1 (Set 8 protocol).

## Bundle
- Archive: fable/sealed8/heldout8.tar.enc (1,054,752 B), outside the repo.
- Archive sha256: 76302e2722ee8740f2bd0745bc4368c23fdc161c7b0a3c4d76c9db7848b8ede4 (also fable/sealed8/heldout8.sha256; `heldout_seal.py --set heldout8 verify` = OK).
- Gold sha256 (plaintext heldout8/gold/gold.json, locked before sealing): 7a0f00bd8d7dfa6444ba4cc7523ae34d8c2c350c9ff53c3046b00692b20cebb7 (also fable/sealed8/gold.sha256 and evidence/T8g-gold.sha256).
- Contents: heldout8/{annotation-rules.md, gold/gold.json, docs/*.pdf} (8 spec PDFs + 24 submittal PDFs, 96 pages).
- Key: speclock-heldout8 (account chair), Bitwarden and keychain via secret-put, both match; never printed.
- Generator code hash (deleted after sealing): gen8.py sha256 caca98e03598ca8927b8af3d689b7520f04d7f7620bb113fdd4c3368f25df7a1; blind relabel script relabel.py 4160e9513aa2801660ae6a18f91c271d7c7d5305266b525cd895ab858cfae42b; annotation-rules.md 1b24fe74b55fdf0d36574a2496c0ae39aa8799ca21492e560709cd6d507f3c80.

## What is in it (all synthetic)
- Eight UFGS-style PART 2 extracts written for this set (not verbatim UFGS), sections not used by sets 1-7 or the seeded set:
  22 11 23 domestic water pumps, 22 33 00 electric domestic water heaters, 23 34 23 HVAC power ventilators,
  23 73 13 modular air-handling units, 23 82 39 unit heaters, 26 28 16 enclosed switches and breakers,
  26 43 13 surge protective devices, 26 52 13 emergency and exit lighting. Each has 20 one-obligation paragraphs,
  two of them variant paragraphs (2.3 / 2.4, "apply only where ... are provided").
- 24 submittals (3 per section, 24 new invented makers marked "(fictional)"), three new document structures, 8 each:
  A prose / data table / footnotes; B compliance schedule first / description / boxed clarifications;
  C bullet description / compliance matrix with spec references / remarks / certification page (4 pages).
- New seed (880213), new values; programmatic injection, not paraphrases of set 7.

## Counts (gold is complete: 160 requirements x 3 submittals)
- 480 rows: deviates 168, complies 204, missing 36, not_applicable 72 (408 pair rows without n/a).
- Deviates by trap kind: plain 33, unit 33, min_max 34, footnote 34, table_vs_text 34.
- Look-alike controls (complies rows built like traps): unit 12, min_max 12, footnote 12, table_vs_text 12 (48).
- Bracketed [a][b] rows: 60 (33 complies with a listed option, 21 deviate with option_matched "none", 6 not applicable);
  bracket deviates by trap: plain 5, table_vs_text 6, footnote 10.

## Checks before sealing
- Generator self-check (pdfplumber) and a second pass with pdftotext: spec quotes 160/160 and submittal quotes 372/372 on the stated page; table-cell quotes unique on their page; SYNTHETIC stamp on 96/96 pages.
- Blind relabel by claude-opus-5-5 (one call per submittal; saw only the decision rules, spec text and submittal text; never gold): agreed on 480/480 rows.
- Test unseal through heldout_seal.py matched the plaintext exactly (diff -r clean); the test copy and all plaintext were deleted by exact path.

## Gate
- `scripts/run_benchmark.py --set heldout8` (tag T8g) and `heldout_seal.py --set heldout8 unseal` refuse unless
  evidence/T6-pass.json exists AND evidence/PROTOCOL-AMENDMENT-2.md exists, is committed and is unchanged since its commit.
  Checked at seal time: both refuse (amendment absent). tests/test_heldout8_gate.py covers the gate without decrypting.
- Report set 8 as internal synthetic confirmation, not field validation.
