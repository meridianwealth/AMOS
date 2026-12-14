# R-CL1199-1 — what the evidence sizer's ruled 30-observation floor counts, and whether the bars of one trade are one cluster (F16 / CL-1199, session A12, 2026-12-14)

**Why this note exists.** CL-1199 (vault `05-build/open-items.md`, row CL-1199) asks a ruling:
*"whether the ruled 30-observation floor (addendum 99, T-R3) counts trades/fills or held bars, and
whether the edge bound must treat the bars of one trade as one cluster"*. The row is a KEPT kind by
structure (tag `[SIZER]`, Where cell `testing/evidence_sizing`; `adaptive_apex/governance/provisional_build.py`
`KEPT_TAG_PARTS` and `KEPT_LOCI`), so it is NOT built provisionally: this note runs the four steps and the
ask waits on Hussain. Hand: F16-PAPER-AND-FORWARD-EVIDENCE, batch B-2026-12-11c.

**Four-step: step 1 of 4**

## The question

`adaptive_apex/testing/evidence_sizing.py` `_rolling_evidence` counts `inf = [x for x in rets if x != 0.0]`,
refuses below `floor` (= `dynamic_envelope.MIN_FORWARD_OBS` = 30, *"the ruled CLT floor, reused not
re-chosen"*) and takes `se = math.sqrt(var / n_inf)`. Its docstring says *"The ruled floor's own unit is
trades / fills (addendum 99's MIN_TRADES; T-R3's n >= 30 FILLS), so it is applied to the informative
count, which is the faithful reading"*. Since 2b56a760 (2026-10-07, `forward_exposure.bar_path`) every
HELD bar is a non-zero return, so the informative count is held bars, not trades (the row's own dated
note). The code and its own stated unit disagree (R4 clause a).

**The question for Hussain:** what does the sizer's 30 count, and what standard error stands behind its
t^2 and lower bound, for (i) a timing strategy, whose evidence is a sequence of entries, and (ii) a
buy-and-hold, which enters once and holds?

## 1. Step 1 — each option broken alone on the stores

### The options

  * **K — keep.** Floor and IID standard error on held bars, as shipped.
  * **T — floor on trades.** Count runs of consecutive non-zero returns (one run is one trade: a flat
    step returns exactly 0.0, a held one does not) against the 30; the standard error stays IID over
    bars.
  * **C — cluster by trade.** T's floor, AND the variance of the mean is the cluster-robust one with
    each run a cluster (Liang-Zeger), so t^2 = mean^2 / Var_CR(mean); Kelly's mean/variance stays per
    bar (the growth estimand is per period, unchanged).
  * **D — design effect.** Floor on an effective count n_bars / DEFF, DEFF = 1 + (m - 1) * ICC, the
    intraclass correlation of bar returns within runs estimated across runs (Kish).
  * **S — split by kind.** A buy-and-hold path (the family `buy_and_hold`: one entry, no exit rule)
    keeps K; a timing path takes C.

### The measurement

`research/data/R-CL1199/step1_structure.py` on the live `data/tester/t1_state.jsonl` and
`telemetry.jsonl`, read-only, bar dates BEFORE 2026-11-16 only (the cohort after is held, as R15 kept
it); counts only, no mean, variance, t or size computed. Output `research/data/R-CL1199/step1_structure.out`:

  * 49 strategies with a path, 47 with at least one run; 957 steps, **686 held bars, 53 runs**, 67
    trade rows. Held bars per run: median 10.0, max 53.0, pooled 12.94.
  * Runs agree with the trade rows (2 x runs - trade rows within one) on 46 of 47 paths, so a run is a
    trade on this book (the one exception, from the output's table: S-BG-11265, 2 runs on 1 trade row).
  * **37 of the 47 are holds** (`HOLD-*`, `BH-ISUS-001`): one run each, never closed.
  * Floor met on held bars (K): **3** strategies (BH-ISUS-001 53, S-BG-0239 47, S-BG-12567 38), **every
    one a single run**. Floor met on runs (T, C, S-timing): **0**.

### Each option broken

  * **K.** Sizes on bars that share one entry decision. R15's fixture (row CL-1199): two trades x 16
    bars read SIZED 0.50; 29 one-bar trades read unsized. On the store, the only three paths K would
    size today rest on ONE entry each. If a trade carries its own mean shift (the entry was good or bad
    as a whole), the IID standard error over its bars is too small and t^2 too large; how much is step
    4's to measure. K also breaks the docstring's own reading of the ruled unit (addendum 99's MIN_TRADES
    is *"the 30-trade CLT rule of thumb"*, T-R3's is *"n>=30 FILLS"*).
  * **T.** A hold enters once: under T it is never sized, at any length (37 of 47 paths). And T moves
    the floor without moving the error behind t^2, so a strategy past 30 trades is still read as if each
    bar were an independent test.
  * **C.** The same hold break as T. And a cluster-robust variance on few clusters under-states the
    error (the step-2 sources), so C needs its floor; at 30 runs that is the floor it already has.
  * **D.** With one run the ICC is not estimable, so D has nothing to say about 37 of 47 paths; with
    two to five runs the ICC estimate is noise. D needs a rule for one run, which is K or T again.
  * **S.** Needs the kind from the caller: `evidence_sizing` reads returns only, and of its three
    consumers `budget_estimator` and `trading_headline` hold the strategy row, while
    `dynamic_envelope.envelope_from_candidates` reads `forward_returns` from a candidate dict. For the
    hold half, S keeps K's question open: are a held asset's daily returns close enough to independent
    for the IID error (step 2).

### Classification

A sizing unit in a decision path: the record Stage 1's first GBP 10,000 reads (row CL-1199's
consequence cell). Kept kind (sizer); FIX_DRILL step 6 parks it for Hussain. Nothing is built here.

### Left open for the sources

(1) Is a cluster-robust error on 30 clusters honest, and below that? (2) Are daily returns within one
holding period close enough to independent that a hold's bars are observations? (3) Does the literature
on trading-rule evaluation count trades or periods?
