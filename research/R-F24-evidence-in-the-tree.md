# R-F24 — EVIDENCE NOT IN THE TREE (CL-60, CL-99)

*Cluster `F24-EVIDENCE-NOT-IN-THE-TREE`, tier 3. Written 2026-10-08. The
record is the `MILESTONE_LEDGER.md` addendum this note's fold writes; this
note is the reasoning, the graded sources and the break tests.*

The cluster's mechanism, as `tools/fold_clusters.py` states it: *"evidence
that is not in the repository — the measurements four rows cite exist only in
a session scratchpad, with no script or artifact in the tree; and three
modules (hypothesis registry, family mechanism, series provenance) are
reachable and unreached"*. Two forms of one defect: **the estate cannot
produce the evidence it cites** — because the computation is gone (CL-60), or
because the module that would produce it is dead (CL-99).

---

## 1. STATION 1 — what the rows got wrong, each with its file and its quote

### 1a. CL-60 says FOUR measurements. Three are live; the fourth is already done.

The row names *"scripts `collin.py`, `break_partial_pooling.py`,
`break_pit_replay.py`, `break_five_arms.py` under the 2026-09-26..29 session
scratchpad"*. Searched 2026-10-08 — `git ls-files`, `git ls-files --others
--exclude-standard`, and a grep for each statistic's name across
`adaptive_apex/`, `scripts/`, `tools/` and `tests/`:

| script the row names | successor in the tree | state |
|---|---|---|
| `break_pit_replay.py` | `scripts/mc_pit_replay.py` + `scripts/measure_pit_replay.py`, artifacts `artifacts/mc_pit_replay.json`, `artifacts/measure_pit_replay.json` | **ALREADY REPRODUCED.** CL-57 is folded as `CR-PIT-REPLAY` |
| `collin.py` | none under any name | live — this act |
| `break_partial_pooling.py` | none | live — this act |
| `break_five_arms.py` | none | live — this act |

The pit-replay gate carries the fourteen-cell measurement in its own I2
docstring (*"measured on the fourteen real pass cells the same day, paper
reads HIGHER on ten of fourteen"*), which is the figure CL-60 attributes to a
scratchpad. **The live count is three, not four.**

### 1b. The row does not say the figure became LOAD-BEARING. It did.

`scripts/mc_breadth_rulings.py`, its own docstring: *"THE BOOK (a priori,
matching CL-18): 16 strategies in 6 shape clusters (4/3/3/2/2/2) ... the
participation ratio of its TRUE correlation matrix is printed (must land near
4.4 or the model is wrong)."* A shipped gate validates its synthetic market
against a number nobody could recompute. CL-18's own dated disposition
(addendum 533, R5) goes further: *"the effective rank is measured yearly with
its sd, may never fall"* — a yearly ratchet on a quantity with no
implementation.

That is the escalation CL-60's remedy answers and its own text understates.

### 1c. CL-18 names FIVE instruments; CL-45 says FOUR, and does not say which.

CL-18 lists *"AMD 4.48, BTC 4.04, EURUSD 4.74, SPY 4.40, XAUUSD 4.45"*.
CL-45 says *"4 instruments x 16 families ... about 63 cells per arm"*.
Which four is nowhere on the record. `scripts/mc_fit_arms.py --real`
therefore runs all five and prints every four-of-five subset's ordering, so a
reader can see whether the reading depends on a choice the record does not
state. R4 clause (b): the record's silence is not an explanation, and the
missing instrument set is reported as surviving rather than guessed.

### 1d. CL-99's absence claim HOLDS, and its words would mislead a checker.

All three modules are in `data/health/reach.json`'s `unreached` list on the
**2026-10-07** census (258 of 532 modules unreached), so *"reached by
nothing"* is true **in the census's sense, and that sense is narrow**:
`adaptive_apex/health/reach.py` `entries()` defines "what runs" as the import
closure of `scripts/daemon_manager.py`'s `LOOPS` plus
`scripts/run_health_checker.py`. It does not mean the module has no importer.
`adaptive_apex/series/provenance.py` has five first-party non-test importers —
`replay/breadth_replay_adapter.py:28`, `replay/csv_replay_adapter.py:6`,
`research/bar_io.py:64`, `research/real_calibration_builder.py:12`,
`research/run_calibration.py:48` — **every one of which is itself unreached.**
A session checking the claim by grepping imports would find five callers and
report the row false. Stating the scope is the whole of the confirmation.

### 1e. And the sharper finding under 1d: the provenance is WRITTEN and never READ.

`adaptive_apex/data_vendors/market_data.py:149` is REACHED and writes
`<series>.provenance.json` for every cached series. The verifier is what is
dead. `adaptive_apex/research/held_book.py:61` `load_adjusted_series` — the
creation loop's own series loader (`scripts/loop_background.py:70`) — opens
the CSV with `csv.DictReader` and never opens the sidecar beside it. So
protocol item P3.3 (*"every derived series carries its provenance ... on the
record a reader can open"*) is half-built in the direction that looks safe:
the record exists and nothing checks it, which `provenance.py`'s own docstring
already names — *"a declaration with no check is indistinguishable from a
comment"*.

---

## 2. GRADED SOURCES — three legs, both sides of each

| grade | source | what it says, quoted where quoted | bears on |
|---|---|---|---|
| A | Plerou, Gopikrishnan, Rosenow, Amaral, Guhr & Stanley, *Phys. Rev. E* 65 026114 (2002); carried into portfolio theory by *Financial Innovation* (Springer, 2026), "Bridging inverse participation ratio and portfolio theory" | the participation ratio as the effective number of contributing components of a correlation structure; **the eigenVECTOR IPR and the eigenVALUE-spectrum PR are different objects sharing one name** (CITED AND NOT QUOTED for the 2002 paper — read via the 2026 survey, which was read) | which statistic CL-18 means |
| A− | Meucci, "Managing Diversification", *Risk* 22(5) 2009 | the effective number of bets as the exponential entropy of principal-portfolio variance shares. Graded A− here, not A: *Risk* is a trade journal with editorial review, not a blind-refereed finance journal. The estate's `scripts/mc_breadth_rulings.py` grades the same source A; nothing in this note turns on the difference, and it is recorded so the two gradings do not read as a contradiction | the second breadth statistic |
| A | Genre, Kenny, Meyer & Timmermann, *Int. J. Forecasting* 29(1) 2013 / ECB WP 1277, **quoted from source** | FOR equal weighting: *"the equal-weighted combination sets a high benchmark that performs well relative to other forecasts"*, and the mechanism — *"Smith and Wallis (2009), highlight estimation error as a plausible explanation for the 'forecast combination puzzle' by which more simple combination schemes - such as the equally weighted combination - often perform best in practice"* | the ensemble arm |
| A | the same paper, **quoted from source** | AGAINST equal weighting: *"the equally weighted combination is optimal in population only under strongly restrictive assumptions"* | the ensemble arm |
| A | Pesaran & Smith, "Estimating long-run relationships from dynamic heterogeneous panels", *J. Econometrics* 68 (1995) — **CITED AND NOT QUOTED**: the primary PDF is paywalled and the Cambridge working paper returned HTTP 403. The result is taken from two independent secondary statements that agree, and it shapes nothing on its own | AGAINST pooling: pooled estimators are inconsistent under coefficient heterogeneity in dynamic panels, and the inconsistency does not vanish as N and T grow | the pooled arm |
| B | Carver, *Systematic Trading* (practitioner, and he is selling something — the book, and he ran a managed-futures book) | FOR pooling: *"pool data across multiple instruments rather than fitting each instrument separately, as this provides more statistical power"*, with per-market fitting only on a statistically significant difference | the pooled arm |
| A | Lo, "The Statistics of Sharpe Ratios", *Financial Analysts Journal* 58(4) 2002 | the sampling variance of a Sharpe ratio. Used ONLY as the noise scale inside the James-Stein weight; its iid form is wrong for these streams and is never reported as an interval | the shrunk arm |
| A | Szollosi et al. 2020, via `research/holdout_reservation.py`'s own docstring | pre-registration proves order, not purity | what a recorded look can and cannot prove |

**Agreement:** the three legs agree that a single fitted point is the worst of
the available objects and disagree about what should replace it, and the
disagreement is the finding rather than a tie to be broken by ranking the
sources. The literature leg says equal weighting wins *because of estimation
error* and is explicitly not optimal in population; the panel-econometrics
leg says pooling is inconsistent exactly when the markets genuinely differ;
our own measurement (CL-45, grade D) put the book's fixed point last of four
and pooled ahead of the ensemble by 0.04 at n=63 — a gap the row itself calls
*"inside sampling noise"*. **Reconciled:** at this sample size the estimation-
error term dominates the heterogeneity term, so both the ensemble and pooling
beat a fixed point and the measurement cannot separate them; the arms' ordering
is a function of n, and this table is one point on that curve. What would
overturn it is stated now: more data per cell, because estimation error falls
with n and heterogeneity does not. The DECISION is a ruling on CL-45 and
CL-51 and this act does not take it.

---

## 3. CL-18 REPRODUCED — the method recovered, not guessed

`adaptive_apex/research/family_collinearity.py`, gated by
`scripts/mc_family_collinearity.py`, artifact
`artifacts/mc_family_collinearity.json`. Measured 2026-10-08 on
`data/cache/`: the 16 rules in `scripts/loop_background.py` `EFFECTS` at
`run_specifications.GRIDS[rule][1]`, gross of cost, Pearson correlation of
the net-return streams over their common prefix, PR = (sum lambda)^2 / sum
lambda^2.

| label | bars | PR measured | CL-18 cited | drift | ENB | top eigenvalue | equicorrelated rho |
|---|---|---|---|---|---|---|---|
| AMD | 8,982 | **4.48** | 4.48 | −0.00 | 7.46 | 42.1% | 0.414 |
| BTC | 5,644 | **4.03** | 4.04 | −0.01 | 6.59 | 44.4% | 0.445 |
| EURUSD | 9,436 | **4.94** | 4.74 | **+0.20** | 8.04 | 39.8% | 0.386 |
| SPY | 8,228 | **4.39** | 4.40 | −0.01 | 7.23 | 42.8% | 0.420 |
| XAUUSD | 9,740 | **4.45** | 4.45 | +0.00 | 7.35 | 42.3% | 0.416 |

Four of five to 0.01, the top eigenvalue share 39.8–44.4% against the row's
*"about 42% in every case"*, and both pairs the row names reproduce exactly:
`ma_cross`/`ma_crossover` **+0.884** on AMD (cited +0.884) and
`hull_ma`/`macd` **+0.848** on AMD (cited +0.848). That agreement is the
evidence that this is the row's measurement and not a lookalike. **EURUSD has
drifted +0.20** as the cache grew, which is CL-60's remedy working as
intended — *"so the figures ... can go stale VISIBLY"*.

### What the figure never had, and now has

* **A noise ceiling.** The counter-hypothesis is that 4.4 is a sampling
  artefact: a sample correlation matrix at finite T has an upward-biased top
  eigenvalue, so PR is biased DOWN. Measured by simulation at the same (N, T):
  pure independent streams read PR **15.93 ± 0.01** at T=3,300 and **15.97 ±
  0.004** at T=9,436. All five instruments sit **2,355 to 4,140 standard
  deviations below** the ceiling. The counter-hypothesis is dead, measured
  rather than dismissed.
* **Both statistics, and the refusal to conflate them.** PR reads 4.03–4.94;
  Meucci's ENB on the equal-weight book reads **6.59–8.04** on the same
  spectra. They differ by about three bets because they answer different
  questions — PR is a property of the correlation matrix (how many
  independent directions the family set spans), ENB a property of a BOOK in
  it. CL-18 quotes PR; `mc_breadth_rulings.py`'s admission bar is built on
  ENB. A reader who treats them as one quantity compares 4.4 against a bar
  set on 7.
* **The equicorrelated restatement**, which produced the contradiction in §5.

---

## 4. CL-45 AND CL-51 REPRODUCED — the five arms

`adaptive_apex/research/fit_arms.py`, gated by `scripts/mc_fit_arms.py`,
artifact `artifacts/mc_fit_arms.json`. The five arms are `static` (the
loop's fixed candidate), `fitted` (argmax of development Sharpe per
instrument — Davey), `pooled` (argmax of the mean development Sharpe across
instruments, one parameter per family — Carver), `shrunk` (James-Stein
partial pooling between them) and `ensemble` (the equal-weight average of
every grid member, no selection — the spec's own station).

Three things the rows' remedy did not require:

* **The ensemble arm calls the SHIPPED station.**
  `adaptive_apex/research/spec_ensemble.py` `ensemble()` is the estate's one
  implementation of R-CL-06's *"consumed as ensemble, never a pick"* and
  CL-51 measured it at *"zero callers anywhere in `adaptive_apex/` or
  `scripts/`"*. It now has one, so the arm's number is the station's own
  arithmetic rather than a second average that could drift from it. **This is
  not CL-51's wiring**: the live loop still judges a single point at
  `scripts/loop_background.py:1526` and the ~0.95 merge line is still a
  ruling.
* **The boundary is the loops' own.** `holdout.boundary_for_dated` is the
  single owner CL-95 consolidated eighteen copies into; computing one here
  would have made this the nineteenth.
* **The look is RECORDED.** Re-running a measurement on a reserved holdout is
  itself a look at that holdout — the defect CL-59 names. `--real` writes a
  reservation through `holdout.reserve_dated` per instrument, and J4 proves
  that a SECOND reservation at a moved boundary is refused
  (`ReservationRefused`), because resizing a split after seeing the result is
  the mechanism §46.9's split exists to prevent.

### The bar CL-45 scores on is meaningless without the window — and that is measured

CL-45 reports *"P(>0.5)"*. For an edge-free stream the holdout annualised
Sharpe is noise with standard deviation sqrt(252 / n_holdout), so the
unselected pass rate is **19.4% at a 750-bar holdout, 6.8% at 2,250 bars and
38% at 100 bars**. A gate asserting "the null rate is near zero" would have
been a statement about the window. J1 therefore compares each arm against the
analytic unselected rate at its own window, with a binomial allowance.

### THE MEASURED TABLE, and it does not read the way the rows do

Measured 2026-10-08, 16 families per instrument, the reserved last 25%,
reported and never asserted.

**Gross (cost 0), all five instruments, 80 cells per arm:**

| arm | mean | cited | median | cited | P(>0.5) | cited |
|---|---|---|---|---|---|---|
| static | +0.341 | +0.150 | +0.361 | +0.251 | 38.8% | 30.6% |
| fitted | +0.369 | +0.187 | +0.413 | +0.196 | 46.2% | 36.5% |
| shrunk | +0.383 | +0.194 | +0.439 | +0.226 | 47.5% | 36.5% |
| pooled | +0.390 | +0.214 | +0.451 | +0.289 | 45.0% | 39.7% |
| **ensemble** | **+0.423** | +0.177 | **+0.475** | +0.344 | 47.5% | 33.3% |

The row's ORDERING reproduces and strengthens: the fixed default is last on
every measure, and the ensemble is first on mean and median rather than tied.
Levels are roughly double the cited ones because the cache has grown about
twelve days and the holdout window moved with it. **The ensemble leads in all
five four-of-five subsets**, so the gross reading does not depend on which
four instruments CL-45 used.

### AND THE RULING CANNOT BE MADE ON NET-OF-COST EVIDENCE. THAT IS THE FINDING.

The first version of this gate ran a second level at
`config/system.yaml`'s undated 160 bps round trip on all five instruments.
That was wrong, and the registry says why. Resolved 2026-10-08 through
`execution/cost_registry.build_default_registry`:

| label | instrument / venue | registered round trip |
|---|---|---|
| AMD | AMD.US / ibkr | **1.7255 bps** |
| BTC | BTC-USD / kraken | **160.0000 bps** |
| SPY | SPY.US / ibkr | **`CostScheduleAbsent`** |
| EURUSD | EURUSD.FOREX / ibkr | **`CostScheduleAbsent`** |
| XAUUSD | XAUUSD.FOREX / ibkr | **`CostScheduleAbsent`** |

So the correct costs differ by a factor of **93** across the two instruments
that have schedules, and **three of the five have none**. A uniform 160 bps
charges AMD about 93x its registered round trip, and any arm ordering under it
is an artefact of the uniform assumption. The gate now runs each instrument at
its OWN registered charge and EXCLUDES the unregistered ones by name — §29's
no-default, no-nearest-match, no-silent-zero rule applied to a measurement
rather than to a trade — and keeps the uniform figure only as a labelled worst
case.

**At registered costs, on the two covered instruments (32 cells per arm):**

| arm | mean | median | P(>0.5) | P(>0) |
|---|---|---|---|---|
| static | +0.138 | +0.277 | 31.2% | 75.0% |
| **fitted** | **+0.197** | **+0.403** | 37.5% | 78.1% |
| shrunk | +0.193 | +0.394 | 40.6% | 78.1% |
| pooled | +0.193 | +0.394 | 40.6% | 78.1% |
| ensemble | +0.157 | +0.398 | 34.4% | **81.2%** |

The ensemble falls from first to fourth ON MEAN, is second on MEDIAN, and is
first on P(>0) — it loses least often. And the subsets separate completely:
**AMD alone (1.73 bps) puts the ensemble FIRST; BTC alone (160 bps) puts it
LAST.** The ensemble's rank is a function of the cost level, and the two
instruments the registry covers sit at opposite ends of a 93x range.

**Two things this table cannot do, and both are structural rather than
sampling noise:**

* **It cannot separate `shrunk` from `pooled` at all.** They read identically
  (+0.193) because James-Stein shrinkage is undefined below three groups and
  `james_stein_weight` returns 0.0 there by design — fully pooled. With only
  two registered instruments the shrunk arm IS the pooled arm by
  construction. (The weight reading 0.00 on 16 of 16 families at this level is
  therefore NOT a reproduction of CL-45's *"collapsed to 0.00"*; at gross,
  over five instruments, it collapses on 2 of 16. Saying otherwise would have
  been a cost-convention claim about a group-count effect.)
* **It cannot rank the arms at the costs the estate will actually pay**,
  because the three absent schedules are three of the five instruments.

**So the reconciled answer to CL-45's and CL-51's ruling is a prerequisite,
not a verdict:** register schedules for SPY.US, EURUSD.FOREX and XAUUSD.FOREX,
or rule on gross evidence and record that the choice was made gross. The
figures are now re-runnable either way, which is what CL-60 asked for.

### Why the uniform worst case inverts the ensemble, and it is NOT a verdict on it

At a uniform 160 bps every arm's expected net is negative (static −0.604,
pooled −0.333, ensemble −0.838). The ensemble reads worst, and the mechanism
is arithmetic rather than a property of the policy. Verified exactly on AMD's
`ma_crossover` grid:

| cost | ensemble ann. mean | mean of member means | ensemble ann. vol | mean member vol | ensemble Sharpe | mean member Sharpe |
|---|---|---|---|---|---|---|
| 0.000 | +0.1819 | **+0.1819** | 0.3773 | 0.4306 | +0.482 | +0.424 |
| 0.016 | +0.1297 | **+0.1297** | 0.3778 | 0.4320 | +0.343 | +0.301 |

The ensemble's mean EQUALS the mean of its members' means, to the digit, and
its volatility is lower. So diversification raises the Sharpe when the mean is
positive and **lowers it when the mean is negative** — dividing a reliable
loss by a smaller denominator. A Sharpe ranking at a cost level where every
arm loses is therefore not a statement about fitting policy, and the table is
labelled as the worst case for exactly that reason.

### The two arms that select nothing are the two the leak plants cannot move

Measured on 40 edge-free worlds (960 cells per arm):

| arm | null pass rate, honest | with `--plant-select-on-holdout` | with `--plant-shared-dev-and-holdout` |
|---|---|---|---|
| static | 0.181 | 0.181 | 0.059 |
| fitted | 0.229 | **0.328** | **0.206** |
| shrunk | 0.125 | **0.237** | **0.131** |
| pooled | 0.125 | **0.228** | **0.119** |
| ensemble | 0.198 | 0.212 | 0.037 |

(The analytic unselected rate is 0.194 at 750 bars and 0.042 at the 3,000-bar
window the second plant produces.) `static` and `ensemble` do not move,
because neither spends a selection trial — which is the forecast-combination
literature's own mechanism, observed here on planted worlds where the truth
is known rather than argued from the sources.

---

## 5. THE MEASURED CONTRADICTION — rho 0.3 does not reproduce four bets of sixteen

R4 clause (a): a contradiction between two owners IS the finding, not a
question about which owner is right. Both owners, quoted:

* CL-18's dated note of 2026-10-03 (addendum 530): *"4–9% at every N at ρ
  0.3, the correlation that reproduces this row's four effective bets of
  sixteen"*.
* `scripts/mc_live_edge_monitor.py:17`: *"(0.0 and 0.3; CL-18 measured the
  book at effective breadth ~4 of 16, which rho 0.3 at N 16 reproduces)"*.

Measured 2026-10-08 by `family_collinearity.equicorrelation_for`, and by
closed-form arithmetic on the equicorrelated spectrum
[1+(N−1)ρ, (1−ρ) × (N−1)]:

* a one-factor equicorrelated book at N=16, ρ=0.30 has **PR 6.81** and **ENB
  11.26** — not ~4.
* the rho that reproduces the measured PRs is **0.386 to 0.445**, and 0.414
  for AMD's 4.48.

So the claim is false under both breadth statistics, by a wide margin.
**Direction of the error, stated:** the simulated book is MORE diversified
than the real one, so the monitor's measured flag rates are an optimistic
bound on its power — at ρ≈0.42 the pooled live monitor has less power still,
and the row's conclusion (*"No pooled live monitor has power until this row
and CL-35 move"*) is unchanged or strengthened. The figure feeding it is
wrong; the verdict it supports is not.

**Logged, not fixed.** Re-running that gate at ρ≈0.42 is a different
mechanism from this cluster's (live-monitor power, not evidence-in-the-tree)
and it would change a figure inside a dated ledger note, which is its own act.
It goes through the intake door, `tools/log_fault.py`.

---

## 6. BREAK TESTS — three came back FALSE, and what replaced them

Written as invariants, then attacked on known-good worlds before being
trusted. This is the programme's standing discipline and the count it keeps.

1. **The zero-padding plant was too weak to be an invariant.** The first
   design asserted a MAGNITUDE: that padding ragged streams instead of
   truncating them to the overlap moves PR enough to fail. Measured dilution
   on the gate's own worlds, as the short streams' coverage falls:

   | coverage of the window | honest PR | padded PR | delta |
   |---|---|---|---|
   | 87.5% | 1.004 | 1.054 | +0.050 |
   | 60% | 1.004 | 1.190 | +0.186 |
   | 25% | 1.004 | 1.401 | +0.397 |
   | 5% | 1.004 | 1.560 | +0.557 |

   It saturates near +0.56 because only four of sixteen streams are short, so
   a magnitude bar would have gone RED only at extreme raggedness — a plant
   with an undeclared domain, which is the L09 `persistence_guard` lesson.
   **Replaced by the structural invariant:** the reported bar count must equal
   the shortest stream's length. The plant then goes RED deterministically on
   every ragged world, and the dilution table above is REPORTED as the reason
   it matters rather than asserted as the test.

2. **The raggedness itself was modelled at the wrong end.** The first version
   truncated stream HEADS, which breaks alignment in the honest path too,
   because `correlation_matrix` takes a common PREFIX. The estate's
   `run_specifications.single_returns` emits every family from one global
   `WARMUP`, so heads are aligned by construction and the real ragged case is
   a stream that ENDS early. Fixed before it could pass for the wrong reason.

3. **The homoscedastic worlds could not tell correlation from covariance.**
   With every planted stream at the same scale, the covariance plant was
   invisible. The estate's real families differ in scale by an order of
   magnitude (`TURNOVER` in `loop_background.py`: `seasonality` 0.0483 a bar
   against `ma_crossover` 0.0054), so the worlds were given scales spanning
   two orders of magnitude. The plant now reads **3.38 of 16** on the
   independent world against the honest 15.94, and the exact invariant —
   rescaling one stream moves PR by less than 1e-9, measured at 1.78e-15 —
   catches it by the defining property rather than by a tolerance.

4. **One invariant was written and found to be about the window, not the
   arms** (§4): a fixed null-rate bar would have failed at short holdouts for
   no defect. Replaced by the analytic unselected rate at the measured window.

5. **J4 failed on its first run and the refusal was correct.** The
   reservation check used synthetic `d00000`-style keys and
   `holdout.reserve_dated` refused them — *"a reservation keyed on an unknown
   end could later be read as a different series'"*. The gate was wrong, not
   the module; fixed to ISO dates, and the refusal is now part of what the
   gate proves.

Cross-checks that held: the pure-Python Jacobi spectrum against
`numpy.linalg.eigvalsh` to **1.07e-14** over 20 random symmetric matrices (one
implementation in the decision path, pinned against a second rather than
running both); the clustered world's sample PR against the closed form
(4.175 against 4.038); and the clean gate GREEN on **8 of 8 seeds**, identical
on a repeat at each.

---

## 7. CL-99 — what the wiring has to do, and why reach alone is not it

The protocol items at stake, from `config/protocol_reference.yaml`:

| item | what PRESENT means, quoted | module | state |
|---|---|---|---|
| P1.1 | *"a candidate carries a stated mechanism, registered and dated BEFORE its first backtest, that the judge reads — not a story written after the number"* | `governance/hypothesis_registry.py`, `research/family_mechanism.py` | ABSENT on reach |
| P1.2 | *"the mechanism's registration date precedes the first trial of its family on the record"* | `governance/hypothesis_registry.py`, `research/trial_registry.py` | ABSENT on reach |
| P3.3 | *"every derived series carries its provenance — source, transformation, parameters, date — on the record a reader can open, not in a session"* | `series/provenance.py` | ABSENT on reach |
| P6.3 | *"each family's mechanism is stated in words a reader can falsify, and the judge's family-fade block reads it"* | `research/family_mechanism.py` | ABSENT on reach |

`adaptive_apex/health/protocol_lens.py` grades an item PRESENT on two legs,
reach and exercise. **Wiring for reach alone would be the narrowest thing
that turns the check green, and R3 forbids it.** What each item asks for is a
READ at the decision, and that is more than an import:

* **P3.3** — the gap is at `held_book.load_adjusted_series`, which opens the
  CSV and never the sidecar beside it (§1e). The wiring must consult
  `provenance.load_provenance` / `trusted_prefix` at the point the series
  enters a decision and RECORD the verdict. **A refusal is not engineering's
  to add**: refusing a series would stop the creation loop on data it runs on
  today, so the first wiring records and the refusal is a ruling.
  **A trap to break-test before wiring:** `verify_spacing` is built for
  uniform intervals and a daily equity series is not uniform (weekends,
  holidays), so routing a daily series through the spacing check would raise
  on correct data. Measure what it refuses on REAL cached series before any
  of it runs in a loop — the L09 lesson stated as a precondition rather than
  learned again.
* **P1.1 / P1.2** — `hypothesis_registry.py` says of itself *"THIS REGISTRY
  RECORDS. IT DOES NOT REFUSE."* That is the honest first wiring and it is
  also the whole of what P1.1 asks: §18's four mandatory fields, and the
  reason each is or is not populated, made impossible to omit silently.
* **P6.3** — `family_mechanism.mechanism_of` is a ruled table; the judge must
  read it and carry it on the verdict, so a candidate's stated mechanism
  travels with its score.

**Not built in this act, and named as open** — see §9.

---

## 8. BEFORE ADOPTING — the checklist, answered

| risk | answer |
|---|---|
| reused holdout | **Real.** Re-running `mc_fit_arms --real` is another look at the same reserved window. Answered by recording the look (`holdout.reserve_dated`) and by refusing a moved boundary (J4). It is not answered by pretending the look is free, and `holdout_reservation.py`'s own limit stands: a reservation proves ORDER, not purity |
| hindsight labels | none: the arms rank on the development span only, and the plant that ranks on the whole series is RED (§4) |
| small N per cell | **Real and load-bearing.** CL-45's n=63 is why the arms cannot be separated; the reconciliation in §2 rests on it and says what would overturn it |
| uncounted trials | the arm comparison registers no trial in the pool. It is a measurement of five *policies*, not five candidates, and the pool counts candidates — but the holdout look is recorded, which is the part that was missing |
| cost differences | **measured, not waved**: `--real` runs the whole table at cost 0 and at `config/system.yaml`'s round-trip 160 bps. A single gross table could not have answered it |
| a settled ruling it re-opens | none. CL-45's and CL-51's rulings are OPEN by their own rows; this act supplies the evidence and takes neither |
| an existing module it duplicates | checked with `tools/capability_inventory.py` and by reading: `spec_ensemble` is CALLED, not copied; `holdout.boundary_for_dated` is called, not re-derived; `pbo.sharpe` is the per-bar owner and `annualised_sharpe` adds only the scaling; `tail_correlation.py` owns the tail question and this module says so rather than approximating it. `health/cited_values.py` and `health/grounded_live.py` were read and are different questions (a constant against its ruling; a runtime citation against a store) |

---

## 9. RULINGS

**Self-resolved** under Hussain's delegation of 2026-10-01 (addendum 477),
each stated so a reader can reverse it in one line:

* **R-F24-1 — the breadth statistic is PR, and ENB is reported beside it,
  never instead.** Basis: CL-18's own words name the eigenspectrum
  participation ratio; `mc_breadth_rulings.py` builds its bar on ENB; the two
  differ by about three bets on real spectra (§3). Reporting both and
  asserting nothing about their relation is the only reading that does not
  silently pick an owner.
* **R-F24-2 — the noise ceiling is MEASURED at the same (N, T), never assumed
  to be N.** Basis: at T=24 the ceiling is 9.70 ± 0.27 for N=16, so the
  assumption is worth 6.6 spurious bets (§6); at T=3,300 it is 15.93 and the
  distinction is invisible. A rule that is right only at long windows is not
  a rule.
* **R-F24-3 — the COLLINEAR verdict is calibrated by the draw count.** The
  ceiling's minimum over K draws is the empirical 1/(K+1) quantile, so the
  nominal false-COLLINEAR rate is 1/(K+1); K=24 gives 4.0%, under the
  estate's ruled 0.05 (the level `pit_replay` cites for the permutation
  test). Chosen a priori on that arithmetic, not tuned.
* **R-F24-4 — a measurement on a reserved holdout records its look.** Basis:
  CL-59's rule, and the fact that a reproduction gate is re-run by design.

**OPEN, and Hussain's:**

* **CL-45's and CL-51's own ruling** — which object is the pre-registered one
  (pooled, or the ensemble, or the status quo), and the ~0.95 merge line. The
  evidence is now re-runnable; the decision is not engineering's. §2 states
  the reconciled reading and what would overturn it.
* **Whether `provenance.py`'s check may REFUSE** a series at the creation
  loop's loader, or only record. The default implemented is RECORD (§7).

---

## 10. LIMITS, STATED

* **The reproduction is of the METHOD, not necessarily of the same inputs.**
  CL-45's four instruments are not on the record (§1c), so `--real`'s arm
  table is this act's instrument set, printed with every four-of-five subset.
* **PR is a linear summary.** Two rules uncorrelated day to day that both
  lose in the same drawdown are two bets here and one in the tail.
  `research/tail_correlation.py` is the estate's reader for that.
* **The streams are gross unless `--real` is run at cost.** Cost moves levels
  and barely moves correlations at these turnover rates — an assumption, so
  `measure` takes `cost` and records it rather than hard-coding zero.
* **Lo's standard error is iid** and these streams are autocorrelated. It is
  used only as the noise scale inside the James-Stein weight, where an
  approximate scale changes the amount of shrinkage and not its direction, and
  it is never reported as an interval.
* **CL-99 is diagnosed, not closed** (§7, §9). Its three wirings are named
  with their traps and remain open work.
* **THE ARM TABLE'S HOLDOUT IS `WINDOW-CONTAMINATED`, measured.** Recording
  the look (J4) wrote the first five rows `research/holdout_reservation.py`'s
  store has ever held — CL-59's complaint was that it *"holds ZERO rows"* —
  and scoring them through the shipped `pit_replay.admissibility` answers a
  question §4 did not ask. The earliest registered trial in
  `data/trials/kc4_pool.jsonl` is **2022-01-16**; the reservations are
  `reserved_on` **2026-10-08**; all five read **`WINDOW-CONTAMINATED`**. So
  by CL-59's own rule the §4 table is **pipeline-and-count evidence, not
  forward evidence** — and so was CL-45's original, unstated. Reproduce it in
  one line:

      earliest = min(str(t["date"])[:10] for t in pool)       # 2022-01-16
      pit_replay.admissibility(reservation, first_look_on=earliest).state

  **Nothing is withdrawn.** The arms are a PAIRED comparison on one window,
  which is what they were built to be, and a shared contamination cancels in
  a paired comparison in a way it does not in a level. What changes is that
  the footing is stated, and §4's prerequisite gains a third option: reserve
  a window on NEW instruments before any family touches them and decide
  pooled-versus-ensemble on that.
* **The honest limit on this note's own method:** every break test above was
  validated on the worlds that produced it, which cannot prove the next one.
  Its real test is the first defect these gates miss, and the measure is
  whether a future session can name which invariant was too weak.
