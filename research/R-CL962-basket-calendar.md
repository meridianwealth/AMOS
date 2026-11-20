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
