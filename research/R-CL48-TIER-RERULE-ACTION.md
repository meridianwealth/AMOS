# R-CL48-TIER-RERULE-ACTION — the loop applies the re-ruled tier split itself: how, and how we know it works

*2026-10-16, session prod-f7. Research and break-test only; nothing in the
loop's decision path changed. Assigned by amos-assistant (CL-48 link 1, dated
note under ledger addendum 763), then re-scoped by Hussain, verbatim: "can you
do it so it should be applying the split itself as well. and we should be able
to assess how well the split works. this is what core intelligence is and this
is where we need to spend our time". The floor of 30 tries (R-CL14-FLOOR,
addendum 702) is RULED and held fixed throughout. Coordinated with prod-e0
(addendum 763, adopt-under-cooldown): it owns the general cooldown, window and
keep/revert rule; this note is tier-split-specific and defers to it.*

## §0 Pre-registration (written before any run)

- `artifacts/mc_cl48_tier_rerule/preregistration.md`, sha1 `e377b81c…` (options A/B/C, invariants I0–I4, plants).
- `artifacts/mc_cl48_tier_rerule/preregistration_addendum1.md`, sha1 `64b20115…` (the re-scope: the ASSESSMENT leg, J1–J4, its plants). It was written after the first gate runs, and it discloses what had been seen: I2's RED, and one 40-rep development run at seed 1 that was deleted.

Neither file was edited after its hash was recorded. No threshold, world or
invariant was changed after a result.

## 1. Route (R4) — the two defect-shaped claims, each with its file and quote

1. **"Nothing consumes the split."** `adaptive_apex/research/hunt_allocation.py`,
   `PLAN_BASIS`: *"tier split R-CL-14 reported only"*. Its plan computes
   `tier_cells` per arm, and nothing reads them. The tier is DERIVED from each
   spawn's origin (`adaptive_apex/research/spawn.py`, R-CL-05), never chosen.
   *Answered at step 2 (the module's own docstring) and step 6 (CL-48's row: the
   return path is "ruled to stay open").* This is by design, not a new defect.
   It is a PREREQUISITE of any build that applies the split: an allocator that
   spends it must exist first.
2. **"Applying at the floor moves the split on equal rates."**
   `adaptive_apex/research/tier_budget.py`: *"share = w * prior + (1 - w) *
   rate_normalised"*. *Answered at step 6:* addendum 702's LEFTOVERS record the
   formula's pull toward an equal split as a LIMIT, "not a defect claim". By R2
   it is not re-raised. §6 adds new measurements of what it costs.

## 2. Differential — what is the gap?

| Candidate gap | Evidence for | Evidence against | Verdict |
|---|---|---|---|
| (a) only an *apply* switch is missing | `tier_rerule` says "RECORDED, never applied" | flipping it changes no spawn: no allocator reads the split | rejected alone |
| (b) the applying RULE is missing (when to trust a re-rule) | the formula has no significance step; B moves in 100% of null worlds (§5) | — | part of the gap |
| (c) the ASSESSMENT is missing (does an applied split work?) | no record compares an applied split against 50/35/15; under interference the obvious estimator is fooled (§5, J2) | — | part of the gap |
| (d) the formula is wrong | KK 2x better gains nothing; KK 1.5x better LOSES share (§6) | addendum 702 dispositioned it as a LIMIT | out of scope (R2); measurement handed on |

## 3. Gap (R3)

Missing: (i) an allocator that SPENDS the tier split, (ii) a rule for when the
loop may apply a re-ruled split, and (iii) an assessment that says whether the
applied split beats 50/35/15. Today the re-rule is computed each sweep and
written to `data/loop_state/bg_tier_rerule.json`. It refuses whole, because
unknown_unknown has 0 tries (CL-21/CL-34). Even if it computed, nothing would
change what is spawned. The mechanism must do something the gate does not
require: it must keep the tiers' rates measurable after a move (§5's
switchback) so the record can say whether the move was right, not only that it
was taken.

## 4. Classification

**PARKED for the sitting:** a NEW NUMBER enters a decision path (alpha per
look, the 1.5 materiality ratio, the cooldown, the switchback share), and the
mechanism changes how research tries are allocated. This is a provisional for
Hussain via amos-assistant, never a self-applied build. No money, venue order,
universe or compliance surface is touched.

## 5. Simulation (`scripts/mc_cl48_tier_rerule.py`, 2,000 reps a cell; seeds 20261016 and 7 fixed, 1016 fresh)

The re-rule arithmetic is the build's own: the script calls `tier_budget.re_rule`
with `creation_feedback.TIER_MIN_FORWARD` (30) and `TIER_SHRINKAGE` (0.5).
Base survival per try is 23/11,062 = 0.208%, derived from data
(`data/loop_state/bg_progress.jsonl`, every pilot/judged row). Phases are
quarters, with a horizon of 8. The paces bracket the record. **860 tries a
phase is TODAY's pace**, derived from data: 38 dated attempts on 2026-10-13..16.
20,000 is the 2026-08-28..10-02 pace.

**Applying (preregistration.md):**

| Invariant | B (apply at floor) | C (test + materiality + cooldown) | seeds |
|---|---|---|---|
| I0 floor held | GREEN | GREEN | all three |
| I1 false move in equal worlds (bound 0.0598) | **1.00** (reported) | **0.035 / 0.0345 / 0.034** GREEN | |
| I2 power: dead UU or 4x UU, moved by phase 4 and near target at phase 8, at 5,000 and 20,000 | (moves always) | **RED in one cell:** dead UU at 5,000, moved by phase 4 in 0.6415 / 0.659 / 0.6485 (bar 0.80); near target at phase 8 0.878 / 0.8955 / 0.8945. Every other cell ≥ 0.96 | |
| I3 cooldown | n/a | GREEN | |
| I4 stable | — | the same verdicts on all three seeds | |

**The pre-registered refutation clause fired: C as written does NOT pass.**
The RED cell sits at the data's information limit. An exact test controlling
the family false-move rate at 0.05 over 8 looks needs about 32 to 38 pooled
survivors to call a dead 15% tier, and a 5,000 pace delivers about 35 by
phase 4 (addendum 1 shows the arithmetic). A per-tier re-design (C') was worked
on paper, predicted to sit at the same limit, and NOT run. The bar stands and
the RED is reported.

**Assessing (preregistration_addendum1.md).** "The applied split WORKS" =
survivors per try under it exceed 50/35/15's over the window (2 phases), with
the one-sided 95% lower bound above zero. E1 is the computed counterfactual
from tier rates measured under the applied split. E2 is a switchback: half of
each phase's sweeps, chosen by seeded randomisation, run at 50/35/15.

| Invariant | E1 computed | E2 switchback | seeds |
|---|---|---|---|
| J1 false WORKS, null (bound 0.0598) | ≤ 0.0455 | ≤ 0.0555 | GREEN, all three |
| J2 crowding with true gain ≤ 0 | **up to 0.38 (fooled; reported)** | ≤ 0.0405 | GREEN, all three |
| J3 power, UU 4x at 20,000 | 1.00 | 0.84 to 0.85 | GREEN, all three |

Plants (seed 20261016): no_test RED on I1 only, apart from I2 turning GREEN
(it moves always). floor_5 RED on I0 only. no_cooldown RED on I3 only.
never_fires turns every I2 cell to 0.0, but I2 was already RED in the base run,
so it cannot be graded as a flip (disclosed). e2_is_e1 RED on J2 only.
never_works RED on J3 only. no_bound RED on J1 AND J2: the defect it plants is
also a null-gain failure, so the two invariants are not isolated (disclosed).

**Reported (not asserted):**
- **E2's power is low at the paces the loop runs.** UU 4x: 0.09 at 860 and 0.37
  at 5,000. Dead UU: 0.08 even at 20,000. At today's pace, almost every
  assessment window reads INCONCLUSIVE.
- **E1 overstates the gain under crowding** by +0.107 to +0.337 survivors per
  1,000 tries, against true gains of +0.126 to −0.364. In the γ = 0.25 world it
  roughly doubles the true gain.
- **The switchback costs half the gain while it runs:** about 32 survivors over
  2 phases at 20,000 in the UU 4x world.
- **B churns:** it changes the split in 7 to 8 of 8 phases even in equal
  worlds, so no window between moves exists in which to assess it. C changes it
  0.02 to 4 times. B's UU-share standard deviation in the null is 0.10 at 860
  against C's 0.035.

## 6. Measured on our stores (read-only; `artifacts/mc_cl48_tier_rerule/real_record.json`)

Today, every option leaves spawn counts unchanged: the re-rule refuses (UU has
0 tries, KK 5/2,023, KU 6/3,043, and 5,996 untiered rows). Once UU starts:

| UU's first tries | B applies | C | P(this or fewer \| UU as good as KK+KU) |
|---|---|---|---|
| 0 of 30 | 52.8 / 39.7 / **7.5** | holds 50/35/15 (p 0.78) | 0.94 |
| **1 of 30** | 28.3 / 20.1 / **51.6** | holds (p 0.069) | 0.998 |
| 0 of 300 | 52.8 / 39.7 / 7.5 | holds (p 0.87) | 0.52 |
| 1 of 300 | 40.9 / 30.2 / 28.9 | holds (p 0.61) | 0.86 |

Under B, ONE survivor in UU's first 30 tries hands UU more than half the
research budget for the next phase. Zero survivors, which happens 94% of the
time even if UU is as good as the other tiers, halves UU's share.

**Cost of being wrong each way:** survivors over 8 phases, seed 20261016,
against A-hold (never apply):

| World @ pace | A-hold | B | C |
|---|---|---|---|
| equal @ 20,000 | 332.6 | 333.0 | 332.5 |
| UU 4x @ 860 | 20.7 | **29.2** | 24.3 |
| UU 4x @ 20,000 | 482.6 | 707.4 | 706.0 |
| UU 2x @ 5,000 | 95.4 | **108.0** | 99.5 |
| dead UU @ 5,000 | 70.6 | 76.3 | 73.5 |
| UU half as good @ 20,000 | 307.6 | 304.5 | **308.2** |
| KK 1.5x @ 20,000 | 414.9 | 411.7 | **414.5** |

**This counts against C, and it is stated plainly.** In stationary worlds with
no crowding, B produces as many or MORE survivors than C: 8% more where UU is
2x at 5,000, and 20% more where UU is 4x at today's pace. B's false moves cost
almost nothing in survivors, because they happen where the rates are equal.
C wins only where the move B makes is the wrong way (UU worse, KK better), by
about 1%. What C buys is a split that moves on evidence, stays still long enough
to be assessed, and is not handed to UU on one survivor.

**The formula's own consequence (addendum 702's LIMIT, new measurement, not
re-raised):** where KK is 2x better, `re_rule` at the true rates returns
50/30/20, which gains exactly 0 survivors per try. Where KK is 1.5x better, KK's
share FALLS. The re-rule as built can only gain when the better tier is UU or
KU.

## 7. Research (graded; both ways)

| Grade | Source | Bears on | Direction |
|---|---|---|---|
| A | Russo, Van Roy, Kazerouni, Osband & Wen 2018, *A Tutorial on Thompson Sampling*, Found. Trends ML (arXiv 1707.02038) | allocate from the posterior from the first observation; no significance gate | **against C** (for B-like acting) |
| A | Scott 2010, "A modern Bayesian look at the multi-armed bandit", Appl. Stoch. Models Bus. Ind. 26(6) | significance-gated A/B testing forgoes reward that adaptive allocation earns | **against C**, agrees with §6's survivors table |
| A | Lattimore & Szepesvári 2020, *Bandit Algorithms* (Cambridge UP) | explore-then-commit has higher regret than adaptive allocation | against C |
| A | Blum & Hardt 2015, "The Ladder: a reliable leaderboard for machine learning competitions", ICML | update the standing only when an improvement exceeds a threshold; a leaderboard that moves on every difference overfits its holdout | **for C** (the ratchet) |
| A | Dwork, Feldman, Hardt, Pitassi, Reingold & Roth 2015, "The reusable holdout", Science 349(6248) | adaptive reuse of the same evidence inflates false discoveries | for C |
| A | Johari, Koomen, Pekelis & Walsh 2022, "Always valid inference: continuous monitoring of A/B tests", Operations Research 70(3) | repeated looks at a fixed-alpha test inflate false positives | for C's per-look alpha |
| A | Pocock 1977, Biometrika 64(2); O'Brien & Fleming 1979, Biometrics 35(3) | group-sequential alpha spending over planned looks | C's Bonferroni over 8 looks is the conservative member of this family |
| A | Hudgens & Halloran 2008, "Toward causal inference with interference", JASA 103(482) | a unit's outcome may depend on others' treatment: computed counterfactuals are biased | for E2 over E1 (J2) |
| A | Bojinov, Simchi-Levi & Zhao 2023, "Design and analysis of switchback experiments", Management Science 69(7) | alternate treatment over time blocks when units interfere | E2's design |
| A | Grove, Zald, Lebow, Snitz & Nelson 2000, "Clinical versus mechanical prediction: a meta-analysis", Psychological Assessment 12(1) | mechanical rules equal or beat expert judgment in most studies | **against present-first (A)**, agrees with Hussain's re-scope |
| B (a review; the authors build interactive-ML tools) | Amershi, Cakmak, Knox & Kulesza 2014, "Power to the people: the role of humans in interactive machine learning", AI Magazine 35(4) | humans in the loop catch failure modes a metric hides | for keeping A as the control arm and the revert |
| B (the authors ran experimentation platforms they sold or built) | Kohavi, Tang & Xu 2020, *Trustworthy Online Controlled Experiments* (Cambridge UP) | a long-term holdout to assess a shipped change; sample-ratio checks | shaped E2's half-and-half assignment |

The sources are paraphrased, not quoted. No page-level claim is made, so no
quotation can be checked against a page here.

## 8. Reconciliation (code / vault / research)

- **Code:** `tier_rerule` records and never applies. `hunt_allocation` reports
  tier cells and spends none. Tiers are derived from origin.
- **Vault:** R-CL-14 says the split is "re-ruled each phase … SHRUNK toward the
  opening prior". CL-48 says "each record-to-action link is a ruling to close".
  Addendum 702 rules the floor. Hussain's re-scope (addendum 763's dated note)
  asks the loop to apply and assess.
- **Research:** the bandit literature says act early on the posterior. The
  overfitting literature says move only past a threshold. They disagree because
  they optimise different things: cumulative reward under a stationary,
  interference-free model, against valid inference under adaptive reuse. §6
  measured both sides: B wins on survivors when stationary, and C wins on
  stability, assessability and robustness to a single lucky survivor.

## 9. Break-test of the recommendation

| Attack | Result |
|---|---|
| reused holdout | the test reads cumulative counts, and alpha is split over the 8 looks (Johari et al.). I1 held at ≤ 0.035 |
| small N per cell | the exact conditional test is used below expected count 5. UU's first 30 tries never trigger a move (§6) |
| uncounted trials | the gate counts every look. A move is a KC4-logged act per `tier_rerule`'s own note, which a build must keep |
| hindsight labels | survival is the creation FINAL PASS as counted today. Forward survival is addendum 702's open LIMIT |
| a settled ruling re-opened | floor 30 untouched (I0). The formula is untouched (§6 reports, does not change) |
| duplicates a module | `tools/capability_inventory.py --check` was run, 2026-10-16. On "tier split" and "tier budget": `hunt_allocation` and `focus_allocator` report the split, and neither spends it. On "switchback" and "holdback": no module. On "counterfactual": 30 modules; the nearest is `adaptive_apex/testing/allocator_counterfactual.py` (F18), which is the T2 slot allocator's candidate table, a different allocator, so nothing is duplicated. prod-e0's 763 work is the general rule, and this note defers to it |
| the assessment flatters the move | E1 is fooled by crowding (0.38). E2 is not (≤ 0.04). E1 is never the verdict |
| the assessment can never conclude | TRUE at today's pace: E2 power 0.09 for a 4x UU over 2 phases at 860. Hence three states (below), and a revert ONLY on evidence of harm |
| B is simply better | in survivors under stationarity, yes (§6). Recommending C is a choice of stability and assessability over 8 to 20% more survivors in UU-better worlds, and that is Hussain's to weigh |

## 10. Recommendation — PROVISIONAL R-CL48-1 (in force only on ratification; nothing is built)

*"Once every tier holds 30 tries, the creation loop applies the re-ruled split
itself, but only when an exact test on the cumulative per-tier counts rejects
equal survival at 0.05 divided over the phases' looks, AND the best tier's
survival rate is at least 1.5 times the worst's, and never in the phase after
a move. Every applied split is assessed by a switchback: half of each phase's
sweeps, chosen by seeded randomisation, run at 50/35/15, and the gain in
survivors per try is read with its 95% bounds. It reads WORKS, HARMS or
INCONCLUSIVE, and it is written each sweep to its own record for the nightly.
A split that reads HARMS reverts to 50/35/15; INCONCLUSIVE keeps it. The
window and the keep/revert rule follow addendum 763's general rule once ruled.
The computed counterfactual is printed beside it as an early reading, never a
verdict."*

**Break-test result:** C passes I0, I1 and I3, and FAILS I2 in one cell (dead UU
at 5,000/phase: 0.64–0.66 by phase 4, against a pre-registered 0.80), on all
three seeds. The E2 switchback passes J1 to J3 on all three seeds. Evidence:
`artifacts/mc_cl48_tier_rerule/`.

**Known gaps:** (1) I2's RED. (2) E2's power at today's pace is near zero, so
most windows read INCONCLUSIVE. (3) The HARMS revert's own false-revert rate
was NOT simulated (its symmetry with J1 is argued, not measured). (4) Crowding
is modelled on UU only, at three a-priori γ values. (5) It needs a built
allocator and a running UU lane (CL-21/CL-34) before it can act at all.
(6) Under stationarity B yields 8 to 20% more survivors where UU is better.

**Separate issue, not decided here:** the formula itself (§6). Where KK is the
better tier it gains nothing or loses. A posterior-allocation form (Thompson
sampling, Russo et al.) would replace R-CL-14's arithmetic, which is a ruling.
Addendum 702 dispositioned the pull as a LIMIT, so it is handed on and not
re-raised.

**Agreement:** the three legs agree that the split must not move on noise and
that a computed counterfactual cannot be the verdict. Research (Blum & Hardt;
Hudgens & Halloran), the simulation (B's I1 at 1.00; E1 fooled at 0.38) and the
store (one survivor in 30 hands UU 52%) all point that way. **They DISAGREE on
the price:** the bandit literature (Russo, Scott, Lattimore) and the
simulation's survivors table both say a gated rule forgoes reward under
stationarity, by 8 to 20% in UU-better worlds here. The recommendation pays
that price for stability and assessability, and that trade is Hussain's to
accept or reject.
