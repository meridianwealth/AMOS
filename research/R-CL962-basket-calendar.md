# R-CL962 — which calendar the FX basket's members are joined on

F03-DATA-GATE-GATES-NOTHING, row CL-962 (logged by live-review; vault
f4095d6c, door lines 85f5c664; needs_ruling "no"; latent). Session A2,
worktree wt-A2, 2026-11-20. Written as a four-step note: the row has a choice
between mechanisms, and each is broken on the stores before one is built.

## 1. The question

**The row, with file and quote.**
* `adaptive_apex/research/basket_lane.py` `align` keeps *"Each member
  restricted to the dates EVERY member has"*, by plain set intersection of
  the vendor's date stamps.
* `adaptive_apex/series/series_clock.py` exists so that two series are
  never paired a day apart. Its docstring says *"every reader that joins two
  instruments' daily series by date ... pairs the vendor's stamps as they
  are"*.
* The row measured that an FX basket keeps weekend stamps: 60 of 321 aligned
  dates.
* It is latent: `basket_returns` has no decision caller. The loop's only
  basket use is `refusals_due` (the ruled baskets are REFUSED at KC,
  `scripts/loop_background.py`), and `premium_stage` reads only
  `member_cost`.

**The question:** on which calendar should the members of an FX basket be
joined, so that bar i is the same trading day for every member?

**Four-step: step 1 of 4**

## 2. Step 1 — each option broken alone on the stores

**The measurement.** Derived from data, read-only, 2026-11-20:
* the live cache's adjusted daily files for the FX basket's members
  (`basket_lane.FX_BASKET`: EURUSD.FOREX and CHFZAR.FOREX), each resolved
  through `series/adjusted_source.resolve`;
* their clock readings (`series_clock.reading_for`);
* the estate's own FX candle store (`series/fx_candle.read`).

| | EURUSD.FOREX | CHFZAR.FOREX |
|---|---|---|
| vendor daily bars | 9,732 (1990-01-02 to 2026-11-19) | 6,370 (2003-12-01 to 2026-11-20) |
| weekend-stamped bars | 117: 26 in 2025 and 91 in 2026, none before | 375: about 31 a year 2004-2012, then 37 in 2025 and 61 in 2026 |
| clock quarters ALIGNED / OFFSET / MIXED / UNMEASURED | 17 / 8 / 0 / 123 | 0 / 23 / 2 / 68 |
| own candles (`fx_candle`) | 3,724, 2010-01-04 to 2026-10-16 | 3,564, 2010-01-04 to 2026-10-16 |

**A finding beyond the row: both vendor files began carrying weekend-stamped
bars in 2025.** EURUSD carried none from 1990 to 2024. Every weekend date in
the basket's common calendar (64 as built, all after 2025-08-01) comes from
that change. Any FX reader that joins by date sees it, not only the basket;
that is noted for the triangulation in step 2 and not claimed further here.

**Options, each broken alone:**

* **K0, as built (set intersection of the vendor's stamps):** 6,058 common
  dates from 2003-12-01, of which **64 are weekend dates, all since
  2025-08**.
  * **Breaks on:** (i) the weekend dates themselves. (ii) Bar i is not the
    same trading day across members wherever their clocks differ. CHFZAR
    reads OFFSET in all 23 of its measured quarters, and EURUSD ALIGNED in
    17. That is `series_clock`'s defect, which a plain intersection cannot
    see.
* **K1, `series_clock.align(kind="close")` per member, then intersect:**
  0 weekend dates.
  * **Breaks on:** it keeps only **1,193 of 6,058** common dates (from
    2020-09-30). `align` HOLDS every quarter whose clock is UNMEASURED (123
    of EURUSD's, 68 of CHFZAR's), so about 80% of the basket's history goes.
  * The row's own remedy, "route through `series_clock.align`", therefore
    trades a latent pairing defect for a basket with six years of history.
* **K2, drop weekend-stamped bars, then intersect:**
  * **Breaks on:** it removes the 64 but leaves break (ii) of K0. An offset
    clock pairs Friday's EURUSD with Thursday's CHFZAR, and that keeps
    happening on every weekday.
  * Under an offset clock a Saturday stamp may BE Friday's close, so
    dropping it can lose the real Friday and keep a stale one.
* **K3, read the estate's own FX candle (`series/fx_candle`, L77, built
  2026-10-19):** one cutoff (17:00 New York) for every pair by
  construction, weekdays only, 2010-01-04 onward. The two members' calendars
  are the same calendar.
  * **Breaks on:** (i) the store stops at **2026-10-16**, a month stale, so
    a reader on it misses the last month (the runner
    `scripts/build_fx_candles.py` has not refreshed it). (ii) There is no
    history before 2010, against 2003 for CHFZAR's vendor file. (iii) It
    exists only for FX, so a mixed basket would need two sources.

**What step 1 settles:**
* K0 is wrong in two ways.
* K1, the remedy the row names, removes about 80% of the history.
* K2 fixes only the weekend part.
* K3 has the right clock and is stale.
* Step 2 reads the sources on calendar alignment and on the vendor's
  weekend bars.

**Four-step: step 2 of 4**

## 3. Step 2 — graded sources, full text, at each break

**How the sources were read.**
* A research leg fetched them on 2026-11-20.
* Session A2 then checked every quote below against the saved PDF's own
  text (pypdf, letters and digits compared); the page is the PDF's page. A
  quote that did not match, or that had no saved file to check, is not
  used.
* The estate's earlier study is read first: `research/R-CL410-series-clock.md`
  already grades Burns, Engle & Mezrich A, and records that the FX day was
  ruled as 17:00 New York (addendum 768).

| Grade | Source (URL read) | Finding, verbatim, and where | Scope: what it does NOT cover |
|---|---|---|---|
| A | Andersen, Bollerslev, Diebold & Vega, "Micro Effects of Macro Announcements: Real-Time Price Discovery in Foreign Exchange", NBER WP 8959 (AER 93(1), 2003). nber.org/system/files/working_papers/w8959/w8959.pdf | The day boundary: *"we always cut from 21:05 GMT the night before to 21:00 GMT that evening"*. The weekend: *"the thin weekend trading period from Friday 21:05 GMT until Sunday 21:00 GMT"* is removed, because *"the activity in the foreign exchange market slows decidedly during weekends and certain holiday non-trading periods"* (p.5). | 5-minute interbank quotes on dollar majors, 1992-98. A fixed 21:00 GMT cut all year, which is 17:00 New York only under daylight time. No ZAR cross, and not a retail vendor's daily file. |
| A | Burns, Engle & Mezrich, "Correlations and Volatilities of Asynchronous Data", J. Derivatives 5(4), 1998 (Discussion Paper 97-30R). burns-stat.com/pages/Finance/cor_vol_asynchronous.pdf | *"Asset prices are typically measured when markets close however the closing times may differ across markets."* *"As a result the returns appear to have predictability and correlations are understated."* (p.2). *"Estimates of correlations will typically be too small when the markets are highly asynchronous."* (p.8). **Arguing the other way, at longer horizons:** weekly data *"are relatively unaffected by the timing of markets since the degree of asynchronicity is much less"* (p.8); *"For longer horizons however the results should be very similar."* (p.12). | Equity indices whose closes are hours apart, daily data. Its remedy synchronises PART of a day's return; it does not relabel whole days. |
| C | LSEG, "A new market structure? The challenges and opportunities for FX from the US and Canada shift to T+1" (white paper; LSEG sells FX venues and data). images.communications.lseg.com (the PDF) | *"An extra complexity comes from the 5pm EST value date change in FX markets"* (p.4). And a competing close: *"the 4pm Fix is largely seen as the market"* close by investment managers (p.10). | Marketing, with no measurement. A pointer to the 17:00 New York roll and to the 4pm London fix as a second "close"; leaned on for nothing. |

**NOT USED (no saved file to check the quote against, or no full text):**
* CME's EBS Value Date Calendar (2020). Its *"end of trading every day is
  17:00 New York time"* and its weekend-to-Friday or Monday trade-date rule
  came through a text proxy only.
* Andersen, Bollerslev, Diebold & Labys (1999): proxy only.
* Bernhardt & Davies (2005), *"the impact of nonsynchronous trading is
  negligible"*: proxy only, and about stale trades inside one market.
* The vendor's own spec (EODHD, FOREX *"Mon-Sun 00:00-23:59 UTC"*): proxy
  only.
* Andersen & Bollerslev (1998): a scanned PDF, unreadable.
* Lo & MacKinlay (1990): NOT USED, abstract only.
* Scholes & Williams (1977) and Martens & Poon (2001): not reached.

**THE SOURCE THAT ARGUES THE OTHER WAY: source 2's own horizon clause.** The
pairing error falls as the holding horizon lengthens: weekly data are
*"relatively unaffected"*. A basket rule that holds positions for weeks
loses less to a one-day mis-pairing than a daily one does. That argues
against paying K1's price, 80% of the history, for it.

**What the sources say at each break of step 1:**

* **K0's weekend dates.** Source 1 (A) removes the weekend as a non-trading
  period. The vendor's 2025 weekend stamps are therefore not trading days
  for a daily FX rule, whatever the vendor's own product says (NOT USED
  above).
* **K0's mis-pairing.** Source 2 (A): different closing times bias
  correlations down and create spurious lead-lag, and an equal-weight basket
  of two mis-paired members is exactly that case. Source 2 also limits the
  harm at weekly horizons.
* **K1, which holds UNMEASURED quarters.** No source supports dropping data
  where a clock cannot be measured. Source 2's remedy synchronises within
  the data. K1's 80% loss is the estate's own conservatism (CL-410's "never
  pick the largest noise"), not a literature rule.
* **K2, dropping weekend bars.** Source 1 supports removing the weekend.
  Neither source supports doing it without first fixing the day boundary,
  which is K0's second break.
* **K3, the own candle.** It is the only option on one documented day
  boundary: 17:00 New York, the estate's ruled FX day (addendum 768), which
  source 3 (C) also names. Source 1's fixed 21:00 GMT cut equals it only in
  summer, so the literature's day is not the estate's, a difference that
  matters by one hour at most. Its breaks are of the store, not the clock:
  it is stale (CL-967) and starts in 2010.

**Four-step: step 3 of 4**

## 4. Step 3 — refine, and the recommendation

**K3R, the refined option: an FX basket's members are read from the
estate's own FX candle, and the common calendar is where every member has a
complete own candle.**
* `basket_lane` reads each FX member through `series/fx_candle.read`: one
  cutoff, 17:00 New York, weekdays, holes not published as days.
* It intersects THOSE dates. No vendor bar is spliced in where the store has
  no candle.
* The basket's history is then 2010-01-04 onward: about 16 years, against
  K1's six.
* There are no weekend dates by construction, and both members have the
  same day boundary by construction.
* **Its precondition is CL-967:** the store must be refreshed on a
  schedule. Until it is, the basket's last date is the store's last
  candle, and that age must be named on the basket's record (as
  `fx_candle.read`'s own sidecar allows), never hidden.
* It applies to the FX basket only. A mixed or equity basket keeps its own
  readers. `basket_lane.select_us`'s US basket is on one exchange's
  calendar and has no clock question.

**Refining each break:**
* **K0's two breaks** are both removed: no weekend dates, and one day
  boundary.
* **K1's 80% loss** is avoided. The own candle needs no per-quarter clock
  reading, because its clock is fixed by construction (L77).
* **K2's leftover mis-pairing** is gone for the same reason.
* **K3's staleness** is not refined away. It is CL-967's to fix (A11's
  F14), and the basket must say its last date. Its depth (2010) is the
  store's. That is enough for a basket that has no decision caller today,
  and named so that a later decision caller sees it.

**The pre-adoption checklist (addendum 411):**
* reused holdout: none, since no judgement is re-run;
* hindsight labels: none;
* small N: none;
* uncounted trials: none, since nothing is judged;
* cost differences: none;
* a settled ruling it re-opens: none (addendum 768's 17:00 New York day is
  the one it uses);
* **an existing module it duplicates: none, because it READS the existing
  module, L77's `fx_candle`, instead of re-deriving a clock.**

**THE RECOMMENDATION (stated before the pre-registration): K3R.**
* It adds no number to any decision path: the cutoff is addendum 768's.
* It is latent (`basket_returns` has no decision caller).
* No ruling is needed: the row's own cell reads "no".

**Step 4 will measure, not argue:** on planted two-member worlds with known
clocks (one ALIGNED, one OFFSET by one day, and weekend bars added), the
correlation of the members' joined returns against the truth, under K0, K1,
K2 and K3R. Source 2 says mis-pairing understates correlation. The gate
reads how much, and whether K3R recovers it.

**Four-step: step 4 of 4**

## 5. Step 4 — pre-registration

Written and committed BEFORE the gate exists. The gate will be
`scripts/mc_cl962_basket_calendar.py`, committed alone after this section.
It is pure simulation: it reads no store, prints to stdout only and writes no
file.

**Simulation leg:** scripts/mc_cl962_basket_calendar.py

**THE WORLD (grade E; every figure chosen a priori, reasons given):**
* **The truth:** two members A and B over D = 2,600 consecutive WEEKDAYS
  (about ten years). Their daily returns are bivariate normal with sd 0.006
  (a major FX pair's daily scale) and true correlation rho, in {0.3, 0.6}.
* **Member A's vendor file is ALIGNED:** each bar is stamped with its own
  day.
* **Member B's vendor file is OFFSET by one day from day 0.3D on** (the
  CHFZAR shape: lag 0 early, lag -1 later). Each bar from then on is stamped
  with the NEXT day's date, so a plain date join pairs B's day-t return with
  A's day-(t+1).
* **Weekend bars in the last 15% of days**, in BOTH vendor files (the 2025
  change): every Saturday and Sunday carries a bar whose return is
  N(0, 0.0015), a quarter of a weekday's scale. The vendor's thin weekend
  quotes are not traded days.
* **The own candle:** both members on their TRUE days, weekdays only,
  covering days 0.35D to 0.97D. It starts later (the store's 2010) and stops
  3% short of the end (CL-967's staleness).
* **The clock reading K1 has:** each quarter (65 weekdays) of B's file is
  "measured" with probability 0.2 and otherwise UNMEASURED (step 1 measured
  about 1 in 5 for EURUSD and about 1 in 4 for CHFZAR). K1 relabels a
  measured quarter correctly and HOLDS an unmeasured one. A's file is read
  the same way, at the same rate.

**THE POLICIES:**
* **K0:** intersect the two vendor files' stamps.
* **K1:** relabel measured quarters, hold unmeasured ones, intersect.
* **K2:** drop weekend-stamped bars, then intersect.
* **K3R:** intersect the own candles.

**THE METRICS, per policy, world and seed:**
* the correlation of the joined returns (each member's return on the dates
  the policy keeps, from its previous kept date);
* its BIAS against rho;
* the number of common dates KEPT.

**SEEDS.** Fixed seeds 962, 7311 and 20261120, plus one fresh seed through
`--seed`, not equal to a fixed one. 200 worlds per (rho, seed).

**CRITERIA, for K3R, on every rho and every seed:**
* **C1:** the mean |bias| is at most 0.05. Chosen a priori: at rho 0.3,
  0.05 is a sixth of the signal.
* **C2:** its days kept are at least 2x K1's. K1's loss is step 1's break,
  and K3R must answer it.
* **C3:** its mean |bias| is at most K0's and K2's.

**THE PLANTS (R24):**
* **RED:** K0 fails C1 (the offset pairs returns a day apart).
* **RED:** K2 fails C1 (dropping the weekend leaves the offset).
* **GREEN twin:** in a world with NO offset and NO weekend bars, K0's mean
  |bias| is at most 0.05, on the same `simulate()` path.

**THE DECISION RULE, stated now:**
* If K3R meets C1 to C3, it is built.
* If it fails C2 only, it is built with its shorter history named on the
  basket's record.
* If it fails C1 or C3, nothing is built until the failure is read, and the
  result goes to the assistant.
* Nothing is re-tuned.

**WHAT THIS DOES NOT TEST:**
* the real vendor files (step 1 measured those);
* the own candle's own accuracy against the vendor, which is L77's
  `fx_vendor_compare`;
* any basket rule's P&L.

## 6. Step 4 — results

**The run.**
* Pre-registration: **c67e71f6**.
* Gate: `scripts/mc_cl962_basket_calendar.py`, committed alone at 48a53573.
  It was not edited after; a smoke run at 3 worlds before that commit only
  checked that it executes.
* Run 2026-11-20 on the fixed seeds 962, 7311 and 20261120 and the fresh
  seed 40517, at 200 worlds per (rho, seed).
* The ranges below span the four seeds.

| Policy | mean abs bias, rho 0.3 | mean abs bias, rho 0.6 | common days kept (of 2,600 weekdays) |
|---|---|---|---|
| K0, as built | 0.1667-0.1705 | 0.3370-0.3380 | 2,390 |
| K1, `series_clock.align` | 0.4391-0.4781 | 0.4732-0.5364 | 99-113 |
| K2, weekend dropped | 0.1568-0.1593 | 0.3145-0.3164 | 2,236 |
| **K3R, own candle** | **0.0170-0.0181** | **0.0111-0.0143** | **1,613** |

**Against the pre-registered criteria, for K3R:**
* **C1 HOLDS** (at most 0.0181, against 0.05).
* **C2 HOLDS** (1,613 days, against at most 113 for K1).
* **C3 HOLDS** (its bias is below K0's and K2's by a factor of about ten to
  twenty).

**Plants:** all behave.
* RED: K0 fails C1, since the offset understates correlation by about half
  of rho, as source 2 predicts.
* RED: K2 fails C1 (dropping the weekend leaves the offset).
* GREEN: with no offset and no weekend bars, K0's bias is 0.0113.

**By the pre-registered decision rule, K3R is built.**

**What the simulation says that step 1 could not:**
* A plain date join's error is not small. With one member offset by a day
  for 70% of history, the joined correlation is about half the true one
  (bias 0.17 at rho 0.3 and 0.34 at rho 0.6).
* K2 removes only a tenth of it.

**A limit, stated:**
* The simulated K1 measures each member's quarters independently, so it
  keeps about 4% of the days, where step 1's real K1 kept 20% (1,193 of
  6,058). K1's loss is OVERSTATED here.
* C2 holds at the real rate too: K3R keeps 62% of the planted history
  against 20%.
* K1's bias in the sim comes from its tiny sample, not its clock, and it is
  not used to argue against K1. Step 1's measured 80% loss is.

**Agreement:** the legs agree that the FX basket's members must be joined on
one day boundary with no weekend days.
* **The code leg:** `basket_lane.align` intersects vendor stamps.
* **The stores:** 64 weekend dates and an OFFSET clock on CHFZAR in all 23
  of its measured quarters.
* **The research leg:** source 1 removes the weekend and fixes the day;
  source 2 shows that mis-pairing understates correlation.
* **The simulation:** K0's bias is 0.17 to 0.34, and K3R's 0.01 to 0.02.

They DISAGREE on the cost of being right.
* Source 2's own horizon clause says a weekly-holding rule loses little to
  the mis-pairing, so K3R's shorter history (from 2010) may cost more than
  the error it removes for such a rule.
* The basket has no decision caller today, so the trade is named for the
  first caller to make, not made here.

**The build, as recommended (K3R):**
* `basket_lane` reads an FX basket's members through `series/fx_candle`,
  and joins them on the dates every member has a complete own candle.
* A non-FX basket is unchanged.
* The basket's record names the store's last candle date (CL-967's
  staleness, until it is scheduled).
* Plants first: a basket of an aligned and an offset member, plus weekend
  bars, joins on true days; a twin with no offset is unchanged.

*Dated correction, 2026-11-20, same day (A2), found by the build's focused
run:* step 3's ~~"No ruling is needed: the row's own cell reads "no""~~ is
WRONG for K3R.
* `tests/test_fx_candle.py::test_nothing_outside_the_build_reads_the_store`
  pins that a module importing the own-candle store *"is a reader of the own
  store, and a reader needs a ruling (addendum 797)"*. Addendum 797 records
  the FX candle brief approved, *"yes for both"*.
* `basket_lane` reading `series/fx_candle` is exactly such a reader. The
  row's own cell ("no") answers whether the DEFECT needs a ruling. It does
  not answer whether K3R's MECHANISM does.
* The step skipped was R4 step 6, the ledger, at step 3.
* The build was written and proven: 4 plants RED and the twin GREEN on HEAD;
  with the build, 18 passed. It was NOT landed, and is kept outside the tree.
* Admitting a new reader means changing that census's allowed list, which
  R3 forbids in the same act as a build.
* **So K3R goes to Hussain as a reader ruling** (through amos-assistant),
  and is built only on his word. Under the direction of ledger note
  0766b79b it falls under none of the three exceptions (Sharia, live orders
  or money, ARCH-06 ratification). Whether the census's own rule may be
  passed provisionally is his, not this build's.

## 7. Built PROVISIONAL on R-CL962-1 (2026-12-01, session A1)

*Dated addition, 2026-12-01 (A1, F03, handed by amos-assistant under Hussain's direction that a ruling never parks a build, ledger 0766b79b):* K3R is built PROVISIONALLY. R-CL962-1 is unruled. It is not one of the three kinds kept for him (Sharia, live orders or money, F203), and this note reads READY on `tools/ask_readiness.py`.

**What was built** (`adaptive_apex/research/basket_lane.py`):
* `fx_member_series(basket, cache=None)` reads each FX member through `series/fx_candle.read`, COMPLETE candles only, and joins them with `align` on the days every member has.
* It returns an `FxSeries` carrying `newest` (each store's newest complete day, CL-967's age), `last_common`, `sources` and the `calendar` name.
* A member with no complete candle is refused. It never becomes an empty basket.
* `basket_returns` takes an FX basket ONLY as that `FxSeries`. A plain mapping holding a `.FOREX` member is refused. A non-FX basket is unchanged.

**The census line, passed provisionally.** Admitting `basket_lane.py` as a reader of the own store changes the allowed list of `tests/test_fx_candle.py::test_nothing_outside_the_build_reads_the_store`, the guard of addendum 797. That change IS the substance of R-CL962-1. It is made here as part of the provisional, marked in the test beside the line. If Hussain rules no, the census line and `fx_member_series` come out together, and `basket_returns`' FX refusal stays or goes with his answer.

**A2's patch, read and not taken whole.** A2's build (cut 2026-11-20, kept outside the tree) swapped FX members' vendor series for own candles silently, INSIDE `basket_returns`, and discarded the calendar record there (`al, _calendar = fx_calendar(...)`). A caller would hand vendor series and get candle returns without being told, and the store's age would reach no record. This build makes the caller ask for the own-candle series and keeps the age on the object it receives. It keeps A2's `.FOREX` test for an FX member.

**Measured on the live store** (read-only, `fx_member_series` on `data/cache` of the live tree, 2026-12-01): 3,538 common days, 2010-01-04 to 2026-10-16, 0 weekend days. Both members' `newest` is 2026-10-16, six weeks behind the vendor's daily files. That age is named on the record, as step 3 required. Refreshing the store is still unscheduled; CL-967 left it to "the store's first reader", which this is. No decision caller exists yet, so nothing reads the stale tail today.

**Proof.** `tests/test_cl962_fx_basket_calendar.py`, 6 collected:
* On 38fac5ac the 4 plants are RED: the vendor-stamped FX join is accepted, and there is no reader, no refusal of a store-less member, and no `FxSeries` path. The 2 twins are GREEN: an equity join is unchanged, and the ruled members are unchanged.
* With the build, 6 passed.
* `tests/test_fx_candle.py` has 18 collected before and after. Its census reds without the provisional line.
* Focused (`tools/suite_time.py focused`): 104 collected, 104 passed.

**Simulation leg:** scripts/mc_cl962_basket_calendar.py (results above, 44a82100; the build is what that gate's K3R policy describes, and no figure moved since).

**Break-test, the seven items** (beyond step 3's list):
* No settled ruling is re-opened. Addendum 797's census is the question R-CL962-1 asks, and it is passed provisionally, by name.
* No module is duplicated: the clock is `fx_candle`'s, and the join is `align`'s.
* No holdout, labels, trials or cost, since nothing is judged.

**Agreement:** the code (the join now goes through the own candle), the store (0 weekend days, 2010 onward, the age named) and the research and simulation legs (K3R meets C1-C3) agree. They still disagree on the cost of the shorter history for a weekly-horizon rule, as section 6 says. That trade is the first decision caller's to make.
