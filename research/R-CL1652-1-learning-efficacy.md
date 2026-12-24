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
