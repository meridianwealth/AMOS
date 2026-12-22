# R-F03-11 — CL-1441 (a bare screening key read across listings) and CL-1483 (creation keeps the weekend FX bars the forward path drops)

Session A8, worktree wt-A8, F03-DATA-GATE-GATES-NOTHING hand #11 (dispatched 2026-12-22, batch B-2026-12-21).
Both rows are engineering with no ruling. The hand's four ruling rows are handled elsewhere:
CL-1205, CL-1206 and CL-1255 move to a kept-kinds cluster under addendum 1798 (amos-assistant's word to
A8, 2026-12-22), and CL-1171 gets its own four-step note.

---

## CL-1441

### Route (R4, in order; the claim with its FILE and QUOTE)

The claim: `adaptive_apex/research/screening_stage.py` `resolve` reads a register row written for one
listing as the verdict for every listing that shares its base: *"keys = (sym, sym.split(".")[0]) if "." in sym else (sym,)"*.

1. **Our own cached data.** `data/compliance/screening_register.jsonl` through `instrument_screening.standing`:
   177 keys, 11 of them bare (EFA, GSG, IEF, ISDW, ISUS, SGLN, SPRE, SPSK, SPUS, SPY, VNQ), every other key
   suffixed `.US`, `.CC` or `.FOREX`. ISUS's row describes one fund by ISIN (*"ISIN IE00B296QM64 (IBKR conid
   59731455)"*), a London listing, while SPY's is a US fund. So a bare key is not one exchange's spelling.
2. **The failing thing's own docstring.** *"The register keys are mixed (bare `SPY`, suffixed `CEF.US`), so
   both spellings are tried."* The fallback was written so that a suffixed listing finds the bare row
   written FOR it. It says nothing about a listing the row was not written for. That is the gap.
3. **Provenance and scope.** Vendor spelling (R-CL1432 S1, B, EODHD sells the data): *"SYMBOL.EXCHANGE"*;
   the suffix is part of the identity. Against it (R-CL1432 S3, same vendor): *"The .US suffix may be
   omitted"*, a request default for `.US` only. ISUS, ISDW and SGLN are London funds, so the register does
   not follow that default either.
4. **Who consumes the value.** Three callers: `creation_gate` (line 252, what creation spends on),
   `family_scope` (line 449, the PASS-equities set), and `forward_holds.screening_of` and `screening_held` (the
   T1 and T2 testing hold).
5. **The store of what happened.** Measured below: no consumer resolves through a bare key today.
6. **Ledger.** CL-1432 (fixed 9015c46d) fixed the same shape in three fabric joins. F03 sub-ruling 2
   (addendum 665) is the status table this read feeds.

Step 1 answered the claim, and step 4 widened it: the row looked only at creation, but the forward
hold reads the same function.

### Differential

- **G1. Cross-listing attribution.** The fallback gives a row to a listing nobody screened. Evidence for:
  7 namesake bases in the universe (ASML, AZN, BHP, RIO, ROP, SAP, SU), and SU is two different issuers.
- **G2. Bare keys are the defect, and should be suffixed.** Evidence against making this the fix:
  rewriting keys means appending to a compliance store (S6, and a kept kind), and the vendor itself
  writes bare `.US` spellings (S3). The keys are fine; the read is wrong.
- **G3. No gap, since nothing resolves through a bare key.** This is ruled out by R4 clause (c): a
  measured zero today explains the absence of an error, not its impossibility. The fallback arms itself
  the first time a namesake listing enters the universe. Universe listings that already carry the base
  of a bare key, e.g. `SPY.US` (written 111 times in code), would be read by the same path.

The separating evidence is the register's own rows: ISUS is a London fund and SPY a US one. No single
suffix rule (G2's repair) is true of both, so the read must ask which listings the bare key could
mean. That is G1.

### Gap (R3)

**Missing:** a rule for when a bare register key may speak for a suffixed listing. **Today, without it:**
any suffixed listing that has no row of its own takes the bare base's verdict, whatever its exchange or
issuer. The verdict can be PASS (it admits an unscreened listing to testing) or FAIL (it starves a clean
namesake of creation).

### Classification (drill step 6)

Engineering. It touches the screening read, but no register row, verdict or ruled status table moves,
and no money, venue, universe, amendment, append-only rewrite or external send is involved. **No new
number.** The ambiguity rule is a count of listings (one, or more than one), not a threshold.

### Pre-mortem — "this was built and failed within a month: why?"

- A caller passes no listing set, the default sees only the register, and a universe namesake still
  resolves. Covered: every caller in the estate passes the universe's keys, and a plant asserts it.
- An intended bare read (`SPY.US` from bare `SPY`) stops resolving, and a FAIL fund gets creation budget.
  Covered: with one listing of the base, the read is kept, and a GREEN twin pins it.
- A namesake listing that now falls through to NO_RECORD is held silently. Covered: the detail names the
  bare key and the listings that share its base, so the hold says what to screen.

### Measured on our stores (derived from data, live tree, read-only, 2026-12-22)

`research/measure_cl1441_bare_key.py` over `C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod`, output
`research/data/R-CL1441/measure_20261222.json`:

- 177 register keys, 11 bare.
- Universe `universe_u-2026-12-22.json`: 1,187 listings, **0** resolve through a bare key, and 0 carry the
  base of a bare key.
- T1 registry (`data/tester/registry.jsonl`): 49 rows, **0** members resolve through a bare key. One
  member is bare `ISUS` itself and reads its own row.

This is a census, n = all, not a sample.

### Research, graded

| Grade | Source (what it sells) | Quote | Bears on |
|---|---|---|---|
| B | EODHD, "API for historical data and volumes", carried from R-CL1432 S1, read in full there (sells the data) | *"SYMBOL.EXCHANGE"* | the suffix is part of the identity, so a base alone names no listing |
| B | EODHD historical-data page, R-CL1432 S3 (same vendor). **Argues the other way** | *"The .US suffix may be omitted"* | a bare key may mean one listing; this is why one listing of the base keeps the bare read |
| E | the ambiguity rule itself (one listing of a base reads the bare row; two or more read none) | — | chosen a priori: it is the weakest rule that serves both S1 and S3 on the register as written |

### Reconciliation

- **Code:** tries the bare key for any suffix.
- **Vault:** the row asks that a verdict never be read across listings.
- **Research:** a bare spelling may mean exactly one listing (S3), and a suffix is identity (S1).

They disagree because of an **unbuilt intent**. The docstring's *"both spellings are tried"* was written
for the one-listing case and never asked how many listings a base has. The reconciled rule keeps the
bare read where the base is unambiguous and refuses it where it is not.

---

## CL-1483

### Route (R4, in order; the claim with its FILE and QUOTE)

The claim: the creation loop judges FX strategies on daily series that still carry weekend-dated closes,
which the forward stages drop. `adaptive_apex/testing/forward_series.py` `off_session`: *"The vendor
stamps FX daily bars on Saturdays and Sundays (CL-966), and the paper step loop stepped each as a
trading bar"*. Addendum 1767 LEFTOVERS: *"creation backtest still reads weekend FX bars the forward stage
drops"*.

1. **Our own cached data.** Measured below: 155 of 157 FX daily caches carry weekend-dated bars.
2. **The failing thing's own docstring.** `off_session` says it was built *"so the creation-side join and
   the paper step cannot disagree about which days traded"*. The creation-side JOIN is
   `series_clock.align`, which serves multi-series joins. The single-instrument creation series in
   `scripts/loop_background.py` `prepare_instrument` calls neither.
3. **Provenance and scope.** R-CL1113's sources (carried below) scope the rule to venues with a session
   calendar. Crypto is always open and keeps every bar, and sub-day intervals are untouched.
4. **Who consumes it.** `prepare_instrument` returns the series that the gate, the screen and the judge
   (`single_returns`, `judge_survivor`) read. The judge's held-book replay reads `cell_ctx.series`, which
   is that same prepared series.
5. **The store of what happened.** The judged rows' `data.source` digest names the cache bytes, not the
   consumed series. The consumed series' digest is computed in `judge_survivor`, so a dropped bar changes
   it, and that is visible.
6. **Ledger.** Addendum 1767 (CL-1113) left this as its LIMIT.

Step 2 answered the claim.

### Differential

- **G1. The creation prep lacks the venue-session drop.** Evidence: `grep off_session` finds it only in
  `forward_series.py`, and `prepare_instrument` reads `get_bars`, then the trusted prefix, first-block,
  print repair and TRUNCATE, with no session rule.
- **G2. The cache should not hold weekend rows (fix the writer).** Evidence against: the vendor writes
  them (R-CL966). Dropping them at the writer would rewrite every FX cache and its fingerprint for every
  reader, including the forward path that already drops at read. The forward fix chose the read side
  on the same evidence, and one rule at one depth is the consistent repair.

G1 is separated by the forward path's own choice. The read-side rule exists and is called on one path
only.

### Gap (R3)

**Missing:** creation's daily series is not cut to the venue's session calendar. **Today, without it:**
every FX cell is fitted, screened and judged on a series that includes weekend closes, 27,883 of them
with a real move. The forward stage then steps the same strategy without those closes, so creation and
forward judge two different series under one name.

### Classification (drill step 6)

Engineering. No money, venue order, universe, compliance, amendment or external act. **No new number:**
the session calendar and the drop rule are CL-1113's, reused. The series fingerprint of FX cells changes
for new trials. That is a data change the fingerprint records (see the break-test), not a figure.

### Pre-mortem — "this was built and failed within a month: why?"

- **The drop sits above the trusted-prefix cut, which counts from the start, and cuts the wrong bar.**
  Placement: after `trusted_reading`, which cuts a PREFIX, so dropping interior dates afterwards cannot
  move what it declared trusted.
- **Count-based holdout boundaries move for FX cells, so a held-out window overlaps an earlier
  development window.** The boundary is computed per trial from the series. A re-judged cell is a new
  trial on a new fingerprint (`series/fingerprint.py`), so this is recorded, not reused silently. This is
  break-test item 1.
- **A non-FX venue with a calendar (equities) loses bars.** Equity daily caches carry no weekend rows
  (measured on the FX set only); `off_session` drops calendar holidays too. Covered by a GREEN twin on an
  equity series with a weekday holiday it does carry, if any. See the plant notes.

### Measured on our stores (derived from data, live tree, read-only, 2026-12-22)

`research/measure_cl1483_weekend_bars.py` over `data/cache/*_FOREX_daily.csv` (the 1d files `get_bars`
serves for `.FOREX`), output `research/data/R-CL1483/measure_20261222.json`:

- 157 FX daily caches, **155** carrying weekend-dated bars.
- **34,943** weekend bars in all, **27,883** of them with a close that differs from the bar before.
- `off_session` drops exactly those 34,943 (0 weekend bars kept, 0 weekday bars dropped on FX).

This is a census.

### Research, graded (carried from `research/R-CL1113-weekend-bar-step.md`, which carried them from R-CL966; read in full there, not re-fetched)

| Grade | Source (what it sells) | Quote | Bears on |
|---|---|---|---|
| B | Cboe FX, trading hours (sells FX spot trading) | *"Sunday 5:00 p.m. ET"* to *"Friday 5:00 p.m. ET"* | no spot session on a Saturday UTC day |
| B | EODHD end-of-day API (sells the data) | *"Crypto and forex pairs trade around the clock, so their last bar is the current UTC day"* | how weekend rows enter the cache |
| B | EODHD FAQ (same vendor) | *"Forex operates 24 hours a day, five days a week."* | the vendor contradicts its own weekend rows |
| C | **Argues the other way.** IG, weekend trading (sells weekend CFDs) | *"Weekend prices for indices, forex and gold are quoted separately to their weekday counterparts."* | weekend quotes exist, but in a separate retail market; never leaned on |

### Reconciliation

- **Code:** forward drops, creation keeps.
- **Vault:** CL-1113 ruled the drop for the forward path, and its LIMIT names creation.
- **Research:** spot FX has no weekend session.

They disagree because of an **unbuilt intent**: the rule was meant to make creation and paper agree,
and it was wired on one side only.

---

## Simulation leg and agreement (both rows)

No figure, threshold or policy moves in either row: CL-1441 refuses an ambiguous read, and CL-1483 wires
an existing ruled rule to a second path. The census stands in for a Monte Carlo.

**Simulation leg (planted run):** tests/test_cl1441_bare_key.py

**Simulation leg (planted run):** tests/test_cl1483_creation_off_session.py

**Agreement:**
- **CL-1441.** Code, vault and research agree that a suffix is identity. They disagree only on whether a
  bare spelling may mean one listing. The vendor says it may (S3), and the reconciled rule allows it
  where the base has one listing. The census agrees that nothing moves today.
- **CL-1483.** All three legs agree: no weekend session (research), drop at read (CL-1113's ruling), and
  creation not yet wired (code). The census shows the size (34,943 bars). No leg disagrees.

---

## CL-1483 blast leg, and the build it decides (2026-12-22)

`research/measure_cl1483_non_fx_drops.py` (output `research/data/R-CL1483/non_fx_drops_20261222.json`)
measured what `off_session` would drop if creation called it on NON-FX daily caches:

| Venue | Bars dropped |
|---|---|
| US | 17,955 (716 of 741 caches) |
| LSE | 307 |
| TSX | 208 |
| ASX | 62 |

By year, only 9 of these drops are 2022 or later, all on LSE 2022-05-30, which was a trading day: the
Spring bank holiday moved to 2 June for the Jubilee. The rest are sessions the calendar reads as
holidays by applying today's rules to past years. For example AAPL.US loses 2019-06-19, 2020-06-19 and
2021-06-18, Juneteenth before NYSE observed it from 2022. The UK `_observed` also moves a Saturday
holiday back to the Friday, the US convention, so the trading day 2021-12-24 reads closed.

**That is a separate defect (clause (a): two owners disagree, the calendar and the venues' own
prints).** It is drafted at the door
(`research/data/R-CL1483/door_draft_calendar_history.json`, dry run clean) and goes in when the door
units are free.

**The build therefore wires the WEEKDAY leg only** at creation. `off_session` gains a keyword `holidays`
(default True, so the forward path is unchanged), and `prepare_instrument` passes False. For FX the two
are identical: the measured FX drops are exactly the weekend bars. So the row is closed in full on its
own scope, and the holiday leg waits on the calendar fault.

**Plants** (drill step 12; on 79915398, `research/data/R-CL1441/plants_on_head_79915398.txt`):
`tests/test_cl1441_bare_key.py` and `tests/test_cl1483_creation_off_session.py`, 19 collected. The 10
plants fail and the 9 twins pass, each plant failing for its own reason: a weekend date present, no
reading recorded, no `holidays` keyword, or a bare read made across listings.

**Fixtures this build will move.** `tests/test_cl941_cl948_first_block.py` and
`tests/test_cl97_print_repair.py` drive `prepare_instrument` on `CHFZAR.FOREX` with CALENDAR-day series,
which FX never prints after CL-1113. They are re-run at the build, and any that move are recorded with
their counts before and after. A fixture is corrected by function identity to weekday dates only where
it asserts on dates the venue never trades.
