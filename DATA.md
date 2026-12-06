# Data sources

Every file SpecLock reads in tests and demos is listed here. Nothing is invented without a
label: real documents are public downloads, and everything made up is marked
**SYNTHETIC SAMPLE** on every page. `make T14` (`scripts/check_data_manifest.py`) checks this.

## 1. Real public documents (downloaded, never committed)

`make data` runs `data/fetch.sh`, which downloads each file from the URL below into
`data/downloads/` (git-ignored) and checks its sha256 against `data/manifest.yaml`.
All were fetched and checked on **2026-12-04**.

| id | what | publisher / host | licence | split | pages |
|---|---|---|---|---|---|
| [ufgs-26-23-00](https://www.wbdg.org/FFC/DOD/UFGS/UFGS%2026%2023%2000.pdf) | UFGS 26 23 00 Low-Voltage Switchgear | WBDG / US DoD (USACE, NAVFAC, AFCEC) | US Government work, public domain | dev | 40 |
| [ufgs-26-33-53](https://www.wbdg.org/FFC/DOD/UFGS/UFGS%2026%2033%2053.pdf) | UFGS 26 33 53 Static Uninterruptible Power Supply (UPS) | WBDG / US DoD | US Government work, public domain | dev | 66 |
| [ufgs-23-64-26](https://www.wbdg.org/FFC/DOD/UFGS/UFGS%2023%2064%2026.pdf) | UFGS 23 64 26 Chilled, Chilled-Hot, and Condenser Water Piping Systems | WBDG / US DoD | US Government work, public domain | heldout | 51 |
| [ufgs-26-24-13](https://www.wbdg.org/FFC/DOD/UFGS/UFGS%2026%2024%2013.pdf) | UFGS 26 24 13 Switchboards | WBDG / US DoD | US Government work, public domain | heldout | 36 |
| [eaton-magnum-ds-pa01901001e](https://eatonarabia.com/wp-content/uploads/2022/01/low-voltage-switchgear-pa01901001e.pdf) | Eaton Magnum DS low-voltage switchgear technical data (PA01901001E) | Eaton (copy hosted by eatonarabia.com) | manufacturer copyright; public download; not redistributed | dev | 2 |
| [siemens-sivacon-s8plus-catalog](https://assets.new.siemens.com/siemens/assets/api/uuid:397b8ff6-cf9c-470b-a536-1de5508154d7/sids-b10031-01wssivacons8pluso2edeenus-144.pdf) | Siemens SIVACON S8plus low-voltage switchboard catalog | Siemens | manufacturer copyright; public download; not redistributed | heldout | 142 |
| [eaton-93pm-208-60kw-cutsheet](https://globalpwr.com/wp-content/uploads/cut-sheets/gps-eaton-93pm-208-60-kw-ups.pdf) | Eaton 93PM 208 V 60 kW UPS cut sheet (reseller copy) | Eaton (copy hosted by GlobalPWR) | manufacturer copyright; public download; not redistributed | dev | 2 |
| [vertiv-exl-s1-sl-26092](https://www.vertiv.com/globalassets/products/critical-power/uninterruptible-power-supplies-ups/liebert-exl-s1-site-planning-data-1000-1200kva-sl-26092.pdf) | Vertiv Liebert EXL S1 1000-1200 kVA site planning data (SL-26092) | Vertiv | manufacturer copyright; public download; not redistributed | dev | 3 |
| [trane-rtac-140-500-prc006](https://www.genemco.com/cdn/shop/files/rtac140tr.pdf) | Trane Series R RTAC 140-500 ton air-cooled chiller catalog (RLC-PRC006T-EN) | Trane (copy hosted by genemco.com) | manufacturer copyright; public download; not redistributed | dev | 80 |
| [trane-rthd-prc020m](https://elibrary.tranetechnologies.com/public/commercial-hvac/Literature/Product%20Catalog/RLC-PRC020M-EN_06012025.pdf) | Trane Series R RTHD 150-430 ton water-cooled chiller catalog (RLC-PRC020M-EN) | Trane Technologies | manufacturer copyright; public download; not redistributed | heldout | 40 |
| [ufgs-26-29-23](https://www.wbdg.org/FFC/DOD/UFGS/UFGS%2026%2029%2023.pdf) | UFGS 26 29 23 Variable Frequency Drive Systems Under 600 Volts | WBDG / US DoD | US Government work, public domain | heldout3 | sealed |
| [yaskawa-hv600-fl](https://www.yaskawa.com/delegate/getAttachment?documentId=FL.HV600.01&cmd=documents&documentName=FL.HV600.01.pdf) | Yaskawa HV600 HVAC drive flyer (FL.HV600.01) | Yaskawa | manufacturer copyright; public download; not redistributed | heldout3 (product facts only) | 2 |
| [yaskawa-fp605-fl](https://www.yaskawa.com/delegate/getAttachment?documentId=FL.FP605.01&cmd=documents&documentName=FL.FP605.01.pdf) | Yaskawa FP605 fan and pump drive flyer (FL.FP605.01) | Yaskawa | manufacturer copyright; public download; not redistributed | heldout3 (product facts only) | 2 |
| [ufgs-26-36-23](https://www.wbdg.org/FFC/DOD/UFGS/UFGS%2026%2036%2023.pdf) | UFGS 26 36 23 Automatic Transfer Switches | WBDG / US DoD | US Government work, public domain | heldout4 | sealed |
| [ufgs-23-21-23](https://www.wbdg.org/FFC/DOD/UFGS/UFGS%2023%2021%2023.pdf) | UFGS 23 21 23 Hydronic Pumps | WBDG / US DoD | US Government work, public domain | heldout4 | sealed |
| [ufgs-23-64-10](https://www.wbdg.org/FFC/DOD/UFGS/UFGS%2023%2064%2010.pdf) | UFGS 23 64 10 Water Chillers, Vapor Compression Type | WBDG / US DoD | US Government work, public domain | heldout4 | sealed |
| [ufgs-26-32-15](https://www.wbdg.org/FFC/DOD/UFGS/UFGS%2026%2032%2015.pdf) | UFGS 26 32 15 Diesel-Generator Set Stationary | WBDG / US DoD | US Government work, public domain | heldout4 | sealed |
| [asco-7000](https://www.globalpwr.com/wp-content/uploads/cut-sheets/gps-asco-7000-series-brochure.pdf) | ASCO 7000 Series transfer switch brochure (distributor copy) | ASCO | manufacturer copyright; public download; not redistributed | heldout4 (product facts only) | - |
| [generac-ats](https://www.generac.com/globalassets/products/residential/transfer-switches/automatic-transfer-switches/spec-sheets/2026-spec-sheets/a0010611345-1.pdf) | Generac automatic transfer switch spec sheet | Generac | manufacturer copyright; public download; not redistributed | heldout4 (product facts only) | - |
| [grundfos-nb-nk](https://api.grundfos.com/literature/Grundfosliterature-3050701.pdf) | Grundfos NB/NK end-suction pump data booklet | Grundfos | manufacturer copyright; public download; not redistributed | heldout4 (product facts only) | - |
| [armstrong-4300](https://armstrongfluidtechnology.com/~/media/documents/specifications/submittal-data/4300-vertical-in-line-vil-single-pumps/43-544_4300_5x5x13_60hz_submittal.pdf) | Armstrong Series 4300 vertical in-line pump submittal | Armstrong Fluid Technology | manufacturer copyright; public download; not redistributed | heldout4 (product facts only) | - |
| [carrier-30xa](https://www.shareddocs.com/hvac/docs/1005/public/04/30xa-22pd.pdf) | Carrier AquaForce 30XA product data | Carrier | manufacturer copyright; public download; not redistributed | heldout4 (product facts only) | - |
| [daikin-cat626](https://tahoeweb.daikinapplied.com/api/general/DownloadDocumentByName/media/CAT626.pdf) | Daikin Applied chiller catalog CAT626 | Daikin Applied | manufacturer copyright; public download; not redistributed | heldout4 (product facts only) | - |
| [cummins-c500](https://www.cummins.com/sites/default/files/2024-06/NAS-6211-EN.pdf) | Cummins C500 D5e diesel generator set spec sheet | Cummins | manufacturer copyright; public download; not redistributed | heldout4 (product facts only) | - |
| [cat-c15](https://www.warrencat.com/new/power-systems/electric-power/diesel-generator-sets/c15-generator-set-1/) | Caterpillar C15 diesel generator set (dealer page) | Caterpillar | manufacturer copyright; public download; not redistributed | heldout4 (product facts only) | - |
| [ufgs-23-52-00](https://www.wbdg.org/FFC/DOD/UFGS/UFGS%2023%2052%2000.pdf) | UFGS 23 52 00 Heating Boilers | WBDG / US DoD | US Government work, public domain | heldout5 | sealed |
| [ufgs-23-65-00](https://www.wbdg.org/FFC/DOD/UFGS/UFGS%2023%2065%2000.pdf) | UFGS 23 65 00 Cooling Towers | WBDG / US DoD | US Government work, public domain | heldout5 | sealed |
| [ufgs-26-56-00](https://www.wbdg.org/FFC/DOD/UFGS/UFGS%2026%2056%2000.pdf) | UFGS 26 56 00 Exterior Lighting | WBDG / US DoD | US Government work, public domain | heldout5 | sealed |
| [ufgs-23-81-00](https://www.wbdg.org/FFC/DOD/UFGS/UFGS%2023%2081%2000.pdf) | UFGS 23 81 00 Decentralized Unitary HVAC Equipment | WBDG / US DoD | US Government work, public domain | heldout5 | sealed |
| [cleaver-brooks-cbex](https://www.rfmacdonald.com/wp-content/themes/skt-naturo-pro/pdf/CB-8436%20CBEX%20Brochure_2017.pdf) | Cleaver-Brooks CBEX boiler brochure (distributor copy) | Cleaver-Brooks | manufacturer copyright; public download; not redistributed | heldout5 (product facts only) | - |
| [lochinvar-crest](https://assets.lochinvar.com/damroot/Original/10014/FBD-Sub-04.pdf) | Lochinvar Crest boiler submittal | Lochinvar | manufacturer copyright; public download; not redistributed | heldout5 (product facts only) | - |
| [bac-s3000](https://baltimoreaircoil.com/download_api_endpoint/536/b8_ct_s3000_20150914.pdf) | BAC Series 3000 cooling tower product data | Baltimore Aircoil | manufacturer copyright; public download; not redistributed | heldout5 (product facts only) | - |
| [evapco-at](https://www.evapco.com/sites/evapco.com/files/2018-05/AT-UT-USS-Engineering-Data-2018-4.pdf) | EVAPCO AT/UT/USS cooling tower engineering data | EVAPCO | manufacturer copyright; public download; not redistributed | heldout5 (product facts only) | - |
| [cree-osq](https://d105v96d69x09d.cloudfront.net/wp-content/uploads/ADLT-Cree-Lighting-OSQ-Spec-Sheet.pdf) | Cree Lighting OSQ area luminaire spec sheet | Cree Lighting | manufacturer copyright; public download; not redistributed | heldout5 (product facts only) | - |
| [lithonia-dsx0](https://s3.amazonaws.com/iworq-upload/PLAINFIELD/700/7fa45d8c620e85eb5bc892865d2cf50d_light_specs.pdf) | Lithonia D-Series DSX0 spec sheet (municipal copy) | Acuity Brands / Lithonia | manufacturer copyright; public download; not redistributed | heldout5 (product facts only) | - |
| [lennox-lht](https://www.lennox.com/dA/3cd23fee93/ehb_lht_bbox_a2l_2510.pdf) | Lennox LHT packaged heat pump engineering handbook | Lennox | manufacturer copyright; public download; not redistributed | heldout5 (product facts only) | - |
| [rheem-renaissance](https://files.rheem.com/blobazrheem/wp-content/uploads/sites/2/Brochure_Rh_renaissance.pdf) | Rheem Renaissance rooftop unit brochure | Rheem | manufacturer copyright; public download; not redistributed | heldout5 (product facts only) | - |
| [ufgs-21-30-00](https://www.wbdg.org/FFC/DOD/UFGS/UFGS%2021%2030%2000.pdf) | UFGS 21 30 00 Fire Pumps | WBDG / US DoD | US Government work, public domain | heldout6 | sealed |
| [ufgs-26-51-00](https://www.wbdg.org/FFC/DOD/UFGS/UFGS%2026%2051%2000.pdf) | UFGS 26 51 00 Interior Lighting | WBDG / US DoD | US Government work, public domain | heldout6 | sealed |
| [ufgs-26-11-16](https://www.wbdg.org/FFC/DOD/UFGS/UFGS%2026%2011%2016.pdf) | UFGS 26 11 16 Secondary Unit Substations | WBDG / US DoD | US Government work, public domain | heldout6 | sealed |
| [ufgs-21-13-13](https://www.wbdg.org/FFC/DOD/UFGS/UFGS%2021%2013%2013.pdf) | UFGS 21 13 13 Wet Pipe Sprinkler Systems, Fire Protection | WBDG / US DoD | US Government work, public domain | heldout6 | sealed |
| [ufgs-23-30-00](https://www.wbdg.org/FFC/DOD/UFGS/UFGS%2023%2030%2000.pdf) | UFGS 23 30 00 HVAC Air Distribution | WBDG / US DoD | US Government work, public domain | heldout6 | sealed |
| [ufgs-21-13-18](https://www.wbdg.org/FFC/DOD/UFGS/UFGS%2021%2013%2018.pdf) | UFGS 21 13 18 Preaction and Deluge Sprinkler Systems, Fire Protection | WBDG / US DoD | US Government work, public domain | heldout7 | sealed |
| [ufgs-26-41-00](https://www.wbdg.org/FFC/DOD/UFGS/UFGS%2026%2041%2000.pdf) | UFGS 26 41 00 Lightning Protection System | WBDG / US DoD | US Government work, public domain | heldout7 | sealed |
| [ufgs-26-27-13.10-30](https://www.wbdg.org/FFC/DOD/UFGS/UFGS%2026%2027%2013.10%2030.pdf) | UFGS 26 27 13.10 30 Electric Meters | WBDG / US DoD | US Government work, public domain | heldout7 | sealed |
| [ufgs-26-12-21](https://www.wbdg.org/FFC/DOD/UFGS/UFGS%2026%2012%2021.pdf) | UFGS 26 12 21 Single-Phase Pad-Mounted Transformers | WBDG / US DoD | US Government work, public domain | heldout7 | sealed |
| [ufgs-28-31-76](https://www.wbdg.org/FFC/DOD/UFGS/UFGS%2028%2031%2076.pdf) | UFGS 28 31 76 Interior Fire Alarm and Mass Notification System | WBDG / US DoD | US Government work, public domain | heldout7 | sealed |

- UFGS sections are US Government works (public domain) published on WBDG.
- Manufacturer datasheets are copyrighted. We link to them and never redistribute them.
  Three are copies hosted by a distributor or regional site, not the maker's own site:
  Eaton Magnum DS (eatonarabia.com), Eaton 93PM (globalpwr.com) and Trane RTAC (genemco.com).
  The content is the maker's published sheet, but a host can move or change it. If a sha256
  check fails, fetch.sh warns and does not stop.
- Split: `dev` files were used while building the PDF reader. `heldout` files were opened
  only by `scripts/parser_kill.py` (see `evidence/parser-kill.json`). UFGS 23 64 26 is
  held out from the parser and is also one of the three benchmark sections. Its gold list
  comes from `pdftotext`, not from our reader (see section 3).
- Held-out set 3 (Wave 8, fetched 2026-12-04) uses only the three `heldout3` rows above, none
  used by any earlier set. Its two submittals are synthetic (invented makers, marked SYNTHETIC);
  their product lines (power range, enclosure, 24 VDC input) are adapted from the two Yaskawa
  flyers, and the planted deviations and clean rows are written by us against UFGS 26 29 23.
  Gold: 16 requirements, 20 pair rows (7 deviates, 10 complies, 3 missing). The set is sealed
  with `scripts/heldout_seal.py --set heldout3`; the plaintext and generator were deleted after sealing.
- Held-out set 4 (Wave 12B, built 2026-12-04) uses only the twelve `heldout4` rows above, none
  used by any earlier set (8 makers, none from set 3 or the seeded set). Its eight submittals
  (two per UFGS section, 3 pages each) are synthetic: invented makers, stamped SYNTHETIC on
  every page. Product facts are adapted from the maker sheets; the planted deviations are evenly
  split over four traps (table contradicts text, min vs max, footnote exclusion, unit trap), with
  matching complies rows. Gold: 75 requirements, 96 pair rows (40 deviates, 48 complies, 8 missing),
  each with page and exact quote. An independent model pass found 184/184 quotes on their pages
  and agreed with 96/96 labels. Sealed with `scripts/heldout_seal.py --set heldout4`
  (key in Bitwarden/keychain `speclock-heldout4`); the plaintext and generator were deleted.
  The Cummins 60 Hz ratings came from search listings, not the downloaded sheet.
- Held-out set 5 (Wave 13B, built 2026-12-04) uses only the twelve `heldout5` rows above, none
  used by any earlier set (8 makers, none from sets 1-4 or the seeded set). Spec scopes are verbatim
  PART 2 page cuts of the four UFGS sections; the eight submittals (two per section, 3 pages each)
  are synthetic: invented makers, stamped SYNTHETIC on every page, product facts adapted from the
  maker sheets. Gold is COMPLETE: every one of the 132 requirements has a status for both
  submittals (264 rows: 135 complies, 47 deviates, 16 missing, 66 not applicable; 198 pair rows).
  Deviations cover four traps (table contradicts text, min vs max, footnote exclusion, unit) plus
  plain ones. Policy: bracketed spec options are read as the first option; a blank "per schedule"
  value or a requirement for another product type is not applicable. An independent second pass
  re-read every quote with its own pdftotext: 577/577 on the stated page (568 in default mode,
  9 list-marker splits found only with -layout). A different model relabelled every row blind and
  agreed on 232/264; of the 32 disagreements, 26 were not-applicable policy rows and 5 were kept
  on reading; 1 was a real gold error (a missing row that was a min/max deviation) and was fixed.
  Sealed with `scripts/heldout_seal.py --set heldout5` (key in Bitwarden/keychain
  `speclock-heldout5`); the plaintext and generators were deleted. Score it with
  `scripts/score_protocol.py`.
- Held-out set 6 (Wave 14B, built 2026-12-04) uses only the five `heldout6` rows above, none
  used by any earlier set. Spec scopes are verbatim two-page PART 2 cuts (fire pumps pp. 16-17,
  interior lighting pp. 34-35, unit substations pp. 18-19, wet-pipe sprinklers pp. 24-25, HVAC air
  distribution pp. 62-63). The ten submittals (two per section, 3-4 pages: prose, data table,
  notes) are synthetic: makers, models and values are all invented and marked "(fictional)", no
  maker sheet was used, and every page is stamped SYNTHETIC. Gold is COMPLETE: every one of the
  251 requirements has a status for both submittals of its section (502 rows: 172 complies,
  70 deviates, 13 missing, 247 not applicable; 255 pair rows). Deviates by trap: table_vs_text 14,
  min_max 13, footnote 13, unit 14, plain 16; 20 complies rows are built to look like traps.
  Same policy as set 5. An independent second pass re-read every quote with its own pdftotext:
  493/493 on the stated page in default mode. A different model relabelled every row blind and
  agreed on 486/502; of the 16 disagreements, 11 were kept on reading (7 not-applicable or bracket-option policy rows,
  two look-alikes, one unit trap, one wrong-standard deviation) and 5 were real gold errors
  (4 missing rows the submittal does cover, 1 conditional rule that does not apply) and were fixed.
  Sealed with `scripts/heldout_seal.py --set heldout6` (key in Bitwarden/keychain
  `speclock-heldout6`); the plaintext and generators were deleted. Score it with
  `scripts/score_protocol.py`; run tag T7f.
- Held-out set 7 (Wave 17B, built 2026-12-05) uses only the five `heldout7` rows above, none
  used by any earlier set. Spec scopes are verbatim two-page PART 2 cuts. The ten submittals (two
  per section, 3 pages: prose, data table, notes) are synthetic, with invented makers, models and
  values, and every page is stamped SYNTHETIC. Gold is COMPLETE at clause level: every one of the
  160 requirements has a status for both submittals of its section (320 rows: 144 complies,
  70 deviates, 13 missing, 93 not applicable). Deviates by trap: plain, unit, min_max, footnote and
  table_vs_text 14 each; 20 complies rows are built to look like traps; 26 rows test bracketed
  [a][b] option lists (11 match, 7 outside the list, 8 not applicable). The annotation rules ship
  inside the sealed bundle (`annotation-rules.md`). Every quote sits at top level and in `sources`.
  A second pass re-read every quote with its own pdftotext: 372/372 on the stated page. A different
  model relabelled every row blind and agreed on 312/320; 2 were real gold errors and were fixed,
  6 were kept on reading. Sealed with `scripts/heldout_seal.py --set heldout7` (key in
  Bitwarden/keychain `speclock-heldout7`); the plaintext and generators were deleted. Score it
  with `scripts/run_benchmark.py --set heldout7`; run tag T7g.
- Held-out set 8 (Wave 20C, built 2026-12-05) is fully synthetic and uses no downloaded document: eight
  UFGS-style PART 2 extracts written for the set (22 11 23, 22 33 00, 23 34 23, 23 73 13, 23 82 39, 26 28 16,
  26 43 13, 26 52 13; none used by an earlier set) and 24 submittals (3 per section, invented makers marked
  "(fictional)", three document structures), every page stamped SYNTHETIC. Deviations are injected by a seeded
  generator. Gold is COMPLETE: 160 requirements x 3 submittals = 480 rows (168 deviates, 204 complies, 36 missing,
  72 not applicable). Deviates by trap: plain 33, unit 33, min_max 34, footnote 34, table_vs_text 34; 48 complies
  rows are look-alike controls; 60 rows test bracketed [a][b] options. Quotes: 160/160 spec and 372/372 submittal
  found on the stated page by a second pdftotext pass; a blind relabel by a different model agreed on 480/480.
  Sealed with `scripts/heldout_seal.py --set heldout8` (key `speclock-heldout8`) before any inference; gold and
  archive hashes in `evidence/T8g-seal.md`; plaintext and generator deleted. Score it with
  `scripts/run_benchmark.py --set heldout8` (tag T8g), which also needs `evidence/PROTOCOL-AMENDMENT-2.md` committed.
- Held-out set 9 (Wave 23C, built 2026-12-05; the sole clean confirmatory set) is fully synthetic and uses no downloaded
  document. It has ten UFGS-style PART 2 extracts written for the set: 22 13 29, 22 47 00, 23 36 00, 23 37 13, 23 57 00,
  23 72 00, 23 84 13, 26 09 23, 26 24 16 and 26 29 13. None was used by an earlier set.
  - Spec content: general notes, multi-requirement paragraphs, one-hop cross references, bracket options with a
    selection paragraph, table footnotes and an addendum.
  - 30 submittals: invented makers marked "(fictional)", three structures, every page stamped SYNTHETIC.
    40 of the 130 submittal pages are image-only scans with rotation and noise.
  - Gold is COMPLETE: 600 rows (180 deviates, 350 complies of which 120 are near-misses, 30 missing,
    40 not applicable). 60% of rows come from multi-requirement paragraphs; 25% need a cross reference, general note,
    addendum or option selection.
  - Checks: a second extraction pass (pdftotext plus tesseract) found every quote. A blind claude-opus-5-5 relabel
    agreed on 600/600 rows.
  - Sealed with `scripts/heldout_seal.py --set heldout9` (key `speclock-heldout9`) before any inference. Hashes are in
    `evidence/T9g-seal.md`. The plaintext and generator were deleted.
  - Score it with `scripts/run_benchmark.py --set heldout9` (tag T9g), which also needs
    `evidence/PROTOCOL-AMENDMENT-3.md` committed and unchanged.

## 2. Synthetic bid packages (committed, invented)

`data/synthetic/bids/` holds 4 packages (switchgear, UPS, HVAC piping, pad-mounted transformer) with 2, 3, 4 and 4 bids.
These are made by `scripts/make_synthetic_bids.py` (`make synthetic-bids`). All companies, people
and prices are invented, and every company name carries "(fictional)". No real vendor or model
number appears. Every page says "SYNTHETIC SAMPLE - prices invented for testing".
`gold.json` in each package lists the line items, the corrected totals and the seeded traps:
one exclusion hidden in a price-page footnote, one in a cover letter, an arithmetic error,
two missing line items and a lead-time breach. The transformer package adds a rating below the
requirement, a rating left unstated (`expect: "unsure"`), a stated total that does not equal its
line items, and one clean control bid (`control: true`). The scorer counts a control left
unflagged as a true negative, not as a trap; bid-trap recall is over the non-control traps, and a
trap only matches predictions citing its own bid file. Extraction precision counts only
predictions that cite a page carrying gold labels.

## 3. Seeded benchmark (committed)

- `data/benchmark/seeded/requirements/`: gold requirement lists for UFGS 26 23 00, 26 33 53
  and 23 64 26, drafted by `scripts/build_gold_requirements.py` from `pdftotext -layout` and
  hand-checked on three pages. The method and limits are in `HANDCHECK.md`.
- `data/benchmark/seeded/submittals/`: synthetic submittals from fictional makers, 2 per
  section, with seeded deviations against requirement ids from those lists.
  These are made by `scripts/make_seeded_submittals.py`. Every page says SYNTHETIC SAMPLE.
  `gold.json` gives complies / deviates / missing per requirement, with page and quote.
- `data/benchmark/parser_kill/handcount.json`: hand counts on held-out pages for the parser
  kill test.

## 4. Red-team fixtures (committed, invented)

- `data/redteam/<case>/`: 7 synthetic red-team cases (commit f88f5d9, WP8), each with its own
  `gold.json`: `addendum-recompute`, `concurrent-review-edits` (events.json, no PDF),
  `footnote-cover-exclusion`, `missing-two-hop`, `prompt-injection`, `rev-b-retires-rev-a`,
  `voltage-vs-rating`. Fictional makers; every PDF page says SYNTHETIC SAMPLE (checked by T14).
  They test guardrails, not accuracy, and are never pooled with any benchmark set.
