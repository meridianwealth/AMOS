# R-CL1080 (2026-12-05): what toll multiple survives the development-to-held-out shrink, what it costs in admitted cells, and a pre-registered test on replays nobody has seen

**Row.** CL-1080, cluster F10-LOOP-COST-INPUT, session A13, worktree wt-A13. RESEARCH (S9): **nothing in `config/hunt_config.yaml` changes**; the multiple is Hussain's to set (the row's ruling cell: *"the toll multiple is Hussain's to set, after the four steps measure what survives the held-out shrink"*). Opened at his word, 2026-12-04, "tyes" to taking the admission multiple through the four steps.

**The row's four steps** (vault `05-build/open-items.md`, CL-1080): (1) what multiple survives the development-to-held-out shrink, (2) what it costs in admitted cells, (3) the recommendation, (4) a pre-registration, the gate alone, and results on replays nobody has seen. The ruled four-step order (break every option alone on our stores, graded full-text sources, recommendation, pre-registration then gate then results, each its own commit) is kept; the row's (1) and (2) are measured in step 1 below.

**Four-step: step 1 of 4**

## 0. Frame

**Route (R4).** The claim, with its file and quote: `config/hunt_config.yaml:62`, `min_capture_toll_multiple: 1.0`, *"R1 — BASIS: chosen a priori at 1.0, the arithmetic floor; anything below funds the venue, not the estate"*, read by `scripts/loop_background.py` (`if capture_per_trip < toll_multiple * cost:` refuses the cell) on the DEVELOPMENT span (`fold_refit.capture_per_trip(series, posmap, iidx, [d for d, _ in dated[:dev_n]], ...)`). Step 1 of the routing (our own cached data) answers what the floor does: every judged row records the gate's own figure as `f28.cost_dial_bps` (`creation_feedback.f28_block(capture_per_trip_bps=...)`, fed `capture_per_trip * 1e4` at the gate) beside `cost.round_trip_bps`, and every replayed window can be re-run through the shipped engine (A12's `research/measure_r_cl1076.py`). Step 2 (the docstring) states the floor's own scope: *"the arithmetic floor"*, a break-even bar on the span it is read on. Step 3 (provenance and its scope): **chosen a priori**, and its scope is the development span; clause (c): the declared basis explains why the number is 1.0, never what 1.0 admits held out. That is what this note measures.

**Check what exists (S3).** `capability_inventory.py --check`: `toll_multiple` 4 modules (`research/cost_sensitivity.py`, the standing toll-curve measurement: *"every toll row on bg_progress records the cell's gross capture per trip, which is cost-independent, so 'cells clearing the toll at cost x' is a count"*; three mc_ cost gates, none on the multiple's held-out calibration); `capture_per_trip` 4 (`fold_refit.capture_per_trip`, the ONE copy of the statistic, reused here, not copied); `haircut` 16 (`research/creation_score.py` carries Harvey and Liu's NONLINEAR Sharpe haircut, *"high Sharpes are trimmed modestly, marginal ones heavily — which is precisely why a flat 50% haircut"* is wrong); `shrinkage` 14 (prospecting and taxonomy shrinkage, none on the toll); `selection_decay` none. Our own notes read first: `research/R-CL1076-swing-heldout-lessons.md` (A12: held-out capture per trip median 0.96x cost on 107 ADMISSIBLE windows; its K3 is this row's measurement, descriptive only there), `research/R-CL695-3-pit-capture.md` (development S about twice held-out), `research/R-F198-pilot-trade-unit-wiring.md` (the trade unit is completed round trips).

**Settled rulings this must not re-open.** R-CL695-1 (no core-plus-overlay). R-L02-2 (a replay is never forward evidence for SIZING; this note sizes no position, it calibrates an admission bar). F198 (the trade unit). The F176 / CL-697 rule that the fold refit re-asks the SAME toll statistic (`_fold_select(..., _mult=toll_multiple, ...)`): whatever multiple is set binds the folds too, so a recommendation is for one number used in both places.

**Differential.** Three candidate readings of "admitted cells earn about break-even held out":
- (D1) **flat selection shrink**: held-out capture is a roughly constant fraction s of the development capture the gate read, so a multiple of 1/s restores break-even. Separated by: the ratio held-out / development per window is roughly flat across the development figure.
- (D2) **nonlinear shrink (regression to a mean near zero)**: marginal admits (development just above 1x) shrink most, strong ones least or not at all, as Harvey and Liu's haircut predicts for Sharpe. Separated by: held-out capture against development capture has a slope well below 1 and an intercept near or below zero; a flat multiple then over-cuts strong cells and under-cuts marginal ones less than it seems.
- (D3) **no information**: the development figure does not predict the held-out figure at all (a slope near zero), so no multiple helps; raising it only spends fewer trials at the same held-out mean. Separated by: rank correlation between development and held-out capture near zero, and held-out medians flat across multiples.

**Gap (R3).** Missing: any calibration of the admission multiple against held-out evidence. Today the loop admits a cell at 1.0x its round-trip cost read on the span the rule is tuned on, and nothing measures what that bar means on a window the cell has not seen, so the bar's meaning is "break-even on a flattering span".

**Classification.** Research only. Changing the multiple is a NEW NUMBER in a decision path (FIX_DRILL step 6): parked for Hussain; this note measures, recommends and pre-registers. No config, code path, store or universe changes.

**Pre-mortem.** Assume this fails in a month. Why? (a) **Selection on the y-axis**: the replayed windows are only cells that passed the toll AND the rest of the pipeline and were judged; raising m is read on a population already filtered, and nothing can be said about multiples below 1.0 (no refused cell is ever replayed). Declared, not curable from this store. (b) **Object mismatch**: the gate reads the cell's base candidate; the replay is the judged rule (a selected point or the family's station). Measured both ways in step 1. (c) **Spent windows**: steps 1-3 read windows already looked at; the number is decided only on replays appended after the step-4 pre-registration. (d) **Crypto dominates the answer**: crypto's held-out capture is negative (A12), so a pooled multiple could be driven by one class; reported per class. (e) **Small N**: about 3 to 10 ADMISSIBLE replays a day; the pre-registration fixes N by simulated power or says the read cannot be made.

## 1. Step 1: every option broken alone on our stores, with the row's (1) what survives the shrink and (2) what it costs in admitted cells

**Measured on this tree's live stores, 2026-12-05** (derived from data). `research/measure_cl1080_toll_shrink.py` (read-only), two passes:
- **The engine pass** (`--root LIVE --out`): every row of `data/trials/pit_replays.jsonl` (248, replay_on 2026-11-18 to 2026-12-04) re-run through the shipped engine by A12's `measure_r_cl1076.measure` (imported, not copied), plus, per window: `x_gate` = the judged row's `f28.cost_dial_bps` / `cost.round_trip_bps` (the ratio the toll gate read on the development span, the cell's base candidate); `x_rule` = the same statistic recomputed on the replayed rule's own development span; `y` = the same statistic (`posmap.get(i-1)` truthy, gross log return per COMPLETED round trip, `trade_unit`) on the held-out window of the replayed rule, over the same cost. 247 served (S-BG-30939 not in the cache), **221 usable**: the rebuilt net within 1e-6 of the recorded `paper_net_return` (A12's fidelity rule), with x and y defined.
- **The fast pass** (`--positions-only`): no engine; the per-trip dispersion on each span (for O6) and `cell_effective_trials`.
- All 248 replayed strategies carry `f28.cost_dial_bps`; all are judged FAILED. Population for the cost leg: the 1,433 judged rows in `data/loop_state/bg_failures.jsonl` and `bg_passes.jsonl` (run_on 2026-10-12 to 2026-12-04) that carry both figures; every one has x >= 1.00, the gate's floor, as it must.
- **The windows are spent** (R-CL695-3 O8d): everything below is descriptive and chooses nothing; the number is read only on replays appended after the step-4 pre-registration.

### 1.1 What survives the shrink (the row's (1))

| Set | n | x_gate median | y median | median y / x_gate | Spearman(x_gate, y) | Spearman(x_rule, y) |
|---|---|---|---|---|---|---|
| ADMISSIBLE | 108 | 2.15 | 0.82 | **0.35** | +0.30 | +0.17 |
| ADMISSIBLE equity | 93 | 2.61 | 1.59 | **0.51** | +0.26 | +0.15 |
| ADMISSIBLE crypto | 15 | 1.55 | -1.19 | -0.71 | (n 15) | |
| CONTAMINATED | 113 | 2.77 | 0.32 | 0.14 | | |

Held out, by the development ratio the gate read (ADMISSIBLE; median y with a 95% bootstrap interval, 2,000 resamples, seed 1080, chosen a priori):

| x_gate bin | n | median y | 95% interval | y >= 1 |
|---|---|---|---|---|
| [1, 1.5) | 21 | 0.51 | -0.37 to 1.43 | 9 |
| [1.5, 2) | 31 | 0.24 | -1.33 to 1.59 | 11 |
| [2, 3) | 14 | 0.31 | -1.81 to 3.10 | 6 |
| [3, 5) | 23 | 2.93 | 1.83 to 6.48 | 16 |
| [5, inf) | 19 | 3.11 | -1.98 to 6.63 | 11 |

**What it says against the differential (section 0).** The median cell keeps about a third of its development capture held out (equity about a half): **the shrink is about 2x for equity and about 3x pooled, not the 1x the floor assumes.** It is not flat (D1): cells below x = 3 keep almost nothing (median y 0.2 to 0.5), cells from 3 up keep about 3x cost, and the top bin regresses again (its interval reaches below zero). It is not "no information" (D3) either: x ranks y at +0.30 on ADMISSIBLE windows, and the gate's x ranks better than the selected rule's own x_rule (+0.17), so selection between the gate and the judge adds inflation the gate's figure does not carry. **D2 (nonlinear, marginal admits shrink most) fits best**, which is Harvey and Liu's direction (step 2), on our own object. **Crypto has no information at all**: 0 of 15 ADMISSIBLE crypto windows positive after cost at ANY multiple (the whole column), x itself spans only 1.05 to 2.24.

### 1.2 What it costs in admitted cells (the row's (2))

Share of judged cells a multiple m would still admit (1,433 judged rows; the toll is cost-independent per cell, so this is a count, as `research/cost_sensitivity.py` says of the toll leg):

| m | all (1,433) | non-crypto (1,359) | crypto (74) |
|---|---|---|---|
| 1.5 | 0.86 | 0.88 | 0.53 |
| 2.0 | 0.74 | 0.77 | 0.26 |
| 2.5 | 0.66 | 0.68 | 0.14 |
| 3.0 | 0.58 | 0.61 | 0.12 |
| 4.0 | 0.44 | 0.46 | 0.04 |

**No pass on record is lost at any m**: none of the 57 rows in `bg_passes.jsonl` (2026-08-28 to 2026-10-29: early swing passes and the buy-and-hold rows) carries `f28.cost_dial_bps`, so none has an x to fall below a raised floor; the 1,433 with an x are all FAILED. The cost of a higher m is therefore trials not spent (cells refused earlier, before screen and pilot) and the held-out winners among the removed cells, counted per option below. Cells refused at 1.0 are never replayed, so **nothing on the store says what a multiple BELOW 1.0 would admit**: a declared limit, not curable here.

### 1.3 Each option broken alone

Read on the 108 usable ADMISSIBLE windows (y: held-out capture over cost; "net > 0": the engine's net return after the judge's cost).

| Option | Admits (judged pop.) | ADMISSIBLE kept | median y kept (95% int.) | y >= 1 kept | net > 0 kept | Removed: n, median y, y >= 1 | The break |
|---|---|---|---|---|---|---|---|
| **O1** keep 1.0 | 1.00 | 108 | 0.82 | 53 (49%) | 53 (49%) | none | **Break-even by construction**: the held-out median sits below 1x cost and net > 0 is a coin flip. The a-priori basis ("the arithmetic floor") holds on the development span only (clause (c), section 0). |
| **O2** flat 1.5 | 0.86 | 87 | 1.46 | 44 (51%) | 46 (53%) | 21, 0.51, 9 | Moves the median but barely the hit rate: 1.5 removes the [1, 1.5) bin only, and the [1.5, 3) bins it keeps earn 0.24 to 0.31 held out. Under-cuts the measured shrink. |
| **O3** flat 2.0 (the "2x" of R-CL695-3) | 0.74 | 56 | 2.25 (0.71 to 4.54) | 33 (59%) | 34 (61%) | 52, 0.35, 20 | Better, but keeps the [2, 3) bin (median 0.31). The 2x figure was the selected rule's Sharpe ratio dev/held-out, not the gate's per-trip x, whose pooled shrink is about 3x (1.1). Loses 20 removed cells that cleared 1x held out (38% of those removed). |
| **O4** flat 3.0 | 0.58 | 42 | 3.02 (1.33 to 5.31) | 27 (64%) | 28 (67%) | 66, 0.35, 26 | The only flat value whose kept median interval clears 1x on these windows, and it sits where 1.1's bins change. **Breaks:** it costs 42% of admitted cells (39% of ADMISSIBLE windows) and loses 26 removed cells that cleared 1x held out (39% of the removed); the [5, inf) bin regresses, so "more x is better" does not hold past 5; and the choice of 3 is READ OFF these spent windows (the bin edge), so it is a hypothesis for step 4, not a finding. |
| **O5** a per-class multiple (crypto separate) | crypto 0.26 at 2, 0.12 at 3 | crypto 15 | -1.19 at 1.0; -1.35 at 2.0 | 2, then 0 | 0 at every m | | **No crypto multiple works**: 0 of 15 positive after cost at any m, and x carries no information there. A crypto-only multiple is a crypto exclusion under another name, which is a universe decision and A12's K8 finding (CL-1076), not a toll calibration. Equity alone: m = 2 kept 53 (median y 2.66), m = 3 kept 41 (3.11). |
| **O6** a confidence bound instead of a multiple: admit when the development per-trip mean minus z standard errors clears 1x cost | (fast pass) | z = 1: 30; z = 1.645: 15 | 1.52; 0.83 | 15; 7 | | | **Broken**: it cuts harder than O4 and keeps worse cells (z = 1.645 keeps a median 0.83). The trip dispersion available is the selected rule's (the gate's base candidate's is not recorded), so this reads a proxy; on that proxy, per-trip noise does not separate held-out winners. Measured with 114 development trips at the median: the standard error is small beside the shrink, which is selection and period, not sampling noise. |
| **O7** a multiple rising with trials (Bailey et al.'s expected-max inflation) | | | | | | | **Broken on this store**: `cell_effective_trials` is 2 to 4 on every usable window (2: 76, 3: 26, 4: 6), and the shrink does not grow with it (median y / x 0.32 at 2, 0.45 at 3 to 4). And the gate reads the cell's BASE candidate, which no grid selected, so the inflation the theory prices is not in the gate's figure; it enters after the gate (x_rule ranks worse than x_gate, 1.1). |

**What step 1 settles and what it does not.** Settled on the store: the 1.0 floor admits cells whose held-out capture is below cost at the median; the shrink is nonlinear (marginal admits shrink most); crypto is outside any multiple's reach; a confidence bound and a trials-scaled multiple do not survive. Not settled: which flat value. 2.0 and 3.0 both lift the held-out median above 1x on these spent windows with intervals that overlap, and 3.0's edge is a bin boundary read off the same windows. That is the question step 4 tests, on windows nobody has seen.
