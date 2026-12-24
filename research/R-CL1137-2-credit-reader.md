# R-CL1137-2 — a reader of the matured paper credits that steers part of creation's search budget (F283 / CL-1137, session A2)

Directed by Hussain, ledger addendum 2038: *"yes to A2 design the reader but also look into machine
learning algorithms for the intake and learning of data"*. The first half is A2's: design a reader of
the matured, confidence-weighted paper credits (R-CL1651-1's D1, wired at 370e13c5), four-stepped and
simulated, and returned to him before anything is live. The addendum frames it as re-opening CL-1137's
"no reader yet" as a design question, not a build. The machine-learning half is routed to A11 by
amos-assistant and is not in this note. A13's two rounds (research/R-CL1134-router-maturation-legs.md
sections 5 to 8) are read first and not redone: no reader form cleared criterion (e) at the outcome
counts a group can hold.

## 1. Step 1 — route, what exists, every option broken on our stores (session A2, 2026-12-24)

**Four-step: step 1 of 4**

**Route (R4).** The claim is a GAP: `data/prospecting/router_credits.jsonl` has no reader, by design
(`adaptive_apex/prospecting/credit_reader_tripwire.py`: *"NO reader should be built yet: every form
tried misses the pre-registered criterion (e)"*). The store holds one row, 2026-10-01, with
`"credits": {}`. Step 2 (the docstring) and step 6 (the ledger, addendum 2038) answer it: the absence
is deliberate, and Hussain has now asked for a design.

**What changed since A13's rounds.** The maturation is now two calendar months, not the 2.2-3 year
max(...) window A13 named as the larger of the two binding factors (R-CL1651-1 RULED, addendum 2037;
wired 370e13c5, live at the next adoption).

**What exists (S3).** `tools/capability_inventory.py --check "credit reader"` finds nothing beyond the
tripwire. Read in code:
- `adaptive_apex/prospecting/attention_index.py` is where a patch's share of attention is set:
  *"index = shrunk_yield_per_cost x extractability x (1 - crowding)^1 x depletion +
  exploration_bonus"*, by deterministic SW-UCB, chosen over Thompson sampling because *"the standing
  rule forbids unseeded randomness"*. Its own first line is *"Grade E until the return router measures
  it"*, and its crowding exponent is fixed *"the return router learns the exponent from stage 4"*.
  **So the design's own intended reader of a credit is a CALIBRATION of the index's grade-E priors,
  not a direct budget tilt.** This intent is unbuilt (R4 / addendum 411's "unbuilt intent").
- `adaptive_apex/prospecting/focus_allocator.py` turns the index into focus and shadow patches; the
  fabric's hand_off LOOK rows carry each handed instrument and its patch to creation.
- `adaptive_apex/research/hunt_allocation.py` allocates creation's looks by ARM (asset@interval), not
  by patch, from creation's own pass yield. A patch credit cannot reach it without a patch-to-cell map.
- `return_router.ROUTER_K = 4.0`: credits are already shrunk n/(n+4) per patch.
- `capped_credit.moment_tau2`: the cross-section's method-of-moments prior spread.

**Measured for this step (derived from data).** `research/data/R-CL1137-2/m1.py`, read-only on the live
tree's fabric ledger, `data/tester/t1_state.jsonl` and loop stores, through the wired code
(`boundary_learning.recorded_outcomes` and `route_and_apply`, both pure; never `run`, which writes), at
the next quarterly boundary 2027-01-01; output `m1.out`:
- **8,627 hand-offs over 18 patches; 10 of them carry a paper record (0.12%).** 5 credit at 2027-01-01,
  and 5 open at the boundary after (their two months end 2027-01-02).
- **The 5 credits fall in 3 of 18 patches:** equity/KR/unclassified (n 1, raw -3.3 bp a day, shrunk
  -0.7), equity/US/semis (n 2, raw -5.4, shrunk -1.8), forex/global/majors (n 2, raw +0.4, shrunk +0.1).
  The credits' mean is -1.7 bp a day, sd 2.5, range -5.9 to +0.6.
- R-CL1651-1 step 1 measured the paper means' prior spread on the same stores: tau^2 = -8.5e-06, **no
  more spread than noise.**

**The binding quantity is the hand-off-to-paper rate, not the maturation.** At 10 paper outcomes in
the record's whole life, and none handed to paper since 2026-10-30 (R-CL1651-1 step 1), a reader of any
form would steer 18 patches from 3 to 5 noisy numbers.

**The options, each broken alone on our stores.**
- **RD0 — no reader (what runs).** No paper result moves any decision. Breaks addendum 2038.
- **RD1 — a linear tilt: a share kappa of the fabric's attention moved in proportion to each patch's
  shrunk credit.** On 2027-01-01 it would cut semis and KR and favour forex majors on -1.8, -0.7 and
  +0.1 bp a day. Those are differences no test separates from zero (tau^2 <= 0). Breaks: it chases
  noise, which is exactly what the router's maturation and shrink exist to prevent.
- **RD2 — an empirical-Bayes posterior P(patch mean > 0), as a bounded multiplier 2 x P on the index
  (A13's R2-2 form).** At tau^2 <= 0 the posterior collapses to the prior, so every multiplier is 1 and
  the reader is a no-op until the spread exceeds noise. **It is self-gating, which is its strength and
  today its whole effect.** Breaks only on power: A13's e4 put its usefulness near 13 outcomes per patch.
- **RD3 — Thompson sampling over patches from the credit posterior.** Breaks a settled design choice:
  `attention_index` rejected Thompson for SW-UCB because a sample is not re-derivable from the ledger
  (S8). A seeded draw would be lawful, but re-opens that choice.
- **RD4 — the tripwire's gate: no reader until a patch holds 13 distinct matured strategies.** Honest,
  and at 10 paper outcomes in the record's life it is years away. Breaks addendum 2038 in practice.
- **RD5 — the designed route: the router scores each decision's expected value against its realised
  credit and re-fits the index's grade-E priors** (the crowding exponent, the extractability neutrals,
  the P-R28 seed). It moves budget INDIRECTLY, through the index the fabric already trusts. Breaks on
  counts as well: each prior is fitted from the same 5 to 10 outcomes, and a fit across 18 patches is
  worse than a tilt.

**What every option shares.** None can move budget on evidence until the hand-off-to-paper rate
rises. The design question Hussain asked can be answered, and the answer has to say this.

## 2. Step 2 — graded sources on steering an allocator from sparse, delayed, noisy credits (session A2, 2026-12-24)

**Four-step: step 2 of 4**

The sources were read by a research leg (Claude subagent, 2026-12-24). Each FULL TEXT was read through
ar5iv's HTML rendering, because the fetcher could not decode the arXiv PDFs. Coverage is partial where
stated, and section numbers were not checked against the PDFs. Grades: A peer-reviewed and replicated;
B practitioner-measured, self-published by someone selling something (what is named); C marketing or
anecdote; E worth pre-registering.

| # | Source | Grade | Finding used, with its place | Scope against our case |
|---|---|---|---|---|
| S1 | Joulani, Gyorgy, Szepesvari, "Online Learning under Delayed Feedback", ICML 2013, arXiv 1306.0686 | A | Delayed-UCB1 regret: the undelayed bound plus the sum of Delta_i E[G*_i,n], where G* counts outstanding feedbacks (Theorem 7; Lemma 2 for i.i.d. delays). *"delay increases the regret in a multiplicative way in adversarial problems, and in an additive way in stochastic problems."* | Asymptotic and stationary, with many outcomes. Silent on about 5 rewards a quarter, and on arms that may not differ. Regret is not inference. |
| S2 | Russo, Van Roy, Kazerouni, Osband, Wen, "A Tutorial on Thompson Sampling", arXiv 1707.02038 (Foundations and Trends in ML) | A | Batched updates suit TS, but it learns more slowly because the posterior is updated only after the batch (section 6.4). Misspecified priors raise regret (section 6.1, Fig. 6.2). *"TS is a poor choice for problems where learning does not require active exploration"*, with financial backtesting as the example (section 8.2.1). | Read to 200,000 of 260,987 characters; sections 6.2 and 8.2.3 not read in full. No figure for very low signal-to-noise. |
| S3 | Armstrong, Kolesár, Plagborg-Møller, "Robust Empirical Bayes Confidence Intervals", arXiv 2004.03448, Econometrica 2022 | A | The EB weight is w = mu2 / (mu2 + sigma_i^2) (section 3.1), so mu2 = 0 shrinks every unit fully to the mean. The moment estimate is truncated below at a strictly positive term *"to avoid small-sample coverage issues when μ2 and κ are near their theoretical lower bounds"* (Remark 3.4). *"The potential undercoverage is increasing in the degree of shrinkage"* (section 1); a parametric 95% EB interval can cover only 74% (section 2). | Normal means with known variances, and asymptotics in many units; we have 3 credited patches of 18. Read to 100,000 of 184,967 characters. |
| S4 | Nie, Tian, Taylor, Zou, "Why Adaptively Collected Data Have Negative Bias", arXiv 1708.01977, AISTATS 2018 | A | **Argues against any adaptive reader on inference grounds.** Under its Exploit and IIO conditions, E[sample mean] <= the true mean (Theorem 1), for UCB, greedy and epsilon-greedy (Proposition 1) and Thompson sampling (Appendix H): *"then the sample mean of the collected data is negatively biased as an estimator for the true mean"*. Remedies: data splitting (*"unbiased but suffers larger MSE because it ignores half of the samples"*), randomised decisions with known probabilities, and a conditional MLE. | Sign only; the size under our delays is not given. |

**NOT USED.**
- Brown 2008, "In-season prediction of batting averages" (arXiv 0803.3697): NOT USED, full text not
  available (ar5iv conversion failed, the PDF did not decode, the Project Euclid page came back empty).
- Efron, Large-Scale Inference; Efron & Morris 1975; Chapelle & Li 2011; Kasy & Sautmann 2021: NOT
  USED, not fetched.

**What the sources settle, and what they leave to us.**
1. **An EB reader is a no-op at tau^2 <= 0, by construction (S3 section 3.1).** RD2's P(mean > 0) is
   then the same for every patch, so its multiplier is the same everywhere. That is the self-gating of
   step 1. S3's caution is the converse: near that boundary, a TRUNCATED estimate keeps a small
   positive weight, so a small tilt survives. Its intervals undercover, worst as shrinkage grows.
2. **RD1 is not self-gating.** Its n/(n+4) shrink is a priori and does not depend on the spread, so it
   tilts on noise. This is our derivation; it follows from S3's weight formula.
3. **Delay is not the binding problem (S1): it adds to regret, it does not multiply it.** The count of
   rewards is the problem, and no source read bounds behaviour at about 5 rewards a quarter.
4. **Thompson sampling (RD3) is argued against by its own tutorial** wherever outcomes can be learned
   without active exploration (S2 section 8.2.1), and by the estate's settled S8 choice of SW-UCB.
5. **Any adaptive reader biases the very credits it reads downward, worst for the patches it starved
   (S4).** That is the case for keeping part of the budget assigned with known probabilities. The
   R-CL1652-1 control (35% uniform, logged, 588d2d9c) already does exactly that for creation's
   looks. A reader should leave the control untouched, and the control's own credits are the unbiased
   comparison.
6. **No source supplies the "about 13 outcomes" of RD4.** It stays what A13 recorded: our own
   exploration (grade D), never a pre-registered bar.

## 3. Step 3 — the options refined, and the recommendation (session A2, 2026-12-24)

**Four-step: step 3 of 4**

**Refined with step 2.**
- **RD1 (linear tilt)** is kept only as the RED. It is not self-gating, so it moves attention on noise
  (step 2 point 2).
- **RD3 (Thompson sampling)** is dropped. It re-opens the index's settled S8 choice, and its own
  tutorial argues against it here (S2 section 8.2.1).
- **RD4 (tripwire gate)** is dropped as the reader. It stays as the health signal it is.
- **RD5 (calibrating the index's priors)** is the designed route. It is deferred, not dropped: it fits
  several priors from the same handful of credits, which is worse than one bounded multiplier. It is
  named here so a later session builds it when the counts allow.
- **RD2 (EB posterior multiplier)** is the recommendation, with three changes the sources ask for.

**Recommendation: RX = RD2, bounded, boundary-only, and kept off the control.**
1. **What it reads.** At each quarterly boundary, each patch's re-stated D1 credits (the router's
   group record, CL-1458). Per patch: the mean of its strategies' credits and its sampling variance.
   Across patches: the moment estimate of the prior spread tau^2 (`capped_credit.moment_tau2`),
   **truncated at ZERO, not at S3's positive floor.** That is chosen a priori: S3's floor exists for
   interval coverage, and here it would leave a tilt on noise, the failure RX exists to avoid.
2. **What it computes.** The EB posterior of each patch's mean, and p = P(mean > 0) under it. A patch
   with no credit has p = 0.5, its prior.
3. **What it moves.** A multiplier on the patch's attention index, m = 1 + kappa (2p - 1), with kappa =
   0.5 (chosen a priori: no patch is more than halved or more than raised by half on paper evidence,
   and at kappa = 1 a single bad credit could erase a patch). **At tau^2 = 0, m = 1 everywhere and RX
   does nothing (S3 section 3.1).**
4. **Where it acts.** On the fabric's attention index (`attention_index`), which sets the patches
   creation is handed. It never touches the R-CL1652-1 control: the control's 35% of looks are drawn
   uniformly over creatable cells whatever the index says (588d2d9c). By S4, the control's credits are
   then the unbiased comparison for the reader's own effect, and the R-CL1652-2 read can carry it.
5. **When.** Only at the router's quarterly boundary, held between boundaries (the router's
   anti-chasing rule, R-CL-17).

**What it does on today's stores.** At 2027-01-01: 5 credits in 3 patches, and the paper means'
spread was measured at or below noise (tau^2 = -8.5e-06, R-CL1651-1 step 1), so **RX moves nothing.**
That is correct, not a failure. It is the reader saying the evidence cannot yet steer.

**The finding the ask must carry.** On every form, the binding quantity is the hand-off-to-paper rate:
10 of 8,627 hand-offs (0.12%) have a paper record, and none has been handed to paper since 2026-10-30.
A reader cannot fix that, and building one does not. It goes to Hussain as its own question, through
amos-assistant.

**What Hussain is asked.**
1. Adopt RX as the reader: a bounded multiplier (0.5 to 1.5) on each patch's attention, from the EB
   posterior of its paper credits, at quarterly boundaries only, the control untouched. Today it moves
   nothing, and it starts to move once the credits spread beyond noise.
2. kappa = 0.5 (anchor), or another bound.
3. Note: the hand-off-to-paper rate, not the reader, decides whether paper results ever steer creation.

**Break-test of the recommendation (step 14's seven).**
- **Reused holdout:** none. RX reads paper credits, and nothing it steers is judged on those credits.
- **Hindsight labels:** kappa, the truncation and the boundary are fixed here, before any credit
  routes. The first credits route on 2027-01-01.
- **Small N per cell:** this is the binding limit. RX is built to do nothing under it, and step 4
  measures how much it moves at our counts and at ten times them.
- **Uncounted trials:** six forms in A13's rounds plus RD0 to RD5 here, all listed; RX is the one
  selected and is pre-registered before its gate.
- **Cost differences:** none; the credits are net of registry costs.
- **A settled ruling it re-opens:** none. The index's SW-UCB and determinism are kept (RX is a
  deterministic function of the ledger). The router's shrink (ROUTER_K) and the stock/group split (S3-3)
  are kept. The control's 35% is untouched. CL-1137's "no reader yet" is re-opened by addendum 2038
  itself.
- **An existing module it duplicates:** none. It reuses `moment_tau2` and the router's group record, and
  adds one multiplier at the index.

## 4. Step 4 — pre-registration, committed alone before the gate and any run (session A2, 2026-12-24)

**Four-step: step 4 of 4 (pre-registration)**

**Gate:** `scripts/mc_r_cl1137_2_reader.py`, committed alone after this section and before any scored
run. It imports `capped_credit.moment_tau2` from the wired code. RX, RD1 and RD0 are written inside the
gate, since the cluster is ruling-blocked and holds no build claim (as for R-CL1652-2). On adoption they
move unchanged into the fabric, pinned by a test against the gate's copies.

**World (grade D where measured, E where chosen).**
- 18 patches (D: m1.out), 12 quarterly boundaries (three years; E), 2,000 replicates a cell (E).
- Each boundary, N paper credits arrive. Each falls in a patch with probability equal to that patch's
  attention share at the previous boundary, so the reader's own steering decides where later evidence
  comes from: S4's adaptive collection. The draw is uniform at the first boundary.
- **N = 5 a quarter (D: the 5 credits at 2027-01-01) and 50 (E: ten times, to show the reader where
  counts allow).**
- Each credit ~ Normal(mu_p, sigma^2), with sigma = 2.5e-04 (D: the sd of the 5 credits in m1.out,
  read as pure noise since tau^2 <= 0). Credits accumulate; a patch's estimate uses all of its
  credits to date (the re-statement).
- **W0:** every mu_p = 0. **W+:** 3 patches at mu = +sigma, 15 at 0. **W-:** 3 at -sigma, 15 at 0. (E)

**The readers.** Attention share is proportional to m_p.
- **RX (step 3):** the EB posterior. tau^2 from `moment_tau2` over patches holding at least 2 credits,
  truncated at 0; each patch's sampling variance is the pooled within-patch variance over n_p. Then
  p = P(mean > 0), and m = 1 + 0.5 (2p - 1). A patch with no credit has m = 1.
- **RD1 (the RED):** the router's shrunk credit n/(n+4) x mean, over sigma_pool, clipped to [-1, 1];
  m = 1 + 0.5 x that.
- **RD0:** m = 1.

**Criteria, fixed now.**
- **(a) REQUIRED, every seed, at both N.** Under W0, the total-variation distance of RX's attention from
  uniform at boundary 12, averaged over replicates, is at most HALF of RD1's. So RX tilts on noise at
  most half as much as the reader that is not self-gating.
- **(b) THE RED, every seed.** Under W0 at N = 5, RD1's mean total-variation distance from uniform at
  boundary 12 is above 0.05. If RD1 does not tilt on noise, the gate cannot separate a self-gating
  reader from one that is not, and the run is void.
- **(c) REPORTED.**
  - Under W+, the attention share on the 3 good patches at boundaries 4, 8 and 12 for RX, RD1 and RD0
    (uniform is 0.167).
  - The same under W-, for the 3 bad patches.
  - The mean estimate of the good patches' mu at boundary 12 against the truth (S4's bias).
  - RX's mean total-variation distance under W0.
- **Outcome.** PASS if (a) and (b) hold on every seed. FAIL otherwise: RX is not offered, and the note
  returns to step 3.

**Seeds.** Fixed 1137 and 2038; fresh = the run day as YYYYMMDD. One counted run. A crash-only smoke on
seed 0 with 20 replicates may precede it, and is stated if run.

## 5. Step 4 results (session A2, 2026-12-24)

Read against pre-registration 7c64aac0. The gate is `scripts/mc_r_cl1137_2_reader.py` (f00b4e7d,
committed alone). It was run once, on seeds 1137, 2038 and 20261224, with 2,000 replicates. A
crash-only smoke on seed 0 with 20 replicates came first; it printed only the cell count. The record is
`artifacts/R-CL1137-2/gate.json`, the printed output `research/data/R-CL1137-2/gate_run.txt`, and the
per-cell table `research/data/R-CL1137-2/table.out`.

**Outcome: VOID-RED-NOT-CAUGHT. (a) also fails on every seed at both N.** By the registration, **RX is
not offered.** The note returns to step 3.

**The figures (ranges over the three seeds).** Mean total-variation distance of attention from uniform
at boundary 12 under W0, where no patch differs:

| N credits a quarter | RX | RD1 | RD0 |
|---|---|---|---|
| 5 | 0.034-0.037 | 0.046-0.047 | 0 |
| 50 | 0.018-0.019 | 0.031 | 0 |

- **(b) fails.** RD1 tilts on noise by 0.046, under the registered 0.05. The bar was set a priori and
  was slightly too high for what the RED does. It is NOT moved after the run: the run is void as
  registered.
- **(a) fails.** RX tilts on noise by 0.034 to 0.037, about three quarters of RD1's, not half. **Step
  2's "a no-op at tau^2 <= 0" holds only when the ESTIMATE is at or below zero.** With 3 to 18 patches
  holding a few credits, the moment estimate comes out positive by chance in a large share of W0
  worlds, and then RX tilts. Step 3's claim that RX "moves nothing" on noise is wrong as a statement
  about the reader. It is true only of the one estimate m1 measured.
- **(c) Reported.** The 3 good patches' attention at boundaries 4 / 8 / 12, against 0.167 uniform:
  - At N = 5: RX 0.181 / 0.188 / 0.192 to 0.193, and RD1 to 0.196.
  - At N = 50: RX 0.212 / 0.220 / 0.223, and RD1 0.225.
  - The bad patches fall to 0.137 (N 5) and 0.097 (N 50) under RX.
  - **At N = 5, the tilt the true signal earns in three years (TV about 0.06) is less than twice the
    tilt noise alone produces (0.035).** No reader of these credits separates a real difference from
    chance at today's count.
- **S4's bias.** The special patches' mean estimate stays within about 0.1 bp of the truth in every
  world, so adaptive collection did not visibly bias it at these tilts. This is reported, not a
  criterion.

**What the result says.**
1. **The recommendation does not stand.** Under R3, where a build does not move the verdict, that is
   the finding: at about 5 paper credits a quarter across 18 patches, the EB reader is not separable
   from the a-priori reader it was meant to improve on, and both move attention on noise about half as
   much as on a one-sigma truth.
2. **It agrees with A13's rounds from a different direction.** The binding quantity is credits per
   patch. The two-month maturation raised them, but only to 5 a quarter, because 10 of 8,627
   hand-offs reach paper.
3. **What a re-registered step 3 would need, stated and not done here:** a reader that tilts only when
   the spread is shown beyond noise (for example a test of tau^2 > 0 at a stated level before any
   tilt), registered with a RED bar measured from this run (RD1's 0.046), not chosen a priori. That is
   a new registration and a new counted run.

**What goes to Hussain, through amos-assistant.** No reader is recommended for adoption yet. The
measured reason: at today's 5 credits a quarter, any reader moves attention on noise nearly as much as
on signal. The lever that changes this is the hand-off-to-paper rate (0.12%), not the reader. A
re-registered self-gating reader can be designed and run next if he wants it, in the knowledge that it
will mostly do nothing until paper volume rises.
