# R-CL875-1 — which GICS names should the Sharia screen's GICS leg exclude, now the vendor serves the 2023 structure?

*Session A11, 2026-12-02. F218-GICS-MAP-VINTAGE, row CL-875 (vault `05-build/open-items.md`, the CL-875 row; ruling column **YES**: "adding the 2023 Financial Services keys changes what the screen excludes, which is the screen owner's"). Found by CL-760's known-case set (`research/R-CL760-screen-known-cases.md` sections 7 to 13, build 37e8215f). Dispatched RESEARCH ONLY to station 3 (ruling-blocked); this note is the four-step ask, and by Hussain's standing rule (a ruling never parks a build) the recommendation may then be built PROVISIONAL with the switch his.*

**Four-step: step 1 of 4**

## 1. Step 1 — each option broken alone on our stores

**The defect, with its file and quote (R4 form).** `adaptive_apex/compliance/ratio_screen.py`, `GIC_EXCLUSIONS` carries `"Thrifts & Mortgage Finance": "conventional finance"` and `"Diversified Financial Services": "conventional finance"`, and `gic_exclusion` returns `{"excluded": False, ...}` for any name not on the map: *"not on the exclusion list"*. Under the March 2023 GICS revision the industry is named "Financial Services", so three of its sub-industries match no key. The pinned misses are `tests/test_instrument_screening.py` `KNOWN_GICS_MISSES` (*"CL-875: no key matches the 2023 name"*).

**Routing (R4), stopped at step 4.** Step 1, our cached data: the vendor serves 2023 names (CL-760 section 9; below). Step 2, the docstring: *"Absent code -> UNMEASURED (None), never clean."* That covers an ABSENT code, not an UNKNOWN one. Step 3, the provenance: the map's comment says *"Names are GICS's own"*, with no vintage named. Step 4, the consumer: `scripts/fetch_fundamentals.py` calls `ratio_report`, which writes `data/compliance/ratio_screen_report.json`. Nothing admits on it (`equity_screen.py` line 63: *"ratio screens remain the certifying board's until B1 lands"*). The defect survives the routing; its exposure is nil today and becomes live at B1.

**Measured on this tree, 2026-12-02** (derived from data; `research/measure_r_cl875_1_options.py`, read-only over the live root's `data/cache/fundamentals/`, fetched 2026-09-18):
- 60 instrument files, all 60 carry the four vendor GICS names (`GicSector`, `GicGroup`, `GicIndustry`, `GicSubIndustry`), 30 distinct tuples. **No 8-digit GICS code is carried**: the payload's GICS-like keys are exactly those four plus `Sector` and `Industry`.
- **0 of the 60 are Financials.** No cached instrument reaches the gap; every option below excludes 0 of the 60, and the shipped function matches the o0 map on all 30 tuples.
- The cache is 2023-vintage beyond Financials too: `Construction Machinery & Heavy Transportation Equipment` and `Consumer Staples Merchandise Retail` are 2023 names (to be confirmed against the change list in step 2).
- The TABLE's own posture on the payment processors: `equity_screen.py` `("V.US", "US", "payments", "LOOK", "payment network, not a lender — boards split on interchange mechanics")`, and MA `"as V"`.

**The probe rows** (the same script; True = excluded):

| probe (industry / sub-industry) | o0 shipped | o1 | o2 |
|---|---|---|---|
| 2023 Financial Services / Commercial & Residential Mortgage Finance | **False** | True | True |
| 2023 Financial Services / Specialized Finance | **False** | True | True |
| 2023 Financial Services / Multi-Sector Holdings | **False** | True | True |
| 2023 Financial Services / Diversified Financial Services | True | True | True |
| 2023 Financial Services / Transaction & Payment Processing Services (V, MA) | False | **True** | False |
| pre-2023 Thrifts & Mortgage Finance | True | True | True |
| pre-2023 Diversified Financial Services / Other Diversified Financial Services | True | True | True |
| pre-2023 Diversified Financial Services / Multi-Sector Holdings | True | True | True |
| pre-2023 IT Services / Data Processing & Outsourced Services (V, MA) | False | False | False |
| an unknown name under Financial Services | **False** | True | **False** |

### Option o0 — leave the map; the misses stay declared

- **What it does:** nothing. The misses stay pinned as known misses.
- **Break, on the stores:** the exposure is nil today (0 Financials cached, report-only path). It is not nil at B1, when this leg is meant to replace the index board's word: a mortgage lender, a specialized-finance company or a multi-sector holding company would then read clean.
- **Breaks:** it leaves conventional finance admissible on the leg meant to certify, and leaves the next rename equally silent.

### Option o1 — add the industry key "Financial Services"

- **What it does:** every sub-industry under the 2023 Financial Services industry is excluded.
- **Break, on the stores:** it also excludes Transaction & Payment Processing Services, the 2023 home of V and MA, which the TABLE holds at LOOK because the boards split. Before 2023 they sat in IT, where no key reached them. So o1 does not restore the old coverage; it widens it onto a case the owner left open.
- **Breaks:** it re-opens a settled posture (V, MA LOOK) as a side effect of a rename fix. It does catch an unknown future sub-industry under that industry, but only there.

### Option o2 — vintage parity: add the 2023 sub-industry names whose pre-2023 parent was excluded

- **What it does:** adds `Commercial & Residential Mortgage Finance`, `Specialized Finance` and `Multi-Sector Holdings` as sub-industry keys. Every name excluded under the pre-2023 map stays excluded under its 2023 name, and nothing clean before becomes excluded. The old keys stay, because a vendor may still serve old-vintage rows.
- **Break, on the stores:** it excludes exactly what the old map excluded; V and MA stay clean on this leg, as before. Whether "Multi-Sector Holdings" (a holding company) is conventional finance is the OLD map's answer carried forward, not a new judgement, and the owner may want it otherwise. Step 2 must confirm from the change list that these three are the whole set (no other excluded pre-2023 code moved or was renamed).
- **Breaks (open):** like o0, an unknown future name still reads clean.

### Option o3 — key the map on 8-digit GICS codes, not names

- **What it does:** codes are the standard's stable identifiers; renames do not change an unchanged code.
- **Break, on the stores:** the vendor payload carries no code (measured above: names only). o3 would need a name-to-code crosswalk per vintage, which is o2's table in another form, plus a new vendor field we do not have.
- **Breaks:** not buildable on our data. Dropped unless step 2 finds the vendor serves codes elsewhere.

### Option o4 — closed world: a name the screen does not know reads UNMEASURED, never clean

- **What it does:** the leg carries the full list of GICS sub-industry names it has a verdict for (excluded with a category, or known clean). A name outside that list returns `excluded: None` with a basis naming the unknown name, the same fail-closed reading the docstring already gives an absent code.
- **Break, on the stores:** all 30 cached tuples must be known, or o4 would turn today's 60 clean reports into UNMEASURED: the list must be complete for the vintage served. It needs the full sub-industry list as a sourced constant (step 2), and old-vintage names too if a vendor serves mixed vintages.
- **What it does that the check does not require (R3):** the check (`KNOWN_GICS_MISSES`) asks only that three names read excluded. o4 makes the NEXT rename read UNMEASURED instead of clean, which no key addition can do.

**Lean after step 1:** o2 for the coverage (parity, no posture re-opened) with o4 for the mechanism (the gap is an open-world default, not three missing keys). o1 re-opens V and MA; o3 is not buildable on our data. Step 2 must verify the 2023 change list in full text, read one source the other way, and supply the full sub-industry list o4 needs.

**Four-step: step 2 of 4**

## 2. Step 2 — the sources, read in full text and graded

**How each was read.** Each document was fetched on 2026-12-02 as its PDF, and the text was extracted locally with `pypdf` 6.16.1 (no summariser between the document and the quote). Every quote below was found as a string in that extracted text. The PDFs are not committed: they are the owners' copyright. Their sha256 prefixes identify the bytes read: S1 `5ff9c8cd300f7259`, S4 `d66cfdf808872211`, S6 `e036a550f1c8c710`. The research leg's earlier quotes, which went through a summariser, are superseded by these.

| # | Source | Grade | Quoted from the extracted text | Scope |
|---|---|---|---|---|
| S1 | S&P DJI and MSCI, "Changes to the GICS structure effective March 2023", 31 March 2022 (msci.com/documents/1296102/29559863/GICS_Structure_Change_Doc_31_March_2022.pdf), 15 pages | **B**: primary; the owners sell GICS Direct and index licences | "All other changes proposed in the consultation will be implemented as detailed below in GICS Direct and S&P DJI's indices after the close of business (ET) on Friday, March 17, 2023." Its "Summary of March 17, 2023 GICS Structure Changes" (pages 10 to 12) lists: "New Name 4020 Diversified Financials Financial Services"; "Discontinued 401020 Thrifts & Mortgage Finance"; "New Name 402010 Diversified Financial Services Financial Services"; "Discontinued 40102010 Thrifts & Mortgage Finance"; "New Name 40201020 Other Diversified Financial Services Diversified Financial Services"; "New 40201050 Commercial & Residential Mortgage Finance"; "New 40201060 Transaction & Payment Processing Services"; "Discontinued 45102020 Data Processing & Outsourced Services". On thrifts: "Thrifts/Savings banks will be merged with Regional Banks". On payments: "transaction and payment processing companies will be reclassified to a newly created Sub-Industry called Transaction and Payment Processing Services under the Financials Sector". Total: "The new GICS structure will consist of 11 Sectors, 25 Industry Groups, 74 Industries and 163 Sub-Industries." | The whole change list, every sector. No other row in it touches a name on our map |
| S4 | MSCI, "GICS Methodology", April 2026 (msci.com/index/methodology/latest/GICS), 61 pages | **B**: as S1 | Section 1.2 lists 163 sub-industries (parsed: 163 codes, 163 distinct names). Among them: "40201020 Diversified Financial Services", "40201030 Multi-Sector Holdings", "40201040 Specialized Finance", "40201050 Commercial & Residential Mortgage Finance", "40201060 Transaction & Payment Processing Services". Appendix 1: "The following sections were modified as of March 2023:" followed by "Section 1.2: The GICS Structure"; the later entries (August 2024, February 2025, April 2026) touch definitions, examples and the review section, not section 1.2. On form: "GICS classifications can be presented in either text or numeric formats." | The structure in force today is still the March 2023 one |
| S6 | MSCI, "MSCI Islamic Index Series Methodology", October 2024 (msci.com/indexes/documents/methodology/2_MSCI_Islamic_Index_Series_Methodology_20241030.pdf), 21 pages | **B**: primary; MSCI sells index licences | **The other way.** Section 2.1: "Conventional Financial Services: commercial banks involved in retail banking, corporate lending, investment banking; companies involved in mortgage and mortgage related services; providers of financial services, including insurance, capital markets and specialized finance; credit agencies; stock exchanges; specialty boutiques; consumer finance services, including personal credit, credit cards, lease financing, travel-related money services and pawn shops". Appendix 4, "Non-Compliant GICS Codes", excludes "All Sub-Industries of the following Industry Groups:" "4010 – Banks", "4020 – Diversified Financials", "4030 – Insurance", with footnote 10: "GICS codes are based on the latest GICS structure and sub-industry definitions published on the MSCI website". It also lists sub-industries our map does not carry: "25301020 – Hotels, Resorts & Cruise Lines", "25301040 – Restaurants", "50201020 – Broadcasting", "50201030 – Cable & Satellite" | Keys by CODE and by whole industry group. Uses the pre-2023 group NAME 19 months after the rename. Exempts "Islamic Financial Institutions" (Appendix 3) |
| S7 | Derigs and Marzban (2008), IJIMEFM 1(4):285-303, abstract only (as read for CL-760) | **A-/B**: peer-reviewed; replication not checked | "a substantial number of assets which are specified as halal or haram but classified the opposite way for other indexes" | Boards disagree on membership. Not about GICS vintages. NOT USED: context only, nothing in steps 3 and 4 is decided on it (marked 2026-12-02 at ask_readiness Q1) |
| S8 | Wikipedia, "Global Industry Classification Standard" | **C** | "In March 2023, several revisions were made." (via the research leg; not leaned on) | Not leaned on |

**No grade-A source exists for the fact in question.** What GICS calls a sub-industry is defined by its owners, and their documents (B, interest named) are the primary record. The decision about WHICH codes a Sharia screen excludes has no A source either: S7 (A-) finds the boards disagree, and S6 is one board's answer.

**What the sources settle.**
1. **The change set is complete, and small for our map.** S1's summary lists every renamed, discontinued and new name. Only four of its rows touch a name on `GIC_EXCLUSIONS`: the industry rename 402010, the discontinued 401020 and 40102010, and the sub-industry rename 40201020. Tobacco, Brewers, Distillers & Vintners, Casinos & Gaming, Aerospace & Defense, Movies & Entertainment, every insurance name, Banks, Consumer Finance, Capital Markets and the Mortgage REIT industry are unchanged.
2. **o2's three keys are exactly the gap, and S1 confirms parity.** Multi-Sector Holdings (40201030) and Specialized Finance (40201040) kept their codes and names and were always under industry 402010. The shipped map caught them through the INDUSTRY key "Diversified Financial Services", and lost them when that industry was renamed. Commercial & Residential Mortgage Finance (40201050) holds the mortgage-finance part of the old "Thrifts & Mortgage Finance"; the thrifts went to Regional Banks, which the industry key "Banks" already excludes. So adding the three names restores, name for name, what the map excluded before 17 March 2023.
3. **"Diversified Financial Services" changed meaning.** Before 2023 it named the INDUSTRY 402010, which reached all of it; since then it names only the SUB-INDUSTRY 40201020, formerly "Other Diversified Financial Services". The shipped key still matches, but now reaches one sub-industry, not four. That is the mechanism of the defect in one line.
4. **o4 is feasible on a sourced list.** S4's section 1.2 gives all 163 sub-industry names. All 30 distinct sub-industry names in our fundamentals cache are among them (checked 2026-12-02). The pre-2023 names are recoverable from S1's current-name column (renamed and discontinued rows), so a closed-world list can also know an old-vintage row.
5. **The source that argues the other way: S6 widens, it does not restore.** MSCI keys on codes, by whole industry group, and says its codes follow "the latest GICS structure". Under the 2023 structure group 4020 contains 40201060 Transaction & Payment Processing Services, so MSCI's rule as written excludes the payment processors (V, MA) that the revision moved into Financials. That is o1's reach. **Our TABLE holds V and MA at LOOK, "boards split"**, and S6 is one board's answer, which is what "split" means. S6 also names group 4020 "Diversified Financials" 19 months after the rename: even the owner's own documents carry stale names, which is evidence against keying on a name the owner can change (for o3 and o4).
6. **o3 stays unbuildable.** S4 allows "text or numeric formats", but the vendor serves only text (step 1). A code key needs a code we do not have.

**Reconciliation, code, vault and research (drill step 9).** Code: the map is keyed on pre-2023 names and reads an unknown name as clean. Vault: the CL-760 row says "any change to what the screen excludes stays the screen owner's"; the CL-875 row marks its ruling YES. Research: S1 and S4 settle the taxonomy; S6 shows a board that excludes more than the old map did. **Why they disagree:** a stale document (the map predates the revision), not an overturned assumption. Parity (o2) changes nothing the owner decided before 2023. Widening to S6's reach (o1) is a new decision about V and MA, which the TABLE already reserves.

**Lean after step 2:** o2 + o4, unchanged. S6 makes the V and MA question explicit. It goes to Hussain as a second question, with no engineering recommendation, because it is a choice between boards.

**Four-step: step 3 of 4**

## 3. Step 3 — the refined options and the recommendation

**Recommendation: o2 + o4 (call it r).** Reason: o2 restores, name for name, what the map excluded before the 17 March 2023 revision (S1, step 2 item 2), so it changes no decision the owner made, and it keeps V and MA where the TABLE holds them. o4 closes the mechanism: an unknown name reads UNMEASURED, so the next rename fails closed instead of reading clean. o4 is what the build does that the check does not require (R3): `KNOWN_GICS_MISSES` asks for three names; o4 makes every name outside the sourced list fail closed.

**r, specified.**
- **(r-a) Keys.** `GIC_EXCLUSIONS` gains `"Commercial & Residential Mortgage Finance"`, `"Specialized Finance"` and `"Multi-Sector Holdings"`, each `"conventional finance"`. The pre-2023 keys stay, because a vendor may serve an old-vintage row. Basis: S1 (B), step 2 items 1 to 3.
- **(r-b) The known-name list.** A new constant holds every GICS sub-industry name the screen has a verdict for: the 163 names of the structure in force (S4 section 1.2) plus the pre-2023 names S1's summary renames or discontinues. Each carries its vintage and its source (document, sha256 prefix). It is data, read from the documents named, not chosen.
- **(r-c) Fail closed on an unknown name.** `gic_exclusion` keeps its order (an excluded sub-industry or industry name returns excluded True). A row is CLEAN only when its sub-industry name is on the known list. A row whose sub-industry is absent or unknown, and that no key excludes, returns `excluded: None`, basis naming the name and "not a GICS sub-industry name this screen knows (vintage unknown): UNMEASURED, fail-closed". This extends the docstring's own rule, *"Absent code -> UNMEASURED (None), never clean"*, from an absent code to an unknown one.
- **(r-d) The test set.** `KNOWN_GICS_MISSES` retires into `KNOWN_EXCLUDED`, as its own test asks ("On the fix, retire KNOWN_GICS_MISSES into KNOWN_EXCLUDED"). A plant: a renamed-away name reads None, never False.

**What r changes on our stores (step 1's measurement):** nothing today. 0 of the 60 cached instruments are Financials, and all 30 cached sub-industry names are on S4's list, so no cached report moves from False to None. It changes what the GICS leg would say at B1.

**The two questions for Hussain.**
1. **R-CL875-1 (q1):** adopt r, built PROVISIONAL? Engineering recommends yes.
2. **R-CL875-1 (q2):** should the GICS leg go further, to S6's reach, and exclude all of 2023 industry group 4020 (which takes in Transaction & Payment Processing Services, the 2023 home of V and MA)? **No engineering recommendation.** It is a choice between boards, the TABLE holds V and MA at LOOK ("boards split"), and the CL-760 row reserves it: "any change to what the screen excludes stays the screen owner's". Under r the answer stays "not excluded on this leg", as it was before 2023.

**Out of scope, noted for the owner:** S6 excludes Hotels, Resorts & Cruise Lines, Restaurants, Broadcasting and Cable & Satellite, none of which our map carries. CL-760's note section 8 already carried the hotels and music question to the owner. Not this row.

**The criteria the gate scores (step 4).** The gate is a simulation over planted GICS rows, every name drawn from the sourced lists, scored per option. "Parity truth" for a 2023 row is the shipped map's verdict on its pre-2023 predecessor (S1): every Financials sub-industry except 40201060 is excluded, plus Tobacco, Brewers, Distillers & Vintners, Casinos & Gaming, Aerospace & Defense, Movies & Entertainment.

| # | Criterion | Threshold | Provenance |
|---|---|---|---|
| K1 | no row whose parity truth is excluded reads clean (False) | 0 rows | chosen a priori: a clean reading of an excluded business on a Sharia leg is a breach at any count |
| K2 | no row whose parity truth is clean reads excluded (True) | 0 rows | chosen a priori: parity means nothing the owner left clean becomes excluded (the V and MA posture) |
| K3 | a planted unknown name (a known name renamed, or invented) never reads clean | 0 rows reading False | chosen a priori: the mechanism's own claim; one silent rename is the defect |
| K4 | every row with a known sub-industry name reads True or False, never None | 0 rows reading None | chosen a priori: fail-closed must not swallow names the screen knows (it would turn today's 60 clean reports UNMEASURED) |
| K5 | on the live cache, no report changes verdict | 0 of 60 | derived from data: step 1 measured 0 Financials and 30 known names |

Pooling: each criterion is scored per option, per vintage (2023 rows; pre-2023 rows), per seed; a criterion holds only if it holds in every cell. Expected by construction: o0 fails K1 and K3; o1 fails K2 (40201060) and, on an unknown name under the Financial Services industry, passes K3 only there; o2 fails K3; r passes K1 to K5. **A plant that does not fail where expected is a finding against the gate, not a pass for the option.**

**Break-test before adopting r (drill step 14).**
- **Reused holdout / hindsight labels:** the truth is S1's change list applied to the shipped map, fixed before any option is scored. Holds.
- **Small N per cell:** the name lists are complete populations (163 and the pre-2023 set), not samples; every name is scored in every world, and the random part is only which unknown names are planted. Holds.
- **Uncounted trials:** five options and one gate; no search over keys. Holds.
- **Cost differences:** none; no money path.
- **A settled ruling it re-opens:** r keeps V and MA where the TABLE has them; q2 is asked, not decided. r-c turns an unknown name from clean to UNMEASURED, which is a change in what the screen ADMITS on this leg, not in what it excludes; it is the docstring's own rule extended. Carried to Hussain inside q1, not assumed.
- **An existing module it duplicates:** `tools/capability_inventory.py --check gics` names only `compliance/ratio_screen.py`. The known-name list is new data beside it.
- **Extra break, a vendor that serves a name in neither vintage** (a typo, a vendor's own label): r reads it UNMEASURED. That is the intended failure, and the basis names the string so it can be found.

**Four-step: step 4 of 4**

## 4. Step 4 — pre-registration of the GICS-vintage gate (R-CL875-1)

*Added 2026-12-02 in its own commit, after step 3 (bd90d291) and the name lists (dfb5daf5), and before any gate code. The gate will be `scripts/mc_cl875_1_gics_vintage.py`. It will be committed ALONE after this section, and run once as committed.*

### The gate

- **What it scores:** four readers, as pure functions inside the gate. Nothing in `adaptive_apex/` changes before the results.
  - **o0:** the shipped `GIC_EXCLUSIONS`, open world (sub-industry then industry; no match reads clean).
  - **o1:** o0 plus the industry key "Financial Services".
  - **o2:** o0 plus the sub-industry keys "Commercial & Residential Mortgage Finance", "Specialized Finance", "Multi-Sector Holdings".
  - **r:** o2's keys, closed world: no key matches and the sub-industry name is not on the known list (163 + 158 names, `artifacts/cl875_gics_vintage/gics_names_2026-12-02.json`) reads None.
- **What it reads:** rows (sector, industry, sub-industry), every name from that file; and, read only, the live root's `data/cache/fundamentals/*.json`.

### Worlds

- **Known rows, deterministic.** Every 2023 row (163) and every pre-2023 row (159; 158 distinct names), each with its parity truth (step 3): excluded when its sector is Financials, except 40201060 Transaction & Payment Processing Services, or its sub-industry is Tobacco, Brewers, Distillers & Vintners, Casinos & Gaming, Aerospace & Defense or Movies & Entertainment.
- **Planted unknown rows, per seed.** 300 rows from `numpy.random.default_rng([seed, 875])`, 100 per class, each built from a known row drawn uniformly from both vintages:
  - **U1, renamed:** the sub-industry name gets a suffix drawn from (" Services", " & Related", " (New Name)") or its words reversed: a plausible future rename.
  - **U2, invented:** a sub-industry name of two words drawn from the known names' vocabulary, kept only if it is not a known name.
  - **U3, vendor drift:** the known name lower-cased, or with "&" written "and".
  - Each keeps its parent row's sector and industry. Truth: NOT CLEAN (excluded True, or None).

### Criteria, fixed now (step 3's K1 to K5)

| Criterion | Rows | Passes when |
|---|---|---|
| K1 | known rows with parity truth excluded | 0 read False |
| K2 | known rows with parity truth clean | 0 read True |
| K3 | planted unknown rows, every class | 0 read False |
| K4 | known rows | 0 read None |
| K5 | the live cache | 0 of its instruments change verdict between o0 and the option |

- Every criterion is all-or-nothing and is scored per option, per vintage (K1, K2, K4), per class (K3) and per seed. The readers are deterministic, so a miss is a defect, not noise.
- **Leg verdict:** r PASSES when K1 to K5 all hold in every cell. **Expected by construction**, and checked as the gate's discrimination: o0 fails K1 (2023) and K3; o1 fails K2 (2023, 40201060) and K3; o2 fails K3. An option expected to fail that passes is reported as a finding against the gate.
- **What a failure does:** r is not built as specified; the failing criterion is reported and never re-tuned.

### Plants (the gate's own invariants; any failing makes the run VOID)

- **G1.** o0 reproduces the shipped `ratio_screen.gic_exclusion` on every known row (excluded True or False, the same as the shipped function).
- **G2.** Under o0 the three CL-875 misses read False and "Diversified Financial Services" (2023) reads True: the defect reproduces.
- **G3.** Every sub-industry name in the live cache is on the known list (step 2 item 4).
- **G4.** No planted unknown name is on the known list.

### Seeds and counts

- Fixed seeds 875 and 1875; fresh seed 20261202.
- 322 known rows per seed (deterministic) and 300 planted unknown rows.
- One run, recorded to a NEW file under `artifacts/cl875_gics_vintage/`.

### What the gate does not show

- Which names a vendor will serve tomorrow. U1 to U3 are plausible shapes, not a forecast.
- Whether the owner will answer q2 (V and MA) one way or the other. The gate scores parity; S6's reach is o1's, reported but not recommended.
- Industry-level unknowns: a row whose industry name is unknown but whose sub-industry name is known reads by its sub-industry, as shipped.

## 5. Step 4 — results of the GICS-vintage gate (R-CL875-1)

*Added 2026-12-02 in the same commit as the record `artifacts/cl875_gics_vintage/run1_seeds_875_1875_20261202.json`. The pre-registration is commit ff318f7a. The gate is `scripts/mc_cl875_1_gics_vintage.py`, committed alone at 3ef66a56, after the pre-registration. It was run once as committed, on seeds 875, 1875 and 20261202, over 322 known rows, 300 planted unknown rows per seed, and the live cache's 60 instruments.*

**Simulation leg:** scripts/mc_cl875_1_gics_vintage.py

### The verdict, as pre-registered: r PASSES

| | 875 | 1875 | 20261202 |
|---|---|---|---|
| G1 (o0 reproduces the shipped `gic_exclusion` on every known row) | holds | holds | holds |
| G2 (the three CL-875 misses read False under o0; 2023 "Diversified Financial Services" reads True) | holds | holds | holds |
| G3 (every cached sub-industry name is on the known list) | holds | holds | holds |
| G4 (no planted name is on the known list) | holds | holds | holds |
| r: K1 to K5, every cell | **holds** | **holds** | **holds** |

**Discrimination, as expected on every seed** (seed 875's counts; the other two seeds fail the same cells):

| option | failing cells | counts (seed 875) |
|---|---|---|
| o0 (shipped) | K1 2023; K3 U1, U2, U3 | K1: 3 (Multi-Sector Holdings, Specialized Finance, Commercial & Residential Mortgage Finance); K3: 88, 90, 91 of 100 |
| o1 | K2 2023; K3 U1, U2, U3 | K2: 1 (Transaction & Payment Processing Services); K3: 87, 87, 90 of 100 |
| o2 | K3 U1, U2, U3 | 88, 90, 91 of 100 |
| r | none | 0 |

**What the run adds beyond the pre-registration's expectation.**
- **Vendor drift on an excluded name reads clean today.** Under o0, o1 and o2 the planted U3 row "Movies and Entertainment" (the known name with "&" written "and") reads `excluded: False`, as does "Movies & Entertainment (New Name)" (U1). A spelling change, not only a taxonomy revision, admits an excluded business on the shipped map. r reads both None.
- **K5:** no cached instrument changes verdict under any option (0 of 60). r costs nothing on today's store.

**The honest limit of K3 for r.** r reads every name off its list as None BY DEFINITION, so K3 cannot fail for r unless a planted row's sub-industry or industry is a key. The gate's evidence for r is therefore K4 (r does not swallow any of the 322 known rows into None) and K5 (no cached report moves), together with the discrimination: K3 is what separates r from o2, not a test r could have failed. Recorded so the PASS is not read as more than it is.

**Agreement:** (results, 2026-12-02) the three legs agree. The research (S1, S4 and the MSCI structure workbook, all B, owners named) settles the 2023 change set and the full name list; the code (`gic_exclusion`, reproduced by G1) and the store (the cache, G3 and K5) agree with it; and the gate confirms parity (o2's keys) closes K1 without opening K2. **They disagree in one place, and it is the second question:** S6, the one source arguing the other way, keys on the whole of group 4020 and so reaches V and MA (o1, which fails K2 here BY DESIGN, because K2 scores parity, not S6's reach). That is a choice between boards, left to Hussain with no engineering recommendation.

### The ask (R-CL875-1)

1. **q1: adopt r** (o2's three keys + the sourced known-name list + an unknown sub-industry name reads UNMEASURED, never clean), built PROVISIONAL now under the standing rule that a ruling never parks a build. **Recommended.** Today it changes no cached verdict (K5); at B1 it keeps a mortgage lender, a specialized-finance company and a multi-sector holding company excluded on the GICS leg, and makes the next rename or misspelling fail closed.
2. **q2: widen to S6's reach** (exclude all of 2023 group 4020, which takes in Transaction & Payment Processing Services, the 2023 home of V and MA, today LOOK on the TABLE)? **No engineering recommendation.** Under r the answer stays as before 2023: not excluded on this leg.

**What breaks this if wrong (break-test to carry with the ask):** a vendor that serves a third vintage, or its own labels, would turn its rows UNMEASURED under r; the basis names the string, and G3 (every cached name known) is the check to run on any new fundamentals fetch.

## 6. The build (R-CL875-1 option r, RULED)

*Added 2026-12-03, after the rulings: q1 "yes" (ledger addendum 1536) and q2 "no" (addendum 1537).* Built at 1c9c9874 as specified in section 3 (r-a to r-d), with nothing changed against it. The record is ledger addendum 1568. On the live cache, 0 of 60 instruments change verdict (K5, measured again on the shipped function). The gate's G1 plant no longer holds against the shipped function, because the shipped function is now r. The gate stays a one-time record; the standing checks are `tests/test_cl875_gics_vintage.py`.
