# R-CL774-1: does the timing permutation become the leak gate's criterion, and what is R-CL-18's MinTRL-sized held-out window — the four steps

Session A10, worktree wt-A10, 2026-12-02. F217-TIMING-LEAK-AND-ROLLING-HOLDOUT, row CL-774 (carries register L28 (a) and (d), `CR-SELECTION-SHADOW`; L32 (c) is the same item as (d)). Dispatched from batch B-2026-12-02. Ruling cell: *"YES — (a)'s second half: whether the timing permutation becomes the gate's criterion"*.

**Four-step: step 3 of 4**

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

*Dated correction, 2026-12-02, same session:* the MinTRL figures above were taken from a run of `research/measure_cl774_mintrl_window.py` made before its write was routed through `gate_report.write_record`, which the commit route required. The committed `research/R-CL774-gate/mintrl_window.json` is a re-run a few minutes later, and the live store had gained one judged row in between: **7,086 rows, 1,409 cells, 1,074 daily cells** (not 7,085, 1,408 and 1,073), and "whole series could host it" reads 1,074 at daily. Every other figure in the table, and every conclusion drawn from it, is unchanged.

## 2. Step 2: sources at the breaks, fetched and quoted

The graded table, with each quote's location, is `research/R-CL774-gate/sources.md`. It is a research leg's return, fetched 2026-12-02. **Not reached** (paywalled or blocked): Masters 2018 and 2020, Aronson 2006, Hansen 2005, López de Prado AFML ch. 7 and 11. Masters stays *cited and not quoted*, as `research/R-F01-selection-overfit.md` already recorded.

### 2.1 At A1's and A2's breaks: is a permutation statistic a leak detector?

- **A, White 2000 (Econometrica 68(5)).** Data snooping *"occurs when a given set of data is used more than once for purposes of inference or model selection"* (abstract, p.1097). The Reality Check is valid over *"a collection of l model specifications"* that *"has been specified"* (s3, p.1109). A per-candidate permutation that holds the selection fixed is outside that condition. This is what the plant store shows: a leaked pick's p falls even on the NULL pairs (18 of 24).
- **A, Bailey, Borwein, López de Prado and Zhu (PBO).** *"we refer to overfitting in relation to the strategy selection process, not a strategy"* (s2.1); *"this procedure does nothing to evaluate the correctness of a backtest"* (s5.2). This agrees with R-F01's bit-identical PBO.
- **A, Kaufman, Rosset and Perlich, Leakage in Data Mining.** Detection *"is often infeasible"* by brute force and needs domain knowledge (s5). Time-based separation *"is physically impossible to circumvent"* (s4.2). Avoidance comes first.
- **E, bioLeak (arXiv 2604.10965, preprint) — the nearest thing to the other side.** It is the one source found that uses a permutation statistic as a leakage diagnostic, and it says it is not leak-specific: *"the permutation-gap test detects prediction-label association rather than leakage specifically"* (s6.2).
- **C, practitioner code and newsletters (mcpt; Malizzi).** These re-run the optimiser inside each permutation: *"You must allow it to search again."* That is practice only, never leaned on.

**What the sources say at A1 and A2:** no source read uses a permutation statistic to detect a holdout leak, and none argues one can. The one that tries says it measures association. The estate's +1.326 sd is our own D, measured on a construction the plant store now shows to have the opposite sign. A2's paired reading is a harness measurement, not a detector, and the sources say nothing against recording it (A3).

### 2.2 At D0, D1 and D2's breaks: what MinTRL is, and how big a holdout

- **A, Bailey and López de Prado 2012, The Sharpe Ratio Efficient Frontier (J. of Risk 15(2)).** MinTRL answers *"How long should a track record be in order to have statistical confidence that its Sharpe ratio is above a given threshold?"* (s4, p.11). It is computed on an OBSERVED Sharpe, eq. 13: 1 + [1 - g3 SR + (g4 - 1)/4 SR^2](Z/(SR - SR*))^2, infinite where SR <= SR*. The paper sizes a track record a priori only in its s5 example, at hypothetical Sharpe ratios: *"a 2.73 years track record is required for an annualized Sharpe of 2 to be considered greater than 1 at a 95% confidence level."* D0's retry bar applies the ex post form to the FAILING read, so a fail can never earn its retry. D2 applies the s5 form at a stated target, which is the paper's only sizing use, illustrated rather than set out as a method.
- **A, Bailey and López de Prado 2014, The Deflated Sharpe Ratio.** *"The more times we apply holdout, the more likely an invalid strategy will pass the test."* Each retry is a trial, which is addendum 643 (3), already built (`COUNTED_RETRIES`).
- **A, Dwork et al. 2015, the reusable holdout.** *"in practice the holdout dataset is rarely used only once."* Reuse is admissible under a budget, and tolerance *"scales as 1/sqrt(n)"*. That supports a retry that is counted and spaced, not a ban.
- **A, Harvey and Liu 2015; Arnott, Harvey and Markowitz 2019 — argue against.** *"In holding out some data, researchers increase the chance of missing true discoveries"*; *"the only true out of sample is the live trading experience"*; *"The sample should never change after the research begins."* That last quote cuts against D1, which redefines the sample, and not against D2, which adds new data after the verdict of record.
- **A (preprint read), Cerqueira, Torgo and Mozetič — argues for the status quo.** A fixed, time-ordered split (70/30 by design) gives the most accurate estimates for non-stationary series. That supports keeping the 25% first-read boundary (D0's first half, D2's).
- **A, second-hand:** the PBO paper's floor, *"hold-out should not be applied to an analysis with less than 1,000 observations"*. The median 25% holdout is 1,985 bars at daily and 694 at 4h, so the 4h median is under that floor. That is recorded here, not acted on.

**What the sources say at D0 to D3:** no source derives 75/25, and no source sizes a holdout by MinTRL. MinTRL sizes a TRACK RECORD, and its a priori use needs a target Sharpe the paper treats as hypothetical. D0's use of it ex post on the failing read is the one use the paper's own algebra makes impossible (infinite at SR <= 0). D2 is the paper's s5 form, plus Dwork's counted reuse, plus addendum 643's embargo. Its target Sharpe has no source and is a number for Hussain.

### 2.3 What the sources change against step 1

Nothing step 1 broke is rescued. A1 breaks on direction, and the sources add that the method was never a detector. A2 breaks on information, and the sources add that no criterion of this kind exists in the literature. A3, D2 and D3 survive. D1 now also breaks on Arnott, Harvey and Markowitz s3(a).

## 3. Step 3: refined options and the recommendation

### 3.1 What every refined option keeps

- The verdict of record is the first read (addendum 642). A later read of the same held-out data never turns a fail into a pass.
- A PASSED cell is never re-judged on held-out data (643 (1)).
- Every retry is a counted trial (643 (3); `holdout_discipline.COUNTED_RETRIES`).
- The 25% first-read boundary (`holdout.boundary_for_dated`) is unmoved. Moving it re-judges every past verdict, which D1 broke on, and the one source for the status quo (Cerqueira et al.) supports a fixed time-ordered split.
- `selection_overfit` stays SHADOW (`gates` is the literal False).

### 3.2 The refined options

**(a), the ruling's own question.**

- **Ra-1, recommended: the timing permutation does NOT become the leak gate's criterion. It is recorded on the plant pairs weekly, beside the g2 level.**
  - `scripts/plant_strategies.py` `judge` keeps the judge's own `selection_overfit.timing` block on every verdict row, plus the same test on the holdout window (the measuring script's form).
  - `adaptive_apex/health/plant_weekly.py`'s tally reports the paired timing reading beside the g2 level: the pairs whose leaked p is lower, the shift in sd, and the 0.05 counts each side. `HC.plants.leak`'s state is still decided by the g2 level alone.
  - `selection_overfit.py`'s claim *"The timing permutation can"* is struck in place, with a dated note citing this measurement. A struck claim is kept and corrected, not deleted.
  - CL-29's disposition reads: the leak is PREVENTED by procedure (the candidate basis is a priori, `tests/test_f92_candidate_basis.py`; the replay-path proof, `adaptive_apex/research/replay_proof.py`), and MEASURED by the paired plant reading. No per-cell detector exists, in the estate or in the literature read.
- **Ra-2: Ra-1 without the docstring correction.** Rejected. It leaves a refuted claim in the module that a later session would read as the reason to make timing a gate.
- **Ra-3: a door at 0.05.** Broken in step 1: it admits 31 leaked against 10 honest.

**(d).**

- **Rd-1, recommended PROVISIONAL: the RETRY block is MinTRL at a stated target annual Sharpe, computed with the failing row's own holdout skew and kurtosis, behind addendum 643's one-maximum-holding-period embargo. The first-read boundary is unchanged.**
  - The target is one named constant, `RETRY_TARGET_SHARPE_ANNUAL = 1.0`, chosen a priori: the plant harness's strongest DRIFT and its TREND perfect-follower strength (`scripts/plant_strategies.py` PLAN). It is the edge the judge is TESTED to find, so a window sized for it can see one.
  - It is converted per interval by `bars_per_year` (iid scaling, the judge's own convention). Bailey and López de Prado's s5 sizes the same way, at a hypothetical Sharpe.
  - At daily it is about 711 bars (2.8 years); at every interval, about 2.7 calendar years.
  - Each row carries the bar it was held to, its basis, and the date a retry becomes possible.
- **Rd-2, the record only (D3).** It carries the target-sized MinTRL and the retry date on each failed row and leaves the bar as built. This is the fallback if Hussain declines a target.
- **Rd-3: the target is the G6-2 edge bar instead.** Not taken. §43 G6-2 is a lower 95% bound on realised NET Sharpe over a pre-registered window, not a point Sharpe, so turning it into a target would itself be a new number.

### 3.3 Break-test before adopting (addendum 411's seven items)

| Item | Ra-1 | Rd-1 |
|---|---|---|
| reused holdout | none: records only | a retry reads ONLY bars after the seam plus the embargo, which no earlier read saw (643 (2)) |
| hindsight labels | the sealed truth is read after every verdict, as the harness does | none: the target is fixed before any retry exists |
| small N per cell | the reading is paired over 82 to 96 pairs a week; it is never a per-cell verdict | the block IS the N guard: MinTRL at the target is the length a true edge of that size needs |
| uncounted trials | none: it decides nothing | each retry is counted (643 (3), built) |
| cost differences | none: same judge, same costs | the retry runs the whole judge with the registry's costs at its own date |
| a settled ruling it re-opens | none. R-CL-23 and addendum 620 rule readings RECORDED, not doors; Ra-1 is one more recorded reading | **ADDRESSED, AND THE ASK.** 643 says *"a MinTRL-sized block"* and names no target. The code chose the failing row's own ex post MinTRL, which the source's algebra makes infinite at SR <= 0. Rd-1 changes WHICH MinTRL, not the ruling, so it is a reading of 643 put to Hussain, not a re-opening of it |
| an existing module it duplicates | none. It extends `plant_strategies.judge`'s `rec` and `plant_weekly`'s tally; no new module | none. It changes `holdout_discipline`'s required-observations computation in place; `selection_overfit` and `walk_forward` are untouched |

**Rd-1's live effect is measured by step 4, not assumed here.** `holdout_discipline` already measured the holdout rolling forward by a median of 7 observations between adjacent reads (min 5, max 122), against about 711 bars needed at daily. If that holds, no cell reaches RETRY_ALLOWED for years and a provisional build moves no verdict now. Step 4's pre-registered replay over every judgement on the stores counts the RETRY_ALLOWED decisions and the verdicts changed under Rd-1. Any count above zero is reported as it falls, and makes the build's live effect the thing Hussain rules on first. (A first draft of this paragraph dated the first reads from `run_on`. That field is the data's date, not the judgement's, so the claim was withdrawn before it was committed.)

### 3.4 The recommendation

**R-CL774-1 (a): Ra-1.** The timing permutation does not become the gate's criterion. It is recorded on the plant pairs weekly, beside the g2 level, and the refuted claim in `selection_overfit.py` is corrected. Basis: on the real judge the reading points the wrong way for a per-cell criterion (31 leaked against 10 honest at 0.05). Paired, it carries the same fact as g2 (66 against 65 of 82). No source read uses a permutation as a leak detector (White 2000, PBO, Kaufman et al., all A; bioLeak, E, argues against).

**R-CL774-1 (d): Rd-1, PROVISIONAL.** Retry after MinTRL at a target of 1.0 annual Sharpe; first read unchanged. The target is the new number Hussain rules. Fallback if declined: Rd-2. Break-test: as in 3.3, and step 4's replay.

## 4. Step 4: pre-registration (committed BEFORE its gate `scripts/mc_cl774_retry_window.py` exists)

Written before any gate code or result. What follows is fixed here, and the results section reports against it as it falls.

### 4.1 The mechanism under test (Rd-1)

- `holdout_discipline.decide`'s retry block becomes **MinTRL at `RETRY_TARGET_SHARPE_ANNUAL = 1.0`** (chosen a priori, section 3.2).
- It is computed per bar as 1.0 / sqrt(bars_per_year), with the MOST RECENT read's own holdout skew and raw kurtosis (`performance.holdout`), by Bailey and López de Prado (2012) eq. 13 against SR* = 0 and z = 1.6448536269514722 (cited).
- A read whose most recent row carries no holdout moments or no `bars_per_year` is **UNDECIDABLE**. There is no default, by the module's own rule that unknown is not zero.
- The embargo (643 (2)), the PASS_STANDS rule (643 (1)), the clamp (642) and the counting (643 (3)) are unchanged.
- D0 is the module at the commit this pre-registration lands on.

### 4.2 Plants (each must be RED under D0 or Rd-1 as stated), and the twin

Each plant is a synthetic cell: PriorRead rows built in the gate, never written to a store.

- **P-ROLL**, a FAILED record whose holdout Sharpe is <= 0. A new read has rolled forward by MinTRL(1.0) + embargo + 1 bars.
  - D0: FAIL_OF_RECORD_STANDS (its own MinTRL is inf).
  - Rd-1: RETRY_ALLOWED.
  - This is the plant that separates the two.
- **P-SHORT**, the same cell rolled forward by MinTRL(1.0) + embargo - 1 bars. FAIL_OF_RECORD_STANDS under both.
- **P-PASS**, a PASSED record, rolled forward by any amount. PASS_STANDS under both.
- **P-NOMOMENTS**, P-ROLL's cell with the holdout moments removed. UNDECIDABLE under Rd-1.
- **Twin T-HEALTHY**, P-ROLL's cell rolled forward 0 bars, the same-day re-read the loop makes. FAIL_OF_RECORD_STANDS under both, quiet.
- The plants' skew and kurtosis are drawn from the live stores' holdout moments under a seed: the FIXED seed 774 and a FRESH seed given on the command line, distinct from 774 (a fresh seed equal to the fixed one is refused). Every plant must behave as stated under both seeds.

### 4.3 Replay over the stores

Every cell's judgements in `data/loop_state/bg_passes.jsonl` and `bg_failures.jsonl`, in `read_prior`'s order. Each read k is decided on reads 0..k-1 and read k's own observation count, under D0 and under Rd-1. Reported per decision class under each, then:

- **R1:** the number of recorded verdicts the clamp changes under Rd-1.
- **R2:** the set of PASSED cells under Rd-1, against D0's.
- **R3:** the number of RETRY_ALLOWED decisions under Rd-1, with the cells named.
- **R4:** for each failed cell, the bars still to roll before a retry under Rd-1, as the median and the minimum, per interval.

### 4.4 The decision rule (fixed now)

- **BUILD Rd-1 PROVISIONAL** if every plant behaves as 4.2 states under both seeds, AND R1 = 0, AND R2 is identical.
- **If R3 > 0**, the build still lands provisional, but those cells are the first line of the ask. Rd-1 then has a live effect now: a failed cell retries on the next sweep. The gate reports R3 as it falls.
- **If any plant misbehaves, or R1 > 0, or R2 differs: NO BUILD of Rd-1.** Rd-2 (record only) is built instead, and the result is reported as it fell.

### 4.5 (a), Ra-1's own check, fixed now

Ra-1 builds a tally of the paired timing reading. That tally, run over `research/R-CL774-gate/plant_timing_20261108.jsonl` (committed at 29f6bbf3), must reproduce the step-1 figures:

- 66 of 82 differing pairs with the leaked development p lower;
- a shift of -0.634 sd;
- 31 against 10 at 0.05.

It is a test in the build, not a gate, and it moves no state: `HC.plants.leak`'s outcome is still decided by the g2 level.

*Dated note, 2026-12-02, after the results (session A10; `tools/ask_readiness.py` G1 reads the pre-registration's body, and the gate's path stood only in its heading):* the gate this pre-registration governs is `scripts/mc_cl774_retry_window.py`, as its heading above says, committed alone at 8a815bd2 after fe00af58. This note adds that pointer and changes no pre-registered term, plant, measure or rule.

## 5. Step 4 results, against the pre-registration at fe00af58 (gate committed alone at 8a815bd2)

Run: `py -3.14 scripts/mc_cl774_retry_window.py --seed 20261202 > research/R-CL774-gate/run_8a815bd2.json`. The fresh seed is 20261202 (the run day), distinct from the fixed 774. Read-only over the live stores: 4,820 cells, 7,086 rows, and 1,365 distinct (skew, kurtosis) pairs in the plants' moment pool.

**Verdict, by the rule in 4.4: BUILD Rd-1 PROVISIONAL.**

- **Plants, both seeds, all as pre-registered:**
  - P-ROLL: D0 FAIL_OF_RECORD_STANDS, Rd-1 RETRY_ALLOWED. This is the separation.
  - P-SHORT: FAIL_OF_RECORD_STANDS under both.
  - P-PASS: PASS_STANDS under both.
  - P-NOMOMENTS: D0 FAIL_OF_RECORD_STANDS, Rd-1 UNDECIDABLE.
  - T-HEALTHY: FAIL_OF_RECORD_STANDS under both, quiet.
- **R1, verdicts the clamp changes under Rd-1: 0.**
- **R2, passed cells: identical, 49 under both.**
- **R3, RETRY_ALLOWED under Rd-1: 1**, the cell CTAS.US|stoch_rsi|1d. **D0 also allows it (D0 RETRY_ALLOWED 1, the same cell), so it is not Rd-1's live effect.** It is a defect in D0, reported as it fell:
  - The cell's reads are 2026-09-18 (FAILED, 2,244 holdout observations), 2026-10-13 (a PRESAMPLE_RETRY with 335 observations, the pre-sample block) and 2026-11-06 (2,253 observations).
  - `decide` rolls the 11-06 read against the most recent read, so rolled = 2,253 - 335 = 1,918, against a required 472: RETRY_ALLOWED.
  - Against the forward holdout only 9 bars were new. The clamp kept the verdict FAILED, but the read happened and was counted as a retry.
  - Logged through the door as its own row in this cluster (section 5.1).
- **Decision counts:**
  - D0: FIRST_READ 4,820, FAIL_OF_RECORD_STANDS 541, PASS_STANDS 9, RETRY_ALLOWED 1, UNDECIDABLE 1,715.
  - Rd-1: FIRST_READ 4,820, PASS_STANDS 9, RETRY_ALLOWED 1, UNDECIDABLE 2,256.
  - **All 541 of D0's fail-stands become UNDECIDABLE under Rd-1**, because the most recent row of each predates the `performance` block that carries the holdout moments: only 1,410 of 7,086 rows carry them.
  - The refusal is the same (UNDECIDABLE is not in MAY_JUDGE), so no read is allowed that D0 refused. What changes is the reason recorded: "the moments are unknown" in place of "the fail stands".
  - The pre-registration fixed "no default" for missing moments, and that is kept. From the first sweep after the build, every new row carries the moments, so the UNDECIDABLE share falls as cells are re-read.
- **R4, bars still to roll before a failed cell's retry under Rd-1** (MinTRL at Sharpe 1.0 plus the embargo, median / minimum):

  | interval | failed cells | median bars | minimum bars |
  |---|---|---|---|
  | 1d | 1,073 | 770.8 | 343.9 |
  | 4h | 141 | 6,240.1 | 4,988.1 |
  | 8h | 93 | 3,191.8 | 2,684.5 |
  | 1h | 44 | 24,268.2 | 21,669.9 |
  | 15m | 13 | 96,122.5 | 88,763.7 |

  A daily failed cell waits a median of about 3 years of new bars and at least about 1.4 years. Measured against D0's median own-MinTRL of 9,910 bars (39 years), and infinite on every non-positive holdout, the window now rolls, as R-CL-18 says it should. **The live act, a retry actually judged, is at least 1.4 years away on every cell.**

### 5.1 What the results add to the ask

1. Rd-1's target (Sharpe 1.0) is the new number Hussain rules on. Its fallback is Rd-2 (record only).
2. The one RETRY_ALLOWED on the record is D0's defect, the PRESAMPLE roll. It is fixed within this cluster as engineering (no ruling: a pre-sample read's length is not the forward holdout's, by CL-41 (i)'s own words *"strictly before every bar the cell's series held"*).
3. Ra-1 (the timing reading recorded, not a criterion) needs no number. The ruling cell's question is answered NO on the store and on the sources.
