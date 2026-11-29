# R-CL975-1: the stage-head A/B, at what grain it orders and how long it must run

F08-HUNT-BY-SHAPE, row CL-975. Session A12, worktree wt-A12, 2026-11-29. Four
steps, one commit each. amos-assistant, 2026-11-29: *"Go: run the four steps
for both choices, (i) grain and (ii) horizon, as one note."* The station-3
research is `research/R-CL975-stage-head-ab.md` (24a4d10e).

**Simulation leg:** scripts/mc_cl975_queue_ab.py

## The question

Run-5 decision 7 is RULED (ledger note 905f4bc5, Hussain *"yes for items 12"*,
taken as recommended): *"LF20: an A/B of stage-head ordering against FIFO, or
retire LF20's conviction questions. Recommend the A/B."* The proposal it was
written from scores it *"on passes per look"*
(`governance/question_register/proposals/r20261111-b88fad4-run5.md` line 30).

The station-3 note found two things the ruling's words do not settle:

- **(i) Grain.** The stage head (`adaptive_apex/research/cell_prediction.py`) is keyed
  `(effect, class, interval)`. In 1,415 of 1,415 fit×arm groups each family
  carries one P(judged), so the head ranks families, not instruments. **At what
  grain does the A/B order the queue?**
- **(ii) Horizon.** The ruled endpoint is rare. **How long does the A/B run, and
  what is read when it ends?**

What is not in question: that an A/B runs (ruled), the stage head's fit (the
`scripts/mc_cell_prediction.py` V-gate), and the claim on the cluster (it waits
on CL-971, Hussain's).


## 1. Step 1 — each option broken alone on the stores

### The options

| | Option |
|---|---|
| **(i) grain** | |
| F | Family order inside each instrument, through the existing seam `spawn_priors.order_effects` (`_EFFECT_ORDER` in `run_cell_pipeline`), with the stage head's P(judged) as the arm prior; the A/B is a seeded switchback over pairs of sweeps (the `tier_budget.switchback_baseline` pattern). |
| I | A new instrument-aware head (keyed by instrument) orders instruments in the present instrument-major walk. |
| CM-S | Cell-major: the arm's cap goes to the highest-P(judged) eligible cells across instruments; the A/B is a switchback over sweeps on the one shared cell pool. |
| CM-B | Cell-major in a treatment half: instruments split by seeded hash, each arm's cap halved; treatment greedy by P(judged), control in the present composed order (the station-3 proposal). |
| **(ii) horizon** | |
| H1 | A fixed horizon on passes per look, as ruled, with the exact conditional rate test; nothing is read before it. |
| H2 | An always-valid sequential test (mSPRT) on passes per look, read every sweep. |
| H3 | Judged per look as the primary endpoint, with passes recorded beside it. |
| H4 | The decision's other limb: retire LF20's conviction questions, no A/B. |

### The measurement

Measured on the live stores, read-only, 2026-11-29, wt-A12 at 24a4d10e, by
`research/measure_cl975_four_steps.py` (derived from data). The window is the
sweeps since 2026-10-30 unless stated.

* **S1, leverage of family order inside an instrument.** Over 1,415 arm-passes,
  a pass registers a mean of 19.5 cells. Its LAST instrument, the only one a
  cap can cut mid-way, holds a mean **56%** (median 50%) of them. That is an
  upper bound on the cells whose running can depend on family order: a cut
  happens only when the last instrument's eligible families exceed what the
  cap has left.
* **S2, greedy cell-major.** In **11 of 15** hunt arms, the instruments seen in
  30 days exceed the arm's half cap. So the top family's cells alone fill a
  greedy half-arm. Examples: crypto@1d, 163 instruments against a half cap of
  28, top family lead_lag at P(judged) 0.352, bottom bollinger_squeeze at
  0.00074; equity@1d, 481 against 362, two families only. The four arms where
  they do not exceed it are crypto@15m (17), equity@15m (28), forex@15m (24)
  and forex@1h (28).
* **S3, an instrument-aware head.** bg_progress holds 39,604 (instrument, effect,
  interval) keys. The median key has **2** looks; 28.8% have 1; only **9.5%** have
  8 or more, which is K, the shrinkage constant at which a key holds half
  weight.
* **S4, the endpoint.** There are **23** FINAL PASS rows on bg_progress, all
  time, over 143,083 charged cells: a rate of **1.61e-4** per look. Charged
  cells run **840 per day** (31 days). A two-proportion test (alpha 0.05
  two-sided, power 0.80, a priori, conventional) needs **146,448** looks per
  arm to read a doubling, which is **349 days** at a half split. A 1.5x lift
  needs 488,180, which is **1,163 days**.
* **S5, the ruled guards a cell-major walk would meet.** Addendum 764's tier
  split binds on one tier only: 115,564 known_unknown cells deferred by their
  share, against 98 known_known. The P-R37 coverage quota spent **0** cells in
  97 sweeps (`quota_spent` empty in every sweep_end row).
* **The D7 §3.2 family prior** (`spawn_priors.family_prior_reading`, the newest
  plan row): **SHADOW, acts false, 0 of 30** later passes accrued since
  registration row 461,465. Its adoption gate waits on the same rare event
  this A/B would score.

**A correction to the station-3 note**, carried here and to be appended there
as a dated note. `R-CL975-stage-head-ab.md` §11 called F *"near-zero
leverage"*. S1 does not support that: the upper bound is about half a pass. The
true share needs the eligible families per instrument, which the stores do not
record. That figure was an assertion, not a measurement (R1).

### Each option broken

| Option | What breaks it, measured |
|---|---|
| F | It puts a second prior on a seam a ruled mechanism owns. `_EFFECT_ORDER` is set only when D7 §3.2's criterion reads ADOPTED, and the stage head would order the same families on a different basis (P(judged), not pass rate). Who wins is a §3.2 question. Its leverage is bounded by S1 at about half of a pass's cells, and is unmeasured below that. It reorders only inside the ~2 instruments a pass reaches per arm, so it cannot spend the cap on a better instrument. Its switchback shares one cell pool, the interference `tier_budget` declares of itself. |
| I | Not the ruled head: a new model keyed by instrument re-opens the ruling's *"stage-head"*. S3: 90.5% of instrument keys hold fewer than K=8 looks, so the shrinkage form the estate uses (one form, `attention_index.SHRINKAGE_K`) puts most of each instrument's weight on its family. In 90% of keys it would order much as F does. |
| CM-S | The interference is measured. A treatment sweep spends crypto@1d's 57 slots on lead_lag and marks those cells done. Its 163 instruments are spent in about 3 treatment sweeps, and are not re-askable for 21 bars (`reask_min_new_bars`, 21 days at 1d). Control sweeps in that window cannot reach lead_lag at all. The control is depleted by the treatment, and the lift reads inflated. |
| CM-B | **Monoculture, measured:** in 11 of 15 arms, greedy selection spends the treatment half on one family until the re-ask floor exhausts it. **Against addendum 764's tier split by name:** selection inside each tier's share keeps the split intact. The known_unknown share is the binding one (115,564 deferrals), so greedy spends the KU slots on the single top KU family, and the KU tier's survival figure, which 764's re-rule reads, becomes a one-family figure in the treatment half. **Against P-R37's quota by name:** the quota spent 0 cells in 97 sweeps, so it gives the starved families no floor today. Where it does fire, its member is the *"first queued member"* (`_QUOTA_MEMBER.get(_qkey, sym) == sym`), so a cell-major order changes which instrument serves it. A half cap also halves each arm's looks, so S4's horizon applies. |
| H1 | S4: 349 days to read a doubling, 1,163 to read 1.5x, on a rate of 23 passes all time. Read at its horizon, a true lift below 2x reads INCONCLUSIVE more often than not (power 0.8 is for exactly 2x). |
| H2 | Its validity needs i.i.d. observations with a fixed effect (Johari, Pekelis & Walsh §3). The head is refitted every sweep (`fit_from_repo` at each pass's start), on cells the treatment chose, so the treatment's effect drifts by construction. At 1.61e-4, the first rejection needs a lift far above 2x. A sequential test does not shorten S4's horizon for a modest lift. |
| H3 | It replaces the ruled scoring words, which is a ruling re-opened. Judged per look reads fast (256 looks per arm for a doubling, station-3 M3), but the head is FITTED to P(judged): ordering by it raises the judged rate by construction, whatever it does to passes (the bypass case). 3,883 judged against 9 joined passes: the surrogate's link to the endpoint rests on n=9. |
| H4 | Hussain chose the A/B over this limb, as recommended. Taking it now reverses his choice without a measurement that he has not already seen. What it saves is real: no build, and no 349 days. |

### Questions left open by the breaks

* (i) When two arms share a capped pool, what removes the interference, and
  what does a budget split cost (CM-S against CM-B)?
* (i) Is greedy ordering by a learned predictor known to starve what it does not
  rank, and what is the known remedy (CM-B's monoculture: a random slice,
  probability-proportional sampling, a per-family floor)?
* (i) Should two priors share one decision seam, or should one be chosen (F
  against D7 §3.2)?
* (ii) When the primary outcome is rare, what makes a surrogate valid, and who
  argues it is not (H3)?
* (ii) What do sequential tests require, and does peeking at a fixed-horizon
  test bias it (H1 against H2)?
* (ii) What exact test fits two rare rates (H1)?


## 2. Step 2 — graded sources, full text, at each break

Read by a research leg on 2026-11-29. Grades are on addendum 411's scale. **Limits
that apply to every row:**
- No PDF decoded in this run. Every arXiv source was read as ar5iv HTML, first
  100,000 characters only, so each paper's later sections are unread.
- Each quote passed through the fetch tool's extractor, and several are clause
  fragments.
- Venues and affiliations marked "from memory" were not verified here.

Sources whose full text did not load are listed, and **no quote is drawn from
them**: VanderWeele 2013 (Biometrics; reCAPTCHA and 403), Prentice 1989 (a
scanned PDF), Gu, Ng, Tang & Schucany 2008 (404), and Krishnamoorthy & Thomson
2004 (did not decode). Fleming & DeMets 1996, cited at station 3, is
second-hand only and is not used here.

### At the breaks of CM-S and F: a switchback on a shared pool

| Grade | Source | Quote (section) | Scope, and what it says here |
|---|---|---|---|
| A | Bojinov, Simchi-Levi & Zhao, "Design and Analysis of Switchback Experiments", Management Science 2023, ar5iv 2009.00148 (first 100k of 222k characters) | §2.1: m-carryover *"requires practitioners to use their domain knowledge to choose an appropriate m"*. After Theorem 2: *"practitioners should set each period to be almost as long as the order of the carryover effect"*. §5.1.2: *"it is better to select p to be slightly larger than the true m as opposed to significantly smaller"* | Its model assumes carryover dies within m periods. Here, a treatment sweep marks cells done for 21 bars (21 days at 1d), so carryover lasts the re-ask floor and the switch period would have to be weeks. **Arguing the other way, same paper (§4.3):** under misspecification *"the exact inference procedure as in Section 4.1 remains valid"*, only the asymptotic one is off-centre. |
| A | Johari, Li, Liskovich & Weintraub, "Experimental Design in Two-Sided Platforms", arXiv 2002.05670 (first 100k of 222k characters; Management Science, from memory) | §1: *"In a TSR design, both customers and listings are randomized to treatment and control."* TSR gains come *"albeit at the cost of moderate increases in variance"* | Randomizing both sides blocks the competition, at a variance cost. The extractor reports no budget split in the part read. |
| B | Liu, Mao & Kang, "Trustworthy Online Marketplace Experimentation with Budget-split Design", arXiv 2012.08724 (full page; an industry team testing its own platform, from memory LinkedIn) | §3: *"If these interactions are blocked, the cannibalization bias will not exist."* §4: *"Effectively every treatment now owns a standalone marketplace."* §6: *"Future work is need to accurately compute the variance estimators under the budget-split design."* | The remedy for shared-pool interference is the split (CM-B). Its cost is half-sized arms and an unquantified variance. **Arguing the other way on cost (§5.1):** better power than switchback designs in their tests. |

### At the break of CM-B: greedy ordering starves what it does not rank

| Grade | Source | Quote (section) | Scope, and what it says here |
|---|---|---|---|
| A | Russo, Van Roy, Kazerouni, Osband & Wen, "A Tutorial on Thompson Sampling", arXiv 1707.02038 (first 100k of 261k characters; FnT ML, from memory) | §2: *"A shortcoming of the greedy approach, which can severely curtail performance, is that it does not actively explore."* §3: *"the algorithm can get stuck, repeatedly applying a poor action."* On probability matching (§3): *"the probability that the random estimate drawn for the action exceeds those drawn for other actions"* | Bernoulli bandits with independent arms. The remedy it names is to select in proportion to the probability of being best, not greedily. |
| A | Bastani, Bayati & Khosravi, "Mostly Exploration-Free Algorithms for Contextual Bandits", arXiv 1704.09011 (first 100k of 226k characters; Management Science, from memory). **Argues the other way.** | §1: greedy is asymptotically optimal under covariate diversity, *"the covariance matrix of the observed contexts conditioned on any half space is positive definite"*. Their own limit (§1): greedy *"may achieve linear regret some fraction of the time"* | Linear rewards, continuous contexts. Ours are discrete family keys, and the condition was not checked against them. Greedy-First adds exploration *"only when it is confident"* greedy is failing. |
| A | Perdomo, Zrnic, Mendler-Dünner & Hardt, "Performative Prediction", ICML 2020, ar5iv 2002.06673 (first 100k of 141k characters) | Theorem 3.5: with a β-jointly smooth, γ-strongly convex loss and ε < γ/β, *"the iterates θ_t of RRM converge to a unique performatively stable point"*. Proposition 3.6(c): *"RRM does not contract if ε⩾γ/β=1"* | A head retrained each sweep on the cells it chose converges only under conditions nobody has checked here. A stable point need not be optimal. **Arguing the other way, same theorem:** where the conditions hold, it converges at a linear rate. |

### At the break of H3: a surrogate for a rare endpoint

| Grade | Source | Quote (section) | Scope, and what it says here |
|---|---|---|---|
| A | Athey, Chetty, Imbens & Kang, "The Surrogate Index", arXiv 1603.09326 (first 100k of 201k characters). **Argues FOR surrogates.** | Abstract: *"Under the Prentice surrogacy assumption, which requires that the primary outcome is independent of the treatment conditional on the surrogates, we show that the average treatment effect on the surrogate index equals the treatment effect on the long-term outcome."* | **Its own case against, same paper:** Remark 1, *"this assumption has no testable implications"*; §5, *"in practice Surrogacy may not be satisfied"*; §5.2, bounds under violation are *"in general... uninformative"*. The head is fitted to P(judged), so ordering by it acts on the judged rate directly. That is exactly the route by which surrogacy fails. |

### At the breaks of H1 and H2: peeking, and sequential validity

| Grade | Source | Quote (section) | Scope, and what it says here |
|---|---|---|---|
| B | Johari, Pekelis & Walsh, "Always Valid Inference", arXiv 1512.04922 (first 100k of 155k characters; authors tied to a commercial A/B platform, from memory Optimizely) | §1: *"Type I error can easily increase fivefold."* §3: *"independent observations from an exponential family"*. §6.1: *"Extensions to other allocation policies, such as data-dependent bandit schemes, will be the subject of future work."* | Peeking at H1 is the fivefold hazard. H2 covers data-dependent STOPPING, not data-dependent ALLOCATION, and a sweep-refitted head is the latter. |
| B | Deng, Lu & Chen, "Continuous Monitoring of A/B Tests without Pain", arXiv 1602.05549 (full page; a platform team describing its own practice, from memory Microsoft). **Argues the other way.** | *"we formally prove the validity of Bayesian testing with continuous monitoring when proper stopping rules are used"*. Own caveats: *"Bayesian test makes extra assumption that prior odds are also known"*; *"continuous monitoring is not always recommended."* | Monitoring can be valid under a known prior. We have no prior for an ordering lift that is not itself a guess. |

### At the break of H1: an exact test for two rare rates

| Grade | Source | Quote (section) | Scope, and what it says here |
|---|---|---|---|
| B | Pandey, Dang, Shafriri, Chintalapati & Kim, "Breaking hypothesis testing for failure rates", arXiv 2001.04045 (first 100k of 144k characters; an unrefereed industry preprint, nothing sold) | §2.1.2: *"We have thus reduced the two sample rate test to a one sample Binomial test on the probability of success, p."* §2.1: *"This test is mathematically proven to produce the best false negative rate (power) given any false positive rate"* | One-sided. Conditioning on the total passes and testing their split between the arms is the exact test H1 needs. |
| B | statsmodels, `test_poisson_2indep` documentation (a library documenting itself, nothing sold) | *"exact conditional test based on binomial distribution"* (`exact-cond`); *"midpoint-pvalue of exact conditional test"* (`cond-midp`) | An implementation exists, citing Gu et al. 2008 (unread). The library recommends no method. |
| C | ptools R documentation, `e_test` (second-hand). **Argues the other way.** | Cites Krishnamoorthy & Thomson 2004's title, *"A more powerful test for comparing two Poisson means"* | The conditional test may not be the most powerful. Never leaned on: the paper was not read. |

### What the sources give each option

* **F.** Nothing in the sources bears on two priors sharing one seam. That stays
  a question about the estate's own rulings (D7 §3.2), not the literature. Its
  switchback inherits Bojinov et al.'s carryover rule: a period as long as the
  21-bar re-ask floor.
* **I.** No source rescues an instrument key with a median of 2 looks.
* **CM-S.** Bojinov et al.'s model assumes carryover dissipates. Depletion by
  the done-set lasts the re-ask floor, so the switch period would be weeks and
  the number of independent periods few. Johari et al. and Liu et al. name
  blocking the interaction as the remedy. Weakened.
* **CM-B.** Liu et al.'s split is the named remedy, at an unquantified variance
  cost. Russo et al. name greedy starvation and probability matching as its
  remedy. Bastani et al. argue greedy can be fine, under a condition our
  discrete keys were not checked against. Perdomo et al. make the head's
  refit-on-own-choices a convergence question. **The refinement left open:
  probability-proportional selection, or a fixed random slice, in place of
  pure greedy.**
* **H1.** Peeking is the hazard (Johari, Pekelis & Walsh). An exact
  conditional test exists (Pandey et al.; statsmodels). The horizon stays S4's.
* **H2.** Outside its own validity conditions: the head's allocation is
  data-dependent.
* **H3.** The surrogate's condition *"has no testable implications"* (Athey et
  al.), and the head is fitted to the surrogate. It can stand beside the
  endpoint, never in its place.
* **H4.** A ruling act, not a literature question.


## 3. Step 3 — refine, and the recommendation

Measured by `research/measure_cl975_step3.py` (read only, the live stores,
2026-11-29; derived from data except where a figure is marked a priori).

### Dropped, with the step that dropped them

* **I** (step 1, S3, and step 2): 90.5% of instrument keys hold fewer than K=8
  looks, so the head would order much as F does. And it is not the ruled
  *"stage-head"*.
* **CM-S** (steps 1 and 2): the done-set carries the treatment into control
  sweeps for the 21-bar re-ask floor. Bojinov et al.'s period rule would make
  each switch weeks long, leaving few independent periods. The split blocks
  the interaction instead (Liu et al.).
* **H2** (step 2): data-dependent allocation is outside the mSPRT's stated
  validity (Johari, Pekelis & Walsh §6.1).
* **H3** (steps 1 and 2): it replaces the ruled endpoint, and the head is
  fitted to the surrogate it would be scored on (Athey et al., Remark 1).

### Kept, refined, and broken again on the stores

**F, family order inside the instrument.** Kept for comparison only. The S1
bound of about half a pass stands. Its blocker is not leverage but ownership:
`_EFFECT_ORDER` belongs to D7 §3.2's pass-rate prior, behind a gate reading
SHADOW at 0 of 30 passes. A stage-head order on that seam would act before the
ruled prior can, on a different basis. That re-opens addendum 796's adoption
rule.

**CM-B, refined into three treatment rules on one half-arm** (instruments split
50/50 by seeded hash, each arm's cap halved, the control half in the present
composed order):

| Arm | Families / instruments / half cap | GREEDY: top family's share, families with a slot | PP (probability-proportional to P(judged)): top share, families expected with a slot | SLICE (greedy on 80%, present order on 20%, f=0.2 a priori): top share |
|---|---|---|---|---|
| crypto@15m | 13 / 17 / 28 | 0.61, 2 | 0.54, 5.1 | 0.62 |
| crypto@1d | 14 / 163 / 28 | 1.00, 1 | 0.32, 7.8 | 0.80 |
| crypto@1h | 13 / 29 / 28 | 1.00, 1 | 0.45, 4.9 | 0.80 |
| crypto@4h | 13 / 64 / 28 | 1.00, 1 | 0.49, 6.5 | 0.80 |
| crypto@8h | 13 / 82 / 28 | 1.00, 1 | 0.23, 8.2 | 0.80 |
| equity@15m | 6 / 28 / 28 | 1.00, 1 | 0.70, 4.4 | 0.82 |
| equity@1d | 2 / 481 / 362 | 1.00, 1 | 0.57, 2.0 | 0.90 |
| equity@1h | 9 / 53 / 28 | 1.00, 1 | 0.33, 7.2 | 0.81 |
| equity@4h | 14 / 118 / 28 | 1.00, 1 | 0.18, 9.1 | 0.80 |
| equity@8h | 5 / 153 / 28 | 1.00, 1 | 0.53, 2.7 | 0.83 |
| forex@15m | 10 / 24 / 28 | 0.86, 2 | 0.42, 4.8 | 0.81 |
| forex@1d | 1 / 137 / 60 | 1.00, 1 | 1.00, 1.0 | 1.00 |
| forex@1h | 10 / 28 / 28 | 1.00, 1 | 0.36, 4.9 | 0.81 |
| forex@4h | 9 / 60 / 28 | 1.00, 1 | 0.22, 7.5 | 0.81 |
| forex@8h | 4 / 85 / 28 | 1.00, 1 | 0.47, 3.3 | 0.84 |

PP's shares are a first-order expectation (p×n over the arm's sum, capped at
n). "Families with a slot" uses the with-replacement approximation; both are
stated as such.

* **CM-B GREEDY:** one family per pass in 13 of 15 arms (Russo et al.'s *"stuck"*).
  Dropped.
* **CM-B SLICE:** the top family still holds about 80% of the half-arm. The
  slice's 20% is a figure from no source and no data (a priori), and choosing
  it would be a new number in a decision path. Dropped in favour of PP, which
  needs no such figure.
* **CM-B PP, the survivor. Broken again:**
  * **Against addendum 764's tier split, by name.** Selection runs inside each
    tier's share (`ha.tier_admit` unchanged), so the split itself is untouched.
    In the treatment half, the KU tier's survival figure (the binding share,
    115,564 deferrals) becomes a P(judged)-weighted mix of 2 to 9 families.
    Under greedy it would have been one family. 764's re-rule and its
    switchback read survival per tier over BOTH halves. The two halves are
    fixed for the A/B's life, so the switchback's applied-versus-baseline
    difference is still a like-for-like comparison. But the base rate it reads
    is a mix of two orderings, and its record must say so.
  * **Against P-R37's coverage quota, by name.** The quota spent 0 cells in 97
    sweeps. When it fires, its member is the *"first queued member"*. The build
    keeps that member chosen in the present composed order in both halves, so
    P-R37's behaviour does not move. With the quota inert, it is no floor for
    families PP rarely draws. PP's own floor is that no family's probability is
    ever zero: the head's pool is Dirichlet(1), so `cell_prediction` never
    gives a class zero.
  * **Dilution, measured.** forex@1d has 1 family and equity@1d has 2 (PP and
    the present order nearly coincide there). Together they ran 9,695 of
    25,493 looks (38%) since 2026-10-30. The A/B can lift only the other 62%,
    so a lift L in those arms reads as about 1 + 0.62(L − 1) overall.
  * **The head's refit on its own choices (Perdomo et al.).** The head is
    fitted every sweep on both halves. The control half supplies outcomes the
    treatment did not choose, and PP keeps every family drawn. Neither proves
    Theorem 3.5's conditions; both keep the training set from collapsing onto
    one family.

**H1, refined: the fixed horizon is set in LOOKS, not days.** 146,552 charged
looks per arm, the doubling horizon at step 1's rate. Read once, by the exact
conditional test (the treatment's share of all passes against 1/2, binomial;
Pandey et al.; statsmodels `exact-cond`). Judged per look and the strict proxy
are recorded beside it, read for nothing. At 840 charged cells a day split in
two, that is about 349 days.

| True lift in passes per look (overall) | 1.0 | 1.25 | 1.5 | 2.0 | 3.0 |
|---|---|---|---|---|---|
| Probability the test rejects at the horizon (alpha 0.05 two-sided, a priori, conventional) | 0.036 | 0.102 | 0.293 | 0.777 | 0.998 |

The expected passes per arm at the horizon is 23.6 in the control.

**H4.** Not refined. It stays the decision's other limb.

### What "INCONCLUSIVE up front" commits Hussain to at day 349, in plain terms

- **Most likely outcome: "we cannot tell".** Unless ordering at least doubles
  the passes, the A/B will most likely end in about a year with *"we cannot
  tell"*. If the true gain is 50%, the test misses it about 7 times in 10. If
  the gain is 25%, it misses it about 9 times in 10. Because 38% of looks sit
  in arms with nothing to reorder, a 2x gain where ordering can act shows as
  only about 1.6x overall, which the test catches about 4 times in 10 (between
  the 1.5x and 2x columns).
- **What INCONCLUSIVE is not.** It is not evidence that ordering does nothing.
  It only bounds the gain from above.
- **What he commits to now.** He agrees now that such a reading **keeps the
  present order**. Nothing is adopted on a "promising" trend, and nobody looks
  at the passes before the horizon.
- **What he decides again then.** At the horizon, the decision's other limb
  (retire LF20's conviction questions) comes back to him with that bound as
  its evidence.
- **What it costs meanwhile.** Half of every capped arm's looks for about a
  year run in PP order, on half the instruments.

### The recommendation

**(i) CM-B with probability-proportional selection:**
- instruments split 50/50 by a seeded hash;
- each arm's cap halved;
- the treatment half draws its cells in proportion to the stage head's
  P(judged), without replacement and seeded, inside each tier's share;
- the control half keeps the present composed order;
- P-R37's quota member is chosen in the present order in both halves.

Not F: it would put a second prior on D7 §3.2's seam ahead of its ruled gate.
Not greedy: monoculture. Not the slice: a new a-priori figure.

**(ii) H1:**
- the horizon is fixed at 146,552 charged looks per arm, read once by the
  exact conditional test, with the surrogate and proxy recorded beside it;
- a WORKS reading (the treatment's share of passes significantly above 1/2)
  goes to Hussain for adoption, because adopting changes what is tried;
- a HARMS reading reverts the treatment half;
- an INCONCLUSIVE reading keeps the present order and returns the other limb
  to him with the bound.

This is recommended over H4 because he chose the A/B with that limb in view,
and a measured bound is more than LF20 has today.

**The provisional default, if the build goes ahead before his answer (S10):**
the same, PROVISIONAL, with no adoption act at any reading.

### The criteria's form, fixed now, before any prediction

Step 4 pre-registers each of the following, with its R1 basis, before any code:
- the split's seed;
- the horizon in looks;
- alpha;
- the test (exact conditional, two-sided);
- the three readings and what each does;
- what is recorded beside the endpoint (judged per look, the strict proxy,
  families drawn per pass, the KU tier's survival per half);
- the plants the MC gate must show: a no-skill head reads INCONCLUSIVE at no
  more than alpha; a shared-pool control shows the depletion the split
  removes; greedy shows the monoculture PP avoids; a true 2x lift is caught at
  about 0.78.


## 4. Step 4 — pre-registration

Committed BEFORE the gate script `scripts/mc_cl975_queue_ab.py` exists. Every
number the gate uses is here, each with its basis (R1) and, for each criterion,
what a miss means (materiality).

**What the gate tests:** whether the recommended design, (i) CM-B with
probability-proportional selection and (ii) H1 read once by the exact
conditional test, behaves as step 3 claims, on a simulated arm that copies the
measured shape. It does **not** test whether the stage head has skill on the
live loop. The live A/B measures that.

### The simulated arm (one arm per world)

| Figure | Value | Basis |
|---|---|---|
| Instruments | 100 | a priori, inside the measured range of 17 to 481 instruments per arm (step 1 S2), near its median for the intraday arms |
| Families | 13 | derived from data: the modal family count at the newest fit (step 1 S2) |
| Half cap per pass | 28 | derived from data: step 1 S2's half cap for the 57-cell arms |
| Re-ask floor | 21 passes | `reask_min_new_bars` (21) at one pass per bar, an a priori mapping |
| Passes per world | 5,234 | the H1 horizon, 146,552 looks per arm (step 3), divided by 28 |
| Pool pass rate | 1.61e-4 per look | derived from data: step 1 S4 |
| True family rates | r_f = rate × w_f / mean(w), w_f ~ lognormal(0, 1) | a priori. The measured judged rate spans 0.9% to 21% across quintiles (station-3 M1), about 23x; a sd of 1 spreads 13 draws over a similar range |
| Skilled head | p_f = w_f × exp(N(0, 0.5)) | a priori noise; the head ranks rates imperfectly |
| No-skill head | p_f = exp(N(0, 1)), independent of w | the null |
| Present (control) order | a fixed random permutation of the arm's cells, walked FIFO past done cells | a priori stand-in for the composed order |
| Worlds per condition | 400 | a priori; the Monte-Carlo standard error on a 0.05 rate is 0.011 |
| Seeds | fixed 9751 and 97512; fresh 202611299, run once after the fixed seeds pass | a priori |

**Passes** are drawn per family per pass as Binomial(cells run, r_f). The
depletion and monoculture criteria read **expected** passes (the sum of r over
cells run), so sampling noise does not decide them.

### The criteria (every fixed seed must meet every one)

| # | Criterion | Threshold | What a miss means |
|---|---|---|---|
| C1 | No-skill head, split design: the exact conditional test's two-sided rejection rate at alpha 0.05 over 400 worlds | at most 0.072 (0.05 + 2 standard errors) | the readout's type I error is inflated beyond Monte-Carlo error: H1 cannot be trusted |
| C2 (plant RED) | Skilled head, shared pool (switchback over pairs of passes, one done-set): the control passes' expected rate per look, divided by a control-only world's on the same seed | at most 0.95 | the plant fails to show depletion: the gate cannot see the interference, so it is unsound |
| C2 (GREEN) | Skilled head, split design: the control half's expected rate per look, divided by a control-only half-world's on the same seed | between 0.98 and 1.02 | the split does not block the interaction, and CM-B's reason for being falls |
| C3 (plant RED) | Skilled head, greedy treatment: mean families with at least one cell per pass | at most 2.0 | the plant fails to show monoculture: the gate is unsound |
| C3 (GREEN) | Skilled head, PP treatment: mean families with at least one cell per pass | at least 3.0 | PP does not avoid monoculture, and the step-3 reason for choosing it falls |
| C4 | Poisson worlds, true lift 2.0, 146,552 looks per arm, rate 1.61e-4: rejection rate | 0.777 ± 0.05 (step 3's analytic figure) | the gate's test code disagrees with its own analytic power: the gate is unsound |
| C5 | Skilled head, split design: PP's expected rate per look above the control half's, in this share of worlds | at least 0.95 | even with a skilled head, PP does not reliably raise the expected pass rate: the mechanism does not do what it is for |

**If any criterion misses on a fixed seed, the recommendation is withdrawn**
and the results section says which and why. Nothing here is changed after the
gate runs (R3). Where a criterion seems wrong, that goes in a new note.

**Limits declared now:** the tier split is not modelled (one tier per arm);
the head is not refitted inside a world (Perdomo et al.'s feedback is not
simulated); the 38% dilution is not modelled (one arm with 13 families);
instruments are exchangeable within a family.

*Dated amendment, 2026-11-29, committed BEFORE the gate script exists (no run
has been made; found by reading C1 against the world it is run in):* **C1 as
written above tests the wrong null.**

With a no-skill head but unequal true family rates (w_f lognormal), PP still
changes which families run. So the treatment half's true pass rate differs
from the control's in each world, by chance, not by skill. A rejection there is
a correct reading of a real difference in that world, not a type I error, and
C1 would count it as one.

**C1 is amended to run on the exact null:**
- every family has the same true rate (w_f = 1, so every r_f = 1.61e-4);
- the head is the no-skill p_f = exp(N(0, 1));
- in that world no ordering can change the expected pass rate, so every
  rejection IS a type I error.

The threshold (at most 0.072) and what a miss means are unchanged. The
no-skill, unequal-rates world is still run and **reported**, read for nothing,
so the reshuffling effect is visible. No other criterion changes.


## 5. Step 4 — results, against the pre-registration 7c0b87c9 (C1 amended 2e376577)

Gate `scripts/mc_cl975_queue_ab.py`, committed at 6d229cbb before any registered
run. Records: `research/cl975_1/gate_seed9751.json`, `gate_seed97512.json`, and
`gate_seed202611299.json` (the fresh seed, run once after both fixed seeds
passed). There are 400 worlds per condition and 5,234 passes per world
(146,552 looks per arm).

| Criterion | Threshold | 9751 | 97512 | fresh 202611299 |
|---|---|---|---|---|
| C1 type I, exact null, split | at most 0.072 | 0.025 | 0.0275 | 0.0375 |
| C2 RED plant: shared-pool control / control-only | at most 0.95 | 0.794 | 0.795 | 0.786 |
| C2 GREEN: split control half / control-only half | 0.98 to 1.02 | 1.000 | 1.000 | 1.000 |
| C3 RED plant: greedy families per pass | at most 2.0 | 1.52 | 1.52 | 1.52 |
| C3 GREEN: PP families per pass | at least 3.0 | 11.24 | 11.23 | 11.22 |
| C4 power at lift 2.0 | 0.777 ± 0.05 | 0.733 | 0.760 | 0.790 |
| C5 PP above control, skilled | at least 0.95 of worlds | 1.00 | 1.00 | 1.00 |
| **all pass** | | **yes** | **yes** | **yes** |

Reported, read for nothing:

| Reading | 9751 | 97512 | fresh |
|---|---|---|---|
| no-skill head, unequal rates: rejection | 0.025 | 0.0225 | 0.025 |
| skilled head: rejection at the horizon | 0.035 | 0.0375 | 0.035 |
| skilled head: mean expected lift, PP over control | 1.061 | 1.061 | 1.062 |

**What the results say:**
- **The design holds.** The exact readout keeps its type I error below alpha
  on the true null (the equal-tail exact test is conservative, as step 3's
  0.036 said). The split blocks the shared pool's depletion exactly: in the
  shared design, control passes run at 0.79 of a control-only world's rate,
  and in the split at 1.00. Greedy collapses to about 1.5 families per pass,
  where PP draws about 11. The test code matches its own analytic power.
- **C2 GREEN is equal by construction.** The two halves are separate pools, so
  1.000 checks the implementation, not a finding.
- **A finding the criteria did not ask about.** Even with a skilled head, PP
  lifted the expected pass rate by only **6%**. The skilled A/B therefore
  rejected about as often as the null (0.035). Cause: in the simulated arm,
  the re-ask floor locks most of the pool. A half of 650 cells with 28 drawn a
  pass for 21 passes leaves about 62 eligible, so there is little left to
  order.

  The live arms are not like that: 95% of eligible cells are deferred, so the
  eligible pool is about 20 times the cap (step 1). The lift ordering can buy
  rises with eligible cells per slot, and this gate did not vary that ratio.
  **So the gate validates the design's readout and guards, not the size of
  the effect. The live A/B is the only measure of that.**
- The limits declared in the pre-registration stand: no tiers, no refit inside
  a world, no dilution.

**Agreement:** the three legs agree on (i). The measurement (step 1: shared-pool
depletion, greedy monoculture), the sources (Liu et al.'s split; Russo et al.
on greedy) and the gate (C2, C3) all point to CM-B with probability-proportional
selection.

They also agree on (ii)'s shape: a fixed horizon read once by the exact test
(Johari, Pekelis & Walsh on peeking; C1 and C4 hold).

**They DISAGREE on what (ii) will find.** The gate's skilled worlds show a lift
too small to read. The live arms have far more eligible cells per slot than the
gate modelled, so the live lift is unmeasured, not small. Step 3's plain-terms
paragraph stands: INCONCLUSIVE is the most likely reading at the horizon unless
the true lift reaches about 2x where ordering can act.

**The recommendation stands as written in step 3:**
- **(i)** CM-B with probability-proportional selection, the tier split and
  P-R37's member untouched.
- **(ii)** H1: 146,552 looks per arm, read once by the exact conditional test.
  INCONCLUSIVE keeps the present order and returns decision 7's other limb to
  Hussain with the bound.

No criterion missed, so nothing is withdrawn.
