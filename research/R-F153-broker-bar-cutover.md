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
