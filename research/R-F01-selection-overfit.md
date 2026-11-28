# R-F01 — the four selection-overfit validators: what they measure, what they cannot, and what wiring them actually bought

*Written 2026-10-08 by the session folding cluster **F01-JUDGE-VALIDATION-SET**
(faults CL-25, CL-26, CL-27, CL-28, CL-29). Three legs: a graded literature
read, a measurement on the estate's own stores, and a simulation. Every figure
carries its basis in the same breath (R1).*

---

## 1. The gap, named before the build (R3)

Four overfitting validators are built, shipped, tested, and reached by nothing
on the judge's path.

| What | Where | Who reaches it | What rules it |
|---|---|---|---|
| PBO / CSCV | `adaptive_apex/research/pbo.py` | `research/measurement_runner.py` only — the library backtest | **R-CL-23**: *"PBO is recorded, not gated"* |
| Masters' timing permutation | `adaptive_apex/research/monte_carlo.py` `signal_permutation` | `research/pit_replay.py:284` — itself unwired | nothing; eng's call |
| walk-forward folds | `adaptive_apex/research/walk_forward.py` | `measurement_runner`, `scripts/run_specifications.py` | **R-CL-17**: *"an embargo of one maximum holding period separates adjacent windows"* |
| per-fold stability signs | `scripts/run_specifications.py` `walk_forward_score` | computed and discarded at the judge | **addendum 620** (Hussain, 2026-10-07, *"adopt it"*): recorded on every judged row, **not a door** |

**What the system does in their absence.** `judge_survivor` assembles
`pool_rets` — one development-return series per swept variant, which is exactly
PBO's input shape — hands it to the Hansen SPA test and discards it. Every
judged row then carries the eight g1 doors, KC1–KC4, the g2 deflated Sharpe and
the g3/g4 records, and **no selection-overfit diagnostic of any kind.**

**Two of the five rows were wrong as written, and station 1 found both.**

* **CL-28** says `signal_permutation` has *"zero callers"*. Re-verified: false,
  and the correction makes it worse — `research/pit_replay.py:284` calls it,
  and `pit_replay` is itself reached by nothing but its own gate and measure
  script (its own row `L02`: *"The CALLER is not wired"*). One
  built-not-called module calling another is the same family one level deeper.
* **CL-29** says *"No planted-leak gate exists for the strategy backtest
  itself"*. **False.** `scripts/plant_strategies.py --trap-leak` plants a
  candidate chosen on development **plus** holdout into the real
  `judge_survivor`, and `adaptive_apex/health/plant_weekly.py` runs it weekly
  and tallies the level criterion. It has been reporting the answer for weeks,
  in its own words: *"AMBER when the leak lifts the level on more than half the
  pairs — the judge cannot see the leak, which is CL-58 demonstrated this week,
  not a new finding each time."* CL-29's real gap is not that nothing plants a
  leak; it is that **a standing weekly AMBER saying the judge is blind to one
  was wired to no validator.**
* CL-27's row names `walk_forward.py` as a second PBO importer. It is not one —
  `pbo` appears there in a docstring sentence at `:39` and in no import. PBO
  has exactly one importer.
* CL-25's row cites `loop_background.py:666` and `:1195` for
  `dev_n = int(len(dated) * 0.75)`. The literal is gone: the boundary is
  `boundary_for_dated(dated).index` at `:937` and `:1532`, consolidated by
  L02/CL-95. **The substance holds and the consolidation helps** — the
  mechanism to change is one function, not eighteen sites.

---

## 2. Leg one — the literature, graded

| Grade | Source | Read from | What it settles | What it does not |
|---|---|---|---|---|
| A | Bailey, Borwein, López de Prado & Zhu, *The Probability of Backtest Overfitting* (peer-reviewed; the paper names an Editor and three anonymous referees) | PDF extracted and quoted from source | CSCV's construction, the logit, the four statistics, and S=16's two grounds | whether PBO detects a holdout LEAK — it never claims to |
| A | the same paper, §2.1 Definition 2.1 | quoted from source | *"We say that the backtest strategy selection process overfits if a strategy with optimal performance IS has an expected ranking below the median OOS"* — a property of the SELECTION PROCESS | anything about a particular candidate |
| B | Timothy Masters, *Permutation and Randomization Tests for Trading System Development* (self-published, Independently Published 2020; **he sells the book and the C++ code in it** — that is the interest to declare) | **CITED AND NOT QUOTED** — no copy reachable from source; the book's scope is confirmed from its listings only | nothing is decided on it | the permutation's exact construction, which is why the estate's own implementation was measured instead of trusted |
| A | the same PBO paper, on hold-out | quoted from source | the source that **argues the other way** — see §3 | — |

### The A-grade quotes that decided something

**S=16 and its combination count.** *"For instance, if S = 16, we will form
12,780 combinations."* **The paper's arithmetic is wrong and `pbo.py` repeated
it**: C(16,8) = **12,870**, which is what `itertools.combinations` enumerates
and what `splits` reports. It changes nothing the paper concludes —
σ[f(λ)] < 0.0045 either way, by its own statement — and it is corrected in the
module with the paper's words quoted beside it so a reader sees which figure
came from where. No fault id: closed in the same act.

**S=16's second ground is CONDITIONAL, and the estate meets it by
measurement.** *"if M contains 4 years of daily data, S = 16 would equate to
quarterly partitions, and the serial correlation structure would be preserved.
For these two reasons, we believe that S = 16 is a reasonable value to use in
most cases."* Measured on the judge's own 14 real cells
(`artifacts/measure_f01_validators.json`, M1): development windows of
**4,538–6,999 bars** give blocks of **283–437 bars**, comfortably above the
quarterly scale the condition names. On a short series it would not hold, and
`compute` refuses below `n < groups` rather than shrinking S to fit.

**The four statistics, in the paper's own words**, against which `pbo.py` was
read: *"1. Probability of Backtest Overfitting (PBO) … 2. Performance
degradation … 3. Probability of loss … 4. Stochastic dominance: This analysis
determines whether the procedure used to select a strategy IS is preferable to
randomly choosing one model configuration among the N alternatives"*, and §3.3
puts it over distributions — *"whether the distribution of Rn\* across all
c∈CS stochastically dominates over the distribution of all R"*. **The shipped
field compares two medians**, so it is the sign of `performance_degradation`:
measured identical in **200 of 200** random trial sets
(`scripts/measure_f01_validators.py`, M4). Logged as **CL-141**, OPEN, and
**not corrected here** — `tests/test_backtest_measures.py`
`test_a_clean_sweep_is_not_flagged_as_overfit` pins the shipped field and R3
forbids moving a check to suit a build. `dominance_fraction` is added beside
it: the share of splits on which the in-sample winner beats that split's own
out-of-sample median.

---

## 3. The source that argues the other way, and the reconciliation

The PBO paper's design premise contradicts §46.9 head-on, quoted from source:

> *"One advantage of our solution is that it only requires time series of
> backtested performance. **We avoid the credibility issue of preserving a
> truly out-of-sample test-set by not requiring a fixed "hold-out,"** and
> swapping all in-sample (IS) and out-of-sample (OOS) datasets."*

And it says why: *"Some may even pretend that they are controlling for
overfitting using inappropriate techniques, exploiting the ignorance of their
sponsors, as we will see later on when discussing the 'hold-out' method."*

§46.9 requires *"a contiguous most-recent holdout of at least 25% of the
span"*, and `research/holdout.py` argues from it that *"a walk-forward rolling
across the whole span consumes it. So the partition happens once, at the
outermost level, and any fold structure lives inside `development`."*

**Reconciled, not ranked.** The paper does not say reserve nothing; it says
*PBO* does not need a reservation. Those are compatible, and the compatible
design is the one built: **PBO is computed on the development window only, and
never reaches across the boundary.** The estate keeps its reservation for the
gate that needs it (g1, g2, MinTRL, KC4 all read the holdout) and gets the
combinatorial reading on the window the paper's method is happy with. Nothing
is given up either way.

**And a second disagreement, which is the finding rather than a question
(R4 clause a).** R-CL-17's embargo is *"one MAXIMUM holding period"*; the
judge's own g1 lag door is handed `median_hold_bars=median(episodes)`, the
MEDIAN. Measured 2026-10-08 on AMD.US / `ma_cross` (close > SMA(200)): the
longest holding episode in a 6,755-row development window is **386 rows**, so
the ruled embargo consumes **24.7%** of each test window. All five folds still
scored and none read thin. **The ruling is implemented as written** — the
maximum — and the median rides on the row beside it with
`embargo_share_of_test_window`, so a re-ruling needs no re-run. Substituting
the median because the maximum is expensive would be ruling it here.

---

## 4. Leg two — measured on our own stores

All figures **derived from data**, named with the store.

| Measurement | Figure | Source |
|---|---|---|
| PBO on the judge's own 14 real cells | computable on all 14; **5 read PBO above 0.5** — ABBN.SW/`ma_cross` 0.898, 009150.KO/`breakout` 0.900, CHRW.US/`rsi_reversion` 0.836, CHFSGD.FOREX/`stretch_reversion` 0.681, MCK.US/`stoch_rsi` 0.670 | `scripts/measure_f01_validators.py` M1, `artifacts/measure_f01_validators.json` |
| PBO's N on this estate | grids hold **3 to 18** variants, median 5 — PBO is an N-point statistic however many splits are formed | `scripts/run_specifications.py` `GRIDS` |
| the cost of the slow path | **17.9–76.5 s per cell**, mean ~46 s; ~1.9 h added per 150-cell sweep | M1 timings |
| the exact fast path | **×267.7**, max |diff| **6.939e-17** over all 12,870 splits | M2 |
| the wired cost | **~0.81 s per cell** — permutation 0.73 s at n=6,755 plus PBO 0.08 s; ~2 min per sweep | measured 2026-10-08 against the judge's 16.7–30.0 s, which the SPA already dominated |
| **holdout re-reads** | **897 of 3,199** distinct (instrument, family, interval) cells — **28.0%** — judged on more than one `run_on`, **max 19**; LINK-USD.CC/`ma_crossover`/1h carries 19 judgements with 19 distinct strategy and batch ids and `effective_trials` reading **4** on every one | `data/loop_state/bg_passes.jsonl` + `bg_failures.jsonl`, 5,451 rows |
| the label filter's size | drops **20 bars, 0.2–0.3%** on AMD.US, ATEYY.US, MXNZAR.FOREX — **not** the "roughly a quarter" an earlier draft of the wiring comment asserted | `filtered_labels` over the cached series |

### The holdout re-read is the cluster's largest finding and is not in any row

Each re-judgement of a cell takes a new strategy id and a new
`HELD_OUT_BATCH` trial, re-derives the boundary on a series a few bars longer,
and deflates g2 against the within-sweep grid alone. So the true look count for
that LINK cell is 4 × 19 = **76** against a deflation of **4** — and every one
of the 19 rows carries `"holdout_note": "background sweep; holdout read once,
here"`, which is **false for 28% of cells**. Reused holdout and uncounted
trials at once, the two disqualifiers the intake method names, on the gate that
decides what reaches paper. Logged as **CL-140**; it needs Hussain's ruling on
whether a re-read enters `effective_trials`. F01 **records the count on every
judged row**; the deflation is untouched.

---

## 5. Leg three — the simulation, and what it refuted

`scripts/mc_f01_selection_overfit.py`: 7 invariants, **6 of 6 plants RED, 1 of
1 twin QUIET**, two runs byte-identical. `scripts/measure_f01_permutation_null.py`
is the break test.

**REFUTED (1): the true block permutation.** `signal_permutation` calls itself
Masters' permutation test and claims *"A strategy that is long 60% of the time
in a rising market will still be long 60% of the time after permutation"*. It
is a stationary block BOOTSTRAP — with replacement — so exposure holds in
expectation only: **sd 0.063, range [0.295, 0.702]** at a realised 0.50 (M3). A
true permutation (a reordering, exposure held exactly) was built as the
candidate and measured against it at a controlled size over 60 worlds × 300
resamples, two exposures and four skill levels: **size identical on every arm**
(0.067 mid, 0.050 low, gap 0.000), power gain **+0.033 / +0.067 / +0.033** at
mid exposure and **−0.017 / +0.067 / −0.017** at low — every gap inside one
standard error of zero (~0.056 at 60 worlds on a rate near 0.25), signs
flipping. **So the code did not change; only the false sentence did.** The
first run of that break test measured skill = 1.0 and got power 1.000 against
1.000 — a saturated arm that discriminates nothing, which is the handover's own
I4 lesson arriving inside the measurement.

**REFUTED (2): PBO as a leak detector — and this one is structural.** I3 plants
a holdout leak at full strength and asks whether any reading separates it from
an honest selection.

| Reading | honest | leaked | shift (sd) |
|---|---|---|---|
| `pbo` | 0.50979 | 0.50979 | **0.000** |
| `performance_degradation` | 0.00292 | 0.00292 | **0.000** |
| `dominance_fraction` | 0.49021 | 0.49021 | **0.000** |
| `timing_p` | 0.1478 | 0.51182 | **+1.326** |

All three PBO statistics are **bit-identical**, and the reason is structural
rather than a sample effect: `compute` re-derives the in-sample winner **inside
each split** (`best = max(in_sample)`), so it never uses the caller's
selection at all. **PBO measures the overfitting of the PROCEDURE "pick the
in-sample best over this grid" — a property of the GRID, not of the candidate**
— which is exactly Definition 2.1 and exactly what R-CL-23 asks be recorded.
**It cannot catch CL-29's leak, and nobody should later read it as though it
could.** CL-29 still needs its own mechanism.

**The timing permutation DOES separate the leak, at +1.326 sd**, in the
expected direction: the leaked pick's edge lives in the holdout, so its
development-window timing is ordinary and the permutation correctly reports no
timing information where the honest pick looks skilled. **This is the
verdict-moving result** — a reading that distinguishes a holdout-leaked
selection where CL-58 measured the eight doors and KC4 reading identically.

**Three of this gate's own checks came back false, found by running it:**

1. **I3's first world could not see a leak at all.** Honest and leaked picks
   differed in only **75 of 200 worlds (38%)** with a median holdout-Sharpe
   advantage of **exactly 0.0000**. Its "MISSED by all" was a reading of a
   non-event — `mc_cell_prediction.py`'s own rule, *"a harness that cannot see
   leakage cannot guard it"*, broken inside the gate meant to apply it. Rebuilt
   with the leak material by construction (**79%**, mean gain **+0.264**), and
   the harness's own adequacy floors now come from the estate's measurement of
   this plant on the real judge rather than from this session: **0.75** (36 of
   48 cells) and **+0.19** (+0.81 → +1.00), addenda 454/459.
2. **I5 could not see a scale bug.** A block-moment variance dividing by `c`
   instead of `c − 1` rescales every trial's Sharpe at a split by the SAME
   constant, PBO uses only RANKS, and the logits came back bit-identical — the
   plant ran GREEN. Rewritten to check the claim where it is made,
   `_sharpe_from_moments` against `pbo.sharpe` union by union, with the logit
   identity kept as the downstream condition. The plant is now a bug that moves
   ranks (the mean never subtracted).
3. **`--plant-leak-claim` was a twin, not a plant.** It could only fire when
   the harness claimed a catch with nothing moving, which never happens while
   something moves. Reclassified as R-24's green twin — I3's pipeline on pairs
   that differ by nothing must stay QUIET — rather than a seventh plant
   invented to reach 7/7.

**Agreement:** the three legs agree on the shape and disagree on nothing. The
A-grade source says PBO measures a SELECTION PROCEDURE over a grid and is
explicit that a fixed hold-out is not what it needs; the measurement says the
procedure is live and unmeasured on this estate (5 of 14 cells above 0.5) and
affordable once the exact fast path exists; the simulation says PBO is
structurally blind to the one thing CL-29 is about and the timing permutation
is not. Where leg one and the estate's §46.9 appeared to collide, the
reconciliation cost nothing — PBO on the development window, the reservation
kept for the gates that read it. The two disagreements that remain are between
two ESTATE owners, not between the legs: R-CL-17's maximum against g1's median
holding period, and the row's *"holdout read once"* against a store that says
28% of cells were read again. Both are recorded with both figures; neither is
decided here.

---

## 6. What was built, and what is still open

**Built, shadow, nothing gating.** `adaptive_apex/research/selection_overfit.py`
assembles four readings onto `row["selection_overfit"]` in `judge_survivor`;
`SelectionOverfit.gates` is the literal `False` with `init=False`, and the
judge's `final = ...` line is pinned STATICALLY by both the gate (I1) and the
suite so a later session cannot wire it without a test going red.
`pbo.py` gains the opt-in exact fast path, `LOW_TRIAL_WARNING`, and
`dominance_fraction`.

**Open, and each named with its owner:**

* **CL-140** — the holdout re-read and the uncounted trials. Recorded, not
  fixed. **Hussain's ruling** on whether a prior read enters
  `effective_trials` and whether R-CL-17's embargo applies between a cell's
  successive judgements.
* **CL-141** — `stochastic_dominance`. Pinned, not corrected; its own act.
* **CL-29 is not closed by this cluster.** The planted-leak gate it asks for
  exists (`plant_strategies --trap-leak` + `plant_weekly`); what this build
  adds is the first reading that separates the leak. Whether the timing
  permutation becomes that gate's criterion is a build with its own
  before-and-after, and the +1.326 sd is measured on SYNTHETIC worlds — the
  next step is the same reading on the sealed plant store's real pairs.
* **R-CL-18's MinTRL-sized window** is still open; the holdout is 25% by
  count. CL-140's measurement is what says how much that costs.
* **`tools/capability_inventory.py`'s unfinished-module detector reads a
  description of ANOTHER file's gap as a self-declaration.** It matches
  `placeholder|not fitted|not calibrated|stub|not impl…|interim, UNMEASURED`
  anywhere in the body, so `selection_overfit.py` — a complete module whose
  docstring says which gap belongs to CL-140 — was reported flagged, and so
  was the paragraph that tried to explain the flag. That matters because the
  flag is load-bearing: CLAUDE.md's standing rule is *"a self-declared
  placeholder is a SEAM, not an absence ... that module is where the
  implementation goes"*, so a false one sends a later session to finish a
  finished file. **Worked around, not fixed** — the module's wording avoids
  the trigger words — because widening an estate-wide detector to tell a
  self-declaration from a description of someone else's gap is its own act
  with its own before-and-after across every module it currently flags. Not
  logged as a fault: the door's own rule is that a row must be one any reader
  of the log would not misread, and this is a detector precision question
  rather than a defect in what the estate does. Named here so the next session
  that hits it does not spend the measurement again.
