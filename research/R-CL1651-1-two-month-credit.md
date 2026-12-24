# R-CL1651-1 — the ruled two-month, own-bars, confidence-weighted maturation credit: its design, tested against W0 (F283 / CL-1651, session A2)

*Four-step note. The direction is RULED (R-CL1137-1, ledger addendum 1994). What this note decides is the
design inside that direction: when a strategy first credits, how its confidence weight is computed, how
clustered bars are discounted, and how a credit rises as results accrue. The design returns to Hussain
with its measured cost before the router's live behaviour changes (addendum 1994's RULINGS seam).
Companion note: `research/R-CL1652-1-learning-efficacy.md` (the no-learning control).*

## 1. Step 1 — route, what exists, every option broken on our stores (session A2, 2026-12-24)

**Four-step: step 1 of 4**

**Route (R4).**
- **Step 2, the failing thing's own docstring.** `adaptive_apex/prospecting/maturation_legs.py`, LIMITS:
  *"Only 1d pass rows convert: a paper period is a day and a 1d bar is a day. An intraday row's bars have
  no recorded bars-per-paper-period conversion here, so its legs read UNRECORDED"*. `maturity()` credits
  `sum(inside) / w` only once the whole window W = max(legs) has passed: all or nothing.
- **Step 3, the provenance and its scope.** W0 is R-CL1134-1 (addendum 1926). Its legs are S1/S2 of
  `research/R-CL1137-1-maturation-window.md` (MinTRL at 1.0 annual, 95%; triple penance).
- **Step 4, who consumes the value.** `boundary_learning.run` turns MATURED rows into `MaturedOutcome`s;
  `return_router.ReturnRouter.apply_at_boundary` shrinks each patch's sum by n/(n+`ROUTER_K`), K = 4
  (a priori, grade E) and appends it to `data/prospecting/router_credits.jsonl`. CL-1137 found no reader
  of those credits (the tripwire `adaptive_apex/prospecting/credit_reader_tripwire.py`, addendum 1948).
- **Step 6, the ledger.** Addendum 1994 rules the direction: (1) at most two months of paper time;
  (2) each strategy in its own bars, clustered bars discounted; (3) credit at the cap weighted by the
  read's confidence, rising as results accrue; (4) a slight loss of accuracy accepted; (5) the learning
  measured with conviction (CL-1652). **Two months is his figure, chosen a priori by him.** The weighting
  and the discount are engineering's to research and test; the design returns to him.

**What exists** (`tools/capability_inventory.py --check` on maturation, confidence, shrink, autocorrelation).
- `adaptive_apex/testing/forward_exposure.py` `bar_returns` / `score_from_path`: one point per BAR, the
  series' own calendar q (Lo 2002), Lo's IID standard error, and the lag-1 autocorrelation
  `rho1`, *"RECORDED beside the score, not corrected for — at n near the floor it is itself noise"*. This
  is the own-bars reader the design must use; nothing new reads paper paths.
- `adaptive_apex/research/holdout_discipline.py` `mintrl_at_target` (eq. 13): the MinTRL count.
- `return_router.ROUTER_K`: the cross-outcome shrink n/(n+4) per patch, already applied after any
  per-outcome weight.
- `config/void_evidence.yaml`, applied through `forward_registry.read(...).void_record()`: S-BG-7900 and
  S-BG-7903 are void. The design must read paper through the same view.
- Nothing computes a per-outcome confidence weight, a calendar cap, or an effective sample size.

**Measured on our stores (derived from data).** `research/data/R-CL1651/m1.py`, run read-only on the live
tree's `data/tester/t1_state.jsonl`, the forward registry and `data/prospecting/fabric_ledger.jsonl` on
2026-12-24; output `research/data/R-CL1651/m1.out`.
- **49 strategies carry a paper path; every one is daily** (44 rows `1d`, 5 with no interval recorded, all
  stepped once a day). **No intraday strategy is on paper.** So the own-bars clause (2) changes nothing on
  today's stores; it is designed for the rows to come (677 of 799 performance-bearing judged rows were
  1d on 2026-12-11).
- Paper length: 26 to 88 bar returns per strategy, median 37.
- **10 of the 49 carry a fabric hand_off LOOK**, the router's join (5 HOLD-* rows from 2026-10-30, with
  37-38 returns; 5 S-BG rows from September, with 63-88). Two months of a weekday series is about 42
  bar returns, so **6 of the 10 are already past the cap and the other 4 reach it within a week.** Under
  any capped design the first credits land at the next phase boundary. That is why nothing is wired live
  before his ruling.
- Lag-1 autocorrelation over the 49 paths: median -0.011, quartiles -0.098 / +0.120, at n about 40, where
  its own sampling error is about 1/sqrt(40) = 0.16. **On today's daily paths, clustering is not
  distinguishable from zero.**
- **The cross-section's own prior spread is not positive.** Over the 47 non-void paths, the variance of
  the per-strategy mean daily returns (7.5e-06) is below the mean sampling variance of those means
  (1.6e-05): method-of-moments tau^2 = -8.5e-06. The paper means are no more spread than noise would
  make them (median mean / se = -0.05; grand mean -2.3 bp a day). An empirical-Bayes weight estimated
  from these stores is therefore 0 today.
- Found on the way, routed and NOT a new defect: S-BG-7900's path steps x1001 on 2026-10-10 (one bar
  return of +1000). That is CL-1397 (addendum 1728), and the id is void. It made the first m1 run read a
  grand mean of +7,848 bp until the void view was applied. **A credit that reads the paper store without
  the void view would credit it.**
- Shrink factor tau^2 / (tau^2 + s^2/n), with s = 0.0181 (median per-bar sd) and tau set a priori so the
  spread of TRUE means equals an annual Sharpe of 0.5 / 1.0 / 2.0: at n = 42 it is 0.04 / 0.14 / 0.40;
  at n = 252, 0.20 / 0.50 / 0.80 (m1.out). **Two months of daily results carries 4% to 40% of a full
  weight, depending entirely on the prior spread.** That spread is the design's one load-bearing figure.

**Every option, broken alone on these stores.** "Cap" = two months of calendar time from the first paper
period, in the strategy's own bars.
- **M0 — W0 as built** (max of the legs, all or nothing). Comparator only; ruled not to govern. Median
  704 to 6,512 days (R-CL1137-1 step 1); the 10 handed-off strategies are UNRECORDED on the triple-penance
  leg, so nothing ever matures.
- **M1 — cap, unweighted.** At the cap the window's mean is credited at full weight, then frozen.
  - Break: clause (3) asks for a confidence weight; at n = 42 the mean's standard error (s/sqrt(42) =
    28 bp a day) is about 13 times the grand mean. Full weight on that is the early-credit chasing gate 2
    measured (+1.8 to +3.1 bp/day for the 63/30 proxy, `artifacts/R-CL1134-1/gate2_healthy.json`).
- **M2 — cap, weighted by PSR** (the probability the true Sharpe exceeds 0, Bailey and Lopez de Prado
  2012).
  - Break: the weight grows with the OBSERVED sign. A loser gets weight near 0 and a winner near 1, so the
    credits are biased upward by construction. A symmetric form (|2 PSR - 1|) removes the sign bias but is
    not an estimate of anything; it has no target to be unbiased for.
- **M3 — cap, weighted by the share of evidence seen**, w = min(1, n_eff / MinTRL), MinTRL the family leg
  at the ratified 1.0 target.
  - The weight is fixed by the family's pre-pass moments and the count seen, not by the outcome, so it
    carries no sign bias. At n = 42 against a median MinTRL of 712, w = 0.059.
  - Break: it is R-CL1137-1's W4 with a cap. It needs the family MinTRL leg recorded, which a row without
    family holdout moments lacks.
- **M4 — cap, empirical-Bayes posterior mean**: credit = mean x tau^2 / (tau^2 + s^2 / n_eff), re-stated
  at each boundary with every result to date, so it rises as results accrue (Efron and Morris; to be read
  at step 2).
  - Break: tau^2 estimated from today's cross-section is not positive, so every credit is 0 today. That
    is honest (the paper record does not yet separate strategies) but it means the design rests on an
    a-priori tau, a NEW NUMBER in a decision path (step 6 class), which is why the design returns to him.
- **M5 — own bars and the clustered-bar discount, carried by every capped option.** n_eff from the
  EXISTING `adaptive_apex/execution/quote_windows.py` `effective_samples` (Geyer's initial-positive-sequence
  estimator, *"n / (1 + 2 * sum)"*, clamped to [1, n], truncated at the first non-positive
  autocorrelation, so a discount is never an inflation). Not a fourth `effective_n` (its own docstring:
  those are ICC design effects over trials; this is time-series variance inflation, which is what
  clustered bars are).
  - Break: rho at n = 40 has a sampling error of 0.16, so the discount itself is noise on daily paths.
    Its value is for intraday rows, where bars inside a day cluster, and none is on paper. It lives in
    `execution/`; importing it from `prospecting/` crosses a layer, to be settled at step 3.

**The finding step 1 adds.** M3 and M4 are one family. With tau = SR* s / sqrt(252) (a prior spread of
true Sharpe SR* a year), M4's weight is n / (n + 252 / SR*^2), and MinTRL at SR* is roughly
1.645^2 x 252 / SR*^2 at normal moments, so M3's weight is about n / (2.7 x 252 / SR*^2). **Both are a
count seen over a count needed; M4 is the one that is an estimator** (the posterior mean under a normal
prior), so it has a target to be measured against, and M3 does not.

**Differential.**
- (A) The gap is a weighting rule: the credit needs a confidence weight inside a two-month cap.
- (B) The gap is the prior: any weight that is an estimator needs the spread of true means, which our
  stores cannot yet estimate (tau^2 < 0), so the real missing mechanism is how that spread is set before
  data can set it, and how data takes over when it can.
- What separates them: under (A) M3 would do; under (B) M3 hides the prior inside the MinTRL target.
  The m1 algebra shows M3 IS a prior (SR* = 1.0) with a 2.7x stiffer count. **(B) is the reading**; the
  design must name its prior and say when the cross-section replaces it.

**Gap (R3).** Missing: a credit rule that (i) credits at most two months after the first paper period,
(ii) counts evidence in the strategy's own bars with a clustering discount, (iii) weights by a stated
prior, (iv) re-states as results accrue. Today, in its absence: the router credits nothing, ever, for
every handed-off strategy (UNRECORDED legs), so the fabric's scope receives no outcome feedback.

**Classification.** A new number in a decision path (the prior spread, and the cap's conversion to bars)
and a change to a ruled rule's live behaviour. **STOP class: designed and tested here, built behind no
live switch until Hussain rules the design** (addendum 1994: "their design returns to him before the
router's live behaviour changes").

**Pre-mortem.** Assume the capped credit failed in a month: why? (a) The first boundary credited the 10
strategies at weights that moved the fabric's scope on noise (a too-wide prior). (b) The credit read the
paper store without the void view and credited a rescaled path. (c) Re-stating credits each boundary was
summed by a reader as if they were increments, double counting. (d) The prior was so stiff that nothing
ever credited visibly, and the learning test (CL-1652) read no effect because there was none to read.
Step 4 measures (a) and (d); (b) and (c) are build requirements.

## 2. Step 2 — graded sources on crediting an early, noisy read, and on clustered observations (session A2, 2026-12-24)

**Four-step: step 2 of 4**

Every source below was downloaded to an isolated folder and read in FULL TEXT, extracted locally with
pypdf (`py -3.14 -I`). Each quote was checked verbatim, whitespace-normalised, by
`research/data/R-CL1651/quote_check.py` (output `research/data/R-CL1651/quote_check.out`: 10 of 10
FOUND). Each source is cited by its PDF's sha256 prefix; the texts are kept out of git.

| Grade | # | Source | Quote (location), depth | Bears on | Scope | Used |
|---|---|---|---|---|---|---|
| A | S5 | Efron and Morris 1975, Data Analysis Using Stein's Estimator and its Generalizations, JASA 70(350):311-319, doi:10.1080/01621459.1975.10479864 | "The problem is to predict each player's batting average over the remainder of the season using only the data of Column (1) of Table 1." (s2); "The efficiency of Stein's rule is 3.50 (=17.56/5.01) in this example." (s2); "Stein's estimators achieve uniformly lower aggregate risk than the MLE but permit considerably increased risk to individual components of the vector" (s2); the positive-part rule "avoids the possible gross errors of the Bayes estimator if" the prior variance is misspecified (s1). FULL TEXT, journal PDF sha256 542361e5c05a4e90, 10 pages | M4: an early, short read (45 at bats of a season) shrunk toward the group mean predicts the REST of the season 3.5 times better in total squared error than the raw early read: the exact shape of crediting at two months | equal variances required ("requires equal variances", s2), k = 18 players, a binomial with a variance-stabilising transform; the gain is AGGREGATE: an individual extreme (Clemente) can be over-shrunk, which their limited-translation rule bounds | USED |
| A | S6 | Lo 2002, The Statistics of Sharpe Ratios, Financial Analysts Journal 58(4):36-52, doi:10.2469/faj.v58.n4.2453 | "can be overstated by as much as 65 percent because of the presence of serial correlation in monthly returns" (abstract); "the rankings of hedge funds based on Sharpe ratios can change dramatically" (abstract); stationarity covers "conditions that allow for serial correlation, conditional heteroskedasticity, and other forms of dependence and heterogeneity in returns" (Non-IID Returns). FULL TEXT, PDF sha256 2042a6992ca93c63, 17 pages | M5: dependent observations carry less information than their count, and ignoring it re-orders strategies; the correction is a robust (HAC-type) variance, of which an effective sample size is the scalar form | monthly hedge-fund returns; annualisation, not crediting; asymptotic | USED |
| A | S1 | Bailey and Lopez de Prado 2012, The Sharpe Ratio Efficient Frontier, J. Risk 15(2); preprint https://www.davidhbailey.com/dhbpapers/sharpe-frontier.pdf (R-CL1137-1's S1, re-read) | "it allows us to establish the track record length needed for rejecting the hypothesis that a measured Sharpe ratio is below a certain threshold with a given confidence level" (s1); "The moments inputted in Eq. (13) must be computed on longer series for CLT to hold." (s4). FULL TEXT, author preprint sha256 7a756315dc645e34 | ARGUES THE OTHER WAY: a two-month record is far below the length at which a Sharpe can be told from a threshold, and even its moments are unreliable on a short series | a significance test, not an estimator: it says when a credit is CERTAIN, not how much partial credit is unbiased | USED |
| A | S3 | Garivier and Moulines, On Upper-Confidence Bound Policies for Non-Stationary Bandit Problems, arXiv 0805.3415v1 (ALT 2011) (R-CL1137-1's S3) | "Standard soft-max and UCB policies are not appropriate for abruptly changing environments" (s1), read in full at R-CL1137-1 | for the cap: under change, a long memory credits a stale mean | regret, bounded rewards | USED (via R-CL1137-1, not re-quoted) |

**Grading the decision.**
- **Decide on A.**
  - **S5 is the design's centre.** Crediting at two months is predicting the rest of a strategy's life
    from its first part, which is S5's problem exactly. S5 measures that the shrunk early read beats the
    raw one by 3.5x in aggregate. So M4 is not a heuristic: it is the estimator S5 tested. Its two scope
    conditions are build requirements: (i) equal variances, so the shrink must be computed per strategy
    from its own standard error (the unequal-variance form S5's s3 generalises to, not one factor for
    all); (ii) the positive-part rule, so a non-positive estimate of the spread (step 1's tau^2 < 0)
    gives a shrink of 0, never a negative weight.
  - **S5's own warning shapes it:** aggregate gain, individual risk. Credits feed the PATCH level
    (the router sums members), which is the aggregate S5 measured. That fits. A single strategy's
    credit read alone is the component S5 warns about.
  - **S6 confirms M5's direction** (dependence overstates, and re-orders) and its form (a robust
    variance). `effective_samples` is that form's scalar, already in the estate.
  - **S1 argues the other way, and is right on its own question.** Two months cannot make a credit
    certain. Hussain accepted that (addendum 1994 (4)). What S1 does not say is that an uncertain credit
    must be zero: S5 shows a shrunk partial credit is better than either extreme in aggregate. **S1's
    scope is the certainty of a verdict, S5's the accuracy of an estimate; the ruling asks for the
    second.**
- **Let B shape.** No B source.
- **Never lean on C.** None.
- **E, to pre-register.** No source measures M4 in our setting: daily strategy returns with decay,
  credit summed per patch, against W0. Step 4 simulates it. The prior spread tau, which S5 estimates from
  the cross-section and our stores cannot yet (step 1), must be set a priori and tested for robustness.
- **Unsourced.** No source found on the best floor for tau when the cross-section gives tau^2 <= 0.
  Searched: S5 (positive-part rule sets the shrink to 0), nothing else. Stated as a gap, not an absence.

## 3. Step 3 — the options refined, and the recommendation (session A2, 2026-12-24)

**Four-step: step 3 of 4**

**Refined with step 2.**
- **M1 (unweighted at the cap)** is the raw early read S5 measures as 3.5x worse in aggregate than the
  shrunk one, and gate 2's early-credit proxy (+1.8 to +3.1 bp/day). Carried to step 4 only as the
  bound on what "no weighting" costs.
- **M2 (PSR weight)** is dropped: its weight follows the observed sign, so its credits are biased upward
  by construction (step 1), and no source makes a significance probability an estimator.
- **M3 (share of MinTRL)** and **M4 (EB shrink)** are one family (step 1's algebra). M4 is S5's estimator
  and has a target to be unbiased for; M3 is the same count ratio about 2.7x stiffer with no target.
  M3 is carried to step 4 as the stiff alternative.
- **M5 (own bars, clustering)** is carried inside every capped option. S6 says dependence overstates and
  re-orders; Geyer's truncation in `effective_samples` only ever discounts.

**Recommendation: D1 = M4 + M5 inside a two-month cap, re-stated at each boundary.**
1. **When.** A handed-off strategy first credits at the first phase boundary on or after its first paper
   period plus two calendar months (Hussain's cap, addendum 1994 (1); calendar, so a 24/7 and a weekday
   series wait the same time and the 24/7 one simply has more bars). W0's own maturity, where recorded and
   earlier, also opens it (it never is: W0's minimum is 704 days).
2. **What is counted.** The strategy's own bar returns, `forward_exposure.bar_returns`, read through the
   registry's void view; n_eff = `execution.quote_windows.effective_samples` of those returns (S6; the
   function is pure and imported, not copied, so there is no fourth `effective_n`).
3. **The weight (S5, per strategy, positive part).** b = tau^2 / (tau^2 + s^2 / n_eff), where s is the
   strategy's own per-bar sd. **tau is set a priori so the spread of TRUE edges equals an annual Sharpe
   of `RETRY_TARGET_SHARPE_ANNUAL` = 1.0** (R-CL774-1, ratified; carried here as a scope extension, as
   R-CL1134-1 carried it to the MinTRL leg): tau = 1.0 x s / sqrt(q), q the series' own bars per year.
   Then b = n_eff / (n_eff + q / 1.0^2). For a daily series, q is about 252: b = 0.14 at two months, 0.50 at
   a year, 0.80 at four years. The weight depends on how much evidence there is, never on its sign.
4. **The credit.** contribution = b x (mean bar return), the posterior mean of the strategy's edge under
   a zero-centred prior (an edge is presumed absent until shown). The router's patch shrink n/(n+K)
   is unchanged and applies after.
5. **Rising.** Each boundary RE-STATES every opened strategy's credit from all its results to date, so b
   rises as n_eff grows. The router row then carries the patch credit as a SNAPSHOT, marked
   `restated: true`, which supersedes the earlier row; a reader that sums rows double counts, which is
   pre-mortem (c), and the row says so in its basis. CL-1137's tripwire found no reader today, so the
   shape change breaks none.
6. **Leaving.** Intention to treat, as W0: a strategy that leaves before its cap credits at the cap with
   its missing days counted as 0; one that leaves after keeps its last re-stated credit, frozen.
7. **The cross-section.** The method-of-moments tau^2 over opened strategies is RECORDED beside the a
   priori tau on each row (step 1: -8.5e-06 today). It does not govern. Letting it govern, once it is
   positive on enough strategies, is a later ruling with its own evidence.

**What Hussain is asked.** "Credit each strategy two months after it starts paper, at about one seventh
of its full weight, rising to half at a year, with the weight set by how much evidence there is and the
prior that a true edge is about Sharpe 1 a year?" Beside it: M3 (stiffer: about one twentieth at two
months) and M1 (full weight at two months), each with step 4's measured cost against W0.

**Break-test of the recommendation (step 14's seven).**
- **Reused holdout:** none. The credit reads paper results only, after hand-off.
- **Hindsight labels:** none. The cap is fixed at the first paper period; the prior is fixed a priori;
  b depends on n_eff and q, never on the outcome's sign or size.
- **Small N per cell:** 10 handed-off strategies over 5 patches today, at most 4 in one. The router's
  own n/(n+K) is what guards that, unchanged. Stated.
- **Uncounted trials:** five weightings (M1 to M5) and one rejected (M2), all listed; step 4 runs M1, M3,
  D1 and W0, and reports every one.
- **Cost differences:** none; paper returns are net of registry costs.
- **A settled ruling it re-opens:** Q13's "no credit while a leg is unrecorded" and R-CL1134-1's
  all-or-nothing window. Both are superseded in direction by addendum 1994 (R-CL1137-1 RULED); the
  design itself is his to rule, which is why it is not wired.
- **An existing module it duplicates:** none. It reuses `bar_returns`, `effective_samples`, the void view
  and `RETRY_TARGET_SHARPE_ANNUAL`, and adds only the cap, the weight and the re-statement.

## 4. Step 4 — pre-registration, committed alone before the module, the gate and any run (session A2, 2026-12-24)

**Four-step: step 4 of 4 (pre-registration)**

**What is built first, unwired.** `adaptive_apex/prospecting/capped_credit.py`: pure functions for D1
(the cap date, n_eff, the weight b, the re-stated credit), M1 and M3. Nothing on the tick's path calls it;
`boundary_learning` is not touched. The gate imports it, so the gate runs the shipped path.

**Gate:** `scripts/mc_r_cl1651_1_credit.py`, committed after this section and before any scored run.

**World (all a priori, grade E, chosen to bracket, not to fit).**
- 20 patches; patch quality p ~ U(0.1, 0.9); hand-offs one per 60 days per patch for the first 2 years
  of a 4-year horizon (1,008 weekdays); daily SD 0.01; weekday bars, q = 252.
- A strategy is real with probability p; a real one's true annual Sharpe is U(0.5, 1.5), a false one's
  -0.2 (gate 2's and R-CL1137-1's values, unchanged).
- Three worlds: **I** (independent bars, no decay), **D** (half-life H = 1 year from hand-off,
  R-CL1137-1's bracket), **C** (AR(1) bars with rho = 0.3, no decay: the clustered case, where n_eff
  matters).
- A strategy is retired (intention to treat, returns 0 after) when its paper drawdown passes 15% (a
  priori; the shipped stop-out is not under test here).

**Rules compared, each at quarterly boundaries (every 63 weekdays).**
- **W0** in its SHORTEST form, MinTRL leg only (`mintrl_at_target(252, 0, 3, 1.0)`), all or nothing,
  frozen at maturity. Omitting the triple-penance leg favours W0; stated.
- **M1:** opened at the first boundary on or after 42 weekdays (two months), credit = raw mean of all
  results to date, re-stated.
- **M3:** opened the same, credit = min(1, n_eff / MinTRL) x mean, re-stated.
- **D1:** opened the same, credit = n_eff / (n_eff + q / 1.0^2) x mean, re-stated (the recommendation).
- The patch credit at a boundary = (sum of members' current credits) x n/(n + 4), the router's own
  shrink; a patch with no opened member reads 0.

**Truth.** T2 = a strategy's true daily mean ON the boundary (0 if retired); a patch's truth = the mean
T2 of its handed-off members on that boundary.

**Metrics, per rule, world and seed.**
- **R:** Spearman rank correlation of patch credits with patch truth, averaged over the 16 boundaries.
- **E:** RMSE of each opened strategy's credit against its T2, in bp/day, pooled over boundaries.
- **B:** mean (credit - T2) over opened strategies, in bp/day.
- **K:** strategies credited at years 1, 2, 3, 4.
- **Cost against W0 (reported, no bar):** on the boundaries where W0 has credited a strategy, D1's E
  minus W0's E over those same strategies, and R difference.

**Criteria, fixed now.**
- **(a) No chasing:** D1's B <= +0.5 bp/day in every world on every seed.
- **(b) Shrinking is worth it (S5 replicated):** D1's E < M1's E in every world on every seed.
- **(c) It learns earlier than W0:** D1's R exceeds W0's by at least 0.10 in every world on every seed.
- **The recommendation stands if (a), (b) and (c) all hold.** It FALLS to M3 if M3's R >= D1's R + 0.02
  in every world on every seed and M3 meets (a); otherwise, if (a), (b) or (c) fails, D1 is not
  recommended and the failure is the finding.
- Thresholds are a priori (grade E): 0.5 bp/day is R-CL1137-1's bound; 0.10 of rank correlation is the
  smallest difference worth a ruling, 0.02 the noise allowance for a tie.

**RED.** `--plant-sign-weight`: D1's weight replaced by the PSR of the strategy's own record (M2's sign-
following weight). Criterion (a) must FAIL on at least one seed.

**Seeds.** Fixed: 1651 and 2026. Fresh: the run day as YYYYMMDD. Each seed runs 6 worlds per setting.

## 5. Step 4 results (session A2, 2026-12-24)

The results are read against pre-registration 07b9f55d (section 4). The module is
`adaptive_apex/prospecting/capped_credit.py` (fc1cd815, unwired); the gate is
`scripts/mc_r_cl1651_1_credit.py` (d2630195, committed alone), run on seeds 1651, 2026 and 20261224,
6 draws of each world per seed. W0's MinTRL leg is 684.15 bars.

Records:
- `artifacts/R-CL1651-1/gate_healthy.json`: PASS, verdict **D1 STANDS**.
- `artifacts/R-CL1651-1/gate_red_sign_weight.json`: RED-AS-EXPECTED.

Each cell gives E (RMSE against T2, bp/day) / B (mean bias, bp/day) / R (patch rank correlation).

| seed | world | W0 | M1 | M3 | D1 | D1f (no bar) |
|---|---|---|---|---|---|---|
| 1651 | I | 3.15 / +0.77 / 0.160 | 5.46 / +0.39 / 0.632 | 2.83 / -0.49 / 0.653 | 2.69 / -0.48 / 0.658 | 3.26 / +0.05 / 0.552 |
| 1651 | D | 2.94 / +0.74 / 0.035 | 5.57 / +0.65 / 0.423 | 2.43 / -0.01 / 0.386 | 2.46 / +0.03 / 0.415 | 3.17 / +0.70 / 0.339 |
| 1651 | C | 3.66 / +0.97 / 0.045 | 6.87 / +0.89 / 0.420 | 2.37 / -0.31 / 0.440 | 2.52 / -0.12 / 0.442 | 3.32 / +0.51 / 0.349 |
| 2026 | I | 3.18 / +1.01 / 0.159 | 5.56 / +0.60 / 0.581 | 2.95 / -0.50 / 0.585 | 2.79 / -0.48 / 0.594 | 3.35 / +0.07 / 0.519 |
| 2026 | D | 2.74 / +0.59 / 0.034 | 5.49 / +0.39 / 0.418 | 2.31 / -0.08 / 0.391 | 2.38 / -0.05 / 0.417 | 3.08 / +0.59 / 0.325 |
| 2026 | C | 3.69 / +1.04 / 0.059 | 6.76 / +1.01 / 0.446 | 2.31 / -0.34 / 0.451 | 2.42 / -0.14 / 0.464 | 3.24 / +0.54 / 0.370 |
| 20261224 | I | 3.45 / +1.16 / 0.167 | 5.59 / +0.71 / 0.642 | 3.02 / -0.48 / 0.648 | 2.82 / -0.47 / 0.658 | 3.44 / +0.13 / 0.599 |
| 20261224 | D | 3.13 / +0.96 / 0.071 | 5.77 / +0.81 / 0.457 | 2.52 / +0.07 / 0.464 | 2.52 / +0.10 / 0.472 | 3.20 / +0.76 / 0.375 |
| 20261224 | C | 3.73 / +1.11 / 0.075 | 7.02 / +1.01 / 0.452 | 2.37 / -0.30 / 0.456 | 2.51 / -0.08 / 0.468 | 3.31 / +0.55 / 0.370 |

Cost against W0, on the strategy-boundary pairs W0 has credited, and strategies credited per world by
years 1 and 4:

| seed | world | W0 pairs | D1 E minus W0 E on them | D1 R minus W0 R | credited y1 / y4, W0 | credited y1 / y4, D1 |
|---|---|---|---|---|---|---|
| 1651 | I | 2062 | -1.25 | +0.498 | 0.0 / 109.3 | 71.2 / 169.3 |
| 1651 | D | 2018 | -1.04 | +0.380 | 0.0 / 108.8 | 71.2 / 168.8 |
| 1651 | C | 2020 | -1.77 | +0.397 | 0.0 / 108.3 | 69.8 / 168.3 |
| 2026 | I | 2012 | -1.28 | +0.435 | 0.0 / 108.8 | 71.8 / 168.8 |
| 2026 | D | 1943 | -1.04 | +0.383 | 0.0 / 106.7 | 68.8 / 166.7 |
| 2026 | C | 1988 | -1.79 | +0.405 | 0.0 / 107.8 | 70.7 / 167.8 |
| 20261224 | I | 1998 | -1.37 | +0.491 | 0.0 / 107.8 | 71.2 / 167.8 |
| 20261224 | D | 2004 | -1.16 | +0.401 | 0.0 / 108.3 | 70.8 / 168.3 |
| 20261224 | C | 2008 | -1.84 | +0.393 | 0.0 / 109.0 | 70.8 / 169.0 |

**Criteria.**
- **(a) PASS, every world, every seed.** D1's B runs from -0.48 to +0.10 bp/day. Its negative side in
  world I is the shrink toward a zero prior doing what it is for; the bar is one-sided by
  pre-registration.
- **(b) PASS, every world, every seed.** D1's E is 2.38 to 2.82 against M1's 5.46 to 7.02: the raw
  early read is about twice as far from the edge. S5 replicates on the shipped path.
- **(c) PASS, every world, every seed.** D1's R exceeds W0's by 0.380 to 0.498. W0 credits nothing in
  year 1; D1 credits about 70 strategies per world in year 1.
- **No fall to M3.** M3's R is below D1's in every cell. M3 has the lower E in worlds D and C
  (2.31 to 2.52 against 2.38 to 2.52), so the stiffer weight buys a little accuracy where bars cluster
  or edges decay, and pays it in rank.
- **RED: caught on every seed.** The sign-following PSR weight puts D1's B at +1.38 to +2.31 bp/day.
  (a) fails on all three seeds.

**What the result says, beyond the criteria.**
- **The accepted "slight loss of accuracy" (addendum 1994 (4)) is not a loss here.** On the pairs W0
  credits, D1's E is 1.04 to 1.84 bp/day LOWER than W0's. W0's all-or-nothing read is a raw mean
  over 684 bars, about 3.8 bp/day of noise against edges of under 1 bp/day, and it is frozen while
  the edge decays or the strategy stops out. W0's own B is +0.59 to +1.16 bp/day, reported, no bar.
- **Section 3 (6)'s freeze of a post-cap leaver FAILS the (a) bound in 6 of 9 cells** (D1f, worlds D
  and C, +0.51 to +0.76 bp/day). It was reported without a bar, so it decides nothing by itself. But
  it is the gate's own evidence that freezing a leaver's credit is biased upward. So the design put
  to Hussain is D1 **as run**: a leaver's later days count as 0 and its credit keeps being re-stated.
  Section 3 (6)'s freeze is dropped.
- Grade E world, a priori throughout. It brackets clustering (rho 0.3) and decay (H 1y). It does not
  test intraday series: none is on paper today (step 1).

**The ask, with its measured cost.** D1 as run: credit each strategy at the first quarterly boundary
two calendar months after it starts paper, at weight n_eff / (n_eff + q), so about 0.14 at two months
of daily bars, 0.5 at a year and 0.8 at four years. Re-state the credit at each boundary from all of the
strategy's results, with a leaver's later days counted as 0. Measured against W0: it ranks patches
better by 0.38 to 0.50 of rank correlation, and its credits are closer to the edge by 1.0 to 1.8 bp/day
on W0's own credits. Beside it: M3, stiffer, which ranks worse and is slightly more accurate under
clustering, and M1, the raw read, about twice the error. Nothing is wired before his ruling.

## 6. The no-floor variant — pre-registration, committed alone before its gate and any run (session A2, 2026-12-24)

**Why.** Addendum 2037 adopts D1 as run and asks for the same gate on a variant with no two-month floor
(credit from the first boundary after paper starts). If that variant is no less accurate on every world and
seed, it replaces the floor. This section fixes how "no less accurate" is read before any variant run.

**The variant, NF.** It is D1 in every respect except when it opens: at the first quarterly boundary at
which the strategy has at least two paper returns (`capped_credit.credit` answers None below two, so that
is the earliest any credit exists). The weight, the re-statement and the leaver rule (later days count as
0, re-stated) are unchanged. In the wiring this is `opening_boundary(..., months=0)`.

**Gate:** `scripts/mc_r_cl1651_1_nofloor.py`, committed alone after this section and before any scored run.
It does NOT re-implement the world. It imports the existing gate `scripts/mc_r_cl1651_1_credit.py`, refuses
unless that file's git blob is `78446a39b876e21eb41bc9cbb85d2c7d26dc1e44` (d2630195, the gate section 5 was
read from), and calls its `run_world` twice per draw: once with `CAP_BARS = 42` (D1 as ruled) and once
with `CAP_BARS = 2` (NF). The two calls take two `random.Random` objects with the same seed, advanced in
lockstep. `run_world` draws randomness only inside `strategies()`, so both rules see the same strategies
and returns. The gate checks this rather than assuming it: on every draw the two strategy lists must be
equal, and every D1 pair at age >= 42 must equal NF's pair on the same (boundary, strategy).

**Worlds, seeds and draws:** those of section 4, unchanged: I, D, C; 6 draws of each per seed; seeds 1651
and 2026 fixed, plus the run day as YYYYMMDD.

**Metrics, per world and seed, pooled over the 6 draws.**
- **E_common:** the RMSE against T2 (bp/day), taken over the strategy-boundary pairs NF credits. On a
  pair where NF credits and D1 has not opened yet, D1's credit is read as **0**, because that is what
  the router holds for an unopened strategy. So both rules are scored on the same pairs, and D1 pays
  its own silence.
- **R:** the patch rank correlation of section 4, from each rule's own `run_world` output.
- **B_NF:** NF's mean (credit - T2), bp/day, over all its pairs.
- **Reported, no bar:** E and B on the early pairs alone (age < 42: NF against 0), NF's and D1's
  strategies credited by year 1, and the number of early pairs.

**Criteria, fixed now.**
- **(n1) Accuracy:** NF's E_common <= D1's E_common, in every world on every seed.
- **(n2) Ranking:** NF's R >= D1's R, in every world on every seed.
- **(n3) No chasing:** NF's B_NF <= +0.5 bp/day, in every world on every seed. This is section 4 (a)'s bound.
- **(n0) Same world (validity):** the strategy lists are equal and the pairs at age >= 42 are identical, on
  every draw. If n0 fails, the run is INVALID and decides nothing.
- **NF REPLACES THE FLOOR if n0, n1, n2 and n3 all hold.** Otherwise D1 as ruled stands, and the
  criterion that failed is the finding.
- **No tie allowance.** The two rules are scored on the same strategies and returns, so a difference
  between them is not sampling noise between worlds. "No less accurate" (addendum 2037) is read
  strictly. The 0.5 bp/day bound is section 4's, unchanged.

**RED.** `--plant-raw-early`: on pairs at age < 42, NF's credit is the raw mean (M1, weight 1), not
D1's weight. That is the unshrunk early read that section 5 measured at about twice D1's error.
(n1) must FAIL on at least one seed.

**Break-test (step 14's seven).** Reused holdout: none, the world is synthetic and new per draw. Hindsight
labels: none; the opening rule is fixed before any return. Small N per cell: the early pairs are a
minority of the pairs (reported). Uncounted trials: two rules and one plant, all reported. Cost differences:
none. A settled ruling it re-opens: none. Addendum 2037 asks for this test and rules on its outcome in
advance. An existing module it duplicates: none; the gate reuses section 4's `run_world` by import.

## 7. The no-floor variant — results (session A2, 2026-12-24)

These results are read against pre-registration 8af5ef0a (section 6). The gate is
`scripts/mc_r_cl1651_1_nofloor.py` (d7a85e57, committed alone), over the base gate's blob 78446a39. It ran
on seeds 1651, 2026 and 20261224, 6 draws of each world per seed.

Records:
- `artifacts/R-CL1651-1/nofloor_healthy.json`: PASS (valid), verdict **D1 AS RULED STANDS**.
- `artifacts/R-CL1651-1/nofloor_red_raw_early.json`: RED-AS-EXPECTED.

**(n0) Valid on every draw:** the strategy lists were equal, and every pair at age >= 42 was identical.

Each cell reads D1 / NF. E_common is in bp/day over NF's pairs, where D1's unopened pairs read 0. "Early"
covers NF's pairs at age < 42 only: n, then NF's E against D1's 0.

| seed | world | E_common | R | NF's B | early n | early E | credited y1 |
|---|---|---|---|---|---|---|---|
| 1651 | I | 2.8326 / 2.8300 | 0.6585 / 0.6660 | -0.58 | 684 | 4.69 / 4.66 | 71.2 / 85.7 |
| 1651 | D | 2.5968 / 2.5908 | 0.4149 / 0.4249 | -0.07 | 637 | 4.41 / 4.33 | 71.2 / 84.2 |
| 1651 | C | 2.6663 / 2.6652 | 0.4417 / 0.4507 | -0.23 | 672 | 4.56 / 4.55 | 69.8 / 84.0 |
| 2026 | I | 2.9312 / 2.9289 | 0.5940 / 0.6059 | -0.59 | 595 | 4.96 / 4.93 | 71.8 / 83.8 |
| 2026 | D | 2.5279 / 2.5232 | 0.4171 / 0.4302 | -0.17 | 633 | 4.51 / 4.45 | 68.8 / 81.8 |
| 2026 | C | 2.5930 / 2.5844 | 0.4643 / 0.4703 | -0.25 | 639 | 4.75 / 4.65 | 70.7 / 82.8 |
| 20261224 | I | 2.9473 / 2.9403 | 0.6581 / 0.6675 | -0.56 | 616 | 4.80 / 4.71 | 71.2 / 83.3 |
| 20261224 | D | 2.6588 / 2.6559 | 0.4724 / 0.4799 | -0.02 | 602 | 4.58 / 4.55 | 70.8 / 83.7 |
| 20261224 | C | **2.6545 / 2.6632** | **0.4683 / 0.4645** | -0.18 | 630 | **4.57 / 4.67** | 70.8 / 83.3 |

**Criteria.**
- **(n1) FAILS on seed 20261224, world C.** NF's E_common is 0.0087 bp/day above D1's. In the other 8 cells
  NF is lower, by 0.001 to 0.009 bp/day.
- **(n2) FAILS in the same cell.** NF's R is 0.0038 below D1's. In the other 8 cells NF is higher, by 0.006
  to 0.013.
- **(n3) PASS in every cell.** NF's B runs from -0.59 to -0.02 bp/day.
- **Verdict, by section 6's rule: D1 AS RULED STANDS. The two-month floor is kept.**
- **RED caught on every seed.** With the raw early read, NF's E_common is 6.3 to 9.2 bp/day, against D1's
  2.5 to 2.9, and its early E is 26 to 38 bp/day.

**What the result says, beyond the criteria.**
- The failing cell is world C, the AR(1) world with clustered bars. Addendum 2037's own basis predicted
  this failure: "the early clustering discount is itself noise near 40 days". With fewer than 42 bars,
  `effective_samples` reads a noisy autocorrelation. Where bars really cluster, NF's early weight is then
  sometimes too high. Under independent bars and decay (worlds I and D), NF is never worse.
- **Either way the gain or loss is small.** E moves by at most 0.009 bp/day, against an E of about
  2.6 bp/day. R moves by at most 0.013. Dropping the floor would credit about 13 more strategies per
  world by year 1 (about 84 against 71), and in 8 of 9 cells it would do so slightly more accurately.
  It is still not "no less accurate on every world and seed". Section 6 fixed a strict reading before
  the run, so the floor stays. Re-running with a tie allowance now would change the check to fit the
  result (R3).
- What would change this: a gate that conditions early credit on a clustering diagnostic, or a floor
  shorter than two months. Either is a new pre-registration and a new ask. Neither is recommended here,
  because the stake is under 0.01 bp/day.
- The world is grade E, chosen a priori, as in section 4.
