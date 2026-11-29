# R-CL979 — the live daily send stamps an FX decision price at a close it is not from

Session A11, worktree wt-A11, 2026-11-29. Cluster F14-VENDOR-FETCH-AND-TIME, row CL-979 (logged by
live-review, batch 6 LF25.14; vault `05-build/open-items.md`). **A four-step ASK, not a build**: the
row is on the live order path, so nothing is built in `scripts/t2_live_run.py` (ledger, F14 note:
*"CL-979 ... is on the live order path and goes to Hussain as a four-step ask; nothing is built in
`scripts/t2_live_run.py`"*).

**Four-step: step 1 of 4**

## 1. Route (R4)

**The claim** (the row): *"T2 records an FX decision price under the 17:00 New York close of date D
(`series_clock.anchor_close_utc`), but the value it reads is the vendor's row dated D, which is the
00:00 UTC price of D, about 22 hours earlier."*

- Step 2, the failing thing's own docstring: `scripts/t2_live_run.py` `_decision_bar`: *"(day,
  close, close_epoch) of the newest cached daily bar on or before `on` that had CLOSED by
  `at_epoch` ... its close comes from `series_clock.anchor_close_utc`, the series' ruled close."*
  The code reads the cache row by `d[:10] <= day`, then
  `close = anchor_close_utc(instrument, _d.date.fromisoformat(d)).timestamp()`.
- Step 3, the provenance and its scope: `series/series_clock.py`'s own header: *"the vendor's close
  is the 00:00 UTC price labelled with the date that midnight begins (ledger addendum 818 measured
  the same close time from the vendor's minutes)"*. `anchor_close_utc` for `.FOREX` returns
  `fx_day.day_end_utc(day)`: *"The instant trading day `day` closes: 17:00 New York on `day`."*
  Each owner's docstring is right about its own value. The contradiction is in joining them:
  clause (a), the finding.
- Step 4, who consumes it: the intent journal's `bar_close`, `decision_bar` and `decision_price`
  (`journal.append("SUBMIT_INTENT", ... bar_close=bar_close, decision_bar=bar_day,
  decision_price=bar_px ...)`); `_order_identity` puts `bar_close` into the order tag;
  `runtime/execution_delay.py` (`bar_close_s`, *"the bar the decision acted on"*) measures the
  delay from it; `research/implementation_shortfall.py` prices the Perold shortfall from
  `decision_price`.
- Step 5, what happened, measured below.

## 2. Step 1 — route, and each option broken alone on our stores

### Measured on our stores (2026-11-29, live tree, read only)

`research/measure_cl979_fx_stamp.py` over the live cache's 1h and daily files, the last 260 days:

| Pair | Daily row D vs the 1h close at 00:00 UTC of D (median) | Price at 17:00 NY of D vs at 00:00 UTC of D: median / p90 / max | Days |
|---|---|---|---|
| CHFZAR | 0.036% | 0.33% / 0.87% / 2.24% | 181 |
| CHFSGD | 0.013% | 0.22% / 0.47% / 1.28% | 185 |
| MXNZAR | 0.032% | 0.33% / 0.86% / 1.89% | 181 |

So the row is right. The daily row dated D IS the 00:00 UTC price of D, to a few hundredths of a
percent. The price at the close T2 stamps it with is a median 0.2-0.3% and up to 2.2% away. The
stamp is about 21-22 hours late (17:00 New York is 21:00 or 22:00 UTC by DST). Example from the
cache: CHFZAR's row dated 2026-11-28 (a Saturday) reads 20.7775, and the 1h bar stamped
2026-11-27 22:00 (closing at 23:00 UTC) reads 20.7773.

**Exposure today.** `data/tester/t2_status.json` (as of 2026-11-29) lists four FX strategies on
T2's status: S-BG-7669 (CHFSGD), S-BG-7685 (CHFZAR), S-BG-7900 and S-BG-7903 (MXNZAR). Every
family's live count is `live_n: 0`, and `live_rows_without_shortfall` is 0. No live FX decision
has been recorded yet, so no record is wrong today. Every FX decision T2 sends from now on would
be.

**What the stamp does besides label the price.** `_decision_bar` admits a row only once its
stamped close has passed the send time (`close <= float(at_epoch)`). Under the 17:00 NY stamp, a
send between 00:00 UTC and 17:00 NY of D decides on row D-1 although row D exists (the row's own
evidence: CHFZAR's and CHFSGD's row dated 2026-11-20 was written at 00:53Z that day). The stamp
also enters the order tag (`_order_identity(strategy_id, bar_close, ...)`).

### The options, each broken alone

- **(o0) Leave it, a stated limit.** Breaks: every FX T2 decision's `bar_close` is about 21-22
  hours later than the price's own time. The delay `execution_delay` measures from it is short by
  that much. The decision price is labelled as the FX day's close although it is a median 0.2-0.3%
  away from it. Zero records today, all of them from the first live FX send.
- **(o1) Re-stamp at the value's own time** (`bar_close` = 00:00 UTC of D for a `.FOREX` daily
  row). Breaks: (i) the price is unchanged, so the Perold shortfall value is unchanged; only its
  time attribution becomes true. (ii) The closed-by-send check now admits row D from 00:00 UTC of
  D, so a send in the day decides on row D. Whether the signal T2 acts on read row D at that hour
  is a question of what `consumable` (CL-482) holds back for FX. If it held row D back, the
  decision bar would name a bar the signal did not read (to be measured in step 2). (iii)
  `series_clock` says the clock CHANGES over history (*"lag 0 every year to 2010 and lag -1 every
  year from 2011"*). A fixed 00:00 UTC stamp is right only for the period the reading covers, so
  the stamp must come from the clock reading per period, not a constant.
- **(o2) Re-label: row D is FX day D-1's close**, stamped `anchor_close_utc(D-1)`. Breaks: (i) a
  residual of about 2-3 hours (the value is at 00:00 UTC, FX day D-1 closed at 21:00-22:00 UTC).
  (ii) The recorded decision day becomes D-1 while every series, signal and the decision id
  (`t2:{strategy_id}:{as_of}`) key it as D: two dates for one row.
- **(o3) Read the true 17:00 NY price** from the 1h cache (the bar ending at `fx_day.day_end_utc(D)`)
  or the FX candle store (`series/fx_candle`, CL-967, ends 2026-10-16 and has no schedule). Breaks:
  (i) the decision price then differs from the value the signal read, by the 0.2-0.3% median
  above. Perold's decision price is the price at the decision, and the decision was made on the
  daily row. (ii) It adds a second source to the live path: the 1h file is current (CHFZAR ends
  2026-11-27 22:00) but has its own refresh, and the candle store is stale. (iii) It changes the
  recorded shortfall by the same 0.2-0.3% median.

**Left for step 2:** what `consumable` holds back for an FX daily row on the live path (decides
(o1)(ii)); what the Perold and delay literature define the decision price and decision time to be;
and whether the per-period clock reading (`series_clock.reading_for`) can be asked on the live
path at send time.
