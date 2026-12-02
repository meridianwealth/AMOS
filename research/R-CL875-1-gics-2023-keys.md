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
