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
