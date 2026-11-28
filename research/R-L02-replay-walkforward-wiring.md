# R-L02 — where the point-in-time replay, the walk-forward and the point-in-time prices sit beside the current backtesting (DESIGN ONLY)

Session A7, worktree wt-A7, 2026-11-16. This note is research and design only. Nothing is built until Hussain
answers. It was asked for in the ledger note under addendum 1222 (00c03c37), in his words: *"yes but we need to
establish how will they get wired, where will they sit with the current backtesting"*. The method is his four steps
(note under 1221): break-test the candidate placements, research at the breaks, refine, then simulate if needed.

Everything below was measured read-only on the live stores (`Adaptive_Apex_OneClick_Prod/data`) on 2026-11-16,
unless a line says otherwise.

## 1. What exists today: the tiers a strategy passes through

| Tier | Where | Called by, when | Decides or records | Window it reads |
|---|---|---|---|---|
| Creation judge | `research/judge.py` `judge`, called by `scripts/loop_background.py` `judge_survivor` | creation loop, once per surviving cell per visit | **DECIDES** (`final = state == "PASSED" and kc4`, then the KC4 cross-rule, then `holdout_discipline.clamp`) | dev = first 75%, holdout = most-recent 25% (§46.9). **One look**: the first holdout read is the verdict of record (addendum 642), and a PASSED cell is never re-judged on held-out data (643) |
| Walk-forward fold signs | `research/selection_overfit.py` `fold_block`, called through `so.assemble` (`loop_background.py:2563`) | the same act as the judge | **RECORDS** (`"gates": False`; ruled not a door in addendum 620) | the development span only |
| Monte Carlo path risk | `research/monte_carlo.py` `path_risk` | creation (`loop_background.py:2390`), and the forward stage | creation: **records** (door retired, addendum 622); forward: **decides** (stop-out retire, envelope) | dev at creation; paper equity forward |
| Admission | `scripts/loop_tester.py` `intake_sweep` | tester loop, hourly | **DECIDES** (intake verify, forward holds) | none |
| T0 parity | `testing/t0_parity.py` `run_parity` | tester loop, hourly, idempotent per data day | records correctness, and gates T2 indirectly (`parity_streak_unbroken`) | live bars |
| T1 paper | `testing/t1_paper.py` `step_paper`; `forward_judge` decides | tester loop | **DECIDES** (demote, retire; the T2 gate promotes) | live bars from admission onward |
| Full-history metrics replay | `scripts/measure_strategy_metrics.py` | by hand only | **RECORDS** ("which nothing on the decision path reads") | full history, in-sample |
| Counterfactual cost re-judge | `scripts/counterfactual_cost_rejudge.py` | weekly daemon | **RECORDS** | the loop's own windows, at a hypothetical cost |
| Bound re-judge | `scripts/run_bound_rejudge.py` | on demand | **DECIDES**, one way only: a pass may be taken away | the same consumed window, digest-checked |

The three modules in question:
- `research/pit_replay.py` (addendum 581): `replay_window`, `admissibility`, `timing_skill`, `record_replay`. Its
  only callers are `scripts/measure_pit_replay.py` and `scripts/mc_pit_replay.py`. `data/trials/pit_replays.jsonl`
  does not exist.
- `research/walk_forward.py`: reached by `measurement_runner` (library backtests and hand scripts), by
  `scripts/run_specifications.py` (retired), and in the loop through `selection_overfit.fold_block`. It is not
  unwired, contrary to how the ask frames it (step 5 below).
- `data_vendors/pit_reconstructor.py`: one caller, `scripts/mc_cl40_attribution_breaktest.py`.

## 2. Measured before designing

1. **The fold signs ARE recorded, since 2026-10-08.** 934 judged rows in `bg_failures.jsonl` carry
   `selection_overfit.folds` (signs, positive_folds, scored_folds, purge, embargo, anchored). My first count, of
   top-level keys only, read 0, and it was wrong. Corrected before anything was said (R4: the store answered at
   step 5).
2. **No creation-judge PASS has been written since fold recording began.** The 57 rows in `bg_passes.jsonl`
   include 34 written after 2026-10-08, and every one of the 34 is a `HOLD-*` premium-stage row. So addendum 620's
   re-open condition (*"passes whose holdout dies while their folds were lopsided"*) cannot yet be read on a single
   pass. The six reversion passes were judged between 2026-09-09 and 2026-09-24, before fold recording began.
3. **No holdout reservation exists for any of the six reversion instruments.** `holdout_reservations.jsonl` holds 12
   rows, for AMD, BTC, EURUSD, SPY and XAUUSD only, written by the fit-arms gates (`scripts/mc_fit_arms.py`,
   CL-45's same-reserved-window design), and `holdout.reserve_dated` has no loop caller. By
   `pit_replay.admissibility`'s own rule, every replay of the six reads UNRESERVED.
4. **The replay path re-measured on the 14 pass cells** (`scripts/measure_pit_replay.py` over the live passes and
   cache, scratch stores, no live write).
   - The paper engine and the judge's backtest agree in sign on 14 of 14. Paper reads higher on 9 of 14.
   - The gap is the return convention (log to simple, -0.074 to +0.243) plus one extra bar of delay (-0.573 to
     +0.503, the larger term).
   - For the six (backtest Sharpe, then paper-engine Sharpe over the holdout, with round trips):

   | Pass | Backtest | Paper | Backtest / paper | Round trips |
   |---|---|---|---|---|
   | PSO.US stretch_reversion | 0.683 | 0.420 | 1.63 | 41 |
   | CHFSGD stretch_reversion | 0.428 | 0.102 | 4.19 | 41 |
   | CHFZAR stretch_reversion | 0.901 | 0.878 | 1.03 | 38 |
   | MCK.US stoch_rsi | 1.028 | 1.362 | 0.75 | 97 |
   | CHRW.US rsi_reversion | 0.698 | 0.828 | 0.84 | 22 |
   | AIQUY.US divergence | 0.730 | 0.846 | 0.86 | 25 |

   The two daily stretch reversions on PSO and CHFSGD keep only 0.61 and 0.24 of their judged Sharpe under the
   live engine's fill.

## 3. Candidate placements, break-tested

**A. Replay on ADMISSION, counted as forward evidence** (the register's own plan for L02: *"the evidence count for
a sized strategy comes from replays rather than from calendar-speed paper"*). **BREAKS.**
- The window replayed is the judge's holdout, the very window the pass was SELECTED on. A replay of it is not
  independent of the selection, so counting it as forward observations re-uses the holdout as evidence of the
  thing it selected. The 14 of 14 sign agreement is exactly what that predicts: it measures two conventions
  reading one window, not an edge.
- A reservation written at spawn would label these replays ADMISSIBLE under CL-59's rule, since the reservation
  precedes the first look. That label is about snooping by the FAMILY. It says nothing about selection by the JUDGE
  on the same bars.
- So the break is in the register's plan, not in the module: an admissible replay of the selection window is
  still not forward evidence.

**B. The replay REPLACES the judge's holdout convention** (the holdout scored through `step_paper` rather than
`single_returns`). **BREAKS as a build now.**
- It re-scores every cell, and addendum 643 forbids re-judging a PASSED cell on held-out data.
- It moves the pool every deflated score and KC4 compare against.
- It is a new gate, which is Hussain's ruling.
- What survives: the paper engine IS the convention live money trades on, so this is the right destination for a
  gate, reached only through a shadow first (R-GOV2 §4).

**C. The replay in the SAME ACT as the judge's holdout read, recorded beside the verdict** (a shadow block on every
judged row and one row in `pit_replays.jsonl`). **SURVIVES.**
- It reads the same bars in the same act, with no decision between the reads, so it adds no adaptive look. That is
  the condition under which re-using a holdout does not leak (Dwork et al. 2015).
- It records paper-engine Sharpe, round trips, sign agreement with the judge, the permutation p (`timing_skill`,
  CL-58's caller) and the admissibility label.
- It decides nothing. It costs about 0.4 s per cell (14 cells in 5.4 s), against about 1,100 judged cells in five
  weeks.
- It gives the estate, on every future pass, the number a gate would need: whether the judged edge survives the
  live engine's fill.

**D. A nightly replay of every registered strategy.** **BREAKS.** Each run is another look at a consumed window,
so the one-look rule refuses the second. A single run is placement A.

**E. Reservation written at SPAWN** (`holdout.reserve_dated` at a cell's first visit, before its first holdout
read). **SURVIVES**, recorded only. It makes CL-59's label checkable for every new cell. It is also the
precondition for the only placement that could give genuinely unseen replay evidence (F).

**F. A THIRD window the judge never reads** (development, then the judge's holdout, then a replay-only test
window). **The only route to the register's goal**: more trips per verdict from history, honestly.
- It conflicts with §46.9 (*"contiguous most-recent holdout"*): the replay window would have to be the most recent
  bars. That makes it a §51 amendment and Hussain's call.
- It shortens the development span and the holdout, and Hansen and Timmermann (2012) show the choice of a split is
  itself minable.
- Not proposed for a build. Named with its cost, and with a simulation owed before adoption.

## 4. Research at the breaks, graded

| Source | Grade | Finding | Bears on |
|---|---|---|---|
| Dwork, Feldman, Hardt, Pitassi, Reingold & Roth (2015), "The reusable holdout", *Science* 349 | A | A holdout leaks through ADAPTIVE re-use: a decision taken between reads | C is safe (same act, no decision between), and A is not (the pass decision sits between the judge's read and the replay) |
| Arnott, Harvey & Markowitz (2019), "A Backtesting Protocol in the Era of Machine Learning", *J. Financial Data Science* | A | No true out-of-sample exists for a window the researcher has lived through | A's evidence claim, and CL-59 ruling 2's default |
| Bailey, Borwein, Lopez de Prado & Zhu (2017), "The probability of backtest overfitting", *J. Computational Finance* | A | Selection on a window inflates that window's performance | A's evidence claim |
| Hansen & Timmermann (2012), "Choice of sample split in out-of-sample forecast evaluation" | A | The split point can be mined, and more windows are more choices | **Argues against F** |
| Hastie, Tibshirani & Friedman (2009), *Elements of Statistical Learning* §7.2 | A (textbook) | A test set never used for selection is the only unbiased estimate | **Argues for F** |
| Lehmann (1990) *QJE*; Jegadeesh (1990) *JF*; Conrad, Gultekin & Kaul (1997) *JBES* | A | Much of short-horizon reversal profit is bid-ask bounce, which "skip a bar" removes | Explains PSO and CHFSGD losing 39% and 76% under the engine's extra bar |
| Nagel (2012), "Evaporating liquidity", *RFS* | A | **Argues the other way:** reversal returns are real pay for providing liquidity, not an artefact | Answered: a TAKER fill one bar late, the live engine's, cannot earn a liquidity provider's pay. Either way the judged figure overstates what this account can trade |
| Pardo (2008), *The Evaluation and Optimization of Trading Strategies* | B (sells trading-system consulting and software) | Treats walk-forward out-of-sample as validation even across design iterations | **Argues for A**; answered by Dwork and by AHM above |
| Brown, Goetzmann, Ibbotson & Ross (1992), "Survivorship bias in performance studies", *RFS* | A | A universe chosen from today's survivors biases historical performance | The universe half (step 5) |
| Vendor adjusted-close documentation (EODHD) | B (sells the data) | Adjusted closes are recomputed with every action known today | `pit_reconstructor`'s reason. Materiality unmeasured (E) |

Decided on A, with B shaping only where marked. No C relied on.

## 5. The refined design

1. **The point-in-time replay sits INSIDE the creation judge's act, as a shadow (placement C).** It is called from
   `judge_survivor` right after the holdout read, on the same bars, by the shipped `step_paper` into replay stores.
   It writes one `pit_replays.jsonl` row and a `paper_replay` block on the judged row. **It DECIDES nothing.** It
   ANSWERS, on every judged cell, whether the edge the judge scored survives the live engine's fill. The tester
   loop does NOT call it on admission (A and D break).
2. **The reservation sits at SPAWN (placement E):** `reserve_dated` at a cell's first visit, before its first
   holdout read. It records only.
3. **A gate on the replay is a later ruling, pre-registered now as E:**
   - candidate: "a pass also needs the paper-engine holdout Sharpe to clear the judge's bar";
   - earned in shadow when at least N creation passes carry the block;
   - its re-open condition stated in advance: passes whose paper-engine holdout fails while the judge's holds,
     then measured in T1.
   - Today zero passes would carry it. On the 14 historical cells, it would have failed CHFSGD (0.10) and possibly
     PSO (0.42), depending on the bar.
4. **The walk-forward needs no new wiring for the judge.** It is recorded on every judged row since 2026-10-08
   (addendum 620's ruling, carried out). Addendum 620's re-open condition reads itself once creation passes carry
   folds, and none does yet. One recorded addition is worth having: `compare_windows` (anchored against rolling,
   the module's own regime diagnostic) is not on the block. `measurement_runner` stays the library backtest's path.
5. **`pit_reconstructor` sits in the replay's series load (and, if material, the judge's), for equities with
   corporate actions.** Wiring waits on a measurement (E): the replay of the US, LSE and KO cells on as-of-date
   prices against today's adjusted series. FX and crypto have no actions, so CHFSGD and CHFZAR are unaffected.
6. **The universe half sits at SPAWN, not in the replay.** It decides which instruments a cell could have chosen
   at a window's start. The departure path still reads one status on every node. It does not touch the six, which
   are named instruments, and it is its own row.
7. **The six live reversion passes: no status changes.**
   - Addendum 643: a PASSED cell is never re-judged on held-out data.
   - Every replay of the six reads UNRESERVED, so CL-59 ruling 2's default excludes it from sizing.
   - One-time replay rows can be recorded, labelled UNRESERVED, as already measured in section 2.
   - What it tells T1: PSO's and CHFSGD's paper results should be expected near 0.4 and 0.1 Sharpe, not their
     judged 0.68 and 0.43. Whether `forward_judge` reads the paper-engine figure as its expectation is a decision,
     and so a ruling.

## 6. What decides, what records, and the rules

- **Records only:** the replay shadow (C), the reservation (E), the fold signs (620, already), `compare_windows`,
  and the six's one-time rows.
- **Would decide, each Hussain's ruling:** a replay gate at creation (3); the forward judge reading the
  paper-engine expectation (7); a third window (F, a §51 amendment).
- **One-look:** the replay runs in the judge's act or not at all. A replay of a consumed window outside that act is
  refused by `record_replay` unless counted as a relook, and a counted relook can only un-pass (addendum 380).
- **Reserved window:** reserved at spawn, before the first read. "Admissible" means not snooped by the family. It
  never means "not selected on".

## 7. Simulation

None is needed for the recorded-only wiring: a shadow that gates nothing cannot move a pass rate. Two
simulations are owed before either option that decides:
- the replay gate (3): pass rates of null and real edges under the same-bar and engine conventions, in the
  addendum-620 style;
- the third window (F): the power lost against the selection bias removed.

Both are pre-registered here as E.

## 8. The seven-item break-test of the refined design

- **Reused holdout:** the design rests on it. C reads in the same act, and A's evidence claim is refused.
- **Hindsight labels:** the replay's regimes are causal (`filtered_labels`).
- **Small N per cell:** 5 of 14 historical cells hold fewer than 30 round trips in the window, so a future gate
  needs a trips floor.
- **Uncounted trials:** the replay is not a trial (no seventh TrialType). A relook is counted.
- **Cost differences:** the replay charges the live engine's full side cost, which is the point.
- **A settled ruling it re-opens:** none. Addendum 620 stands, 642 and 643 are honoured, and CL-59 ruling 2 is still
  provisional and goes with this ask.
- **An existing module it duplicates:** none. It calls `pit_replay`, `holdout.reserve_dated` and `walk_forward`
  as built.

**Agreement:** code, vault and research agree that the replay is built and unwired, and that the live engine's fill
is the convention that matters. They **disagree** on what a replay is FOR. The vault (L02's done-means) counts it
as sizing evidence; the research and our own 14 of 14 say a replay of the selection window cannot be. The design
follows the research and asks Hussain to correct the register's done-means.

*Dated addition, 2026-11-18 (session A6, F74 / CL-322; a restatement, not new research):* this note grades
its sources in a table whose grade sits in a later column, and `tools/r24_conformance.py` reads a grade only in a
table's FIRST column. The rows below copy this note's OWN grades, unchanged, each citing the line it restates.
No source is added and none is regraded.

| Grade | Source, as graded in this note |
|---|---|
| A | Dwork, Feldman, Hardt, Pitassi, Reingold & Roth (2015), "The reusable holdout", *Science* 349 (line 119) |
| A | Arnott, Harvey & Markowitz (2019), "A Backtesting Protocol in the Era of Machine Learning", *J. Financial Data Science* (line 120) |
| A | Bailey, Borwein, Lopez de Prado & Zhu (2017), "The probability of backtest overfitting", *J. Computational Finance* (line 121) |
| A | Hansen & Timmermann (2012), "Choice of sample split in out-of-sample forecast evaluation" (line 122) |
| A | Hastie, Tibshirani & Friedman (2009), *Elements of Statistical Learning* §7.2 (line 123) |
| A | Lehmann (1990) *QJE*; Jegadeesh (1990) *JF*; Conrad, Gultekin & Kaul (1997) *JBES* (line 124) |
| A | Nagel (2012), "Evaporating liquidity", *RFS* (line 125) |
| B | Pardo (2008), *The Evaluation and Optimization of Trading Strategies* (line 126) |
| A | Brown, Goetzmann, Ibbotson & Ross (1992), "Survivorship bias in performance studies", *RFS* (line 127) |
| B | Vendor adjusted-close documentation (EODHD) (line 128) |
