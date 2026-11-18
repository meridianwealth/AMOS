# R-CL725 — the decay monitor's refit route (F11, register row CL-725)

Session A5, worktree wt-A5, 2026-11-16. The research behind the CL-04 half is
`research/R-CL04-regime-sizing-multipliers.md` (sections 1, 12 and 13.6); it is
cited here, not repeated.

## Route (R4)

**The claim, with its file and quote.** `scripts/cross_asset_loop.py`
`fragility_models` fits the monitor once, on a share pinned through
`CP.HISTORY_THROUGH`, and never again. HEAD 053c3934 docstring: *"`fit_through`
PINS the share (F33): it is taken over the calls dated on or before that day
only, so a sweep that grows as the panel advances does not move the monitor's
fit forward"*. `adaptive_apex/runtime/regime_exit.py` `fit`: *"`{len(obs)}`
observations against a floor of `{MIN_OBSERVATIONS}`; base rate ... recorded
instead"*.

- Step 1, our own data: the live call log
  (`data/loop_state/cross_asset_regime_calls.jsonl`) holds 1,330 PANEL-I2 /
  CROSS-2 calls, 2021-07-22 to 2026-11-12. Every one of the 34 RISK_ON calls
  after 2026-08-21 carries fragility basis BASE_RATE; all 24 RISK_OFF calls
  carry MODEL.
- Step 2, the docstring: the F33 pin says *why* it is pinned (no fold of a
  scored day into a refit) and names no route for a state the pinned share
  refused. Silence, so the claim survives (clause b).
- Step 3, provenance and scope: `MIN_OBSERVATIONS` 200 is R1 *chosen a
  priori*; the pin is R1 *derived from data* (addendum 638, RULINGS none). The
  scope of both is the FIT, not the life of the record.
- Step 6, the ledger: amos-assistant, 2026-11-16, answered that the pin is
  engineering's to change. **Step that answered: 6.** The defect stands.

## Differential

1. **A refit gap** (chosen): nothing ever refits, so a state refused in the
   pinned share stays refused for ever.
2. **A floor gap**: the floor of 200 is too high for this record. Rejected:
   E1 (note 13.6) fits RISK_ON at a 60/40 split with lower AUC bounds 0.610 and
   0.635, so the floor is met by the data; it is the pin that holds the share
   at 149.
3. **A label gap**: the estimator's labels are too short-lived to fit.
   Rejected for RISK_ON by the same E1 result; it is the true cause for
   DISLOCATION (22 arrived observations in five years), which no refit can
   cure.

What separates 1 from 2: the count on the record (694 RISK_ON calls, 691 with
an arrived outcome by 2026-11-03) against the pinned share's 149.

## Gap (R3)

**Missing:** a route by which a state refused for lack of observations gains a
fitted model once the record holds enough of them.

**What the system does without it:** every live RISK_ON call is recorded with
the 2021-23 base rate 0.342, whatever its covariates. The monitor's own
docstring reports RISK_ON as its second-best state (AUC 0.699). The record
reads like a working monitor in the calm state and measures nothing there.

## Classification

No STOP class:
- no money, venue order, universe or compliance;
- no §51/§46.3 amendment;
- no append-only rewrite;
- no external send.
- **No new number in a decision path.** Fragility is RECORDED, and nothing
  reads it to decide; R-CL04-1 ruled option A, no sizing on regime. The floor
  is the module's existing 200. `REFIT_ROUTE_FROM` is a date fact, the build
  day, and not a tuning.

## Pre-mortem: assume it failed in a month — why?

1. **The panel stays stalled.** The loop has taken no bar since 2026-11-12, so
   the route never fires. It is a separate defect, offered for the door on
   2026-11-16 and not logged by this build.
2. **No release carries it.** The standing loop runs `releases\current`; the
   route acts only once a release built from a commit containing it is
   adopted.
3. **The refitted model is poor forward.** The scorer now reports AUC per
   state (`monitor_by_state`), so this shows as a number, not as a pooled
   average.
4. **A restart changes the chain.** Pinned by
   `test_the_poll_path_reproduces_the_sweep_chain`: the same calls give the
   same sets, bar by bar or at once.
5. **Back-dating.** A set dated to the crossing day (2023-12-11) would claim
   to have governed three years of rows that the log says the pinned set
   answered. The route is effective only from `REFIT_ROUTE_FROM`.

## Research, graded

| Source | Grade | Bearing |
|---|---|---|
| Pesaran & Timmermann (2007), *J. Econometrics* 137, "Selection of estimation window in the presence of breaks" | A | Under breaks, a window that excludes pre-break data can beat an expanding one. **This is the source that argues the other way.** |
| Clark & McCracken (2009), *Int. Economic Review* 50, recursive and rolling forecasts combined | A | Expanding (recursive) estimation wins when parameters are stable and the sample is small; a combination is robust. |
| Rossi (2013), *Handbook of Economic Forecasting* 2A, "Advances in forecasting under instability" | A | Survey: no window dominates. Choose by the binding constraint and monitor forward. |
| `regime_exit.py` docstring re-measure, `scripts/mc_f11_regime_modules.py` | D (own) | RISK_ON exit rises with VIX (+1.30σ). |
| E1, `artifacts/mc_cl725_e1/run_20261116.json` | D (own) | RISK_ON fits out of sample, AUC 0.670 / 0.699; the shuffled plant reads 0.46-0.48. |

*(The three journal sources are cited from prior reading and were not re-read
this session; their claims are used only for the window choice below.)*

**Decision.** The refit is expanding: every arrived outcome. The binding
constraint is the count floor itself. A rolling window short enough to matter
under a break would drop RISK_ON back under 200, which is the very gap being
closed. The A-grade counter-argument is answered by forward monitoring per
state, not by a window choice made blind.

## Reconciliation

- **Code:** one pinned fit, no route.
- **Vault:** the CL-725 row (open-items) names the missing route.
- **Ruling:** addendum 638's pin is R1 derived from data, so it is
  engineering's.
- **Research:** expanding estimation is defensible where the sample size binds.

They disagree on one point. F33's purpose — *"never fold an already-scored
held-out day into a refit"* — reads as forbidding any refit. **Why they
disagree:** F33 guarded against a share that MOVES SILENTLY, retroactively
changing which model answered a recorded call. A dated chain does not do that:
- the first set stays pinned;
- each later set closes the one before with `effective_to`;
- every recorded call resolves to the set in effect on its own date.

The scored days enter the new set's FIT, never its SCORE. Its forward record
starts on its own `effective_from`.

## Own measurement (derived from data: the live call log and the live PANEL-I2)

Script: a scratchpad replay over the log's 1,330 calls and
`data/loop_state/cross_asset_panel_i2.json` (3,980 rows, newest 2026-11-12).

- Count of arrived outcomes per state, on the log as of 2026-11-12:
  - RISK_ON 694;
  - RISK_OFF 609;
  - DISLOCATION 22.
- The 200 floor was crossed by RISK_OFF on 2022-09-27 and by RISK_ON on
  2023-12-11.
- With the shipped `REFIT_ROUTE_FROM` 2026-11-16: **no refit yet**. No bar on
  the log is dated on or after it, so nothing recorded is touched.
- Counterfactual, with the route from 2026-11-04:
  - one refit, RISK_ON, fitted through 2026-11-03 on 691 observations;
  - DISLOCATION stays refused (6 in the pinned share);
  - RISK_ON's weights: vix +0.962, margin −0.721, rho_proxy −0.509, age
    −0.017. The VIX sign matches the module docstring's +1.30σ.
- The forward score as recorded: 817 scored, monitor AUC 0.801 over 261 MODEL
  calls. All of them are RISK_OFF (`monitor_by_state`), which is the gap made
  visible.

## Simulation leg

No threshold or figure moves: the floor and the covariates are the module's,
and the refit date is a fact. The out-of-sample evidence that the state is
worth fitting is E1, pre-registered in caaa1408, with its plant and its 40/60
twin. The route's own plants are on the shipped path, in
`tests/test_cl725_exit_refit_route.py`:
- **The plant**, `test_a_refused_state_gains_a_model_once_it_crosses_the_floor`,
  is RED on HEAD 053c3934 for its behaviour: *"assert 'BASE_RATE' ==
  'MODEL'"*. It was run in a `git archive` export, not by a checkout.
- **The twin**, `test_the_twin_a_state_under_the_floor_stays_at_its_base_rate`,
  is GREEN.

Scenario coverage against the research: the break case is covered by forward
per-state scoring; the small-sample case by the floor; the stable case by the
expanding fit.

## Break test (step 14)

1. **Reused holdout:** the new set is fitted on days that the pinned set was
   scored on. Those scores stand and are not recomputed. The new set is scored
   only after its `effective_from`. Clean.
2. **Hindsight labels:** the labels are the pinned estimator's own causal
   calls, and an outcome counts only once its fifth bar has arrived by bar
   j−1 (`test_the_refit_reads_only_outcomes_arrived_before_it`). Clean.
3. **Small N per cell:** RISK_ON has 691 observations at a 34 % base rate.
   DISLOCATION is refused by the module, unchanged.
4. **Uncounted trials:** one fit. There is no variant search; the floor and
   covariates were pre-registered in the module.
5. **Cost differences:** none; nothing trades on it.
6. **A settled ruling re-opened:** F33's pin is kept for the first set, and
   amos-assistant answered that the pin is engineering's. R-CL04-1 (A) is
   untouched, because fragility sizes nothing.
7. **An existing module duplicated:** `capability_inventory --check refit` and
   `--check supersede` found none for the exit monitor. The supersession
   follows `regime_parameters.py`'s closed `effective_to`.

## What the mechanism does that the check does not require

1. It carries every fitted state unchanged, so RISK_OFF's forward record is
   not broken by RISK_ON's refit.
2. It refits the ALIGNED monitor in the same act, so the candidate forecaster
   gains the state too.
3. It runs the same path on the sweep and on each poll bar, so a restart
   cannot change the chain.
4. It is bounded: only a COUNT refusal reopens, once per state.
5. The scorer reads each state apart.

**Agreement:** code, ruling and research agree that a dated expanding refit is
honest here. They DISAGREE on the window under breaks (Pesaran & Timmermann),
and that is carried as forward per-state monitoring rather than resolved. They
also disagree on DISLOCATION, which no route can fit: by E1 it stays at its
base rate by evidence.

*Dated addition, 2026-11-18 (session A6, F74 / CL-322; a restatement, not new research):* this note grades
its sources in a table whose grade sits in a later column, and `tools/r24_conformance.py` reads a grade only in a
table's FIRST column. The rows below copy this note's OWN grades, unchanged, each citing the line it restates.
No source is added and none is regraded.

| Grade | Source, as graded in this note |
|---|---|
| A | Pesaran & Timmermann (2007), *J. Econometrics* 137, "Selection of estimation window in the presence of breaks" (line 92) |
| A | Clark & McCracken (2009), *Int. Economic Review* 50, recursive and rolling forecasts combined (line 93) |
| A | Rossi (2013), *Handbook of Economic Forecasting* 2A, "Advances in forecasting under instability" (line 94) |
