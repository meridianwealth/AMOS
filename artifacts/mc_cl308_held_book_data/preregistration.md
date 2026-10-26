# CL-308 — pre-registration of the remedy simulation (written 2026-10-26, before the first run)

**Question.** A held-book member's series carries a data defect station 1's GATING checks find. Which remedy gives
g4's pair (lower-tail exceedance correlation, `tail_correlation.tail_correlations`, q = 0.10, floor 60 joint) the
reading closest to the one the CLEAN series would give, without fabricating a measurement?

**Remedies compared** (defects found by the shipped `held_book.member_data` detector in every arm, so detection is
held fixed and only the use of it varies):

- `as_read` — replay on the observed series (pre-CL-308).
- `exclude` — any defect: the member contributes no pair.
- `cut` — replay on the suffix after the last defect (R-CL308-1 as first drafted).
- `mask` — replay on the observed series; drop the returns on dates inside a defective window, a seam day, and the
  `LOOKBACK` bars after each defect (LOOKBACK = the member rule's slow window, so no signal reads a defective bar).
- `segments` — replay the rule separately on each defect-free segment; union their returns.

**Worlds.** T = 6,000 daily bars; candidate and member asset log returns bivariate Student-t(4), correlation
rho in {0.0, 0.3, 0.6}, daily scale 1%; candidate = long-only over a recent window of 1,500–4,000 bars ending at the
last bar ("recent") or the whole span ("full"); member = MA(10)/MA(40) long/flat rule. Plants on the member's
observed closes: `frozen` (one 22-bar flat run at a uniform position), `quant_seam` (MXNZAR's shape: a prefix of
30–80% scaled 1/1000 and rounded to 4 decimals, then the unit step), `seam` (a pure x1000 step, no quantisation),
`clean` (the twin: no plant). 400 worlds per seed; seeds fixed 7 and 11, fresh = the run day's YYYYMMDD.

**Truth.** The same pair computed on the clean series (full replay, same candidate window).

**Scores, per remedy and plant.** `measured` = share of worlds where the remedy reports a measured pair; among worlds
where BOTH truth and remedy are measured, `MAE` = mean |remedy - truth|; `fabricated` = share where the remedy reports
a measured pair and truth is unmeasured.

**Decision rule, fixed now.** (1) On `clean` every remedy must equal `as_read` exactly (the twin; anything else is a
defect of the remedy). (2) Disqualify a remedy whose MAE on any planted kind exceeds `as_read`'s on that kind.
(3) Among the rest choose the lowest pooled MAE over the three planted kinds; within 0.01 of the lowest, prefer the
higher pooled `measured` share. (4) A remedy with `fabricated` > 0.05 on any kind is disqualified.

**Refutation clause.** If `cut` is not the chosen remedy, R-CL308-1's drafted cut is refuted and the chosen remedy
replaces it before anything is built; if no remedy beats `as_read`, CL-308's provisional is dropped and only the
ruled void is built.

---

## v1 RESULT, recorded before v2 was written (seeds 7, 11, 20261026; 400 worlds each; `mc308_run1.json`)

Twins exact in every arm (rule 1 holds). **Rule 2 disqualifies every remedy:** on `frozen` and `seam` (a step UP)
`as_read`'s MAE is 0.001–0.005, and `cut` (0.038–0.062), `mask` (0.017–0.022 frozen) and `segments` all exceed it, because
dropping bars costs precision and neither defect reaches the LOWER tail. On `quant_seam` every remedy wins
(as_read MAE 0.17–0.21 with 4–6% fabricated measurements; cut/mask/segments 0.04–0.07, 0 fabricated). By the
refutation clause **R-CL308-1's drafted cut is REFUTED**. The finding: quantisation is the harmful defect; a
frozen run and a step-up seam are not, for this statistic.

## v2 — written AFTER seeing v1, declared as such; fresh seeds only (101, 202, 20261027)

**Added plant** `seam_down` (the bars after a uniform point scaled 1/1000 — MXNZAR's 2026-10-12 shape; the
leverage case Devlin, Gnanadesikan & Kettenring 1975 describe), because v1 planted only a step up and so missed the
scenario the research covers.

**Added remedies** `seg_q` (replay separately on each segment between seams and quantised GATING windows; frozen runs
NOT split — v1 measured them harmless) and `cut_q` (suffix after the last seam or quantised window).

**Rule v2, fixed now.** (1) twins exact. (2') a remedy is disqualified if on any planted kind its MAE exceeds
`as_read`'s by more than **0.01** (chosen a priori: correlations are read and recorded to two decimals; a difference
below the second decimal is not one a reader acts on) or its `fabricated` exceeds 0.05. (3) among the rest, the
lowest MAE pooled over all planted kinds (worlds where truth and remedy are both measured), ties within 0.01 to the
higher pooled `measured`. (4) If `as_read` itself is the choice, no general remedy is built.

## v2 on the SHIPPED path — recorded before v3 was written (gate `mc_cl308_held_book_data.py`, seeds 101, 202, 300 worlds)

The simulation's member rule warmed up in 40 bars; the estate's rule warms up in `run_specifications.WARMUP` = 252.
On the shipped path splitting at a SEAM loses 252 bars a segment, and the chosen v2 design FAILS its own rule 2':
`seam_up` MAE 0.018–0.023 against as-read 0.003–0.006 (by more than 0.01); `seam_down` 0.018–0.020 against
0.008–0.031 (mixed). Quantisation still favours the split (0.04–0.09 against 0.23–0.24, none fabricated).
**v2's seam action is REFUTED on the shipped path; its quantisation action is not.**

## v3 — written after the shipped-path run, declared as such; fresh seeds only (303, 404), 300 worlds

**Arms, all on the shipped path** (`held_book_members` + `member_data`, `ma_cross` N=40, WARMUP 252):
`SEAM_ACTION` in {split, drop_step (replay whole, drop the step bar's return)} x `QUANT_ACTION` in {split, drop
(replay whole, drop the window's returns)}, plus as-read. Same plants as the gate.

**Rule: v2's, unchanged** — twins exact; disqualified if any planted kind's MAE exceeds as-read's by more than
0.01 or fabricated exceeds 0.05; then the lowest pooled MAE, ties within 0.01 to the higher pooled paired count.
If no arm qualifies, only the ruled void is built and R-CL308-1 is withdrawn.

## v3 RESULT (seeds 303, 404; `v3_out.json`)

split/split and split/drop: DISQUALIFIED (seam_up 0.015–0.018 against as-read 0.002–0.005). drop_step/split and
drop_step/drop: QUALIFY on every kind (frozen and seam_up equal to as-read; seam_down 0.002–0.006 against 0.010–0.034;
quant_seam 0.043–0.058 against 0.199–0.221; fabricated at most 0.017). Pooled MAE within 0.01 of each other; the
tie-break (higher pooled paired count) chooses **drop_step/drop**: replay the series whole, drop the return of an
unrepaired seam's step bar and the returns inside quantised windows; frozen windows recorded only.
