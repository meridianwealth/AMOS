# R-F85 four steps — R-CL286-3 (what act on the account makes the US grade read R) and R-CL797-1 (what E2-3 stays open on)

Session A14, worktree wt-A14, opened 2026-12-02 ~23:55Z. Hand F85-US-REALTIME-ENTITLEMENT, unpooled by ledger addendum
1551 (Hussain, verbatim: *"send all the remaining rulings to finish th four step methods"*). The build behind both asks is
`research/R-CL286-entitlement-reader.md` (a05c017e, addendum 1521); it is read here and not redone. This note carries
only the four steps of the two asks.

**Four-step: step 1 of 4**

## 1. Step 1 — every option broken alone, measured on our stores

**Measured on this tree, derived from data:** `research/measure_f85_four_steps.py --live <live tree>`, record
`artifacts/f85_four_steps/step1_run1.json`, run 2026-12-02 ~23:59Z. Stores read, never written:
`data/health/ibkr_quote_spreads.jsonl` (every sample's raw field 6509) and `data/forward/ibkr_session.jsonl`; and
`apex_harness.run_scenario("E2-3")` on this tree.

### 1.1 What the stores say, before any option

| # | Measurement | Value |
|---|---|---|
| M1 | Raw 6509 strings, US equities (AMD, CHRW, AIQUY, ATEYY, SPY; 2026-09-30 and 2026-10-20) | `DPB` 55, `DB` 30, `DP` 29, absent 8. **Never `N`, never `R`** |
| M2 | Raw 6509, FX (CHFZAR, EURUSD, XAUUSD; 2026-09-29 to 2026-10-20), same account, same Web API endpoint | `RB` 196, absent 33. **Realtime through the API** |
| M3 | Raw 6509, non-US equities (ISUS, SGLN, 0700.HK) | `DPB` 6, `DB` 3, absent 1 |
| M4 | US two-sided samples placed in the New York session after the 15 min delay (phases a priori: OPEN first 30 min, CLOSE last 30, MID the rest) | 99 samples: MID 22 (AMD 17, CHRW 5), **OPEN 0, CLOSE 0**, OUTSIDE 77 |
| M5 | Samples whose session phase changes when the stated delay is applied | **45 of 99** |
| M6 | AUTHENTICATED spans of the session record | 2026-11-30T15:17Z to 2026-12-01T00:20Z (all of that US session); 2026-12-02T13:14Z (one row, pre-open) |
| M7 | E2-3 on this tree | FAIL, class 3, *"one spread figure (80bp) applied across all time buckets"*; instrument **BTC-USD** (Kraken), buckets UTC_10 / UTC_22 |

### 1.2 R-CL286-3 — what act on the account makes the US grade read `R`. Each option broken alone

The question is a fact about Hussain's account. Each option is a candidate cause and the act it implies.

- **A0, the act as ruled (1045 (a)): enable the free US non-consolidated feed.** *Broken by M1 and the record.* Ledger
  addendum 454 (2026-09-30): *"The account holds "US Real-Time Non Consolidated Streaming Quotes" (fee waived)"*, and
  every US sample after it reads `D`. If 454 is right the act is already done and changed nothing; A0 alone cannot
  turn the grade.
- **A1, sign the Market Data API Acknowledgement.** *Broken by M1 and M2.* The vendor's letter for an unmet API
  condition is `N` (*"N = Not Subscribed"*, snippet, `R-CL286-entitlement-reader.md` s8 row 1), and no US sample has ever
  read `N`. And FX reads `RB` through the same endpoint on the same account (M2). If the acknowledgement governs every
  API platform, as the vendor's snippet says, it is already signed. A1 survives only if the acknowledgement is per asset
  class or per exchange, which no record shows. **Weakened, not refuted:** the snippet is unread at full text.
- **A2, the account condition (IBKR PRO and USD 500 above market-data costs).** *Broken by M2, partly.* FX realtime
  shows the account can take some realtime API data, so it is not locked out. Whether the PRO / USD 500 condition
  gates the free US feed specifically is not in any store. **Unbroken on our stores**; only his account page shows it.
- **A3, the free feed does not reach the Web API snapshot at all (a vendor scope limit).** *Not broken by any store;
  consistent with all of M1 to M3.* Under A3 every US sample reads `D` whatever is signed, which is exactly M1. If A3
  holds, no free act on the account turns the grade, and the only route left is a paid subscription, which **X23
  RULED do not buy** (addendum 562, 2026-10-04: *"taking your recommendation"*; *"the ruling is that no spend occurs"*).
- **A4, buy the paid feed (1045 (iv), the NBBO).** *Broken by a settled ruling it re-opens:* X23 (562). Not an option
  this ask may offer as an act; it is offered only as the ruling that would have to be re-opened, and by its own
  route.
- **A5, ask nothing; wait for the probe (a05c017e) to read the grade.** *Broken by M6 and adoption.* In 13 days of
  record one authenticated US session occurred; the probe reaches the loop only when a release carrying it is adopted,
  which is not this session's act. And the probe reads the grade, never its cause: under A0, A1, A2 and A3 alike it
  reads `D`. **A5 alone cannot separate the options.**

**What step 1 leaves standing:** A2 and A3 are unbroken; A1 is weakened by our own stores; A0 is broken by our own
record; A4 re-opens X23. No store separates A2 from A3. The question to Hussain cannot be "enable the feed" (A0); it
must ask what his account shows, and say what each answer decides.

### 1.3 R-CL797-1 — what E2-3 stays open on. Each option broken alone

- **B0, status quo: E2-3 stays open on "no matched-venue intraday equity quote exists"** (the 2026-10-09 note under
  addendum 665, on X23 and 573 s5). *Broken by M1, M4:* two-sided US quotes do exist (99 samples, 22 in mid-session).
  The absence as worded is false for US names. True for ISUS (573 s5: bid and ask null).
- **B1, my provisional: stays open on a RESTATED absence (a realtime record and a registry intraday dimension).**
  *Broken by M7.* E2-3 as built drives **BTC-USD on Kraken at UTC hours**, not an equity in a session. Addendum 491
  (2026-10-02): *"E2-3's stressor is defined against a SESSION"*, *"So Kraken crypto can never satisfy E2-3, however
  much is collected"*. So a realtime equity record plus an intraday registry dimension would still not move E2-3's
  verdict: the scenario's own instrument has no session. **Clause (a) of R4: the harness's instrument and 491's
  criterion contradict each other, and that is a finding.** B1's restatement is incomplete: it omits the scenario's
  instrument.
- **B2, build the intraday dimension now, from the delayed quotes we hold.** *Broken by M4, M5 and two rulings.* No
  US sample falls in OPEN or CLOSE (M4), the very phases E2-3 compares, and the delay moves 45 of 99 samples across a
  phase boundary (M5). Addendum 562: *"a delayed quote may never reach a cost registry at all"*; and
  `runtime/spread_monitor.py` `KNOWN_GAPS` (quoted in 491): *"a cost figure comes from a dated, measured schedule and
  never from a live reading"*. And a new number in a decision path (drill step 6).
- **B3, re-scope E2-3 onto EODHD for ISUS** (the route 562 named: *"re-scoped onto EODHD for ISUS or stay open on a
  STATED absence"*). *Broken on our stores:* `tools/capability_inventory.py --check eodhd_quote` finds no module, and no
  store under `data/` holds an intraday ISUS bid/ask (the nearest is `data/cache/ISUS_LSE_1h.csv`, hourly OHLCV, no
  quote). EODHD is also not the execution venue (491: *"EODHD is a different venue from the one we would trade"*), so it
  is not "matched-venue".
- **B4, retire or repair E2-3 through ARCH-06 §46.3.** *Broken by R3:* *"Nothing about the check may be changed to
  accommodate the build"*; §46.3 is a separate route with its own evidence and ruling, never taken in the same act.
  The hazard itself is not refuted by anything in our stores (no store has OPEN or CLOSE observations to refute it).
  But M7 is §46.3 evidence of a different kind: the scenario runs on an instrument its own criterion excludes. That is
  a defect in the scenario, a repair, not a retirement.

**What step 1 leaves standing:** B0 is false as worded; B1 is incomplete (M7); B2 is ruled out twice over; B3 has no
data; B4 as a retirement re-opens nothing but has no evidence, while a §46.3 REPAIR of the scenario's instrument has
M7 behind it.

**Four-step: step 2 of 4** (step 1 committed dc14cb80)

## 2. Step 2: sources, graded, quoted from full text, at each break of step 1

Two `research-leg` runs, 2026-12-03 ~00:05Z. **Every quote marked FULL TEXT below was re-fetched by this session and
found verbatim** (scratchpad copies of the pages, 2026-12-03 ~00:10Z). Every interactivebrokers.com host answered HTTP
403 to the legs, and ibkrcampus.com redirects into it; no IBKR page was read in full. **A row read only as an abstract or
a search snippet is NOT USED**: it is listed so the next reader knows it was seen, and carries no weight below.

### 2.1 For R-CL286-3 (breaks A1, A2, A3 of section 1.2)

| Grade | # | Finding | Verbatim | Source | Depth |
|---|---|---|---|---|---|
| B | S1 | The 6509 legend, as an open-source client copies it (the client sells nothing; the copy is second-hand of IBKR's) | *"First char defines: R = RealTime, D = Delayed, Z = Frozen, Y = Frozen Delayed, N = Not Subscribed. Second char defines: P = Snapshot, p = Consolidated. Third char defines: B = Book"* | `ibind/client/ibkr_definitions.py`, github.com/Voyz/ibind (master) | FULL TEXT |
| B | S2 | The free Cboe One / IEX quotes are on-platform only. Seller: Limitless Workstation, a desktop app sold on the IB API, which gains if users buy API data | *"IB counts them as on-platform data, which shows in TWS but not in third-party apps, per its note on TWS data vs API data"*; *"IB's free Cboe One and IEX quotes show in TWS only."* | limitlessworkstation.com/blog/ibkr-market-data-subscriptions-explained (dated November 2026) | FULL TEXT |
| B | S3 | The acknowledgement's failure letter (same seller) | *"Without the acknowledgement, IB answers every request from another app as not subscribed, per its page on the Market Data API Acknowledgement"* | same page | FULL TEXT |
| B | S4 | **Argues the other way on A3** (same seller, same page): IBKR Pro is the condition for live data to any app | *"IB sends live market data to other apps, Limitless Workstation included, only on the IBKR Pro pricing plan, as of November 2026."* | same page | FULL TEXT |
| C | S5 | A maintainer: API real-time needs the data *"enabled for API use"*, else delayed | *"the account needs real-time data for both the options (OPRA) and the underlying, enabled for API use"* | github.com/ib-api-reloaded/ib_async/issues/91 | read in full by the leg, NOT re-fetched here; C weight only |
| A | S6 | IBKR's 6509 page, incl. codes `i` (incomplete) and `v` | — | interactivebrokers.com/docs/web-api ... market-data-availability | SNIPPET-ONLY, **NOT USED** |
| A | S7 | IBKR's acknowledgement page | — | interactivebrokers.com/docs/general ... market-data-api-acknowledgement | SNIPPET-ONLY, **NOT USED** |
| A | S8 | **Argues the other way**: real-time lines *"can be displayed in TWS or via the API"* | — | investors.interactivebrokers.com market-data-pricing | SNIPPET-ONLY, **NOT USED** |

**What step 2 does to each break.**
- **A1 (the acknowledgement):** S3 and S1 put an unmet acknowledgement at `N`, and section 1.1 M1 has never read `N`
  on 114 graded US samples. With FX at `RB` (M2), A1 is weakened further. B weight only (S3's seller), so it is not
  refuted: one free check on his account settles it.
- **A2 (PRO / USD 500):** S4 makes PRO a precondition for any live API data. FX `RB` (M2) suggests the account already
  meets whatever condition FX needs, which may differ from US equities. Still open, one check on his account.
- **A3 (the free feed never reaches the API):** S2 says so in terms (*"show in TWS only"*), at B weight; no source read
  in full says the opposite (S8 is a snippet and speaks of lines in general). **A3 is the reading the most evidence
  points to**, and it is the one under which no free act turns the grade.
- **A0 / 1045 (a):** under S2, "enable the free feed" was never an act that could make the API read `R`, whatever 454
  says about it being held.

**E, worth pre-registering (from the leg):** a US grade read on the TWS API with `reqMarketDataType(1)` and its error code;
and IBKR's own three pages read in full by someone with a browser. Neither is run by this note.

### 2.2 For R-CL797-1 (breaks B1, B4 of section 1.3)

| Grade | # | Finding | Verbatim | Source | Depth |
|---|---|---|---|---|---|
| A | T1 | Crypto liquidity varies materially by UTC hour, on a 24h venue (published per a snippet in J. Financial Econometrics 2024; read as the arXiv text) | *"For Coinbase Pro, we see the opposite distribution with illiquidity peaking at 10:00 UTC, which is early in the morning in the US. The variation in the liquidity measure is a bit larger for Coinbase, ranging from about 80% to nearly 150%."* | Hansen, Kim & Kimbrough, arXiv:2109.12142 | FULL TEXT |
| A | T1' | Its own limit: Amihud illiquidity, not quoted spread | *"a large value of the relative illiquidity (e.g. the value at 10 UTC for Coinbase Pro) does not imply that trading on Coinbase Pro at this hour is likely to have a larger price impact than other times of the day"* | same | FULL TEXT |
| E | T2 | **Argues the other way on the U-shape**: NASDAQ 2016 spreads fall all day, no widening at the close (an L) | *"with a slow power law decline of the spread during the whole trading day. This effect emerges robustly after a highly fluctuating opening period"* | arXiv:1812.07369 (preprint, not peer-reviewed as fetched) | FULL TEXT |
| A | T3 | NYSE spreads higher at the start and end of day (McInish & Wood 1992, JF) | — | digitalcommons.memphis.edu/facpubs/11507 | ABSTRACT-ONLY, **NOT USED** |
| A | T4 | NASDAQ spreads narrow near the close (Chan, Christie & Schultz 1995) | — | ideas.repec.org | ABSTRACT-ONLY, **NOT USED** |
| A | T5 | Hour-of-day liquidity patterns across 38 crypto exchanges (Brauneis, Mestel & Theissen 2024) | — | econstor 10419/318572 | ABSTRACT-ONLY, **NOT USED** |
| A | T6 | Lowest crypto spreads in US hours (Dyhrberg, Foley & Svec 2018) | — | quoted second-hand in T1 | SNIPPET-ONLY, **NOT USED** |

**What step 2 does to each break.**
- **491's "Kraken crypto can never satisfy E2-3":** T1 (full text) shows material hour-of-day variation on a 24h venue,
  in a liquidity measure (T1' limits it: not a spread). So the HAZARD E2-3 names (a constant figure mispricing by time
  of day) is not shown absent on crypto; only the scenario's WORDING ("open and close" against "mid-session") excludes a
  venue with no session. 491's claim is a reading of the scenario's words, not a finding about markets.
- **The scenario's own premise:** T2 (full text, E weight) finds no widening at the close on 2016 NASDAQ. The U-shape
  the scenario asserts is not settled for a modern lit equity market at the depth read here; T3/T4 are unread.
- **B1 (restated absence):** still incomplete by M7, and now on two counts: the harness drives an instrument the words
  exclude, and the words assert a shape (wider at the close) T2 does not find.
- **B4 (a §46.3 route):** the evidence is for a REPAIR of the scenario's wording toward its hazard (time-of-day
  variation on the venue traded, whatever its calendar), not a retirement. That is §46.3's route with its own ruling,
  never taken in this act (R3).

**Four-step: step 3 of 4** (step 2 committed 7891b6a5)

## 3. Step 3: the options refined, and the recommendation

No option is added here that step 1 did not break; the refinements below combine step-1 options into one ask.

### 3.1 R-CL286-3 — recommendation: ask two free account checks, with what each answer decides; on the evidence, expect neither to turn the grade

**RECOMMENDATION.** Ask Hussain to read two facts off his account, both free and neither a spend:
1. *Settings > Market Data Subscriptions*: is **Market Data API Acknowledgement** signed (A1)?
2. *Settings > Account*: is the pricing plan **IBKR Pro** (A2; USD 500 above data costs is the stated condition)?

**What each answer decides** (the probe built at a05c017e reads the grade after any act, E pre-registered in
`research/R-CL286-entitlement-reader.md` s8):

| His answer | Act | What the record then says |
|---|---|---|
| acknowledgement NOT signed | sign it (free, his act) | probe's next in-session read decides: `R` → 1045 (ii) is owed; `D` → row below applies |
| plan is Lite, or the condition unmet | none asked here (a plan change is his, not an engineering ask) | CL-286's trigger cannot fire on this account; recorded |
| both in order | **none** | **A3 stands**: the free Cboe One / IEX feed does not reach the Web API (S2, B). No free act turns the grade. 1045's trigger is unreachable while X23 (562, *"no spend occurs"*) stands, CL-286 stays OPEN on that stated absence, the US paper strategies stay on the delayed point as today, and the act 1045 (a) asked for (*enable the feed*) is recorded as one that could not produce `R` |

**Reason, from steps 1 and 2.** Our stores never read `N` (M1) while FX reads `RB` on the same endpoint (M2); a source
read in full puts an unmet acknowledgement at *"not subscribed"* (S3) and the free feed at *"TWS only"* (S2). So A3 is
the likeliest cause and A1 the least, but both rest on one B source whose seller gains from API data sales, and the two
checks cost nothing. **Not asked:** re-opening X23 (A4). It is named so the record shows where A3 leads, and it is his
to raise by its own route.

**Fallback (if he declines the checks):** 1045 stands as ruled, with its text corrected by dated note: the free feed
was recorded as held on 2026-09-30 (454), so *"enable"* is not an act still owed.

### 3.2 R-CL797-1 — recommendation: E2-3 stays OPEN, restated on three named absences; no build

**RECOMMENDATION.** E2-3 stays OPEN. Its stated absence is restated, replacing *"no matched-venue intraday equity quote
exists"* (false for US names, M1/M4), with three absences, each with its owner:
1. **Matched-venue observations in every phase the scenario compares** (OPEN and CLOSE as well as MID). Our stores hold
   none in OPEN or CLOSE (M4). Whether a DELAYED quote, placed by its delay, can serve as such an observation is the
   step-4 question; even if it can, 562 bars a delayed quote from pricing (*"a delayed quote may never reach a cost
   registry at all"*), so it could serve detection only.
2. **An intraday dimension in the cost registry**: a new number in a decision path (drill step 6), his.
3. **The scenario's instrument against its words**: the harness drives BTC-USD at UTC hours (M7) while the words say
   open / mid / close, and 491 reads the words as excluding any 24h venue. T1 shows the hazard on a 24h venue by hour,
   and T2 contests the close. This is a §46.3 REPAIR candidate, raised as its own row through the fault door; **not
   taken in this act** (R3).

**Reason.** B0 is false as worded (M1, M4); B1 omits absence 3 (M7, 491, T1); B2 is barred by 562 and spread_monitor's
`KNOWN_GAPS` and is a new number; B3 has no data; B4 as a retirement has no evidence and would change the check (R3).

**Fallback:** B1 as provisionally recorded under addendum 1521 (restated absence without absence 3), with the
contradiction between M7 and 491 carried in its text.

**Four-step: step 4 of 4** (step 3 committed d7ceda56)

## 4. Step 4a: pre-registration (committed before the gate script exists)

**Gate:** `scripts/mc_f85_four_steps.py`, committed ALONE after this section and before any scored run. Seeds: fixed
**85**, fresh **2026120300**; the fixed seed is run twice and must reproduce byte-identically. Records through
`gate_report.write_record` under `artifacts/mc_f85_four_steps/`. No wall clock in any verdict. Every prior below is
**chosen a priori** with its reason; none is fitted.

### 4.1 Part P — R-CL286-3: does the two-check table reach the right conclusion on worlds consistent with our stores?

**World draw (a priori):** `s` (the free feed never reaches the Web API, S2) ~ Bernoulli(0.5): one unreplicated B source,
so no lean. `held` ~ Bernoulli(0.9): 454 records it held. `ack` ~ Bernoulli(0.5), `pro` ~ Bernoulli(0.5): no record either
way. `n_letter` ~ Bernoulli(0.5): whether IBKR marks an unmet API condition `N` (S1, S3) or `D` (snippet-only rows unread).
`fx_blocked` ~ Bernoulli(0.5): whether an unmet condition also blocks FX.
**Observation:** US grade = `R` iff not `s` and `held` and `ack` and `pro`; else `N` if (not `ack` or not `pro`) and
`n_letter`; else `D`. FX grade = `N` if (not `ack` or not `pro`) and `fx_blocked`, else `R`. **Kept: only worlds that
reproduce our stores** (US `D`, FX `R`, section 1.1 M1, M2).
**Truth:** if not `s`, the correct conclusion is the set of acts {sign if not `ack`, enable if not `held`, plan if not
`pro`}; if `s`, it is NONE-FREE (no free act gives `R`).
**Answers:** Hussain's two answers are the truth of `ack` and `pro`, each flipped with probability `e` ∈ {0, 0.05}.
**Arms**, each followed by the probe's read after its acts (a world reads `R` after the acts iff not `s` and all three
conditions then hold):
- **TABLE** (recommended): acts {sign if answer says unsigned, plan if answer says not Pro}; probe `R` → conclusion = the
  acts taken; probe `D` → NONE-FREE.
- **TABLE3** (with a third check, "is the feed listed"): as TABLE plus enable if the feed is not held (answered with the
  same `e`).
- **ENABLE** (1045 (a) as ruled): act {enable}; `R` → {enable}; `D` → UNRESOLVED.
- **WAIT**: no act; probe `D` → UNRESOLVED.
A conclusion is correct iff it equals the truth.
**Criteria:**
- **P-C1:** TABLE correct ≥ 0.85 at `e` = 0 and ≥ 0.80 at `e` = 0.05, on every seed.
- **P-C2:** TABLE beats ENABLE and WAIT by ≥ 0.20, on every seed.
- **P-C3:** TABLE3 − TABLE ≤ 0.10 on every seed. If it fails, the recommendation is refined to ask the third check;
  recorded either way.
- **P-RED (plant):** answers flipped with `e` = 0.5: TABLE must fall below 0.85 (the gate can see bad answers).
  **P-GREEN (twin):** `e` = 0 on the same worlds meets P-C1.
- **Reported, no criterion; prediction stated now:** the posterior P(`s` | stores) > 0.5, and P(`ack` unsigned | stores)
  < 0.5.

### 4.2 Part Q — R-CL797-1: can a delayed record, placed by its delay, detect a time-of-day shape?

**World:** a 390-minute New York session. True spread `base × (1 + (r_o − 1)·exp(−t/15) + (r_c − 1)·exp(−(390 − t)/15))`
times lognormal noise σ = 0.3 (τ = 15 min and σ = 0.3 chosen a priori: an opening effect of the same length as the
delay, and noise of the order of the AMD medians' spread in M4's cells). Shapes: FLAT (1, 1); U (r, r) and L (r, 1)
for r ∈ {1.5, 2, 3} (U from T3's words, L from T2). A quote read before the open (`t` < 0) is the pre-open quote,
`base × 1.5 × r_o` (chosen a priori: wider than any session quote). 40 samples a day at uniform times, N ∈ {5, 20} days,
500 worlds per cell.
**Regimes:** **RT** realtime, phase at the sample time; **DL_STAMP** delayed `d` ~ U[15, 20] min (IBKR's stated band),
value `s(t − d)`, phase at the stamp; **DL_CORR** the same values, phase at stamp − 15 min (the estate's
`QUOTE_GRADE_DELAY_MINUTES`); **STORE** our sampling as measured (M4: MID only), delayed.
**Detector:** one-sided Mann-Whitney, OPEN ∪ CLOSE against MID, α = 0.05 (normal approximation). A regime with no OPEN
or CLOSE sample does not detect.
**Criteria:**
- **Q-C1:** RT power ≥ 0.80 for U with r ≥ 2 at N = 20; size ≤ 0.07 under FLAT, every seed.
- **Q-C2 (the step-3 question; prediction: MET):** DL_CORR power within 0.10 of RT for U with r ≥ 2 at N = 20, and size
  ≤ 0.07 under FLAT. Met → absence 1 of section 3.2 is "observations in every phase", and a delayed quote placed by its
  delay serves DETECTION (never pricing, 562). Not met → absence 1 needs a realtime record.
- **Q-C3:** STORE power = 0 in every cell (it cannot test).
- **Q-RED (plant):** DL_STAMP size under FLAT > 0.07 (a delayed quote placed at its stamp reads the pre-open as the
  open). **Q-GREEN (twin):** DL_CORR size under FLAT ≤ 0.07.
- **Reported:** L-shape power per regime (T2's shape: CLOSE adds noise, not signal).

**Exit:** 0 iff P-C1, P-C2, P-RED/GREEN, Q-C1, Q-C3, Q-RED/GREEN hold on both seeds and the fixed seed reproduces.
P-C3 and Q-C2 are decision readings, recorded whichever way they fall, and do not set the exit.

## 4. Step 4b: results, as they fell

Pre-registration **092d78a0**; gate `scripts/mc_f85_four_steps.py` committed alone at **ee70a192**, unedited since.
Record `artifacts/mc_f85_four_steps/run_85_2026120300.json`. Only a crash smoke ran before the gate's commit (seed 1, 200
and 3 worlds, its figures not read). Seeds 85 and 2026120300; **the fixed seed reproduces. Gate exit 1**: Q-GREEN fails
on both seeds (below). Every other exit criterion holds.

### 4.3 Part P (R-CL286-3), worlds kept that reproduce our stores: 6,545 of 20,000 (seed 85), 6,564 (fresh)

| Arm | e = 0 (85 / fresh) | e = 0.05 (85 / fresh) |
|---|---|---|
| **TABLE** (recommended) | **0.931 / 0.934** | **0.904 / 0.911** |
| TABLE3 (a third check: feed listed) | 1.000 / 1.000 | 0.952 / 0.954 |
| ENABLE (1045 (a) as ruled) | 0.039 / 0.037 | 0.039 / 0.037 |
| WAIT | 0.000 / 0.000 | 0.000 / 0.000 |
| P-RED: TABLE with answers flipped at 0.5 | 0.735 / 0.743 | — |

P-C1 MET, P-C2 MET (TABLE beats ENABLE by 0.87), P-RED RED as required and P-GREEN green. **P-C3 MET** (TABLE3 −
TABLE = 0.069 / 0.066 at e = 0, ≤ 0.10): the third check is not required by the pre-registered bar, but it is worth
0.07 of correct conclusions at no cost, which the ask states. **Predictions:** posterior P(`s`, the free feed never
reaches the Web API | stores) = **0.672 / 0.680** (> 0.5, as predicted); P(acknowledgement unsigned | stores) = **0.399 /
0.385** (< 0.5, as predicted); P(not Pro) 0.393 / 0.377; P(feed not held) 0.138 / 0.135. These rest on the a-priori draw
of section 4.1 and say only that our stores move the reading toward A3, not that A3 is shown.

### 4.4 Part Q (R-CL797-1), 500 worlds per cell

| Cell | RT | DL_STAMP | DL_CORR | STORE |
|---|---|---|---|---|
| FLAT, N = 5 (85 / fresh) | 0.046 / 0.062 | 0.516 / 0.504 | **0.090 / 0.082** | 0 / 0 |
| FLAT, N = 20 | 0.046 / 0.048 | 0.940 / 0.940 | **0.128 / 0.156** | 0 / 0 |
| U r = 2, N = 20 | 1.000 / 1.000 | 1.000 / 1.000 | 1.000 / 1.000 | 0 / 0 |
| L r = 2, N = 20 | 0.998 / 1.000 | 1.000 / 1.000 | 1.000 / 1.000 | 0 / 0 |
| U r = 2, N = 5 | 1.000 / 1.000 | 0.998 / 0.998 | 0.986 / 0.988 | 0 / 0 |

Q-C1 MET, Q-C3 MET (STORE detects nothing in any cell), Q-RED RED as required (a delayed quote placed at its stamp reads
a flat day as shaped 94% of the time at N = 20). **Q-GREEN FAILS and Q-C2 is NOT MET:** placed by the estate's 15
minutes, the delayed record still reads a FLAT day as shaped at 0.08 to 0.16, above 0.07, and worse with more days.
The cause is the pre-registered world itself: IBKR's delay is a band (15 to 20 min) and a constant correction leaves
quotes stamped in the session's first minutes carrying the pre-open. **My prediction (MET) was wrong.** Power is not the
problem (every shaped cell detects); size is.

### 4.5 What the results do to the recommendations

- **R-CL286-3: unchanged.** TABLE clears its bars and ENABLE, the act 1045 asked for, reaches the right conclusion in
  4% of the worlds our stores allow. The ask adds TABLE3's measured 0.07 as an option he may take for free (read whether
  the feed is listed), not as the recommendation, because P-C3 held.
- **R-CL797-1: absence 1 is settled as a REALTIME record in every phase.** A delayed record cannot stand in even for
  detection: its size fails under the stated delay band. So section 3.2's absence 1 reads "a realtime matched-venue
  record in OPEN, MID and CLOSE", which is CL-286's trigger, itself unreachable while X23 stands if A3 holds. Absences 2
  and 3 are unchanged. The recommendation stands: E2-3 stays OPEN on the three absences, no build.
- **The gate's exit 1 is recorded, not repaired:** Q-GREEN was a twin that was predicted green and fell red. Nothing in
  the gate or the criteria is changed after the results (R3).
- **Scenario coverage (drill step 13):** step 2's research covered the U shape (T3), the L shape (T2) and hour-of-day
  variation on a 24h venue (T1). Part Q covers U and L; the 24h-venue case is not simulated, because it bears on absence
  3, which goes by §46.3's route and not this ask.
