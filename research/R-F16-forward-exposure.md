# R-F16 — forward evidence: one point per bar, and whether the engine saw the market

*2026-10-07, fault cluster F16-PAPER-AND-FORWARD-EVIDENCE (CL-08, CL-63),
folded as `L12 CR-FORWARD-EXPOSURE`. Sources were read from source unless
marked CITED AND NOT QUOTED. The full extraction notes, with page
references, are in the session scratchpad. Every quote below is
reproduced from them.*

## The question

* **CL-08.** `paper_running_score` is fed every row of a store written
  once per loop cycle. Is a cycle snapshot an observation, and what
  should the score stand on?
* **CL-63.** "No trades" reaches every forward consumer whether the rule
  was quiet or the engine was stuck. What distinguishes the two, and
  what may a consumer do with a period in which the engine saw nothing?

## Leg 1 — graded sources

| Grade | Source | Quote (from source) | What it decides here |
|---|---|---|---|
| A | Lo (2002), "The Statistics of Sharpe Ratios", *FAJ* 58(4) | *"in a sample of 60 observations, the standard error of the Sharpe ratio estimator is 0.188 when the true Sharpe ratio is 1.50"* (p.38; it reproduces SE = sqrt((1+SR²/2)/T) exactly); *"for non-IID returns, the adjustment factor for time-aggregated Sharpe ratios is generally not [sqrt q]"* (p.40); serial correlation can overstate an annual Sharpe *"by as much as 65 percent"* (abstract) | T counts INDEPENDENT returns, so a copy adds nothing. Annualise by sqrt(returns per year). Publish the SE. Record lag-1 autocorrelation because sqrt(q) is IID-only. |
| A | Hurlbert (1984), "Pseudoreplication…", *Ecological Monographs* 54(2) | *"the use of inferential statistics … with data from experiments where … replicates are not statistically independent"* (abstract) | The BAR is the unit. A 20-point floor met by repeats is pseudoreplication by definition. |
| A | Merton (1980), *JFE* 8, read from NBER WP 444 | *"nothing is gained in terms of accuracy of the expected return estimate by choosing finer observation intervals"* (A2); variance accuracy *"can be improved"* by finer intervals (A3); the model's X_k are i.i.d. returns over each interval | **The contrary leg.** It argues for MORE observations, but only for genuine sub-interval returns. A duplicate snapshot's return is exactly 0 by construction, not a draw, so it does not rescue the rows. |
| A | Bailey & López de Prado (2012), "The Sharpe Ratio Efficient Frontier", *J. Risk* 15(2) | *"MinTRL is expressed in terms of number of observations, not annual or calendar terms"* (p.11); the formula is taken from the authors' appendix code | MinTRL for annual SR 0.5 against 0 at 95% is ~2,730 daily bars (~10.8 years). The 20-bar floor is a DISPLAY minimum, not an evidence threshold. |
| A | FIX Protocol OrdStatus (39) / CumQty (14), a normative standard | *"Canceled — Canceled order with or without executions"*; Pending Cancel *"DOES NOT INDICATE THAT THE ORDER HAS BEEN CANCELED"*; Done for Day is restated for a GTC order (App. D J.1.c) | Branch on the FILLED QUANTITY, never on the status word. Pending Cancel and Done-for-Day are non-terminal. |
| B | Kraken REST API docs (venue documentation; Kraken sells the venue) + Kraken Support | *"canceled = order canceled; expired = order expired"*; *"Orders partially filled before March 2021 would display as 'Cancelled'"* | A cancelled order with vol_exec > 0 has existed on this venue → ERROR, never FLAT. Rejects are AddOrder errors, not a status → the lifecycle never left FLAT. |
| A | Rubin (1976), "Inference and missing data", *Biometrika* 63(3), abstract only (full text paywalled) | *"it is appropriate to ignore the process that causes missing data if the missing data are 'missing at random'"* | A STUCK or STALE period is MISSING, not zero. Reading it as "no trades" IMPUTES a zero, which no condition licenses. |
| A | Kaplan & Meier (1958), *JASA* 53 | *"One cannot simply ignore the 250 losses … 15/850 = .018, an absurd result"* (p.460) | A rate needs EXPOSURE. Unexposed time counted as event-free is the absurd result in rate form. |
| A | SEC, *In re Knight Capital* (2013), regulatory finding | reject e-mails that *"Knight did not design … to be system alerts"* (¶19); the root cause was a cumulative-quantity function (¶18) | A terminal outcome must be visible, and the filled quantity is the field that must not be wrong. |
| A | FIA (2024), *Best Practices for Automated Trading Risk Controls* (industry best practice; graded A- by the reader as normative but not a standard) | *"the strategy should be disabled until an authorized person re-enables it"* (§3.2) | **The contrary leg for CL-63.** An auto-reset must not loop forever: halt visibly after repeated failures. |

**CITED AND NOT QUOTED, and shaping nothing:** Opdyke (2007). The γ3/γ4 terms
of Bailey & López de Prado already carry non-normality. **Grade B and shaping
nothing beyond confirming the derivation:** QuantConnect's 365-day
convention for crypto. Annualising from the series' own calendar makes a
convention unnecessary.

## Leg 2 — own measurement (our stores, 2026-10-07)

* `data/tester/t1_state.jsonl` holds **9,383 rows for 15 strategies**.
  S-BG-0238 is **917 rows on 20 bar dates** (~46x). Every scored strategy
  published from **at most 21** distinct dates. The row's own figure for
  S-BG-10385 has MOVED: it read 1 non-zero return and is measured today
  at 9 dates and 7 non-zero returns.
* Measured on the same store: the old reducer shrank the published score
  by about sqrt(46). S-BG-0238 reads **0.468 old and 3.07 new (se 1.69)**.
  Under the bar floor, **7 of 12** previously scored strategies now
  refuse (5 still score: S-BG-0238, S-BG-0239, BH-ISUS-001, S-BG-7900,
  S-BG-7903).
* Telemetry period rows: **916 rows on 21 distinct period_ends**
  (S-BG-0238). `family_fade.member_trends` compared 5 cycle rows with 5
  cycle rows. It produced **15 live `running_score_fell` flags** in
  `data/forward/telemetry.jsonl`, all on S-BG-7900/7903, through a path
  that can reach `promotion_judge`'s RETIRE (`decay_route` →
  `retire_dead_edge`). None has fired: both strategies are still
  `HOLDING_AT_T1`.
* The emitter's book-mean drawdown read the last 200 KB (~1.5 data days)
  aligned by ROW INDEX: *"current −3.84% · worst −3.84%"*. Over all 26 bar
  dates the book mean is at its PEAK on 2026-10-06 (1.0807), worst −4.18%.
* Staleness rule replayed over every past T1 run (run date − last bar):
  the rule fires on **15 of 257 equity run-days**, all of them one real
  9-day vendor gap on AMD/ISUS. It fires on **0 of 112 fx run-days**.
* `paper_daily_returns`, old against new on the live store: identical
  dates, and returns within **2.2e-16** (one ulp of the old mean of
  copies).

## Leg 3 — simulation

`scripts/mc_forward_exposure.py`, seed 20261007, GREEN. Four plants are
each RED on their own leg, and two runs are byte-identical.

* **A (score).** The cadence spread is **0.0** under L12 against a median
  of **0.83** pre-L12. Under 20 bars, L12 scored **0 of 400** worlds and
  pre-L12 scored **400 of 400**. 95% interval coverage at 120 bars is
  **0.9375** under L12 against **0.49** pre-L12. q error is at most
  **0.97%**.
* **B (exposure).** **2,000 worlds, 0 misclassified.** Pre-L12, every
  non-ACTIVE class is one class on the record.
* **C (fade).** Under 10 periods, L12 gave **0 of 159** verdicts and
  pre-L12 gave **159 of 159**. On a faulted latest period, L12 read
  **0 of 233** fades and pre-L12 read **233 of 233**.
* **D (lifecycle).** Over the exhaustive length-6 schedules (132,860),
  STUCK fell from **33,626 to 0**, and every changed schedule came FROM
  STUCK. The exhaustive moves are **33,553 STUCK→CLEAN** and
  **73 STUCK→DOUBLE_SEND**. All 73 hold venue quantity ≤ one order, so
  this is a classifier conflation, logged as CL-116 and not a duplicated
  exposure. In the recorded sampled configuration
  (`artifacts/mc_order_races_l12.json`, 8,000 worlds, seed 20260930), the
  moves are 2,191 →CLEAN, 90 →DOUBLE_SEND and **5 →REFUSED**, and exactly
  one sampled schedule shows two live orders. Its mechanism is F3 (the
  reconcile gate clearing on an unclean report), now reachable after a
  cancel. It is handed to F23.

## Break test — what the build had to survive, and what broke

1. **The remedy the row implies would have been wrong.** The row says
   "the 20-point floor is satisfied by repeats". Counting distinct
   `last_date`s alone would still lose the bars inside a multi-bar step,
   since a resumption is one snapshot. The engine now records
   `bar_equity`. Rows written earlier carry only their last bar, and that
   is stated as a limit.
2. **Multi-leg weighting.** Averaging rows per date (as
   `paper_daily_returns` did) weights a leg by its cycle count. Each leg is
   now reduced first. This is latent today, because every registered
   strategy has one leg.
3. **Two consistent polls, not one.** The first draft reset on one
   terminal observation. The research and the venue's own PENDING_LOOKUP
   window (2026-09-03) say one lagged read can lie, so a second identical
   observation is required. A lagged poll in between does not reset the
   confirmation, because it is not terminal and never reaches the
   transition.
4. **The gate's own checks were attacked.** Each plant is a reader that a
   lazy fix would leave in place. A3's bounds are two-sided, so a gate
   that reported "coverage 1.0" by inflating the se would fail too.
5. **A FALSE INVARIANT IN MY OWN CODE, caught by measurement.** My module
   claimed *"every snapshot of one bar carries the same equity"*. The first
   old-against-new comparison showed 6 of 15 strategies "differing". That
   was measured, not argued away: 0 of 228 (strategy, date) keys carry
   more than one equity, and the differences are float rounding at most
   2.2e-16.

## Reconciliation — code, vault, research

* **The code** ran a per-cycle series through every forward reader except
  `g3_resolution`, whose own dry run had found and fixed the same defect
  for its tick (*"T1 appends one per hourly cycle"*). That fix was never
  propagated. It is a stale local fix, not a disagreement about the rule.
* **The vault** (CL-63) scopes the exposure to "T2/live, the paper engine
  has its own state". **The measurement disagrees.** The paper engine has
  its own STUCK (a dropped pending order, `pending_expired`), STALE (a
  vendor gap) and BLOCKED (`blocked_snapshot_t1.json`, overwritten every
  run) classes, and all three reached consumers as "no trades". Resolved
  in favour of the measurement: the vocabulary covers both paths.
* **The research** says to value only bars common to every leg. The code
  marks the book whenever ANY leg has a bar and carries the others
  forward. **Kept, and why:** a held equity leg's weekend value IS
  unchanged (the market is closed), so this is a mark, not an imputation.
  It matters only for multi-leg strategies, of which none is registered.

## Rulings — self-resolved under the 2026-10-01 delegation (addendum 477), each provisional until Hussain confirms

* **R-F16-1. The published score changes scale.** Per-bar annualisation
  is ~6.8x the old per-row figure at today's cadence, and 7 of 12 scores
  now refuse. *Resolved:* publish the bar-based score with n, se and
  ρ1. The old value was not a measurement of anything (Hurlbert; Lo), so
  keeping it would publish noise wearing a number, which the function's
  own docstring forbids. No threshold moved: the 20-point floor is the
  existing a-priori figure, now counted in the unit its own words named.
* **R-F16-2. A live entry ended unfilled returns to FLAT** after two
  consistent observations. It goes to ERROR on any fill, and HALTS
  (ERROR, needing a person to re-enable) after 3 in a row. 3 is chosen a
  priori: FIA says "repeated" and gives no number. *This changes live
  behaviour on the order path* (dead → resumes trading). It is classified
  inside the interval, not in a HALT class: no external send, no capital
  decision, and the fail-closed halt is preserved for repetition. Raised
  for confirm.
* **R-F16-3. Staleness limits:** 3 calendar days for crypto, 5 otherwise,
  chosen a priori. Measured on replay, they fire only on the one real
  vendor gap.
* **Not taken: precision-scaling the 0.5 paper weight** (PSR, or the
  t²/(1+t²) shrink). T-R8 ruled the 0.5. Changing it would re-open a
  ruling, which is Hussain's.

## Stated limits

* History before 2026-10-07 has no `bar_equity`. A step that covered
  several bars is one observation there.
* No independent fill record corroborates a zero `vol_exec` before FLAT
  (FIA §4.1's drop copy). The two-poll rule is the in-scope substitute.
  The venue-side record is account/position sync (CL-71, F23).
* The book-mean drawdown is an equal-weight mean of strategies that enter
  at 1.0 on different dates. An entry moves it. This is pre-existing,
  stated, and not fixed.
* A 20-bar score's se is ~3.5 annualised. The floor is a display minimum,
  not evidence. MinTRL governs anything that gates.

**Agreement:** the three legs agree on the mechanism and on both builds.
The sources say the bar is the unit, the se must travel with the score,
and an unexposed period is missing rather than zero. The measurement
shows that the live store violated all three, and by how much. The
simulation shows the L12 readers hold every invariant where the pre-L12
readers fail all of them. They disagree in two places, both resolved
above:
* the vault's scope for CL-63, which the measurement overturns;
* the research's common-bars rule for multi-leg strategies, which is
  kept as a stated choice because the held leg's value is real.
