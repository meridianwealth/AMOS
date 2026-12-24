# R-CL1305 / R-CL1306: the step-down SPA and an empirical-Bayes reading of the week (F301-MULTIPLE-TESTING-DEPTH)

Session A6, 2026-12-24. Tree `C:/dev/AdaptiveApex/wt-A6`, built on 7e43aa17. Rows CL-1305 and CL-1306,
dispatched from batch B-2026-12-24a.

**Four-step: step 3 of 4**

*(Dated note, 2026-12-24, A6: the declaration above is superseded; the gates ran, and section 10 carries the results and the Agreement line, so the note conforms.)*

## 1. Route (R4)

**CL-1305, the claim with its file and quote.** `adaptive_apex/research/hansen_spa.py`, `CandidateSPAResult`'s
docstring: *"the candidate's own studentised mean is compared with the bootstrapped maximum over the whole
pool. This is the first step of the stepwise SPA of Hsu, Hsu & Kuan (2010)"*. `cross_rule_door.py` line 119,
`CROSS_RULE_POLICY = POLICY_GATE`, decides on that first step alone.
Step 1 (our own data) answered: the judged stores carry the door's record on every row
(`kc4_cross_rule`). Measured on this tree's live store (section 4): **1,401 of the 1,462 FAILED cross-rule
verdicts had a model in the pool stronger than the candidate** (`global_statistic > candidate_statistic`),
which is exactly the case a step-down re-tests and a single step does not. Step 2 (docstring): the module
names itself the FIRST step, so the absence of later steps is declared, not hidden. Step 3 (provenance and
scope): R-KILL-1..4 rule SPA, the level and the bootstrap; R-F08-2 (addendum 715) ratifies GATE as a stated
cost choice on the single step; `research/R-CL697-sample-size-and-basket.md` R-5 considered and did NOT take
the Romano-Wolf step-down *"it gains power, not validity ... and the single-step door is ratified"*. Clause (c):
that declared choice explains why no step-down DECIDES; it says nothing about how many real edges the single
step loses on our pools, which nothing measures. The defect claim survives as a missing READING, not as a
wrong decision.

**CL-1306, the claim with its file and quote.** `adaptive_apex/research/batch_control.py` line 85,
`PROCEDURE = "BHY (Benjamini & Yekutieli 2001, Thm 1.3), q 0.05, weekly"`: every selection statistic is
frequentist and per-candidate. Step 1 answered: `bg_batch_control.jsonl` holds the week 2026-W51 record,
**m 43, promoted 0**, and the same week's door_p values read a Storey pi0 of 0.42 at lambda 0.5, about 25
non-null rows of 43 (section 4). Step 4 (who consumes): the week record is read by the reports and the
holdout discipline; nothing reads a power or missed-discovery figure because none exists. Clause (c) again:
BHY's declared level bounds false discoveries and says nothing about the misses.

## 2. Check what exists (S3)

`tools/capability_inventory.py --check`: `stepm`, `step-down`, `stepwise spa`, `romano wolf`,
`false discovery`: no module. `empirical bayes`: only `scripts/mc_prior_update.py` (prior updates for tier
evidence, not performance evaluation). `shrinkage`: 15 modules, all prospecting, budget or sizing
(`creation_feedback.TIER_SHRINKAGE`, `evidence_sizing`, `attention_index`), none on a judged row's
selection statistic. `bayesian`: `attention_index`, `evidence_sizing`, `mc_tier_floor`, none on selection.
Read before building: `hansen_spa.spa_candidate_test` (the one bootstrap this build extends, not copies),
`look_ledger.phase_end_control` (BHY), `batch_control.close_week` and `week_tail` (the week record this
build adds a reading to).

## 3. Differential

- **(D1) the masking gap**: a weaker real rule fails only because a stronger one shares its pool. Separated
  by: the FAILED verdicts whose argmax is another model (measured 1,401 of 1,462) and, in simulation, a
  rejection rate of the second edge that the step-down raises at the same family-wise error.
- **(D2) the power is lost elsewhere**: the door's weighted-Bonferroni split for unseen and earlier looks,
  not the single step, is what costs power. Separated by: the step-down leaves the level split unchanged, so
  if the step-down p rarely falls under the level where the single step did not, the loss is D2's. This
  build records both so the store can tell them apart.
- **(D3, CL-1306) the week discards nothing real**: BHY refuses everything because there is nothing to find.
  Separated by: pi0 near 1 (D3) against pi0 well below 1 with zero promotions (the row's claim). W51 reads
  0.42 with 0 promoted; W48 reads 0.94. The weeks disagree, so a standing reading is what is owed.

## 4. Gap (R3), and the measurement on our stores

**Measured on this tree** (derived from data: `data/loop_state/bg_failures.jsonl` 7,163 rows and
`bg_passes.jsonl` 57 rows of the live tree, read 2026-12-24 17:15Z, script kept at
`research/data/R-CL1305/measure_stores.py`): cross-rule records 1,538 (1,462 FAILED, 76 PASSED, all GATE);
FAILED with a stronger model in the pool 1,401; FAILED with p_candidate within 2x the level 54, within 4x 150.
Per judged week (door_p, Storey lambda 0.5): W47 m 116 pi0 0.76; W48 m 87 pi0 0.94; W49 m 52 pi0 0.92;
W50 m 55 pi0 0.76; W51 m 43 pi0 0.42 (closed: 0 promoted); W52 m 3.

**The gap, CL-1305:** no step-down. What the system does in its absence: a candidate refused under a
stronger pool member is never re-tested against the pool without it, and no record says whether it would
have cleared. **The gap, CL-1306:** no estimate of what the week's control discards and no shrinkage of a
candidate's evidence toward its family's. In its absence a week that promotes 0 of 43 reads the same as a
week with nothing to find.

**What the mechanism does that the check does not require (R3):** the row asks for a step-down and an EB
reading. The build also (i) proves `p_stepdown <= p_candidate` and step 1 equal to `p_global` on the SAME
draws, so the reading cannot drift from the ruled door; (ii) records the candidate's step-down p on every
door verdict whether or not it would change anything, so the forward store can measure D1 against D2;
(iii) marks the EB reading UNMEASURED where door_p's calibration is unmeasured (R4 (c)), never a number.

## 5. Classification

Neither row changes a decision. The step-down p is RECORDED on the door verdict and `apply` is untouched;
the EB reading is RECORDED on the week record and BHY decides as before. No money, no venue order, no
universe or compliance change, no §51/§46.3 amendment, no append-only rewrite, no external send, no new
number in a decision path. Two NEW NUMBERS appear in READINGS (lambda 0.5, the EB call cut 0.95), each with
its basis below. **Whether the step-down should DECIDE** re-opens R-F08-2 and R-CL697 R-5 and is a ruling:
R-CL1305-1, PROVISIONAL, recommendation "record only, re-read after 8 closed weeks", routed to
amos-assistant. **Whether a missed-discovery reading should move BHY's q** re-opens f5c169cc: R-CL1306-1,
same route, recommendation "record only".

## 6. Pre-mortem

Assume this failed in a month. (1) The step-down p was computed on different draws from the door's and a
reader compared two numbers from two bootstraps: closed by computing both from one bootstrap matrix, pinned
by a test. (2) The EB reading was read as a measurement where door_p's body is uncalibrated: closed by the
reading's own UNMEASURED marking and its stated scope. (3) The door got slower: the step-down reuses the
draws, adding O(B k^2) numpy work, not a second bootstrap. (4) A test pinned the week record's keys exactly:
checked by running the batch-control and cross-rule test files before and after. (5) A reader read pi0 as
"25 strategies were real": the reading says it is an estimate with its m and lambda, and the gate measures
its bias on planted worlds.

## 7. Research, graded

| Grade | Source | Read | What it says (quote) | Scope |
|---|---|---|---|---|
| A | Romano & Wolf (2005), *Econometrica* 73(4), "Stepwise multiple testing as formalized data snooping"; WP 712 (2003) | FULL TEXT (scratchpad 2026-12-10, register row CL-1305; WP p.8 quoted in R-CL697) | p.22-23: the stepwise method is *"more powerful without sacrificing the asymptotic control of the FWE"*; WP p.8 of the single step: *"it does not attempt to identify all strategies that do."* | FWE, asymptotic, studentised; the max over the remaining set at each step |
| A (contrary for CL-1305) | the estate's own R-CL697 R-5 reading of the same paper | FULL TEXT (R-CL697 §step 2) | *"the objection is to POWER, not validity. It moves no reading here."* | the step-down buys power only; the ratified door is valid without it |
| A | Jensen, Kelly & Pedersen (2023), *J. Finance* 78(5) (Kelly and Pedersen at AQR, which sells funds) | FULL TEXT (R-CL1080 step 2; register row CL-1306) | p.37: *"the BY decision rule is too conservative"*; factors it rejected earned 0.35%/month out of sample (t 5.1). p.31: *"in-sample alphas contain something 'real'"* | factors, hierarchical Bayes over 153 factors, gross |
| A (contrary for CL-1306) | Harvey & Liu (2015), *JPM*, "Backtesting" | FULL TEXT (R-CL1080) | p.12: *"the multiple testing haircut is nonlinear. The highest Sharpe ratios are only moderately penalized, while the marginal Sharpe ratios are heavily penalized."* | A normal-normal EB shrinks LINEARLY in z; the haircut says marginal rules deserve more. The EB reading is therefore a reading, not a haircut, and its calls are gated on planted worlds |
| A | Harvey & Liu (2020), *J. Finance*, "False (and missed) discoveries in financial economics" | FULL TEXT (scratchpad 2026-12-10, register row CL-1306) | p.25: traditional corrections *"underreject when the null hypothesis is false"* | weigh missed discoveries; motivates the missed-edge reading |
| E | Storey (2002) pi0 at lambda 0.5; Hsu, Hsu & Kuan (2010) stepwise SPA's recentring | NOT USED (not fetched in full this session; asked of Hussain through amos-assistant per addendum 1833) | none | carry no weight; the gate below measures what this build relies on |

**What the sources settle and what they leave.** A: a step-down keeps FWE control and gains power (Romano
and Wolf); strict multiplicity control misses real effects (JKP; Harvey and Liu 2020). Against: the gain is
power only (R-5) and the right haircut is nonlinear (Harvey and Liu 2015). Neither is settled for OUR door by
the sources: our pools are correlated rule grids on one instrument at R-KILL-4's bootstrap, so section 9's
gate measures both claims on worlds of that shape.

## 8. Reconciliation

Code (what runs): the door's single step decides; BHY decides the week. Vault and ledger (what was ruled):
R-KILL-1..4, R-F08-2 GATE as a stated cost choice, f5c169cc BHY q 0.05; R-CL697 R-5 declined the step-down
AS A DECISION. Research (what is known): step-down is valid and more powerful; corrections miss real edges.
They disagree on nothing about validity. They disagree on whether the missed edges should move a decision,
and **why**: an unbuilt intent (the module names itself "the first step", and no later step or missed-edge
reading was ever built), not a stale document or an overturned assumption. The reconciled picture: build the
readings, leave the decisions ruled, and let the forward store answer the cost question R-F08-2 priced on
simulation alone.

## 9. Pre-registration (committed alone, before the gates and any run)

**Simulation leg:** scripts/mc_cl1305_stepdown.py

Gate 1, `scripts/mc_cl1305_stepdown.py`, on the SHIPPED `hansen_spa.spa_stepdown_test` and
`spa_candidate_test`. Worlds: k models in {4, 12} on one instrument, T 250, daily sigma 1%, common factor
correlation 0.5; edges as annualised Sharpe: E0 all null (with one quarter of the models at Sharpe -1, to
exercise the recentring); E1 one edge at 3.0; E2 one at 3.5 and one at 2.0; E3 three at 2.0. Block 5,
B 400, alpha 0.05, 300 replicates per world per seed; seeds 1305 (fixed) and the run day (fresh).
Criteria, each on both seeds:
- (a) FWE: in every world the share of replicates in which the step-down rejects ANY null model is at most
  0.05 + 2 se (se = sqrt(0.05 x 0.95 / 300)).
- (b) power: in E2 and E3 the mean share of real edges the step-down rejects is at least the single step's,
  and exceeds it by at least 0.02 in E2 or E3 at k 12 (materiality chosen a priori: one edge in fifty).
- (c) the invariants on every replicate: each model's step-down p <= its single-step p; step 1's p equals
  `spa_candidate_test`'s `p_global` on the same draws.
- RED plant `--plant-marginal`: each model tested at its OWN bootstrap p, no maximum. It MUST breach (a) in
  E0 at k 12. GREEN twin: the shipped step-down on the same worlds and draws.

Gate 2, `scripts/mc_cl1306_eb_reading.py`, on the SHIPPED `eb_evaluation.missed_reading` and `eb_shrink`.
Worlds: m in {40, 120} rows in 3 families, non-null share pi1 in {0, 0.1, 0.3}, non-null z mean mu in
{2, 3}, z ~ N(mu, 1), p = 1 - Phi(z); BHY at q 0.05 decides; 2,000 replicates per world per seed; seeds
1306 and the run day. Criteria on both seeds:
- (a) missed-edge bias: |mean(estimated missed - true missed)| <= max(1, 0.25 x m x pi1) in every world
  (0.25 and 1 chosen a priori: a quarter of the true edges, and one row where there are none).
- (b) EB calls: in every world where the mean number of rows with posterior P(theta > 0) >= 0.95 is at
  least 1, the share of those calls on true nulls is at most 0.10 (chosen a priori: twice the week's q).
- RED plant `--plant-refused-as-missed`: every refused row counted as missed (m - R); MUST breach (a) at
  pi1 0, m 120. RED plant `--plant-no-shrink`: calls at raw z >= 1.645; MUST breach (b) at pi1 0.1, m 120.
  GREEN twin: the shipped readings on the same worlds.

A breach of a GREEN criterion is the finding (R3): it is recorded and the reading it gates is not wired.

RULINGS: none yet. R-CL1305-1 and R-CL1306-1 are raised in section 5 as PROVISIONAL, record only.

## 10. Results (session A6, 2026-12-24) — BOTH GATES RED ON THEIR GREEN CRITERIA; NOTHING IS WIRED

Runs kept: `research/data/R-CL1305/gate1_run.txt`, `gate1_plant_run.txt`, `gate2_run.txt`,
`gate2_plant_refused.txt`, `gate2_plant_noshrink.txt`; records under `artifacts/R-CL1305/`. Seeds 1305 /
1306 (fixed) and 20261224 (fresh). Plants on HEAD: `research/data/R-CL1305/plants_on_head.txt` (the plant
file fails to import on HEAD: no step-down and no EB module existed).

**Gate 1, the step-down (CL-1305).** (c) the invariants held on every replicate of both seeds
(p_stepdown <= p_single; step 1 = the global p). The RED plant breached as registered: own-p testing gave
FWE 0.77 / 0.78 in E0 at k 12. **(a) FAILED on the fixed seed**: FWE 0.077 in k12 E1 and E2 against the
bound 0.075; the RULED single step read 0.073 in the same worlds, so most of the excess is the bootstrap's
own finite-sample liberality at T 250 and B 400, which the ruled door shares (not a defect claim: at
R-KILL-4's B 10,000 it is UNMEASURED, R4 (c)). The fresh seed held (a). **(b) FAILED on both seeds**:
the step-down's power gain was 0.02 to 0.05 at k 4 and at most 0.009 at k 12, below the registered 0.02.

**Gate 2, the EB reading (CL-1306).** Both RED plants breached as registered. **(a) FAILED**: with no real
edge the missed-edge estimate read 2.4 to 2.5 rows at m 40 and 4.1 to 4.4 at m 120 (bound 1): the floors
min(1, pi0) and max(0, missed) leave only upward noise. **(b) FAILED**: the normal-normal calls landed on
true nulls in 13% to 100% of calls (bound 10%): a point mass of nulls is not a normal prior.

**What this means (R3: the build did not move the verdict, and that is the finding).**
* CL-1305: the gap was MISIDENTIFIED as stated. The masking case is common in the store (1,401 of 1,462
  FAILED verdicts), but on pools of the store's shape a step-down recovers almost nothing at k 12: the
  real edges are lost to their own weakness at the level (D2), not to a stronger pool member (D1). The
  step-down is built in `hansen_spa` (`spa_stepdown_test`, valid by its invariants), wired nowhere, its
  gate state named on the module (`STEPDOWN_GATE_STATE`). The single-step door, ruled, is unchanged.
* CL-1306: the gap is LARGER than the build. A missed-edge reading needs an estimator without the
  floors' upward bias, and EB calls need a two-group prior (a null point mass plus a non-null
  component), not a normal one. `eb_evaluation` is built, wired nowhere (`GATE_STATE`), and is the seam a
  variant is built in against a new pre-registration. The two-group literature (Efron's local fdr;
  Storey 2002) was not read in full; it is ASKED of Hussain through amos-assistant (addendum 1833).
* The W51 store reading (pi0 0.42, m 43) stands as a descriptive measurement only. The null-world bias
  at m 40 is about 2.5 rows, so 25 is far outside it, but door_p's body calibration is UNMEASURED and no
  reading from this module is evidence until a variant passes.

**Agreement:** the three legs AGREE that a step-down is valid (the code's invariants hold on every
replicate; Romano and Wolf's full text; R-CL697 R-5) and that strict control misses real edges (JKP;
Harvey and Liu 2020; W51's 0 of 43). They DISAGREE on the size of what is recoverable. The literature's
power gain did not appear on pools shaped like ours (gate 1 (b)), and the store's masking count does not
say the masked rules were real. **Why:** the literature's gains come from several strong edges near the
threshold, while our simulated edges at Sharpe 2 over 250 bars sit mostly below it. Which shape the
estate's pools have is the open question, and the forward store answers it only once a variant that
passes its gate is recorded.

RULINGS: none. R-CL1305-1 and R-CL1306-1 (section 5) are WITHDRAWN without being asked: nothing is
recorded or decided by either reading, so there is no provisional to rule on.
