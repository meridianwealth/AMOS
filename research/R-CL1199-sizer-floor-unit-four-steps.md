# R-CL1199-1 — what the evidence sizer's ruled 30-observation floor counts, and whether the bars of one trade are one cluster (F16 / CL-1199, session A12, 2026-12-14)

**Why this note exists.** CL-1199 (vault `05-build/open-items.md`, row CL-1199) asks a ruling:
*"whether the ruled 30-observation floor (addendum 99, T-R3) counts trades/fills or held bars, and
whether the edge bound must treat the bars of one trade as one cluster"*. The row is a KEPT kind by
structure (tag `[SIZER]`, Where cell `testing/evidence_sizing`; `adaptive_apex/governance/provisional_build.py`
`KEPT_TAG_PARTS` and `KEPT_LOCI`), so it is NOT built provisionally: this note runs the four steps and the
ask waits on Hussain. Hand: F16-PAPER-AND-FORWARD-EVIDENCE, batch B-2026-12-11c.

**Four-step: step 3 of 4**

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
    `dynamic_envelope.compute_envelope` reads `forward_returns` from a candidate dict. For the
    hold half, S keeps K's question open: are a held asset's daily returns close enough to independent
    for the IID error (step 2).

### Classification

A sizing unit in a decision path: the record Stage 1's first GBP 10,000 reads (row CL-1199's
consequence cell). Kept kind (sizer); FIX_DRILL step 6 parks it for Hussain. Nothing is built here.

### Left open for the sources

(1) Is a cluster-robust error on 30 clusters honest, and below that? (2) Are daily returns within one
holding period close enough to independent that a hold's bars are observations? (3) Does the literature
on trading-rule evaluation count trades or periods?

## 2. Step 2 — graded sources, full text, at each break

Fetched 2026-12-14 by a research leg (full text through the r.jina.ai text proxy where the PDF came back
binary). Quotes are as the fetch returned them; sections, not pages, are given.

| Grade | Source | Fetched | Bears on |
|---|---|---|---|
| A | Cameron & Miller (2015), "A Practitioner's Guide to Cluster-Robust Inference", J. Human Resources | https://cameron.econ.ucdavis.edu/research/Cameron_Miller_JHR_2015_February.pdf | C, D: few clusters |
| A | Lo (2002), "The Statistics of Sharpe Ratios", Financial Analysts Journal 58(4) | https://traders.studentorg.berkeley.edu/papers/The-Statistics-of-Sharpe-Ratios.pdf | K, S: are held bars observations |
| B | arXiv 2311.07738v2 (2023), "Revisiting Cont's Stylized Facts for Modern Stock Markets" (preprint, not peer-reviewed; nothing sold) | https://arxiv.org/html/2311.07738v2 | K, S: the other way, in part |
| A | Bailey & López de Prado (2014), "The Deflated Sharpe Ratio", J. Portfolio Management | https://www.davidhbailey.com/dhbpapers/deflated-sharpe.pdf | T: periods, not trades |
| B | F. Jouillerot, MQL5 blog post 781999 (sells the "Titan Breakout" expert advisor, Pipmaster France) | https://www.mql5.com/en/blogs/post/781999 | T: trades, not periods |
| C | Wikipedia, "Design effect" (stands in for Kish 1965, not read) | https://en.wikipedia.org/wiki/Design_effect | D: the formula only |
| — | Lo & MacKinlay (1988), RFS: abstract only, NOT USED | https://web.mit.edu/Alo/www/Papers/lo-mackinlay-88.html | — |
| — | Cameron, Gelbach & Miller (2008); Liang & Zeger (1986); Kish (1965): not fetched, NOT USED (CGM's figures reach us through Cameron & Miller only) | — | — |
| — | "30 trades" forum and blog snippets (nexusfi, Medium): snippets only, NOT USED | — | — |

### At the breaks of C and D: is a cluster-robust error on about 30 trades honest?

Cameron & Miller §VI.A, reporting CGM 2008: a nominal 5% test *"had rejection rates of .068, .081, .118,
and .208 for G equal to, respectively, 30, 20, 10 and 5."* §VI: *"Current consensus appears to be that G
= 50 is enough for state-year panel data."* §VI.A: *"To repeat a key message, there is no clear-cut
definition of "few"."* and *"This leads to a downwards-biased cluster-robust variance matrix
estimate."* §VI: *"One should at a minimum use T(G − 1) critical values"*. Unbalanced clusters are worse
(their G = 10 figure .183 against .115 to .126 balanced, reported by the leg); our runs are unbalanced (1
to 53 bars, step 1). Scope: regression and panel designs; a mean is the simplest case of that design.

**Reading:** C at a floor of 30 trades is close to honest (6.8% against 5%) and should use t(G - 1),
not z; below 30 it is not. D's design effect is the same quantity through an ICC that, at a few runs,
the same bias makes too small.

### At the breaks of K and S: are a held asset's bars observations?

Lo (2002): *"Under the assumption that returns are IID and have finite mean μ and variance σ2,"* the
standard error is the plain one; *"the IID assumption is extremely restrictive and often violated by
financial data"*; but *"Table 4 shows that the 10 mutual funds have little serial correlation in
returns"* (Vanguard 500's first-order autocorrelation -4.0%), while *"the first-order autocorrelation
coefficient ranges from –20.2 percent to 49.0 percent among the 12 hedge funds"*, *"implying an
overstatement of 65 percent"*. Scope: MONTHLY returns.

The other way, in part (arXiv 2311.07738v2 §2.1, quoting Cont 2001): *"(Linear) autocorrelations of
asset returns are often insignificant, except for very small intraday timescales"*, but *"Different
measures of volatility display a positive autocorrelation over several days, which quantifies the fact
that high-volatility events tend to cluster in time."* Scope: the quoted text is Cont's; the paper's
own tests are intraday.

**Reading:** for a long-only hold the mean's IID error is close (little autocorrelation); volatility
clustering makes the variance estimate over a short window unreliable, which argues for HAC on a hold,
not for counting it as one observation.

### At the break of T: trades or periods?

Bailey & López de Prado (2014) count periods: *"T is the sample length"*, *"non-annualized (with 250
observations per year)"*. The practitioner counts trades (B, MQL5): *"The smaller the edge, the larger
the sample: the required number of trades grows with the square of (volatility / edge)."* The "30
trades" rule itself was found only as anecdote (C, NOT USED), matching addendum 99's own grade of it
(*"the 30-trade CLT rule of thumb (grade B/C)"*).

**Reading:** the two literatures answer different questions. Periods are the unit for the HOLDING
return; trades are the unit for the ENTRY rule. Neither source treats a strategy whose bars share an
entry.

### By option

  * K: supported for holds (Lo, long-only), not for timing paths (no source treats within-trade
    dependence as absent).
  * T: supported in unit for timing paths (B only); unsupported for holds.
  * C: honest at 30 clusters within about 2 points of size, with t(G - 1) (A); the floor of 30 is what
    keeps it there.
  * D: no A source reached; the formula is C-grade here.
  * S: each half has its source; no source treats the split itself (grade E: the within-run ICC on
    our own bars is the experiment).

## 2a. Step 1, added — option H, an existing module, broken alone

Found at the break-test's *"an existing module it duplicates"* check (`tools/capability_inventory.py
--check hac`): `adaptive_apex/research/screen_core.py` `hac_t_mean` is the estate's one HAC (Newey-West,
Bartlett) t of a mean, bandwidth `HAC_BANDWIDTH_RULE` = *"wooldridge-2012-textbook:
floor(4*(n/100)**(2/9))"*, with LLSW 2018's `ceil(1.3*sqrt(n))` carried as the declared alternative.

  * **H — HAC on held bars.** Floor on held bars (as K); t^2 = hac_t_mean(held bars).t ^ 2.
  * **Broken on the store's sizes** (step 1's counts): the textbook bandwidth is 3 lags at n = 30 and n =
    53, 4 at n = 100, 6 at n = 686, against runs of median 10.0 held bars (pooled 12.94, longest 53). A
    trade's shared shift is a correlation at every lag inside the run, so a 3-lag window reaches less
    than a third of a median run; H corrects for short dependence, not for a trade. LLSW's rule (8 at n =
    30, 10 at n = 53) reaches about one median run, still short of the longer ones. And H keeps K's floor
    on bars, so R15's two trades x 16 bars still clear it.

## 2b. Step 2, added — the sources at the break of H

No new source is needed; the step-2 sources already read in full say where H's correction does and does
not apply.

  * For H on a HOLD: Cont (via arXiv 2311.07738v2 §2.1) finds the dependence in daily returns is in
    volatility, not in the mean: *"(Linear) autocorrelations of asset returns are often insignificant,
    except for very small intraday timescales"*. With uncorrelated returns the IID error of the mean is
    already right in expectation, so H's short window changes little on a hold; the variance-clustering
    point argues for H only as a robustness check there.
  * For H on a TIMING path: the dependence CL-1199 names is a shared shift within a trade, which is the
    within-cluster correlation Cameron & Miller's §VI treats by clustering, with the stated cost: *"This
    leads to a downwards-biased cluster-robust variance matrix estimate."* at few clusters. A Bartlett
    window shorter than the cluster does not capture it (section 2a's measured bandwidths).

**By option, H added:** H is neither the hold's remedy (nothing to correct in the mean) nor the timing
path's (too short a window, floor on bars). It is dropped at step 3 unless the simulation says otherwise.


## 3. Step 3 — refine, and the recommendation

### Dropped, with the step that dropped them

  * **T** (floor on trades, IID error): C has T's floor and an honest error as well; T keeps the error
    that overstates t^2 (step 1). Dominated.
  * **D** (design effect): no A source reached (step 2: the formula is C-grade here); the ICC is not
    estimable on 37 of 47 paths (one run) and is biased low at a few runs (Cameron & Miller, step 2).
  * **H** (HAC on bars): too short a window for a trade, floor on bars (sections 2a, 2b).
  * **K for a timing path**: within-trade bars share one entry; no source treats them as independent.

### Refining S

**S′ — the unit follows what the path tests.** In `evidence_sizing.evidence_sizing`, a new keyword
`unit`, declared by the caller from the strategy's family:

  * `unit="trades"` (every family but `buy_and_hold`, and the DEFAULT): a trade is a run of consecutive
    non-zero returns. The ruled 30 counts runs; t^2 = mean^2 / V_CR, where V_CR is the cluster-robust
    variance of the per-bar mean with each run a cluster and the CR1 factor G/(G-1); the edge's lower
    bound uses the t(G - 1) critical value, not z (Cameron & Miller §VI: *"One should at a minimum use
    T(G − 1) critical values"*). Kelly's mean / variance stays per bar: the growth estimand is per
    period, unchanged.
  * `unit="bars"` (the `buy_and_hold` family only): K exactly, as shipped. One entry, held; its bars
    are the asset's held returns, whose linear autocorrelation is small (Lo 2002; Cont, step 2).
  * The default is `trades`, so a caller that cannot say its family fails CLOSED (a hold mis-declared
    is unsized, never a timing path sized on bars). `dynamic_envelope.compute_envelope` reads a
    candidate dict with no family; it takes the default until its producer adds the family.

**What S′ does that the check does not require.** The row asks what the 30 counts. S′ also (a) moves
the error behind t^2 and the lower bound to the unit of independence, so the shrink (R-CL466-1) reads
the evidence it was ruled on; (b) records `n_trades` beside `n_informative` on every record; (c) fails
closed on an undeclared kind.

### The recommendation

**S′, NOT BUILT (kept kind, sizer).** The 30 is not moved (addendum 99, T-R3 stand); its unit becomes
the trade for a timing path, as the sizer's own docstring already says it is, and stays the bar for a
buy-and-hold, whose evidence is its held return. The 0.25 fraction and the shrink stand. The step-4
simulation tests S′ against K, T and H on coverage of the lower bound and the false-size rate.

### Break-test before adopting (addendum 411's seven), on S′

  * **Reused holdout:** none is read; the sizer reads forward paths.
  * **Hindsight labels:** a run is read from the path as it happened; an open trade is a run so far, and
    closes nothing it has not reached.
  * **Small N per cell:** C at 30 clusters over-rejects (6.8% at nominal 5%, step 2); the floor stays
    at 30 and the critical value is t(G - 1). Disclosed, not hidden.
  * **Uncounted trials:** no figure is tuned; the arms are compared on a pre-registered simulation.
  * **Cost differences:** the fixed fee is netted per step before any statistic, as now (F101); a fill
    step lies inside its run, so the fee stays in its trade's cluster.
  * **A settled ruling it re-opens:** addendum 99's 30, T-R3's floor and R-CL466-1's shrink stand. The
    unit is the question CL-1199 asks; nothing else is re-asked.
  * **An existing module it duplicates:** `screen_core.hac_t_mean` was found and broken (H); no
    cluster-robust mean exists in `adaptive_apex/` (`capability_inventory --check cluster`: 199 modules
    match the word, none a CR variance). S′ adds one function beside `_moments`.

### The criteria's form, fixed now, before any prediction

Coverage of the edge's one-sided 97.5% lower bound (the share of worlds where the true mean is below
it), and the share of no-edge worlds sized, per arm, per world family.
