# R-CL964-1: the time in force of a live sub-day Kraken order, re-asked now that the maker charge is measured (F153 / CL-964, session A8, 2026-12-02)

*CL-964 carries R-CL803-2 forward, now that CL-803 has folded. R-CL803-2's four steps (`research/R-CL803-2-kraken-tif-with-fees.md`, A7) ran before the probe. Its leg 1 FAILED, by a defect in its own pre-registration: the window R2 holds 0 decisions (section 106, 131a3e45). Since then one of its breaks has been measured: a post-only fill on this account is charged MAKER at 40.0 bps (run P803A, ledger addendum 1421). This note runs the four steps again on the question as it now stands, one commit per step. It is built PROVISIONAL, under the dispatcher's hand from batch B-2026-12-02. Only a live order act would go to Hussain. The 2026-11-11 ruling (IOC, the note under addendum 1065) stands until he rules otherwise.*

**Four-step: step 1 of 4**

**Four-step: step 2 of 4** *(added with step 2; the line above is left as it landed)*

**Four-step: step 3 of 4** *(added with step 3)*

**Four-step: step 4 of 4** *(added with the pre-registration)*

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

## 2. Step 2: every source in full text, graded, at each break

*Read on 2026-12-02 by a research leg briefed for full text only. It fetched the pages and read the PDFs as cached by its fetch tool. Quotes are as it relayed them from the full text. Where the tool restated a figure rather than quoting it, that is said. Each A means peer-reviewed; replication was not checked. Sources graded in `research/R-CL803-2-kraken-tif-with-fees.md` step 2 are not carried over. Only what was re-read on this date is used here.*

| Grade | Source | Read | Bears on | Direction |
|---|---|---|---|---|
| B | Kraken Pro fee schedule, https://www.kraken.com/pro/fees (Kraken sells the execution service; authoritative for its own rule, not a measurement) | full page | O1, O3 (the fee spread) | n/a |
| B | Kraken Exchange Trading Rules, https://kraken.com/legal/exchangetradingrules (same seller) | full page | O3 break 4 (post-only at arrival) | n/a |
| B | Kraken Add Order API, https://docs.kraken.com/api/docs/rest-api/add-order/ (same seller) | full page | O3 break 4 | n/a |
| B | Kraken Spot API rate limits, https://docs.kraken.com/api/docs/guides/spot-ratelimits/ (same seller) | full page | the cancel penalty at T | n/a |
| A | Handa, P. & Schwartz, R. A., "Limit Order Trading", J. Finance 51(5), 1996; read as the NYU Stern working paper FD-94-35, January 1995 draft, https://archive.nyu.edu/bitstream/2451/27249/2/wpa94035.pdf | full text of the DRAFT (a scan) | O2, O3: a limit order converted to market | mixed: theory AGAINST, its data FOR |
| A | Chung, K. H., Van Ness, B. F. & Van Ness, R. A., "Limit orders and the bid-ask spread", J. Financial Economics 53, 1999, https://www.acsu.buffalo.edu/~keechung/limit%20orders.pdf | full text | O2 (Harris & Hasbrouck second-hand only) | FOR |
| C | DeLise, T., "The Negative Drift of a Limit Order Fill", arXiv:2407.16527v1, 2024 (unrefereed, sells nothing; E: worth pre-registering the same post-fill drift on Kraken) | full text | adverse selection of a fill | AGAINST |
| C | Albers, J., Cucuringu, M., Howison, S. & Shestopaloff, A. Y., "The Market Maker's Dilemma", arXiv:2502.18625v2, 2025 (unrefereed, sells nothing; E) | HTML, first 100,000 of 161,799 characters | adverse selection, crypto | AGAINST |
| A | Makarov, I. & Schoar, A., "Trading and arbitrage in cryptocurrency markets", J. Financial Economics 135(2), 2020, accepted version https://researchonline.lse.ac.uk/id/eprint/100409/1/Cryptocurrency_Markets_JFE_final_v4.pdf | full text | O2 break 2 (Binance minutes stand for Kraken's) | AGAINST the proxy |
| A | Politis, D. N. & White, H., "Automatic Block-Length Selection for the Dependent Bootstrap", Econometric Reviews 23(1), 2004 (corrected by Patton, Politis & White 2009, NOT read), https://bashtage.github.io/kevinsheppard.com/files/teaching/mfe/advanced-econometrics/Politiswhite.pdf | full text | O2 break 5, O4 break 2 (few day-blocks) | cautions on small samples |

**NOT USED:**
- Linnainmaa 2010 (J. Finance 65(4)): paywalled, no open copy found.
- Harris & Hasbrouck 1996 (JFQA 31): paywalled, reached only through Chung et al.
- Künsch 1989, Lahiri 1999, Hall, Horowitz & Jing 1995, Politis & Romano 1994: not fetched.
- Kraken futures "maker protection" pages: seen in a search summary only, and they cover futures.
- Plazuelo Pascual et al., arXiv:2506.08718: no Kraken spot data.

### At each break

**The fee spread (O1 break 1, O3).** The Kraken fee schedule bases its tiers on *"the qualifying 30-day spot volume, 30-day futures volume and assets-on-platform threshold for each tier."* The tool restated the tier rows rather than quoting them: tier 1 maker 0.40% and taker 0.80%; tier 2 ($2.5K+) 0.30% and 0.60%; tier 3 ($10K+) 0.22% and 0.38%. Rung 1 matches P803A's 40.0 bps. The Trading Rules: *"A client can ensure that a maker fee is applied by placing limit orders as post-only."* and *"Clients have the ability to cancel any order that is placed and not yet filled without incurring fees."*

**Post-only at arrival (O3 break 4).** The Trading Rules: *"A post-only order will not execute if the limit price matches against the buy or sell side of the order book immediately."* The Add Order page: *"post-only order (available when ordertype = limit)"*. No spot document states whether such an order is refused at submit or cancelled after acceptance. P803A measured it: accepted, then cancelled with reason `Post only order`. A sender must read that cancel; it cannot rely on a refusal.

**The cancel penalty at T.** The rate-limit page: *"Each client has a rate counter per pair, the count starts at 0"* and *"The count is decremented over time by a decay rate based on client tier."* The tool restated the cancel penalty by order age as: under 90 s, +2; under 300 s, +1; 300 s or older, 0. The tier floor is 60. One order per 15-minute bar makes this immaterial at every T tested. It is not a cost in bps.

**Adverse selection (O2, O3 break 5): the sources that argue the other way.**
- Handa & Schwartz's theory: *"Trading via limit order is, in fact, sub-optimal when transaction prices change solely in response to new information."*
- Their test is the design closest to post-then-take: *"The limit order strategy involves placing an experimental limit order which is subsequently converted to a market order if it does not execute within a specified period of time."*
- Their data reads the other way: *"bagging is not a cost to limit order traders, but that non-execution is."* That is NYSE Dow 30, 1988, daily windows, one-share replayed orders, no fees.
- DeLise: *"limit order fills are caused by and coincide with adverse price movements"*, with a penalty *"very close to 1/2 tick"*. That is one day of Treasury futures in a simulator.
- Albers et al.: *"a negative correlation between maker fill likelihood and post-fill returns"*, on a Binance BTC perpetual at a 1.5 bp taker fee.
- Chung et al., relaying Harris & Hasbrouck: *"limit orders placed at, or better than, the prevailing quote perform better compared to market orders."*
- **Scope, all of them:** every adverse-selection cost measured is about the half-spread, roughly 1 bp or half a tick. None is measured at a 40 bps maker-taker gap, on spot crypto, or at a 15-minute horizon with a cross on non-fill.
- So the sources give the sign of the effect, not its size here. That is why a fresh-window test is worth more than a reading off the literature.

**One venue's minutes for another's (O2 break 2).** Makarov & Schoar, against the proxy: *"at the five-minute level the correlation between exchanges is quite low, only 57%, while at higher frequencies the correlation increases: it is 83% at the hourly level and 95% for daily returns."* And: *"Even at the five-minute frequency, the common component in returns explains about 80% of exchange returns on exchanges where the US dollar and tether are a base currency. The only exception is Kraken, where the R-squared is only 40%."*
- **Scope:** January 2017 to February 2018, Kaiko data, with Binance outside the factor analysis. It does not measure 2026 Binance BTCUSDT against Kraken BTC-USD or BTC-GBP.
- No source found argues that substitution is fine.
- **The consequence:** a resting-fill rule that reads Binance's minute mid crossing a level decides Kraken fills with a noisy proxy. R1 had the same proxy, so a new run is comparable to R1. Neither run is a Kraken measurement.
- Kraken's own OHLC, which `adaptive_apex/runtime/broker_bars.py` reads at `KRAKEN_OHLC_URL`, serves only recent bars, so no reader we have reaches a past month of Kraken minutes.

**Few day-blocks (O2 break 5, O4 break 2).** Politis & White: *"available results typically offer little guidance on how to choose b"*, and *"N = 800 does not seem to be a sample size large enough"* for the finite-sample results to approach the asymptotic ones. Their Table 4 shows the bootstrap variance UNDER-estimated in small samples under positive dependence (7.0 to 7.8 against a true 11.1 at N = 200), so intervals come out too narrow.
- **Derived by the research leg from their Theorem 3.1, not a source figure:** the relative standard deviation of the variance estimate is about √(4/(3K)) for K blocks. That is about 0.52 at K = 5 (R1), 0.21 at K = 30 and 0.15 at K = 60.
- No source gives a minimum number of blocks. A window length is therefore chosen a priori with that derivation as its reason, never sourced as a threshold.

## 3. Step 3: the refined set and the recommendation

### What steps 1 and 2 removed

- **O3 (post-then-take live now) is put aside.** It is a venue-order change, Hussain's under step 6. It rests on a gate that FAILED as pre-registered and a seen week. It needs a sender path the code lacks: re-send as a taker when the venue cancels a post with `Post only order` (P803A act 3). The trading rules confirm the order *"will not execute"*, but no spot document says whether it is refused or cancelled. And it would serve no strategy, because none is held.
- **O4 (drop R2, adopt R1) is put aside.** It changes the criterion after the result was read, which R3 forbids. Its 5 day-blocks give a variance estimate with a relative error of about 0.5 (Politis & White, derived), and in the direction of intervals that are too narrow.
- **O1 (close with no re-test) is put aside.** The term the 2026-11-11 test omitted is now measured on this account (40.0 bps a side). Every source that argues against resting measures a cost about 1 bp in size. None of them reaches a 40 bps gap, so the literature cannot settle the size, and only a test can.
- **O5's own form (defer the whole test) is put aside.** Its trigger does not exist, and the fresh window costs nothing to read now. Its one real strength is kept below as a condition: a held strategy's decisions, once one exists, replace the toy.

### The refined option, O2′: IOC stays the rule; leg 1 is re-run, pre-registered, on a fresh window; any change waits for a held sub-day Kraken strategy and Hussain's word

Each refinement answers a break from step 1 or step 2, and each figure has its basis:

- **The window (O2 break 1, break 5).** Binance BTCUSDT 1-minute closes from 2026-11-01 00:00 to 2026-12-01 00:00 UTC, 30 days.
  - Basis: chosen a priori. It is the first whole calendar month after R1, it ends before today, and no gate has scored it.
  - It gives 30 day-blocks against R1's 5. Using the research leg's derivation, the bootstrap variance's relative error falls from about 0.52 to about 0.21.
  - The dates are fixed in the pre-registration before the bytes exist in this tree. The bytes are fetched by `scripts/fetch_minute_bars.py`'s own call (`minute_bars.fetch_window`) into a frozen copy under `artifacts/`, never into the live store, and their digest is recorded with the results.
- **The decision floor, which cures R2's defect.** Derived from data: R1 gave 474 decisions per rule over its 5 decision days, about 95 a day (`artifacts/mc_cl803_2_tif_fees/run1_seeds_803_1065_80302.json`). So 30 days should hold about 2,850 per rule.
  - The floor is 1,000 decisions per rule, chosen a priori at about a third of the expected count, so that a vendor gap of up to two-thirds of the month still lets the run decide.
  - A window under the floor makes the run VOID, not FAIL. That plant is new, and it is the one R2 lacked.
- **The trials (O2 break 3).** The three arms were scored once on R1. This run scores them again, six in all, so the interval level is 1 − 0.05/6. Basis: Bonferroni over every scoring of these arms on real data.
- **The proxy (O2 break 2, Makarov & Schoar).** It is kept, and stated as a limit. R1 used the same Binance proxy, so the two runs are comparable. Neither run is a Kraken measurement, and no reader we have reaches a past month of Kraken minutes.
- **The toy decisions (O2 break 4).** Kept, and stated as a limit (R-CL803-2 section 104, re-measured today: no sub-day Kraken holder).
- **What the result means, fixed now so that it cannot be bent after reading:**
  - **PASS for one or more T:** the evidence for post-then-take survives a fresh, longer window. Nothing changes live. The re-ask condition becomes: when the first sub-day Kraken strategy is held, its decisions replace the toy rules in one more run, and the sender path for a venue-cancelled post is built and planted. Then the time in force for that strategy goes to Hussain as a live act. CL-964 stays OPEN carrying that condition, so the ask keeps a home.
  - **FAIL (no T holds):** IOC stays and is no longer only a ruled default. CL-964 is closed for rung 1. A rung change (the account crossing tier 2 or 3) or a held strategy is what re-opens it.
  - **VOID** (the floor or a plant fails): nothing is concluded, and the defect is reported, as section 106 of R-CL803-2 did.

### The recommendation (PROVISIONAL, self-resolved under the 2026-12-01 direction; the live act is Hussain's)

**O2′.**
- IOC stays the live rule for sub-day Kraken orders.
- Leg 1 is re-pre-registered on the fresh 30-day window above, with the decision floor and the six-trial interval, and run.
- No code on the order path changes in this build.

**Reason.** The fee the ruling left out is measured. The sources give the sign of adverse selection but not its size at a 40 bps gap. The only reading for a change sits on 5 day-blocks of a seen week. And no strategy is held for which the answer would change a single order today. The cheapest honest act is to measure on unseen data now, and leave the rule where it was ruled until a strategy needs it.

**What would change this recommendation.**
- A sub-day Kraken strategy is promoted before the run.
- The account's rung is found above tier 1: the gate is then read at that rung, and its margin decides, as R-CL803-2's step 3 said.

**No new number enters a decision path.** The window, the floor and the interval level are the gate's, not the order path's.

## 4. Step 4: pre-registration of the fresh-window time-in-force gate (R-CL964-1)

*Committed 2026-12-02 by session A8 before any gate code exists and before the window's bytes are in this tree. The gate script gets its own commit, then the fetch and the run, then the results. It measures only. The 2026-11-11 ruling (IOC) stands whatever it reads, and nothing on the order path is built.*

### The gate

`scripts/mc_cl964_1_tif_fresh_window.py`.
- It imports `scripts/mc_cl803_2_tif_fees.py` (as M) and `scripts/mc_cl521_tif.py` (as G), both UNCHANGED. That covers the fills, the latency arm, the fee arithmetic, the cells, `judge`, the plants' worlds and the day-block bootstrap.
- It rebinds one constant at run time, `M.ALPHA = 0.05 / 6`, and says so in its output.
- It writes only its record under `artifacts/mc_cl964_1_tif_fresh_window/` and carries an `R24` literal.

### The window, F (the one real world, and the only one that decides)

- BTC-USD.CC, through `adaptive_apex/series/minute_bars.fetch_window`: Binance public BTCUSDT 1-minute klines, keyed by each minute's close.
- From 2026-11-01 00:00 UTC (inclusive) to 2026-12-01 00:00 UTC (exclusive).
- Fetched ONCE, after the gate's commit, into `artifacts/mc_cl964_1_tif_fresh_window/minutes/` (`cache_dir`), never into the live store. That frozen file is what the gate reads.
- Its sha256 is printed and written with the results. Expected: 43,200 minutes.
- The gate does not read R1 or R2.

### Arms, rungs, worlds

- **Arms.** IOC (the baseline) against post-then-take at T = 1, 5 and 15. Three candidates, scored for the second time on real data (R1 was the first), so **six scorings**.
- **Rungs.** (80,40), (60,30), (38,22), (30,15) and the zero plant (0,0), as in M. The fourth rung of Kraken's table is not run, as before.
- **Latency.** q = 0, 0.5 and 1, as in M.
- **Synthetic worlds.** S-twin, S-mom and S-rev (`G.synth`, 60 days), and the runaway S-run per T and rung (`M.synth_run`), at F's own minute volatility, exactly as `M.gate` builds them from its real world.
- **Rules.** Reversal and momentum, 15-minute bars, H = 4: the toy rules, a stated limit (section 1).

### Criteria (the same as R-CL803-2 section 105, with only these changes)

- **C1, C4 and HOLDS** as `M.judge` computes them, at the interval level **1 − 0.05/6**.
- **Leg 1 PASSES for a T** when every one of these holds:
  - T HOLDS on F under both rules, at rung (80,40) and q = 0.5, on EVERY seed;
  - all plants pass on every seed.
- **More than one T may pass**, and none is preferred. The other rungs and q values are reported and do not decide.
- **FAIL** when no T passes and every plant passes.
- **VOID** when any plant fails. Nothing is concluded from a void run.

### Plants

- **G1 to G4, M's own, unchanged:** the zero-fee reproduction, S-rev must win, S-run must lose, and the fee-omission twin is caught.
- **G5, the decision floor (new; R2's defect).** F holds at least 1,000 decisions under EACH rule. The basis is section 3.
- **G6, the frozen bytes (new).** The sha256 of the window file read at scoring equals the sha256 printed at fetch, and the file's first and last minutes are 2026-11-01 00:01 and 2026-12-01 00:00.

### Seeds

- Fixed: 803, 1065 and 80302 (R-CL803-2's three).
- Fresh: 96412, drawn now.
- 2,000 bootstrap resamples per cell, as in M.

### What the gate does not show

- Kraken's own book (the proxy, Makarov & Schoar).
- Adverse selection inside a minute.
- Any held strategy.
- The fourth rung.
- The sender path for a post the venue cancels at arrival.

**Simulation leg:** scripts/mc_cl964_1_tif_fresh_window.py

**Agreement:** (as of this pre-registration) our one scored week and the step-2 sources agree on the SIGN: a resting order saves the fee spread and loses something to adverse selection. They disagree on the SIZE at a 40 bps gap. The sources measure about 1 bp, and our week measures a net saving of 33 to 46 bps at T = 5 and 15 on 5 day-blocks. This gate exists to test that size on 30 unseen days.

## 5. Step 4: results of the fresh-window gate (R-CL964-1), against pre-registration 1c5aeb93

*Added 2026-12-02 by session A8. The gate was committed alone at 9d4867e2, after the pre-registration 1c5aeb93. The window was fetched once after the gate commit (`--fetch 2026-12-02`): 43,200 minutes, `2026-11-01 00:01` to `2026-12-01 00:00`, sha256 `c015ef9f0c22d73cb0766a79361e66861408398cc433125f0ed6772114977996`, at `artifacts/mc_cl964_1_tif_fresh_window/minutes/BTC-USD_CC_1m.csv` and committed with these results. The gate was then run ONCE as committed, on seeds 803, 1065, 80302 and 96412. Record: `artifacts/mc_cl964_1_tif_fresh_window/run1_seeds_803_1065_80302_96412.json`, exit 0. There was no development run, so no scoring went unrecorded.*

**Simulation leg:** scripts/mc_cl964_1_tif_fresh_window.py

### The verdict, as pre-registered: leg 1 FAILS for every T (FAIL, not VOID)

- **All plants pass on every seed.** G1 to G4 as in M. G5: 2,871 decisions under each rule against the floor of 1,000. G6: the bytes scored are the bytes fetched, and the span is exact.
- **No T HOLDS on F under both rules on every seed**, so the verdict is FAIL for T = 1, 5 and 15.

### Why it fails: C1 everywhere, C4 nowhere in the reversal world

The cells are at rung (80,40), q = 0.5, interval level 1 − 0.05/6. Each figure is candidate minus IOC, in bps after fees, as point [lo, hi]. Seed 803 is shown; the other three seeds agree to within about 1 bp on C1.

| T | Reversal C1 | Reversal C4, net 1% tail | Momentum C1 | Momentum C4, net 1% tail | Rested legs |
|---|---|---|---|---|---|
| 1 | −14.2 [−15.6, −12.7] | +16.3 [−41.9, 31.6]: not shown within the saving | −14.0 [−15.8, −12.1] | +9.4 [−26.3, 36.7]: not shown | 21% |
| 5 | −34.0 [−36.0, −32.3] | +14.5 [−57.3, 47.3]: not shown | −33.4 [−35.4, −31.4] | +26.5 [−30.2, 54.5]: within | 47 to 48% |
| 15 | −42.4 [−44.4, −40.4] | +34.3 [−42.9, 46.6]: not shown | −43.3 [−45.8, −40.7] | +18.0 [−18.0, 56.8]: within | 60 to 61% |

- **C1 (the mean cost) BEATS IOC in every deciding cell, on every seed.** The interval is tight on 30 day-blocks, and the saving reproduces R1's within about 3 bps: −34 against R1's −36.9 at T = 5 reversal.
- **C4 (the tail) is what fails.** The pre-registered test is that the interval's LOWER bound must lie above −S, where S is the cell's mean saving. In the reversal world the lower bound is −42 to −76 bps against an S of 33 to 43 bps, on every seed.
- **The point estimate of the tail is BETTER for the candidate in every cell**, from +6 to +37 bps. The criterion fails on the width of a 1st-percentile interval, not on a measured worse tail.
- In the momentum world T = 15 HOLDS on all four seeds. T = 5 HOLDS on three; on 96412 it misses.

### The higher rungs (not deciding; seed 803, q = 0.5)

| Rung | T = 5, C1 reversal / momentum | T = 15, C1 reversal / momentum |
|---|---|---|
| (60,30) | −24.5 / −23.9 | −30.4 / −31.1 (momentum HOLDS) |
| (38,22) | −11.1 / −10.7 | −13.7 / −14.1 |
| (30,15) | −10.1 / −9.7 | −12.5 / −12.8 |

C1 still BEATS at every rung. HOLDS fails at every rung above (60,30), and again it fails on C4.

### What the result means, read only as the pre-registration fixed it (section 3)

- **FAIL: IOC stays** for live sub-day Kraken orders. Its standing is now that of a rule a fee-counted, fresh-window, pre-registered test did not overturn, not only that of a ruled default.
- **CL-964's question is answered at rung 1.** It re-opens on either of two conditions: the account moves rung, or a sub-day Kraken strategy is held, whose decisions then replace the toy rules.
- **Recorded as the finding (R3: a build that does not move the verdict is the finding).** The C4 criterion cannot be met at this sample size for the 1% tail. About 29 decisions sit below the 1st percentile out of 2,871, and their day-block interval is 70 to 100 bps wide, against a saving of 33 to 43 bps.
  - So, at this N, this gate's tail test could pass only a candidate whose tail was far better than IOC's.
  - Whether the tail criterion should be a different quantile, a different materiality or a larger N is a §46.3-shaped question. It is NOT taken here and NOT taken in the same act as any build.
  - The criterion was not changed, and the verdict stands as FAIL.

### Breaks on the reading (step 14)

- **Reused holdout:** none. F was unscored, and fetched after the gate commit.
- **Hindsight labels:** none. The toy rules decide from past closes only (`mc_cl521_tif`).
- **Small N per cell:** 30 day-blocks for C1. C4's 1% tail rests on about 29 decisions, and that is its stated limit (above).
- **Uncounted trials:** six scorings, counted in the interval level. There was no development run.
- **Cost differences:** the rungs are the registry's and Kraken's own. The proxy feed (Makarov & Schoar) is a stated limit shared with R1.
- **A settled ruling it re-opens:** none. The verdict leaves the 2026-11-11 ruling as it is.
- **An existing module it duplicates:** none. The gate imports M and G unchanged.

**Agreement:** (results, 2026-12-02) on the MEAN, all three legs agree that the fee spread dominates at rung 1: our 30 unseen days, R1 and the sources' sign all put a post-then-take saving of about 33 to 43 bps a decision at T = 5 to 15, far above the roughly 1 bp of adverse selection the sources measure. On the TAIL they DISAGREE with the decision rule. The point estimate says the candidate's 1% tail is no worse, but the pre-registered test cannot certify that at this N. The rule decides, so IOC stays.

**Dated note, 2026-12-22 (session A8; amos-assistant's word, under the standing rule of ledger addendum 1833: a source counts only on its FULL text).** Each source in section 2 was fetched raw by session A8 on 2026-12-22 with curl (no fetch tool's summary in between). The PDFs were turned to text with pdftotext, and the HTML pages were stripped of tags. Every quote section 2 uses was then searched, normalised for case, punctuation and line-break hyphens, in the text of the source it cites. The sha256 below is the first 16 hex characters of the fetched bytes.

| Source | Fetched | sha256 (16) | Quotes found verbatim |
|---|---|---|---|
| Kraken Pro fees, https://www.kraken.com/pro/fees | HTML, 2,581,488 bytes | `35f7965f0beb7607` | 1 of 1 |
| Kraken Exchange Trading Rules, https://kraken.com/legal/exchangetradingrules | HTML, 718,693 bytes | `c454bcbbff357c04` | 3 of 3 |
| Kraken Add Order API, https://docs.kraken.com/api/docs/rest-api/add-order/ | HTML, 404,678 bytes | `3a87bd7c7d59577d` | 1 of 1 |
| Kraken Spot API rate limits, https://docs.kraken.com/api/docs/guides/spot-ratelimits/ | HTML, 233,296 bytes | `961f9057e0c82ee3` | 2 of 2 |
| Chung, Van Ness & Van Ness 1999, https://www.acsu.buffalo.edu/~keechung/limit%20orders.pdf | PDF, 296,960 bytes, 13,701 words | `179159ca85bd7b75` | 1 of 1 |
| DeLise 2024, arXiv:2407.16527v1, https://arxiv.org/pdf/2407.16527v1 | PDF, 841,311 bytes, 10,975 words | `86bdcfe2ae09ea0e` | 2 of 2 |
| Albers et al. 2025, arXiv:2502.18625v2, https://arxiv.org/pdf/2502.18625v2 | PDF, 4,357,172 bytes, the whole paper (18,788 words), replacing the earlier truncated HTML read | `0d632558381334e1` | 1 of 1 |
| Makarov & Schoar 2020, accepted version, https://researchonline.lse.ac.uk/id/eprint/100409/1/Cryptocurrency_Markets_JFE_final_v4.pdf | PDF, 1,299,766 bytes, 20,052 words | `c697e236f50b0172` | 2 of 2 |
| Politis & White 2004, https://bashtage.github.io/kevinsheppard.com/files/teaching/mfe/advanced-econometrics/Politiswhite.pdf | PDF, 250,450 bytes, 7,828 words | `5bd150e617e8fda2` | 2 of 2 |
| Plazuelo Pascual et al., arXiv:2506.08718 (already NOT USED above) | PDF, 2,167,566 bytes | `8497ac1ddd40619b` | none quoted; stays NOT USED |

**NOT USED: Handa & Schwartz (1995 draft / J. Finance 1996).** The working-paper host (archive.nyu.edu) refused the connection on 2026-12-22, and the journal article is paywalled. It has gone to amos-assistant as a literature request.
- **What loses its support:** its three quotes in section 2. These are the theory that limit orders are sub-optimal under information-driven prices, the closest design to post-then-take, and its NYSE data reading non-execution, not adverse selection, as the cost.
- **What stands:** the adverse-selection sign rests on DeLise and Albers et al., both read in full. The verdict (IOC stays, the tail not certifiable at this N) rests on our own fresh-window measurement, not on any source. Nothing in the results moves.
