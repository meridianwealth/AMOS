# R-F358 — three Sharia and sanctions asks: R-CL1205-1 (which validity binds a Sharia screen), R-CL1255-1 (which store is section 29's one Sharia eligibility source), R-CL1206-1 (an ethical and sanctions status per instrument) (F358-SCREENING-KEPT-KINDS, session A8, worktree wt-A8, 2026-12-23)

Research only. All three rows carry [COMPLIANCE] and are kept kinds (drill step 6: compliance —
STOP, park for the sitting), so nothing here is built: the four steps are run so the asks reach
Hussain READY, through amos-assistant. CL-1441, the cluster's fourth row, is FIXED (b4454d15,
addendum 1877) and not touched. AMOS is Sharia-SCREENED, never compliant; nothing here asserts
otherwise (S13, G1-CERT). Data and scripts: `research/data/R-F358/`.

**Four-step: step 1 of 4**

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
