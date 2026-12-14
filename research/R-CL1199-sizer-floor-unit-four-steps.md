# R-CL1199-1 — what the evidence sizer's ruled 30-observation floor counts, and whether the bars of one trade are one cluster (F16 / CL-1199, session A12, 2026-12-14)

**Why this note exists.** CL-1199 (vault `05-build/open-items.md`, row CL-1199) asks a ruling:
*"whether the ruled 30-observation floor (addendum 99, T-R3) counts trades/fills or held bars, and
whether the edge bound must treat the bars of one trade as one cluster"*. The row is a KEPT kind by
structure (tag `[SIZER]`, Where cell `testing/evidence_sizing`; `adaptive_apex/governance/provisional_build.py`
`KEPT_TAG_PARTS` and `KEPT_LOCI`), so it is NOT built provisionally: this note runs the four steps and the
ask waits on Hussain. Hand: F16-PAPER-AND-FORWARD-EVIDENCE, batch B-2026-12-11c.

**Four-step: complete** (results in section 5)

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

## 4. Step 4 — pre-registration

Committed before any gate code. The gate is `scripts/mc_r_cl1199_floor_unit.py`, committed alone after
this section.

**THE PATH.** Arm K calls the shipped `adaptive_apex.testing.evidence_sizing.evidence_sizing` on the drawn
return series, unchanged. Arm S′ is the recommendation, written in the gate as a candidate (it is NOT
built, the row is a kept kind): `unit="bars"` worlds (holds) call the same shipped function; `unit=
"trades"` worlds count runs of non-zero returns, refuse below 30 runs, and take t^2 = mean^2 / V_CR with
V_CR = G/(G-1) * sum_g (sum_{i in g} (x_i - mean))^2 / n^2 over the non-zero returns, and the lower bound
mean - t_{0.975, G-1} * sqrt(V_CR); Kelly, the shrink and the cap are the shipped formulas. Arms T (runs
floor, IID error) and H (`screen_core.hac_t_mean` on the non-zero returns, floor on bars) are REPORTED,
with no criterion.

**THE WORLDS (grade E: drawn, not the estate's).** Per-bar sd s = 0.02. Each world draws a strategy and
reads it once:
  * W1, timing with a trade effect: G trades, G uniform on 30..60; run length geometric with mean 13
    (step 1's pooled 12.94), clipped to 1..60; flat gaps geometric with mean 5 steps; per bar r = mu +
    u_g + e, u_g ~ N(0, tau^2) shared by the run, e ~ N(0, s^2); tau/s in {0.1, 0.3}; mu in {0, 0.002}.
  * W2, timing with no trade effect: W1 with tau = 0.
  * W3, holds: one run of n bars, n in {60, 250}; e is GARCH(1,1) (omega chosen so the unconditional sd
    is s, alpha 0.08, beta 0.90, chosen a priori as typical daily equity values); mu in {0, 0.002}.
  * R15 shapes, deterministic: 2 trades x 16 bars, 3 x 10, 29 x 1, and 30 x 1, with the row's
    alternating +0.03 / -0.02 per held bar and 5 flat steps between trades.
2,000 worlds per cell.

**SEEDS.** Fixed 1199 and 20261214; one fresh seed per run from `--seed N`.

**CRITERIA, fixed now** (a "miss" is a world whose TRUE mu is below the arm's lower bound; nominal 2.5%;
counted over worlds the arm did not refuse):
  * M1 (RED is K): on W1 at tau/s = 0.3, K's miss share is at least 7.5%.
  * M2 (GREEN, S′ covers): S′'s miss share is at most 4.0% in every W1, W2 and W3 cell.
  * M3 (GREEN, S′ does not size on bars of one entry): on the R15 shapes, S′ is UNSIZED_BELOW_FLOOR on
    2 x 16, 3 x 10 and 29 x 1, and on 30 x 1 returns K's status and sized fraction exactly.
  * M4 (GREEN, no cost to holds): on W3, S′'s records equal K's field for field.
  * M5 (reported, no criterion): mean sized fraction over mu = 0 worlds, per arm, per cell.

**THE DECISION RULE.** M1 to M4 hold on all three seeds: S′ stands as the recommendation. M2 fails in any
cell: S′ is not honest there; the section says where and the recommendation is restated, never the
criterion moved. M1 fails: the overstatement CL-1199 names is not large enough to measure at these
worlds, and that is the finding.

**THE PREDICTION, stated now.** M1: K misses about 10 to 20% at tau/s = 0.3. M2: S′ misses 2.5 to 4%,
nearer 4 at G = 30. M3 and M4 hold by construction. M5: S′'s no-edge sized fraction below K's in W1.

## 5. Step 4 — results, against the pre-registration 007d6676

**Simulation leg:** scripts/mc_r_cl1199_floor_unit.py (gate 5c87e201, committed alone after the
pre-registration and not edited since). Run 2026-12-14, 2,000 worlds a cell, seeds 1199, 20261214 and the
fresh 777001; output `research/data/R-CL1199/gate_run.out`. **GATE GREEN on all three seeds.**

Miss share (true mu below the arm's lower bound; nominal 2.5%), range over the three seeds:

| Cell | K (shipped) | S′ | T | H |
|---|---|---|---|---|
| W1 tau/s 0.1 | 3.4 to 4.35% | 2.1 to 3.05% | = K | 3.0 to 4.0% |
| W1 tau/s 0.3 | **11.35 to 13.1%** | **2.6 to 3.65%** | = K | 8.55 to 9.8% |
| W2 tau 0 | 1.65 to 2.65% | 2.3 to 2.9% | = K | 1.85 to 2.75% |
| W3 hold n 60 | 2.7 to 3.25% | = K | refuses all | 3.3 to 4.3% |
| W3 hold n 250 | 2.05 to 2.85% | = K | refuses all | 1.95 to 2.95% |

  * **M1 held:** K misses 11.35 to 13.1% at tau/s = 0.3 (criterion >= 7.5%).
  * **M2 held:** S′ at most 3.65% in every cell (criterion <= 4.0%).
  * **M3 held:** R15's 2 x 16 and 3 x 10 are SIZED under K (0.5536, 0.5370) and UNSIZED_BELOW_FLOOR under
    S′; 29 x 1 is unsized under both (K reads NO_EVIDENCE: the row's alternating returns on one-bar
    trades are all +0.03, variance 0); 30 x 1 is SIZED 1.0 under both.
  * **M4 held:** on every hold S′'s record is K's, by construction.
  * **M5 (reported):** mean sized fraction over no-edge worlds at tau/s = 0.3: K 0.190 to 0.199, S′
    0.142 to 0.149; at tau = 0 the two are within 0.003.

**The prediction** held: K 11 to 13% (predicted 10 to 20); S′ 2.1 to 3.65% (predicted 2.5 to 4; four
cells came in under 2.5, which is conservative, not a miss). T equals K on every timing cell, as step 3
said: the floor alone does not touch the error. H recovers about a quarter of K's excess.

**Disclosed:**
  * The worlds draw G = 30..60 trades, so every timing world clears both floors: the coverage criteria
    test the ERROR, not the floor. The floor's effect is M3's (R15's shapes) and step 1's store count (0
    of 49 paths reach 30 trades).
  * The worlds are drawn (grade E): normal trade effects and GARCH holds with parameters chosen a priori.
    How large tau/s is on the estate's own timing paths is not measured (~~53 runs on 10 timing paths~~ 16 runs on the 10 timing paths, 53 being all 47 paths: corrected 2026-12-14 on verify_claims, step 1 table summed;
    before 2026-11-16 cannot estimate it; the 2026-11-16 cohort is held).
  * S′ is a candidate in the gate, not a build: a kept kind waits for Hussain.

### The recommendation after the results

**S′, NOT BUILT (kept kind, sizer).** For a timing strategy the ruled 30 counts trades, and the edge's
error is clustered by trade (CR1, t(G - 1)); for a buy-and-hold it counts held bars, exactly as
shipped. The 30, the 0.25 fraction and the shrink (R-CL466-1) stand.

**Agreement:** the store (step 1: the only paths sized today rest on one entry each), the sources (step
2: a hold's bars are close to independent, a trade's are a cluster, 30 clusters is near the honest edge)
and the simulation (K misses 11 to 13% where trades carry a shared shift, S′ at most 3.65%) agree that a
timing path's bars should not be counted as independent tests and a hold's may be. They DISAGREE on one
thing: the sources say 30 clusters over-reject (6.8% two-sided), while the simulation's S′ stays under
3.65% one-sided, because t(G - 1) and CR1 together correct most of what Cameron & Miller's z-based rates
show; that is read as agreement in direction, not proof at G below 30.
