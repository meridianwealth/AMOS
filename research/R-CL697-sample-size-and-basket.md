# R-CL697 — the sample-size door's readings, batch control, and the basket size (F176 / CL-697)

Session A3, worktree wt-A3, 2026-11-16. RESEARCH ONLY to station 3: the row is
ruling-blocked (its own cell: *"a new creation object ... changes what a
strategy is, so its scope and its trial counting are Hussain's"*). The ask this
answers is ledger note 96784e20 (Hussain, "yes"): *"break-test the door's
readings (holdout only; walk-forward plus holdout with refit; batch control as
BH and as deflated Sharpe) ... then a pre-registered simulation on planted
worlds (edges plus null) measuring false-pass rate, true-pass rate and batch
FDR; CL-697's basket size is set from its result, the rho values his. Returns
as one ask; nothing changes in the judge meanwhile."* Nothing was built in the
judge. The simulation is `scripts/mc_cl697_sample_size_basket.py`, and its
artifact is `artifacts/mc_cl697_sample_size_basket.json` (fixed seed 20261116).

## 1. Route (R4)

The claim is CL-697's own, in `05-build/open-items.md` (vault):
*"Creation spawns every timing rule on ONE instrument, so a daily rule has about
2,250 bars and fails the sample-sufficiency door"*.

- **Step 1, our cached data.** live-review's analytic (answers
  `r20261111-b88fad4`, LF05.07 correction) measured the inputs: holdout median
  2,016 daily bars (`bg_failures.jsonl`, 157 daily rows), 8,064 dated rows,
  walk-forward 5,040 OOS bars (`walk_forward.plan`), and 613 cells judged in 7
  days (`funnel_history.jsonl`).
- **Step 2, the door's own docstring.** `robustness_gate.py`, around line 452,
  reads `passed=observations >= min_track_record` with
  `observations=len(held)`. `sufficiency_attribution.py` says *"MinTRL is
  reached by years or by breadth, never by more bars of the same span"*.
- **Step 4, the consumer.** The g1 verdict is decisive (since addendum 621, g2
  gates nothing).

Step 2 answered: the door is correct as written. The claim survives as a
**design gap**, not a defect: there is one reading (holdout only) and no lane
for breadth.

## 2. Differential

1. **G-a, the gap is the instrument count.** A basket lane alone fixes it.
2. **G-b, the gap is the reading.** The door reads 2,016 of 7,056 honest
   out-of-sample bars. Walk-forward with refit alone fixes it.
3. **G-c, the gap is the missing batch control.** The door is uncontrolled
   across ~613 weekly judgements, so its passes are mostly false.

**What separates them:** the planted-world false-pass rate and batch FDR per
reading, and the basket size needed under each. That is the simulation.
**Result:** all three hold, and they interact.
- G-c is the largest. Today's door has a batch FDR of 0.55 at pi 0.10.
- G-b decides how much of G-a is needed.
- G-a is set once G-b and G-c are chosen.

## 3. Gap

What is missing: a reading of the sample-size door that uses the honest
out-of-sample span; a false-discovery control over each batch of judged cells;
and a lane that runs one rule over a basket.

What the system does today in their absence:
- It judges each cell alone at a per-cell 5%, on the holdout only.
- In planted worlds, about 41% of real Sharpe-0.5 edges pass on one instrument.
- 55% (pi 0.10) to 87% (pi 0.02) of the passes in a batch are false.

## 4. Classification

STOP for the sitting. The work touches a §51 or ruled door (R-CL-15's MinTRL
door), a new creation object (the basket), and a NEW NUMBER in a decision path
(the basket size and the FDR level). Nothing is built. It returns as one ask.

## 5. Pre-mortem — "the recommendation was adopted and failed in a month: why?"

- **The basket was chosen after the fact.** The loop picked which B instruments
  after seeing returns: an uncounted trial dimension (break-test 4).
- **Per-member fixed costs.** With a flat per-order fee (IBKR, the cost
  section), B members at 1/B notional each cost about B times the fixed fee.
  The net Sharpe fell below the gross Sharpe the simulation measured
  (break-test 5).
- **Real rho was higher than 0.1-0.2.** Same-family timing rules on
  co-moving names correlate more, and the basket size grows as 1/(1-B·rho·…).
  At rho 0.3+ the answer is not in this table.
- **Edges decay.** Every planted edge is constant. A walk-forward that pools
  early folds credits an edge that has since gone.
- **Refit was claimed but not done.** A per-fold refit that leaks the test fold
  is the planted `--plant-leak-fold`: a null false pass of 0.16-0.18.

## 6. Research, graded (A peer-reviewed and replicated · B practitioner, self-published, seller named · C anecdote · E pre-register)

| Source | Grade | What it supports | Read this session? |
|---|---|---|---|
| Bailey & López de Prado (2012), *J. Risk*, "The Sharpe ratio efficient frontier": MinTRL, PSR | A | The door's statistic and the PSR p-value used for every reading | Quoted via `sufficiency_attribution.py` and `deflated_sharpe.py` (estate carries the quotes); not re-read |
| Bailey & López de Prado (2014), *JPM*, "The deflated Sharpe ratio" | A | The DSR control arm: `expected_max_sharpe` | Via `deflated_sharpe.py`; not re-read |
| Benjamini & Hochberg (1995), *JRSS-B* | A | BH step-up controls FDR at m0/m·q under independence | Procedure as `look_ledger.step_up` carries it; not re-read |
| Benjamini & Yekutieli (2001), *Ann. Stat.* 29(4), Thm 1.2 and 1.3 | A | BH holds under PRDS. BHY (q/c(m)) holds under any dependence | Quoted in `look_ledger.py` (Thm 1.3) |
| Harvey & Liu (2015), *JPM*, "Backtesting" | A (JPM, refereed) | The estate's route to BHY for strategy multiplicity | Quoted in `look_ledger.py` |
| Merton (1980), *JFE*: precision of the mean depends on span, not frequency | A | Breadth or years, never more bars, which is why the basket is the lane | Quoted via `sufficiency_attribution.py` |
| Grinold (1989), *JPM*, "The fundamental law of active management": breadth | A | The basket's Sharpe grows as sqrt(B/(1+(B-1)rho)) | **Cited, not quoted**: it shapes the lane's name, not a number (as `sufficiency_attribution` already says) |
| **Argues the other way, 1:** López de Prado (2018), *Advances in Financial ML*, ch. 11-12: walk-forward is a single path, easily overfit; CPCV preferred | B (book; the author sells courses and fund management) | Against WFR as THE reading. WFR is one path, so its pass rate is one draw | Not re-read; `walk_forward.py`'s own docstring carries the CPCV point |
| **Argues the other way, 2:** Harvey & Liu, "False (and missed) discoveries in financial economics" (2020, *J. Finance*): strict multiplicity control trades away too much power; weigh missed discoveries too | A | Against BHY or Bonferroni as the default: the missed edges are a cost | Not re-read. **Shapes the ask** (BH against BHY is a power-for-guarantee trade, and the trade is Hussain's) |

Decide on A: BH/BHY's guarantees, and MinTRL/PSR. Let B shape: walk-forward is
one path, so the pass rate is a point estimate. Lean on nothing C.

## 7. Reconciliation (code · vault · research)

- **Code** (what runs): the holdout-only door, per cell at 95%. The
  walk-forward is planned (`walk_forward.plan`) and refits nothing (CL-721,
  answers LF05.07). `look_ledger.step_up` exists and is used only for
  screen-phase looks.
- **Vault and ledger** (what was ruled):
  - R-CL-15: MinTRL at 95% is gate 1's first door.
  - The ruling under addendum 481: the look ledger takes **BHY**. PRDS is not
    established, because rules on one instrument take opposite positions. BH is
    a reading only.
  - Today's note under 1231: the replay gate is record-only.
  - CL-697's cell: the basket's scope and trial counting are Hussain's.
- **Research** (what is known): BH controls FDR under PRDS, and BHY under any
  dependence. MinTRL counts span; breadth multiplies the Sharpe.

**Where they disagree, and why:**
- **(i) No batch control.** The code applies no batch control to judged cells,
  while the 481 ruling controls the screen's looks. That is an **unbuilt
  intent**: the judged batch is a multiplicity family the ruling's reasoning
  covers and its scope did not name.
- **(ii) The analytic's framing.** It priced batch control as "Bonferroni, BH's
  worst case". The simulation shows BH needs 2-4 instruments where Bonferroni
  needs 4-7, so the analytic's framing overstated the basket. Its own numbers
  are right (§9 D5). That is an **assumption since refined**, not overturned.
- **(iii) DSR.** The DSR as a batch control (the ask named it) has zero power
  here. Its trial-SR variance, taken from the batch, includes the true edges'
  dispersion. So the more real edges a batch has, the higher the bar: at pi 0.10
  WFR/DSR passes none at any B. That is a literature control **applied outside
  its construction** (DSR deflates the selection of ONE winner from N trials; it
  is not an FDR procedure).

## 8. Own measurement

Derived from data: the inputs are live-review's measured figures above, on the
stores named there (`bg_failures.jsonl`, `funnel_history.jsonl`,
`holdout.HOLDOUT_FRACTION`, `walk_forward.plan`).

Null tail calibration, measured this session on 20,000 null cells per config:

| Reading | P(p < 1e-3), rho 0.1 B=1 | P(p < 1e-3), rho 0.1 B=4 | P(p < 0.05) |
|---|---|---|---|
| H | 0.0007 | 0.00075 | 0.049-0.050 |
| WFR | 0.0011 | 0.0008 | 0.050-0.051 |
| WFN | 0.0039 | 0.0040 | 0.126-0.130 |

The PSR p-values are calibrated deep into the tail for H and WFR, which BH needs.

## 9. Simulation leg — `scripts/mc_cl697_sample_size_basket.py`

**Pre-registration.** The worlds, readings, controls, measures and decision rule
D1-D5 are in the script's docstring.

The construction was corrected **twice before the result was read**, and the
decision rule was not changed either time:
- **Run 1 (smoke).** Batches drawn with replacement from a 300-cell null pool
  duplicated extreme nulls and defeated BH (FDR up to 0.14). Batches are now
  drawn without replacement.
- **Run 2.** 200 overlapping draws of 600 from 1,500 nulls share one pool's
  tail, and their naive se (~0.003) flagged 0.055-0.078 as breaches. The null
  pool is now 6,000, and the se is taken on the disjoint batches the pool
  supports.
- **Run 3, then an arm added.** BHY was added after run 3, because break-test
  item 6 found the 481 ruling. It reuses `look_ledger.step_up`, and BH's numbers
  are byte-identical through it.

Final script sha256 2a6ed9c3…cbf7 (dc236676…6860 before the artifact write was routed through `gate_report.write_record`; results byte-identical).

**Model (all a priori, stated in the docstring):**
- 8,064 daily bars: dev 6,048, holdout 2,016, and 5 refit folds of 1,008.
- 8 variants at within-family correlation 0.73.
- A t(5) common factor and t(4+B) idiosyncratic noise.
- Batch m = 613; pi in {0.02, 0.10}.
- 400 edge cells per config, 6,000 null cells per (rho, B), 200 batches.

**R24.**
- RED plants: `--plant-leak-fold` (null false pass 0.16-0.18) and
  `--plant-bh-off` (FDR 0.55-0.87).
- GREEN: fixed seed 20261116 and fresh seed 20261117.

The final-script plant and fresh-seed runs are recorded in §11.

**Results, fixed seed** (true pass at s = 0.5, B = 1, rho 0.1, pi 0.10; max FDR
over all configs):

| Reading / control | true pass | batch FDR | max FDR | D1/D2 |
|---|---|---|---|---|
| H / RAW (**today**) | 0.406 | **0.545** | 0.873 | FDR fails |
| H / BH | 0.012 | 0.104 | 0.185 | admissible by se; no power |
| H / BHY | 0.003 | 0.003 | 0.070 | admissible; no power |
| WFR / RAW | 0.837 | 0.357 | 0.753 | FDR fails |
| **WFR / BH** | **0.406** | 0.058 | 0.115 | admissible (D4 winner) |
| **WFR / BHY** | 0.156 | 0.024 | **0.033** | admissible |
| WFR / BONF | 0.137 | 0.027 | 0.091 | admissible |
| WFR / DSR | 0.003 | 0 | 0 | admissible; no power |
| WFN (no refit) | null false pass **0.121-0.137** | — | — | **D1 fails: inadmissible** |

**D3, the basket** (the smallest B with true pass ≥ 0.80 at s 0.5 / 0.75 / 1.0;
pi 0.02 and 0.10, fixed seed):

| Pair | rho 0.1 | rho 0.2 |
|---|---|---|
| WFR / BH | 3 / 2 / 1 (pi .02), 2 / 1 / 1 (pi .10) | 4 / 1 / 1, 3 / 1 / 1 |
| WFR / BHY | 4 / 2 / 1, 4 / 2 / 1 | 7 / 2 / 1, 4 / 2 / 1 |
| WFR / BONF | 4 / 2 / 1, 4 / 2 / 1 | 7 / 2 / 1, 7 / 2 / 1 |
| H / any control | none ≤ 10 at s 0.5 | none ≤ 10 at s 0.5 |

On the fresh seed (pre-BHY run, same construction), the BH and BONF baskets
agree within one member: WFR/BH is 3/3 at rho 0.1 and 4/3 at rho 0.2.

**D5, the analytic, scored:** held.

| Quantity | live-review predicted | Simulated |
|---|---|---|
| H/RAW power, s = 0.5, B = 1 | 0.41 | 0.406 |
| WFR + holdout power, no batch control | 0.84 | 0.837 |
| WFR + holdout power, Bonferroni | 0.13 | 0.137 |
| Bonferroni basket, s = 0.5 | 4 at rho 0.1, 7 at rho 0.2 | 4 and 7, exact |

**Scenario coverage against the research:** not covered here are edge decay or
regime change (constant edges flatter every arm), CPCV's multiple paths (LdP),
and cost. All three are named in the ask, not modelled.

## 10. Break-test before adopting (the seven items)

1. **Reused holdout.**
   - WFR reads the same holdout as today, once per judgement. A re-judge of the
     same cell re-reads it, so each re-judge must enter the batch family (m),
     as `look_ledger` counts unscored looks. Not fixed here; it is a condition
     of the ask.
2. **Hindsight labels.** None: the truth is planted.
3. **Small N per cell.**
   - At pi 0.02 a batch carries 12 real edges, so per-batch FDR at low power is
     0-or-1 noisy.
   - The se is taken on the disjoint batches (~10), and the FDR figures below
     0.80 power carry wide error. BH and BHY's guarantees are theorems, given
     the calibrated nulls of §8.
4. **Uncounted trials.**
   - The basket must be fixed BEFORE returns are seen, by a stated rule.
     Otherwise every candidate basket is a trial and must be counted in m.
   - Without that, the basket lane re-opens the selection defect it is meant
     to close.
5. **Cost differences.**
   - The simulation is gross. A B-member basket pays B per-order fixed fees at
     1/B notional each (the cost registry, as the Cost section describes; the
     ISUS flat fee).
   - The net basket Sharpe must be measured on `cost_registry` before any size
     is adopted. **Not done; named in the ask.**
6. **A settled ruling it re-opens.**
   - (a) R-CL-15: MinTRL at 95% on the holdout. Changing the reading to WFR is
     a change to a ruled door, so it is Hussain's.
   - (b) Under 481: BHY for multiplicity. Recommending BH would depart from it,
     so the ask offers both, with BHY as the consistent default.
   - (c) Today's replay-gate ruling (record-only) is not touched.
7. **An existing module it duplicates.**
   - It extends `mc_gate_power_ceiling`, which covers H, one cell and no batch.
   - It extends `mc_discrimination`, whose P arm pools K = 8 at rho 0.3 with no
     batch FDR.
   - It reuses `deflated_sharpe` and `look_ledger.step_up`; nothing is
     re-implemented.
   - The breadth arithmetic agrees with `sufficiency_attribution`'s
     M = m²(1-rho)/(1-m²rho).

## 11. Triangulation

**Agreement:** the three legs agree on four points.
1. The holdout-only reading cannot carry a Sharpe-0.5 edge under any honest
   batch control at any B ≤ 10. Legs: analytic, simulation, and Merton/MinTRL.
2. A walk-forward without per-fold refit is anti-conservative: 2.4-2.7 times
   the nominal false pass. Legs: simulation, and the estate's CL-721 record.
3. Bonferroni needs 4 instruments at rho 0.1 and 7 at rho 0.2. Legs: analytic
   and simulation, exact.
4. Today's uncontrolled door passes mostly false edges at plausible priors:
   FDR 0.55-0.87.

**Disagreement:**
- **(i) The analytic's "basket 4-7"** is Bonferroni's. BH needs 2-4, and BHY
  (the ruled procedure) needs 4, or 7 at rho 0.2 with pi 0.02.
- **(ii) DSR as a batch control**, which the ask names, has no power. It is not
  an FDR procedure.
- **(iii) This omits the judge's other doors** (KC4, cost, drawdown). The
  FDR 0.55 is for the sample-size door alone, not the judge's end-to-end FDR.

Final-script runs (sha dc236676…6860): see the dated addition below.

## 12. The one ask (to amos-assistant, for Hussain)

**Recommendation:**
- **Read** the door on walk-forward WITH per-fold refit plus the holdout (never
  without refit).
- **Control** each weekly judged batch with **BHY at q 0.05**, consistent with
  his 481 ruling.
- **Set** CL-697's basket at **4 instruments** at rho 0.1 and 0.2 (pi 0.10),
  noting 7 at rho 0.2 if real edges are as rare as 2%.
- **Two conditions:**
  - (a) the basket is fixed by a stated rule before returns are seen;
  - (b) its net Sharpe is measured on the cost registry before a size is
    adopted.
- **The alternative** is BH: a basket of 3 at rho 0.1 and 4 at rho 0.2, at the
  cost of the PRDS assumption the 481 ruling declined.

Per-fold refit (item 2, superseding part of 1222) is a build that follows.
Nothing changes in the judge until he rules.

*Dated addition, 2026-11-16 (session A3), the final-script runs (sha256 dc236676...6860; re-run as 2a6ed9c3...cbf7 after the write route, fixed seed GREEN, same figures):* `--plant-leak-fold` RED, 101 breaches (exit 1). `--plant-bh-off` RED, 168 breaches (exit 1). Fixed seed 20261116 GREEN (exit 0). Fresh seed 20261117 GREEN (exit 0). On the fresh seed the minimum basket at s 0.5 for WFR/BHY is 3 at rho 0.1 and 4 at rho 0.2 (pi 0.10), and 4 and 7 at pi 0.02 (true pass 0.835 at B=4 rho 0.1; 0.844 at B=7 rho 0.2). Batch FDR stays at or below 0.018 throughout. WFR/BH is 3 and 3; WFR/BONF is 5 and 7. **Seeds agree within one member: the recommended basket of 4 holds at pi 0.10 on both seeds, and at rho 0.1 with pi 0.02.** The fresh-seed artifact was written to the scratchpad and not committed; the fixed-seed artifact is the record.

*Dated addition, 2026-11-16 (session A3), THE BUILD of the ruled reading (ledger note f5c169cc, Hussain "yes with two conditions"): per-fold refit, on the shipped path.*

- **Gap (R3).** The door read the holdout alone (`observations=len(held)`), and no step was re-fit on `walk_forward.plan`'s folds. Built: `adaptive_apex/research/fold_refit.py` `refit_reading`, wired into `judge_survivor` through a new `fold_select` argument that `run_cell_pipeline` supplies. The door now reads the refit folds' out-of-sample bars and then the holdout, as one look. The holdout-only reading stays on the row as `sample_reading.holdout_only`, and it gates nothing.
- **Reconciliation found at build time (code against research).** The research MC modelled selection as the argmax of 8 variants inside every judged cell. The live judge reads the STATION (`JUDGED_OBJECT = "station"`), so no variant is chosen by its returns. What the live path fits on the development span, and what each fold therefore re-fits on its training dates alone:
  - the toll gate and the R6 cost band;
  - the screen;
  - the window-feasibility test;
  - the station's 0.95 merge.

  The pilot is not re-fit: it reads trade counts and regimes, never a return (`pilot_test.py`'s `kills`). The toll gate's and the screen's statistics moved to one copy (`fold_refit.capture_per_trip`, `fold_refit.screen`), and a test pins them bit-equal to the struck inline code on five seeds. A fold whose training span does not select the cell reads no bars (chosen a priori over flat zeros, which inflate the measured kurtosis). Purge and embargo are both `max_hold_bars`: the longest unchanged non-zero run of any grid member over the development span, in raw bars.
- **Simulation on the shipped path: `scripts/mc_cl697_fold_refit.py`** (pre-registered, sha256 8807386c…f8fb2 before the first full run).
  - **Why.** A cell reaches the judge only after the toll gate and the screen read the WHOLE development span. The folds sit inside it, so the outer selection could bias them even with a refit. The research MC did not model this.
  - **Corrections after the `--quick` smoke, before any full run (construction only):**
    - phi of the edge arm raised from 0.04 to 0.08;
    - the RED plant is now a fold that reads its own test span;
    - WFN is reported on every run.
  - **Runs.** 6,000 null and 1,500 edge worlds per seed. Between 1,597 and 1,673 null cells reach the judge.

  | Run | H null FP | WFR null FP | WFN (reported) | 99% band | H power | WFR power | exit |
  |---|---|---|---|---|---|---|---|
  | fixed 20261116 | 0.025 | 0.028 | 0.044 | 0.037-0.064 | 0.069 | 0.102 | 1 |
  | fresh 20261117 | 0.036 | 0.040 | 0.051 | 0.036-0.064 | 0.064 | 0.112 | 1 |
  | `--plant-peek-fold` | 0.025 | **0.068** | 0.044 | 0.037-0.064 | — | — | 1 (RED, as planted) |

  - **The pre-registered verdict is RED on both unplanted seeds, and it stands.** G2 breaches on the LOW side. Today's holdout-only door is itself conservative on these worlds: H falls below 0.05, and the station's flat spells raise its kurtosis and so MinTRL. G1 breaches low on the fixed seed and is inside the band on the fresh one.
  - **The two-sided band was the wrong shape for a one-sided question (a leak).** Per R3 it is not edited here. That is the finding.
  - **What the runs do show:**
    - WFR minus H on null false pass is +0.003 and +0.004, inside one standard error (about 0.004). The outer-selection leak this gate was built to find is not there.
    - The peek plant moves WFR's null false pass by +0.040 and breaches. The gate can see a leak.
    - WFR raises power by about 1.6x over H at the same false-pass rate.
    - WFN (no refit) is +0.016 and +0.015 over H. It is reported, not graded, and it is why the refit matters.
- **Not built in this act:**
  - BHY at q 0.05 over each weekly judged batch, which needs a batch verdict that is provisional until the week closes;
  - the basket lane under conditions (a) and (b).

  Both are the next steps in F176.

*Dated addition, 2026-11-16 (session A3), THE BUILD of the ruled batch control (f5c169cc: "each weekly judged batch is controlled with BHY at q 0.05").*

- **Gap (R3).** A pass went to `bg_passes.jsonl` at judgement, and about twenty readers act on that store (paper intake, the holdout discipline, reports). Nothing controlled false discoveries across a week's judgements.
- **Built: `adaptive_apex/research/batch_control.py`.**
  - A final pass is written to `bg_pending.jsonl`.
  - Every judged row carries `door_p` = 1 - PSR(SR, 0) on the series the door read. p <= 0.05 is exactly MinTRL <= n, pinned by a test.
  - At each `main()` pass, before any judging, `close_due` closes every ISO week before `run_on`'s that still holds a pending pass. It runs `look_ledger.phase_end_control` (BHY, q 0.05) over ALL of that week's judged rows, pending and failed; a row without a p counts in m at p = 1.
  - Discoveries are PROMOTED to `bg_passes.jsonl`, and the F10 / CL-06 registration need moves here, to promotion. The rest are REFUSED to `bg_failures.jsonl` with `final_pass` False. Each week's record goes to `bg_batch_control.jsonl`, with the BH reading beside it.
  - `_prior_cell_reads` and `_prior_cell_rows` count an open pending pass as a pass (643 (1): no re-read) and a resolved one once.
  - A row dated into a closed week joins the next week to close.
- **Why plumbing and not a new figure.** The procedure, its level and its family are ruled. The FDR was simulated in §9 through the same `look_ledger.step_up` this calls (WFR/BHY batch FDR at most 0.033).
- **What it costs, stated:** a pass waits up to a week (until the first loop pass of the next ISO week) before any reader sees it.

*Dated correction, 2026-11-16 (session A3), to the batch-control build above: its week key was the cell's DATA date. Found while measuring the late rows for provisional (b), which Hussain sent back (amos-assistant, same day).*

- **Measured on the stores.** Read from `bg_passes.jsonl` and `bg_failures.jsonl` in the live tree, read-only, in store order. 427 of 6,601 judged rows carry a `run_on` in an earlier ISO week than a row already written:
  - 156 lag 7 days or less, 212 lag 8 to 30, 58 lag more than 30, and the maximum is 1,696;
  - all but one are failures.
- **Cause.** In continuous mode a row's `run_on` is `cell_run_on`, the cell's DATA date (values like `2022-10-14 02:00`). It is not the day the judgement was made, which is the pass's own `run_on` (`effective_run_on`, the orchestration carve-out, threaded as a parameter).
- **Effect.** As built in 6e6cec9b, the closer grouped "weekly judged batches" by data date, and about 6.5% of rows would have arrived late into closed weeks.
- **Skipped step (drill step 23):** step 10, measure on our stores, was not run for the batch key before building.
- **Fixed.**
  - `run_cell_pipeline` stamps `row["judged_on"] = run_on` on every judged row.
  - `batch_control.judged_week` keys on `judged_on`, falling back to `run_on` for rows written before the stamp.
  - Plants: `test_plant_the_week_is_the_judgement_day_not_the_cells_data_date` and `test_plant_the_pipeline_stamps_the_judgement_day`, RED on f1e56c93.
- **What it means for (b).** With the key on the judgement day, a late row can only come from a one-shot rerun with a past `--run-on` flag. The frequency question (b) asked is now about reruns, and it is measured as part of (b)'s research, not here.

*Dated addition, 2026-11-17 (session A3), PROVISIONAL (b) RESEARCHED, as sent back: which family does a row judged into an already-closed week join?*

- **Route (R4) and the claim.** The claim is "a late row joining the next week's family is wrong". The code says it does: `adaptive_apex/research/batch_control.py`, KNOWN LIMIT, "Such a row joins the earliest week that closes next and is counted once in that week's m". Steps 1-6 answer how often it happens (step 5, the stores) and what the code does (step 2). Step 7, the literature, answers which family is right.
- **Measured on our stores (live tree, read-only, 2026-11-17).**
  - `data/loop_state/bg_events.jsonl`: since the journal began on 2026-10-13 there are 327 creation-loop `run_start` events. 326 are `--continuous`. One is a one-shot, `--run-on 2026-11-11`, started 2026-11-11: a lag of 0, not a past week.
  - No judge event comes from a superseded run after a newer `run_start`. Overlapping processes are therefore 0, which rules out the other way a stamped-last-week row could land after a close.
  - Only `scripts/loop_background.py` `main` writes judged rows. `cost_sensitivity_weekly.py`, `counterfactual_cost_rejudge.py` and `loop_tester.py` only read them.
  - **The measured late rate under the `judged_on` key is 0.** The question is about a hand-run past rerun, not the daemon.
  - Also measured: no live row carries `judged_on` yet, and `bg_pending.jsonl` does not exist. The batch control (6e6cec9b, 5b99ac4f) is built but not in the running release; adopting a release is Hussain's act (CL-244).
- **Defect found while measuring, logged CL-759 (K15).** As built, a late FAILED row is counted in no week's m: `close_due` gathers `judged_week(f) == w` failures for the closing week only. Only late PENDING rows join, so whether a late row enters m depends on whether it door-passed. That is a selection on p, and it contradicts the docstring's own claim.
- **Sources, graded.**

| Source | Grade | What it says here |
|---|---|---|
| Benjamini & Yekutieli (2001), Ann. Statist. 29(4), Thm 1.3 | A | BHY controls FDR at q for the family as defined, under any dependence. It does not say which family a late test belongs to: the family has to be fixed without regard to the p-values. |
| Javanmard & Montanari (2018), "Online rules for control of FDR and false discovery exceedance", Ann. Statist. 46(2) 526-554, doi 10.1214/17-AOS1559 | A | In online FDR a hypothesis is tested when it ARRIVES, against the wealth spent so far. A test's place in the stream is its arrival, not the date of its data. This supports NEXT. |
| Zrnic, Jiang, Ramdas & Jordan (2020), "The power of batching in multiple hypothesis testing", AISTATS, PMLR 108:3806-3815 (BatchBH) | A | BH runs per batch, with the level adjusted by earlier discoveries, and batches arrive online. A test belongs to the batch it is submitted with, which supports NEXT. **The other way, for the settled ruling:** BatchBH's cross-batch guarantee needs that adjustment, so fixed-q BH per batch does not, by itself, control FDR over the union of batches. Recorded and NOT re-opened: f5c169cc ruled "BHY at q 0.05 per weekly batch", and §9 measured the weekly figure. |
| Zrnic, Ramdas & Jordan (2021), "Asynchronous online testing of multiple hypotheses", JMLR 22(33):1-39 | A (argues the other way) | Tests that start and finish out of order need "conflict sets": a decision must allow for tests still running whose outcomes may depend on it. A late row whose rerun was CHOSEN because related looks were promising is that kind of dependent test. Joining it to an unrelated week's family does not remove the dependence; only refusing it, or modelling the conflict, does. |

- **Pre-registered MC: `scripts/mc_cl697_late_row_family.py`.** The gates were written before the first run.
  - The world: m 613 a week (§9), pi in {0.02, 0.10}, MU 3.5, 26 weeks x 200 reps, lag 1-4 weeks.
  - The late fraction f is in {0 (measured), 0.001, 0.01, 0.065 (the worst rate ever measured, under the old key), 0.20 (stress, not gated)}.
  - Two worlds: **random** (an honest rerun from the same mixture) and **selective** (nulls with p ~ U(0, 0.05), an operator re-running exactly the cells that will door-pass on noise).
  - Five policies over the same draws: NEXT (as specified), NEXT_AB (as built), REFUSE, REOPEN and OWN.
  - Runs, file sha256 in the artifact:

| Run | Result | Exit |
|---|---|---|
| Fixed seed 20261117 | GREEN | 0 |
| Fresh seed 20261118 | GREEN | 0 |
| `--plant-own-family` | RED, 12 breaches | 1 |
| `--plant-reopen` | RED, 12 breaches | 1 |

| f (gated) | NEXT FDR, random / selective, pi 0.02 | REFUSE FDR | REOPEN retractions/yr (pi 0.10, random) | OWN late-family FDR (random, pi 0.02) | power lost by REFUSE (pi 0.02, random) |
|---|---|---|---|---|---|
| 0 | 0.0071 / 0.0074 | same | 0 | none | 0 |
| 0.001 | 0.0069 / 0.0072 | 0.0069 / 0.0069 | 0.36 | 0.726 | 0.000 |
| 0.01 | 0.0070 / 0.0078 | 0.0070 / 0.0068 | 3.16 | 0.722 | 0.003 |
| 0.065 | 0.0077 / 0.0148 | 0.0077 / 0.0074 | 9.52 | 0.709 | 0.019 |
| 0.20 (stress) | 0.0072 / 0.0280 | 0.0075 / 0.0072 | 18.65 | 0.718 | 0.050 |

- **What the MC shows.**
  - OWN is the uncounted-trials failure: m = 1 is the per-test level. In the selective world every late discovery under OWN is false.
  - REOPEN breaks "the closed decision stands": it retracts promotions that readers may already have acted on.
  - NEXT and REFUSE both control FDR at every f, gated or stress. The fresh seed's maximum at a gated f is 0.0141.
  - In the selective world every late discovery NEXT admits is false (late FDR 1.000). BHY dilution keeps the count small (36 late discoveries over 200 reps x 26 weeks at f 0.01), but none is real. REFUSE admits none.
  - REFUSE costs power only if honest reruns carry real edges. At the measured f = 0 that cost is 0.
- **Break-test (the seven items) of the two survivors.**
  - **Reused holdout.** Where the cell was already judged, a past rerun is a second look at it. REFUSE gives that look no family to pass in; NEXT gives it a new family. Whether `_prior_cell_reads` stops such a rerun before it judges is NOT verified here.
  - **Hindsight labels.** Under NEXT, the rerun is chosen after the operator has seen the week's results (the selective world). REFUSE is immune.
  - **Small N per cell.** Not engaged.
  - **Uncounted trials.** NEXT as built drops late failures (CL-759). NEXT as specified counts every late row. REFUSE counts no late row in m, and none can be a discovery, so leaving them out cannot raise FDR. The subset excluded is chosen by lateness, which in the random world does not depend on p.
  - **Cost differences.** None; FDR control does not touch costs.
  - **Settled ruling re-opened.** None. Both options keep f5c169cc's procedure, level and weekly family; REOPEN would contradict "the closed decision stands".
  - **Existing module duplicated.** None; both are a branch inside `close_due`.
- **Agreement:**
  - The code (a late pending row joins NEXT, a late failure is dropped), the vault (f5c169cc rules weekly BHY at q 0.05 and says nothing on late rows) and the research (online FDR places a test at its arrival, which favours NEXT; the asynchronous paper warns that a chosen rerun is a dependent test, which favours REFUSE) **agree on rejecting OWN and REOPEN**.
  - **They disagree on NEXT against REFUSE.** The disagreement is about whether a past rerun is an honest new test or a chosen one, and the stores cannot tell the two apart (no late row has ever occurred).
  - Under indistinguishable states, the estate's rule is to hold the conservative side.
- **Recommendation for the one ask: REFUSE.** A row judged into a closed week is written to failures with `batch_control.decision` `refused_late` and counted in no m. A real edge it carried is judged again in its own live week by the daemon, which re-keys every cell by its newest bar.
  - This moots CL-759's NEXT-only defect. CL-759 is then fixed by stating the excluded set and pinning it with a test.
  - **Break-test of the recommendation itself:** at a measured f = 0 it changes nothing today. It is wrong if one-shot past reruns become a normal way to judge (f > 0 and honest). The figure to watch is the `run_start` lines without `--continuous` in `bg_events.jsonl`, and the MC above prices the power cost at each f.

*Dated correction, 2026-11-17 (session A3), to the addition above: its order was wrong, and its pre-registration cannot be proven.*

- **The order.** That addition simulated first and break-tested only the two survivors afterwards. It did no research at the breaks and had no refinement step. Hussain's four-step method, relayed by amos-assistant, runs in this order:
  1. break-test EACH option alone;
  2. research at each break;
  3. refine;
  4. only then pre-register and simulate the refined set.
- **Skipped step (drill step 23):** steps 1-3 of that method, and the feedback memory "Break-test, brainstorm, then simulate" (2026-11-14), which already said so.
- **Its pre-registration** is not provable. The first run's artifact hash, d81037fd, matches the committed script, so the gates did not change after the first run. But the timestamps are self-attested scratchpad mtimes, and no hash was on the record before that run.
- **What stands.** Its measurements stand: late rate 0, 0 overlaps, and CL-759. Its recommendation is WITHDRAWN until the redo below is complete.

*Dated addition, 2026-11-17 (session A3), FOUR-STEP REDO of provisional (b).*

**Step 1, break-test each option alone (the seven items, plus how it works mechanically).**

- **NEXT (as specified: a late row joins the earliest week now closing, counted once).**
  - **Breaks on hindsight.** A past rerun is run by hand, after the operator has seen results. The rerun can be CHOSEN because related looks were promising. Its p is then not uniform under the null, given that it was selected. BHY's guarantee holds for valid p-values in a family fixed in advance, and a chosen rerun is neither.
  - **Breaks on uncounted trials, as built (CL-759).** Late failures are counted in no m, so a late row's inclusion depends on its p. This is fixable: count every late row.
  - Reused holdout: the cell's earlier judgements are counted by `_prior_cell_reads` (the deflation reads every prior judgement), so no break.
  - No break on small N, cost, a settled ruling or a duplicated module.
- **REFUSE (never a discovery, counted in no m).**
  - **Breaks on power.** An honest rerun that found a real edge is thrown away.
  - Hindsight: immune, because a chosen rerun can never pass.
  - Uncounted trials: refused rows sit outside every m, but none can be a discovery, so FDR cannot rise. The excluded set is chosen by lateness, not by p.
  - A refused row is still written to failures, so `_prior_cell_reads` counts it as a read. That raises the deflation on the cell's later judgements, which is correct, because it was a look.
- **OWN (a late row is its own family).**
  - **Breaks on uncounted trials.** m = 1 makes the late row's test the per-test 5%, with no multiplicity control at all.
- **REOPEN (re-control the closed week with the late row added).**
  - **Breaks on a settled design.** "The closed decision stands" (the batch_control docstring), and readers act on promotions within the week: paper intake, the holdout discipline, reports.
  - BH step-up is not monotone in its family, so adding a p can SHRINK the rejection set, and that retracts promotions.
- **Other options considered:**
  - **(i) Bonferroni for the late row inside the next week.** This is the special case w = 1/m of WNEXT below, so it is not separate.
  - **(ii) Refuse only hand-runs.** Every late row is a hand-run (measured), so this is identical to REFUSE.

**Step 2, research at each break (grades A/B/C/E per addendum 411).**

- **NEXT's hindsight break.**
  - Zrnic, Ramdas & Jordan (2021, JMLR 22(33):1-39), A: tests whose outcomes depend on others still running need "conflict sets", and relocating the test does not remove the dependence.
  - Genovese, Roeder & Wasserman (2006, Biometrika 93(3):509-524, doi 10.1093/biomet/93.3.509), A: p-value WEIGHTS keep FDR control when they are fixed in advance and average at most 1. A poorly chosen weight costs only a little power if it is not extreme. So a suspect class of tests can be DOWN-weighted in advance instead of excluded.
  - Blanchard & Roquain (2008, EJS 2:963-992, doi 10.1214/08-EJS180), A: the weighted step-up is valid under UNSPECIFIED dependence. This is the BHY setting ruled here, so weighting is compatible with f5c169cc.
- **REFUSE's power break.** The cell is not lost; the live loop judges it again. `_prior_cell_reads` shows re-judging is normal: 897 of 3,199 cells had been judged more than once, measured 2026-10-08. So the power question becomes "does a guaranteed, fresh re-judgement recover what REFUSE throws away?" That is a QUARANTINE.
- **OWN's break.** Javanmard & Montanari (2018, Ann. Statist. 46(2):526-554), A: a STREAM of tests arriving over time controls FDR as one online family with alpha-wealth (LORD). Ramdas, Yang, Wainwright & Jordan (2017, NeurIPS, "Online control of the FDR with decaying memory"), A: LORD++, the standard version. The guarantee needs valid, independent null p-values, so a chosen rerun breaks it too, but only within the late family's own budget.
- **REOPEN's break.** Benjamini & Hochberg (1995), A, procedure (1): the step-up's threshold depends on m and on the whole p-vector, so the rejection set is not monotone when a test is added. A "reopen without retraction" (keep the old promotions, add the late ones) does not produce a BH rejection set, so its FDR guarantee is lost. **REOPEN has no honest refinement and is dropped.**

**Step 3, refine.** The refined set, each with what it fixes:

- **NEXT_FIXED.** NEXT, counting late failures too, which closes CL-759. It does not fix the hindsight break.
- **REFUSE**, as above.
- **QUARANTINE (new).** REFUSE, plus one fresh re-judgement of the same cell, which enters the next live week's family as an ordinary on-time row. The late result itself is never evidence. Answers REFUSE's power break.
- **WNEXT (new).** NEXT_FIXED with the late row's p-value weighted w = 0.2 under weighted BHY. A late row needs p below a fifth of an on-time row's bar. Answers NEXT's hindsight break by down-weighting rather than excluding (Genovese et al.; Blanchard & Roquain).
- **OWN_LORD (new).** Every late row, across all weeks, forms ONE online family under LORD++ at q 0.05. Answers OWN's uncounted-trials break: the late stream gets its own budget, not a fresh 5% per row.
- **Dropped:** OWN (m = 1) and REOPEN. Both stay in the simulation as RED plants.

**Step 4, pre-registration.**

- The script is `scripts/mc_cl697_late_row_refined.py`, sha256 `d0aefee5416391245bd170f0cf20bc100fe55d0b27f512e3840d061ebff4b0a5`.
- It is committed in THIS commit BEFORE its first run. Its docstring fixes the gates and the decision rule:
  - **Decision rule:** among the options GREEN on every gate, take the fewest late false discoveries in the selective world; ties are broken by power at f 0.065.
- Seeds: fixed 20261119, fresh 20261120. The world is unchanged from the earlier script.
- The results follow in a separate, later addition.

*Dated addition, 2026-11-17 (session A3), FOUR-STEP REDO, step 4 RESULTS. These come from the script pre-registered in c7f369a6 (committed 11:32:58Z); the first run started 11:33:11Z.*

- **Provenance.** Both artifacts carry `script_sha256` d0aefee5..., the hash committed before the first run:
  - `artifacts/mc_cl697_late_row_refined.json`: fixed seed 20261119.
  - `artifacts/mc_cl697_late_row_refined_fresh.json`: fresh seed 20261120.
- **Runs:**

| Run | Result | Exit |
|---|---|---|
| Fixed seed | GREEN | 0 |
| Fresh seed | GREEN | 0 |
| `--plant-own` | RED, 12 breaches; late-family FDR 0.45-0.71 at random, pi 0.02 | 1 |
| `--plant-reopen` | RED, 12 breaches; 11-403 retractions over 200 runs | 1 |

| Option | Max weekly FDR at a gated f, random / selective (fixed; fresh) | Selective late FALSE discoveries, summed over gated f and pi (fixed; fresh) | Power, random, pi 0.02, at f 0.065 / 0.20 (fixed) |
|---|---|---|---|
| NEXT_FIXED | 0.0070 / 0.0139; 0.0069 / 0.0140 | 1,924; 1,997 | 0.369 / 0.363 |
| REFUSE | 0.0070 / 0.0073; 0.0068 / 0.0078 | 0; 0 | 0.351 / 0.311 |
| **QUARANTINE** | 0.0070 / 0.0073; 0.0068 / 0.0078 | **0; 0** | **0.367 / 0.360** |
| WNEXT (w 0.2) | 0.0070 / 0.0077; 0.0068 / 0.0079 | 393; 389 | 0.360 / 0.337 |
| OWN_LORD | (its own late family) | 150; 165 | 0.369 / 0.367 |

- OWN_LORD's late-family FDR across a run is at most 0.014 in the random world, which passes its gate. In the selective world it is 0.04-0.19. That world was reported and not gated, but it shows the online budget does not hold against chosen reruns.
- **The pre-registered decision rule chooses QUARANTINE on both seeds.**
  - Rule 1, the fewest selective late false discoveries: REFUSE and QUARANTINE tie at 0.
  - Rule 2, the higher power at f 0.065: QUARANTINE, 0.367 against 0.351 (fresh seed 0.363 against 0.346).
  - QUARANTINE recovers nearly all of the power REFUSE loses: 0.360 against NEXT_FIXED's 0.363 at the stress f 0.20. It admits no chosen-rerun false discovery.
- **Scenario-coverage check against the research.**
  - (a) A chosen rerun (Zrnic et al. 2021): covered. The late result is never evidence, so 0 false discoveries.
  - (b) An honest rerun carrying a real edge (the REFUSE break): covered. The fresh re-judgement recovers it.
  - (c) Down-weighting, where Genovese et al. would favour WNEXT: dominated. Its 389-393 selective false discoveries were all admitted at weight 0.2, and its power is lower.
  - (d) An online late stream (LORD): dominated on the selective world.
  - **Not covered, carried as the known gap:** the MC draws the re-judgement's p independently of the late look. On the live loop a re-judgement of the same cell reads OVERLAPPING data, a later window of the same series, so the two looks are positively correlated. What covers it in part: `_prior_cell_reads` counts the late look as a prior read, so the re-judgement is deflated for it. That partial cover is a code fact; that it is enough is NOT measured.
- **The seven items, QUARANTINE alone.**
  - **Reused holdout.** The late look is counted as a read and deflates the re-judgement, but the overlap gap above stands.
  - **Hindsight labels.** Immune: the chosen result is never evidence.
  - **Small N per cell.** Not engaged.
  - **Uncounted trials.** The late row sits outside every m and can never be a discovery. The re-judgement is counted in its own week's m.
  - **Cost differences.** None.
  - **Settled ruling re-opened.** None: weekly BHY at q 0.05 is unchanged, and the closed decision stands.
  - **Existing module duplicated.** None, BUT the live loop may already re-judge the cell on its own, since continuous mode re-keys cells by their newest bar. **The build must check whether that natural re-judgement of the same candidate exists. If it does, QUARANTINE is REFUSE plus a recorded link from the late row to the cell's next live judgement, not a new scheduler.**
- **Agreement.**
  - The code, the vault and the research now agree on rejecting OWN and REOPEN.
  - The simulation separates the survivors: QUARANTINE matches REFUSE on safety and NEXT on power.
  - The remaining disagreement is the overlap gap, which only a measurement on the stores can settle. It is named as the first item of the build.
- **The ask (to amos-assistant):** QUARANTINE.
  1. A judgement dated into a closed week is refused, never a pass, counted in no m, and recorded with `refused_late`.
  2. The cell's next live judgement is its only route to a pass, linked to the refused row and deflated for it.
  3. CL-759 becomes moot under this rule, and a test pins it.
  4. Unchanged: weekly BHY at q 0.05, and the closed decision stands.

*Dated addition, 2026-11-17 (session A3), CONDITION (b) MEASURED: the basket's net power after each member's own fee, on the cost registry (ruling f5c169cc, condition b).*

- **Pre-registration.** `scripts/mc_cl697_basket_net_cost.py` was committed BEFORE its first run, smoke included: 1b8c545f (sha256 1846322b…5d87). One construction fix after the smoke, before any full run: `--quick`'s edge pool 60 -> 80 (a pi 0.10 batch draws 61 edges without replacement), commit 512f533b (sha256 683bf7d5…f1ff). The full sizes, gates, plants and decision rule are unchanged. The artifact `artifacts/mc_cl697_basket_net_cost.json` (sha256 d14a568f…7067) carries the script sha 683bf7d5.
- **What a member pays** (derived from data: `cell_cost.registry_cost` at USD 5,000/B, default registry as of 2026-11-17, US names at the last cached close; median per group; DOL.TO, IMO.TO, STN.TO, TIH.TO unpriced and left out):

  | Group | B=1 | 2 | 3 | 4 | 5 | 7 | 10 (bps round trip per member) |
  |---|---|---|---|---|---|---|---|
  | us_equity (29) | 21.2 | 22.6 | 24.0 | 25.4 | 26.8 | 29.6 | 33.8 |
  | other_equity | 64.9 | 71.0 | 80.5 | 86.5 | 91.9 | 110.2 | 138.6 |
  | fx (4) | 14.7 | 22.7 | 30.7 | 38.7 | 46.7 | 62.7 | 86.7 |
  | commodity (1) | 17.5 | 25.5 | 33.5 | 41.5 | 49.5 | 65.5 | 89.5 |
  | crypto (2) | 180.0 | flat | | | | | 180.0 |

- **How often it is paid** (derived from data: the live judge's own `cost_speed_limit` door, tau = SR drag a year per unit round trip, over 843 daily rows of `bg_failures.jsonl` and `bg_passes.jsonl`, sorted-values sha 5ecc5c09): p50 55.71, p90 106.72. So at p50 a single US name loses 0.12 SR a year to its fee, at B=4 0.14; an fx member 0.08 at B=1 and 0.22 at B=4; other equities 0.36 and 0.48; crypto 1.00 at every B.
- **Runs.**

  | Run | G1 gross B* (rho .1 / .2; parent 4 / 4) | G2 | G3 | exit |
  |---|---|---|---|---|
  | fixed 20261117 | 3 / 4 | holds | holds | 0 GREEN |
  | fresh 20261118 | 3 / 4 | holds | holds | 0 GREEN |
  | `--plant-full-notional` | 3 / 4 | **RED**, 4 groups flat in B | holds | 1 (RED, as planted) |
  | `--plant-gross` | 3 / 5 | holds | **RED**, 5 groups | 1 (RED, as planted) |

- **The pre-registered verdict (tau p50, gross s 0.5, pi 0.10), identical on both seeds: NOT VIABLE for every group.** No B <= 10 reaches true pass 0.80 at either rho. The rule's own second question: a single name is also far below 0.80 net (0.00-0.09 on both seeds, against 0.15-0.16 gross at B=1), so a Sharpe-0.5 edge is lost to its fee whether or not it is basketed. A daily rule at the median turnover loses 0.08-0.12 SR a year to its fee unbasketed. **The basket still helps where the fee barely scales:** us_equity climbs to 0.715 at B=10 (rho 0.1). **Where the flat fee dominates, it does not:** fx and commodity peak at B 2-3 (0.10-0.22) and fall after, because each added member's fee grows faster than diversification gains.
- **Reported beside, deciding nothing.**
  - At gross s 0.75 (tau p50, pi 0.10): B*_net is **2 at both rho** for us_equity, fx and commodity, on both seeds. None for other_equity and crypto.
  - At tau p90 or pi 0.02, s 0.5: None everywhere.
  - The `--plant-full-notional` run is also the counterfactual of a fee that does NOT scale with the order: fx and commodity would reach 0.80 at B 5 (rho 0.1), US at 10. The per-member fee is what removes them. That run is a plant and decides nothing; it says the size of condition (b)'s effect.
- **Break-test (the seven items).**
  1. Reused holdout: unchanged from the parent; nothing new is read.
  2. Hindsight labels: none, the truth is planted.
  3. Small N: 300 edge cells per config (se about 0.023 at 0.80). The best net true pass at s 0.5 (fixed seed) is us_equity 0.715 at B=10 (rho 0.1) and 0.434 (rho 0.2); fx 0.22 at B=3 and 0.13 at B=2; commodity 0.16 and 0.10 at B 3 and 2; other_equity and crypto about 0. **us_equity at rho 0.1 is near the line**, three se short, and is the one verdict a larger B or a cheaper fee could move.
  4. Uncounted trials: the groups are the registry's priced instruments, not a chosen basket; condition (a) still governs choice.
  5. Cost differences: this IS the cost leg. Its limits: impact at USD 5,000/B is the registry's model, not a measurement; turnover per member is taken equal to the single cell's; nulls carry no fee (conservative for power).
  6. A settled ruling it re-opens: the size 4 of f5c169cc was conditional on this measurement; the condition is what is reported, not a re-ask.
  7. An existing module it duplicates: none; it imports the parent's worlds, reading and step-up, and `cell_cost.registry_cost`.
- **Against.** Frazzini, Israel & Moskowitz (2018), B, AQR sells factor funds whose viability is that paper's conclusion: real costs "an order of magnitude smaller than previous studies suggest". Its own scope (FIM 2012 p.12) is a large liquidity-providing arbitrageur, and Chen & Velikov (2023), A, reply that limit orders carry adverse selection; neither moves a small taker account's per-order minimum. Quoted via `research/F10-literature-leg.md`; not re-read this session. Novy-Marx & Velikov (2016), A, supports charging by turnover, which is the door's formula used here.
- **Agreement:** code (the live door's tau and the registry's fee at N/B), the ruling (size 4 from gross worlds) and the research (costs scale with turnover; per-order minimums bite at small size) agree that the gross size does not survive fees at s 0.5. Where they disagree is the cause: the gross research treats breadth as free, and the registry shows it is nearly free for US names (+4 bps at B=4) and not for fx or commodity (x2.6 at B=4), so the lane's worth is per group, never pooled.
- **The ask (one, to amos-assistant).** Condition (b) reads NOT VIABLE at the ruled edge size for every group, and it is the fee structure, not the lane. Recommendation: do not adopt 4; adopt **B = 2** for us_equity, fx and commodity (net power 0.80 for a gross 0.75 edge, both seeds), and no basket for other_equity and crypto at the creation notional. A larger basket notional (fees amortize) is named and not measured. Nothing in the judge changes until he rules.

*Dated addition, 2026-11-17 (session A3), THE REPLACEMENT SIZE, step 1 of four: each option break-tested ALONE (amos-assistant, 2026-11-17: "break-test B=2, B=3, none, and a larger notional each on its own, research, refine, then pre-register a rule that decides and simulate"). The B=2 recommendation of the addition above is WITHDRAWN as an ask: it rested on the s 0.75 arm, which that run's rule says decides nothing.*

Measured on this tree, 2026-11-17 (derived from data):
- **Group sizes, tradeable.** The registry prices 29 US names, 10 other equities, 4 fx crosses, 1 commodity (XAUUSD) and 2 crypto. Of the fx crosses, CHFSGD and MXNZAR are RESEARCH-ONLY (register G26, addendum 488: they do not exist at IBKR). So **2 tradeable fx (EURUSD, CHFZAR) and 1 commodity**.
- **Correlation**, daily close-to-close, weekdays 2021-11-17 to 2026-11-17, from the live cache. These are price correlations, an upper proxy for a timing rule's return correlation (the rule is out of the market part of the time, an a priori argument, grade E):
  - US pairs (406): p25 0.16, p50 0.26, p75 0.37. The median is ABOVE the ruling's upper rho of 0.2.
  - Other equities (36): p50 0.15.
  - EURUSD-CHFZAR (1,303 days): -0.02.
  - The 4-cross fx median of 0.001 is not usable: MXNZAR's daily sd is 19% because of its known 1000x unit step on 2025-05-02 (ledger addendum ~94979, CL-308 leftovers). It is not a new fault.
- **Single-name net power** (the arm `none`; fixed seed, tau p50, pi 0.10, rho 0.1 / 0.2):
  - gross s 0.75: US 0.53 / 0.53, fx 0.66 / 0.56, commodity 0.48 / 0.57, other equities 0.01 / 0.04.
  - gross s 0.5: 0.00-0.09 everywhere.

| Option | Breaks (each found on the stores, not by simulation) |
|---|---|
| **B = 2** | **Commodity: no 2-member basket exists** (1 tradeable). fx: exactly one basket exists (EURUSD+CHFZAR), so condition (a) is met trivially, but the batch counts one fx basket a week at most. US: the measured median rho of 0.26 lies outside the rho grid the size was set on. It rests on the s 0.75 arm. |
| **B = 3** | **fx and commodity impossible** (2 and 1 tradeable). US only: rho 0.26 is again outside the grid. The fee rises 21.2 to 24.0 bps per member, which is small. |
| **none (B = 1)** | Gives up breadth, the gap CL-697 exists to close. At s 0.5 it detects 0-9% net, and at s 0.75 only 48-66%. It re-opens nothing and costs nothing. |
| **larger notional** (each member at USD 5,000, basket B x 5,000) | **Re-opens a ratified ruling:** the creation notional sits inside the ratified framework's new-cell band (USD ~680-6,550, `cell_cost.py`'s R1 block), and a basket of B x 5,000 leaves it from B = 2. It cannot be made honest inside a build; at most it can be measured and named, never chosen here (seven-item check, item 6). |

Carried from earlier sections: item 4 (a basket chosen after returns is an uncounted trial) and item 5 (cost) stand for every option. Item 1 (a reused holdout) is unchanged.

**What step 1 changes for the simulation** (step 3, refine):
- the options become PER GROUP and bounded by the tradeable count: US B in {1, 2, 3, 4, 5, 7, 10}; fx B in {1, 2}; commodity, other equities and crypto B = 1 only;
- US worlds need rho 0.3 (the measured p75 is 0.37), and fx worlds rho 0.0;
- the deciding quantity must not lean on one chosen edge size. The next pre-registration decides on the smallest gross Sharpe each option makes findable at 0.80, not on power at a single s;
- larger notional is simulated as a reported arm that cannot be chosen.

*Dated addition, 2026-11-17 (session A3), THE REPLACEMENT SIZE, step 4: the pre-registered decision run.* The script `scripts/mc_cl697_basket_size_decide.py` was committed before its first run, smoke included: 18a2471d (sha256 bf3866d6…9766). Its artifact `artifacts/mc_cl697_basket_size_decide.json` cites `prereg_commit` 18a2471d, and the fresh seed's artifact (written to the scratchpad) does too. No construction change was made after the smoke.

- **Runs:**
  - fixed seed 20261117 GREEN (exit 0);
  - fresh seed 20261118 GREEN (exit 0);
  - `--plant-full-notional` RED (G2: us_equity and fx fees flat in B);
  - `--plant-untradeable` RED (G3: 4 fx admitted, want 2).
  - G1 held: with no fee, US MDS80 at rho 0.3 falls 0.8, 0.7, 0.6, 0.6, 0.6, 0.5, 0.5 for B = 1, 2, 3, 4, 5, 7, 10.
- **MDS80, the smallest gross Sharpe findable at 0.80 net** (WFR/BHY, pi 0.10, deciding rho), fixed seed / fresh seed:

  | Group (rho) | B=1 | 2 | 3 | 4 | 5 | 7 | 10 | Decided |
  |---|---|---|---|---|---|---|---|---|
  | us_equity (0.3) | 0.9 / 1.0 | 0.8 / 0.8 | 0.8 / 0.8 | **0.7 / 0.7** | 0.7 | 0.7 | 0.7 | **B = 4** (tie to the smaller) |
  | fx (0.1) | 0.9 / 0.9 | **0.7 / 0.7** | — | — | — | — | — | **B = 2** (EURUSD + CHFZAR) |
  | commodity (0.1) | 0.9 / 1.0 | — | | | | | | **B = 1** (no basket exists) |
  | other_equity (0.1) | 1.2 / 1.2 | — | | | | | | **B = 1** |
  | crypto (0.1) | none <= 1.2 | — | | | | | | **no lane** at 180 bps |

- **Reading.**
  - The ruled 4 HOLDS for US names under the s-free criterion, at the measured, higher correlation. A basket of 4 makes a gross 0.7 edge findable where a single name needs 0.9-1.0. Beyond 4, the fee eats what diversification adds, at this grid's resolution.
  - fx can basket only its 2 tradeable crosses, and that basket lowers the findable edge from 0.9 to 0.7.
  - The larger-notional arm (reported, it cannot be chosen) moves no decided MDS80 by more than one grid step (US B=3: 0.8 to 0.7; fx at rho 0: 0.7 to 0.6). Leaving the ratified band buys little at this resolution.
- **Seven items, on this run.**
  1. Holdout: unchanged.
  2. Labels: planted.
  3. Small N: 300 edge cells per config, and the grid step of 0.1 is the resolution of every MDS80 figure (stated in the docstring).
  4. Trials: fx's basket is the only one possible, so condition (a) is met; US needs condition (a)'s stated rule before returns.
  5. Cost: this run's subject.
  6. Ruling re-opened: none. The US 4 is the ruled size; the per-group sizes refine it where it cannot exist or does not survive.
  7. Duplication: none; it imports the parent's worlds and the net-cost pricing.
- **Agreement:** the code (fees at N/B, the door's tau), the ruling (4) and the research (breadth helps until the per-order fee outgrows it) agree for US. They disagree for the groups where the ruled 4 cannot exist (fx 2 tradeable, commodity 1) or detects nothing (crypto), and the reason is the tradeable universe, not the statistics.
- **The ask (one, to amos-assistant):** CL-697's basket per group:
  - US equities 4 (as ruled);
  - fx 2 (EURUSD + CHFZAR, the only tradeable pair);
  - no basket for commodity and other non-US equities (single names stand);
  - no lane for crypto at the creation notional.
  - Condition (a) is still owed for US: which 4 names, by a rule stated before returns.

*Dated correction, 2026-11-17 (session A3), to the two US figures above (the condition (b) run 9a1af1a0 and the size run 8464447c).* Their "us_equity" group was every US name the registry prices: 29 of them. Only **10** of those can be basket members:
- 18 are not in `config/instrument_universe.yaml` at all;
- SPY's universe row reads `FAIL-as-fund` (Sharia screening, S13).

The 10 eligible names (in the universe, screening PASS, registry-priced): AAPL, MSFT, AMD, AVGO, LRCX, COST, TJX, LIN, CAT, DE. Their median member fee is 17.5 / 21.7 bps at B = 1 / 4, against the 21.2 / 25.4 those runs charged. So both runs over-charged US by about 4 bps a round trip, which is conservative for power. The decided US 4 can only hold or improve under the lower fee; it is not re-run here, and the condition (a) run below prices the actual chosen members.

*Dated addition, 2026-11-17 (session A3), CONDITION (a): which 4 US names, by a rule stated before any returns are seen. Steps 1-3 of four (amos-assistant: "Start condition (a)'s pre-registration ... Do not build until he answers").*

**Inputs that are not the rule's returns**, measured on this tree:
- each name's sector and listing date (`instrument_universe.yaml`);
- its registry fee at N/4 = USD 1,250, as of 2026-11-17.

Price correlation (daily, 2021-11-17 to 2026-11-17) is used ONLY to score the rules below, never inside a rule. Same-sector pairs have median 0.56 (n 5), cross-sector pairs 0.29 (n 40). Over all 210 possible 4-sets the mean pairwise rho is p10 0.283 / p50 0.332 / p90 0.402.

**Step 1, each candidate rule alone:**

| Rule | Set today | Mean rho | Breaks |
|---|---|---|---|
| A lowest fee at N/4 | AMD, LIN, COST, DE | 0.269 | The fee of a per-share schedule depends on the last share price, and a high price is a past winner. That is a characteristic marginally tied to returns, the Lo & MacKinlay channel. Measured: ranking at a FIXED USD 100 price gives the same 4. |
| B one per sector, lowest fee within, 4 lowest | AMD, LIN, COST, DE (= A today) | 0.269 | Sector labels are static (not point-in-time). A and B differ only on a day when two cheapest names share a sector; B guards against it. |
| C longest history, fee tie-break | AMD, MSFT, COST, DE | 0.267 | Seven names tie at 1990-01-02, so the tie-break IS the rule. Longest-listed survivors are the most survivorship-selected (Brown et al. 1992). |
| D minimum correlation | AVGO, COST, DE, TJX | 0.256 | Uses price returns over spans the cells' holdouts read, and an optimiser on estimated correlations loses to naive choice out of sample (DeMiguel et al. 2009). REFUSED by the condition itself. |
| E fixed-seed random | COST, LRCX, MSFT, AMD | 0.393 | Honest, but it ignores fees (LRCX 60 bps) and sectors (2 semis). Its rho sits at the p90 of all sets. |
| F every disjoint basket | 2 baskets of 4 from 10 | — | m grows by 2 per week for one rule, and the partition is itself a choice. |

All rules share one carried break: the 10 are current survivors (CL-481's survivorship; Bessembinder 2018 in section 2's table). Condition (a) cannot fix that, and it is named, not hidden.

**Step 2, research (fetched 2026-11-17, graded):**

| Source | Grade | Read | What it says for this choice |
|---|---|---|---|
| Lo & MacKinlay (1990), *RFS* 3(3) 431-467, "Data-Snooping Biases in Tests of Financial Asset Pricing Models" | A | Abstract, from the author's page (web.mit.edu/~alo): "Tests of financial asset pricing models may yield misleading inferences when properties of the data are used to construct the test statistics ... portfolios are constructed by sorting some empirically motivated characteristic"; the NBER version adds that even a marginally correlated characteristic can make a 5% test "reject with probability one under the null" | Any sort input tied to returns is a snoop. That is why D is refused, and why A/B rank at a fixed price. |
| Brown, Goetzmann, Ibbotson & Ross (1992), *RFS* 5(4) 553-580, "Survivorship Bias in Performance Studies" | A | Abstract opening, RePEc: "Recent evidence suggests that past mutual fund performance predicts future performance"; the rest (paraphrased by the fetch tool, not quoted) shows survivorship truncation can create that appearance | Against C; and the carried break above. |
| DeMiguel, Garlappi & Uppal (2009), *RFS* 22(5) 1915-1953, "Optimal Versus Naive Diversification" | A | Abstract, RePEc: "the gain from optimal diversification is more than offset by estimation error"; none of 14 models is "consistently better than the 1-N rule" | **Argues the other way** against any optimised selection (D), and FOR a simple stated rule with equal weights. |

**Step 3, refined rule (R-a), stated before any returns:**
- **Eligible:** US names in `instrument_universe.yaml` with a screening PASS, priced by the cost registry on the decision date.
- **Rank** each by its registry ALL-IN round trip at USD 1,250 with the share price FIXED at USD 100 (chosen a priori, to cut the price-path channel).
- **Keep** the cheapest name per sector; the basket is the 4 cheapest of those, ties broken by symbol. Equal weight.
- **Re-application:** only when the eligible set changes (a registration, a screening change), never on returns. Every re-application is a new basket trial, counted in m.
- **Today it gives AMD, LIN, COST, DE** (mean rho 0.269; median fee at N/4 20.05 bps at their own prices: AMD 18.1, LIN 19.6, COST 20.5, DE 20.8).

Step 4 (pre-registered simulation) follows. It measures what condition (a) protects against: the null false pass of a basket chosen on returns, against R-a's, in planted worlds.

*Dated addition, 2026-11-17 (session A3), CONDITION (a), step 4: the pre-registered selection run.*
- **Record.** `scripts/mc_cl697_basket_selection.py` was pre-registered at 6d060edf, with its frozen correlation input `artifacts/mc_cl697_basket_selection_rho10.json` (45 pairs, mean 0.3416).
- **One construction correction after the smoke, before any full run (04d27019).** Per-cell RAW true pass saturated at 1.000 for every rule and could not decide, so the measure became the ruled batch control: BHY q 0.05, m 613, pi 0.10, each rule's own nulls. Rules, sets, gates, plant and decision rule were unchanged.
- **Artifact.** `artifacts/mc_cl697_basket_selection.json` cites prereg_commit 6d060edf.

| Run | RA (AMD LIN COST DE) null FP / net TP | C null / TP | E null / TP | SNOOP null / TP | Chosen | exit |
|---|---|---|---|---|---|---|
| fixed 20261117 | 0.0500 / 0.961 | 0.0500 / 0.942 | 0.0530 / 0.905 | **0.1760** / 0.992 | RA | 0 GREEN |
| fresh 20261118 | 0.0475 / 0.945 | 0.0490 / 0.943 | 0.0495 / 0.907 | **0.1613** / 0.984 | RA | 0 GREEN |
| `--plant-snoop` | **0.1760** (G1 RED) | | | | | 1 (RED, as planted) |

- **Band and margin.** The 99% band at 4,000 nulls is 0.0413-0.0590. The RA-C gap sits under 2 se on both seeds, so the pre-registered tie-break went to the lower fee: RA at 20.05 bps against C at 20.65.
- **E** (random, two semis) loses about 0.04-0.05 of true pass to its higher correlation.
- **SNOOP**, a basket chosen on development returns, passes nulls at 0.16-0.18, more than three times the 5% rate. Its 0.98-0.99 "true pass" is that same inflation, not power. **This is the measured size of what condition (a) closes**, Lo & MacKinlay's bias in our own worlds.
- **Agreement.**
  - Code: fees on the registry; the WFR/BHY path imported.
  - Ruling: condition (a) as stated.
  - Research: Lo & MacKinlay; DeMiguel et al. for a simple fixed rule.

  All three agree on R-a. The one disagreement is with the size run's US figures, which used all 29 registered names. It is corrected above and was conservative.
- **The ask (one, to amos-assistant).** Condition (a)'s rule is R-a, stated before returns:
  - eligible = universe US names with a screening PASS and a registry price;
  - rank by registry round trip at USD 1,250 with the share price fixed at USD 100;
  - cheapest per sector, then the 4 cheapest;
  - re-applied only when eligibility changes, each re-application counted in m.

  Today that is AMD, LIN, COST, DE.

*Dated addition, 2026-11-17 (session A3), THE US SIZE, REDONE AFTER IT WAS SENT BACK (Hussain "yes" to amos-assistant's send-back, 2026-11-17). Step 2: research on basket size against correlated members, fetched and quoted this session.* The size run 8464447c had no fetched source of its own; it leaned on section 6's table.

| Source | Grade | Read, and quoted | What it says for the size |
|---|---|---|---|
| CFA Institute, "Technical Appendix to Analysis of Active Portfolio Management" (curriculum reading, 2015 PDF, cfainstitute.org), p.3, eq. A14 | B. CFA Institute sells the CFA programme this reading belongs to; it is a textbook restatement of Grinold & Kahn, not new evidence | Fetched; text extracted from the PDF: "A slightly more complex case is the constant correlation model of Elton and Gruber (1973), where all the off-diagonal elements of the correlation matrix are the same value, ρ." Under it, breadth in A8 is (A14, N over 1 plus N-1 times rho), "so that for positive values of ρ, breadth is lower than the number of assets." | Breadth B/(1+(B-1)rho) saturates at 1/rho: at rho 0.27 four members give an effective 2.2, at 0.56 (two semis) only 1.5. **The size must be set at the correlation of the members the rule actually picks, not a universe median.** |
| Statman (1987), *JFQA* 22(3) 353-363, "How Many Stocks Make a Diversified Portfolio?" | A | Abstract, RePEc: "a well-diversified portfolio of randomly chosen stocks must include at least 30 stocks for a borrowing investor and 40 stocks for a lending investor. This contradicts the widely accepted notion that the benefits of diversification are virtually exhausted when a portfolio contains approximately 10 stocks." | **Argues the other way:** more members than ten, not four. Its frame is risk reduction against a low-cost index fund, with smaller portfolios charged no trading cost (the search's secondary reading; not re-verified in the paper body), so it does not price a per-member fee, which is our binding constraint. It bounds our claim: 4 is a detection-power optimum under OUR fees, not a diversification optimum. |
| Grinold (1989), *JPM*, the fundamental law (section 6, A) | A | Cited, not quoted, as before | The square-root breadth law the size run's worlds embody. |

*Step 3 of the US size redo: re-measured on the ELIGIBLE names, and the size rule refined.* Measured on this tree (derived from data: daily price correlation 2021-11-17 to 2026-11-17, from the frozen `artifacts/mc_cl697_basket_selection_rho10.json`; fees from `cell_cost.registry_cost` at USD 5,000/B and own share prices, as of 2026-11-17):
- **The 10 eligible names, 45 pairs:** mean 0.342, median 0.323, p75 0.410, max 0.707. The size run (8464447c) decided US at rho 0.3 from the 29-name median of 0.26. **The eligible median, 0.323, lies above that grid's top value.** The send-back's concern is measured: AMD-AVGO 0.564, AMD-LRCX 0.707, AVGO-LRCX 0.647.
- **The members R-a actually picks at each B** (cheapest per sector at the fixed USD 100 price, then the cheapest overall once the 6 sectors are used):

  | B | Members | Mean pairwise rho | Median member fee at N/B (bps) |
  |---|---|---|---|
  | 1 | AMD | — | 13.9 |
  | 2 | + LIN | 0.272 | 16.0 |
  | 3 | + COST | 0.285 | 18.2 |
  | 4 | + DE | **0.269** | 20.0 |
  | 5 | + MSFT | 0.289 | 21.9 |
  | 6 | + TJX | 0.300 | (measured by the run) |
  | 7 | + AAPL | **0.329** | (measured by the run) |
  | 10 | + AVGO, CAT, LRCX | **0.342** | (measured by the run) |

  R-a's sector rule keeps the co-moving semis apart up to B = 6. Beyond 6 a second name per sector enters, and rho rises above the size run's 0.3.
- **Why 8464447c does not answer it, stated rather than argued around.** It modelled every B at one rho (0.3, reported at 0.2) and one fee median over 29 names. The truth is a rho and a fee that move with B, and for B 7 and 10 the rho is outside its grid. A written case would have to argue the direction of two moving inputs at once. A fresh run is cheaper and checkable.
- **The refined US size rule.** US B = the option in {1, 2, 3, 4, 5, 6, 7, 10} with the smallest MDS80 (WFR, BHY q 0.05, pi 0.10), each B read at ITS OWN R-a member set's measured mean rho and ITS OWN median member fee at N/B; ties go to the smaller B. **Stress arm, reported and deciding nothing:** each B's rho + 0.1, for a timing rule whose returns co-move more than prices do.
- fx (2) and commodity (1) are unchanged: forced by what is tradeable, not by rho.

*Step 4 of the US size redo: the pre-registered run.* `scripts/mc_cl697_us_basket_size.py` was pre-registered at a694437a, before its smoke.

**First full runs (on a694437a):**
- Fixed seed 20261117 and fresh seed 20261118: GREEN, and both chose **B = 3**. `--plant-one-rho` went RED.
- **`--plant-full-notional` was NOT SEEN** (exit 1, "GREEN — PLANT NOT SEEN"). G3 read the members' median fee, and that median rises with B whatever the pricing, because costlier members join. The gate could not see the fault it named.

**Gate correction at df915f43.** G3 now prices one member (AMD) at N/B. The decision quantity and the decision rule are unchanged. All four runs were repeated on the corrected script, and the artifact `artifacts/mc_cl697_us_basket_size.json` cites `prereg_commit` "a694437a+df915f43":
- fixed seed: GREEN, B = 3;
- fresh seed: GREEN, B = 3;
- `--plant-one-rho`: RED (6 breaches, G2);
- `--plant-full-notional`: RED (G3).

**MDS80 at each B's own members** (fixed seed / fresh seed; rho and fee as measured in step 3):

| B | rho | fee (bps) | MDS80 | pi 0.02 | stress rho + 0.1 |
|---|---|---|---|---|---|
| 1 | — | 13.9 | 0.9 / 0.9 | 1.0 | 0.9 |
| 2 | 0.272 | 16.0 | 0.8 / 0.8 | 0.8 | 0.8 |
| **3** | 0.285 | 18.2 | **0.7 / 0.7** | 0.8 | 0.7 / 0.8 |
| 4 | 0.269 | 20.0 | 0.7 / 0.7 | 0.7 | 0.7 |
| 5, 6, 7, 10 | 0.289-0.342 | 21.9-30.1 | 0.7 | 0.7-0.8 | 0.7-0.8 |

- **Reading.** On the eligible members, at their own correlation and fees, every B from 3 to 10 makes a gross 0.7 edge findable. The pre-registered tie goes to the smaller B, so **the US basket is 3, not the ruled 4.** The 4 of 8464447c came from one rho (0.3) and a 29-name fee. At the members' own inputs, B = 3 already reaches 0.7, and a fourth member buys nothing at this grid's resolution.
- **Margins, stated plainly.**
  - B = 4 is the more robust at pi 0.02 (0.7 against B = 3's 0.8).
  - Under the stress arm B = 3 holds 0.7 on the fixed seed and slips to 0.8 on the fresh one.
  - The grid step of 0.1 is the resolution, so B = 3 and B = 4 differ by less than it can show.
  - These figures decide nothing under the rule, and the ask carries them.
- **Consequence.** Condition (a)'s run (da583f48) chose the 4 names, so it is re-run at B = 3, as the send-back required. R-a at B = 3 gives AMD, LIN, COST.

*Condition (a) RE-RUN AT B = 3 (the US size redo moved 4 to 3).* `scripts/mc_cl697_basket_selection_b3.py` was pre-registered at fd5fef95, before its smoke; its artifact `artifacts/mc_cl697_basket_selection_b3.json` cites it. The worlds, measure and rule are the B = 4 run's, imported.

| Run | RA (AMD LIN COST, rho 0.285) null / TP | C (AMD COST DE, rho 0.218) | E (AVGO DE AMD) | SNOOP | Chosen | exit |
|---|---|---|---|---|---|---|
| fixed 20261117 | 0.0520 / 0.917 | 0.0510 / 0.923 | 0.0525 / 0.883 | **0.2015** / 0.987 | RA | 0 GREEN |
| fresh 20261118 | 0.0493 / 0.918 | 0.0473 / 0.917 | 0.0480 / 0.900 | **0.1857** / 0.986 | RA | 0 GREEN |
| `--plant-snoop` | **0.2015** (G1 RED) | | | | | 1 (RED, as planted) |

- **RA and C tie within 2 se on both seeds.** The pre-registered tie-break goes to the lower fee: RA at 18.17 bps against C at 19.08.
- C's lower correlation (0.218) does not buy a separable gain at B = 3. C also carries step 1's survivorship break.
- A basket chosen on returns passes nulls at 0.19-0.20.
- **The combined ask, which replaces the per-group size ask of 8464447c and the condition (a) ask of da583f48:**
  - **US basket 3, chosen by R-a: today AMD, LIN, COST.** Re-applied only when eligibility changes, each re-application counted in m.
  - fx 2 (EURUSD + CHFZAR).
  - No basket for commodity or other non-US equities.
  - No crypto lane.

*Dated addition, 2026-11-17 (session A3), THE BUILD of the ratified basket lane (ledger note c4fe9d04, Hussain "yes"): part 1 landed, part 2 mapped.*

**Part 1: 60d2fb95, `adaptive_apex/research/basket_lane.py`.**
- **What it builds:**
  - R-a selection;
  - the fixed fx pair;
  - each member's cost at N/B;
  - the common calendar;
  - the basket's net return series. Each member runs the same rule through `run_specifications.single_returns` with its own cost, and the bars are averaged.
- **The trial key carries the member set,** so a re-application that changes the set is a new trial.
- **Tests:** `tests/test_cl697_basket_lane.py`, 13 collected, 13 passed.
  - Plants: the sector step; the member-notional pricing (CL-765's mechanism); a misaligned calendar.
  - Green twins: R-a on the live universe and registry returns AMD, LIN, COST; on a common calendar with one cost, the basket equals `single_returns` to 1e-12.
- **What it does that the check does not require (R3):** it refuses a member without a cost (no default, no silent zero). It also makes a changed member set a new trial, which is c4fe9d04's counting rule.

**Part 2, the wiring: not started.** The creation loop reads ONE series per cell at these sites of `scripts/loop_background.py`, each of which must take the basket's members:
- the background sweep's net (`{inst_key: series}`, about line 2271);
- `judge_survivor`'s gross and the kill-criteria fill path (about 2467 and 2487);
- `trades_for` (about 2802);
- `run_cell_pipeline`'s toll gate, screen and pilot calls (about 3842, 3856, 4013).

Beyond those sites, one-instrument readers sit outside this file:
- the F12 station builder;
- the fill plan (`fill_convention`, one per instrument);
- the regime `labels`;
- the data gate and F29's `data` block;
- the cost block.

`InstrumentCell` (about 3562) is the seam: a basket cell needs its members' aligned series and costs, and its `sym` is the trial key. Part 2 claims `run_cell_pipeline`, `judge_survivor` and `main`. A peer holding any of them is a wait, by the claim rules.

*Dated addition, 2026-11-17 (session A3), CONDITION (b) QUARANTINE, STEP 2 REDONE as sent back (Hussain "yes", via amos-assistant): each source FETCHED this session, and the line each break rests on QUOTED.* This corrects how step 2 of c7f369a6 was recorded. Its sources were cited and paraphrased, not stated as fetched or quoted, and steps 1-3 shared the pre-registration commit, so their order is not on the record. That order cannot be recovered after the fact and is stated, not repaired.

| Source (as cited in c7f369a6) | Fetched from | Quoted | Supports what c7f369a6 says? |
|---|---|---|---|
| Zrnic, Ramdas & Jordan (2021), *JMLR* 22(33):1-39 | jmlr.org/papers/v22/19-910 (abstract); arXiv 1812.05068v2 PDF, p.3 | Abstract: tests "may be a sequential test that can start and stop at arbitrary times"; "The overlap in time and space also tends to induce dependencies among test statistics"; "a unified computational abstraction ... that we refer to as 'conflict sets'". p.3: "when computing a new test level, the algorithm 'hallucinates' the worst-case outcomes of the conflicting tests." | **Partly.** Supported: overlapping tests are dependent, and a level set while conflicting tests are unresolved must assume their worst case. **NOT in the source:** c7f369a6's "relocating the test does not remove the dependence". That is OUR inference, now marked as one. |
| Genovese, Roeder & Wasserman (2006), *Biometrika* 93(3):509-524 | academic.oup.com abstract. **Abstract only:** the author-site PDF did not download | "maintains control of the false discovery rate"; "Even if the assignment of weights is poor, power is only reduced slightly" "as long as the weights are not too large." | **Yes**, for "keeps FDR control" and "a poor weight costs a little power if not extreme". The condition "average at most 1" is NOT in the abstract; it is quoted from Blanchard & Roquain (next row). |
| Blanchard & Roquain (2008), *EJS* 2:963-992 | arXiv 0802.1406 PDF | p.3: "some classical results on step-up procedures are extended to weighted procedures (weighted-FDR and/or p-value weighting), under independence or dependence of the p-values"; p.8: "control of the FDR at level α is ensured as soon as the weight function π is chosen as a probability density" (Proposition 2.7, for the dependency condition its shape function satisfies, which section 3 shows for unspecified dependence) | **Yes**: weighted step-up under unspecified dependence (BHY's setting), with weights summing to one. |
| Javanmard & Montanari (2018), *Ann. Statist.* 46(2):526-554 | arXiv 1502.06197 abstract. **The served version is titled "On Online Control of False Discovery Rate"**; the published title is not verified from this fetch | "an ordered --possibly infinite-- sequence of null hypotheses"; the statistician decides "having access only to the previous decisions"; LOND and LORD control "FDR and mFDR in an online manner." | **Yes**: a stream of tests controlled online as one family (LORD). |
| Ramdas, Yang, Wainwright & Jordan (2017), NeurIPS | arXiv 1710.00499 PDF | Eq. (5) names "the LORD++ algorithm". Theorem 2(b): "If the p-values are independent and if {αt} is monotone, then we also have supT∈N FDR(T)≤α." | **Yes**: LORD++, and FDR control needs independent null p-values. |
| Benjamini & Hochberg (1995), *JRSS-B* 57(1):289-300 | dcscience.net PDF of the published paper, p.5 (journal p.293) | "let k be the largest i for which P(i) ≤ (i/m) q*; then reject all H(i) i = 1, 2, ..., k. (1) Theorem 1. For independent test statistics and for any configuration of false null hypotheses, the above procedure controls the FDR at q*." | **Yes**, as a derivation: the threshold involves m and the whole ordered p-vector. That the rejection set is not monotone when a test is added is OUR reading of procedure (1), not a sentence in the paper. |

**What changes.** One sentence of c7f369a6 overstated a source: Zrnic et al.'s "relocating". It was an argument within NEXT's hindsight break, which is a break of an option NOT chosen. Its other support stands: the quoted conflict-set pessimism, and the measured hindsight effect in the simulation. The choice of QUARANTINE does not rest on that sentence. QUARANTINE refuses the late judgement and routes the cell to a fresh re-judgement, and the sources that bear on it (BH's procedure; online control's need for independent nulls) are supported as quoted.

**Pre-registration c7f369a6 and results 6d27c76a stand with no re-run.**

*Dated addition, 2026-11-17 (session A3), PART 2: the re-judge list is READ (built), and the basket legs mapped and classified before any of them is built.*

**The re-judge admission (built, this tree).** 1289 left `bg_rejudge.jsonl` written and unread. The research's own break (QUARANTINE, "existing module duplicated", above) said: if the live loop already re-judges a cell on its own, QUARANTINE is a link, not a scheduler. **Measured, not assumed** (live stores `data/loop_state/bg_failures.jsonl` + `bg_passes.jsonl`, 2026-11-17, 6,488 judged rows with a `batch_id`): 1,061 of 3,964 (instrument, interval, family) cells were ever judged more than once; consecutive-judgement gaps median 2 days, p90 27, max 73; **3,156 cells were not judged in the 14 days before the newest judgement.** A natural re-judgement is not guaranteed, so the list is read:
- `batch_control.open_rejudges` names each listed cell not yet admitted; an `admitted` row consumes its entry, so each entry runs ONCE; two late looks of one cell are admitted in turn.
- `main` loads the open list after the quarantine is written; `run_cell_pipeline` runs the cell under its own key (`|rejudge-<late batch_id>`), past the continuous re-ask gate, and writes the admission when the cell RUNS (after every deferral), never when deferred.
- The judged row carries `rejudge_of`, the late batch_id it answers; it is an ordinary on-time row in its own week's m.
- **Limit:** a listed cell whose instrument is not in a sweep's queue is never admitted; it stays open and is logged each pass. A fresh look on unchanged data reads the same bars as the late look; `_prior_cell_reads` deflates it for that read (the overlap gap carried above stands).

**The basket legs.** `single_returns` is already an equal-weight multi-instrument engine, but with ONE cost; the basket's own (`basket_lane.basket_returns`) runs it per member at each member's N/B cost. Every site that reads ONE series is a leg. Each is classified: **M** = mechanical (the same quantity of the judged object, the basket's per-bar return on the common calendar, so it follows from `basket_returns` with nothing chosen); **R** = a reading choice (a single-instrument quantity with more than one honest basket form), which takes the four steps before it is built; **N** = recorded-only, read by no verdict, so it is recorded as not applicable to a basket with its reason.

| Leg (site) | Class | Basket reading |
|---|---|---|
| sweep grid net (`judge_survivor`, the variant loop) | M | `basket_returns` per params |
| gross stream (`judge_survivor`, cost 0) | M | `basket_returns` with every member cost 0 |
| toll gate, screen, pilot (`run_cell_pipeline`) | M for the returns; **R** for capture per trip | per-member trips differ; capture per trip of a basket = mean member capture (one of two readings) |
| dated, dev, held, door p, sample door, SPA, g2 | M | follow from `dated` |
| labels (date filter) | M | intersection of members' label dates (no family judged reads a label, CL-719) |
| fill plans (CL-476) | M | per-member plans; `basket_returns` takes `fills` |
| cost record, registration need | M | each member's N/B fee, recorded per member |
| F12 station (`judged_object == "station"`) | **R** | per-member station averaged, OR the station's grid run on the basket series |
| kill criteria (trades, closes) | **R** | pooled member trades (B times the count: the breadth the lane is for, but KC thresholds were set per instrument) |
| permutation timing (`_timing`) | **R** | per-member (date, pos, ret) pooled, permuted within member, OR date-blocked |
| instrument's own return (`_bh`, drift class, KC1 benchmark) | M | equal-weight member buy-and-hold, the basket's own |
| cross-rule pool (CL-219) | **R** | needs a pool of OTHER rules on the same basket; none exists yet |
| g4 held-book split (`_g4_disaggregate`) | **R** | basket clock vs held book |
| paper replay (CL-721, recorded only) | N | the live paper engine is one instrument; recorded "not replayed: basket" |
| stale-share shadow, fingerprint (F29) | M | per member, recorded as a list |
| prior looks, F04 looks, prior reads | M | keyed by `Basket.trial_key` (c4fe9d04's counting) |
| cell construction (`prepare_instrument`) | M | `prepare_instrument` per member, then `basket_lane.align` and `member_cost` at N/B |

**What this means for the build order.** The M legs and the N leg are built first, behind a basket `InstrumentCell` carrying its members. The six R legs each take the four steps (break each reading alone, pre-register, simulate, decide) before they are built, and a basket cell is REFUSED at the first R leg it meets until that leg is built, recorded and never read as a pass: a basket is never judged with a single-instrument reading silently standing in.

*Dated addition, 2026-11-17 ~17:30Z (session A3), PART 2b STEP 1: each reading of the six R legs BROKEN ALONE, before any source or simulation.* Every site is read on this tree's HEAD 113224f5. `JUDGED_OBJECT = "station"` (`scripts/loop_background.py` line 2122), so every judged row is an F12 station, and each leg below is read through the station path, not the candidate path.

**R-1, F12 station (`_sd.build`, loop_background ~2328).**
- **S1, a station per member:** `station_doors.build` on each member's own series with the member's N/B cost and fill plan; the basket's net bar is the mean of the members' station nets on the common calendar. *Break:* none found against the ratified object. It is `basket_lane.basket_returns`' own form ("each member runs the same rule ... the bars are averaged"), with the station's averaged position standing for the single position. Its per-member products (`round_trips_per_bar`, `exposure_for_kc`, `timing_tuples`) are the inputs to R-2, R-3 and R-4, which is where the choices actually sit.
- **S2, the station's grid run on a basket INDEX series:** *Break, fatal:* the rule then reads an index the account never holds, a different judged object from the ratified one (c4fe9d04: each member runs the rule).
- **S3, a per-member CANDIDATE (not a station):** *Break, fatal:* re-opens the F12 ruling (CL-51 / CL-326, `judged_object`), a settled ruling (seven-item check, item 6).
- **Decided at step 1: S1.** No simulation: the only survivor is the ratified object's own definition. R-1 becomes M.

**R-2, kill criteria (`evaluate_kill_criteria_exposure`, ~2494-2502).** KC1-KC3 are ratios against a comparator (KC2_FLOOR 0.50 of the comparator's net total; KC1 and KC3 return per max drawdown against the comparator's), so the thresholds are scale-free. The leg map's worry, "thresholds set per instrument", is about the comparator and KC3's episode, not a count.
- **K-a, the basket's own curve:** the strategy curve is the basket's net (the mean of members' `build_exposure_curve` returns at N/B); the comparator is equal-weight buy-and-hold rebalanced each bar (the weighting the strategy uses); KC3's episode is the largest-decline stretch where NO member is exposed, forced long for every member. It is built on `_result_from_curves`, which already takes curves. *Break:* (i) diversification shrinks both drawdowns, and KC1 is a ratio of ratios, so its sensitivity at B = 2-3 is unknown, not known to be equal: **simulate**. (ii) A stretch with no member exposed is rarer in a basket, so KC3 is more often BRANCH_NO_EPISODE (not evaluated): a check lost, recorded by its branch, never read as a pass.
- **K-b, KC per member, the basket passing when every member passes:** *Break:* the basket exists because one member's sample is too thin (MinTRL); a vote over B thin samples kills on the noise the lane was made to average away, and at B = 2 a majority is all. It judges B objects, not the ratified one. **Simulated as the comparison arm**, because it is the conservative reading.
- **K-c, one synthetic closes series with the mean exposure:** *Break, fatal:* the basket's P&L is mean_m(e_m r_m), not mean(e) x mean(r). The product misstates every curve whenever members' exposures differ, and no exposure series reproduces the basket's net where the basket's return is near zero.
- **Survivors: K-a, against K-b. Simulate.**

**R-3, permutation timing (`_timing` and `selection_overfit.timing_block`, ~2381-2425).** `timing_block` takes ONE (positions, returns) sequence and resamples the signal by stationary block bootstrap.
- **T-joint, (date, member) tuples with the SAME block indices for every member:** the null keeps the cross-member dependence of signals and of returns. *Break:* B = 2-3 series over one span add no time length, so the bootstrap's effective sample is still the span; any power gain comes only from imperfect member correlation. It needs a new two-dimensional call, because `_mc.signal_permutation` is one-dimensional.
- **T-within, each member's signal resampled independently:** *Break:* the same rule on correlated members gives correlated positions. Independent resampling destroys that correlation, so the null spread of the basket statistic is too narrow and the test over-rejects in proportion to the members' signal correlation (US R-a: rho 0.285 in returns). **Simulate** its size at the measured correlation.
- **T-mean, the basket's mean exposure against the basket return:** *Break, fatal:* the same product error as K-c.
- **Survivors: T-joint, against T-within. Simulate size and power.**

**R-4, capture per trip (the toll gate, `fold_refit.capture_per_trip`, ~4107-4148).**
- **C-mean, the mean of member captures against k x the mean member cost:** *Break:* a member with few trips and a large capture dominates a mean of ratios, so the gate's sign no longer follows the basket's net.
- **C-pool, the pooled gross over the pooled trips, against k x the trip-weighted mean of members' N/B costs:** the basket's net over the span is (1/B) sum_m (G_m - T_m c_m), so pooled G over pooled T exceeds the trip-weighted cost exactly when that net is positive; at k > 1 the gate asks the basket for the same margin it asks one instrument for. *Break:* none found against the identity. A member with zero trips contributes nothing, as it should.
- **C-all, every member clears the gate alone:** *Break:* a basket can then never pass where its weakest member fails. Members at N/B also pay MORE bps than at N (CL-765), so C-all is stricter than judging any one member, and the lane becomes pointless.
- **Decided at step 1, provisionally: C-pool**, by the identity. The simulation carries it only as a construction check: C-pool's pass/fail must match the sign of the basket's net-at-k exactly. That is stated as a construction check, not as evidence.

**R-5, the cross-rule pool (CL-219, `cross_rule_pool`, ~3808; GATE, addendum 715).** Under GATE an unavailable pool lowers `final` ("refused under GATE, never waved through"), so a basket with no pool can never pass.
- **P-basket, every family the F04 plan admits on ALL members, each run as the same basket at its screened configuration:** "every other configuration the same act evaluated", where the act is the basket lane's sweep. *Break:* (i) the plan admits per instrument, so the intersection is a new rule of ours, chosen a priori; (ii) KC4's re-open rate (0.22) was measured on single cells. Whether the studentised maximum holds its size on basket returns, which are smoother, is **simulated**.
- **P-union, every member's single-instrument pool:** *Break, fatal:* those returns are on the members' calendars, not on the basket's common calendar, so they fall UNSEEN under the door's own date rule, and they are another object's returns.
- **P-none, recorded unavailable:** *Break:* honest, but the lane can then never pass. It is the refusal default while R-5 is unbuilt, not a reading.
- **Survivor: P-basket. Simulate its size against the single-cell door.**

**R-6, the g4 held-book split (`_g4_disaggregate` and `g4_correlation_to_book`, ~2744-2762).** `_g4_disaggregate` runs only for `interval in RESAMPLED_FROM_1H` (4h and 8h). The ruled lane is DAILY (`basket_lane`'s own gap: "A daily rule then has about 2,250 holdout bars"), so the split never runs for a basket. What remains is the daily clock: `clock_one(returns, inst_key)` reads the candidate's venue clock from its symbol.
- **G-member, the clock of any member, valid when every member shares one venue clock:** the US 3 are all US sessions; the fx 2 are both FOREX. A mixed-clock basket is refused by name. *Break:* none for the ruled baskets; a mixed-clock basket is refused, never paired on a guessed clock.
- **G-common, the basket's intersection calendar as its own clock:** *Break:* `MemberClock` is built from a symbol's venue, not from a date list, so this is a new clock type that serves no ruled basket.
- **Decided at step 1: G-member, with a mixed-clock refusal.** A basket at 4h or 8h is refused, because no ruled lane is intraday. R-6 becomes M.

**After step 1:** R-1 (S1), R-4 (C-pool) and R-6 (G-member) are decided by step 1 alone, each with its break stated. **Three legs go to simulation: R-2 (K-a against K-b), R-3 (T-joint against T-within) and R-5 (P-basket's size).** Next: step 2 (sources fetched and quoted), then the pre-registration of one script with three studies, committed before it runs.

*Dated addition, 2026-11-17 ~18:10Z (session A3), PART 2b STEP 2: sources FETCHED this session and QUOTED, and one correction to step 1 (7c07a50f).* The fetching was delegated to a subagent of this session. Its extracted texts were in the session scratchpad and are not on the record; the quotes below are as it returned them, with the page it gave. Four sources were NOT fetched and are named as such: they carry no weight here.

| Source | Fetched from | Quoted | Bears on | Grade |
|---|---|---|---|---|
| Gonçalves (2011), *Econometric Theory* 27(5):1048-82 | ideas.repec.org abstract page | "The method consists of applying the standard moving blocks bootstrap ... to the vector containing all the individual observations at each point in time. We show that this bootstrap is robust to serial and cross-sectional dependence of unknown form"; "we allow the cross-sectional dependence to be either strong or weak (including the case where it is absent)." | R-3: **supports T-joint**, the same time blocks for every member, valid with or without cross-member dependence. Abstract only. | A |
| Kapetanios (2008), *Econometrics Journal* 11(2):377-95 | econpapers.repec.org abstract page | "In cases where the data do not exhibit cross-sectional dependence but exhibit temporal dependence, such a resampling scheme is of great interest as it allows the application of i.i.d. bootstrap resampling" | R-3, **the source arguing the other way**: per-unit resampling is preferred ONLY under cross-sectional independence. Our members are dependent (US R-a rho 0.285), so its condition fails here. It also resamples units, which cannot work at B = 2-3. | A |
| White (2000), *Econometrica* 68(5) | users.ssc.wisc.edu PDF | p.1098: "the intersection of l one-sided hypotheses, where l is the number of models considered"; p.1114: "Conducting inference without properly accounting for the specification search can be extremely misleading. We call such a p-value a 'naive' p-value." | R-5: the pool must hold every rule considered; a partial pool gives a too-low p. | A |
| Sullivan, Timmermann & White (1999), *JF* 54(5) | bashtage.github.io PDF | p.1654: "the design of the universe from which the trading rules are drawn is crucial to the experiment." | R-5, the same. | A |
| Romano & Wolf (2003 WP 712; *Econometrica* 2005) | econ-papers.upf.edu PDF | WP p.8: "It therefore answers the question whether the strategy that appears 'best' ... really beats the benchmark. However, it does not attempt to identify all strategies that do." | R-5, **against**: the objection is to POWER, not validity. It moves no reading here. | A |
| Moskowitz, Ooi & Pedersen (2012), *JFE* 104 | fairmodel.econ.yale.edu PDF | p.236: "We start by looking at each instrument and asset separately and then pool all the assets together in a diversified TSMOM portfolio." | R-2: they report per asset AND test the equal-weight portfolio. That is K-a as the test, with the per-asset counts recorded. Their positions are volatility-scaled; ours are equal-weight. | A |
| Marshall, Qian & Young, working paper (forum-hosted copy) | x-trader.net PDF | WP p.6: "We treat each firm as a Bernoulli trial ... the trading rules do not generate positive returns on more stocks than would be expected by chance." | R-2, **against**: per-asset judging with a count of passes. This is only meaningful over MANY assets, not at B = 2-3. Unpublished as far as checked. | B- (working paper, no seller) |
| Bessembinder & Chan (1998), *Financial Management* 27(2) (the brief said *JF*; that was wrong) | cityu abstract page | "'Break-even' one-way trading costs are computed to be 0.39% for the full sample" | R-4: break-even on ONE index. **Their formula is NOT verified**: no full text was fetched. | A, abstract only |
| Politis & Romano (1994); Hansen (2005); Masters (2018); Bessembinder & Chan's body | NOT FETCHED (403s, login walls) | none | carry no weight | none |

**What step 2 changes.**
- **R-3:** T-joint has an A source (Gonçalves), and the A source arguing the other way (Kapetanios) states its own condition, which our members fail. The simulation still measures the SIZE of T-within at our correlation, because a source's condition failing is not a measurement of how much it costs.
- **R-5:** White and STW make the pool's completeness the condition of validity. This strengthens P-basket and kills P-union a second way.
- **R-2:** MOP's practice is K-a as the test, with per-member results recorded alongside. **K-a will record each member's KC, as reported and read by no verdict.**
- **R-4:** C-pool rests on our identity alone, because the break-even formula was not verified from a primary source. It stays as stated: a construction check, not evidence.

**CORRECTION to step 1, R-5 (7c07a50f), found by reading `cross_rule_door.evaluate` (lines 368-400) and `apply` (lines 466-475).** Step 1 said P-none means the lane "can never pass". That holds only for `PoolUnavailable`. **An EMPTY `RulePool` (no series, no unseen rules, prior_looks 0) returns `not_consulted`, whose `gates` is False, so `apply` leaves `final` as it was: own-grid KC4 then decides alone.** Wiring a basket with an empty pool would therefore be exactly the silent single-instrument reading that the leg map forbids: the basket's other families were tried on its members and would go uncounted (White's "naive" p). **The build must pass `PoolUnavailable` for a basket until R-5 is built, never an empty pool,** and it carries a test that the empty pool is refused.

*Dated addition, 2026-11-17 ~18:40Z (session A3), PART 2b STEP 3 (brainstorm: can we do better than the readings?) and STEP 4's PRE-REGISTRATION: `scripts/mc_cl697_basket_r_legs.py`, committed in this same commit, BEFORE its first run.* Its docstring carries the world, the gates, the decision rules and the R1 basis of every figure; none of these moves after a result. Every artifact cites this commit through `--prereg`.

**Step 3, ideas beyond the readings, each with why it is or is not simulated.**
- **R-2: K-a with the per-member KCs recorded (MOP's practice).** This is adopted as a record, read by no verdict. It needs no simulation, because it decides nothing.
- **R-2: a volatility-scaled basket (MOP's 40% target per position).** Not taken: it changes the ratified equal-weight object (c4fe9d04) and would be a settled ruling re-opened.
- **R-3: a studentised statistic (mean over its bootstrap se) in place of the raw sum.** Not taken now. The shipped one-instrument test uses the raw sum, and changing it for baskets alone makes the two lanes' p-values incomparable. Named as a separate item if T-joint's power proves poor.
- **R-5: Romano-Wolf stepwise in place of the single-step maximum.** Not taken: it gains power, not validity (step 2), and the single-step door is ratified (addendum 715).
- **R-5: the basket's pool also carrying each member's single-instrument rules as UNSEEN entries, so the count is honest even where their series cannot be aligned.** This is plausible, but it is a counting rule of ours with no source. Held as an alternative for the ask if P-basket fails its gate; not simulated first.

**What is simulated, and what decides.** R-2 (K-a against K-b, with the ratified criteria on a single instrument as the reference), R-3 (T-joint against T-within, size and power) and R-5 (P-basket's size under the shipped door), with one plant each. R-4's C-pool is a construction check (exit 2 if the identity ever fails). The plants: `--plant-kc-comparator`, `--plant-timing-within`, `--plant-pool-partial`.

**One deviation, stated before the run:** R-5 uses 1,000 bootstrap resamples, not the shipped 10,000, for run time. This adds Monte Carlo noise to each p, symmetric about the shipped p, and the gate's 2 se carries it.

*Dated addition, 2026-11-17 ~19:40Z (session A3), PART 2b STEP 4 RESULTS: `scripts/mc_cl697_basket_r_legs.py`, pre-registered be87b8c6, with the crash fix 4e536597 (R-2's `kc3_curve` returned the curve without `n_in_market`; the first run died before writing anything, and no gate changed).* Records: `artifacts/mc_cl697_basket_r_legs.json` (seed 20261117) and `artifacts/mc_cl697_basket_r_legs_seed20261118.json` (fresh). Both cite `--prereg be87b8c6`, and their `script_sha256` is the fixed script's.

| Study | Seed 20261117 | Seed 20261118 | Plant |
|---|---|---|---|
| R-2 kill criteria | **K-b** (K-a breached at B 2, rho 0: 0.105 against reference 0.061 + 2 se, bound about 0.085) | **K-a** (admissible everywhere; B 2, rho 0: 0.0825 against 0.0625) | `--plant-kc-comparator` **RED** as planted: false pass 0.40-0.58 |
| R-3 permutation timing | **T-joint** (null size 0.005-0.028) | **T-joint** (0.015-0.02) | `--plant-timing-within` **NOT SEEN**: T-within's size is 0.0075-0.045 and 0.0175-0.0525, inside the gate |
| R-5 cross-rule pool | **P-basket** (PASSED 0.040 at B 3, 0.067 at B 2; single 0.020) | **P-basket** (as decided) | `--plant-pool-partial` **NOT SEEN**: 0.053 and 0.067 |
| R-4 construction check | holds (0 sign mismatches) | holds | none |

**What is decided, and what is not.**
- **R-3: T-joint, on both seeds.** But step 1's break of T-within, "over-rejects in proportion to signal correlation", is NOT borne out at B = 2-3 and rho up to 0.6: its size stays inside the gate. T-joint stands by the pre-registered rule (T-within never beat it on power by 2 se everywhere) and by Gonçalves (A). T-within is NOT shown to be invalid here. That was a predicted mechanism that did not show, recorded as R3's "the build did not move the verdict" kind of finding.
- **R-5: P-basket, on both seeds, but its gate has SHOWN NO POWER.** The partial-pool plant was not seen: in this world, the two other rules (ROC 60, breakout 100) are close enough to the SMA grid that dropping them does not move the door. **The simulation is therefore no evidence for P-basket.** It rests on step 1 (the only survivor) and on step 2 (White; STW: the pool must hold every rule considered). A stronger plant, more rules and less correlated ones, is offered as a follow-up, not run.
- **R-2: NOT DECIDED ROBUSTLY. The pre-registered rule gives K-b on one seed and K-a on the other.** Read together:
  - At rho 0, K-a's NULL pass rate is ABOVE the single-instrument reference on both seeds and at both B: 0.105/0.0825 at B 2 and 0.090/0.0825 at B 3, against references of 0.05-0.06. That is an excess of about 0.02-0.045, crossing 2 se on one seed.
  - At rho 0.285 and 0.6, K-a sits within about 0.01 of the reference on both seeds.
  - **K-b barely ever passes a real edge:** its EDGE pass rate is 0.000-0.040, against the single reference's 0.12-0.16 and K-a's 0.19-0.32. Under K-b, the lane would almost never pass the kill criteria.
  - **Own measurement (derived from data, `data/cache/fx_candles/`, EURUSD and CHFZAR daily closes, 2010-01-04 to 2026-10-16, 4,201 common days):** the fx pair's daily log-return correlation is **-0.011** (halves +0.013 / -0.048). **The cell where K-a loosens the criteria is the fx basket's actual world.** The US basket's measured 0.285 is where K-a holds.
- **Settled readings, from steps 1-2 (with their limits):** R-1 is a station per member; R-4 is C-pool; R-6 is a member's clock with a mixed-clock refusal; R-5 is P-basket with `PoolUnavailable` until it is built (never an empty pool).

**Seven-item check on what is recommended.**
1. Reused holdout: none; every world is fresh.
2. Hindsight labels: none.
3. Small N per cell: R-2 has 400 reps per cell (se about 0.011-0.015), which is why the seeds split at rho 0. That is stated, not repaired.
4. Uncounted trials: two seeds, both reported.
5. Cost differences: C_MEMBER 0.0018 against C_SINGLE 0.0012 is chosen a priori in CL-765's direction.
6. A settled ruling re-opened: none. The KC criteria and thresholds are unchanged; only the object they read is chosen.
7. An existing module duplicated: K-a is built on `_result_from_curves` and T-joint on the shipped bootstrap's form.

**The ask (one, to amos-assistant for Hussain).** Recommended:
- **(1)** R-1 S1, R-4 C-pool, R-6 G-member, R-3 T-joint and R-5 P-basket as above, with R-5's no-power limit and R-3's not-shown mechanism carried.
- **(2) R-2 split by measured correlation: K-a for the US basket** (rho 0.285; admissible on both seeds; edge pass 0.21-0.28 against single 0.14). **The fx basket is REFUSED at the kill criteria and recorded, never judged**, because at its measured rho (-0.011) K-a loosens the ratified criteria by about 0.02-0.045 and K-b passes almost nothing. **This split is NOT what the pre-registered rule produces** (the rule picks one reading for every cell and split across the seeds). It is a recommendation made after seeing the results, from the cells at each basket's measured correlation, and it is marked as such. The alternative is K-b everywhere, which keeps the criteria, but the lane then passes about 1% of real edges.
- **(3) Offered, not adopted:** a pre-registered larger-rep run at rho -0.011, B 2, to settle the fx cell; and a stronger R-5 plant.

*Dated addition, 2026-11-18 (session A3), PART 2b SENT BACK and REDONE from step 3 (amos-assistant, relaying Hussain's rule).* **What was wrong:** steps 3 and 4 landed as ONE commit (be87b8c6), and the pre-registered script was changed after that commit (crash fix 4e536597). So the run of c74731dd was not on the bytes that were pre-registered, and step 3 had no commit of its own. **What stands:** steps 1 (7c07a50f) and 2 (af438bfe) are unchanged. **What is superseded:** the step-3 text and the pre-registration of be87b8c6, and the results of c74731dd. These stay above as history, unstruck, because they are a record of what was run, and nothing below rests on them as evidence. **Disclosed:** this redo of step 3 is written AFTER I saw those results, so it is not blind. Every refinement below that those results motivated is marked "(seen)". Each is stated as a rule now, before any new run, and is run on two seeds never used before.

**STEP 3 (redo): refine the options, break each new one alone, and state the recommendation with its reason.**

*R-1 S1, R-4 C-pool, R-6 G-member:* decided at step 1 and unchanged. R-4 stays a construction check (exit 2), not evidence.

*R-2, the kill criteria.* The options from step 1 are K-a and K-b; K-c is fatal. One new option:
- **K-cell, the reading decided PER RULED BASKET at that basket's own measured (B, rho), not one reading for every cell of a grid.** (seen: the grid rule split across seeds, and the split fell along rho.)
  - *Broken alone on the stores:* it is only as good as the rho it is decided at.
    - US: AMD, LIN, COST mean pairwise daily log-return correlation, MEASURED this session with `family_scope.read_closes` on the live `data/cache/*_US_daily.csv`, 2016-11-17 to 2026-11-17, 2,512 returns: **full 0.316; first half 0.349; second half 0.285** (pairs 0.298, 0.254, 0.395 full).
    - fx: EURUSD and CHFZAR, measured at step 4 above: **-0.011; halves +0.013 and -0.048.**
  - Each basket's rho is stable across halves to about 0.06, and the two baskets are about 0.3 apart. So a per-basket decision is not decided by sampling drift. *Break that remains:* a re-ruled basket (other members) needs its own cell run. That is recorded as the rule, not a gap: a basket whose (B, rho) was not simulated is refused at KC until it is.
  - *Against the single grid rule:* the grid asks one reading to hold at rho values no ruled basket has. The ratified object is per basket (c4fe9d04).
- **Cells:**
  - US: B 3 at rho 0.316 (the 10-year figure, the same window as condition (a)'s selection) and at 0.285 (the low half).
  - fx: B 2 at rho -0.011 and at -0.048 (the adverse half).
  - Each cell runs **2,000 reps** (se about 0.005 at a 5% rate), against 400 before (seen: 400 reps gave se 0.011-0.015, too wide to separate an excess of 0.02-0.045).
  - The old bracket grid {0, 0.285, 0.6} at B 2 and 3 is kept at 400 reps, REPORTED ONLY, and decides nothing.
- **Decision rule per basket, over both of its cells:**
  - K-a if K-a is admissible (NULL pass rate <= SINGLE reference + 2 se, as before) at both cells;
  - else K-b if K-b is admissible at both cells AND its EDGE pass rate is at least half the SINGLE reference's;
  - else REFUSE that basket at KC: recorded, never judged.
  - The K-b power floor is new and chosen a priori: a reading that passes almost no real edge is a refusal in effect, and should be named a refusal. (seen: K-b's EDGE pass 0.000-0.040.)
- **Recommendation and its reason, stated before the run:**
  - **US: K-a.** It is MOP's practice (A): the portfolio is the test, and the members are recorded. It is the only reading with power. At rho near 0.3, K-a sat within 0.01 of the reference on both earlier seeds.
  - **fx: expected REFUSE.** At rho near 0, K-a loosened the criteria on both earlier seeds, and K-b has no power.
  - **If the 2,000-rep cells say otherwise, the cells decide, not this expectation.**

*R-3, the permutation timing.* T-joint (Gonçalves, A) against T-within. The study and its decision rule are unchanged. **One refinement:** the old plant forced T-within, a reading not shown to be bad, so it was not a fault plant (seen: not seen). It is **replaced by `--plant-timing-iid`**: T-joint with a block length of 1, an i.i.d. permutation. Under PERSIST 0.995 this destroys the signal's own autocorrelation, so the null spread is too narrow. That is the known failure that the block bootstrap exists to avoid. RED if its size breaches 0.05 + 2 se anywhere. *Broken alone:* if PERSIST were low it would not show, but the world's PERSIST is fixed a priori at 0.995. T-within stays as a reported arm. **Recommendation: T-joint.** Reason: A source, and the shipped bootstrap's form.

*R-5, the cross-rule pool.* P-basket is the only survivor (step 1), and White and STW (A) make the pool's completeness the condition of validity. **Refinement:**
- the pool's other rules widen from {roc_60, breakout_100} to **{roc_60, breakout_100, rev_5, roc_10}**. rev_5 is long when the close is below its close 5 bars earlier: a short-horizon reversal, the opposite of the trend station. roc_10 is a fast momentum rule.
- *Broken alone:* the wider pool raises the door's critical value, so P-basket's PASSED rate can only fall. The gate is an upper bound, so this makes P-basket harder to pass, not easier.
- The partial-pool plant drops all four while still counting the look, so it now removes rules that are unlike the candidate. (seen: dropping two rules close to the SMA grid did not move the door.) Rules: chosen a priori to be unlike the station.
- If the plant is still not seen, the simulation is again no evidence for P-basket, and it rests on step 2 alone, stated.
- **Recommendation: P-basket, built with `PoolUnavailable` until R-5 is built, never an empty pool** (the step-2 correction).
- REPS_R5 rises from 150 to 300. R5_RESAMPLES stays at 1,000, the same stated deviation.

**Pre-registration rules for step 4 (the next commit, before any run):**
- the crash fix is folded into the script as pre-registered code, not a later edit;
- seeds: **20261119 fixed and 20261120 fresh**, neither used before;
- every artifact cites the pre-registration commit with `--prereg`, and the script refuses a full run without it;
- the script's sha256 is stated in that commit message, so a later change to it is seen.

*Dated addition, 2026-11-18 (session A3), PART 2b STEP 4 RE-PRE-REGISTRATION: `scripts/mc_cl697_basket_r_legs.py` as changed by step 3's rules (c1fe8d08), committed in this commit BEFORE any run of these bytes.* Script sha256 **cc66bd0a5b5759a40b429bbec2774a31f89d1f0999bc5d78e409f5bbcde487ee**: an artifact whose `script_sha256` differs did not run on the pre-registered script. Runs to follow, each citing this commit with `--prereg`:
- seed 20261119 (fixed) and seed 20261120 (fresh), unplanted;
- seed 20261119 with each of `--plant-kc-comparator`, `--plant-timing-iid` and `--plant-pool-partial`.

Construction checks only, run before this commit on throwaway draws and no study: the refusal without `--prereg` (exit 2); the B 2 world at rho -0.3, 400 draws, mean member correlation -0.299; and `rev_`'s exposure on a hand series. Any change to the script after this commit is a new pre-registration, never a fix under this one.

*Dated addition, 2026-11-18 (session A3), PART 2b STEP 4 RESULTS (redo): `scripts/mc_cl697_basket_r_legs.py`, pre-registered 9b52f931, script sha256 cc66bd0a, unchanged after it.* Records:
- `artifacts/mc_cl697_basket_r_legs_seed20261119.json` (fixed seed; kept as a NEW record through `gate_report keep`, because the be87b8c6 record at the default path is append-only and stays as it was);
- `artifacts/mc_cl697_basket_r_legs_seed20261120.json` (fresh seed).

Both cite `--prereg 9b52f931` and the pre-registered sha. The plant runs (seed 20261119) write no record by design. Their figures are quoted below from their scratch output.

**R-2, the per-basket cells (2,000 reps each). NULL pass rate of K-a against the SINGLE reference (admissible?):**

| Cell | Seed 20261119 | Seed 20261120 |
|---|---|---|
| US B 3, rho 0.316 | 0.0695 vs 0.0518 (**no**) | 0.0670 vs 0.0548 (yes) |
| US B 3, rho 0.285 | 0.0645 vs 0.0558 (yes) | 0.0640 vs 0.0525 (yes) |
| fx B 2, rho -0.011 | 0.0800 vs 0.0525 (**no**) | 0.0850 vs 0.0550 (**no**) |
| fx B 2, rho -0.048 | 0.0940 vs 0.0565 (**no**) | 0.0810 vs 0.0610 (**no**) |

K-b is admissible in every cell, but its EDGE pass rate is 0.0005-0.014 against the SINGLE's 0.124-0.143, far under the 0.5 floor. K-a's EDGE pass rate is 0.249-0.288.

**The rule's verdict:**
- **fx REFUSE on both seeds.**
- **US REFUSE on seed 20261119, K-a on seed 20261120. Not decided robustly**, the same split as before at 5x the reps.

**What the cells show beyond the rule.** This is read after the results, so it is not the rule. K-a's NULL excess over the reference is positive in all 8 cells: +0.009 to +0.018 at US, +0.020 to +0.038 at fx. It is a systematic loosening, not sampling noise. It shrinks as rho rises (the step-1 mechanism: diversification shrinks the basket's drawdown more than the comparator's). At the US basket's correlation, it is about 1-1.5 percentage points of false passes at the kill criteria, against a reference of about 5.4%.

**R-3: T-joint on both seeds.** Its null size is at most 0.022, and T-within's at most 0.055.
- **`--plant-timing-iid` NOT SEEN:** the block-1 reading's null size is 0.010-0.030 in every cell.
- **The step-3 break was WRONG, and is recorded as the finding:** in the NULL world the returns are i.i.d. and independent of the positions, so permuting the positions without blocks is still a valid null. A block bootstrap matters only when the RETURNS carry dependence the null must keep. The plant tested a failure this world cannot produce.
- T-joint stands on Gonçalves (A) and the shipped form. The simulation shows its size, not that it is better.

**R-5: P-basket on both seeds.** PASSED rate 0.040-0.067 (gate alpha + 2 se); SINGLE 0.007-0.020.
- **`--plant-pool-partial` NOT SEEN, for the second time**, with the two unlike rules added: 0.057 and 0.050.
- So **the simulation is still no evidence for P-basket.** It rests on step 1 (the only survivor) and step 2 (White; STW), as stated in step 3.

**R-4 construction check:** holds (0 sign mismatches) on both seeds.

**Plant `--plant-kc-comparator`: SEEN (RED).** Its false pass rate is 0.33-0.58, against references of 0.04-0.05. So R-2's gate does have power against a single-instrument comparator.

**Seven-item check on the recommendation below:**
1. Reused holdout: none.
2. Hindsight labels: none.
3. Small N per cell: 2,000 reps, se about 0.006. That is why the US split now reads as a real excess near the bound, not noise.
4. Uncounted trials: two seeds, both reported, plus the superseded be87b8c6 run kept above.
5. Cost differences: as pre-registered.
6. A settled ruling re-opened: REFUSE keeps the KC criteria. The alternative, a basket-calibrated KC, WOULD re-open the ratified thresholds, so it is named as an alternative, not recommended here.
7. An existing module duplicated: none.

**Recommendation (one ask):**
- (1) R-1 S1, R-3 T-joint, R-4 C-pool, R-5 P-basket with `PoolUnavailable` until built, and R-6 G-member, each with its limits carried: R-3's plant tested an impossible failure, and R-5's gate shows no power.
- (2) **R-2: REFUSE both baskets at KC, recorded and never judged**, by the pre-registered rule read conservatively: a reading not admissible on one of the two pre-registered seeds is not adopted.
  - **Consequence, stated plainly: the basket lane then judges NO basket. It is built and records refusals until a basket kill-criteria reading is designed.**
  - **Alternative:** K-a for US, accepting about +1-1.5 points of false passes at KC (KC is one gate of several: the timing test, the cross-rule door and G6-2 still follow).
  - **Second alternative:** a basket-calibrated KC. This re-opens the ratified thresholds, so it needs its own route (§51 / §46.3), never this build.


## Dated addition, 2026-11-19 (A3, session A3, worktree wt-A3): part 2b BUILT as ruled (c1703b0e), and CL-838 (K14) FIXED

### Part 2b, the refusal record

**Route.** The claim: the ruling "REFUSED at KC, recorded and never judged" (ledger note c1703b0e) had no record behind it. File `adaptive_apex/research/basket_lane.py`, its docstring: "This module is that object's definition ... It does not decide anything". Step 4 (who consumes) answered: `grep basket_lane scripts/` finds no caller, so the loop never formed a basket and a refused trial left no trace.

**Differential.** (a) Build nothing: the lane judges no basket, so silence equals refusal. (b) Record each basket trial once. What separates them is the build method's "uncounted trials": under (a) a later basket-KC route cannot count how many baskets the lane formed, or on which member sets. The ruling's own word is "recorded". So (b).

**Gap.** Missing: a record of each basket trial the ruled lane forms. Today, in its absence, nothing is written and the trial count is unknowable.

**Classification.** Not money, a venue order, the universe or compliance; no threshold or number moves. It writes one new append-only store, `data/loop_state/bg_basket_refusals.jsonl`, one row per open (F98).

**Pre-mortem.** (1) The universe changes daily and every change forms a new trial: correct by the ruling (c4fe9d04: a new member set is a new trial), and each is written once. (2) The registry cannot price a member: it is recorded NOT priced with its reason, never defaulted. (3) R-a cannot form a US basket: one UNFORMED row per distinct reason, not one per pass. (4) Someone later wires the basket to a judge with an empty `RulePool`: `basket_cross_rule_pool()` returns `PoolUnavailable`, pinned by a plant.

**Reconciliation.** Code: the lane is a definition with no caller. Vault and ledger: R-2 RULED refuse-and-record (c1703b0e). Research: this note's step 3 and results (c1fe8d08, efba3ad3). They agree. The build adds only the record; it judges nothing.

**Own measurement.** On this tree with the live universe and registry (derived from data: `config/instrument_universe.yaml`, `build_default_registry()`), as of 2026-11-19: US AMD.US, LIN.US, COST.US and fx EURUSD.FOREX, CHFZAR.FOREX, both `REFUSED_KC_UNDESIGNED` (pinned by `tests/test_cl697_basket_refusal.py` `test_twin_the_live_universe_gives_the_two_ruled_refusals`).

**Simulation leg.** None owed. No figure, threshold or policy moves. The KC simulation that decided R-2 is `scripts/mc_cl697_basket_r_legs.py` (efba3ad3).

**Agreement:** the three legs agree. The one disagreement is the one the ruling settles: the research measured K-a near its bound on US, and the ruling refused anyway on the conservative reading.

### CL-838 (K14), the re-ask gate

**Route.** The claim, ledger addendum 1302: "the continuous re-ask gate reads the last `|` token of a done key as its asked date, so a CL-697 admission key `<cell>|rejudge-<id>` sorts above every bar date and the base is never re-asked." File `scripts/loop_background.py`, `run_cell_pipeline`, quote: `dated = sorted(d.rsplit("|", 1)[1] for d in prior`. Step 2 answered it: `needs_reask`'s docstring compares dates, and "rejudge-W..." > "2026-..." lexically, so `series_dates[-1] <= last` holds forever.

**Differential.** (a) The key form is wrong: put the date last, as CL-802's relook key does. (b) The gate's reading is wrong: it trusts any last token. What separates them: (a) moves a key that `open_rejudges` and `admitted_row` already write and read, and leaves the gate able to misread the next suffix anyone adds. (b) fixes the reader for every suffix. The relook path's own `d[:4].isdigit()` filter is the same repair, applied at one site only. So (b), with one reader for both sites.

**Gap.** Missing: one reader of a done key's ASKED date. Today two sites each parse the raw last token: the relook site filters non-dates, and the re-ask site does not.

**Classification.** Code-only; no number moves; not in the delegation interval.

**Pre-mortem.** (1) A future suffix after the date reads as no date, so that ask is NOT counted: the base is re-asked sooner, never blocked. It fails open toward a fresh look, which the re-ask floor still governs. (2) A date token without a dash, such as `20261102`, is not read. Measured: 0 such keys on the live store.

**Reconciliation.** Code: as above. Ruling 389323d5: the admission runs "as an ordinary on-time judgement", so `asked_date` counts it as an ask on its own cell's data date, not as no ask. Research: a parsing defect with no external literature to grade; none claimed.

**Own measurement.** Live store `data/loop_state/bg_progress.jsonl`, 2026-11-19 ~11:30Z: 487,845 rows, 0 keys whose last token is not date-shaped. CL-838 is latent, as logged; the fix changes no live verdict.

**Simulation leg.** None owed: no figure, threshold or policy moves.

**Agreement:** code and ruling agree once the reader strips the admission suffix. No disagreement.
