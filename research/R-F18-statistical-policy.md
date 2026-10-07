# R-F18 — statistical policy: the unit MinTRL is invariant in, and an outlier policy written before the model

*Cluster `F18-STATISTICAL-POLICY` (addendum 610), fault rows **CL-15** and
**CL-97**. Written 2026-10-07. Gate: `scripts/mc_f18_statistical_policy.py`.
Modules: `adaptive_apex/research/sufficiency_attribution.py`,
`adaptive_apex/research/outlier_policy.py`, `config/outlier_policy.yaml`, and
`minimum_detectable_sharpe` in `adaptive_apex/research/deflated_sharpe.py`.*

Method: the three sources are reconciled, not ranked. The code shows what
runs, the vault shows what was intended and ruled, and the research shows
what is known to work. Every finding below carries a grade:

- **A**: peer-reviewed and replicated.
- **B**: practitioner-measured but self-published by someone selling something.
- **C**: marketing or anecdote.
- **D**: our own measurement or simulation.
- **E**: worth pre-registering.

Decisions rest on A; B shapes; C carries nothing.

---

## 1. STATION 1 — both rows moved

### CL-15, *"MinTRL is the binding gate and it is a bar-length problem"*

The live door, read from the code:

- `scripts/loop_background.py` takes MinTRL on the **holdout's own** per-bar
  Sharpe, with threshold 0.
- It compares that against the holdout's own length.
- It writes `inf` when the holdout Sharpe is ≤ 0.

So the door is exactly **PSR ≥ 0.95 on the holdout**: a one-sided 5% test that
the holdout mean is positive.

All figures below are **measured** on `data/loop_state/bg_failures.jsonl`,
2026-10-07 (5,402 rows; 2,267 carry a persisted door record, from C8b):

| Reading | Rows | Share of recorded |
|---|---|---|
| NEVER: holdout Sharpe ≤ 0, so MinTRL is "never" | 893 | 39.4% |
| SHORT: finite requirement above the holdout | 1,206 | 53.2% |
| SUFFICIENT | 168 | 7.4% |

- **The row's figures moved.** The door FAILED 5,083 of 5,402 (94.1%) against
  the row's 94.5% of 4,435. It is the sole killer in 230 rows, against the
  row's 180.
- **What the row does not say.** About 39% of the "binding" door is not a
  length problem at all. No data of any frequency passes a holdout whose
  Sharpe is ≤ 0.
- **The row's remedy does not survive its own measurement.** The remedy is
  *"Only more bars do, which is CL-16."* Yet the median calendar multiple the
  door asks of a SHORT cell is:

  | Interval | Median calendar multiple |
  |---|---|
  | 1d | 4.49× |
  | 1h | 5.15× |
  | 4h | 7.73× |
  | 8h | 5.41× |
  | 15m | 3.26× |

  Intraday cells are no nearer the door, and 15m cells read NEVER most often
  (149 of 263).
- Of the 1,206 SHORT cells, **496 need more than 10× their holdout's calendar
  span**. Only 239 are within 2×.

### CL-97, *"No outlier or winsorization policy exists anywhere in the estate"*

- **The absence claim is false as written.** It was a glob over FILE NAMES.
- The content holds **three bad-data rules in three different units**, none
  of them written as policy:

  | Rule | Where | Unit | Callers |
  |---|---|---|---|
  | R50 | `data_vendors/quality_checks.py` | simple-return | **0 production callers** |
  | R6Z | `runtime/data_integrity.py` | z of the **price level** against the prior 200 prices | live ingest |
  | R8MAD | `scripts/measure_strategy_metrics.py` `_MAD_K` (R-A1) | log return against the whole-series MAD | excises rows from the published metrics |

- **The narrower claim holds:** no WRITTEN policy governs any of them, and no
  winsorization exists anywhere.
- None of the three runs on the path that judges a strategy.
- Scope of the search: `grep -rniE "winsor|outlier|clip|mad"` over
  `adaptive_apex/`, `scripts/` and `tools/`, 2026-10-07.

**Measured on the estate's cache (`data/cache`, adjusted daily: 134 series,
771,206 bars):**

- R8MAD flags **6,949** bars.
- **82.6% PERSIST**: the next bar does not revert them.
- **31.7% fall on market-wide days**: ≥15% of all series moved beyond 4 of
  their own MADs that day.
- At 15m it flags 1.07 million of 74.7 million bars.

These are the crash days AHM name as the egregious exclusion.

---

## 2. THE LITERATURE

The literature was read from source where possible. One counter-source
argues the other way on each question.

### CL-15: does sampling frequency reach MinTRL?

| Grade | Source | What it establishes |
|---|---|---|
| A | Merton (1980), *JFE* 8(4) — NBER w0444 appendix, p. A2 | *"the accuracy of the estimator as measured by Var[μ] depends only upon the total length of the observation period h and not upon the number of observations n. That is, nothing is gained in terms of accuracy of the expected return estimate by choosing finer observation intervals"*; p. A3: the VARIANCE estimate does improve with finer sampling |
| A | Bailey & López de Prado (2012), *J. Risk* 15(2), pp. 11–12 | *"MinTRL is expressed in terms of number of observations, not annual or calendar terms"*, then *"MinTRL is expressed in years"*; their worked example: daily vs weekly IID data needs 2.73 vs 2.83 years (+3.7%), monthly 3.24 years |
| A | Bailey, Borwein, López de Prado & Zhu (2014), *Notices AMS* 61(5), eq. 3 and Theorem 2 | annualised SR ~ N(SR, (1 + SR²/(2q))/y), y in YEARS; MinBTL is stated *"in years"* |
| A | Lo (2002), *FAJ* 58(4), pp. 40–41 | the √q rule *"is correct only under the assumption of IID returns"*; serial correlation can overstate an annual Sharpe *"by as much as 65 percent"* |
| A | Shiller & Perron (1985), *Economics Letters* 18 — abstract only | power *"depend[s] ... more on the span of the data in time than on the number of observations"* |
| A | Harvey & Liu (2015), *JPM* 42(1), note 22 | the t-statistic is the annual SR × √years; the bar count drops out once annualised |

The remaining two sources were cited and not quoted:

- Grinold (1989), *JPM*, the fundamental law, IR = IC·√breadth. No source copy
  was reachable, so it shapes the NAME of the breadth route and no number.
- Hentschel (2026, working paper), *Efficient Sharpe Ratio Tests*. **The
  counter-source:** it argues sampling frequency enters through the
  volatility term. It returned 404/403. Graded **E**.

**What the counter-view gets right.** More bars help in three cases:

1. Through the volatility term, at very coarse sampling: monthly or coarser,
   and only at a high Sharpe. At daily resolution that gain is already spent
   (BLdP's own +3.7%).
2. When the strategy itself makes more independent bets per year. That is a
   higher annual Sharpe, a property of the STRATEGY and not of the sampling;
   re-sampling a daily-signal rule at 15m adds no bets.
3. When real (non-microstructure) negative autocorrelation exists, under a
   HAC variance.

### CL-97: what to exclude, and whether evaluation P&L may be winsorized

| Grade | Source | What it establishes |
|---|---|---|
| A | Arnott, Harvey & Markowitz (2019), *J. Financial Data Science* 1(1), items 3(d), 3(e) and the checklist (SSRN 3275654) | *"Do not arbitrarily exclude outliers ... a solid economic case should be made for exclusion —before the model is estimated. In general, no influential observations should be deleted. Assuming the observation is based on valid data, the model should explain all data"*; *"the choice to winsorize, and at which level, should be decided before constructing the model"*; *"Was only one winsorization rule tried (as opposed to many)?"* |
| A | Barndorff-Nielsen, Hansen, Lunde & Shephard (2009), *Econometrics J.* 12(3), Q4 and footnote 8 | *"Delete entries for which the mid-quote deviated by more than 10 mean absolute deviations from a rolling centered median (excluding the observation under consideration) of 50 observations (25 observations before and 25 after)"*; footnote 8: *"replacing the word mid-quote with price"*; the window is *"ad hoc, but validated through extensive experimentation"* |
| A | Brownlees & Gallo (2006), *CSDA* 51 — Florence WP §3.1 | the neighbourhood rule `\|p_i − p̄_i(k)\| < 3 s_i(k) + γ`, with γ *"a granularity parameter ... a multiple of the minimum price variation"*; their choice: k = 60, γ = USD 0.02 on GE; *"The procedure is inevitably heuristic"* |
| A | Bailey & López de Prado (2012), *J. Risk* §2.4 | skewness and kurtosis do not move the SR point estimate, but *"greatly impacts its confidence bands"* |
| A | Goetzmann, Ingersoll, Spiegel & Welch (2007), *RFS* 20(5) — Yale WP | Sharpe rewards distributions whose rare large losses are absent from the evaluated sample (the option-selling construction) |
| A | Leone, Minutti-Meza & Wasley (2019), *TAR* — abstract only | **the counter-source:** winsorization and truncation *"depend on researcher-selected cutoffs ... can alter legitimate data points"*; *"robust regression outperforms the other methods"*, in CROSS-SECTIONAL regressions |
| A | Adams, Hayunga, Mansi, Reeb & Verardi (2019), *Financial Management* 48(2) — abstract only | routine outlier treatment can change published results; again for regressions, not a strategy's own P&L |

Kothari, Sabino & Zach (2005, *JAE*) was **cited and not quoted**: both
copies were blocked, so it shapes nothing.

**Where the counter-sources are right.** In cross-sectional fits and in
building a signal, extreme values can make or break the estimate. There,
capping (or, better, a robust estimator) is legitimate, and AHM concede that
*"Winsorization is a useful tool"*. **No source supports winsorizing the
realised P&L used to evaluate a strategy.**

---

## 3. SIMULATION — the gate, and what it REFUTED

`scripts/mc_f18_statistical_policy.py` covers six invariants, each with a
plant on the same path. Fixed seeds 20261007 and 20261008 both read
**GREEN: 6 of 6 invariants hold; 6 of 6 plants ran and read RED**. Two runs on
one seed are byte-identical. The figures below are seed 20261007, 600
replications per cell, on the estate's own `minimum_track_record_length`.

| Invariant | What it tests | Measured | Plant |
|---|---|---|---|
| **I1** | more bars at a fixed calendar span (7.6 equity years, the store's median), annual SR 0.5 | door passes **42% / 40% / 39%** at 1d / 1h / 15m (spread 0.03, tolerance 0.11) | NOT rescaling the per-bar Sharpe by √k, the model the row's remedy implies, gives 40% / 98% / 100% |
| **I2** | more calendar | 43% → 59% → 88% at 1×, 2×, 4× the span | without an edge it stays at 4–5% |
| **I3** | breadth | a SIMULATED 16-instrument book at ρ 0.3 (common factor) passes 41.5%; the module's effective-count formula predicts 40.0% (agrees within 0.11); 16 independent instruments pass 95.7% | the independent book read at the ρ 0.3 formula does not fit, and reads RED |
| **I4** | the data-error rule at the policy file's values, three planted GARCH-t worlds (equity daily, crypto hourly, illiquid with 35% stale bars) | glitch recall **97.8%**, real jumps and real one-bar overreactions flagged **0.4%**, **0.0** clean bars per 10,000 | the running R8MAD rule: recall 99.8%, real moves flagged **99.8%**, clean **343 per 10,000** |
| **I5** | granularity | a valid series quantised to four decimals: 0 exclusions | with γ = 0: 11 exclusions |
| **I6** | evaluation winsorizing, zero-edge short-volatility P&L (1,917 bars) | raw PSR false-pass 3.7% (symmetric twin 5.0%) | winsorized at 1%/99%: **39.7%** |

The exploratory runs before the gate (draft scripts, kept out of the tree)
add three results:

- **The I6 pre-registration (E).** Over 1,000 series:

  | Series | 1%/99% | 2.5%/97.5% |
  |---|---|---|
  | Short-vol, zero edge | PSR false-pass 4.6% → **44.1%**, +0.44 annual SR | **82.1%**, +0.92 annual SR |
  | Long-vol (positive skew) | penalised by the same amount | same |
  | Symmetric t4 | 5.1% → 5.4% | — |

  **The bias is directional: it rewards exactly the strategies whose risk is
  a crash.**
- **Serial dependence at 15m.** ρ = +0.1 lifts the iid door's false pass from
  5.1% to 6.3%; ρ = −0.1 lowers it to 3.2%. That is small, and it agrees with
  addendum 530's |ρ₁| ≤ 0.15 reading.
- **True edges read NEVER too.** At annual SR 0.5, 7.8% of holdouts have a
  Sharpe ≤ 0, so a NEVER is not proof of no edge. It is the sampling
  distribution at 7.6 years.

### What the break test refuted, in order

1. **My improvisation, refuted.** The "sharper" rule — deviation from the two
   adjacent bars over local return volatility, with neighbour agreement —
   lifted small-glitch recall (12–20× local vol) from ~40% to 85–96%. **It
   also excised 22–88% of REAL one-bar overreactions** (a valid move, half
   retraced). That breaks AHM 3(d), so it was **dropped**. A rule that beats
   the literature on the plants it was built for, and misses the scenario
   the literature covers, is not superior.
2. **The tighter window is not adopted.** BNHLS at half-window 10 catches
   ~70% of small glitches at near-equal false flags. It is not strictly
   better on every class (illiquid background 0.46 against 0.00 on one
   seed). Choosing it after seeing the result is exactly AHM 3(e)'s faulty
   process. **Five settings were tried and are counted**; the published 10/25
   is adopted, and 10/10 is pre-registered (E).
3. **My own first rule, refuted by our cache.** Without Brownlees & Gallo's
   γ, 27 of the first 30 daily exclusions were single price increments of
   MXNZAR, a valid series quantised to one significant digit. With γ at two
   increments, the adjusted daily cache yields **exactly 4 exclusions**:
   - **STX-USD 2023-07-27**, a 0.4748 print among ~0.0035, i.e. 100×;
   - a three-bar 2× plateau in **ARB-USD 2024-01-05..07** that reverts.

   Both were verified by hand. The γ the literature carried was the term I
   left out.
4. **The gate's own I3 plant was vacuous.** It re-used the invariant's
   margin, so it could never disagree with it. It was replaced by a
   simulated correlated book, which the formula must fit and an independent
   book must not.

### Stated limits

- The rule catches ~40% of small one-bar glitches.
- At 15m, 8 of 2.56 million real bars it excluded are ambiguous rather than
  errors: a Christmas-day FX plateau, a JPYNOK print at the rollover, and an
  SLV opening print decaying over four bars.
- The rule is a HISTORY rule. It needs right-hand neighbours, so live ingest
  quarantines and does not decide.

---

## 4. RECONCILIATION — why the three sources disagreed

- **CL-15.** The three sources agree on the door and disagree on the remedy.
  - The CODE implements BLdP's MinTRL exactly (grade A, addendum 104).
  - The VAULT's remedy cell reasons in the formula's own unit, *"bars"*. The
    paper's authors warn against exactly that on p. 11, which is how
    "intraday" came to read as "more evidence". This is a document that read
    a unit as a quantity, not unbuilt intent.
  - The LITERATURE (A) and the simulation (D) agree that the unit is
    calendar time.
- **CL-97.** The disagreement is a stale observation plus an unbuilt intent.
  - The fault row's absence claim was a filename glob.
  - The protocol reference's note repeats it.
  - The rules that exist were each built for a local purpose:
    - R50 was ingest hygiene;
    - R6Z is a live plausibility guard;
    - R8MAD was R-A1's publishing guard.

    None was ever compared with the others or with the literature. R8MAD's
    own docstring had already found (F47, 2026-10-01) that it *"does not
    remove the MOVE"*, and surfaced "whether the move should be removed" as
    an operator decision.

---

## 5. THE CHECKLIST BEFORE ADOPTING

- **Reused holdout.** Neither module reads a holdout. The attribution reads
  persisted door records after the judgement. No.
- **Hindsight labels.** The rule's values are the primary sources' own,
  fixed before the real-cache scan. The γ multiple was taken from B&G's
  stated value *after* the cache exposed its absence. That is recorded as a
  repair of an omission, not a tuning: no other value was tried. **Stated.**
- **Small N per cell.** The door attribution reports per-interval counts. The
  smallest cell (8h, 137 recorded) is reported with its count, never as a
  rate alone.
- **Uncounted trials.** The rule settings are counted (five). The
  improvisation is counted and refuted.
- **Cost differences.** Not applicable: neither module prices anything.
- **A settled ruling it re-opens.**
  - R-CL-15 (MinTRL is door 1) is **not re-opened**. The door, its 0.95 and
    its threshold are untouched.
  - R-A1 (R8MAD's k = 8) is **not re-opened**. It is registered at its value
    with the measured finding, and changing it is R-A1's route.
  - CL-106 (the 0.95's R-CL-16 citation UNBACKED) belongs to another cluster
    and is not touched.
- **An existing module it duplicates.**
  - `minimum_detectable_sharpe` is added beside MinTRL as its exact inverse,
    not as a second implementation of V.
  - The breadth bound is `shortlist.effective_count`'s primitive, stated and
    not imported. The attribution must stay import-free of the compliance
    package. That choice is **stated**.
  - The outlier rule is NEW. The three existing rules are registered, not
    re-implemented.

---

**Agreement:** the three legs agree on both rows.

- **CL-15.** The literature (A: Merton; BLdP 2012; BBLZ 2014) says MinTRL's
  requirement is calendar time. The store, measured, shows intraday cells no
  nearer the door and 39% of failures NEVER. The simulation shows frequency
  flat (I1), calendar rising (I2) and breadth capped by correlation (I3).
  CL-16 is therefore NOT the route to CL-15. The routes are more calendar,
  low-correlation breadth, or a higher true Sharpe.
- **CL-97.** AHM, BNHLS and B&G (A) say to exclude only invalid data, by a
  neighbour rule, and to fix winsorization before the model. The cache,
  measured, shows the running k·MAD rule excising real crash days and the
  neighbour rule excising only verified bad prints. The simulation shows
  winsorizing evaluation P&L lifting a zero-edge short-vol strategy's false
  pass tenfold.
- **The one disagreement is internal, and it is a finding.** The gate's
  docstring (`robustness_gate.assemble`) says a "never" MinTRL becomes
  CANNOT_EVALUATE. The loop writes `inf`, which reads FAILED. That is
  R4(a)'s contradiction between two owners, logged as CL-128 and not
  resolved here.
