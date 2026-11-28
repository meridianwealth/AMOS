# R-CL760 — the Sharia business screen has no pinned known-case set (F194-SCREEN-KNOWN-CASES)

Session A10, worktree wt-A10, 2026-11-19. Row CL-760, logged by amos-assistant
2026-11-17 from live-review batch 3 (LF12.10, grade D). Cluster F194, files
`tests/test_instrument_screening.py` and `adaptive_apex/compliance/equity_screen.py`.

AMOS is Sharia-SCREENED, never "compliant" (S13; G1-CERT gates that word). Nothing
here changes what the screen excludes; that stays the screen owner's.

## 1. Route (R4, in order)

**The claim, with its file and quote.** vault `05-build/open-items.md` row CL-760:
"no test pins the equity table's excluded businesses (banks, alcohol, gambling,
weapons), so a regression in the business screen would pass every test".

1. **Our own cached data.** Two in-house exclusion mechanisms exist, not one:
   - `adaptive_apex/compliance/equity_screen.py` `TABLE`: 16 FAIL rows, routed by
     `prospecting/screening_gate.py` `equity_screener_v1` to `REJECTED_PERMANENT`
     ("Business-activity FAILs in the v1 table are activity-based ... -> permanent
     shelf").
   - `adaptive_apex/compliance/ratio_screen.py` `GIC_EXCLUSIONS` / `gic_exclusion`:
     the same list "applied from the vendor's GICS code".
2. **Docstrings.** `equity_screen.py` names eight categories: "conventional
   banking/insurance/finance, alcohol, tobacco, pork, gambling, adult content,
   weapons/defense, and entertainment-production". `ratio_screen.py`'s map carries
   six of them; it has no key for pork or adult content.
3. **Provenance and scope.** The TABLE's FAIL rows are a priori, by name
   (addendum 135). The GICS map's names are "the standard's own (MSCI/S&P GICS)".
   The docstring does not say WHICH GICS vintage.
4. **Who consumes.** `TABLE` is a decision path: `equity_screener_v1` in
   `scripts/run_prospecting.py`, wrapped by `discovered_aware` ("FAILs are never
   overridden"). `gic_exclusion` is NOT in a decision path today. Its only
   consumer is `scripts/fetch_fundamentals.py`, which writes
   `data/compliance/ratio_screen_report.json`, a report.
5. **The store of what happened** (live tree, read 2026-11-19 ~13:10Z):
   `data/prospecting/screen_buckets.json` holds all 16 TABLE FAIL names in
   `rejected_permanent`. `data/compliance/screening_register.jsonl` holds all 16 as
   FAIL. `ratio_screen_report.json` (measured_on 2026-09-18, sp_shariah, 60
   reports): 60 of 60 `excluded: False`. Every one is a TABLE PASS name, so no
   excluded business has ever gone through the GICS path on real vendor data.
6. **The ledger.** Addendum 135 (the table), 229/231 (delegated admission and
   catalogue discovery), 306 (certified holdings as records).

**Step that answered: 1 and 5. The claim SURVIVES, NARROWED (clause (a): the row
and the tests disagree).** The row says no test pins banks, alcohol, gambling or
weapons. In fact `tests/test_prospecting_universe_and_gate.py`
`test_certified_equity_passes_and_core_haram_is_permanent` pins JPM ("riba"), and
`test_rejected_permanent_is_never_revisited_or_overwritten` pins MO (tobacco).
`tests/test_pre_screener.py` and `tests/test_prospecting_sentinel_and_emission.py`
use JPM as the refused case. `tests/test_ratio_screen.py`
`test_gic_exclusion_applies_the_list_and_absent_code_is_unmeasured` pins Banks and
Tobacco.

Nothing pins the other categories, on either path: insurance (UNH), weapons (LMT,
RTX, BA), alcohol (BUD, DEO, LVMUY), gambling (LVS) and entertainment production
(NFLX, DIS). Nothing pins any GICS name for alcohol, gambling, weapons,
entertainment, insurance or non-bank finance. Nothing states that pork and adult
content have NO GICS key at all, so on that path they are silently absent
(clause (b)).

## 2. What exists (S3)

- `tools/capability_inventory.py --check "business screen"`: no module. Found by
  reading instead: the two mechanisms above, plus `crypto_category_screen.py` (a
  crypto analogue, out of scope).
- `tools/known_failures.py`: the estate's declared-known-failure list, with the
  strict-xfail contract held in `tests/test_known_failures.py`.
- Live-review's survey (LF12.10, `governance/question_register/answers/r20261111-b88fad4-run3.jsonl`):
  known cases are spread over five files. It missed the gate-path pins above
  because it searched the screening files only.

## 3. Differential

- **G1 (the row's).** The exclusion categories are not pinned against known
  answers on either live path. A TABLE edit that flips or deletes an excluded
  name, or a `GIC_EXCLUSIONS` edit, passes the suite for 6 of the 8 categories.
- **G2.** The GICS map is keyed on names, and the vendor's taxonomy vintage is
  unpinned. MEASURED: the vendor serves GICS 2023 names (cache: COST "Consumer
  Staples Distribution & Retail", LRLCY/UL "Personal Care Products"; both are
  2023 renames, see section 7). If the 2023 change renamed or added any Financials
  names that the map lacks, a lender with a 2023 code reads `excluded: False`, a
  clean business. A known-case set built on CURRENT codes finds this. A set built
  on the map's own keys cannot (it would be tautological).
- **G3 (separates out).** The 466 catalogue rows carry
  `screening: PASS-business+index`, with `sector: unclassified` and no company
  name. Their business leg is the index board's, never run in-house. That is
  the ruled certified-index posture (addenda 229, 231, 306), not this row. Not
  built here.

**Evidence that separates them:** G1 is shown by the test inventory (section 1).
G2 needs a known case with its real 2023 code (section 7). G3 is a ruled posture,
and the separating fact is its ruling.

## 4. Gap (R3)

**Missing:** one declared known-case set for the business screen. Each case
carries its category, its expected verdict, its GICS codes and the source of
those codes. The set runs against BOTH in-house paths (TABLE through the gate,
GICS through `gic_exclusion`). A coverage check requires every category that
`equity_screen.py` names to have at least one known case per path, or a DECLARED
gap.

**What the system does today in its absence:** two categories are pinned, by
cases written for other purposes. Six categories can regress silently. The
GICS path has never seen an excluded business on real data. Pork and adult
content are named in the docstring and implemented on no path except by a TABLE
row (and the TABLE has none).

**What the mechanism does that the check does not require:** the row asks for a
pinned set. The build also (i) makes the category list a code constant, so a
category added or dropped without a known case fails; (ii) runs the cases on
CURRENT taxonomy codes, which turns G2 from a hypothesis into a red; and (iii)
declares the categories that no path implements, instead of leaving them silent.

## 5. Classification (step 6)

Compliance touches this, so the interval is checked item by item:
- The test set changes no screening rule, no verdict and no store. It is inside
  the interval.
- Adding an `EXCLUSION_CATEGORIES` constant to `equity_screen.py` restates the
  docstring's eight words as data. It changes no verdict. Inside.
- Any change to `GIC_EXCLUSIONS` or `TABLE` that alters what is excluded is
  OUTSIDE. If G2 is confirmed, the fix is the screen owner's. It is logged
  through the door and parked for the sitting, and the failing known case is
  declared in `tools/known_failures.py` under that fault's id, not hidden.

## 6. Pre-mortem

"This fix failed in a month: why?"
- The set pins the map's own keys, so it is tautological and catches nothing new.
  Guard: GICS codes come from the standard, cited per case, never from
  `GIC_EXCLUSIONS`.
- The vendor moves taxonomy again and the cases read stale. Guard: each case
  carries its vintage; the 2023 cache evidence is cited.
- A peer adds a TABLE FAIL row in a new category, and the coverage check reds
  their unrelated build. Accepted: that is the check working.
- The permanent shelf masks a TABLE regression in the live store. A FAIL name
  already in `rejected_permanent` is "never revisited", so the tests are the only
  place such a regression shows. Stated, not fixed.

## 7. Research, graded (research leg run 2026-11-19; the leg informs, never decides)

| # | Source | Grade | What it says (quoted) | Scope |
|---|---|---|---|---|
| S1 | S&P DJI / MSCI joint release, 2022-03-31, "Revisions to the GICS structure in 2023" (press.spglobal.com) | **B**: primary, but the GICS owners sell index and GICS data licences | "discontinuing the Thrifts & Mortgage Finance Sub-Industry under the Banks Industry Group"; "Commercial & Residential Mortgage Finance Sub-Industry under the Diversified Financials Industry Group (to be renamed Financial Services)"; payment processors move to "a newly created Sub-Industry called Transaction and Payment Processing Services"; effective "after the close of business (ET) on Friday, March 17, 2023" | Names the group rename. Silent on Multi-Sector Holdings and Specialized Finance |
| S2 | Wikipedia, GICS structure table | **C**: second hand | 402010 "Financial Services" industry: Diversified Financial Services, Multi-Sector Holdings, Specialized Finance, Commercial & Residential Mortgage Finance, Transaction & Payment Processing Services; 30201010 Brewers, 30201020 Distillers & Vintners, 25301010 Casinos & Gaming, 20101010 Aerospace & Defense, 50202010 Movies & Entertainment | Not leaned on alone. Our own data supports the 2023 vintage (section 9) |
| S3 | MSCI Islamic Indexes page (msci.com) | **B**: primary; MSCI sells index licences | excluded: "Alcohol", "Tobacco", "Cannabis", "Pork-related products", "Defense/weapons", "Conventional financial services", "Gambling/casinos", "Hotels", "Music", "Cinema", "Adult entertainment", "Online dating" | No revenue threshold on the page |
| S4 | Wikipedia, Dow Jones Islamic Market | **C** (uncited list) | "alcohol", "pork-related products", "conventional financial services (e.g. banks and insurance companies)", "entertainment (e.g. hotels, casinos, gambling etc.)", "tobacco", "weapons and defense" | The S&P DJI methodology returned 403; not read |
| S6 | AAOIFI SS21 (cis.aaoifi.com) | **B**: AAOIFI sells its standards | "The full text of this standard is available exclusively to AAOIFI members and licensed subscribers." | NOT read; as in research/R-F03-screening-readers.md line 202 |
| S7 | Derigs & Marzban (2008), IJIMEFM 1(4):285-303, abstract | **A-/B** (peer-reviewed; replication not checked) | **The other way:** "a substantial number of assets which are specified as halal or haram but classified the opposite way for other indexes" | 2008 screens. Does not isolate business screens; does not address GICS |
| S8 | Qadi, Sharma & Medda, arXiv 2512.22858v2 (2026) | **E** (preprint) | providers' "proprietary sector mappings) are not fully observable, so exact membership replication is not guaranteed"; "the sectoral component ... necessarily relies on proxies and conservative assumptions" | SIC/NAICS, not GICS |

**Decided on:** no source here is grade A for the decision taken, and the build
changes no verdict. **S1 (B) shapes** the one claim the build makes red
(CL-875), and our own cache supports it (section 9). **S7 and S8 argue the other
way:** boards disagree on constituents, and sector keys are proxies. So the
known-case set holds only cases whose answer is SETTLED across the boards read:
banks, tobacco, brewers, distillers, casinos, aerospace & defense. Contested
cases stay out: Transaction & Payment Processing (V and MA are LOOK, "boards
split"), hotels, music.

## 8. Reconciliation (code, vault, research)

- **Code vs vault.** The row says "no test pins banks, alcohol, gambling or
  weapons", but the code's tests pin banks (JPM) and tobacco (MO) on the gate
  path, and Banks and Tobacco on the GICS path. **Why:** the survey (LF12.10)
  read the screening test files only. The row is narrowed, not wrong.
- **Code vs code (R4 clause (a)).** UNH: the TABLE excludes it as "conventional
  insurance", while GICS would read it clean (Health Care / Managed Health
  Care). LVMUY: the TABLE excludes it for an alcohol SEGMENT that no GICS code
  can see. Both are declared in the set with `gics_sees_it=None` and a reason,
  so the GICS leg is shown, not assumed, to be weaker than the TABLE here.
- **Code vs research.**
  - **CL-875:** the map is keyed on pre-2023 names, while S1 and our cache use
    2023 names. **Why:** a stale document; the map was written against an
    older vintage.
  - **Hotels and music:** S3 (MSCI) excludes hotels, music, cinema, cannabis
    and online dating, and S4 (C) has DJIM excluding hotels. `equity_screen.py`
    calls itself "DJIM-style" but names neither hotels nor music. **Why:**
    unknown. It may be a choice (cinema is covered as "entertainment
    production") or an omission. **No fault filed:** the only DJIM source is
    grade C, and what the screen excludes is the screen owner's call. Carried
    to the hand-off as a question for the owner.
- **Code vs docstring.** `equity_screen.py` says EODHD fundamentals "returned
  403 ... (probed 2026-08-30)", but `data/compliance/ratio_screen_report.json`
  holds 60 fundamentals reports measured 2026-09-18. **Why:** the docstring is
  stale; the fundamentals were fetched for those 60. Recorded; not this row.

## 9. Own measurement (derived from data, live tree read 2026-11-19)

- **Vendor GICS vintage = 2023.** `data/cache/fundamentals/*.json` (61 files,
  fetched 2026-09-18): COST reads "Consumer Staples Distribution & Retail", and
  LRLCY and UL read "Personal Care Products". Both are 2023 names.
- `gic_exclusion` on Financials / "Financial Services" / X returns excluded
  False for X in {Commercial & Residential Mortgage Finance, Specialized
  Finance, Multi-Sector Holdings}, and True for Diversified Financial Services.
- `data/prospecting/screen_buckets.json` (1,279 verdicts): all 16 TABLE FAIL
  names are `rejected_permanent`. `screening_register.jsonl`: all 16 read FAIL.
- `ratio_screen_report.json`: 60 of 60 `excluded: False`, and all are TABLE
  PASS names. No excluded business has ever run through the GICS path on
  vendor data.
- The 466 catalogue rows read `PASS-business+index`, `sector: unclassified`,
  with no company name. The in-house business leg cannot run on them (G3, a
  ruled posture).

## 10. Simulation

**None owed.** Step 13 applies where a figure, threshold or policy moves, and
this build moves none. It adds a category constant that no verdict reads, and a
test set. The claim that the set catches regressions is proven by plants, not
argued. Four RED plants are each caught by name: a TABLE FAIL flipped to PASS,
a TABLE FAIL row deleted, a GICS key dropped, and a category with no case and
no gap. GREEN twins pass on both paths: AAPL, KO, COST.

## 11. Break-test before adopting (the seven)

- **Reused holdout / hindsight labels:** the answers are fixed a priori: the
  TABLE's own FAIL verdicts (addendum 135) and the standard's codes (S1, S2,
  cache). None was chosen by looking at what the code returns. The exception is
  the CL-875 misses, which are DECLARED as misses. Holds.
- **Small N per cell:** 16 TABLE cases over 7 of 10 categories; 18 GICS cases
  over 6. Pork and adult content have no case on either path. That is
  declared, not padded. Holds as a stated limit.
- **Uncounted trials:** there was no search over cases. The 16 are every TABLE
  FAIL row, pinned by `test_every_table_fail_row_is_a_known_case`. Holds.
- **Cost differences:** none; no money path.
- **A settled ruling it re-opens:** none. The certified-index posture (229,
  231, 306) is untouched, and V and MA stay LOOK. Holds.
- **An existing module it duplicates:** `tools/known_failures.py`. The CL-875
  pin keeps that tool's strict contract inside a green test instead of adding a
  red entry to a list the estate holds at zero. The JPM and MO gate tests stay;
  the set adds to them and replaces neither. Holds.
- **Extra break, tautology:** if the GICS codes had been copied from
  `GIC_EXCLUSIONS`, the set would be green by construction. Refuted: the set
  read red on three 2023 codes before they were declared (CL-875).

## 12. Triangulation

**Agreement:** code, store and research agree on the TABLE path. It is sound
today: 16 of 16 FAIL names are rejected_permanent live, and every category on
the path is pinned by a case or a declared gap. They DISAGREE on the GICS path:
the code's map is pre-2023, while the research (S1) and the store (the cache)
are on 2023 names. That is CL-875, logged through the door (K04; needs a
ruling, which is the screen owner's). They also disagree on what "DJIM-style"
covers: S3 and S4 list hotels and music, the docstring does not. That goes to
the owner as a question, with no fault filed.

## 13. Build and proof

- `adaptive_apex/compliance/equity_screen.py`: `EXCLUSION_CATEGORIES`, the
  docstring's list as data. No verdict reads it.
- `tests/test_instrument_screening.py`: the class `TestKnownBusinessCases`,
  with `KNOWN_EXCLUDED` (19), `KNOWN_GICS_MISSES` (3, CL-875), `DECLARED_GAPS`
  (5), `KNOWN_CLEAN` (3), and 12 tests (6 pins, 1 exact CL-875 pin, 1 twin,
  4 plants).
- On HEAD before `EXCLUSION_CATEGORIES`: 3 failed, 23 passed (ImportError).
  After: the three touched files went from 34 collected / 34 passed to
  46 collected / 46 passed.


## R-24 (c) graded leg, restated (dated addition, 2026-11-19, session A10)

*Added at amos-assistant's word after CL-863 (21097e96): `tools/r24_conformance.py` reads a graded row only when the GRADE is the row's first cell. The sources below are already in this note above, with their grades; they are restated here in that form, nothing is re-graded upward, and where an earlier grade sits above the A/B/C/E scale (addendum 411) it is corrected here and said.*

| Grade | Source | Quoted | Where above |
|---|---|---|---|
| B | S&P DJI / MSCI joint release, 2022-03-31, GICS 2023 revisions (the GICS owners, who sell index and GICS data licences) | "discontinuing the Thrifts & Mortgage Finance Sub-Industry under the Banks Industry Group"; "Commercial & Residential Mortgage Finance Sub-Industry under the Diversified Financials Industry Group (to be renamed Financial Services)" | section 7, S1 |
| B | MSCI Islamic Indexes page (MSCI sells index licences) | excluded: "Hotels", "Music", "Cinema", "Adult entertainment", "Conventional financial services" | section 7, S3 |
| A | Derigs & Marzban (2008), IJIMEFM 1(4):285-303, abstract only (peer-reviewed; replication not checked, so A-) | "a substantial number of assets which are specified as halal or haram but classified the opposite way for other indexes" | section 7, S7 (the source arguing the other way) |
