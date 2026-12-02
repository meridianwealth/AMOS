# R-CL774-1: does the timing permutation become the leak gate's criterion, and what is R-CL-18's MinTRL-sized held-out window — the four steps

Session A10, worktree wt-A10, 2026-12-02. F217-TIMING-LEAK-AND-ROLLING-HOLDOUT, row CL-774 (carries register L28 (a) and (d), `CR-SELECTION-SHADOW`; L32 (c) is the same item as (d)). Dispatched from batch B-2026-12-02. Ruling cell: *"YES — (a)'s second half: whether the timing permutation becomes the gate's criterion"*.

**Four-step: step 1 of 4**

## Route (R4, with file and quote)

The claim, with its file and quote. CL-774: *"The timing-permutation leak reading has never run on the sealed plant store's real pairs, and judging still uses a fixed 25% holdout instead of R-CL-18's MinTRL-sized rolling window."*

- Step 1 (our cached data). The plant store holds 192 verdicts per seed (`data/plants/verdicts_20261108.jsonl`), each with 13 keys: `candidate, effective_trials, family, final, g1_doors, g1_state, g2, hermetic, judgement, kc4_pass, kc4_spa_p, symbol, trap`. **`selection_overfit` is not one of them.** `scripts/plant_strategies.py` `judge` builds `rec` from eleven fields of the judge's row and drops the rest. So the reading CL-191 asks for could not be read off the store: it had to be re-run (section 1.1).
- Step 2 (the failing thing's own docstring). `adaptive_apex/research/selection_overfit.py`: *"PBO ... cannot detect a holdout leak. The timing permutation can: it separated the same pairs by **+1.326 sd**. CL-29 is therefore NOT closed by this wiring."* `adaptive_apex/research/holdout_discipline.py`: *"R-CL-18's MinTRL-sized window is still open and the holdout is 25% by count, which is a different open item with its own owner."*
- Step 3 (provenance and its scope). The +1.326 sd is `scripts/mc_f01_selection_overfit.py` I3 on synthetic worlds built so that *"one configuration is given a real edge inside the holdout window"*. `research/R-F01-selection-overfit.md` states the mechanism: *"the leaked pick's edge lives in the holdout, so its development-window timing is ordinary and the permutation correctly reports no timing information where the honest pick looks skilled."* Its scope is that construction, not the plant harness's leak (the candidate chosen on the full series).
- Step 4 (who consumes it). `scripts/loop_background.py` `judge_survivor` calls `so.assemble` on the development window (the `_timing` loop breaks at `dev_end`), and the block is SHADOW (`gates` is the literal False). `adaptive_apex/health/plant_weekly.py` `HC.plants.leak` reads only the g2 level shift. Nothing reads the timing block.
- Step 5 (the store of what happened). `data/health/harness_ledger.jsonl`: `HC.plants.leak AMBER on 2026-11-29: the leaked candidate LIFTS the level on 77/96 pairs (mean g2 shift +0.031)`. That reading is from seed 20261108, 21 days old: the harness has finished no seed since (logged today as CL-1028, F20, owner A8; vault 9f72b477, door efb8db5c).
- Step 6 (the ledger). Addendum 639 RULINGS: *"CL-29 is NOT closed by this fold and its row says so"*. Addendum 643 rules the retry: *"a FAILED cell is re-judged only once its held-out window has rolled forward by a MinTRL-sized block of new bars"*. R-CL-18 (`adaptive_apex/governance/ruling_register.py`, IN_FORCE): *"judging is batched against a MinTRL-sized rolling held-out"*.

The defect claim survives step 6 on both halves: (a) was never measured, and (d) is ruled and not built.

## Classification

Drill step 6. (a): making a reading the leak gate's criterion is a new criterion in a decision path. The row's ruling cell names it, so it is Hussain's. (d): any sizing of the window at a target Sharpe is a NEW NUMBER in a decision path. Shrinking or moving the first-read boundary re-judges past verdicts (CL-192: *"likely HALT class 7"*). Both halves need a ruling. Per the 2026-12-01 rule (a ruling never parks a build), step 3's recommendation is built PROVISIONAL; only the live act waits.

## 1. Step 1: break each option alone, on our stores

### 1.1 What the stores say

**(a) The plant store's real pairs, measured.** `research/measure_cl774_plant_timing.py` re-runs the REAL judge on seed 20261108's sealed series, honest and leaked, inside a temp scratch with the write fence armed. It keeps the judge's own shadow timing block (development window) and the same test on the holdout window. The output is `research/R-CL774-gate/plant_timing_20261108.jsonl`; the reader is `research/analyse_cl774_plant_timing.py`, summarised in `research/R-CL774-gate/plant_timing_20261108_summary.json`.

- **The re-run is the stored run.** g2 reproduces the stored verdicts on 192 of 192 rows, and `final` on 192 of 192. All 192 rows are hermetic. The sealed truth's sha256 matches the manifest (`3713a487...`), and the truth was read after every verdict was written.
- The leak changed the candidate on 82 of 96 pairs and lifted g2 on 77 of 96, the same 77 `HC.plants.leak` reports.

| On the 82 pairs whose candidate differs | development window (the judge's, as wired) | holdout window |
|---|---|---|
| mean timing p, honest | 0.5632 | 0.5599 |
| mean timing p, leaked | 0.3316 | 0.3731 |
| shift (R-F01's statistic, sd) | **-0.634** | -0.549 |
| pairs where the leaked p is LOWER | 66 of 82 | 59 of 82 |
| AUC, leaked p below honest p | 0.6923 | 0.6592 |
| p < 0.05 (KC4's ruled level), honest | 10 | 9 |
| p < 0.05, leaked | **31** | 16 |

By sealed class, the pairs where the leaked development p is lower: TREND 21 of 24, NULL 18 of 24, DRIFT 21 of 36, DECAY 6 of 12.

**The sign is the reverse of the synthetic +1.326 sd.** There, the leaked pick's development timing was ordinary, so its p rose. Here, the leak picks the configuration best on the FULL series, 75% of which IS the development window, so the leaked pick also looks most skilled on development and its p FALLS. On the 24 NULL pairs, where no edge exists, the leaked p is lower on 18. That is selection bias reaching the permutation, which does not re-run the selection inside its null (White 2000, s3: the test is valid over *"a collection of l model specifications"* that *"has been specified"*).

**(d) What a MinTRL-sized window means on the live stores.** `research/measure_cl774_mintrl_window.py` writes `research/R-CL774-gate/mintrl_window.json`. It read 7,085 judged rows from `data/loop_state/bg_passes.jsonl` and `bg_failures.jsonl` and kept 1,408 cells by their first row carrying `performance`. MinTRL is Bailey and López de Prado (2012) eq. 13 against SR* = 0, with each cell's own holdout skew and raw kurtosis, z = 1.6448536269514722 (`deflated_sharpe.MINTRL_CONFIDENCE`, cited). The target annual Sharpe values 0.5 and 1.0 were chosen a priori: they are the DRIFT and TREND strengths the plant harness plants.

| interval | cells | 25% holdout, median bars | MinTRL at SR 1.0 (bars / years) | holdout already that long | whole series could host it | MinTRL at SR 0.5 (years) |
|---|---|---|---|---|---|---|
| 1d | 1,073 | 1,985 | 711 / 2.82 | 957 | 1,073 | 10.98 |
| 4h | 141 | 694 | 5,960 / 2.72 | 0 | 20 | 10.85 |
| 8h | 137 | 1,121 | 2,965 / 2.71 | 0 | 88 | 10.82 |
| 1h | 44 | 2,867 | 23,767 / 2.71 | 0 | 0 | 10.83 |
| 15m | 13 | 9,665 | 95,123 / 2.71 | 0 | 1 | 10.84 |

The retry bar as built is the failing row's OWN MinTRL, from its holdout Sharpe. It is finite on 592 of the daily first rows, with a median of 9,910 bars (39 years), and infinite wherever the holdout Sharpe is at or below zero. That is why `holdout_discipline` replays to RETRY_ALLOWED 0 (its own docstring: *"0 of the 537 decidable pairs clear the bar"*).

### 1.2 (a) A0, as built: timing recorded in shadow on judged rows, dropped by the plant harness, read by nothing

**Breaks on CL-191 itself.** The one reading said to see the leak was never stored where the leak is planted, so nobody could check the +1.326 sd against the real judge. It has now been checked once, by hand. Nothing re-checks it weekly, and the sign it shows on the real judge is the opposite of the claim in the module docstring. A0 also leaves `selection_overfit.py`'s docstring asserting *"The timing permutation can"* detect a leak, which the store now refutes for the harness's own leak.

### 1.3 (a) A1, the timing p becomes a judge door at KC4's ruled 0.05

**Breaks, and in the wrong direction.** On the 82 differing pairs the door would admit 31 leaked candidates against 10 honest ones. It rewards the leak, because the full-series pick is also the development-window pick. As a leak detector it would need to read a LOW p as suspicious, which would reject real skill: TREND, the edge the trend families are FOR, gives the leaked pick a lower p on 21 of 24. A door also needs its own ruling (R-CL-23's sibling: addendum 620 ruled the per-fold signs *"RECORDED ... NOT a door"*).

### 1.4 (a) A2, the timing shift becomes `HC.plants.leak`'s criterion (in place of, or beside, the g2 level)

**Breaks on information, not on direction.** At the harness level the leak is a PAIRED comparison: the harness knows which row is leaked. There, timing separates 66 of 82 pairs (0.80) and g2 lifts 65 of 82 (0.79). The two readings carry the same fact, that the leaked candidate looks more skilled, and timing adds nothing g2 lacks. Inside the judge there is no pair: a single cell's timing p cannot say whether its candidate was chosen on the holdout (AUC 0.69 is a population reading; at any cut, honest cells sit on both sides). R-F01's own I3 measured the SYNTHETIC leak's shift; the real one has the opposite sign, so a criterion fixed on either would mis-score the other.

### 1.5 (a) A3, carry the timing blocks onto the plant verdict rows and print them beside the g2 level, criterion unchanged

**Survives the store, with a stated cost.** It closes CL-191's measurement gap weekly: every seed's pairs carry the reading, so the sign and the size are tracked rather than asserted. It decides nothing. Cost: about 0.4 s per cell of permutation, already paid inside the judge, since the block is computed and only discarded by `rec`. What it cannot do: detect a leak in an unpaired cell. No option here can; that is a finding for step 2.

### 1.6 (d) D0, as built: 25% first-read boundary, retry after a block as long as the failing row's own MinTRL

**Breaks on R-CL-18's word "rolling".** Measured: no failed cell can ever roll (a median of 39 years at daily, infinite on every non-positive holdout). The window is sized by the read it is retrying, so the worse the fail, the longer the wait, and a null cell waits forever. The ruling's *"MinTRL-sized rolling held-out"* is a window, which this never produces.

### 1.7 (d) D1, the first-read holdout itself sized to MinTRL at a target Sharpe

**Breaks twice.** At daily and SR 1.0 the window is 711 bars, SHORTER than the 1,985-bar median 25% holdout on 957 of 1,073 cells. So it shrinks the holdout and moves the boundary of every past verdict, which is CL-192's HALT class. At 1h and 15m no series can host it, and at 4h 20 of 141 can, so most intraday cells would be refused a first read at all. The target Sharpe is also a new number.

### 1.8 (d) D2, keep the first-read boundary; size the RETRY block to MinTRL at a target Sharpe, with addendum 643's embargo

**Survives the store, with a new number.** It moves no recorded verdict: the verdict of record is still the first read. At SR 1.0 a failed daily cell becomes retryable after about 711 new bars (2.8 years). Intraday cells need about 2.7 years of bars, the same calendar span, because MinTRL scales with bars per year. RETRY_ALLOWED comes off zero, about three years out. The target Sharpe is a new number in a decision path, and the ruling's own word is *"MinTRL-sized"*, with no target named.

### 1.9 (d) D3, record only: each failed row carries the MinTRL at a stated target and the date a retry would become possible; the bar is unchanged

**Survives, and moves nothing.** It is honest about the wait. It leaves R-CL-18's rolling window unbuilt.

### 1.10 What survives, and what the sources must answer

- (a): A3 survives; A1 breaks on direction; A2 breaks on information. The open question for step 2: does any source use a permutation statistic as a leak detector, and must the selection run inside the null?
- (d): D2 and D3 survive. The open question for step 2: is MinTRL a window-sizing rule at a target Sharpe or an ex post test, and what holdout size do the sources support?
