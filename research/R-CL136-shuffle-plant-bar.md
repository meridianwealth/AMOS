# R-CL136 — the decay gate's shuffle plant judged one draw, and the remedy the row named was blind

*2026-10-08, cluster F39-SHUFFLE-PLANT-BAR (fault CL-136), a CHECK repair taken
as its own act (R3). The ledger addendum is the record; this note is the
reasoning.*

## 1. The fault, re-verified (station 1)

Every figure MEASURED on this tree on 2026-10-08, replicating `score_plants`
exactly (all 204 labels shuffled, then the dev-Sharpe > 0.3 filter), 10,000
shuffles per store.

| Claim (row CL-136) | Measured | Verdict |
|---|---|---|
| a correct harness fails the plant ~31.9% of the time (1,000 shuffles) | **30.4%** (2026-10-02 store), **30.7%** (CL-134 store) | HOLDS, within the 1,000-draw error |
| median largest deviation 0.103 | 0.100 / 0.101 | HOLDS |
| "over 80 good-looking cells (58 genuine, 22 not)" one AUC's null sd ~0.073 | the plant shuffles ALL 204 labels before filtering, so the shuffled bad count among the 80 is **18–46 (mean 33.8)**; the measured null sd per AUC is **0.066**. 0.0727 is the sd at a FIXED 22 | the premise is the wrong null for the plant; the conclusion holds |
| "the largest of seven" | dev Sharpe and its t give **identical AUCs** on the plants (n_dev is constant, so t is a monotone transform): **six** distinct predictors | the family is six |
| (unstated) addendum 510 read the one shuffle INFERENTIALLY: "the best predictor's 0.63 is 0.05 beyond what a shuffle produces" | under the null that holds the positive count and permutes by SYMBOL within level (§3), `log_span` 0.634 has raw p 0.067 and family-wise max-T p 0.345 (§4; a cell-level null read 0.042 / 0.197, the anti-conservative unit); no predictor clears 5% raw | 510's sentence does not survive; its heading's "marginal" understated it |
| (unstated) the 80 cells are independent | they come from **42 symbols** (21 carry two cells, 5 carry four); the label is per symbol, and the two plant levels have different base rates (A 15/43 bad, B 7/37) | a cell-level permutation is the wrong unit for the inferential reading |

Nothing in code consumes the plant's verdict or 510's AUC reading (searched
`adaptive_apex/`, `scripts/`, `tools/` for the artifact names and every
predictor name): it is a research reading, so the re-read moves no decision
path (CL-128's conditional trigger does not hold).

## 2. The sources (station 5)

Read from source by a research pass on 2026-10-08 (verbatim quotes in the
session record); a source not read from source is marked and shapes nothing.

| Grade | Source | What it says, verbatim where quoted | Bears on |
|---|---|---|---|
| A | Phipson & Smyth 2010, *Stat Appl Genet Mol Biol* 9(1) | "the exact Monte Carlo p-value is pu = P(B≤ b) = (b + 1)/(m + 1)" | every p-value here |
| A | Hemerik & Goeman 2018, *TEST* 27 | "When the set of transformations used is not a group, a permutation test can be very conservative or anti-conservative." | the inferential permutation must be a group respecting the null's exchangeability |
| A | Ojala & Garriga 2010, *JMLR* 11 | "about α of the results will be incorrectly regarded as significant" | a single null draw clears a fixed bar at a rate set by the bar — the defect |
| A | Dudoit, Shaffer & Boldrick 2003, *Stat Sci* 18 (for Westfall & Young 1993, CITED AND NOT QUOTED) | max-T: "p̃j = Pr( max |Tl| ≥ |tj| \| H0^C )"; item 5: non-identically distributed statistics "can lead to unbalanced adjustments" | standardised max-T |
| A | Lehmann's tie-corrected null variance (CITED AND NOT QUOTED), quoted via Scholz, arXiv 2308.05873 eq. (1) | "var(W∗X,Y) = n0n1(n0 + n1 + 1)/12 − n0n1 ∑(dν³ − dν) / (12(n0 + n1)(n0 + n1 − 1))" | the closed-form oracle; confirmed by full enumeration in `tests/test_cl136_shuffle_plant.py` |
| A | Gandy 2009, *JASA* 104 | "Monte Carlo tests do not satisfy this law" (same data, same conclusion) | a fixed-K decision is random near its threshold: the margin is reported |
| A | Lipsitch, Tchetgen Tchetgen & Cohen 2010, *Epidemiology* 21 | a negative control is "a sensitive, but blunt, tool" | what the plant cannot see |
| A | Morris, White & Crowther 2019, *Stat Med* 38 | "set the seed at the beginning, once and only once" | one root seed, every draw from it |

**Arguing the other way, read:**

| Grade | Source | The argument | What it changed |
|---|---|---|---|
| A | Kapoor & Narayanan 2023, *Patterns* 4 | L2 "a feature is a proxy for the outcome variable"; L3.2 "Nonindependence between train and test samples constitutes leakage" | a passed shuffle is not a clean bill: leakage frozen into predictors passes it, and non-exchangeable cells make the inferential null anti-conservative while the control still passes. Led to the SYMBOL-level permutation (§3) and the stated limits |
| A | Ge, Dudoit & Speed 2003, *TEST* 12 | "maxT ... does require the assumption of identical distributions" | led to standardising each AUC by its own tie-corrected sd before the max |
| A | Westfall & Troendle 2008, *Biometrical J* 50 | defends subset pivotality as "hardly restrictive" while noting the questionable assumption is the one needed to compute p-values under the intersection null | the label permutation tests the joint null "labels independent of every predictor"; read the max-T p-values as that |

No primary source was found arguing that one fixed-seed draw is an adequate
validity check, nor that averaging many null draws hides a fault.

## 3. Reconciled, and the proposal that beat the row's

**Code** runs one shuffle against 0.12 on the raw largest deviation. **Vault**
(CL-136) names two repairs: the null's own quantile over many shuffles, or a
per-predictor permutation p-value. **Research** says a single draw clears a
bar at the bar's own rate (Ojala & Garriga), and that a Monte Carlo decision is
random near its threshold (Gandy). They disagree for an identifiable reason:
the plant was written as an inferential bound (510 used it as one) and as a
harness check at once, and the two need different nulls.

**The row's first remedy was break-tested and refuted** (prototype on the real
store's values, 200 seeds; re-run by the gate, I4): a single shuffle against
the null's 99% quantile of the largest deviation (0.204) keeps its false-alarm
rate and is **blind to a skipped shuffle**, whose largest deviation is the true
log_span's 0.134; it read 0% on that fault, 0% on 10% and 30% label leaks and
0% on a tie bug. Calibrated from the harness's OWN shuffles it is worse in
kind — a broken AUC builds a broken null and passes itself.

**Adopted: split the two jobs.**

1. *The harness check* (`shuffle_control.null_conformance`): K shuffles drawn
   by the PLANT, scored by the real `score_plants`, judged against the
   statistic's own algebra — per distinct predictor mean 1/2 and the
   tie-corrected variance (standardised per shuffle's positive count), per
   pair the Pearson correlation of the midranks (the finite-population
   covariance of two sums over one sample, independent of n1; my derivation,
   E — confirmed by the calibration below), and the positive count the
   harness reports against the plant's. Bonferroni at α_FW 0.001, CHOSEN A
   PRIORI.
2. *The inferential reading* (`max_t_pvalues`), reported only when the harness
   passes: standardised max-T, Phipson–Smyth p-values, the permutation by
   SYMBOL within plant level among symbols with a good cell — a product of
   symmetric groups, so Hemerik & Goeman's condition holds by construction.

What the adopted design does that the check does not require (R3): the
inferential reading 510 needed, under the right exchangeability, and a joint
test no row asked for.

## 4. The simulation (station 6)

`scripts/mc_cl136_shuffle_plant.py --run-on 2026-10-08`, artifact
`artifacts/mc_cl136_shuffle_plant.json`: **GREEN, 7 of 7 invariants, 23 plants
ran** (seeds 7, 11 and the run day's ordinal 739897).

| Invariant | Measured |
|---|---|
| I0 the fast rank path is the real harness | 20 permutations, largest difference 1.1e-16 |
| I1 the defect reproduces | the legacy rule fails a correct harness on **30.3%** of 10,000 shuffles |
| I2 calibration (correct harness, K 2,000) | **5 of 2,000 seeds** read GREEN against a bound of 8 (Binomial(2,000, 0.001) at 99.9%). An independent 3,000-seed stream read 2 (0.07%), both on the mean test, the JOINT test never; pooled 7 of 5,000 = 0.14%, P(≥ 7) ≈ 0.24 at α 0.001 — calibrated |
| I3 seven harness faults through the real `score_plants`, three seeds, K 1,000 | **21 of 21 caught; the healthy twin RED on 3 of 3.** Skipped shuffle, stale permutation, half-sample AUC: variance and mean; 10% leak: mean (log_span, dev_best); tie bug: mean (dev_best); own shuffle: the count check (905–926 of 1,000 shuffles); misaligned labelling: the JOINT test only, every marginal clean |
| I4 the row's remedy is blind | calibrated one-shuffle bar 0.205 against the skipped shuffle's 0.134 |
| I5 determinism | two runs on one seed, identical readings |
| I6 the inferential unit (400 symbol-clustered worlds with NO association, the store's own 42 cluster sizes) | the CELL-level permutation rejects at 5% on **17.3%**; the SYMBOL-level on 6.75% (se 1.1%) |

**The re-read** (both stores, 2,000 draws each, the harness having passed its
own control first): log_span 0.634, raw p **0.067**, family-wise max-T p
**0.345 / 0.349**; drop_top 0.611 raw 0.188; dev_best 0.595 raw 0.190; dev
Sharpe 0.409 raw 0.310. **No predictor separates the spurious and decaying
from the genuine at 5%, raw or family-wise.** Addendum 510's conclusion — decay
is not visible per strategy and is a pooled quantity — stands and is
strengthened: its intermediate claim that FRT's predictors separate at AUC
0.56–0.63 "0.05 beyond what a shuffle produces" does not survive the null it
should have been read against. Artifacts:
`artifacts/mc_decay_predictors_plant_shuffle_cl136_cl134_20261008.json`,
`artifacts/mc_decay_predictors_plant_shuffle_cl136_20261002.json`.

Power, stated (prototype, 100 seeds per cell, the same store): a label leak of
10% of good cells is caught on 0 / 14 / 58 / 100 / 100% of seeds at K 100 /
250 / 500 / 1,000 / 2,000; of 5% on 53% at K 2,000; of 2% on 2%.

## 5. The adoption checks

| Check | Finding |
|---|---|
| reused holdout | none: the plant reads a sealed-plant store; no holdout is read |
| hindsight labels | none: the labels are the plants' sealed truth, opened only at score, as before |
| small N per cell | the real constraint: 80 cells on 42 symbols; that is why the inferential reading permutes symbols, and why no predictor clears 5% |
| uncounted trials | the control's tests are counted (`tests` = 12 marginal + 15 pairs = 27, Bonferroni over all); the inferential family is the six distinct predictors, max-T |
| cost differences | none: no P&L is computed by the plant |
| a settled ruling it re-opens | none found: CL-136 needs no ruling; 510 ruled nothing ("RULINGS: none resolved; none new") |
| an existing module it duplicates | `screen_core.calibrated_p` resamples a return series for one statistic; `uu_finder`'s Westfall–Young min-p is inline over its battery; `regime_exit.auc` is pairwise. None permutes labels or checks a harness against a closed form; `shuffle_control` names its functions apart from the core statistics `tests/test_screen_core.py` guards |

## 6. Found and NOT fixed here

* `scripts/mc_edge_hunt.py`'s own `shuffle-truth` plant (bar 0.25 on the
  share of passes scoring as true finds, averaged over reps) was READ, not
  measured. It averages over reps, which is not the single-draw shape of
  CL-136, but its bar is a priori and uncalibrated. Recorded as unaudited, not
  as a defect: a defect claim needs its measurement (R4).
* The legacy single shuffle is still printed, as a reading, so the record of
  addenda 510 and 636 stays re-derivable; it decides nothing.

**Agreement:** the three legs agree on the repair and disagreed usefully on the
row's remedy. The code measurement reproduces the row's rate and finds its two
wrong premises; the sources say a single draw against a fixed bar fails at
the bar's own rate and that the inferential null must respect the data's
exchangeability; the simulation shows the row's calibrated single-shuffle bar
blind to the fault it exists for, the closed-form K-shuffle control catching
every planted fault at its design false-alarm rate, and the cell-level
inferential null anti-conservative on symbol-clustered worlds. Where the
literature named misses (joint structure, cluster dependence) the design was
changed rather than the limit merely stated; where it named one the design
cannot reach (leakage frozen into predictors), the limit is stated and the
structural guard named.
