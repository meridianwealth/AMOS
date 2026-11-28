# R-F153 — the live loop on the broker's own bars: readers, the derived bound, and one fill level

F153-BROKER-BAR-CUTOVER (CL-629 founding, CL-521, CL-520, CL-541). Session A6,
worktree wt-A6, 2026-11-11. Hand: amos-assistant on Hussain's word, "A6 now has
f153". Method: ledger addendum 411 and `FIX_DRILL.md`.

## 1. Route (R4)

The claims, each with its FILE and QUOTE:
- **CL-629.** `adaptive_apex/research/fill_convention.py`: `DELAY_BOUNDS` reads
  *"the live loop's measured poll interval 3,600 s plus ..."*. Nothing in that
  basis bounds when the bar reaches the loop. Answered at **step 3**
  (provenance and its scope), under clause (c): a declared basis bounds what it
  names and never the value of what it omits. **Ruled since:** R-CL629-1,
  addendum 1129.
- **CL-541.** In the same file, `_latency_plan` reads
  *"inner.append(float(fine[k][1]))"*: the minute feed's LEVEL is placed
  between two closes of the bar feed. Answered at **step 1**, our cached data:
  `artifacts/cl521_ii_bound_pricing_2026-11-04.json`, EURUSD bar above minute on
  99.4% of 469 bars, median +2.74 bps.
- **CL-520.** `bound_rejudges_due` lists rows and *"nothing re-runs them"*. The
  register row's own words. Answered at **step 2**.
- **CL-521.** The live path runs once per tester cycle. Answered at **step 5**:
  `data/tester/loop_progress.jsonl` records 24 cycles a day.

## 2. Differential

For CL-541, two candidate gaps:
- **(a)** The fill's LEVEL is mixed across feeds.
- **(b)** The gap is a real half-spread the fill pays, which no mixing explains.

What separates them: the gap's stability. Daily medians run +2.64 to +2.84 bps
(sd 0.72) across a week. That is above EURUSD's registered 1.40 bps spread, and
the spread is charged separately by the registry. A half-spread would also make
the level wrong on BOTH legs, not only where one leg falls back.

So it is (a): the defect is mixing levels. Charging spread is the registry's
job, and that job is unchanged.

For CL-629 the candidates are the scheduler cadence and the SOURCE's
publication. R-CL629-1 rules the source.

## 3. Gap (R3)

**Missing:**
- A reader of the executing broker's own bars.
- A store of the live loop's decisions, and the bound derived from it.
- A fill priced on ONE feed's level.
- A re-run trigger for a bound that is superseded by something better than the
  a-priori figure.

**What the system does today without them:**
- Every sub-day decision is priced at the a-priori 3,600 s or 3,660 s bound.
- The live path reads EODHD on an hourly cycle.
- A minute-feed fill carries that feed's level as if it were return.

## 4. Classification (step 6)

- **Not a HALT class:**
  - The readers are read-only, with no order, account or key.
  - The derived bound replaces the declared one only by the rule R-CL521-1 (v)
    and R-CL629-1 (iii) already ruled.
  - CL-541's anchor removes a pricing artefact and puts no new number in a
    decision path. It is one policy word, "level", that reverts it.
- **HALT class, raised and not built:**
  - The ORDER module of R-CL521-1 (iii).
  - The time-in-force of a live sub-day order (R-CL521-3 (iv)). This is a
    venue order.
- **One self-resolved reading, R-CL520-1 (§9).** A derived bound supersedes the
  a-priori bound for the re-run. It is retire-only.

## 5. Pre-mortem

Assume this failed in a month. Why?
- **(i) A minute store missing the anchor minute.** Every fill would fall back,
  silently shrinking executable bars. Mitigation: it is named `NO_ANCHOR` per
  bar, and counted in the plan.
- **(ii) A tick store polluted by a test or by another venue.** Mitigation: the
  store is read per venue, malformed rows are skipped, and gate I4 holds the
  venue split.
- **(iii) IBKR's history serving delayed data after a re-login.** Mitigation:
  `mktDataDelay` other than 0 is refused by name.
- **(iv) A derived bound that is optimistic because the loop decided only in
  quiet hours.** Mitigation: it is a 95% upper bound on the p90 of real
  decisions, and it is re-read at every sweep.

## 6. Research, graded (addendum 411 scale)

| Source | Grade | Finding used |
|---|---|---|
| Hasbrouck 1995, *J. Finance*, "One security, many markets" | A | Feeds of one asset share an efficient price with transient deviations. Returns transfer between feeds; levels do not. |
| Putniņš 2013, *J. Empirical Finance* 23:68–83 | A, **argues the other way** | Feeds' noise differs, so a return carried from the noisier feed imports its noise. Tested here as gate I2, a moving basis: the carried fill's error is bounded by the basis CHANGE over the delay window, never by its level. |
| Ding, Hanna & Hendershott 2014; Bartlett & McCrary 2019 | A | Feed latency differences are milliseconds. They do not bear on bar-close decisions; basis does. |
| Bailey & López de Prado 2014; Harvey & Liu 2015; White 2000 | A | A re-score of a fixed rule under a figure fixed beforehand adds no model to N. A retire-only filter lowers false positives, and survivors keep the original deflation. |
| Gelman & Loken 2013 | A, **argues the other way** | A measurement picked after seeing which verdicts it flips is a trial. Here the derived bound's rule is fixed in code before any re-run. |
| Harris & Hasbrouck 1996 (for resting limits); Foucault, Kadan & Kandel 2005 (against) | A | Inform the TIF ruling (§10). Not built. |
| Kraken REST OHLC docs | B: Kraken documents its own API | *"The last entry in the OHLC array is for the current, not-yet-committed timeframe"*. The reader drops it, and also drops any bar our clock has not passed. |
| IBKR Client Portal history docs, from search extracts (pages 403) | B: IBKR documents its own API | `bar`, `period`, `outsideRth`; pacing figures differ between versions. Read off the live answer instead (§7). |
| Ratio vs difference back-adjustment (backtest vendors' guides) | C | Not leaned on. |
| Whether the 2.74 bps gap co-moves with the spread | E | Pre-registered as gate I2's moving-basis world. A live hour-of-day split is left for the first FX re-run. |

## 7. Measured on this tree

**Kraken.** Publication lag measured by prod-a1 (addendum 1127): 35 bars,
median 1.83 s, p90 upper bound 3.65 s.

**IBKR EURUSD 1-minute bars.** Measured by this session through the same
reader the loop decides on, with `scripts/measure_publication_lag.py`
`--source ibkr_history`. Record:
`artifacts/f153_publication_lag/ibkr_history_eurusd_2026-11-11.json`.
- The gateway read AUTHENTICATED at 15:00:24Z.
- The history answer carried `mktDataDelay` 0, `barLength` 60, and bar START
  times in milliseconds, with the forming bar last.
- Figures: see the addendum.

## 8. Simulation

Gate: `scripts/mc_f153_broker_bars.py`, pre-registered in its docstring. Seeds:
153, 541, 629 and 20261111 (the fresh seed). 200 worlds per invariant.

**Verdict: GREEN on every seed.**
- I1: the constant gap is exact.
- I2: the moving basis keeps the ratio median at 0.43–0.50 bps against the
  level policy's 2.78–2.92 bps.
- I3: the derived bound covers the true p90 on 94–96.5% of worlds.
- I4: no venue bleed.

**Plants: both RED.**
- P1: the level policy carries the gap.
- P2: the plain sample p90 at n of 29 to 40 covers only 28–36% of worlds.

**Amendment 1:** trial 1 was RED on I2 alone, from the gate's own tolerance
(see its docstring). Two trials are counted; trial 1's record is kept.

**Scenario coverage.** The research's own counter-case, a moving basis
(Putniņš), is I2. Neither case the research names is left uncovered: the
anchor instant missing, and a half-spread posing as a level.
- The missing anchor is a unit test, by name.
- The half-spread is excluded by §2's measurement, and the spread stays charged
  by the registry.

## 9. Break-test before adopting (step 14)

- **Reused holdout:** none. Nothing is re-judged by this build.
- **Hindsight labels:** none.
- **Small N per cell:** the derived bound refuses below 29 decisions, and below
  that it is None, never 0.
- **Uncounted trials:** the gate's two trials are counted.
- **Cost differences:**
  - The anchor removes a level artefact and never a charged cost.
  - The registry's spread is untouched.
- **A settled ruling it re-opens:** none.
  - R-CL517-2's declared bound still stands wherever no derived bound exists.
  - R-CL521-2's late-fill rule is unchanged.
  - R-CL520-1, the reading that a derived bound triggers the (iv) re-run, is
    self-resolved, retire-only, and sent to amos-assistant.
- **An existing module it duplicates:** none.
  - `publication_lag` and `bar_scheduler` are reused.
  - EODHD's lag comes from F132's `bar_refresh.lag_summaries` (A2) and is not
    measured twice.
  - The probe script is extended rather than forked.

## 10. Not built here, and why

- **The scheduler process.** That is `scripts/loop_bars.py`: the shadow tick
  recorder, plus its LOOPS registration.
- **The order module.**
- **TIF.** HALT class (venue order), routed to amos-assistant.
  - Researched: Kraken's GTC default is the hazard, and IBKR's MKT orders take
    IOC/DAY.
  - Recommendation: a marketable IOC with Kraken's `deadline`, never resting
    across a close.
- **CL-520's re-run runner.**
- **The daily-FX due-time row A2 is logging.**

Each is in the addendum's LEFTOVERS.

**Agreement:**
- Code, vault and research agree that a live decision reads its broker's bars
  (R-CL629-1), and that a bound may only be derived from what was measured.
- They DISAGREED on the fill level. The code mixed feeds, while the vault's
  CL-541 row and the literature say returns, not levels, transfer between feeds.
  The reconciled picture is the ratio anchor.
- The declared-bound basis was a stale document in R4's sense. It named the
  poll and omitted the publication lag.

## 11. Second round, same day: the loop, the order module, and two corrections

**The reader, amended.** `broker_bars._closed` now drops the venue's LAST entry always, as well as any bar our clock has not passed.
- The loop's own plant found the gap. Just after a close, Kraken's last entry can be the bar that has just ended, and Kraken documents that entry as *"not-yet-committed"* (B). The first reader counted it closed as soon as our clock passed its close, so a decision could read a bar still taking prints.
- The IBKR lag measured at 15:02 to 15:47 used the looser rule. It is re-measured under the strict rule in `artifacts/f153_publication_lag/ibkr_history_eurusd_2026-11-11_strict.json`, and that is the record `scripts/loop_bars.py` reads.
- Kraken's 1127 measurement already dropped the last row, so it stands.

**The loop.** `scripts/loop_bars.py` is registered in `scripts/daemon_manager.py` LOOPS as `bar_loop`, `--continuous`, and named in the ghost walker's pattern.
- It decides each SUB-DAY holder on its broker's bars, using the twin's own registered family rule, at bar close plus the measured median lag.
- It retries until the bar shows, or records MISSING.
- It writes `bar_scheduler.TICK_STORE`.
- With no sub-day holder (all 49 held strategies are daily today), it writes an hourly heartbeat.
- A cold start's first firing is late (775 s in the smoke run) and stays in the record. Including restarts in the derived bound is the conservative reading.
- `--root` is taken literally: `live_root` maps a worktree onto the live tree, and the first smoke run wrote three files there. Those files were removed: one heartbeat row, its lock and a state file, all created by that run.

**The order module, CL-521 RULED** (note under addendum 1065, *"recommendation taken"*). `adaptive_apex/runtime/bar_orders.py`:
- A marketable IOC with the engine deadline at decision plus 10 s (`submit_resolution.DEADLINE_SECONDS`, the constant the live bot already sends).
- `LiveOrderRouter` carries an explicit `tif` and refuses one that would override a market-on-open session.
- The Kraken adapter sends `timeinforce` IOC, refusing any other TIF it does not send.
- The preflight (the operator's `--live`, the T2 gate's READY state, the kill switch's settled reading, the F105 live root) holds every order with every reason.
- Every due order is sent before any is polled. The intent is journaled before its send. A lost answer is resolved by client id through `submit_resolution`, never re-sent.
- The registered loop runs in SHADOW, so it never sends. That matches T2's own rule that `--live` is the operator's act.
- **Limit, carried:** whether Kraken accepts `timeinforce=IOC` on a MARKET order rests on Kraken's docs (B) and is not verified against the venue. A refusal would read SUBMIT_REFUSED and fill nothing. Check it with a `validate` request on the first authorised live session, before any sub-day strategy goes live.

**R-CL520-1, break-tested at Hussain's request** (`research/R-CL520-rejudge-policy.md`; `scripts/mc_cl520_rejudge_policy.py` GREEN, 2 trials).
- P1 (re-check on a material delay move) fires on noise 19 to 24% of the time at n of 29, and 3 to 4% at n of 100.
- P2 (promotion) holds in no version. Base rate, not holdout reuse, breaks it: re-testing about 19,500 failed nulls at 2.5% promotes about 2.5% of them, even on fresh data.
- As-built is blind to later drift.
- Recommended: as-built, plus P1 retire-only at both bounds of at least 100 decisions (grade E, to pre-register), and no promotion.
- CL-520's runner waits for Hussain's choice.

## 12. The graded sources, grade first (the conformance reader's form of §6)

| Grade | Source | Used for |
|---|---|---|
| A | Hasbrouck 1995, *J. Finance* | returns transfer between feeds, levels do not |
| A | Putniņš 2013, *J. Empirical Finance* (argues the other way) | feeds' noise differs: gate I5, the trailing-median level |
| A | Bailey & López de Prado 2014; White 2000 | a re-score under a pre-fixed figure adds no model |
| B | Kraken REST OHLC and AddOrder docs (Kraken documents its own API) | the last entry is not committed; IOC, deadline |
| B | IBKR Client Portal docs, search extracts (IBKR documents its own API) | history bar, period, delayed data |
