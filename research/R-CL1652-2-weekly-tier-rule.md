# R-CL1652-2 — the weekly tier-change rule for the live no-learning control, and what "expectation" means as a number (F283 / CL-1691, session A2)

The row is CL-1691 (logged 2026-12-24, vault ed8b28f4), the residual of CL-1652. The control it reads
was built at 588d2d9c (ledger addendum 2045): 35% of creation's looks are drawn uniformly at random
and the learner allocates the other 65%. Hussain ruled the split (ledger addendum 2039): *"the learning
group should get 65% and non learning should get 35% and we monitor the prformance on weekly basis and
change tiers based on analysis"*. The heading of that addendum adds *"starting high and working down"*.
The rule for changing tiers, and the number "expectation" stands for, are his. This note is the
four-step research behind the ask. It decides nothing.

## 1. Step 1 — route, what exists, every option broken on our stores (session A2, 2026-12-24)

**Four-step: step 1 of 4**

**Route (R4).** The claim is a GAP, not a defect: `adaptive_apex/health/learning_control.py`
`weekly_report` returns `"verdict": None` with the note *"no verdict: the weekly tier-change rule and
the expectation it tests are not yet ruled"*, and `adaptive_apex/research/hunt_allocation.py`
`CONTROL_SHARE = 0.35` is a constant nothing changes. Step 2 (the docstring) answers it: both are
by design, waiting on this ruling.

**What exists (S3).** `tools/capability_inventory.py --check` on sequential, alpha spending, e-value,
confidence sequence and mSPRT, 2026-12-24. Nothing matches alpha spending or mSPRT. The estate does
hold anytime-valid machinery, but none of it tests two arms' event rates:
- `adaptive_apex/testing/eb_width.py`: the predictable plug-in empirical-Bernstein confidence sequence
  (Waudby-Smith & Ramdas 2024), for a bounded MEAN (per-fill shortfall), one sample.
- `scripts/mc_anytime_valid_gate.py` (addendum 293): it measured on the estate's own gate that a
  fixed-n interval read every cycle loses its nominal coverage. That is the precedent for O1's break
  below.
- The other matches (`s42_instruments`, `change_detector`, `promotion_judge` and the mc_ scripts) use
  "sequential" in other senses; none compares two arms.

What exists and is reused here:
- `learning_control.conditional_p` and `verdict`: the exact conditional binomial per read, and a
  Bonferroni spend of 0.05 over a fixed `HORIZON_READS = 8`.
- `tier_budget`'s seeded switchback (R-F07-2, addendum 764's design), the precedent for a pre-set
  read schedule.

**Measured for this step (derived from data).** Three scripts, read-only on the live tree's
`data/loop_state/bg_progress.jsonl` (2026-12-24, 119.8 MB), by `weekly_report`'s own look rule (a
charged, non-relook family cell; a find is "FINAL PASS"):
- `research/data/R-CL1652-2/m1.py` → `m1.out`. Over the 9 full ISO weeks W43 to W51: **5,560 looks a
  week, 0.222 finds a week (2 finds in 9 weeks, both on 2026-12-20: SNPS.US rsi2_trend, UNP.US
  stoch_rsi), 0.040 finds per 1,000 looks; 8 of 9 weeks had no find.**
- The other 23 finds on record carry no `t` stamp. Their cell keys date them 2026-08-28 to 2026-10-02.
  **So R-CL1652-1's figure (25 finds in 34,157 focus looks, 7.3e-04 a look; about 3.5 learned finds a
  21-day phase in its gate) describes a burst that ended in early October. Today's rate is about a
  fifth of what that gate assumed.** By R4 clause (a), two owners disagree, and the disagreement is the
  finding: R-CL1652-1's power table (section 5) is optimistic for today by about that factor. It is
  corrected here, not there, by a dated note when this note's results land.
- `m2.py` → `m2.out`. Outcome classes of the same looks. A look stops at the first stage it fails:
  the toll gate (cost), an infeasible window, screen absent, the pilot, holdout discipline, then the
  judge. **Looks reaching the judge (any `judged:` outcome): 43 to 620 a week over W43 to W51, about
  50 a week in W48 to W51.** Holdout-discipline reads: 130 to 728 a week. Both are 200 to 2,000 times
  as frequent as finds.
- `m3.py` → `m3.out`, analytic. The number of finds a one-sided sequential test needs at 0.025 a side
  (Wald's approximation, log(1/alpha) over the KL a find carries), and the weeks that takes at
  0.222 finds a week:

| learned share s | rho 1.5 | rho 2 | rho 3 | rho 5 |
|---|---|---|---|---|
| 0.65 (today's 35% control) | 218 finds, 18.9 years | 81, 7.0 years | 37, 3.2 years | 21, 1.9 years |
| 0.80 | 333, 28.9 years | 130, 11.3 years | 63, 5.5 years | 38, 3.3 years |
| 0.95 | 1,205, 104 years | 489, 42 years | 247, 21 years | 153, 13 years |

  rho is the learned arm's find rate over the control's. **On finds alone, no rule of any kind can
  move a tier on evidence inside two years at today's rate, at any rho below 5.** A smaller control
  only makes it slower. This bounds every option below; it is a property of the counts, not of a
  test.

**The options, each broken alone on our stores.** A "tier" is a control share c; Hussain's order is
high to low, from 0.35.

- **O0 — what runs: weekly report, no rule.** The split never moves. Breaks his ruling ("change tiers
  based on analysis").
- **O1 — a weekly read of the cumulative exact p at 0.05, act on the first crossing.** What a reader
  of `weekly_report` would do by eye. Breaks on peeking: 52 reads a year of a fixed-sample test
  raise the false-WORKS rate far above 0.05 (step 4 measures by how much on our counts). It is the
  RED this note must catch.
- **O2 — Bonferroni over a fixed horizon of H weekly reads** (`verdict` with `horizon_reads = H`).
  Valid. At H = 52 each read is at 0.05/52 a side; with s = 0.65, even an all-learned run of finds
  needs 16 of them in a row (0.65^16 < 0.00096). At 0.222 finds a week that is 72 weeks of nothing
  but learned finds. Breaks on power: it would never move a tier.
- **O3 — group-sequential alpha spending by information (Lan-DeMets, O'Brien-Fleming shape),
  information = cumulative finds.** Valid at any read times if the information horizon K is fixed in
  advance. Breaks on K: at rho = 2, K is about 81 finds, seven years. A tier change mid-test changes s,
  which the per-find score handles (each find's null share is its week's s), but K must still be met.
- **O4 — an always-valid mixture likelihood ratio (e-process) on finds, read weekly without limit.**
  Each find multiplies the evidence by its likelihood ratio at that week's s. Valid at every read and
  across tier changes, if s is set before the week's looks (step 2 checks the theorem). Breaks on the
  same counts as O3, and pays some power for having no horizon (step 2).
- **O5 — a faster endpoint: looks reaching the judge (or passing holdout discipline), learned against
  control, under O3 or O4.** About 50 to 600 events a week instead of 0.22. Breaks on validity of the
  SURROGATE: the learner allocates by FINAL PASS yield (`fold_arms`), so a higher judge-reach rate in
  the learned arm need not mean more finds, and at 25 finds on record the link cannot be tested
  (step 2 reads the clinical literature on surrogates).
- **O6 — step down on a calendar, stop only on evidence of HARM.** Start at 0.35, step to 0.20, 0.10,
  0.05 every N weeks unless the learned arm reads HARMS. "Working down" without proof. Breaks his
  "based on analysis", and shrinks the control before it can ever conclude.

**What "expectation" can mean as a number.** Three readings, each broken:
- **E1 — a minimum rate ratio rho_min** (learned finds a look over control finds a look). The natural
  one: the learner is expected to find at least rho_min times as often as chance. Breaks on time: at
  rho_min = 2 and s = 0.65, seven years on finds (table above).
- **E2 — an absolute rate** (finds a week). Breaks: it moves with the markets and the universe, not
  with learning; the control exists to cancel exactly that.
- **E3 — a ratio on the faster endpoint** (judge reach). Reachable in weeks; inherits O5's surrogate
  break.

## 2. Step 2 — graded sources on reading two arms' rare-event rates weekly without limit (session A2, 2026-12-24)

**Four-step: step 2 of 4**

The sources were read by a research leg (Claude subagent, 2026-12-24). It read each FULL TEXT through
ar5iv's HTML rendering of the arXiv paper, the first 100,000 characters of each, so appendices past
that point were not read and are not cited. Grades: A peer-reviewed and replicated; B
practitioner-measured, self-published by someone selling something (what is named); C marketing or
anecdote; E worth pre-registering.

| # | Source | Grade | Finding used, with its place | Scope against our case |
|---|---|---|---|---|
| S1 | Johari, ~~Koomen,~~ Pekelis, Walsh, "Always Valid Inference: Bringing Sequential Analysis to A/B Testing", arXiv 1512.04922, Operations Research 2022 *(dated correction 2026-12-24, from the re-fetch: arXiv v3 does not list Koomen)* | A as published; the deployment data B (Pekelis worked for Optimizely, which sells the A/B platform it ran on) | The mSPRT (section 5.2, eqs. 8-9); always-valid p-values (Theorem 1; *dated note 2026-12-24: the first re-fetch read arXiv v3 as having no Theorem 1 and no Koomen; two later re-fetches, which saw only a summary, report a Theorem 1. The checkers disagree and it is UNRESOLVED; nothing in step 3 rests on the numbering*). For binary data validity is only approximate, by the CLT (section 6, 6.1). The allocation must be fixed in advance, in section 6.1: *"Extensions to other allocation policies, such as data-dependent bandit schemes, will be the subject of future work."* | Unlimited peeking: yes. Rare counts: no. A time-varying or data-chosen share: NO. |
| S2 | Lindon & Malek, "Anytime-valid inference for multinomial count data", arXiv 2011.03567, NeurIPS 2022 (Lindon at Netflix) | A | Posterior odds are a nonnegative martingale under the null (Theorem 2.1), with a time-uniform Type I bound (Theorem 2.2); the A/B null is the KNOWN assignment probabilities (section 3); simultaneous confidence sequences for contrasts (Corollary 3.2); Poisson point processes reduce to the multinomial case (Theorem 4.1), and the rate ratio is exp(delta1 - delta0) (section 4.2). Appendix A.9: chi-square with peeking falsely rejected 654 of 10,000 runs, the sequential test 37. | The closest match: counts, a known share, a rate ratio. Adaptive assignment is called "an obvious extension", so NOT covered; a constant log rate ratio is assumed. No power comparison. |
| S3 | Ramdas, Grünwald, Vovk, Shafer, "Game-theoretic statistics and safe anytime-valid inference", arXiv 2210.01948, Statistical Science | A | Ville's inequality (section 2.5, eqs. 8-9). A product of conditional e-values is an e-value: *"If, for all k, B_k is an e-value for P conditional on the values of B_1,...,B_{k-1}"* (section 2.10, eq. 13). *"We obtain a test martingale M no matter how we estimate the Q_t"* (section 3.2.1). Confidence sequences by inversion, C_t = {theta : M^theta_t < 1/alpha} (section 2.8, eq. 12). | General theory; it covers a predictable (past-data) choice of each factor, which is what a tier change is. |
| S4 | Howard, Ramdas, McAuliffe, Sekhon, "Time-uniform, nonparametric, nonasymptotic confidence sequences", arXiv 1810.08240, Annals of Statistics 2021 | A | Sub-Bernoulli and sub-Poisson mixture boundaries (section 3.2); assignment *"with a bias possibly depending on previous observations"* is allowed (section 4.2); the price: *"about twice as wide as the fixed-sample CLT bound"*, growing as O(sqrt(log t)) (section 4.2). | Data-dependent assignment: yes. Small counts: no dedicated treatment. |
| S5 | Schultzberg & Ankargren, "Choosing a Sequential Testing Framework", Spotify Engineering blog, 2023, https://engineering.atspotify.com/2023/3/choosing-sequential-testing-framework-comparisons-and-discussions | B (Spotify sells the Confidence experimentation platform) | **Argues against always-valid tests on power.** Table 2, power at a 0.2 SD effect, n = 500 a group, one-sided 0.05, normal data: group-sequential 0.89 to 0.93 at 14 or 56 looks; mSPRT ~~0.72 to 0.77~~ 0.67 to 0.77 *(dated correction 2026-12-24, two re-fetches: the low end is 0.67 across their phi)*; Bonferroni 0.75 at 14 looks, 0.62 at 56, 0.40 streaming. *"the group sequential test is systematically better or comparable to always valid approaches"*. Running past the planned sample size broke the group-sequential Type I control in their runs. | Normal data, large n. Rare events and small samples were NOT studied. |
| S6 | Schultzberg, "Nobody Puts Bonferroni in a Corner", arXiv 2604.09256, https://arxiv.org/abs/2604.09256 | B (Confidence, Spotify) | Its "0.72-0.76 vs approximately 0.90" restates S5 without its conditions. | Second-hand; not used for any figure. |
| S7 | de Heide & Grünwald, "Why optional stopping can be a problem for Bayesians", arXiv 1708.08278, Psychonomic Bulletin & Review | A | **Argues against an uncorrected Bayesian read (T3).** Under a simple null, posterior odds below alpha keep Type I at or below alpha under optional stopping (section 5.2). Under a composite null, control survives only with group-invariant priors, and the default 2x2-table (Gunel-Dickey) Bayes factor fails (section 5.2). *"as soon as one allows default and pragmatic priors, problems with optional stopping do occur"* (section 4). | Our null (equal rates, the share known) is simple once conditioned on the finds, so a Bayes factor against a SIMPLE null is safe; a default composite one is not. |

**NOT USED.**
- Rouder 2014, "Optional stopping: no problem for Bayesians": NOT USED, full text not available
  (Springer returned HTTP 503).
- Lan & DeMets 1983 (Biometrika), the alpha-spending function: NOT USED, no open full text was
  located. O3's spending shape therefore rests on S5's description, a B source.
- Fleming & DeMets 1996 (surrogate endpoints): NOT USED, not fetched. O5's surrogate break rests on
  step 1's own reading of `fold_arms`, not on that literature. **Hussain is asked for it (addendum
  1833's route) if O5 goes further than a secondary read.**

**What the sources settle, and what they leave to us.**
1. **Validity across tier changes is settled at grade A, in general form (S3 section 2.10, S4 section
   4.2).** A product of per-find factors, each with conditional expectation at most 1 under the null
   given the past, is a test martingale, and Ville's inequality bounds its false alarm at every read.
   The per-find factor is OUR derivation, not a source's: under rate ratio rho a find falls in the
   learned arm with probability rho s_t / (rho s_t + 1 - s_t). The factor is that over s_t if learned,
   and 1 / (rho s_t + 1 - s_t) if control; its expectation is exactly 1 under the null for any s_t
   fixed before the week's looks. Its premise is also ours: within a week, finds arrive at a constant
   per-look rate in each arm. Step 4's gate tests it by simulation, including a tier change chosen
   from the data.
2. **S1 and S2 do NOT cover a data-chosen share.** Both exclude adaptive allocation. So a tier change
   driven by the read rests on S3 and S4 plus our derivation, not on the count-specific papers.
3. **Power: B evidence only, and against us.** S5 finds group-sequential designs beat always-valid
   ones by about 0.15 to 0.20 in power at a fixed horizon, in normal data. Nothing read covers counts
   of 0.2 to 1.5 events a week. Step 4 measures it on our counts.
4. **The uncorrected weekly read (O1) inflates the false alarm by an order of magnitude**: 654
   against 37 of 10,000 in S2's appendix A.9, the same direction as the estate's own V-gate
   (addendum 293).
5. **"Expectation" as a minimum rate ratio (E1) is testable by inversion (S3 eq. 12).** Testing H0:
   rho at or below rho_min is ours: the factor's expectation is linear in the true share and below 1
   when rho is below rho_min, so the product is a supermartingale. No source read states this; step 4
   tests it.

## 3. Step 3 — the options refined, and the recommendation (session A2, 2026-12-24)

**Four-step: step 3 of 4**

**Refined with step 2.**
- **O1 (uncorrected weekly read)** is kept only as the RED that step 4 must catch (S2 A.9; addendum
  293's V-gate).
- **O2 (Bonferroni over H weekly reads)** is dropped. It loses most power under many looks (S5: 0.40
  when streaming), and step 1 shows it cannot move a tier on our counts.
- **O3 (group-sequential spending)** would be the most powerful at a fixed horizon (S5, grade B). It
  needs that horizon fixed in finds (about 81 at rho 2, seven years), and S5 found its Type I broke when
  run past the plan. A tier change chosen from the data is also outside its derivation. Carried only
  as step 4's power comparator.
- **O4 (always-valid e-process on finds)** is valid at every weekly read and across data-chosen tier
  changes (S3 section 2.10, S4 section 4.2, with our per-find factor). It pays some power (S5) and
  needs no horizon. **It is the recommended engine.**
- **O5 (judge reach as the endpoint)** keeps its surrogate break. It is carried as a SECONDARY read,
  under the same engine, reported weekly and moving nothing unless Hussain rules otherwise.
- **O6 (calendar step-down)** is dropped. It breaks "based on analysis".
- **E2 (absolute rate)** is dropped. E1 (a minimum rate ratio rho_min) is the expectation, with E3 as
  its secondary-read twin.

**Recommendation: R = O4 on finds, E1 as the expectation, O5 reported beside it.**
1. **The evidence.** Each week, for each find: the factor rho s_t / (rho s_t + 1 - s_t) over s_t if it
   is in the learned arm, and 1 / (rho s_t + 1 - s_t) if in the control. s_t is that week's learned
   share of looks, fixed by the tier before the week starts. The weekly product is mixed over a grid of
   rho with equal weights, chosen a priori: WORKS side {1.5, 2, 3, 5, 10}, HARMS side their
   reciprocals. A grid, not a fitted prior, so nothing is tuned on the data (S7: a simple null is safe).
2. **The thresholds.** WORKS when the WORKS-side mixture reaches 1 / 0.025 = 40; HARMS when the
   HARMS-side mixture reaches 40. That is 0.05 in total split two ways, the estate's ALPHA
   (`learning_control.ALPHA`) kept, with Ville's inequality in place of Bonferroni.
3. **The expectation.** "Expectation met" is when the always-valid lower bound on rho (S3 eq. 12,
   inverting the test of H0: rho at or below r for each r) reaches rho_min. **rho_min is Hussain's
   number.** Offered as the anchor: 1.5, chosen a priori as the ratio the shipped C4 planted test
   already demands of credit against frozen (tests/test_cl1652_planted_c4.py, 588d2d9c).
4. **The tier rule, high to low as ruled.** Tiers c in {0.35, 0.20, 0.10, 0.05}, read each ISO week.
   - **Expectation met: step down one tier.** The evidence carries over: the product continues at the
     new s_t, which step 2 says stays valid.
   - **HARMS: no step**, and the read goes to Hussain at once. Whether the learner is switched off is
     his.
   - **Learning shown but below expectation** (the always-valid upper bound on rho falls below
     rho_min): no step, and it goes to him.
   - **Otherwise: hold.**
   - **The floor is 0.05**, a standing control, because markets drift (R-CL1652-1 step 2, S6 there).
     Below 0.05 needs his ruling.
5. **The secondary read (O5).** The same engine on looks reaching the judge, reported weekly. **It
   moves no tier.** If it reads WORKS and finds do not, that is itself a finding about the
   surrogate.
6. **The honest limit, stated with the ask.** At today's 0.222 finds a week (step 1), the primary read
   will not move a tier for about two years if rho is 5, and much longer below that. **The rule
   is honest, and it is slow because creation finds so little.** The ask must say so, with step 4's
   measured times.

**What Hussain is asked.**
1. Adopt R: an always-valid weekly read of finds, stepping down one tier (0.35, 0.20, 0.10, 0.05) when
   the always-valid lower bound on the rate ratio reaches rho_min, and holding otherwise, with HARMS and
   "below expectation" sent to him.
2. Name rho_min (anchor: 1.5).
3. Say whether the faster judge-reach read may ever move a tier. Recommended: no; it is reported only.

**Break-test of the recommendation (step 14's seven).**
- **Reused holdout:** none. The learner never reads control finds (`fold_arms` skips control rows,
  588d2d9c).
- **Hindsight labels:** none. The grid, the thresholds, the tiers and the floor are fixed here, before
  any control look exists. The control is not live until the next release is adopted.
- **Small N per cell:** this is the binding limit. The engine is exact per find, with no CLT (unlike
  S1 on binary data), and step 4 measures power at 0.222 finds a week.
- **Uncounted trials:** one e-process per endpoint, for the life of the control. Changing the grid or
  rho_min after a read restarts the product; that restart is recorded as a new trial.
- **Cost differences:** none between the arms: a control look costs a learned look. The control's price
  is finds forgone, measured in R-CL1652-1 and re-scaled in step 4.
- **A settled ruling it re-opens:** addendum 2039's 65/35 split stands as the start tier. "Starting
  high and working down" is kept; only the trigger is new. ALPHA 0.05 is kept.
  `learning_control.HORIZON_READS = 8` serves the phase-read `verdict`; R does not replace it, and it
  goes unused if R is adopted. Both stated for his ruling.
- **An existing module it duplicates:** none (step 1's inventory). It sits in `learning_control` beside
  `conditional_p`. It shares Ville's inequality with `eb_width`, not its estimator (that one is a
  bounded mean).

## 4. Step 4 — pre-registration, committed alone before the engine, the gate and any run (session A2, 2026-12-24)

**Four-step: step 4 of 4 (pre-registration)**

**What is built first, unwired.** In `adaptive_apex/health/learning_control.py`, pure functions beside
`conditional_p`, called by nothing on the sweep's path or the weekly report:
- `find_factor(rho, s, learned)`: the per-find factor of step 2 (point 1).
- `EProcess`: a running mixture over a rho grid, updated one find at a time with that week's s. It
  exposes `works()` and `harms()` (each side's mixture at or above 1 / ALPHA_SIDE), and
  `meets(rho_min)` / `below(rho_min)` (the one-sided tests of H0: rho at or below rho_min, and H0: rho
  at or above rho_min, each a mixture over the grid points on the far side of rho_min, against
  rho_min).
- `next_tier(c, state, rho_min)`: R's rule. It steps down one tier on `meets`, holds otherwise, and
  never goes below the floor.
- The constants, each with its basis: `TIERS = (0.35, 0.20, 0.10, 0.05)` (0.35 is Hussain's, addendum
  2039; the rest a priori, halving towards a 0.05 floor); `RHO_GRID = (1.5, 2, 3, 5, 10)` (a priori,
  step 3); `ALPHA_SIDE = 0.025` (ALPHA split two ways).

**Gate:** `scripts/mc_r_cl1652_2_tier.py`, committed alone after the engine and before any scored run.
Same path: `learning_control.EProcess`, `next_tier`, `conditional_p`.

**World (grade D where measured, E where chosen).**
- Weekly. 156 weeks (three years; E). 2,000 replicates a cell (E).
- The learned arm's find rate is lambda a week at full looks; the control's is lambda / rho a week at
  full looks. In a week at learned share s, learned finds ~ Poisson(s lambda), control finds ~
  Poisson((1 - s) lambda / rho).
- **lambda = 0.222 (D: m1.out, today) and 1.15 (D: R-CL1652-1's gate pace, 3.46 a 21-day phase,
  scaled to a week).** The first is the headline; the second shows the rule at the earlier pace.
- **rho in {1 (W0), 1.5, 2, 3, 5, 10}** (E: the grid's span).
- **Reversal (Wr):** rho 3 for 52 weeks, then 1/3 (E: learning turns harmful).

**The engines.**
- **R:** `EProcess` read every week; tiers by `next_tier` with rho_min = 1.5, also reported at 1.25 and
  2.
- **O1 (the RED):** each week, the cumulative `conditional_p` in each direction at 0.025. The first
  crossing is a verdict and it steps down.
- **F (a comparator, not a rule):** one exact conditional read at week 156, at 0.025 a side, at a fixed
  s = 0.65. It is the power a single fixed-horizon test has; the gap to R is R's price for weekly reads.
- **Adversarial tiers (validity only):** under W0, s each week is 0.95 if the newest find was learned,
  else 0.65. That is a data-chosen share built to break a test that assumes a fixed share.

**Criteria, fixed now.**
- **(a) REQUIRED, every seed.** Under W0, at both lambdas, with R's own tiers and with the adversarial
  tiers: the share of replicates where R ever reads WORKS is at most 0.025 + 3 standard errors
  (3 x sqrt(0.025 x 0.975 / 2000) = 0.0105, so 0.0355). The same bound applies to HARMS, and to `meets(1.5)`
  when the true rho is 1.5 (the supermartingale claim of step 2, point 5).
- **(b) THE RED, every seed.** O1's share ever reading WORKS under W0 at lambda 1.15 is above 0.05.
  If O1 is not caught, the gate cannot tell a valid rule from an invalid one, and the run is void.
- **(c) REPORTED, not pass or fail.** For R at each (lambda, rho): P(first step down by weeks 52, 104
  and 156), the median week of the first step down, the share of control looks over three years, and
  F's power at week 156. Under Wr: P(HARMS by week 104), and the median week.
- **Outcome.** PASS if (a) and (b) hold on every seed. FAIL otherwise: R is not offered, and the note
  returns to step 3.

**Seeds.** Fixed 1652 and 2039; fresh = the run day as YYYYMMDD. One counted run. A crash-only smoke on
seed 0 with 20 replicates may precede it, and is stated if run.

**What would change the recommendation.** If (a) fails, R is unsound and is withdrawn. If (a) holds and
(c) shows no step down by week 156 at rho 5 and lambda 0.222, the ask says plainly that on today's
counts the tiers will not move for three years whatever the rule, and offers the secondary read's
question (step 3, ask 3) in that light.

*Dated note to the pre-registration, 2026-12-24, before the gate and any run (session A2):* the engine
is NOT built in `adaptive_apex/health/learning_control.py` first. The claim for it was refused
(`tools/fold_claim.py`: *"F283-ROUTER-MATURATION-UNREACHABLE is ruling-blocked by CL-1691 — a blocked
cluster holds no claim"*), correctly: the rule is the ruling. `find_factor`, `EProcess` and
`next_tier` are therefore written INSIDE the gate, with the constants named above, and nothing else in
the pre-registration changes. If Hussain adopts R, the build moves those functions into
`learning_control` unchanged, and a test pins them against the gate's copies, so what is wired is what
was simulated. `conditional_p` is imported from `learning_control` as registered.

## 5. Step 4 results (session A2, 2026-12-24)

Read against pre-registration 372aef5d, with its dated note 4d0e19a6. The gate is
`scripts/mc_r_cl1652_2_tier.py` (6b17604b, committed alone). It was run once, on seeds 1652, 2039 and
20261224, with 2,000 replicates over 156 weeks. A crash-only smoke on seed 0 with 20 replicates came
first; it printed only the cell count. The record is `artifacts/R-CL1652-2/gate.json`, the printed
output `research/data/R-CL1652-2/gate_run.txt`, and the table below comes from
`research/data/R-CL1652-2/table.py` (output `table.out`).

**Outcome: PASS.**
- **(a) holds on every seed. The bound is 0.0355.**
  - Under W0, R ever reads WORKS in 0.009 to 0.022 of replicates and HARMS in 0.007 to 0.0145.
  - Under the adversarial tiers: WORKS 0.000 to 0.0155, HARMS 0.0035 to 0.0135.
  - meets(1.5) is false at most 0.001 under W0, and 0.007 to 0.0165 when the true rho is exactly 1.5.
  - **So the rule stays valid when the share is chosen from the data**, which step 2 could only claim
    from general theory.
- **(b) The RED is caught on every seed.** O1, the uncorrected weekly read, reads WORKS under W0 in
  0.119 to 0.136 of replicates at lambda 1.15. At lambda 0.222 it is ~~0.066~~ 0.0635 to 0.068 *(dated correction 2026-12-24, tools/verify_claims.py read WRONG: seed 1652 reads 0.0635)*. That is five
  times R's false alarm at the faster pace.

**(c) Reported. The headline is at today's pace, lambda = 0.222 finds a week.** Ranges are over the
three seeds.

| true rho | R: steps down by week 52 / 104 / 156 | R: WORKS ever (rho above 1) | F: one fixed read at week 156 |
|---|---|---|---|
| 1.5 | 0.000 / 0.003-0.005 / 0.007-0.009 | 0.065-0.079 | 0.11-0.13 |
| 2 | 0.000 / 0.006-0.009 / 0.018-0.025 | 0.153-0.172 | 0.27-0.29 |
| 3 | 0.000 / 0.018-0.019 / 0.077-0.082 | 0.362-0.385 | 0.55-0.58 |
| 5 | 0.000-0.001 / 0.047-0.053 / 0.212-0.222 | 0.607-0.624 | 0.80-0.81 |
| 10 | 0.001 / 0.095-0.104 / 0.422-0.426 | 0.822-0.833 | 0.95 |

At R-CL1652-1's earlier pace, lambda = 1.15:
- rho 3: R steps down by week 156 in 0.67 to 0.68 of replicates, at a median of week 110 to 112.
- rho 5: 0.98 to 0.99, at a median of week 47 to 50.
- rho 2: 0.14.

**What the result says.**
1. **The rule is sound and the counts are the limit, as step 1 predicted.** At today's pace, no tier
   moves inside a year at any rho up to 10. Inside three years one moves in about a fifth of worlds
   where learning finds five times as often as chance. The fixed single read F is more powerful
   (0.80 against R's 0.62 WORKS at rho 5), which is S5's grade-B finding (group-sequential and fixed
   designs beat always-valid ones) borne out on our counts. That is R's price for reading weekly.
   F cannot be read weekly, and Hussain asked for weekly.
2. **"Learning works" comes far sooner than "learning meets 1.5".** At rho 5 and today's pace, R
   reads WORKS in 0.61 of replicates over three years, but meets(1.5) in only 0.21. The expectation is
   the costly part. A lower rho_min (1.25) moves sooner; the gate reports P_meets at 1.25 and 2 in
   the record.
3. **A finding the registration did not foresee: once meets(rho_min) holds, the tiers fall to the
   floor within three weeks.** The evidence carries over, as step 3 said it would, so the next week's
   read still meets and steps again. In the final tiers almost every stepped replicate ends at 0.05.
   R as built is a one-way move to the floor, in weekly steps, once the expectation is met. Whether
   each step should instead need fresh evidence (restart the product at each tier, spending 0.025 per
   step) is a design choice for Hussain. It is not decided here, and choosing it would be a new
   registration.
4. **Harm is seen slowly at today's pace.** In the reversal world (learning helps three to one for a
   year, then harms one to three), R reads HARMS by week 104 in 0.05 to 0.06 of replicates at
   lambda 0.222, and 0.41 to 0.43 at lambda 1.15. Below-expectation (`below(1.5)`) is read in 0.80 to
   0.84. At 1.15, 0.20 to 0.22 of replicates had already stepped down in the first year, while
   learning was genuinely helping.
5. **The control costs a third of looks for as long as it cannot conclude.** At today's pace the mean
   control share over three years is 0.32 to 0.35 at every rho.

**Corrections found in the re-fetch** (`tools/refetch_check.py run`, record
`R-CL1652-2-weekly-tier-rule.refetch.json`): four sources VERIFIED; S1 is PARTIAL. Its quote *"Extensions
to other allocation policies, such as data-dependent bandit schemes, will be the subject of future
work"* is in section 6.1, not where step 2 implied. arXiv v3 does not list Koomen, and its
always-valid p-value result is not numbered "Theorem 1". Nothing in step 3 rests on either detail:
step 3 uses S1 only for its EXCLUSION of adaptive allocation, which the re-fetch confirms.

**The ask, with its measured figures.**
1. **Adopt R** as the weekly tier rule: an always-valid weekly read of finds, one tier down (0.35,
   0.20, 0.10, 0.05) when the lower bound on the rate ratio reaches rho_min, HARMS and
   below-expectation to him at once. Sound under data-chosen tiers (a). At today's pace it will
   almost certainly not move a tier for over a year (c).
2. **Name rho_min**, the number "expectation" stands for. Anchor 1.5 (the C4 planted test's ratio). At
   1.5 and today's pace, the chance of any step in three years runs from 0.01 (true rho 1.5) to 0.42
   (true rho 10).
3. **Once the expectation is met, fall to the floor or step one tier at a time** on fresh evidence each
   step (point 3). Recommended: fresh evidence each step, because his ruling was "tiers", in the
   plural. That choice would be registered and run before it is built.
4. **May the faster judge-reach read ever move a tier?** Recommended: no; reported only (step 3).

**Recommendation, restated after the results: adopt R with rho_min = 1.5 and fresh evidence for each
step, judge reach reported only.** The run does not change step 3's choice of engine. It adds point 3
and the plain figure that today's find rate, not the rule, keeps the split at 65/35.

## 6. Pre-registration of the ruled variant: fresh evidence for each tier step (session A2, 2026-12-24)

*Committed alone, before its gate and any run. Hussain ruled R-CL1652-2 in ledger addendum 2048: R
adopted ("proposal accepted"), rho_min "start with 1.25", fresh evidence for each tier step ("B"), and
the judge-reach read reported only ("yes"). The addendum's LEFTOVERS line owes this registration and
one run before R is built.*

**The variant, R-B.** Two products, never one doing both jobs.
- **The step product.** It starts empty when the control enters a tier: at the start, and again after
  every step. It takes the finds made at that tier only. When `meets(1.25)` holds on it, the control
  steps down one tier (0.35, 0.20, 0.10, 0.05) and the step product restarts empty. Each step spends
  its own 0.025 (threshold 1 / 0.025 = 40 on a fresh product). The floor is 0.05. Below the floor
  needs Hussain's ruling (step 3, point 4).
- **The standing product.** It is never restarted and takes every find. WORKS, HARMS and
  below-expectation (`below(1.25)`) are read on it, as in section 4. HARMS and below-expectation go to
  Hussain and move no tier.
- **The engine** is section 4's, unchanged: `find_factor`, `EProcess` and the grid
  (`RHO_GRID = (1.5, 2, 3, 5, 10)`; `meets(1.25)` mixes the tracked points above 1.25 against 1.25).
  rho_min = 1.25 is Hussain's (addendum 2048). Everything else was chosen a priori in sections 3 and 4.
- **The learned share s for a find, live.** s is the learned share of the tagged looks in the find's
  own sweep. A sweep's allocation is fixed by its plan before any of its outcomes. Each find's arm,
  given the looks, is then exact under equal per-look rates. In the gate, s is the week's share, as in
  section 4. *Stated limit:* finds in one sweep are drawn without replacement from its looks
  (hypergeometric, not binomial). At about one find a week among thousands of looks the gap is below
  anything the gate can see. It is stated, not simulated.

**Gate.** `scripts/mc_r_cl1652_2_restart.py`, committed alone after this section and before any
counted run. It imports section 4's gate `scripts/mc_r_cl1652_2_tier.py` (blob 9c8cedda, pinned: the
run refuses if the blob differs) for `find_factor`, `EProcess`, `poisson`, `rho_at`, `TIERS` and
`ALPHA_SIDE`. Its own code is only the restart loop.

**World.** Section 4's world: 156 weeks, 2,000 replicates a cell, lambda 0.222 and 1.15 (D), rho in
{1, 1.25, 1.5, 2, 3, 5, 10} and Wr (E). rho 1.25 is added because it is the null boundary of the
step test.

**Arms.**
- **R-B**, as above, with R's tiers. Under W0 it also runs with section 4's adversarial shares (0.95
  if the newest find was learned, else 0.65).
- **R-A (the RED)**: section 4's carried-over rule, `next_tier` on one product, at rho_min 1.25.
- **Fixed-tier starts (validity of each step).** Under rho 1 and rho 1.25, the step product is started
  fresh at each tier's share (s = 0.65, 0.80, 0.90, 0.95), held there for 156 weeks, and read every
  week.

**Criteria, fixed now.** The bound is 0.025 + 3 standard errors at 2,000 replicates = 0.0355, as in
section 4.
- **(a) REQUIRED, every seed and both lambdas.**
  - (a1) At each fixed-tier start, under rho 1 and under rho 1.25, the share of replicates where the
    step product ever meets(1.25) is at most 0.0355. This says each step spends at most its 0.025,
    at every tier's share.
  - (a2) Under W0, with R-B's tiers and with the adversarial shares, the standing product's WORKS
    and HARMS shares are each at most 0.0355. R-B's share of replicates taking any step is also at
    most 0.0355.
- **(b) THE RED, every seed.** At lambda 1.15 and rho 5, among R-A's replicates that step at all,
  more than 0.5 reach the floor within 4 weeks of their first step. This is the carry-over that B was
  ruled to remove. If the gate cannot see it, the gate cannot tell the two rules apart, and the run
  is void.
- **(c) REPORTED, not pass or fail.** For R-B at each (lambda, rho):
  - P(first step by weeks 52, 104 and 156), and the median weeks of the first and second steps;
  - the distribution of the final tier, and the mean control share over three years;
  - the same figures for R-A at 1.25, beside them.
  - Under Wr: P(HARMS by week 104), and the share of replicates that stepped down in the first year.
- **Outcome.** PASS if (a) holds on every seed and (b) is caught on every seed. VOID if (b) is not
  caught. FAIL otherwise. On FAIL, R-B is not built and the note returns to step 3, with Hussain told.

**Seeds.** Fixed 1652 and 2039, and fresh = the run day as YYYYMMDD. One counted run. A crash-only
smoke on seed 0 with 20 replicates may come first, and is stated if run.

**What is built if it passes (addendum 2048's build, stated now so the run cannot shape it).** In
`adaptive_apex/health/learning_control.py`:
- section 4's `find_factor`, `EProcess` and `next_tier`, moved unchanged, with a test pinning them
  against the gate's copies;
- R-B's tier state, recomputed from the creation progress record alone (no new store: each tagged row
  carries its arm, c and sweep);
- the weekly report's verdict fields from the standing product;
- the judge-reach read on the same engine, reported only.

The sweep then reads its control share from that tier state, in place of the constant
`hunt_allocation.CONTROL_SHARE`. Live behaviour changes only at the next adopted release (CL-244).

## 7. Section 6 results (session A2, 2026-12-24)

Read against the section 6 pre-registration (7d28a591). The gate `scripts/mc_r_cl1652_2_restart.py`
(d397bcaf) was committed alone and run once, on seeds 1652, 2039 and 20261224, with 2,000 replicates
over 156 weeks. A crash-only smoke on seed 0 with 20 replicates came first; it printed only the cell
count. The record is `artifacts/R-CL1652-2/restart_gate.json` and the printed output is
`research/data/R-CL1652-2/restart_gate_run.txt`. The figures below come from
`research/data/R-CL1652-2/restart_table.py` (output `restart_table.out`). Ranges are over the three
seeds.

**Outcome: PASS.**
- **(a1) holds on every seed. The bound is 0.0355.** A fresh step product held at each tier's share
  meets(1.25) in at most 0.004 of replicates under rho 1, at both paces.
  - At the null boundary, rho 1.25, the share is at most 0.009 at lambda 0.222.
  - At lambda 1.15 it is 0.011 to 0.018 at s 0.65, 0.80 and 0.90, and 0.005 at 0.95.
  - So each step spends no more than its 0.025 at any tier.
- **(a2) holds on every seed.** Under W0 the standing product reads WORKS in 0.009 to 0.021 of
  replicates and HARMS in 0.004 to 0.018. R-B takes any step in 0.001 to 0.004. With the adversarial
  shares, WORKS reads 0.000 to 0.017 and HARMS 0.005 to 0.017.
- **(b) The RED is caught on every seed.** At lambda 1.15 and rho 5, the carried-over rule R-A
  reaches the floor within 4 weeks of its first step in 0.930 to 0.942 of its stepped replicates.
  R-B does so in 0.000.

**(c) Reported. The headline is at today's pace, lambda = 0.222 finds a week.**

| true rho | R-B: first step by week 52 / 104 / 156 | R-B: a second step in 3 years | mean control share |
|---|---|---|---|
| 1 (W0) | 0.000-0.001 / 0.002-0.003 / 0.003-0.004 | none | 0.350 |
| 1.25 | 0.000-0.002 / 0.003-0.007 / 0.004-0.011 | none | 0.349-0.350 |
| 1.5 | 0.000-0.001 / 0.004-0.010 / 0.014-0.022 | none | 0.349-0.350 |
| 2 | 0.001 / 0.022-0.027 / 0.048-0.059 | none | 0.347-0.348 |
| 3 | 0.001-0.003 / 0.054-0.063 / 0.157-0.172 | none | 0.343-0.344 |
| 5 | 0.001-0.004 / 0.134-0.142 / 0.366-0.383 | none | 0.334-0.335 |
| 10 | 0.000-0.004 / 0.239-0.248 / 0.626-0.634 | none | 0.323-0.324 |

At R-CL1652-1's earlier pace, lambda = 1.15, R-B steps once and then needs new evidence:
- **rho 5:** the first step comes by week 156 in 0.998 to 1.000 of replicates, at a median of week 35
  to 36, and the second at a median of week 94 to 96. The final tiers are 0.20 in 0.13, 0.10 in
  0.72, and the 0.05 floor in 0.14 to 0.15.
- **rho 3:** first step 0.89 to 0.90 by week 156; 0.05 floor in 0.013 to 0.019.
- **rho 10:** the 0.05 floor in 0.54 to 0.57.

The carried-over R-A, at the same rho_min, ends at the floor in every replicate where it steps.

**Reversal world (Wr), learning helps three to one for a year and then harms one to three.**
- At lambda 0.222, HARMS is read by week 104 in 0.052 to 0.065 of replicates.
- At lambda 1.15 it is read in 0.39 to 0.43, and 0.34 to 0.37 of replicates stepped once in the
  first year while learning was genuinely helping.
- Below-expectation is read in 0.62 to 0.65 at the slow pace and 0.99 at the faster. Both go to
  Hussain and move no tier.

**What the result says.**
1. **B does what it was ruled to do.** Each step now spends its own evidence. At today's pace the
   control does not go below 0.20 in three years whatever the true ratio. A step to 0.20 inside three
   years needs learning to find about five times as often as chance (0.37) or more.
2. **rho_min 1.25 against 1.5 (section 5).** The first step is about 1.5 to 2 times as likely at the
   same true ratio (rho 5: 0.37 against 0.21). That is what Hussain chose it for.
3. **Nothing in the run changes what was registered to be built** (section 6), so the build goes ahead
   as registered.
