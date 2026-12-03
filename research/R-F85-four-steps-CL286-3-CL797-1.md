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
