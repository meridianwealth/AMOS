# R-CL964-1: the time in force of a live sub-day Kraken order, re-asked now that the maker charge is measured (F153 / CL-964, session A8, 2026-12-02)

*CL-964 carries R-CL803-2 forward, now that CL-803 has folded. R-CL803-2's four steps (`research/R-CL803-2-kraken-tif-with-fees.md`, A7) ran before the probe. Its leg 1 FAILED, by a defect in its own pre-registration: the window R2 holds 0 decisions (section 106, 131a3e45). Since then one of its breaks has been measured: a post-only fill on this account is charged MAKER at 40.0 bps (run P803A, ledger addendum 1421). This note runs the four steps again on the question as it now stands, one commit per step. It is built PROVISIONAL, under the dispatcher's hand from batch B-2026-12-02. Only a live order act would go to Hussain. The 2026-11-11 ruling (IOC, the note under addendum 1065) stands until he rules otherwise.*

**Four-step: step 1 of 4**

## 1. Step 1: each option broken alone on our stores

### What is measured today (derived from data, 2026-12-02, read-only, live tree `Adaptive_Apex_OneClick_Prod`)

- **The order path.** `adaptive_apex/runtime/bar_orders.py:48` reads `ORDER_TIF = "IOC"                       # RULED, CL-521 (note under addendum 1065)`. Its only senders are `scripts/loop_bars.py` and `scripts/t2_live_run.py`. `loop_bars.py`'s docstring: *"The registered loop runs in SHADOW: every intent is recorded HELD and nothing is sent; only `--live`, the operator's act, sends"*.
- **Who would pay the fee today.** The live held book `data/tester/t2_status.json` (modified 2026-12-02 09:27, read once) has 49 `status` rows. One is crypto: `HOLD-BTC-USD.CC-1d`, a daily hold. No sub-day strategy on Kraken is held. `loop_bars.py`'s holders are *"every sub-day strategy in the T1 registry ... whose venue has a broker reader"*. A daily hold is not one, so **today no live order pays the time-in-force cost at all**. This is unchanged since R-CL803-2's section 104 (2026-11-20, 49 rows, the same one strategy).
- **The fee.** Two post-only fills, run P803A, 2026-11-20 (addendum 1421): `OL36XU-DD6IS-FEG6ZU` and `OAOC7T-H5QQ6-4DE2NR`, each a GBP 0.028 fee on about GBP 7.00, *"= 40.0 bps"*. That matches the registry's rung 1: `cost_registry.py:653` `taker_bps=80.0, maker_bps=40.0`. This is grade D, our own measurement: two fills, at one size and one rung. Addendum 1421: *"It is not a measurement of fill rate, queue position or adverse selection."*
- **The venue's other answers (P803A).** A post-only order priced at the ask was *"accepted by AddOrder, then cancelled by the venue, reason `Post only order`, read at the first poll (15 s)"*. A touch post filled *"after 76 s"*. GTD combines with post-only.
- **The minute store.** `data/cache/minutes/BTC-USD_CC_1m.csv`: 7,200 rows, `2026-10-26 00:01` to `2026-10-31 00:00`, vendor `binance-public-klines-1m`, fetched 2026-11-03, digest `87c40ee6d9408982`. That is exactly R1, the week R-CL803-2's gate scored. **The store holds no unseen minute.**
- **The R1 reading** (131a3e45; grade D; it does not decide). At (80,40) and q = 0.5, post-then-take minus IOC in bps, after fees:

  | T | Reversal | Momentum |
  |---|---|---|
  | 1 | −14.1 | −12.0 (tail NOT within the saving) |
  | 5 | −36.9 | −33.4 |
  | 15 | −46.3 | −43.6 |

  The reading rests on 5 day-blocks.

### O1. IOC stays and the question closes: no re-test

- **Break 1, the measured fact is left unused.** IOC's evidence (`research/R-CL521-tif.md`) states *"Maker and taker fees are not modelled"*. The fee it left out is now measured on this account at 40 bps a side. On the one week scored, the term it omitted is about 33 to 37 bps a decision at T = 5, against the 2.3 to 8.7 bps execution penalty it measured.
- **Break 2, the cost arrives later, unexamined.** The day a sub-day Kraken strategy is promoted, `loop_bars.py --live` crosses both legs at 80 bps, about 160 bps a round trip at rung 1, with no re-test on the record.
- **What it keeps.** It costs nothing today (no holder), changes no code, and re-opens no settled ruling.

### O2. IOC stays; leg 1 is re-pre-registered on a fresh, unseen window and run; any change of rule waits for a held sub-day Kraken strategy and Hussain's word

- **Break 1, there is no fresh window on our stores.** The minute store is exactly R1, so the window must first be fetched (`scripts/fetch_minute_bars.py`, Binance public klines, no key and no cost). Whether to fetch is a choice made before any reading, and the dates must be fixed in the pre-registration before the bytes exist here.
- **Break 2, the feed is not the venue's.** The minute closes are Binance BTCUSDT. The order would rest on Kraken BTC-GBP or BTC-USD. A touch fill on one book is read off another book's mid. That was true of R1 too (the same provenance), so it is a stated limit, not a new one.
- **Break 3, uncounted trials.** The same three arms (T = 1, 5, 15) scored a second time make six scorings across both runs. The new run must count them: its Bonferroni divisor and its report carry both runs.
- **Break 4, the decisions are still a toy.** `mc_cl521_tif`'s reversal and momentum rules apply, as section 104 of R-CL803-2 found, because no held strategy exists to replay.
- **Break 5, small N.** R1's 5 day-blocks make its intervals narrow for the wrong reason. A fresh window must be long enough in day-blocks to make the interval mean something, and that length is a pre-registered figure with a stated basis.
- **What it keeps.** It answers the open half of R-CL803-2 on data nobody has scored. It moves no code. Its result is ready before the first sub-day Kraken strategy exists.

### O3. Post-then-take at T = 5 becomes the live sub-day Kraken rule now

- **Break 1, it is a live venue-order change.** FIX_DRILL step 6 classes "a venue order" as Hussain's. A provisional build cannot carry it live.
- **Break 2, it re-opens a settled ruling on failed evidence.** Leg 1 FAILED as pre-registered. The only reading for it is the seen week R1, which decides nothing by its own pre-registration.
- **Break 3, there is no strategy for it to serve.** No held sub-day Kraken strategy exists today. The change would sit unused, and when one arrives, its evidence would still be the toy rules.
- **Break 4, the venue's answers add a path the code lacks.** P803A's match act shows that a post-only order crossing at arrival is accepted and then cancelled, read at the first poll. A post-then-take sender must notice that and re-send as a taker. `bar_orders.send_all_then_poll` polls one order to one terminal answer and never re-sends (*"never re-sent"*, its docstring). The change is a new sender path, with its own break-test owed.
- **Break 5, the fill rate and adverse selection are unmeasured.** P803A measured the fee on two GBP 7 fills, not how often a 5-minute touch post fills, nor what the filled ones lose.

### O4. Amend leg 1 by dropping R2, and adopt the R1 reading already printed

- **Break 1, reused holdout.** R1 has been scored and read (131a3e45). Changing the decision rule after reading the result, so that it passes, is the act R3 forbids: *"Nothing about the check may be changed to accommodate the build."*
- **Break 2, small N.** R1 is 5 day-blocks.
- **Break 3, it is a §46.3-shaped amendment.** R-CL803-2's section 106 says so itself: *"a §46.3-shaped question for the ask"*. It cannot be taken in the same act as a build.

### O5. Defer leg 1 until a sub-day Kraken strategy is held, then re-test on that strategy's own decisions

- **Break 1, the deferral has no trigger.** Nothing on the record watches for the first sub-day Kraken holder and re-opens this question. CL-964 itself exists because the ask hung only off a folding row.
- **Break 2, the strategy's own decisions need a window of minutes the store does not hold either.** The fetch problem of O2 break 1 is the same, only later.
- **What it keeps.** It is the only option whose gate could replace the toy rules with a held strategy's decisions.
