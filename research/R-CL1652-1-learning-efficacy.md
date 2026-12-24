# R-CL1652-1 — does the learning loop make creation measurably better? A no-learning control, designed and tested (F283 / CL-1652, session A2)

*Four-step note. The need is RULED (R-CL1137-1, ledger addendum 1994, Hussain: "whats essential is for us
to know with conviction that our learning loop is actually enabling our creation to learn and get
intelligent"; its LEFTOVERS: "a pre-registered test with a no-learning control"). What this note decides
is the design of that control: what arm runs without learning, what it is compared on, and how long it
takes to say anything. The design returns to Hussain before any creation budget moves. Companion note:
`research/R-CL1651-1-two-month-credit.md` (the credit the control will one day measure).*

## 1. Step 1 — route, what exists, every option broken on our stores (session A2, 2026-12-24)

**Four-step: step 1 of 4**

**Route (R4).**
- **Step 2, the failing thing's own docstring.** `adaptive_apex/health/learning_health.py`
  `_improving_trend`: *"The shadow slice cannot be that counterfactual here: it is chosen by the same
  yields it is compared with, so focus beats it whenever any find exists, and the check read GREEN on all
  430 plan rows while the focus find rate halved."* The check that replaced it compares the focus arms
  with their OWN earlier rate: a stall can fail it, learning cannot pass it.
- **The same file, another owner.** `analyze_fabric_learning`: *"the shadow mechanism IS the no-learning
  counterfactual the spec demands: SHADOW_CHALLENGE pits a random/shadow allocation against the learned
  index"*. **Two owners in one module disagree on whether a no-learning control exists. By R4 (a) the
  contradiction is the finding.** Read against the code (`focus_allocator.py`, F183 / CL-718), the
  challenge compares the weakest focused patch with ONE rotated passive patch on comparator d, each side's
  class-shrunk posterior pass rate. Both sides are read by the learner's own quantity. No allocation runs
  without the learner, so the fabric's "win share" is not a counterfactual either.
- **Step 3, provenance and scope.** `LearnerObservation.vindication_trend_up`: *"vs no-learning
  counterfactual; None = unmeasured"*. The spec's question is declared; its measurement is the seam.
- **Step 4, who consumes the value.** H32's receipts are read by the health report only. **The paper
  credit has no consumer at all**: `router_credits.jsonl` has no reader (CL-1137's tripwire,
  `adaptive_apex/prospecting/credit_reader_tripwire.py`, addendum 1948). So today paper results change
  nothing creation does, and an efficacy test of PAPER credit would measure zero by construction. The
  learner that does steer creation is the yield-driven focus (backtest finds per look).
- **Step 6, the ledger.** Addendum 1994 (5): the learning is measured with conviction, so that the
  two-month window can be lengthened or kept on evidence. The control is engineering's to design; any
  move of creation budget into a control arm is his (a new number in a decision path).

**What exists** (`tools/capability_inventory.py --check` on counterfactual, no-learning, control, shadow,
exploration, randomis).
- `adaptive_apex/prospecting/exploration_slice.py`: the RATIFIED sizing formula (Hussain 2026-09-04)
  `slice = N_FLOOR / (visits_per_day x phase_days x screen_reach)`, N_FLOOR = 384 attempts for a +-5-point
  read, inputs measured, *"Yield NEVER enters — results cannot steer their own sample size"*, refuse below
  floor. Its own CONSUMER_NOTE: *"the creation daemon draws no table sample"*. **A ratified, unbuilt
  sampling seam** (S5): the sizing exists, the draw does not.
- `focus_allocator.py`: SHADOW_SLICE = 0.10, one challenger a tick, comparator d (ruled 13089836).
- `learning_health._improving_trend`: the focus arms against their own earlier rate (Poisson lower limit,
  IMPROVING_ALPHA 0.00135, windows 14/28/56 days).
- `health/index_accuracy.py` (F20 / CL-1141): does a learner's index predict what happens next. An
  accuracy check, not a counterfactual.
- Nothing allocates any creation budget by a rule that the learner cannot move, and nothing logs a
  per-look assignment probability.

**Measured on our stores (derived from data).** `research/data/R-CL1652/m1.py`, read-only on the live
tree's `data/loop_state/bg_hunt_allocation.jsonl` and `data/prospecting/fabric_ledger.jsonl`, 2026-12-24;
output `research/data/R-CL1652/m1.out`.
- 692 allocation rows, 2026-09-18 to 2026-12-23: 467 `plan` rows (all with focus) and 225 `sweep_end`.
- **The newest plan: focus = equity@1d (share 0.341) and forex@1d (0.559); the other 13 arms 0.0077
  each** (the 10% shadow slice split 13 ways).
- **Cumulative: the focus arms 25 finds in 34,157 looks (7.3e-04 a look); the other 13 arms 0 finds in
  133,353 looks.** Only two focus sets were ever recorded, and the same two arms have been focus on every
  plan row. So the focus was CHOSEN by these finds and is then graded by them. That is the
  `_improving_trend` docstring's objection, measured.
- Fabric ledger: 134 SHADOW_CHALLENGE and 31 SHADOW_PROMOTION rows, 2026-09-02 to 2026-12-24.
- 8,627 distinct strategies carry a fabric hand_off LOOK. 49 strategies are on paper, and 10 of them
  carry one (R-CL1651-1 step 1). **About ten paper outcomes a quarter reach the end of the chain.**
- `router_credits.jsonl`: 1 row.

**Every option, broken alone on these stores.**
- **C0 — what runs** (`_improving_trend` and the fabric win share). Breaks: neither arm runs without the
  learner. Focus beats the residual arms whenever any find exists (25 to 0 here), and the self-control
  can only catch a stall. It cannot show that learning helps.
- **C1 — a randomised control slice.** A fixed share of creation looks is drawn uniformly at random over
  the cells, by a rule fixed a priori that no yield moves, with each look's assignment logged. Compared
  with the learned arm on finds per look, then judged passes per attempt, then paper outcome per
  hand-off. Breaks: (i) it costs looks. At 7.3e-04 finds a look, a slice of 10% of 167k looks finds
  about 0 to 12 in a quarter, depending on the cells' true rates, which is the quantity being measured;
  (ii) the paper leg is about ten outcomes a quarter for BOTH arms together, far too few for a
  comparison inside a year; (iii) it measures today's learner (yield focus), not paper credit, until a
  reader exists.
- **C2 — off-policy evaluation of the logs** (inverse-propensity weighting of what was done). Breaks:
  creation's allocation is deterministic shares with no per-look probability logged, and every non-focus
  arm has found nothing, so the estimate for any other policy rests on zero-find arms. No positivity
  without randomisation (step 2 to grade).
- **C3 — switchback: learning ON and OFF in alternating phases** (the allocation frozen at the phase
  start in OFF phases). Breaks: phases are 21 days and the find rate drifts (the docstring's "halved"),
  so time confounds the arms unless the alternation is randomised and long. Half the phases learn nothing.
- **C4 — a planted world, learner with and without credit** (`scripts/plant_strategies.py`, the health
  benchmark's plants). Breaks: it measures whether the mechanism CAN learn when the truth is known, not
  whether it does on our markets. It is a capability check, run in days, and it is the only option that
  can say anything about PAPER credit before a reader exists.

**Differential.** Gap candidates:
- (G1) **no arm runs without learning**, so no live comparison can be made;
- (G2) an arm exists but nothing grades it: the shadow is that arm and only its reading is wrong;
- (G3) a counterfactual exists in principle, but the outcome counts make every live test too slow, so
  the binding gap is the outcome RATE, not the control.

The evidence separates them. G2 fails on the code: the shadow slice is chosen as the residual of focus,
and the challenge compares two learned posteriors. G3 is real for the PAPER leg (about ten outcomes a
quarter) but not for the find leg (167k looks). G1 holds for both. So the gap is G1, with G3 as its
stated limit.

**Gap (R3).** Missing: an allocation of creation effort that no learned quantity moves, run beside the
learned one, with its assignment logged, and a pre-registered comparison of the two on outcomes. Today,
in its absence, the estate grades the learner against itself (a self-control that catches a stall) and
against the residual of its own choice (a shadow that loses by construction), and reports GREEN either way.

**Classification.** Moving creation looks into a control arm is a NEW NUMBER in a decision path (the
slice share) and changes what creation proposes. STOP: the slice is his to rule. The design, the planted
capability test (C4) and the power arithmetic are research and may be built unwired.

**Pre-mortem.** Assume the control was built and failed in a month: why? (a) The slice found nothing in
its first phase and the comparison read "learning works" from 25 to 0, which is C0's error again. (b) The
slice was drawn from the table's top rows (exploration_slice's rank-order draw), so it was not a
no-learning arm. (c) The paper leg was reported after one quarter at n = 10. (d) A learner that does
nothing measurable was called "not yet powered" forever. Each is a design requirement for step 3: a
uniform draw, a pre-registered minimum count before any read, a stated date by which a null is a finding.

## 2. Step 2 — graded sources on measuring a learner against a no-learning control (session A2, 2026-12-24)

**Four-step: step 2 of 4**

Read in full text: each arXiv PDF was downloaded and extracted locally with pypdf (job scratch; the PDFs
are not committed). Every quote below is string-checked by `research/data/R-CL1652/quote_check.py`,
output `research/data/R-CL1652/quote_check.out`, with each PDF's sha256 prefix: 20 of 20 FOUND. FOUND~
means the words were found with spacing removed, where pypdf joins words. A research leg found the
sources and drafted the quotes from ar5iv renderings. One drafted quote (S1, "but at the cost of
decreased data efficiency") is not in the PDF, so it is dropped.

| Grade | # | Source | Quote (location), depth | Bears on | Scope | Used |
|---|---|---|---|---|---|---|
| A | S1 | Li, Chu, Langford and Wang 2011, Unbiased offline evaluation of contextual-bandit-based news article recommendation algorithms, WSDM 2011, arXiv 1003.5956 | "the logging policy chose each arm at each time step uniformly at random" (s3); "each event is retained by this algorithm with probability exactly 1/K" (s3.1); "are therefore unbiased estimates of the respective quantities of the algorithm" (s3.1); full text | C2: replaying logs is unbiased only on a randomised log | Yahoo! front-page click logs with a uniform-random bucket; about K looks logged per look kept | yes |
| A | S2 | Strehl, Langford, Li and Kakade 2010, Learning from logged implicit exploration data, NeurIPS 2010, arXiv 1003.0120 | "may be deterministic" (s3, of the logging policy); "randomization in the algorithm for randomization in the world" (s3); "adequate support under" (s3.2, Theorem 3.2: only policies h with pi(h(x)\|x) > tau); "This problem is only worse when action b occurs zero times" (s1); full text | C2: a deterministic logger needs IID contexts, estimated propensities and support above tau | ad placement, IID contexts; not an allocator steered by its own results | yes |
| A | S3 | Bojinov, Simchi-Levi and Zhao 2023, Design and analysis of switchback experiments, Management Science 69(7):3759-3777, doi:10.1287/mnsc.2022.4583, arXiv 2009.00148 | "do not depend on future treatments" (s2.1, Assumption 1); "will be biased for the causal estimand" (s4.3, when the assumed carryover order p < m); full text | C3: a switchback must randomise the periods and bound carryover m; an understated m biases | ride-hailing pricing, 336 hourly periods, many outcomes a period; a learner's posterior carries over with no obvious m | yes |
| A | S4 | Johari, Koomen, Pekelis and Walsh 2022, Always valid inference: continuous monitoring of A/B tests, Operations Research 70(3), doi:10.1287/opre.2021.2135, arXiv 1512.04922 | "Type I error can easily increase fivefold" (s1); "well in excess of the nominal" (s1); "sacrifices some detection power" (s4); full text | peeking: a fixed-horizon test read repeatedly inflates false positives | web A/B tests at large n; the authors built it for Optimizely, a commercial testing platform (named in s1) | yes |
| A | S5 | Villar, Bowden and Wason 2015, Multi-armed bandit models for the optimal design of clinical trials: benefits and challenges, Statistical Science 30(2), doi:10.1214/14-STS504, arXiv 1507.08025 | "have the best performance in terms of ENS" (s5.1); "result in power values which are far below the required values" (s5.1); "index-based rules induce a negative bias in the treatment effect estimates of each arm" (s5.1); "one in every K patients is allocated to the control group" (s5.3); "achieves more than 80% power" (s5.3); full text | ARGUES THE OTHER WAY on welfare: adaptive allocation earns more successes; a protected control arm restores power | simulated Bernoulli trials, fixed patient count | yes |
| A | S6 | Russo, Van Roy, Kazerouni, Osband and Wen 2018, A tutorial on Thompson sampling, Foundations and Trends in Machine Learning, arXiv 1707.02038 | "can be quite wasteful even for the simple Bernoulli bandit problem" (ch1); "would allocate an equal number of experimental trials to each action" (ch2, of epsilon-greedy); "the agent should never stop exploring, since it needs to track changes as the system drifts" (s6.3); full text | ARGUES THE OTHER WAY: uniform exploration wastes effort; under drift, exploration never stops | regret, not measurement of a learner's effect | yes |
| - | S7 | Kohavi, Longbotham, Sommerfield and Henne 2009, Controlled experiments on the web: survey and practical guide, Data Mining and Knowledge Discovery 18(1) | not read: both author PDFs returned undecodable bytes to the fetch | (1) | - | NOT USED |

**Grades.** All six used sources are peer-reviewed (A). Replication was not checked in this run. S4's
authors built the method for a commercial platform (named). S5 rests on simulation.

**What the sources say, together.**
- **A no-learning control must be randomised, by design.** S1's unbiasedness rests on a uniform-random
  log, and S2 lets a deterministic log stand in only under IID contexts and support above tau. Our
  allocator is steered by its own results, and 13 arms with 0 finds in 133,353 looks give no support at
  which another policy could be scored (step 1). So C2 fails on the sources' own conditions.
- **A switchback is valid only with randomised periods and bounded carryover (S3).** The allocator's state
  (cumulative finds per arm) carries across every period, so m is unbounded unless OFF periods restart
  from a frozen state. C3 survives only in that form.
- **A protected control arm buys power at a welfare price (S5), and uniform exploration is wasteful
  (S6).** This is the argument against C1. S5's own answer is a FIXED share to control (one in K) inside
  an adaptive design, which is C1's shape. S6 adds that under drift the exploration never stops, so a
  standing slice is not waste against a drifting find rate (step 1's "halved").
- **A repeated read inflates false positives (S4).** Any reading schedule must be fixed in advance, or use
  an always-valid test.
- **No source covers counts like ours** (about 25 finds in 34,157 looks, about 10 paper outcomes a
  quarter). None of the six was established at tens of events. Unsourced: nothing read covers it.

**Reconciliation (code, vault, research).**
- **Code.** `hunt_allocation.focus_and_shadow`: *"MVT decides focus; the rest is the shadow set, rotated
  by the tick"*. The shadow is the set of arms BELOW the pool average, so it is the residual of the
  learner's choice. Neither S1 nor S2 would admit it as a control. `exploration_slice.py` holds the
  ratified sizing (N_FLOOR 384) but its draw is rank-order from the table's top rows. That is a draw
  the learner moves, so it is not S1's uniform log either. And `tier_budget.py` already runs a SEEDED
  SWITCHBACK for the tier split (R-CL48-1, addendum 764): *"half of each phase's sweeps, seeded, at
  50/35/15"*. It states its own power gap: *"at ~860 tries a quarter the switchback reads INCONCLUSIVE
  nearly always"*, and *"the two halves draw on one cell pool (interference a switchback does not
  cover, Bojinov et al. 2023)"*.
- **Vault and ledger.** Addendum 1994 rules the need. The exploration slice's formula is RATIFIED
  (2026-09-04), with *"Yield NEVER enters"*. The pre-registered shadow parameters
  (`data/prospecting/shadow_preregistration.md`) are a phase re-ruling if they change.
- **Why they disagree.** An **unbuilt intent**: the ratified exploration slice was meant to keep *"the
  cutover comparison ... measurable"*, and its draw was never built. A **stale document**:
  `analyze_fabric_learning` calls the shadow *"a random/shadow allocation"*, which it has not been since
  focus became MVT-chosen, as `_improving_trend`'s later docstring says. **No overturned assumption**:
  the literature agrees with the estate's own R-CL48-1 finding that a low-count switchback has little
  power.
- **So the reconciled picture.** The estate already has the two pieces S5's design needs: a ratified,
  yield-blind sizing rule, and a seeded-assignment precedent. What it lacks is a UNIFORM draw that no
  learned quantity moves, the logged probability of each look, and a comparison pre-registered with its
  counts and dates fixed. The tier switchback's measured power warns that the find leg may need
  quarters, and the paper leg years.

## 3. Step 3 — the options refined, and the recommendation (session A2, 2026-12-24)

**Four-step: step 3 of 4**

**Measured for this step (derived from data).** `research/data/R-CL1652/m2.py`, read-only on the live
tree's `data/loop_state/bg_progress.jsonl` through `exploration_slice.measured_throughput`, 2026-12-24;
output `research/data/R-CL1652/m2.out`: 3,456.7 visits a day over 71 stamped days, screen reach 0.0264.
**The ratified formula today gives a slice of 0.200**, a fifth of creation, at 21 phase days.

**The ratified formula is out of scope here (R4 step 3).** Its N_FLOOR = 384 is *"worst-case-variance
attempts for a +-5-point read"* of a yield measured at 0.567. Creation's find rate is 7.3e-04 a look
(step 1), so a 5-point read of it is meaningless. The control's size must come from the power to see a
difference in FINDS at our counts. Step 4 measures that. The formula is reused for what it is ratified
for (yield never enters the size), not for its figure.

**Refined with step 2.**
- **C0 (what runs)** stays, as the comparator that must be shown wrong. Step 4 plants it as the RED.
- **C2 (off-policy evaluation)** is dropped. It has no support at zero-find arms (S2), and it needs
  randomised logging (S1), which is C1 anyway.
- **C3 (switchback)** is carried only in its valid form: seeded randomised phases, OFF phases restarting
  from a frozen allocation (S3's bounded carryover). It is the alternative. It costs half the phases'
  learning, and the estate's own tier switchback reads INCONCLUSIVE at its pace.
- **C1 (randomised control slice)** is S5's protected-control shape inside an adaptive design. S6's
  drift point makes a standing slice useful, not waste.
- **C4 (planted world)** is kept as a separate leg. It is the only one that can test PAPER credit before
  a reader exists.

**Recommendation: D = C1 with a power-sized share, a fixed reading schedule, and C4 beside it.**
1. **The draw.** Each sweep, before the learner allocates, each creatable cell's look is assigned to
   CONTROL with probability c, by a seeded hash of (seed, tick ordinal, cell). That is tier_budget's
   precedent (*"a hash of (seed, phase, sweep pair), never a random draw"*), deterministic under S8.
   Control looks are spread UNIFORMLY over cells. No yield, index, credit or table rank moves the draw
   or c. Each look row carries its arm and c.
2. **The share c.** The smallest of {0.05, 0.10, 0.20} at which step 4's gate finds power >= 0.8 by
   phase 8 in the learning-helps world, at today's measured rates. If none reaches it, the finding is
   the c needed and how long it takes. c is a new number in a decision path, so it is HIS.
3. **The comparison.** Finds per look, learned against control: an exact conditional binomial test.
   Given k = finds in both arms, the learned arm's share of k is Binomial(k, n_L / (n_L + n_C)) under
   equal rates, one-sided. It is read at each phase boundary and nowhere else, with 0.05 spent over a
   fixed 8-phase horizon by Bonferroni (R-F07-2's precedent; S4's peeking). Three states: WORKS (equal
   rates rejected, learned higher), HARMS (rejected the other way), INCONCLUSIVE.
4. **The null is a finding.** At the horizon's end an INCONCLUSIVE reading is recorded as "learning not
   shown at n", with the counts. It is never "not yet powered" (pre-mortem (d)).
5. **The paper leg.** Each strategy carries its arm to paper. Its outcome is compared only once each arm
   holds a pre-registered count. At about ten paper outcomes a quarter and c of them in control, that is
   years. Stated now, with its date, so nobody reads it early (pre-mortem (c)).
6. **C4, the planted leg.** The shipped allocator on planted worlds, credit ON against a frozen twin, with
   shuffled credit as its RED. It runs in days. It tests whether the mechanism CAN learn, never whether
   it does on our markets.

**What Hussain is asked.** "Set aside a share c of creation's looks (step 4's figure) drawn at random
over all cells, so that every phase we can say whether learning finds more than not learning, with a
dated verdict and no early reads?" Beside it: C3's switchback (no budget share, half the phases unlearned,
measured power) and C0 as it stands (cannot show learning).

**Break-test of the recommendation (step 14's seven).**
- **Reused holdout:** none. Control looks are fresh draws each sweep; the learner never reads their
  finds (they are its counterfactual, not its evidence). Stated as a design rule.
- **Hindsight labels:** none. c, the horizon and the alpha are fixed before any control look.
- **Small N per cell:** the binding limit (step 2: no source covers our counts). The test is exact
  conditional, not asymptotic, and step 4 measures its power.
- **Uncounted trials:** the reading is one pre-registered test over 8 looks, Bonferroni-spent. Re-ruling c
  after a read is a new KC4 trial.
- **Cost differences:** a control look costs what a learned look costs. Its price is the finds the learner
  would have made, which step 4 measures.
- **A settled ruling it re-opens:** the ratified exploration slice (2026-09-04). D keeps its rule (yield
  never sizes the sample) and departs from its figure, out of scope (above). The pre-registered shadow
  (SHADOW_SLICE 0.10) is untouched: control looks come out before the learner allocates. Both stated
  for his ruling.
- **An existing module it duplicates:** none. It reuses tier_budget's seeded-hash idea, exploration_slice's
  measured throughput and the R-F07-2 alpha spend, and adds only the uniform draw, the logged arm and
  the conditional test.

## 4. Step 4 — pre-registration, committed alone before the module, the gate and any run (session A2, 2026-12-24)

**Four-step: step 4 of 4 (pre-registration)**

**The pace it is sized on (derived from data).** `research/data/R-CL1652/m1.py`'s growth line (m1.out),
between the first and newest plan rows (2026-09-18 to 2026-12-23, 96 days): 59,620 new looks and 13 new
finds. All 13 were on the two focus arms (27,087 looks, 4.8e-04 a look); the other 13 arms took 32,533
looks and found 0. **Per 21-day phase: about 13,040 looks and 2.8 finds.**

**What is built first, unwired.** `adaptive_apex/health/learning_control.py`: pure functions for the
seeded control draw (a sha256 hash of seed, tick ordinal and cell, compared with c), the one-sided exact
conditional binomial p-value for each direction, and the three-state verdict under a Bonferroni spend of
0.05 over 8 phase reads. Nothing on the sweep's path calls it.

**Gate:** `scripts/mc_r_cl1652_1_control.py`, committed after this section and before any scored run.
Same path: `learning_control` (draw, test, verdict) and `hunt_allocation.focus_and_shadow` (the learner's
focus, MVT, with the shadow rotated by tick).

**World (grade E unless marked D).**
- 15 arms. 13,040 looks a phase (D, above), 8 phases. Finds per look are Bernoulli at each arm's rate.
- **W+ (learning can help):** 2 arms at 4.8e-04 (D), 13 at 0 (D: 0 in 32,533).
- **W+lo:** as W+, but the 13 at 3.1e-05, one find in 32,533 (E: a nonzero floor, so the zero is not
  assumed).
- **W0 (learning cannot help):** all 15 at the pooled 2.18e-04 (D: 13 in 59,620).
- **Wd (drift):** W+, with the two good arms' rate halved from phase 5 (E: the docstring's "halved").
- **The learner.** Each phase it reads only its OWN looks' cumulative finds per arm (control finds are
  never its evidence), takes focus and shadow from `focus_and_shadow`, and splits its looks: 0.90 equally
  over focus and 0.10 equally over shadow (`SHADOW_SLICE`). Where every arm is focus (no find yet), it
  splits equally. Phase 1 starts with no finds.
- **The control (D).** A share c of each phase's looks, before the learner, spread equally over the 15
  arms, assigned by the shipped draw.

**Settings.** c in {0.05, 0.10, 0.20}. 200 replicate worlds per world, c and seed.

**Metrics, per world, c and seed.**
- **P_W4, P_W8:** share of replicates read WORKS by phase 4 and by phase 8.
- **P_H:** share ever read HARMS.
- **Cost:** mean finds per phase lost against the same world with c = 0, the learner alone.

**Criteria, fixed now.**
- **(a) No false learning:** under W0, D's P_W8 <= 0.05 at every c on every seed.
- **(b) The share:** the recommended c is the smallest with P_W8 >= 0.80 in W+ on every seed. If no c
  reaches it, D is not recommended at a phase-8 horizon, and the finding is each c's P_W8 and the phase
  at which the best c would reach 0.80 if the horizon were longer (extrapolated, stated as such).
- **(c) Reported, no bar:** W+lo and Wd at each c, P_H in every world.
- Thresholds are a priori (grade E): 0.05 and 0.80 are the conventional alpha and power, and S5 uses
  80% power.

**RED.** `--plant-c0`: the reading is C0, the focus arms' cumulative finds per look against the shadow
arms' (all the learner's own looks, the arms named by the newest focus), with the same exact test and
spend. Under W0, its P_W8 must exceed 0.05 on at least one seed, so (a) fails for C0.

**Not run, counted.** C3 (switchback) and C4 (planted credit) are not simulated in this gate. C3's power
at our pace is the estate's measured R-CL48-1 gap (step 2). C4 needs a credit reader, which does not
exist yet.

**Seeds.** Fixed: 1652 and 2026. Fresh: the run day as YYYYMMDD.

## 5. Step 4 results (session A2, 2026-12-24)

The results are read against pre-registration b18288d0 (section 4). The module is
`adaptive_apex/health/learning_control.py` (afe7f03c, unwired); the gate is
`scripts/mc_r_cl1652_1_control.py` (deb94dc8, committed alone), run on seeds 1652, 2026 and 20261224.
Before the scored runs, one crash-only smoke on unregistered seed 0 printed two replicate tuples, which
were seen (stated in the gate's commit).

Records:
- `artifacts/R-CL1652-1/gate_healthy.json`: PASS on (a); `recommended_c` none.
- `artifacts/R-CL1652-1/gate_red_c0.json`: RED-AS-EXPECTED.

Each cell gives P_W8 (share of 200 replicates read WORKS by phase 8) / P_H (any HARMS) / cost (finds a
phase given up against the learner alone). "alone" is the learner's finds a phase with no control.

| seed | world | alone | c 0.05: P_W8 / P_H / cost | c 0.10 | c 0.20 |
|---|---|---|---|---|---|
| 1652 | W+ | 4.59 | 0.000 / 0.000 / 0.20 | 0.030 / 0.000 / 0.42 | 0.345 / 0.000 / 1.13 |
| 1652 | W+lo | 4.09 | 0.000 / 0.005 / 0.20 | 0.005 / 0.005 / 0.54 | 0.205 / 0.005 / 0.92 |
| 1652 | W0 | 2.83 | 0.000 / 0.005 / 0.14 | 0.000 / 0.025 / 0.34 | 0.000 / 0.010 / 0.51 |
| 1652 | Wd | 3.17 | 0.000 / 0.000 / 0.12 | 0.000 / 0.000 / 0.26 | 0.155 / 0.000 / 0.68 |
| 2026 | W+ | 4.47 | 0.000 / 0.000 / 0.22 | 0.010 / 0.005 / 0.33 | 0.395 / 0.005 / 0.97 |
| 2026 | W+lo | 4.11 | 0.000 / 0.010 / 0.29 | 0.020 / 0.005 / 0.45 | 0.230 / 0.000 / 1.04 |
| 2026 | W0 | 2.84 | 0.000 / 0.020 / 0.15 | 0.000 / 0.020 / 0.35 | 0.005 / 0.010 / 0.57 |
| 2026 | Wd | 3.09 | 0.000 / 0.005 / 0.10 | 0.000 / 0.000 / 0.34 | 0.160 / 0.005 / 0.65 |
| 20261224 | W+ | 4.48 | 0.000 / 0.000 / 0.20 | 0.010 / 0.000 / 0.37 | 0.390 / 0.005 / 0.95 |
| 20261224 | W+lo | 4.26 | 0.000 / 0.005 / 0.33 | 0.005 / 0.005 / 0.58 | 0.250 / 0.010 / 1.07 |
| 20261224 | W0 | 2.81 | 0.000 / 0.020 / 0.04 | 0.000 / 0.005 / 0.31 | 0.005 / 0.010 / 0.48 |
| 20261224 | Wd | 3.20 | 0.000 / 0.000 / 0.31 | 0.000 / 0.000 / 0.40 | 0.165 / 0.000 / 0.65 |

**Criteria.**
- **(a) PASS, every c, every seed.** Under W0, D's P_W8 is 0.000 to 0.005. The control never reads
  learning that is not there.
- **(b) NOT MET.** No c reaches P_W8 >= 0.80 in W+ by phase 8. At c = 0.05 it is 0.000; at 0.10, 0.010 to
  0.030; at 0.20, 0.345 to 0.395. **So D is not recommended at a phase-8 horizon.**
- **The extrapolation (pre-registered as stated, analytic, NOT simulated):** `research/data/R-CL1652/extrap.py`
  (output `extrap.out`), at c = 0.20 in W+, with the gate's learned rate of 3.463 finds a phase, a single
  read at phase n at the same 0.05 / 8 spend. It UNDERSTATES the gate (0.306 at phase 8 against the
  gate's 0.345 to 0.395):

```
phase  4: approx power 0.008
phase  6: approx power 0.130
phase  8: approx power 0.306
phase 10: approx power 0.461
phase 12: approx power 0.600
phase 14: approx power 0.716
phase 16: approx power 0.805
phase 18: approx power 0.872
phase 20: approx power 0.919
phase 22: approx power 0.950
phase 24: approx power 0.969
```

  **c = 0.20 reaches about 0.80 at phase 16, about 336 days (eleven months), at a cost of 0.95 to 1.13
  finds a phase out of 4.47 to 4.60 (about a fifth).** A 16-phase horizon would spend 0.05 over 16 reads,
  so the real figure is somewhat later. That horizon is a new design and would need its own registration
  and run (a counted trial).
- **(c) Reported.** Wd (the edge halves at phase 5): c = 0.20 P_W8 0.155 to 0.165. W+lo: 0.205 to 0.250.
  P_H is at most 0.025 in every world, which is inside the two-sided spend.
- **RED: caught on every seed.** C0's own reading falsely reads WORKS under W0 in 0.125 to 0.245 of
  replicates. (a) fails on all three seeds:

| seed | world | alone | c 0.05: P_W8 / P_H / cost | c 0.10 | c 0.20 |
|---|---|---|---|---|---|
| 1652 | W+ | 4.59 | 0.990 / 0.000 / 0.20 | 0.995 / 0.000 / 0.42 | 0.955 / 0.000 / 1.13 |
| 1652 | W+lo | 4.09 | 0.885 / 0.000 / 0.20 | 0.875 / 0.000 / 0.54 | 0.815 / 0.000 / 0.92 |
| 1652 | W0 | 2.83 | 0.160 / 0.000 / 0.14 | 0.185 / 0.000 / 0.34 | 0.140 / 0.000 / 0.51 |
| 1652 | Wd | 3.17 | 0.940 / 0.000 / 0.12 | 0.925 / 0.000 / 0.26 | 0.825 / 0.000 / 0.68 |
| 2026 | W+ | 4.47 | 1.000 / 0.000 / 0.22 | 0.985 / 0.000 / 0.33 | 0.975 / 0.000 / 0.97 |
| 2026 | W+lo | 4.11 | 0.870 / 0.000 / 0.29 | 0.870 / 0.000 / 0.45 | 0.830 / 0.000 / 1.04 |
| 2026 | W0 | 2.84 | 0.195 / 0.000 / 0.15 | 0.185 / 0.000 / 0.35 | 0.125 / 0.000 / 0.57 |
| 2026 | Wd | 3.09 | 0.930 / 0.000 / 0.10 | 0.870 / 0.000 / 0.34 | 0.820 / 0.000 / 0.65 |
| 20261224 | W+ | 4.48 | 0.980 / 0.000 / 0.20 | 1.000 / 0.000 / 0.37 | 0.990 / 0.000 / 0.95 |
| 20261224 | W+lo | 4.26 | 0.910 / 0.000 / 0.33 | 0.880 / 0.000 / 0.58 | 0.855 / 0.000 / 1.07 |
| 20261224 | W0 | 2.81 | 0.245 / 0.000 / 0.04 | 0.225 / 0.000 / 0.31 | 0.125 / 0.000 / 0.48 |
| 20261224 | Wd | 3.20 | 0.945 / 0.000 / 0.31 | 0.905 / 0.000 / 0.40 | 0.860 / 0.000 / 0.65 |

**What the result says.**
- **Today's reading cannot be trusted in either direction.** C0 reads WORKS in 0.955 to 1.000 of W+
  replicates by phase 8. It looks powerful because it is biased: it reads WORKS in up to a quarter of
  worlds where learning cannot help. Its GREEN today is not evidence.
- **An honest control is slow at our pace.** About 2.8 finds a phase is the binding quantity, as matured
  outcomes per group were for CL-1137. At 20% of looks the control needs about eleven months to say
  "learning works" with 80% power, in a world where it truly does (W+ is our own measured contrast:
  25 finds to 0).
- **The paper leg is slower still.** About ten paper outcomes a quarter for both arms together
  (section 3 (5)). No live test of PAPER credit can conclude inside a year at any c.
- **No source covered counts like ours (step 2), and the gate measured why.** The control's power is set
  by the finds it can see, not by its design.

**The ask, with its measured cost.** Three ways, for his ruling.
1. **A live control at c = 0.20 for 16 phases** (a new registration and gate run first). Cost: about a
   fifth of finds for about eleven months. Gain: a dated WORKS / HARMS / "not shown" verdict on the
   yield learner, with no false learning (a).
2. **No live control. Build C4, the planted leg, now.** No budget. It says whether the mechanism CAN
   learn, including from paper credit once CL-1651's design is wired, never whether it does on our
   markets.
3. **Both: C4 now, and the live control at a smaller c over a longer horizon**, registered and gated
   first.

**Recommendation: 3, with C4 built first.** His words (addendum 1994) make conviction ESSENTIAL. C4 is
the only leg that can say anything about PAPER credit, which the live control cannot reach inside a
year. And the live control is the only leg that measures our markets. Its size and horizon are his,
with option 1's figures as the measured anchor. **In any case, H32's current GREEN should be read as
unmeasured** (the RED shows it can be false). That is a health-report change, not a creation change, and
it is engineering's to make under addendum 1994. It is offered here, not done.

## 6. The ruled build: how the 65/35 control is wired (session A2, 2026-12-24)

**Ruling.** Ledger addendum 2039, Hussain, 2026-12-24: *"the learning group should get 65% and non learning
should get 35% and we monitor the prformance on weekly basis and change tiers based on analysis"*. So
c = 0.35 is his number, chosen a priori by him as "a level playing field". Built: the live control, a
weekly report, and C4. NOT built, and back to him: the weekly tier-change rule, and what "expectation"
means numerically.

**What the code showed, and how it changes section 3 (1).** The sweep (`scripts/loop_background.py`,
the defer gate `_run_by_arm >= _cap_by_arm`) walks cells in the queue's order, and that order is
learned (the targeting table, the stage head's draw). Section 3 (1)'s per-cell hash was meant to be
"spread UNIFORMLY over cells". If control looks were admitted in walk order until a control budget runs
out, the learned order would choose which control cells run. So:
1. **Budget.** Each sweep, the day's remaining budget B (what `build_plan` water-fills today) is split
   into a control budget round(0.35 B) and a learner budget of the rest. The learner water-fills its
   65% exactly as today: focus arms by index, plus SHADOW_SLICE 0.10 of ITS share (that rule is kept).
2. **The draw.** A walked cell is a CONTROL look when
   `learning_control.control_uniform(seed, tick, base) < p`, where base is the cell key without its data
   date (`sym|effect|@interval`) and p = min(1, 0.35 B / N). N is the number of queued creatable cells
   this sweep (the sum of `cells_by_arm`). So each cell is chosen with the same probability wherever
   it sits in the walk, and about 0.35 B are expected. Control looks bypass the arm and tier caps,
   which are the learner's, and stop at the control budget. A designated cell that the budget refused
   is COUNTED on the plan (`control.truncated`): a non-zero count says the walk order touched the sample.
3. **Tagging.** Every progress row a control look writes carries `control: {"arm": "control", "c": 0.35,
   "p": p, "seed": ..., "tick": ...}`. A learned look carries `"arm": "learned"`. A row before the
   wiring carries neither, and the report counts it as neither.
4. **The learner never reads a control look** (section 3's break-test rule). `hunt_allocation.fold_arms`
   skips rows tagged control, so the arm indices, focus and budget are the learner's own evidence. Other
   readers of the progress store (presence, family prior, fabric index) are NOT changed. That is stated
   as a limit: they may learn from control finds, which helps the learned arm and cannot bias the control,
   because the control's draw reads none of them.
5. **Weekly report** (`learning_control.weekly_report`): per ISO week and cumulative since the wiring,
   looks and finds in each arm, finds per 1,000 looks, and the exact conditional one-sided p in each
   direction. **It states no verdict and moves nothing.** Until Hussain rules the tier rule, a weekly
   p is a number with no decision attached, and the report says so in its own text. Peeking at an
   unsequential test inflates false positives (Johari et al. 2022, step 2).
6. **C4, the planted world.** The shipped `build_plan` drives a planted world of arms with known find
   rates, for 16 phases, credit ON against a twin whose allocation is frozen at phase 0. The RED twin
   shuffles credit across arms. The pass is that credit ON finds more than the frozen twin in the
   world where yields differ, and no more than chance in the world where they are equal. It spends no
   real looks.

**The open half, designed for his ruling (not decided here).** The tier rule must be sequential, so that
weekly reads at about one find a week cannot move the split on noise. The candidate is an
alpha-spending boundary over a fixed number of weekly reads (Bonferroni, as section 3, or an
always-valid mixture test, Johari 2022). Each tier move needs WORKS for "less control" and HARMS for
"more control"; INCONCLUSIVE keeps the split. "Expectation" is the minimum learned/control ratio of find
rates he would call working. It goes to him through the assistant as a four-step ask before any tier
moves.

**Break-test (step 14's seven).** Reused holdout: none, control draws are fresh each sweep. Hindsight
labels: none; c, p's formula and the seed are fixed before any control look. Small N per cell: about one
find a week, the binding limit; that is why the report decides nothing. Uncounted trials: one live
control, and the tier rule is not yet run. Cost differences: a control look costs a learned look, and
the price is the learner's finds forgone, which is what he ruled to pay. A settled ruling it re-opens:
the ratified shadow slice is kept inside the learner's share; the 2026-09-04 exploration slice formula
is untouched. An existing module it duplicates: none; it extends `learning_control` and `build_plan`.

*Dated note, 2026-12-24 (session A2, R-CL1652-2 step 1, research/R-CL1652-2-weekly-tier-rule.md):* the pace
behind section 5's power figures (about 3.5 learned finds a 21-day phase) describes a burst that ended in
early October. 23 of the 25 finds on record date from 2026-08-28 to 2026-10-02 by their cell keys. Over
the 9 full weeks W43 to W51 the live store holds 0.222 finds a week (2 in 9 weeks;
`research/data/R-CL1652-2/m1.out`), about a fifth of that pace. Section 5's times to power are
therefore optimistic for today by about that factor. The figures above are left as they were run.
