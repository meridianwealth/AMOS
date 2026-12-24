# R-F358 — three Sharia and sanctions asks: R-CL1205-1 (which validity binds a Sharia screen), R-CL1255-1 (which store is section 29's one Sharia eligibility source), R-CL1206-1 (an ethical and sanctions status per instrument) (F358-SCREENING-KEPT-KINDS, session A8, worktree wt-A8, 2026-12-23)

Research only. All three rows carry [COMPLIANCE] and are kept kinds (drill step 6: compliance —
STOP, park for the sitting), so nothing here is built: the four steps are run so the asks reach
Hussain READY, through amos-assistant. CL-1441, the cluster's fourth row, is FIXED (b4454d15,
addendum 1877) and not touched. AMOS is Sharia-SCREENED, never compliant; nothing here asserts
otherwise (S13, G1-CERT). Data and scripts: `research/data/R-F358/`.

Four steps complete: results in section 10.

## 1. Route (R4)

Claims, each with its file and quote:

- CL-1205: `adaptive_apex/research/screening_stage.py` `resolve` decides `testing_allowed` from the
  verdict alone (`return self.status == PASS`); no line reads `screened_on`. ARCH-06 section 29
  (vault `01-architecture/S29-integration-architecture.md`): *"Cacheable, with validity: Sharia
  eligibility 120 days; ethical and sanctions status 30 days"*. `compliance/eligibility_registry.py`:
  *"expires_on is a six-month provisional validity window ... the real cadence is for the appointed
  authority to set (DR02, carried item 5) — flagged as provisional, not a ruling."*
- CL-1255: section 29: *"One active cost source, Sharia eligibility source, authority model and
  execution state model."* Two stores are read on two paths (the register by `forward_holds.screening_held`
  in `scripts/t1_paper_run.py` and `scripts/t2_live_run.py`; the registry by `compliance/sharia.py`
  `ShariaComplianceGate`, `runtime/pipeline.py`, `compliance/g1_cert.py`).
- CL-1206: section 29 names *"ethical and sanctions status 30 days"*; vault
  `06-reference/fast-path-verified-shortcuts.md`: *"Ethical and sanctions status | 30 days (your
  light-touch review)"*. No store holds either (the row's absence search, S4, stands; re-run below).

Steps 1-6, in order. Step 1 (our cached data): measured in section 6. Step 2 (own docstrings):
`screening_stage` says *"The eligibility registry remains the deployment authority"* (quoting
addendum 665's sub-ruling 2); `instrument_screening` says the same (*"the eligibility registry
remains the deployment-time authority and nothing here writes to it"*, addendum 130) and that the
register is consulted *"so the same instrument is never searched twice"*. Step 3 (provenance and
its scope): the registry's six months is self-declared provisional, so it is a declared gap that
explains the ABSENCE of a ruled cadence and never the VALUE of the window (R4 clause c). Step 4
(consumers): section 6 below. Step 5 (the store of what happened): `data/compliance/screening_register.jsonl`,
`data/prospecting/screen_buckets.json`. Step 6 (the ledger): no disposition for CL-1205, CL-1206 or
CL-1255 (grep of `MILESTONE_LEDGER.md`: only the re-cluster of addendum 1855 and addendum 1877's
*"stay open in F358 for his rulings"*); DR02 (vault `03-decisions/DR02-interim-sharia-screening-framework.md`,
countersigned by Hussain 2026-08-06) ratifies safeguard S2: *"The list carries an assessment date and
an expiry ... Past expiry, every name is treated as eligibility unknown rather than eligible"*.

**The step that answered:** step 5 with step 6. The three defect claims SURVIVE (clause b: the
steps explain none of them), and step 5 found a FOURTH owner the rows do not name (section 6.4):
the prospecting gate's screening buckets carry their own validity window. By clause (a) that
contradiction between owners is itself a finding.

## 2. Differential

- G-a (CL-1205): the validity is missing from the register — or the validity exists elsewhere
  (the prospecting buckets' quarterly window, F325's lapse sweep) and only the register lacks it.
  Separated by measurement: the buckets carry `valid_until` on every APPROVED row (1,160 at 91 days,
  74 at 21), the register on none.
- G-b (CL-1205): even WITH a window on the register, `resolve` falls through to the merged universe
  row's undated `screening` string. Separated by measurement (6.3): lapsing every register row holds
  0 of 49 forward strategies, because 36 of their 46 distinct members resolve from the universe string
  alone. So the gap is larger than the row says: a lapse must be read where every screening answer is
  read, not only on the register.
- G-c (CL-1255): two stores disagree — or they hold one answer on two shelves with no precedence
  written down. Separated by measurement (6.4): where the register and the buckets share an
  instrument they agree 92 of 92; the registry and the register agree on ISUS and SPUS (both permit),
  and BTC-USD and XRP-USD are not in the register at all. The defect is the missing precedence and the
  missing single answerer, not a live disagreement today.
- G-d (CL-1206): a missing record — or a missing review. The fast-path table makes it Hussain's
  "light-touch review", so the gap is the record of a human act, not a feed.

## 3. Gap (R3)

**Missing:** (i) a validity bound on a Sharia screening answer that every reader of one applies
(section 29's 120 days, DR02 S2's "past expiry ... unknown"); (ii) one answerer for "is this
instrument Sharia-eligible on this date", with a stated precedence over the three stores that hold
screening answers today; (iii) any record of an ethical and sanctions status per instrument.
**What the system does today in their absence:** (i) the register's 119 PASS verdicts read PASS
forever, and the universe strings behind 36 of 46 forward members carry no date at all; the
registry expires its 4 records at six months; the buckets expire at the quarter boundary and are
re-screened (F325). (ii) T1 and T2 hold on the register-then-universe answer; the pipeline and
G1-CERT read the registry; creation reads the register and the buckets. (iii) Nothing asks; a
sanctioned issuer's security would pass every gate.

## 4. Classification (drill step 6)

Compliance, all three: STOP, park for the sitting. A window of 120 days is ARCH-06's number, not a
new one, but which store it binds and from when is a compliance decision; the one-source answer
re-reads two settled rulings (addenda 130, 665); the sanctions status assigns a human review to
Hussain. Nothing is built before his rulings. This note carries the four steps and the
recommendation.

## 5. Pre-mortem

Assume the recommendation was adopted and failed within a month. Why?
1. The 120-day bound landed on the register and on nothing else, so the fall-through to the
   universe string kept every forward strategy testing (6.3's 0 of 49) and the bound was decorative.
2. The bound landed everywhere at once on 2026-12-26/28 with no re-screen route, and 118 PASS rows
   lapsed in one day: T1 stopped for want of a re-screen nobody could run (`screen()` never re-asks,
   addendum 130).
3. A re-screen that re-ran the class rules and the CERTIFIED table restamped every verdict without
   reading anything new: a rubber stamp that satisfies the window and checks nothing.
4. The one-source answer re-opened addendum 665 by making the register the deployment authority.
5. The sanctions record was filled by an automated name match over lists that name entities, not
   securities, and read clean while an ownership-sanctioned issuer (50 percent rule) passed.

## 6. Step 1: each option broken alone on our stores

Measured 2026-12-23 on the live tree `C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod` (read only;
live stores out of git, CL-167), code at fd7c4545a. Scripts and outputs: `research/data/R-F358/`
(`measure_stores.py` -> `stores_2026-12-23.json`; `measure_buckets.py` -> `buckets_2026-12-23.json`;
`measure_lapse_holds.py` -> `lapse_holds.json`; `measure_lapse_strict.py` -> `lapse_strict.json`).
Every count is a census, n stated.

### 6.1 The stores (census)

- Screening register: 188 rows, 177 instruments; standing PASS 119, FAIL 42, NEEDS_LOOKTHROUGH 16.
  Standing dates: 2026-08-28 (5 PASS, 5 FAIL), 2026-08-30 (113 PASS, 37 FAIL, 16 NL), 2026-11-19
  (1 PASS, ISUS's ratification). Basis of the PASS rows: 58 issuer certification, 51 class rule, 10
  ratification. 11 instruments re-screened, every one a ratification (10 fx pairs NL -> PASS on
  2026-08-30, ISUS FAIL -> PASS on 2026-11-19); no instrument was ever re-screened by `screen()`.
  Past 120 days today: 0; on 2026-12-29: 176 of 177 (118 of 119 PASS).
- Eligibility registry (`build_default_registry`): 4 records, all CONDITIONAL, S4, no ruling
  authority. BTC-USD/kraken assessed 2026-05-31, expiry 2026-11-30 (183 d), effective EXPIRED today,
  new exposure blocked; ISUS and SPUS/ibkr 2026-07-31 to 2027-01-31 (184 d); XRP-USD/kraken
  2026-08-20 to 2027-02-20 (184 d). At 120 days each would have lapsed 2026-09-28, 2026-11-28,
  2026-11-28, 2026-12-18.
- Prospecting buckets (`data/prospecting/screen_buckets.json`): 1,279 verdicts; approved 1,234,
  pending_screen 29, rejected_permanent 16. APPROVED windows: 1,160 at 91 days (the quarter boundary,
  `scripts/run_prospecting.py`), 74 at 21 days; 74 past their window today (F325's lapse sweep owns
  them, ruled addendum 1701).

### 6.2 R-CL1205-1 — which validity binds a Sharia screening answer

- **V1. Section 29's 120 days, on the register only, a lapsed row dropped.** Broken: 6.3 — dropping
  every lapsed row on 2026-12-29 holds 0 of 49 forward strategies, because `resolve` falls through to
  the universe string; 36 of the 46 distinct forward members never had a register row.
- **V2. 120 days, a lapsed row read as LAPSED (held WAITING ON SCREENING), register only.** Broken:
  on 2026-12-29 it holds 10 of 49 strategies (every strategy with a register member) and the 39
  resting on undated universe strings keep testing: the bound binds the instruments that WERE
  screened and spares the ones that never were. And with no re-screen route (`screen()` never
  re-asks), the 10 stay held for good.
- **V3. The registry's six months (184 d) everywhere.** Broken: contradicts section 29 (G1: where
  the code and the architecture disagree, the code changes); its own comment calls it provisional,
  not a ruling (R4 clause c: that explains the absence of a cadence, never the value). Measured: it
  would hold the same 10 strategies from 2027-03-05, 64 days after section 29 would.
- **V4. No expiry (today).** Broken: section 29, and DR02 S2 (ratified 2026-08-06) *"The list carries
  an assessment date and an expiry"*; 176 of 177 register rows pass 120 days on 2026-12-29.
- **V5. The prospecting gate's quarter boundary on every store.** Broken alone: a quarter boundary is
  counted from the calendar, not the screen, so the register's 2026-08-30 rows would have lapsed on
  2026-09-30 (31 days) and every register member would be held today with no re-screen route; it is
  also shorter than section 29 needs (a bound of 120 is a maximum, so it conforms, but it is a new
  number on stores it was never chosen for).

### 6.3 What a lapse holds (the fall-through, measured)

`lapse_holds.json`: with the register's lapsed rows removed, held strategies are 0 of 49 at every
date and window (2026-12-23, 2026-12-29, 2027-03-05; none, 120, 184). `lapse_strict.json`: with a
lapsed row read as lapsed, held = 0 / 0 on 2026-12-23, 10 / 0 on 2026-12-29 (120 / 184), 10 / 10 on
2027-03-05. Distinct forward members 46: register exact 10, register by base 0, universe only 36.

### 6.4 R-CL1255-1 — which store is the one Sharia eligibility source

- **S-A. The eligibility registry, alone, on every path.** Broken: it holds 4 records; T1/T2 asking
  it would raise `EligibilityAbsent` on 42 of the 46 forward members (only BTC-USD, XRP-USD, ISUS,
  SPUS are registered) and hold or stop nearly the whole forward book; BTC-USD reads EXPIRED.
- **S-B. The screening register, alone.** Broken: re-opens addendum 665 (*"The eligibility registry
  remains the deployment authority"*) and addendum 130 (*"the eligibility registry remains the
  deployment-time authority"*) — a settled ruling it re-opens; and the register has no status model,
  no evidence tier, no certification level, no expiry, which G1-CERT and the pipeline need.
- **S-C. Most restrictive answer across stores wins.** Broken as a one-source answer: it keeps three
  sources and adds a combiner. Measured effect today: none for testing (register and buckets agree
  92 of 92 where they overlap; registry and register agree on ISUS and SPUS), so it costs nothing now
  and decides nothing about which store is the one.
- **S-D. Two stores, two jobs, no precedence (today).** Broken: section 29's sentence; and the
  fourth owner (the buckets) was found here, not by the row: three stores hold screening answers
  with three validity rules (none, quarter boundary, six months).

### 6.5 R-CL1206-1 — an ethical and sanctions status per instrument

Absence re-run on fd7c4545a: no `sanction` or `ethic` store under `data/` or `config/` (the row's
census of 2026-12-09 stands; the measurement scripts above read every compliance store and find no
such field). Real-order reach today: T2 walks to the order edge and stops unless a transport is wired
(`scripts/t2_live_run.py` docstring); `data/forward/ibkr_session.jsonl` reads NOT_AUTHENTICATED at
2026-12-23T23:24:52Z; the eligibility registry's one traded instrument (BTC-USD/kraken) is EXPIRED.

- **E1. Required for every instrument in the universe, Hussain's light-touch review, 30 days.**
  Broken: 1,279 bucket verdicts and 177 register instruments; a 30-day review of each is about 40 to
  45 instruments a day by hand — not light-touch.
- **E2. Not required: the venues screen.** Broken: section 29 names the status; and a broker's own
  screen is not the customer's (step 2's OFSI and OFAC sources).
- **E3. An automated match against the UK and US lists, Hussain reviews hits.** Broken alone: the
  lists name persons, entities and ships, not securities (step 2), so a match needs issuer identity
  per listing, which the universe does not carry for most rows; and the ethical half has no list.
- **E4. Required only where a real order can be placed (T2 transport wired, live), for those
  instruments, 30 days.** Broken alone: nothing records the review, and no order path reads it
  (CL-1167: the senders ask only the class sign-off), so a record with no reader is decorative.

## 7. Step 2: sources, fetched and quoted

Fetched 2026-12-23 by two research legs (`research-leg` agents; full texts saved in the session's
tool-results). Scale: A peer-reviewed and replicated; B practitioner-measured, self-published by
someone selling something (named); C marketing or anecdote; E worth pre-registering. Regulator and
our own governing texts are PRIMARY: they are what the rule IS, not evidence about what works, so
they sit outside the A/B/C/E scale and are marked so. **Graded leg:** two B sources read in full
(G2, G3); no A source exists for a cache-validity period on a Sharia screen (E: step 4's gate).

| # | Source | Read | Grade | What it says, verbatim | Scope |
|---|---|---|---|---|---|
| G1 | ARCH-06 section 29 (vault `01-architecture/S29-integration-architecture.md`) | full | primary (governs, G1) | *"A check may be verified once and its result reused only where the thing it checks changes on a SCHEDULE."* *"Cacheable, with validity: Sharia eligibility 120 days; ethical and sanctions status 30 days"*. *"One active cost source, Sharia eligibility source, authority model and execution state model."* | every reader of a Sharia or sanctions answer |
| G1b | vault `06-reference/fast-path-verified-shortcuts.md` | full | primary (Hussain's own table) | *"Sharia eligibility \| 120 days (your four-month review)"*; *"Ethical and sanctions status \| 30 days (your light-touch review)"* | names the reviewer: Hussain |
| G1c | DR02, vault `03-decisions/DR02-interim-sharia-screening-framework.md`, countersigned 2026-08-06 | full | primary (ratified) | S2: *"The list carries an assessment date and an expiry ... Past expiry, every name is treated as eligibility **unknown** rather than eligible"*. R3: *"No maximum unverified-hold period applies before Stage 2. Basis for R3: no capital is deployed before Stage 2. A paper position holds no asset"*. Carried item 5: *"Ratify the screening basis: which standard, which ratios, which thresholds."* | the interim framework; the cadence stays the appointed authority's to set |
| G1d | ledger addendum 665 (sub-ruling 2), quoted in `research/screening_stage.py` | full | primary (ruled) | *"'Held' means the pass is recorded as WAITING ON SCREENING and is not nominated. A screening request is filed to Hussain's task list (fix class I) ... The eligibility registry remains the deployment authority. The status reads 'screened', never 'compliant'."* | testing column; deployment authority |
| G1e | ledger addendum 130, quoted in `compliance/instrument_screening.py` | full | primary (ruled) | *"the register is consulted before any screen so the same instrument is never searched twice"*; *"the eligibility registry remains the deployment-time authority and nothing here writes to it"* | the creation loop's screening station |
| G2 | MSCI, *MSCI Islamic Index Series Methodology*, July 2025, https://www.msci.com/documents/10199/11c651fc-44a0-2740-be99-2163f074fcce | full | B — MSCI sells index licensing (*"MSCI Inc.'s revenue includes fees based on assets in Index Linked Investments"*) | s3.1: *"MSCI will fully reassess the composition of the Islamic Indexes by applying the Business Activity Screening in Section 2.1 and the Financial Ratio Screening in Section 2.2 to all the applicable securities on a quarterly basis at the Quarterly Index Review."* s2: securities without sufficient financial information *"are considered non-compliant."* | listed equities in an index; no cache-validity period stated |
| G3 | FTSE Russell, *FTSE Yasaar Global Equity Shariah Index Series Ground Rules* v4.6, Feb 2026, https://www.lseg.com/content/dam/ftse-russell/en_us/documents/ground-rules/ftse-yasaar-global-equity-shariah-index-series-ground-rules.pdf | full | B — LSEG sells index licensing; Yasaar is the paid screener | r4.3: *"Yasaar will ensure that all constituents and potential constituents are screened quarterly to determine their Shariah status."* r6.2.2: a constituent that *"ceases to meet the eligibility criteria ... will be removed ... at the quarterly Shariah screening review."* | listed equities; no cache-validity period stated |
| G4 | Yildirim, R. & Ilhan, B., "Shari'ah Screening Methodology — New Shari'ah Compliant Approach", *J. Islamic Economics, Banking and Finance* 14(1), 2018, 168-190, https://mpra.ub.uni-muenchen.de/90277/1/MPRA_paper_90277.pdf | full | C as evidence of divergence (single conceptual paper, its divergence figures second-hand; lead author's affiliation a consultancy) — ARGUES THE OTHER WAY | p.175: *"Consequently, the number of Shari'ah compliant companies fluctuates even within the same index provider over the short period of time."* p.173: *"most of the companies that are screened as SC in accordance with the Shari'ah Advisory Council of Bursa Malaysia (SAC) did not meet DJIMI criteria."* | argues verdicts move with PRICE (market-cap denominators), not with time, and that providers disagree: a calendar window bounds staleness but does not make two screens agree |
| G5 | OFSI, *UK Financial Sanctions General Guidance*, https://www.gov.uk/government/publications/financial-sanctions-general-guidance/uk-financial-sanctions-general-guidance | full | primary regulator text | s1.4: *"UK financial sanctions apply to all persons within the territory and territorial sea of the UK"*; s3.1.1: you must not *"deal with the frozen funds or economic resources, belonging to or owned, held or controlled by a designated person"*; "funds" includes *"publicly- and privately-traded securities and debt instruments, including stocks and shares"*; s2: *"FCDO aims to update the sanctions list within one working day for all new UN and UK listings"* | binds Hussain personally; names no screening frequency |
| G6 | OFSI, *Enforcement and Monetary Penalties Guidance*, gov.uk | first ~100k of ~117.5k chars | primary regulator text | s5.7G: *"OFSI does not prescribe the level or type of due diligence to be undertaken"*; the onus *"for demonstrating that reasonable and appropriate due diligence"* sits with the person; s2.2 (s.146(1A) PACA 2017): *"for the person to have known, suspected or believed any matter is to be ignored"* (breaches from 15 June 2022) | civil penalties need no knowledge; due diligence mitigates, and must be shown — a RECORD is what shows it |
| G7 | OFAC FAQs, Chinese Military Companies (EO 13959/14032), https://ofac.treasury.gov/faqs/topic/5671 | full | primary regulator text | FAQ 861: the bar applies to funds and ETFs *"regardless of such securities' share of the underlying index fund, ETF, or derivative thereof"* | US persons only; an ETF can carry a barred security |
| G8 | OFAC 50 Percent Rule FAQs, https://ofac.treasury.gov/faqs/topic/1521 — ARGUES AGAINST a list-only check | full | primary regulator text | FAQ 402: *"entities are considered blocked if they are owned 50 percent or more (directly or indirectly) in the aggregate"* | a blocked entity need not be on the list by name; OFSI s4.1 holds the same at *"more than 50%"* |
| G9 | OFAC recent actions, 15 July 2025, https://ofac.treasury.gov/recent-actions/20250715 — ARGUES AGAINST relying on the broker | full | primary regulator text | *"an $11,832,136 settlement with Interactive Brokers LLC (IB)"*, the apparent violations including *"processing of trades in securities subject to the Chinese Military-Industrial Complex program"* | IBKR's own screen let barred trades through; says nothing of customer liability |
| G10 | Kraken Global Terms of Service, https://www.kraken.com/legal/global-terms | first ~100k of ~173k chars | primary (the venue's contract) | s7: users are *"solely responsible for monitoring which Digital Assets and Fiat Currency are supported."* | screens the customer and jurisdictions; nothing read on screening assets |
| — | UK Sanctions List (FCDO), https://sanctionslist.fcdo.gov.uk/docs/UK-Sanctions-List.xml; OFAC SDN list | the pages | primary | the UK list holds *"people, entities and ships"*; SDN *"the names of individuals, entities and groups"* | neither names securities: a match needs the issuer |

NOT USED:
- AAOIFI Shari'ah Standard No. 21 (Financial Papers): *"The full text of this standard is available exclusively to AAOIFI members and licensed subscribers"* (https://cis.aaoifi.com/ar/?p=1714). Full text not retrieved; NOT USED. To be asked of amos-assistant if wanted (addendum 1833).
- S&P Shariah Indices Methodology and DJIM Methodology (spglobal.com): HTTP 403 on every URL; a search snippet only; NOT USED.
- Derigs & Marzban (2008), IJIMEFM 1(4):285-303, DOI 10.1108/17538390810919600: subscriber-only, abstract-only, NOT USED (seen only second-hand through G4).
- OFAC, *A Framework for OFAC Compliance Commitments* (2019): the PDF did not render; NOT USED.
- IBKR help pages on sanctioned securities: HTTP 403; a search summary only; NOT USED.

**What the sources change against step 1.** (1) No source sets a cache-validity period in days: the
index providers re-screen QUARTERLY at fixed reviews (G2, G3), which is shorter than 120 days, so
section 29's 120 is a maximum the practice sits inside, not a figure any of them validates; the
prospecting buckets' 91-day quarter window already sits on that practice. (2) G2 treats missing data
as non-compliant and DR02 S2 treats a lapsed list as unknown: both say a lapse must NOT fall through
to an older or undated answer — which is exactly V1's break (6.3). (3) G4 argues a calendar window
cannot reconcile two screens; it bounds staleness only, so the one-source question (CL-1255) is not
answered by any window. (4) The sanctions prohibitions bind the individual (G5), without knowledge
(G6), and the broker's screen has failed before (G9): E2 (rely on the venue) does not survive. But
the lists name entities, not securities, and ownership extends past the names (G8): an automated
match (E3) is an input to a review, never the status. (5) G6 makes the RECORD the thing that matters:
due diligence mitigates only if it can be demonstrated — the gap CL-1206 names.

## 8. Step 3: options refined, and the recommendation

New measurement for this step: `research/data/R-F358/measure_member_dates.py` ->
`member_dates.json` (2026-12-23, live tree): of the 46 distinct forward members, 10 have a dated
register row and 35 a dated prospecting-bucket verdict (all screened 2026-10-01, window to
2026-12-31, re-screened each quarter by F325's sweep); 1 (BTC-USD.CC) has no dated answer anywhere.
So the "36 universe-only" of 6.3 are mostly screened and DATED — in the buckets, which `resolve`
never reads. The fall-through goes to the one undated shelf while a dated one exists.

### 8.1 R-CL1205-1 — RECOMMENDATION: V6

**V6: section 29's 120 days is the MAXIMUM age of any Sharia screening answer a decision reads,
counted from that screen's own date, on every shelf; a lapsed answer reads LAPSED and never falls
through to an older or undated one; LAPSED is held WAITING ON SCREENING for testing and stays
allowed for creation (addendum 665's column for an unscreened instrument); each lapse files the
screening request 665 already rules (fix class I). The appointed authority may set a shorter cadence
(DR02 carried item 5); nothing here sets one.**

Refinements, each tried against step 1's breaks:
- V1's fall-through break -> the "never falls through" clause: DR02 S2 (*"treated as eligibility
  unknown"*) and MSCI s2 (missing data non-compliant) say the same.
- V2's "binds only the screened" break -> every shelf is dated and read: the register by
  `screened_on`, the buckets by `screened_on` (their own `valid_until` already sits inside 120 at
  91 days, so V6 moves NOTHING there), the registry by `assessed_on` (its `expires_on` becomes the
  earlier of its own and assessed_on + 120). An undated universe string is no answer for testing:
  on today's book that is 1 member (BTC-USD.CC).
- V2's "no re-screen route" break -> the route exists twice already: 665's filed screening request,
  and F325's sweep for the buckets. A register row that lapses is re-screened by the same
  instrument's dated bucket verdict where one exists (the newest in-date answer wins, 8.2), and
  otherwise held and filed. Pre-mortem 3 (the rubber stamp) is refused: re-running `screen()`'s
  class table under a new date reads nothing new and is NOT a re-screen.
- V5 (quarter boundary everywhere) dropped: a new number on stores it was never chosen for, and the
  register's August rows would have lapsed in 31 days.

Consequence, measured: on 2026-12-29 the register's 10 forward members lapse (6.3's strict count:
10 of 49 strategies) UNLESS their newest dated answer is in date; registry records: BTC-USD already
EXPIRED; ISUS and SPUS lapse retroactively from 2026-11-28 and XRP-USD from 2026-12-18 — new
exposure blocked on all four. No real order is reachable today (T2 has no transport; IBKR
NOT_AUTHENTICATED), so the registry change moves no live position. DR02 R3's handling applies to the
forward book: positions held under lapsed eligibility are marked and Stage-1 edge is reported both
ways.

### 8.2 R-CL1255-1 — RECOMMENDATION: S-E

**S-E: the eligibility registry is section 29's one Sharia eligibility source — as addenda 130 and
665 already rule (*"remains the deployment authority"*) — and the screening register and the
prospecting buckets are its screening EVIDENCE, not further sources. One answerer gives every reader
the same answer for (instrument, venue, as_of), in one written order: (1) a registry record covering
the date governs, and an EXPIRED or blocking registry record is never rescued by a screening PASS;
(2) without a registry record, the NEWEST in-date screening answer across the register and the
buckets (V6's 120 days) — SCREENED, good for creation and testing, never for an order; (3) else
NO_RECORD, held. A real order (T2 with a transport, live) needs a registry record (CL-1167's door).**

Refinements: S-A's break (the registry holds 4 records) is met by step (2): testing keeps its 45
dated members, orders do not. S-B's break (re-opens 665) is avoided: the registry stays the
authority. S-C (most restrictive) is kept only inside step (1)'s "never rescued" clause; across the
two screening shelves the NEWEST answer wins, not the most restrictive, because a later screen of
the same instrument is the record that supersedes (the register's own fold already reads a
ratification over a screen). S-D's fourth owner is named in the answer, so the buckets cannot drift
apart unseen. Duplication check: the answerer is `research/screening_stage.resolve` extended (one
function, already the one reader of the screening status), not a new module; the registry's
`resolve` is called, not copied.

### 8.3 R-CL1206-1 — RECOMMENDATION: E5

**E5: an ethical and sanctions status is required per instrument only where a real order can be
placed (T2 with a transport wired, and live), for those instruments: Hussain's light-touch review
(the fast-path table names it his), recorded per instrument in one append-only store with the
reviewer, the date, the lists checked and the issuer identity checked, valid 30 days (section 29),
and READ by the order door that CL-1167 builds, so a missing or lapsed status refuses the order.
The review is aided by an automated match of the issuer against the UK Sanctions List and the OFAC
SDN and NS-CMIC lists, an INPUT that names hits and never sets the status; the record states its
limit (ownership past 50 percent is not on the lists, G8). T1 paper needs none: DR02 R3's basis (*"A
paper position holds no asset"*), and nothing is dealt (G5's prohibition is on dealing). The ethical
half has no list and is Hussain's to define in the review; the Sharia business screen is not a
substitute (section 29 names them apart).**

Refinements: E1's load break (about 1,279 instruments every 30 days) is met by scope: the
instruments with a real order path today number 0 (no transport), and at go-live they are the T2
nominations, not the universe. E2's break stands (G5, G6, G9). E3 is kept as an input only. E4's
"record with no reader" break is met by binding the record to CL-1167's door, which that row's own
build owes; until it lands, the record is kept and its absence is surfaced, not enforced.

### 8.4 Break-test before adopting (addendum 411's seven items)

- **Reused holdout:** none; no fitted figure. The measurements are censuses on today's stores.
- **Hindsight labels:** the "lapse" counts are computed from screen dates only, as a decision on
  the day would see them; no outcome is used.
- **Small N per cell:** 46 forward members, 4 registry records, 92 overlaps; stated as censuses.
  ~~The 10-of-49 hold is exact for today's book and moves with it.~~ *(restated 2026-12-24:)* The 10-of-49 hold is 6.3's strict count of a register-only lapse on today's book; under S-E's newest-across-shelves order it is an upper bound (section 10, leg B), and either count moves with the book.
- **Uncounted trials:** five validity options, four source options, four sanctions options, each
  reported; nothing dropped silently.
- **Cost differences:** V6 holds up to 10 forward strategies from 2026-12-29 until re-screened (a
  testing delay, no money); S-E costs nothing today (no disagreement measured); E5 costs one review
  per order-path instrument per 30 days, 0 today.
- **A settled ruling it re-opens:** V6 meets addendum 130's *"never searched twice"*: that rule
  bounds repeated searches INSIDE a valid screen; section 29 (ARCH-06, G1) bounds the validity, and
  130 does not say a screen is valid forever. Stated for Hussain as the one place two of his rules
  touch. S-E re-opens nothing (it writes down 130 and 665). E5 re-opens nothing.
- **An existing module it duplicates:** V6 and S-E extend `screening_stage.resolve` and the registry's
  `resolve`; F325's sweep is reused for the buckets; 665's screening request is reused for the
  filing. E5's store is new (the census of 6.5 finds no owner) and is written through
  `governance/locked_append`.

**Recommendation, stated with its reason:** V6, S-E and E5 together. V6 because section 29 governs
(G1) and DR02 S2 forbids a lapse falling through; S-E because addenda 130 and 665 already name the
registry the authority and only the order of the screening shelves was unwritten; E5 because the
sanctions duty binds Hussain personally and only a dated record of his review demonstrates it (G6),
while T1 paper deals nothing. **Simulation leg:** `scripts/mc_r_f358_screening_validity.py` (step 4).

## 9. Step 4: pre-registration (committed alone, before the gate)

**Gate:** `scripts/mc_r_f358_screening_validity.py`, to be committed ALONE after this section, printing
one JSON object to stdout and writing nothing; the results commit saves that output under
`artifacts/mc_r_f358/`. Seeds: fixed 358 and 20261224, and one fresh 32-bit seed drawn from the OS at
run time and printed. Every number below is fixed before the gate exists.

**Leg A — R-CL1205-1, validity on a changing screen (simulation).** N = 2,000 synthetic instruments,
horizon 730 days. Each has a true status (eligible / not) that flips as a Poisson process at rate
lambda per year, lambda in {0.08, 0.20, 0.40} (chosen a priori: from one flip in twelve years to one
in two and a half; no source measures a per-instrument flip rate for our classes — G4 says verdicts
"fluctuate", G2/G3 re-screen quarterly — so lambda is a grid, not an estimate). Every instrument is
screened correctly on day 0. Policies:
- NONE: the day-0 verdict stands forever (the register today).
- V1: 120-day window, a lapsed answer falls through to an undated answer equal to the day-0 verdict
  (6.3's fall-through). RED plant.
- RUBBER: 120-day window, the re-screen restamps the old verdict without reading the truth (pre-mortem 3). RED plant.
- V6: 120-day window; at lapse, testing is held D days, then a true re-screen reads the current status
  and opens a new 120-day window. D = 14 days (the approval pack's 10-business-day target resolution,
  `eligibility_registry.HOLD_TARGET_RESOLUTION_DAYS`, primary source cited there). GREEN twin of V1
  and RUBBER: same path, the one difference being a true re-screen at lapse.
- W184: as V6 with a 184-day window (the registry's provisional six months).
Metrics per instrument-year: WRONG = days testing is allowed while the true status is not eligible;
HELD = days held at a lapse.
Criteria (all on every seed):
- K1: V6 WRONG <= 0.5 x NONE WRONG at every lambda.
- K2 (plants RED): V1 WRONG and RUBBER WRONG each >= 0.95 x NONE WRONG at every lambda (the gate sees
  them as no expiry at all).
- K3: V6 WRONG <= W184 WRONG at every lambda.
- K4: V6 HELD <= 45 days per instrument-year (derived: D / (120 + D) x 365 = 38.1; 45 allows sampling).
**Prediction:** K1-K4 hold; V6 WRONG is about 1/4 to 1/3 of NONE's at lambda 0.20.

**Leg B — R-CL1255-1, the one answerer, replayed on the frozen measured state.** Inputs, committed
before this section: `research/data/R-F358/member_dates.json` (46 forward members, their newest dated
answer and shelf) and `stores_2026-12-23.json` (the 4 registry records). The gate implements S-E's
order: (1) a registry record covering the date governs and is never rescued; (2) else the newest
in-date (120-day) screening answer across register and buckets, testing only; (3) else NO_RECORD.
Plants: P-RESCUE (a planted register PASS for BTC-USD rescues its EXPIRED registry record for an
order) and P-FALLTHROUGH (a lapsed answer falls through to the undated universe) — each must change
the answer the gate's checker expects, i.e. RED. GREEN twin: S-E on the unplanted state.
Criteria: B1 the twin gives an order answer of BLOCKED for BTC-USD/kraken on 2026-12-23; B2 both
plants RED; B3 the twin's held member count on 2026-12-23 is exactly 1 (BTC-USD.CC).
**Prediction:** B1-B3 hold; on 2026-12-29 the twin holds between 1 and 11 members (the 10 register
members can lapse; bucket answers screened 2026-10-01 stay in date to 2027-01-29).

**Leg C — R-CL1206-1, the order door's reading of a status (planted run, no figure moves; 30 days is
ARCH-06's).** A deterministic door over a synthetic record set: P-NOREADER (a status store exists and
the door does not read it: an order on a lapsed or missing status passes) and P-LISTSTATUS (a clean
list match sets the status, so an issuer owned over 50 percent by a designated person passes) RED;
GREEN twin: E5's door (an in-date reviewed status required; a list match is an input only).
Criteria: C1 both plants RED; C2 the twin refuses every lapsed, missing or unreviewed status and
admits every in-date reviewed one.

The gate exits 0 only when every criterion holds on every seed. Results are written against this
section's commit; a criterion that fails is reported as failed, and the recommendation is restated,
not the criterion.

## 10. Step 4: results (against the pre-registration b8743eba)

~~Gate `scripts/mc_r_f358_screening_validity.py`, committed alone at 67f75114 after the pre-registration b8743eba and not edited since; run from those committed bytes on 2026-12-23 (23:5xZ), output saved whole as `artifacts/mc_r_f358/run_2026-12-24.json`.~~ *(restated 2026-12-24, see the last dated note:)* The gate is the file
`scripts/mc_r_f358_screening_validity.py`. Its only commit is 67f75114, which carries that file alone and
follows the pre-registration commit b8743eba. It was run unedited at 2026-12-23T23:58:30Z. Its whole
stdout is the record file `artifacts/mc_r_f358/run_2026-12-24.json`. Seeds 358, 20261224 and
fresh 2169503036. **Verdict GREEN, exit 0: every criterion held on every seed.**

**Disclosed:** before the gate's commit, one smoke run of the uncommitted script (fresh seed 1) showed
B3 failing for a counting slip: leg B counted only the answer HELD as held, so BTC-USD.CC, whose
testing answer is BLOCKED on its EXPIRED registry record, was missed. The count was changed to every
answer other than ALLOWED, which is what section 9's "held member count" means; no criterion, number,
plant or input moved, and the gate was then committed and run as above.

**Leg A (R-CL1205-1), WRONG days per instrument-year (seed 358; ~~the other two seeds within 0.6~~ the other two seeds within 0.6 for V6 and up to 2.2 for NONE, W184 and the plants — see the dated note below):**

| lambda | NONE | V1 (plant) | RUBBER (plant) | V6 (twin) | W184 | V6 / NONE | V6 HELD d/yr |
|---|---|---|---|---|---|---|---|
| 0.08 | 26.9 | 26.9 | 26.9 | 3.7 | 5.8 | 0.14 | 35.0 |
| 0.20 | 55.1 | 55.1 | 55.1 | 8.0 | 12.9 | 0.14 | 35.0 |
| 0.40 | 90.2 | 90.2 | 90.2 | 14.9 | 22.9 | 0.16 | 35.0 |

K1 (V6 <= 0.5 NONE) held, V6/NONE 0.14-0.16 on every seed. K2 held: both plants are EXACTLY NONE —
a window whose lapse falls through, or whose re-screen restamps, is no expiry at all. K3 held: W184
lets through 1.4 to 1.6 times V6's wrong days. K4 held: 35.0 days held per instrument-year (14 days per
134-day cycle over a 730-day horizon), under 45. **The prediction missed in the favourable direction:**
V6 was predicted at about 1/4 to 1/3 of NONE at lambda 0.20 and measured 0.14-0.15.

**Leg B (R-CL1255-1):** B1 held (BTC-USD/kraken order BLOCKED on the EXPIRED registry record); B2 held
(P-RESCUE turns that order ALLOWED; P-FALLTHROUGH holds 1 member on 2026-12-29 against the twin's 10);
B3 held (exactly BTC-USD.CC on 2026-12-23). On 2026-12-29 the twin holds 10 members (the nine 2026-08-30
register equities AAPL, AMD, AVGO, CAT, COST, DE, LIN, MSFT, TJX, and BTC-USD.CC), inside the predicted
1-11. ISUS is not held: its registry record governs (CONDITIONAL to 2027-01-31). Limit, as the gate
prints it: the frozen input carries one shelf per member, so the newest-across-shelves order is
exercised by leg A and the plants, not by this replay — a register equity with a newer in-date bucket
answer would NOT be held under S-E, so 10 is an upper bound.

**Leg C (R-CL1206-1):** C1 held (P-NOREADER passes 308-325 of 400 records it should refuse;
P-LISTSTATUS 223-239); C2 held (the twin admits exactly the in-date reviewed records, 75-92 of 400, and
refuses every other).

**What the results do to the recommendation:** nothing is restated. V6, S-E and E5 stand as section 8
gives them.

**Simulation leg:** scripts/mc_r_f358_screening_validity.py (R24 literal; plants V1, RUBBER, P-RESCUE,
P-FALLTHROUGH, P-NOREADER, P-LISTSTATUS RED; twins GREEN; fixed and fresh seeds).

## 11. Reconciliation (code, vault, research) and triangulation

| Grade | Sources in this note |
|---|---|
| B | G2 MSCI Islamic methodology; G3 FTSE Yasaar ground rules (both sell index licensing) |
| C | G4 Yildirim and Ilhan 2018 (argues the other way) |
| primary | G1 ARCH-06 s29, G1b fast-path table, G1c DR02, G1d addendum 665, G1e addendum 130, G5-G10 regulator and venue texts |

- **Code against vault.** The code holds three screening shelves with three validity rules (none,
  quarter boundary, six months); the vault rules one source and 120 days (s29) and "past expiry ...
  unknown" (DR02 S2). Why they disagree: an UNBUILT INTENT (s29's validity was never wired to the
  register, built 2026-08-28 for a "never ask twice" efficiency) and a STALE DOCUMENT (the registry's
  six months predates s29's fast-path amendment and calls itself provisional).
- **Vault against research.** No source sets a validity in days; both B sources re-screen quarterly,
  inside s29's 120. Nothing the research found overturns s29: the 120 stands as a maximum.
- **Research against code.** G2's "missing data non-compliant" and DR02 S2 agree with the code's
  prospecting gate (fail-closed pending) and disagree with `screening_stage.resolve`'s fall-through.

**Agreement:** the three legs AGREE that a lapse must not fall through (measured: 0 of 49 held by the
fall-through; simulated: the fall-through plant equals no expiry; sourced: DR02 S2 and MSCI s2) and
that the registry is the authority (addenda 130 and 665; S-E's replay blocks the one expired record).
They DISAGREE on one point, stated rather than resolved: the sources re-screen quarterly while s29
allows 120 days; V6 takes s29's 120 as the maximum, leaves the shorter cadence to the appointed
authority (DR02 item 5), and the prospecting buckets keep their quarter. On sanctions the sources and
the simulation agree a list match is an input, not a status (G8; P-LISTSTATUS RED); no measurement of
our own bears on it beyond the absence census (6.5) and today's zero order-path instruments.

## 12. The asks, as they go to Hussain through amos-assistant

- **R-CL1205-1** — Does ARCH-06 section 29's 120 days bind every Sharia screening answer (register,
  buckets, registry), counted from the screen's own date, a lapse held WAITING ON SCREENING for testing
  with no fall-through and creation still allowed? Recommendation V6: yes. Basis: s29 (G1), DR02 S2,
  section 10 leg A.
- **R-CL1255-1** — Is the eligibility registry section 29's one Sharia eligibility source, with the
  register and the buckets as its screening evidence, answered in S-E's order? Recommendation S-E: yes.
  Basis: addenda 130 and 665, section 10 leg B.
- **R-CL1206-1** — Is an ethical and sanctions status required per instrument only where a real order
  can be placed, as your light-touch review recorded per instrument for 30 days and read by the order
  door? Recommendation E5: yes. Basis: s29, the fast-path table, OFSI and OFAC texts (G5-G9), section 10
  leg C.

*Dated note, 2026-12-24 (session A8):* section 10's Leg A caption said the other two seeds were "within 0.6" of seed 358. `tools/verify_claims.py` read it WRONG against `artifacts/mc_r_f358/run_2026-12-24.json` (*"NONE differs by up to 2.1 across seeds"*). Checked by reading the record: V6 spans 3.65-4.18, 7.98-8.43, 14.37-14.89 (within 0.53); NONE spans 26.03-26.86, 54.71-56.50, 88.13-90.25 (up to 2.12); W184 up to 1.21. The caption is struck and restated; no criterion, ratio or recommendation changes (every V6/NONE ratio is 0.136-0.163).

*Dated note, 2026-12-24 (session A8):* the gate record is named `artifacts/mc_r_f358/run_2026-12-24.json` but was written 2026-12-23T23:58:30Z (file mtime; results commit a7008e5e at 23:59:36Z): the name carries the wrong day, and the record is append-only so it is not renamed. `tools/verify_claims.py`'s second run read section 10's first sentence WRONG with *"Artifact path is mc_r_f358, not mc_f358"*; checked by grep: the note never writes `mc_f358`, and the cited path is the file's path, so that verdict is a misread, recorded here rather than argued with. R1 re-fetch: S01-S03 (MSCI, FTSE Yasaar, MPRA PDFs) and S09 (the UK list XML) UNFETCHABLE by the re-fetcher (compressed PDF, size cap); they were read in full by the research leg from the saved PDFs, and the quotes in section 7 are as that leg reported them.

*Dated note, 2026-12-24 (session A8):* the verifier's misread of section 10's first sentence was left standing by the note above, and `tools/ask_readiness.py` holds a WRONG verdict until the claim is corrected and checked again; so that sentence is struck and restated in four plain sentences (same facts: the gate file, its one commit 67f75114 after b8743eba, the run time, the record path), and `tools/verify_claims.py` is run again.

*Dated note, 2026-12-24 (session A8):* `tools/verify_claims.py`'s third run read 8.4's "The 10-of-49 hold is exact for today's book" WRONG (*"one shelf per member, so 10 is only an upper bound"*). Right: exact for the register-only lapse of 6.3, an upper bound under S-E. Struck and restated in place.
