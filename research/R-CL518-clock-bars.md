# R-CL518 — a coarser bar is cut by the clock, never by position

*Session adaptive-apex-oneclick-prod-18, 2026-11-04. Cluster F14-VENDOR-FETCH-AND-TIME (F14#8), row CL-518, Needs a ruling: no.
Grades: A peer-reviewed, B practitioner, C marketing or anecdote, D our own measurement, E a priori.*

## 1. Route (R4, in order)

**The claim.** `adaptive_apex/data_vendors/market_data.py` `_eodhd_intraday`: `series = series[k - 1::k]`, and `hourly[k - 1::k]` for 4h and 8h.

1. Our own data, measured on this tree: SPY's 4h bars are four hours apart 42.3% of the time and its 8h bars never; AMD 44.0% and never; BHP.AU 39.0% and never; EURUSD 80.3% and 67.2%; BTC-USD 99.9% and 99.7%. SPY's 4h stamps sit on 9 distinct hours.
2. The docstring says "15m is resampled from native 5m" and does not say how.
3. Provenance: no ruling chose position.
4. Consumers: the creation judge's 15m, 4h and 8h cells, `run_specifications` families, `g4_clock`, `intraday_session`, `fill_convention`. Derived from data: 46 of the 49 paper strategies state 1d and the other 3 state no interval, so none stands on these bars. Of the judged rows, none of 1,878 on 15m, 4h or 8h has passed.
5. The store shows it: the cached 15m files and every read of 4h and 8h.
6. The ledger: CL-517's addendum 1059 built `CLOSE_AFTER_STAMP` beside it and logged this row.

**The claim survives.**

## 2. Check what exists

`tools/capability_inventory.py --check resample` lists 55 modules, none cutting by the clock. `research/intraday_session.SessionClock` already answers which trading day a bar is in, and is reused. `CLOSE_AFTER_STAMP` is unchanged, on purpose: see section 8.

## 3. Differential

- **A: position is simply wrong, and the phase moves at each gap.** Supported by section 1.
- **B: position is a form of event time, which the literature favours.** Section 7's source against. Separating evidence: event time needs its bars to carry equal activity. Every k-th hourly bar carries k hours of whatever trading happened, so it is event time only in the count of vendor rows, which is not activity. Rejected.
- **C: the rules do not care, so leave it.** Not supported: a daily rule on 8h bars reads irregularly spaced closes as one clock, and CL-517 could not place a session's first half-hour on them.

## 4. Gap

Missing: bars whose stamp says which part of the day they cover. Today a gap shifts every later bar.

## 5. Classification

No money, order, universe or compliance act, and no held strategy stands on these bars. It does change the inputs of future creation cells on 15m, 4h and 8h. **It is a change in a decision path, and it adds no number: the row was logged as needing no ruling.** Two readings are provisional, section 9. Not a stop.

## 6. Pre-mortem

1. **A strategy passed on a positional 15m file was re-read on a clock file.** No such pass exists. A later refetch is what would move it, and F29's restatement reader names it.
2. **The tail lag hid today's bar.** A slot still open is no bar, so a session venue's last short slot waits for the next day's first bar. Accepted: causal, and no live path reads these bars.
3. **Extended-hours data carried real information.** See R-CL518-2.
4. **A cached 15m file stayed positional for good.** See section 9.

## 7. Research, graded

| Grade | Source | What it gives | How it was used |
|---|---|---|---|
| A | Hayashi and Yoshida, *On covariance estimation of non-synchronously observed diffusion processes*, Bernoulli 11(2), 2005 (already the estate's source for `g4_clock`) | Pairing returns needs each return's actual time span; position is not time | Why a bar must say what it spans |
| A | Clark, *A subordinated stochastic process model with finite variance for speculative prices*, Econometrica 41(1), 1973 | **Against:** clock time is not the natural clock of prices; activity time is | The strongest case against a clock cut, answered in section 3 B |
| B | López de Prado, *Advances in Financial Machine Learning*, ch. 2, 2018 (sells funds and courses) | **Against:** activity bars have better statistics than time bars. A practitioner critique doubts that it carries through to strategies | A later row could build activity bars, but the estate has no volume on these closes. Not this row |
| B | Binance kline records (a community example and wrappers; the official page was not returned by the search) | A 4h kline opens on a UTC 4-hour boundary | Crypto's cut lands on those same boundaries, tested. Secondary, so the test pins our arithmetic and not their documentation |

**Decided on A, shaped by B.** The session anchor is not settled by any source here. It is decided by our own measurement, under a rule fixed first.

**The selection, measured on our cache, derived from data** (`scripts/mc_cl518_clock_bars.py`; the share of days whose bars sit at the series' commonest offsets from the open):

| Series | SESSION | UTC grid | Positional |
|---|---|---|---|
| SPY.US | 0.991 | 0.657 | 0.377 |
| AMD.US | 0.991 | 0.657 | 0.353 |
| BHP.AU | 0.993 | 0.308 | 0.253 |
| ISUS.LSE | 0.726 | 0.437 | 0.204 |

The median gain is 44.4 points against a pre-registered bar of 5, so SESSION is adopted. ISUS.LSE's 0.726 is the weakest and is not explained here: its 1h stamps carry half-hours on 7% of bars.

## 8. Reconciliation

- **`CLOSE_AFTER_STAMP` stays true by design.** prod-e0 asked that it move with this row. A bar keeps its last finer bar's own stamp, so 15m still closes 5 minutes after its stamp and 4h one hour after, a short slot included. Moving the stamp to the slot's start would have made a short slot's close wrong. So its values do not move, and only its comment does.
- **`g4_clock.disaggregate_blocks`** takes any blocks whose stamps are hourly stamps, so it needs no change: tested, I6.
- **Code against row:** the row says "every 4h/8h file (both vendors)". They are not files: 4h and 8h are cut on read, so they change at once. Only 15m was cut at fetch and written.

## 9. Simulation and break test

The gate is pre-registered in its docstring. GREEN on seeds 20261104, 518, 7. Plants positional, open-tail and two-days each go RED.

Break test:
- **Reused holdout:** a cell re-judged on clock bars would be a second look at the same calendar. `progress_done` keeps a judged cell from re-running, and a knock-again needs new bars. **What it does not stop:** a bar count that changes moves where a cell's holdout boundary falls when a cell first runs. That is the correct series for that cell.
- **Hindsight labels, uncounted trials:** nothing is selected from outcomes. No rule's result was read in choosing the arm.
- **Small N:** four series chose the arm, and the gap is wide on all four.
- **Cost differences:** none. Costs do not read the cut.
- **A settled ruling it re-opens:** none found.
- **An existing module it duplicates:** none: `SessionClock` is reused.
- **What it misses, stated:** a cached 15m file stays positional until it is next fetched. The 5m bars it was cut from were not kept, so it cannot be re-cut on read. Its sidecar has no `cut` key, which is how to tell. **I did not refetch 946 files, and I did not change when they refresh.** Until then 15m cells read mixed vintages, and that is logged as a limit.
- **A venue with no clock** (XETRA and others) takes the UTC day, so its bars are stable but not session-anchored.

**R-CL518-1, self-resolved, provisional:** the session anchor, chosen by the rule above. **R-CL518-2, self-resolved, provisional:** a session venue's bars are session bars, and a finer bar outside the session belongs to no slot. It is 12.3% of SPY's newest 1h bars. Its move still reaches the next bar's return, because returns run close to close. Alternative: give extended hours their own slot, which keeps a price nobody at this account trades at. Both IN FORCE, AWAITING PRESENTATION.

**What it does that no check requires (R3):** a bar's stamp now says which part of the day it covers, on every reader at once, and a longer history never changes a bar already cut.

**Agreement:** code and measurement agree that position is wrong, and the measurement chose the anchor. The literature disagrees in one place: Clark and López de Prado favour activity time over any clock. That is unresolved here, because these series carry no volume. It is a reason to doubt clock bars are the best bars, and no reason to keep position.
