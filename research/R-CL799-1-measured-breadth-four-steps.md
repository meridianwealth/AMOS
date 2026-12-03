# R-CL799-1: which breadth is "the measured effective breadth" in Z3's done-when, the four steps

Cluster F13-BREADTH-AND-THEME, row CL-799 (register row Z3 `M14-BREADTH-RESTATED`). Session A10,
worktree wt-A10, 2026-12-03.

**Four-step: step 4 of 4**

Why this note exists. Addendum 1327 (2026-11-19) put R-CL799-1 IN FORCE as built, "per amos-assistant
2026-11-19", owing the four steps before any ask. Its note `research/R-CL799-breadth-restated.md` is not a
four-step note, and F13's close F13-20261119T123023Z-278 came back NOT CLOSED on check A (F272 / CL-1043).
Before writing this note, `adopt_authority.ruled_index` was run over `MILESTONE_LEDGER.md` (2026-12-03, at
amos-assistant's word): it holds no R-CL799 id, and every ledger line naming R-CL799 sits inside addendum
1327. The reading is self-resolved, not his, so the four steps are owed (not a CL-1051 case).

The reading under test, verbatim from addendum 1327: *"R-CL799-1: the measured breadth is the held book's
representative rank, with D-a and the floor beside it."*

## Route (R4, with file and quote)

The claim: vault `05-build/open-items.md`, row CL-799, *"M0's years-to-evidence figures (67.7 / 30.1 / 10.8 /
4.2) still rest on breadth forced to 1 and have not been restated at the measured effective breadth."* The
question this note answers is narrower: WHICH measured breadth. Steps 1 to 5 were run in the earlier note
(section 1) and are not repeated here. Step 4 answers what governs: `research/detectability.years_to_evidence`
computes *"portfolio_sharpe = single_sharpe * math.sqrt(max(eff_breadth, 1e-9))"*. So B is whatever number
makes ONE stream's Sharpe times sqrt(B) equal the book's Sharpe. That is the consumer's own definition, and
every reading below is held to it.

## Classification

A record read by people. No money, venue order, universe, compliance, §51/§46.3 amendment, external send or
new number in a decision path. `EFFECTIVE_BREADTH_TODAY` (read by `runtime/power_gate.py` for one candidate)
is R-CL799-3's matter and is not touched here.

## 1. Step 1: break each option alone, on our stores

Measured by `research/R-CL799-1-gate/step1_measure.py` (read-only, live root
C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod, 2026-12-03T10:15Z, tree at 832dbb53); output
`research/R-CL799-1-gate/step1_run.log`. Every figure below is derived from data, from that log, unless it
says otherwise.

### 1.1 What the stores say today

- **The held book has changed since the reading was made.** On 2026-11-19 it held 5 members. Today
  `load_held_book` admits **24** of 49 (25 excluded). 19 HOLD-* strategies that were excluded on 11-19 as
  *"declared absence (13A): T1: 14 bar points < the 20-point floor"* now carry scores. S-BG-0239 is now OUT
  (*"negative score is not a weight"*). The earlier note's pre-mortem named exactly this (*"The held book
  changed ... it is a snapshot, not a standing number"*), and it has happened inside two weeks.
- The earlier measurement script no longer runs on this book: its fixed 3,300-bar window is longer than the
  24 members' common history (2,886 dates, 2014-12-24 to 2026-12-02): `IndexError` at line 80.
- **An identity, checked on the stores.** For an equal-risk book (each stream scaled to unit volatility, then
  averaged), the book's Sharpe is Σsᵢ / sqrt(1ᵀR1). So (S_book / s̄)² = n² / 1ᵀR1 **for any Sharpe vector**,
  equal or not. That is the §18 count computed from the full correlation matrix. The log shows it to three
  decimals in every window (common: 4.295 = 4.295; last 756: 6.828 = 6.828; each half likewise). So M0's B
  has an exact measured counterpart for the equal-risk book, and it is not an eigenvalue rank.

| Window (24 members) | n²/1ᵀR1 (= realised equal-risk scaling) | 1ᵀR⁻¹1 (optimal, equal Sharpes) | representative rank | effective rank | participation ratio | realised optimal (in-sample Sharpes) |
|---|---|---|---|---|---|---|
| common, 2,886 days | **4.295** | 6.699 | 12.805 | 15.862 | 9.571 | 8.794 |
| last 756 | 6.828 | 9.792 | 17.476 | 18.569 | 14.044 | 10.910 |
| first half, 1,443 | 3.671 | 5.960 | 11.079 | 14.342 | 7.835 | 14.093 |
| second half, 1,443 | 5.323 | 8.756 | 16.348 | 17.247 | 11.573 | 9.527 |

Also: pairwise date-aligned ρ̄ 0.158, so §18's n/(1+(n-1)ρ̄) is 5.187; on co-active days ρ̄ 0.173, so 4.830.
The traded pair (BTC-USD, XRP-USD): ρ 0.459, so 1.371 on full history; ρ 0.724, so 1.160 on the last 756.
R5's yearly record (`artifacts/breadth/breadth_2026-10-13.json`, its own `due` flag reads True) gives a
representative rank of 2.72 to 3.58 per reference instrument (AMD 2.721, XAUUSD 2.823, BTC 2.842, SPY 3.350,
EURUSD 3.577).

### 1.2 (a) The reading as built: the held book's representative rank (headline), with D-a and the floor beside it

**Breaks.** At n=5 it was 5–11% above the realised scaling (earlier note, section 3). At n=24 it reads 12.8
against a realised 4.3, which is **3.0x generous**, and the gap moves with the window (2.6x to 3.0x). The
cause is structural. The representative rank counts *how many distinct directions* the correlation matrix
has. M0's B counts *how much the book's Sharpe exceeds one stream's*. With many weakly correlated members
plus one strong common factor (first eigenvalue 6.58 of 24), the first number grows with n and the second
saturates near 1/ρ̄. The years-to-evidence at this B would be read about 3x too short. **The reading fails on
the consumer's own definition once the book is not small.**

### 1.3 (b) D-a, the traded pair's §18 count (M0's literal quantity re-read)

**Breaks.** 1.16 to 1.37. It is a true measurement of an instrument pair, but the held book holds neither BTC
nor XRP (both excluded, negative score). It answers what `traded_universe` declares, not what is held. As a
headline it understates the book's breadth 3x to 5x.

### 1.4 (c) D-b, R5's yearly per-instrument family breadth

**Breaks.** 2.72 to 3.58 per reference instrument. It measures what the creation loop COULD express on one
instrument, gross of cost (`cost` 0.0 in the record), and it is an eigenvalue rank, so it carries break (a)'s
structural fault too. The record is also overdue by its own flag. It cannot be the book's B.

### 1.5 (d) The §18 count n²/1ᵀR1 on the held book (equal-risk scaling)

**Holds on the identity, breaks on stability.** It IS M0's B for an equal-risk book, exactly. It moves from
3.67 to 5.32 between halves and to 6.83 on the last 756 days, so one figure is a window choice. Its pairwise
form (5.19) uses different dates per pair and is not the same object: the matrix form on aligned dates is
the one the identity holds for. Weights: the held book carries score weights (0.025 to 2.289), not equal
risk. So the identity holds for the equal-risk book, not for the book as weighted. Named and not fixed here.

### 1.6 (e) 1ᵀR⁻¹1, the optimal equal-Sharpe book

**Breaks as a headline.** 5.96 to 9.79. It assumes weights chosen with the correlation matrix known, which no
held-book weighting does (scores are not R⁻¹-derived). It is a ceiling, not what the book earns.

### 1.7 (f) The realised optimal scaling, s'R⁻¹s / s̄², on the members' own Sharpes

**Breaks.** 8.79 on the common window, 14.09 on the first half, 9.53 on the second. It is driven by in-sample
Sharpe dispersion (first half: s_min −0.019, s_max 1.378), on the same history the members were admitted on.
It is a reused holdout by construction and moves 60% between halves.

### 1.8 (g) No single figure: a dated table of every form, no headline

**Breaks on use.** A reader of M00-notes needs one horizon. A table with 4.3 and 12.8 side by side and no
rule invites the shorter horizon. Kept as the FORM the record takes, not as the answer.

### 1.9 What survives step 1

Only (d) survives as the headline candidate, because it is the consumer's quantity exactly. Two faults stand
against it: window dependence (3.67 to 6.83), and weights that are not equal risk. (a), the reading in
force, fails at today's n by 3x. The step-2 sources must answer three questions:
1. Does the literature define breadth for the sqrt(B) law as an eigenvalue count or as the variance-ratio
   count?
2. How is a breadth figure stabilised across windows?
3. Does anything argue that eigenvalue-based effective-bet counts ARE the right scaling?

## 2. Step 2: sources at the breaks, fetched and quoted

A research leg ran on 2026-12-03 (session A10's research-leg agent). Full text was reached in HTML for two
sources only. The PDFs (Bailey & López de Prado, the CFA technical appendix, Risk Parity and Beyond)
came back as binary and could not be read, SSRN refused (403) and JOIM was absent (404). **Grinold 1989 and
Grinold & Kahn were NOT read in primary text, and nothing here quotes them.**

| Grade | Source | Depth | Quoted (verbatim) | Supports |
|---|---|---|---|---|
| A | Medo, Yeung & Zhang 2009, "How to quantify the influence of correlations on investment diversification", Int. Rev. Financial Analysis 18:34-39; https://arxiv.org/html/0805.3397 | FULL TEXT (HTML) | eq. 6, m_ef = Σ_ij (C⁻¹)_ij: "when investing in M correlated assets, the portfolio variance is the same as for m_ef uncorrelated assets"; eq. 8 at uniform correlation, m_ef = M/(1+(M−1)C), "equivalent to investment in only 1/C uncorrelated assets"; "We emphasize that the effective portfolio size m_ef is different from the inverse participation ratio." | (ii), the variance-ratio count, in its OPTIMAL-weight form 1ᵀC⁻¹1 |
| A | Polakow & Gebbie 2008, "How many independent bets are there?", J. Asset Management 9:278-288; https://arxiv.org/html/physics/0601166v3 | FULL TEXT (HTML) | Lemma 1.1: "The square root of N in mathematical statistics implies 'independence' amongst statistical units (here bets)."; §1.2: "select those eigenvectors with eigenvalues greater than or equal to one" ... "the number of such eigenvalues corresponds to an estimation of the effective dimensions of the subspace"; §1.3: "The effective dimensionality is estimated as no more than 9 dimensions, translating into an effective breadth of 3." | (i), an eigenvalue count. **ARGUES THE OTHER WAY**, and it does not show that its count reproduces the Sharpe scaling |
| B | Portfolio Optimizer blog, "The Matrix Effective Rank" (sells a portfolio-optimisation web API with an effective-rank endpoint); https://portfoliooptimizer.io/blog/the-matrix-effective-rank-measuring-the-dimensionality-of-a-universe-of-assets/ | FULL TEXT (blog); secondary for Roy & Vetterli | effective rank is "defined as the exponential Shannon entropy of its standardized eigenvalues" | (i) as a DIMENSIONALITY measure. It makes no Sharpe claim |
| C | CFA Institute refresher, "Analysis of Active Portfolio Management" (2025) | SECONDARY for Grinold | "breadth of the strategy measured by the number of independent decisions per year" | the concept only, with no formula. Shapes nothing |

**NOT USED, abstract only:** Buckle 2004 (J. Asset Mgmt 4(6):393-405, the abstract was summarised and not
read verbatim, no formula seen); Meucci 2009, "Managing diversification", Risk (paywalled abstract:
"effective number of bets", "entropy and constrained principal component analysis"); Ding & Martin 2017
(J. Empirical Finance 43:91-114, abstract summarised: an upper bound on IR as N grows). **NOT REACHED:**
Grinold 1989; Grinold & Kahn; Clarke, de Silva & Thorley 2006; López de Prado on the effective number of
trials; Ledoit-Wolf on stabilising windows.

### 2.1 What the sources change against step 1

- The one peer-reviewed full-text source with a formula for the count that scales VARIANCE (Medo et al.)
  gives (ii). It also says outright that this count is NOT the participation ratio, an eigenvalue count.
  That is step 1's identity, from the outside: the count the sqrt(B) law needs is a variance ratio. **This
  confirms break (a)** against the reading in force.
- The other-way source (Polakow & Gebbie) does treat an eigenvalue count as the law's N. It never tests
  that count against a book's Sharpe, and its "9 dimensions ... effective breadth of 3" is ambiguous on its
  own terms. It shapes the record (an eigenvalue rank may be shown as DIMENSIONALITY). It cannot stand as
  the headline B against a measured identity.
- **New against step 1:** Medo's form is the OPTIMAL-weight one (1ᵀC⁻¹1). Step 1's n²/1ᵀR1 is the
  equal-risk form. They agree only under uniform correlation. So the right count depends on how the book
  is WEIGHTED, which no source settles for a book of strategies. Step 3 must choose the weighting the book
  actually carries.
- Window stability (question 2) is unanswered by any source read. It stays a stated limit, carried by the
  measurement, not by the literature.

## 3. Step 3: refined options and the recommendation

Measured by `research/R-CL799-1-gate/step3_measure.py` (read-only, same live root, 2026-12-03); output
`research/R-CL799-1-gate/step3_run.log`. Derived from data.

### 3.1 What step 2 added, measured

Step 2 left one question open: which WEIGHTING. The held book is weighted by declared running score applied
to raw returns (`held_book.py`: *"weighted by its latest DECLARED running score"*). With equal per-stream
Sharpes, a book holding wᵢ of stream i has Sharpe s·Σuᵢ/sqrt(uᵀRu), where uᵢ = wᵢσᵢ. So
**B_w = (Σu)²/(uᵀRu) is exactly M0's B for the book as weighted.** u = 1 gives step 1's n²/1ᵀR1, and
optimal u gives Medo's 1ᵀR⁻¹1. Measured on the 24-member book, it equals the realised (S_book / s̄_u)² to
three decimals in every window, where s̄_u is the risk-weighted mean single Sharpe:

| Window | B_w (book as weighted) | n²/1ᵀR1 (equal risk) | representative rank | years at Sharpe 0.3, two-sided 1.960, at B_w |
|---|---|---|---|---|
| common, 2,886 days | **4.043** | 4.295 | 12.805 | **10.6** |
| first half | 3.634 | 3.671 | 11.079 | 11.7 |
| second half | 4.630 | 5.323 | 16.348 | — |
| last 756 | 5.685 | 6.828 | 17.476 | 7.5 |

### 3.2 The refined options

- **R-a (the reading in force):** headline = the held book's representative rank. Dropped. Step 1 broke it
  at n=24 (3.2x the book-as-weighted B: 12.8 against 4.0), and step 2's one full-text formula source says
  the variance count *"is different from the inverse participation ratio"*.
- **R-b:** headline = B_w on the held book's own weights, over the members' common aligned window. Beside it:
  the window range (first half, second half, last 756), n²/1ᵀR1, D-a (the traded pair, 1.16 to 1.37), and
  the representative rank labelled as DIMENSIONALITY, not a Sharpe scaling. Dated, with its members named.
- **R-c:** as R-b, but the headline is the LOWEST window's B_w (3.63), a floor instead of a central figure.
- **R-d:** headline = n²/1ᵀR1 (equal risk), with B_w beside it. Simpler, but it is the breadth of a book
  the estate does not hold.

### 3.3 Break-test before adopting (addendum 411's seven items)

- **Reused holdout.** The correlations and the identity check are on the members' admitted history. B_w is
  a correlation-and-weight quantity; the identity is algebra and holds on any sample. Score weights come from
  forward telemetry, not this window. The window range is shown. Holds, said.
- **Hindsight labels.** None assigned.
- **Small N per cell.** One book of 24; 2,886 common days. The book changed 5 → 24 in two weeks, so any
  figure is a dated snapshot. The membership is named in step 1's log.
- **Uncounted trials.** Four windows × four forms are all reported; the headline window (common, all
  dates) is fixed here, before the gate, not chosen from the results.
- **Cost differences.** The held book replays net of `SIDE_COST_BY_CLASS`; R5's record is gross. Different
  objects, stated.
- **A settled ruling it re-opens.** R5's statistic (addendum 533) rules what ADMITS breadth to the creation
  loop, and R-F13-2 rules its representatives. Neither rules M0's years-to-evidence. R-b leaves both
  untouched: the representative rank stays, shown as dimensionality. FIX4's two-sided convention is used as
  ruled.
- **An existing module it duplicates.** None. `family_collinearity` and `breadth_admission` compute
  eigenvalue forms, and `shortlist.effective_count` the uniform-ρ form. B_w is a three-line formula in a
  record, not a module. Nothing is built.

### 3.4 The recommendation

**R-b.** The measured effective breadth in Z3's done-when is **B_w = (Σu)²/(uᵀRu) on the held book as
weighted, over its members' common aligned window: 4.04 on 2026-12-03**, with the window range 3.63 to
5.69, n²/1ᵀR1 4.30, D-a 1.16 to 1.37, and the representative rank 12.8 labelled as dimensionality.

Reason: it is the quantity `years_to_evidence`'s own formula consumes, exactly, for the book the estate
holds (sections 1.1 and 3.1). The literature's one full-text formula source agrees on the variance-count
form (2.1). R-c's floor is shown in the range, not used as the headline: the floor is a window choice too.

**What changes against addendum 1327.** The headline STATISTIC changes; the restated years barely do. At
the ruled two-sided convention and Sharpe 0.3, 11-19's representative rank of 3.97 gave ~10.8 years and
B_w gives 10.6. That agreement is a coincidence of n=5 (where the two forms were close), not a
confirmation. The reading in force would today give 3.3 years, which is wrong by 3x. So R-CL799-1 is
CORRECTED, not confirmed. Step 4 tests the recommendation in simulation before it is put to anyone.

## 4. Step 4: pre-registration (committed BEFORE its gate `scripts/mc_cl799_breadth_form.py` exists)

The gate this governs is `scripts/mc_cl799_breadth_form.py`. It is committed alone after this, and is not
edited before the results. Everything below is fixed now.

### 4.1 What is under test

Whether R-b's headline, B_w = (Σu)²/(uᵀRu) estimated from a finite sample, recovers the TRUE breadth of a
weighted book in the sense `years_to_evidence` consumes. And whether the reading in force (the
representative rank, `breadth_admission.representative_rank`, as ruled) does. Truth is the population
B_w* = (Σu*)²/(u*ᵀR*u*), from the world's own R* and u* = w·σ*. This is exact by the identity in
sections 1.1 and 3.1.

### 4.2 Worlds (fixed)

Gaussian daily returns, T = 2,886 bars (the held book's common window). Per world, D = 100 draws. Per
draw: Sharpes drawn uniform on [0.3, 1.2] annual, daily vols uniform on [0.005, 0.02], weights lognormal
(μ 0, σ 0.8), all from the draw's seeded RNG.
- W1 to W3: one factor, n = 24, pairwise ρ = 0.05, 0.15 and 0.30 (loading sqrt(ρ)).
- W4: one factor, n = 12, ρ = 0.15.
- W5: one factor, n = 5, ρ = 0.15.
- W6: clustered, n = 24: six blocks of 4, ρ 0.6 within a block and 0.1 between.

### 4.3 Measures

For each draw: |log(est / truth)| for each of B_w (sample R, sample σ, the world's weights), n²/1ᵀR1
(sample), and the representative rank (sample, `REP_CUT_RHO` as ruled).

### 4.4 Plants, and the twin

- **RED plant:** the representative rank in W2 (n = 24, ρ 0.15, the regime measured on our book). Its
  median |log err| must exceed log(1.5). If it does not, the gate cannot see the fault step 1 measured, and
  the run is VOID.
- **GREEN twin (same path, same world):** B_w in W2. Its median |log err| must be at most log(1.10).

### 4.5 Seeds

Fixed seeds 799 and 20261203. One fresh seed is passed by `--seed`, and must differ from both fixed seeds:
the gate refuses with exit 2 if it does not. The decision rule must hold on all three.

### 4.6 The decision rule (fixed now)

**ADOPT R-b** if and only if, on every seed:
1. B_w's median |log err| ≤ log(1.10) in EVERY world; and
2. in every world with n ≥ 12, B_w's |log err| is below the representative rank's in at least 95% of draws.

If (1) fails in any world, R-b is NOT adopted as stated. The failing world is named and reported, and the
ask goes with R-c (the window floor), or with no headline, whichever the failure points to. Nothing is
re-run with changed worlds or bars.

### 4.7 Replay over the stores

The gate also recomputes B_w on the live held book (common window). It reports the result beside step 3's
4.043. A difference means the book moved. It is reported and is NOT a criterion.

## 5. Step 4 results, against the pre-registration at d1180f36 (gate committed alone at f3928d3f)

**Simulation leg:** scripts/mc_cl799_breadth_form.py (R24 literal; run at f3928d3f, output
`research/R-CL799-1-gate/run_f3928d3f.json`, seeds 799, 20261203 and fresh 2026120310).

**Verdict by the pre-registered rule: ADOPT R-b.** Both clauses held on every seed. Neither run was void:
the RED plant read RED and the GREEN twin read GREEN on all three seeds.

Median |log err| (all three seeds, range):

| World | n | B_w (R-b) | n²/1ᵀR1 | representative rank (reading in force) | B_w beats rep rank |
|---|---|---|---|---|---|
| W1 factor ρ 0.05 | 24 | 0.013–0.019 | 0.278–0.306 | 1.028–1.043 (≈2.8x) | 100% |
| W2 factor ρ 0.15 (RED plant / GREEN twin) | 24 | 0.013–0.017 | 0.140–0.148 | **1.469–1.493 (≈4.4x)** | 100% |
| W3 factor ρ 0.30 | 24 | 0.009–0.015 | 0.067–0.071 | 1.688–1.692 (≈5.4x) | 100% |
| W4 factor ρ 0.15 | 12 | 0.013–0.014 | 0.187–0.199 | 1.071–1.077 (≈2.9x) | 100% |
| W5 factor ρ 0.15 | 5 | 0.010–0.012 | 0.202–0.208 | 0.624–0.635 (≈1.9x) | 100% |
| W6 clustered | 24 | 0.014–0.016 | 0.120–0.126 | ~~0.254–0.258~~ 0.254–0.260 (≈1.3x) | 100% |

The tolerances were log 1.10 = 0.095 (twin and rule 1) and log 1.5 = 0.405 (plant).

**Store replay (reported, not a criterion):** the live held book, 24 members, 2,886 common dates:
B_w 4.043, equal to step 3's 4.043; n²/1ᵀR1 4.295; representative rank 12.805. The book has not moved since
step 1.

What the results add:
- The representative rank's error is not a small-sample effect. It is a different quantity: it grows with
  n and with a common factor, and it is closest where the structure is CLUSTERED (W6, 1.3x). That
  explains why it sat near the realised scaling on 11-19's five weakly correlated members. It was right
  there by structure, not by definition.
- n²/1ᵀR1 misses by 7–36% because it ignores the book's weights. That confirms step 2's point: the count
  must be the book AS WEIGHTED, so R-d is rejected on evidence as well as on argument.
- B_w's error at T = 2,886 is 1–2% (sampling only). Its real uncertainty on our stores is the WINDOW
  (3.63 to 5.69, section 3.1), which the simulation does not model. That range stays beside the headline.

**Agreement:** the three legs agree. The code's own consumer (`years_to_evidence`) needs the variance
count, which step 1 proved by identity on our stores. The literature's one full-text formula source
(Medo et al.) says the variance count *"is different from the inverse participation ratio"*. The
simulation recovers B_w to 1–2% and misses with the representative rank by 1.3x to 5.4x. **They disagree
in one place:** Polakow & Gebbie take an eigenvalue count as the law's N. Measured against a book's Sharpe,
that count fails here. They never tested it against a Sharpe.

### 5.1 What this does to R-CL799-1

R-CL799-1 as put in force (addendum 1327: *"the measured breadth is the held book's representative
rank"*) is **CORRECTED** by these four steps. The reading becomes: **the measured effective breadth is B_w
= (Σu)²/(uᵀRu) on the held book as weighted, over its members' common aligned window (4.04 on
2026-12-03, window range 3.63 to 5.69), with n²/1ᵀR1, D-a (the traded pair) and the representative rank
(labelled as dimensionality) beside it, dated and with its members named.** At the ruled two-sided
convention this gives 23.8 / 10.6 / 3.8 / 1.5 years at per-stream Sharpe 0.2 / 0.3 / 0.5 / 0.8.

That is close to addendum 1327's restated table, by the coincidence explained in section 3.4. The record
needing a correction is the STATISTIC NAMED, not the years. No code, constant or decision path changes
(R-CL799-3 untouched).

*Dated correction, 2026-12-03 (session A10): W6's representative-rank range in section 5's table read
0.254–0.258. The run's highest seed value is 0.2597 (seed 799), which rounds to 0.260. Found by
`tools/verify_claims.py`, which read the row WRONG against `research/R-CL799-1-gate/run_f3928d3f.json`.
Struck and corrected in place. No verdict, rule or other figure moves.*

*Dated note, 2026-12-03 (session A10), after `tools/refetch_check.py`'s independent run
(`R-CL799-1-measured-breadth-four-steps.refetch.json`):* all three external rows of section 2 (Medo et al.,
Polakow & Gebbie, the Portfolio Optimizer blog) read **SUMMARY-ONLY**. The checker saw their quotes only
through a fetch tool's summary, never in verbatim page text. Section 2's "FULL TEXT (HTML)" depth was the
research leg's own report, and an independent check does not confirm it. It is read from here on as
SUMMARY depth, unconfirmed verbatim. Nothing in the recommendation leans on those quotes: R-b stands on our
own measurement (grade D: the identity of sections 1.1 and 3.1, checked on the stores to three decimals,
and the simulation of section 5). The sources shape it and do not decide it. These rows are listed for
Hussain by the re-fetch record's own rule.
