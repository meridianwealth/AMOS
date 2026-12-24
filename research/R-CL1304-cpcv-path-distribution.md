# R-CL1304 — a combinatorially purged cross-validation's path distribution, recorded beside the door's single walk-forward path (F300 / CL-1304, session A15, 2026-12-24)

Base: 10d039ce4 (master, synced 2026-12-24 23:20Z). The research leg before the build is
`research/data/R-CL1304/cpcv_research_leg.md` (committed f2516d49, base 755b31a5f); its graded table is
carried in section 7 and not re-fetched. `scripts/fix_loop.py take CL-1304` refused (*"not a live row in the
queue (state absent); only the checker opens rows"*): a door row, as CL-1288 was (addendum 2064).

## 1. Route (R4)

**The claim** (vault `05-build/open-items.md`, row CL-1304): *"No purged k-fold or combinatorially purged
cross-validation (CPCV) exists: selection reads a single out-of-sample path, so a candidate's out-of-sample
result is one draw, never a distribution"*. FILE `adaptive_apex/research/walk_forward.py`; QUOTE *"CPCV IS THE
MORE RIGOROUS ALTERNATIVE AND IS NOT BUILT HERE."*

  * Step 1, our own cached data: the judged stores (section 6). 355 of 7,220 judged rows carry a refit
    walk-forward `sample_reading`; no row carries any CPCV or k-fold reading.
  * Step 2, the failing thing's own docstring: `walk_forward.py` names CPCV unbuilt and says `pbo.py`'s CSCV
    *"covers the combinatorial ground for the overfitting question specifically"*.
  * Step 3, provenance and scope: CSCV (`pbo.py`, recorded by `selection_overfit.py` under R-CL-23) ranks the
    swept VARIANTS' development returns; it does not re-fit the judged process on other training spans. Its
    scope is the variant choice, not the judged object's out-of-sample spread.
  * Step 4, who consumes: `fold_refit.refit_reading` feeds the sample-size door (ruled f5c169cc) and
    `validation_shadow` records a rolling shadow beside it; nothing forms more than one path.
  * Step 6, the ledger: CL-697 (addendum 1231) ruled the door's reading; CL-1294 (F01) built the shadow
    block as the place unreached testing components are recorded, `gates` False.

The claim SURVIVES as stated.

## 2. Check what exists

`tools/capability_inventory.py --check`: `cpcv` finds only `walk_forward.py`'s sentence; `purge`/`embargo`
find `walk_forward.py`, `fold_refit.py`, `holdout.py` and others; `combinatorial` finds `pbo.py` and
`walk_forward.py` (research leg section 1). The seams used: `walk_forward.MIN_FOLD_ROWS` and its purge/embargo
words; `fold_refit.station_net_on`, `se.merge_members` and the judge's own fold selector; the shadow block
`validation_shadow.block`. `pbo.py`'s enumeration is `itertools.combinations` over half the groups; CPCV's is
over k of N with purge and embargo, so nothing of it is copied.

## 3. Differential

  * (a) The method is absent: no split structure forms more than one out-of-sample path, so no record shows
    the spread. Evidence: section 1, steps 1-2.
  * (b) The gap is CSCV's wiring, not CPCV: `pbo.py` is the combinatorial reading and is enough. Evidence
    against: `selection_overfit` already records PBO on judged rows' variant pools (R-CL-23), and PBO answers
    "does the in-sample best variant stay above the median out of sample", a question about the variant
    choice; the judge reads a STATION (no argmax over variants, `fold_refit`'s docstring), so PBO cannot show
    how the judged station's out-of-sample reading varies with the training span. Rejected.
  * (c) The gap is that the station has nothing to re-fit, so any CV reads the same returns. Evidence, measured
    in section 6: with every split selecting, the five CPCV paths are ONE series (`distinct_paths` 1). This
    does not reject (a); it shapes it: the paths differ through selection and merge, so the record must count
    distinct paths and name the unread groups, or five identical paths read as five confirmations.

## 4. Gap (R3)

**Missing:** a reading of the judged process re-fit on every combinatorially purged split of the development
span, assembled into out-of-sample paths that each cover every development group once, recorded on the judged
row. **Today:** the row carries the anchored walk-forward (five folds, the first sixth of development never
tested) plus the holdout, one path, and a rolling shadow of the same folds.

## 5. Classification

A record field inside the shadow block (`gates` False, built after the verdict, an exception recorded as its
error). No money, venue order, universe, compliance, amendment, append-only rewrite or external send. Two new
numbers, GROUPS=6 and TEST_GROUPS=2, sit in a RECORD path, not a decision path: nothing reads the block to
decide. Making the distribution decide a verdict would be a new number in a decision path and parks at the
sitting (the row's own words: *"a ruling only if it is made to decide a verdict"*).

## 6. Measurement on our stores

Measured 2026-12-24 on the live judged stores, read-only (`research/data/R-CL1304/measure_judged_rows.py`,
output `measure_judged_rows.txt`): 7,220 judged rows (57 passes, 7,163 failures); 355 read the refit
walk-forward (213 daily, 64 4h, 50 8h, 24 1h, 4 15m); 0 carry a `validation` block yet (the newest row is
2026-12-22, before F01's block reached a release). Development span: median 4,626 bars (768 to 29,772).
The ruled purge (= embargo, max holding period): median 64 bars, p75 156, max 1,559. Training rows a CPCV
leaves, as a share of development, median split, median row: **N=6 k=2: 0.61** (0.75 of the walk-forward's
longest training span); N=5 k=2: 0.56; N=10 k=2: 0.74; **N=10 k=8 (skfolio's defaults): 0.14**. Derived from
data: k=8 re-fits on a seventh of the data, which says nothing about the judged process.

Compute, measured on the planted station world (`research/data/R-CL1304/time_cpcv.py`, `time_cpcv.txt`,
pass-through selector): the CPCV reading costs 3.3 to 3.6 times the anchored refit at 896 to 5,246
development bars (0.17 s at 5,246). The live selector's screen adds its own cost per call, 15 calls against 5.

And the finding of section 3 (c): on that world every split selected, the merge gave the same bets, and the
five paths were one series.

## 7. Research (graded)

Carried from `research/data/R-CL1304/cpcv_research_leg.md` section 2 (full texts where marked; not re-fetched):

| Grade | Source | Supports | Scope |
|---|---|---|---|
| A | S1 Cerqueira, Torgo, Mozetič 2020, Machine Learning 109 (full) | **AGAINST**: CV optimistic on non-stationary series; repeated order-preserving holdout recommended | univariate forecast loss; purged CV and CPCV not tested |
| A | S8 Bailey, Borwein, López de Prado, Zhu, PBO (our store) | a fixed holdout is open to reuse; CSCV scores the selection process | not re-verified this run |
| C | S2 Gort et al., crypto DRL (full) | CPCV lower PBO than walk-forward | one test window, all agents lost money |
| C | S3 Hopfield asset allocation (full) | a worked N=10 k=8, 21-day purge; concedes paths overlap | no costs |
| C | S4 skfolio `CombinatorialPurgedCV` (spec) | N >= 3, k >= 2; purge/embargo default 0 | library defaults, no evidence |
| NOT USED | S5 Arian et al. 2024; AFML ch. 7 and 12 | asked of Hussain as literature (addendum 1833 rule) | not read |

Decided on: nothing is decided on the distribution (S1's A-graded objection is the reason). Let B and C shape:
the purge on both sides of a tested group (S3, S7), k >= 2 (S4), every path's figure kept (S3 reports mean and
sd only; a record keeps all). Never leaned on S2's PBO numbers.

## 8. Reconciliation

The **code** forms one path (anchored walk-forward plus holdout) and a rolling shadow. The **vault** (row
CL-1304) asks for a distribution. The **research** says one path is one draw (S2, S3, S8) but that CV on
non-stationary series is optimistic (S1). They disagree on WORTH, and the cause is **an assumption the
literature has since overturned or at least contests** (CV's optimism under non-stationarity) plus **an unbuilt
intent** (`walk_forward.py`'s named CPCV). The reconciled picture: build the distribution as a RECORD beside the
door's reading, decide nothing on it, and say on every reading that its paths are not independent.

## 9. Simulation leg

**Simulation leg (planted run):** tests/test_cl1304_cpcv_record.py (written before the fix, run on HEAD
10d039ce4 and seen to fail: 14 of 14, `research/data/R-CL1304/plants_on_head_10d039ce.txt`). No figure,
threshold or policy moves in a decision path, so no `mc_` gate is owed (drill step 13 is conditioned on one).
The RED plants: a split training inside its tested groups' purge or embargo; a path that misses or repeats a
group; one lucky path that must read as one of five; a non-selecting split's groups unread; the refit reaching
the holdout; identical paths counted as one; the block and the judge's wiring. The twins: misuse refused, not
resized; thin splits reported; the door's reading unchanged by a CPCV run; a refusing selector forms no path;
no selector and a raise each recorded; determinism.

Scenario check against the research: S1's non-stationary optimism is not simulated here and not claimed
answered (section 12 LIMIT); S3's path overlap is stated on every record.

## 10. Break-test (the seven items)

  * Reused holdout: the plan is formed over `sb.dev_n` rows; the holdout is never an argument (plant).
  * Hindsight labels: the label-filtered dates are the judge's own `sb.dated`, as the walk-forward reads.
  * Small N per cell: groups of a 768-bar development span hold 128 bars; thin splits (< 30 training rows)
    are reported, never resized. Five paths are a small N and are NOT a sample (`NOT_INDEPENDENT`).
  * Uncounted trials: the selector's fold counter (`#fold<k>`, R-CL22-1) continues through the 15 CPCV calls;
    each is a fresh null seed and opens no trial, as the walk-forward's calls do. Recorded, never deciding, so
    no trial is added.
  * Cost differences: the station is priced by `station_net_on` at the build's own fill split, as the door.
  * A settled ruling it re-opens: none. The door's reading (f5c169cc) is untouched (twin); R-CL-23 (PBO recorded,
    not gated) is untouched.
  * An existing module it duplicates: none. It reads `walk_forward.MIN_FOLD_ROWS`, `station_net_on`,
    `merge_members` and the judge's selector; `pbo.py`'s CSCV asks a different question (section 3 b).

Broke and fixed: the first reading would have reported five positive paths on the planted world where all five
were one series. Fixed by `distinct_paths` and its plant; kept honest by saying the paths differ only through
selection and merge on the station.

## 11. Pre-mortem

Assume this failed in a month. (1) A reader treated "5 of 5 paths positive" as confirmation: answered by
`distinct_paths` and `caution` on every record. (2) The 15 selector calls made the judge slow on intraday cells:
measured 3.3 to 3.6 times the refit's station rebuild; the screen cost is not measured on a live cell (LIMIT).
(3) The non-contiguous training rows confused the selector's trade unit at the seams: the trade unit counts a
position change across a removed block as one flip (LIMIT, below). (4) The block raised and was silent: a raise
is recorded as its error (twin).

## 12. Triangulation

**Agreement:** code (`walk_forward.py` names CPCV unbuilt), vault (row CL-1304) and research (S2, S3, S8) agree
that a single out-of-sample path is one draw and a distribution is missing; they DISAGREE on its worth, where the
one A-graded measurement (S1) finds CV optimistic on non-stationary series. Our own store adds a third point none
of them made: on the judged station the paths differ only through selection and merge (section 6). The build
follows all three: recorded, never deciding, identical paths counted as one.

## 13. Built (session A15, 2026-12-24, base 10d039ce4)

  * `adaptive_apex/research/cpcv.py` (new): `plan` (N groups, k tested, purge before and embargo after every
    tested group), `CpcvPlan.assignment` (path j takes, per group, the j-th split testing it), `assemble`,
    `distribution` (every path's Sharpe per bar, bars, groups read and unread; counts; `distinct_paths`;
    `independent` False). GROUPS=6, TEST_GROUPS=2, each with its R1 basis.
  * `adaptive_apex/research/fold_refit.py`: `cpcv_reading(sb, select, purge, embargo)` re-fits selection and
    merge on each split's training rows, reads the rebuilt station on its tested groups; `CpcvReading.record`.
  * `adaptive_apex/research/validation_shadow.py`: `cpcv_reading(anchored, cpcv)` and the block's `cpcv` key,
    with the anchored walk-forward's own figure beside the paths.
  * `scripts/loop_background.py` `judge_survivor`: a `_val_cpcv` thunk at the door's purge and embargo, handed
    to the block.

**What the mechanism does that the check does not require (R3).** The row asks for a distribution. This also
counts identical paths as one reading, names per path the groups no split's training selected, states on every
record that the paths are not a sample, purges on BOTH sides of a tested group, and keeps the holdout out of
reach by construction.

**LIMITS.**
  * LIMIT — recorded only; no gate, by the row and by S1.
  * LIMIT — on the station the paths differ only through selection and merge (section 6).
  * LIMIT — the selector reads non-contiguous training rows; its trade unit counts a position change across a
    removed block as a flip. Same estimator, small bias at the 2 to 4 seams of a split.
  * LIMIT — the live selector's screen cost per call is not measured; 15 calls against the walk-forward's 5.
  * LIMIT — AFML ch. 7/12 and Arian et al. 2024 not read; GROUPS and TEST_GROUPS are chosen a priori and sized
    on our data, not sourced.

## 14. Learn

A correction of my own reading (step 10 of the drill, MEASURE): the research leg planned "a candidate whose
single holdout path passes while most CPCV paths fail" as the RED plant, which presumed the paths vary through
re-fitted parameters. Measuring on the shipped station showed they vary only through selection and merge; the
measurement step changed the record's shape (`distinct_paths`). Found by measurement, not a human.
