# REVIEW SHEET (W39B) - fixed seed 39; flags = all 7 'deviates' + 18 random 'missing'; complies = 15 random
Auditor verdicts are mine (agent reading); owner column blank.

| id | pair | page (spec / sheet) | requirement | quote (spec) | model status | my verdict | reason | owner |
|---|---|---|---|---|---|---|---|---|
| f0 | p1-rtu-mo | p5/p8,p9 | 23 74 16-2.3-r30 | Minimum Connection Size: NPS 1. | deviates | TRUE | reads correctly vs submittal/spec | |
| f1 | p1-rtu-mo | p7/p8 | 23 74 16-2.3.E-r4 | 1) Fin Spacing: Maximum 12 fins per inch. | deviates | TRUE | reads correctly vs submittal/spec | |
| f2 | p1-rtu-mo | p7/p8 | 23 74 16-2.3.E-r13 | 2) Fin Spacing: Maximum 12 fins per inch. | deviates | TRUE | reads correctly vs submittal/spec | |
| f3 | p2-rtu-tarrant | p6/p2 | 23 74 16-2.4-r11 | a. Single-wall, galvanized-steel sheet. | deviates | TRUE | reads correctly vs submittal/spec | |
| f4 | p2-rtu-tarrant | p7/p6 | 23 74 16-2.5-r13 | Drives, Direct: Factory-mounted, direct drive. | deviates | TRUE | belt-driven evaporator fan vs spec direct drive: real | |
| f5 | p2-rtu-tarrant | p14/p4 | 23 74 16-2.16-r3 | 3. Comply with AHRI 270 for testing and rating sound performance for RTUs. | deviates | TRUE | AHRI 370 vs spec AHRI 270: real as written (spec may be an error) | |
| f6 | p3-switch-mo | p2/p4,p4 | 26 28 16-2.2-r1 | Type HD, Heavy Duty: | deviates | FALSE | spec 26 28 16 also has non-fusible switches (2.3); a non-fusible DH is not a clear deviation (600V vs spec 240V in 2.3.B not cited) | |
| f7 | p2-rtu-tarrant | p3/- | 23 74 16-2.1-r2 | B. NFPA Compliance: Comply with NFPA 90A for design, fabrication, and installation of RTUs and | missing | TRUE | reads correctly vs submittal/spec | |
| f8 | p2-rtu-tarrant | p5/- | 23 74 16-2.2-r38 | 2. Entering-Air Temperature: as scheduled. | missing | TRUE | no value in sheet; spec value is 'as scheduled' so weak flag | |
| f9 | p2-rtu-tarrant | p13/- | 23 74 16-2.13-r4 | 2. Application: Factory applied with adhesive and mechanical fasteners to the internal | missing | TRUE | reads correctly vs submittal/spec | |
| f10 | p1-rtu-mo | p4/- | 23 74 16-2.3-r7 | Materials: Injected polyurethane foam insulation. | missing | TRUE | foil-faced option only, foam not stated | |
| f11 | p1-rtu-mo | p10/- | 23 74 16-2.3.K-r9 | 3) Liner materials applied in this location to have airstream surface coated with | missing | TRUE | reads correctly vs submittal/spec | |
| f12 | p2-rtu-tarrant | p3/- | 23 74 16-2.1-r8 | 1. Design RTU supports to comply with wind performance requirements. | missing | TRUE | reads correctly vs submittal/spec | |
| f13 | p2-rtu-tarrant | p13/- | 23 74 16-2.14-r1 | A. Electric heater with integral thermostat maintains minimum 50 deg F (10 deg C) temperature in | missing | TRUE | reads correctly vs submittal/spec | |
| f14 | p5-doorhw-mo | p5/- | 08 71 00-2.3-r2 | Listed and labeled by a testing and inspecting agency acceptable to authorities having jurisdiction, for panic | missing | TRUE | ND is a cylindrical lock, no panic device submitted | |
| f15 | p1-rtu-mo | p3/- | 23 74 16-2.1-r3 | ASHRAE 62.1 Compliance: Applicable requirements in ASHRAE 62.1, Section 5 - "Systems and Equipment," and Secti | missing | TRUE | reads correctly vs submittal/spec | |
| f16 | p2-rtu-tarrant | p4/- | 23 74 16-2.2-r30 | 3. Entering-Air Dry-Bulb Temperature: as scheduled. | missing | TRUE | reads correctly vs submittal/spec | |
| f17 | p2-rtu-tarrant | p11/- | 23 74 16-2.10-r9 | Power Requirements (Modulating): Maximum 10 VA at 24 V ac or 8 W at 24 V dc. | missing | TRUE | reads correctly vs submittal/spec | |
| f18 | p1-rtu-mo | p9/- | 23 74 16-2.3.K-r1 | 1. Wind and Seismic Restraints: Metal brackets compatible with the curb and casing, | missing | TRUE | reads correctly vs submittal/spec | |
| f19 | p2-rtu-tarrant | p7/- | 23 74 16-2.5-r7 | Bracing: Steel angle or channel supports for mounting and supporting fan scroll, | missing | TRUE | reads correctly vs submittal/spec | |
| f20 | p1-rtu-mo | p6/- | 23 74 16-2.3.D-r4 | g. Shaft Lubrication Lines: Extended to a location outside the casing. | missing | TRUE | bearings are mentioned but lube lines are not; model reason wording slightly off | |
| f21 | p2-rtu-tarrant | p12/- | 23 74 16-2.12-r6 | a. Occupied Periods: Run fan continuously. | missing | TRUE | reads correctly vs submittal/spec | |
| f22 | p1-rtu-mo | p3/- | 23 74 16-2.1-r7 | Delegated Design: Engage a qualified professional engineer, to design mounting and restraints for RTUs, includ | missing | TRUE | reads correctly vs submittal/spec | |
| f23 | p1-rtu-mo | p7/- | 23 74 16-2.3.E-r18 | g. Ratings: Designed, tested, and rated in accordance with ASHRAE 33 and AHRI | missing | TRUE | reads correctly vs submittal/spec | |
| f24 | p2-rtu-tarrant | p14/- | 23 74 16-2.15-r10 | b. ASTM D2794 for minimum impact resistance of 100 in-lb (11.3 N-m). | missing | TRUE | reads correctly vs submittal/spec | |
| c0 | p2-rtu-tarrant | p9/p9 | 23 74 16-2.9-r5 | Fuel: Natural gas. | complies | TRUE | quote matches | |
| c1 | p2-rtu-tarrant | p13/p13 | 23 74 16-2.14-r8 | 1. Condensate overflow switch. | complies | TRUE | quote matches | |
| c2 | p1-rtu-mo | p7/p8 | 23 74 16-2.3.F-r1 | 1. Number of Refrigerant Circuits: One . | complies | TRUE | quote matches | |
| c3 | p2-rtu-tarrant | p13/p2,p13 | 23 74 16-2.14-r3 | C. Low-ambient kit using staged condenser fans for operation down to 35 deg F (1.7 deg C). | complies | TRUE | quote matches | |
| c4 | p2-rtu-tarrant | p7/p6 | 23 74 16-2.6.B-r1 | Tubes: Copper. | complies | TRUE | quote matches | |
| c5 | p1-rtu-mo | p7/p3 | 23 74 16-2.3.F-r5 | c. Refrigerant filter/dryer. | complies | TRUE | filter drier mentioned in text; weak evidence | |
| c6 | p5-doorhw-mo | p5/p3,p3 | 08 71 00-2.4-r3 | Cores shall be compatible with Best 7-pin small format interchangeable cores. | complies | TRUE | quote matches | |
| c7 | p1-rtu-mo | p6/p8 | 23 74 16-2.3.D-r8 | 3. Drives, Direct: Factory-mounted, direct drive. | complies | TRUE | quote matches | |
| c8 | p2-rtu-tarrant | p4/p6 | 23 74 16-2.2-r32 | 5. Refrigerant Type: R410A. | complies | TRUE | quote matches | |
| c9 | p2-rtu-tarrant | p4/p3 | 23 74 16-2.2-r12 | e. Hertz: 60. | complies | TRUE | quote matches | |
| c10 | p4-vav-mo | p5/p3 | 23 36 00-2.3-r20 | SCR controlled. | complies | TRUE | offered as option only; borderline | |
| c11 | p2-rtu-tarrant | p5/p1 | 23 74 16-2.3-r1 | A. AAON, Trane, Carrier, Lennox, and Daiken. | complies | TRUE | quote matches | |
| c12 | p1-rtu-mo | p10/p12 | 23 74 16-2.3.L-r2 | a. Smoke detector. | complies | TRUE | offered as option only; borderline | |
| c13 | p2-rtu-tarrant | p13/p12,p12 | 23 74 16-2.14-r2 | B. Duplex, 115-V, ground-fault-interrupter outlet with 15-A overcurrent protection. Include | complies | TRUE | quote matches | |
| c14 | p1-rtu-mo | p3/p6 | 23 74 16-2.1-r5 | ASHRAE/IES 90.1 Compliance: Applicable requirements in ASHRAE/IES 90.1, Section 6 - | complies | TRUE | 90.1-2019 stated, Section 6 not cited; borderline | |
