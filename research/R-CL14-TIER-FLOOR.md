# R-CL14-TIER-FLOOR — how much evidence before the tier split may move?

*2026-10-13. Research and break-test only; nothing here is a ruling. Asked by
Hussain in session, after CL-34's presentation said the re-ruling needs "30
surviving strategies in every tier": *"but this unknown unknown is created to
help us look beyond if we dont have 30 surviving strategies. i think the
number 30 is too high. can we research and break test"*.*

## 1. What the floor is — and a correction to what he was told

R-CL-14 (v21 spec, node `tier_budget`): the 50/35/15 split is *"re-ruled each
phase, from realised forward SURVIVAL COUNTS per tier ... SHRUNK toward the
opening prior; ... no re-ruling until a minimum forward count per tier
(unmeasured, ruling)"*. The minimum is on the spec's own unmeasured list. The
build chose 30 a priori: `adaptive_apex/research/creation_feedback.py`
`TIER_MIN_FORWARD = 30`, basis *"30 forward strategies per tier before
re-ruling, chosen a priori, UNRULED"*.

**The code does not count what its label says.** `tier_counts` feeds
`re_rule` the tier's creation ATTEMPTS (`pilot:` and `judged:` progress rows)
as "spawned", and its creation FINAL PASSes as "survived"; the floor is
checked against attempts. Today (derived from data, the creation loop's
progress ledger): known_known 2,011 attempts and 5 passes, known_unknown 3,019
and 6, unknown_unknown 0 and 0. So KK and KU clear 30 by a wide margin, and
**the re-ruling is refused only because UU has never been tried** (CL-34). The
CL-34 presentation's line "it needs 30 surviving strategies in every tier, and
the other two have 5 and 6" read the label, not the code; corrected here.

There are therefore two readings, and they are far apart:

| Reading | What 30 means | When UU could clear it |
|---|---|---|
| the code's | 30 tries | days after UU first spawns |
| the label's / the spec's word "forward" | 30 survivors | about 13 months of UU running, at 15% of ~0.5 passes a day (23 passes 2026-08-28..10-02, none since) |

## 2. Research (graded)

- **A — Hanley & Lippman-Hand 1983, JAMA 249:1743-5, "If nothing goes wrong,
  is everything all right?"**: zero events in n trials bounds the rate at about
  3/n with 95% confidence (the rule of three). *A tier with many tries and no
  survivors HAS evidence* — that its rate is low. A floor counted in survivors
  throws that evidence away and can never be met by a tier that finds nothing.
- **A — Russo, Van Roy, Kazerouni, Osband & Wen 2018, "A Tutorial on Thompson
  Sampling"** (Foundations and Trends in ML; arXiv 1707.02038): the allocation
  problem *"must balance between exploiting what is known to maximize
  immediate performance and investing to accumulate new information"*. The
  bandit literature allocates by the posterior from the first observation; no
  fixed minimum sample appears in it. Shrinkage toward a prior plays the role a
  floor plays here.
- **E — "30" itself**: the usual large-sample rule of thumb for a mean, with no
  standing for a rate near 0.2%, where precision is set by the number of
  EVENTS, not trials.

## 3. Simulation (`scripts/mc_tier_floor.py`, seed 20261013, 2,000 runs a cell)

Three tiers, eight quarterly phases (two years), the build's re-ruling
arithmetic exactly (w = 0.5), survival per attempt 0.22% (derived from data,
above), at the measured pace (~20,000 attempts a phase) and a quarter of it.
Worlds: UU's true rate 0x, 0.5x, 1x, 2x, 4x the others'; and KK 1.5x the rest.
The record is `artifacts/mc_tier_floor_seed20261013_reps2000.json`; a second
run with the same seed reproduced every figure.

**Survivors over two years, quarter pace (the build's formula):**

| Floor | UU finds nothing | UU half as good | equal | UU 2x | UU 4x | KK 1.5x |
|---|---|---|---|---|---|---|
| never re-rule | 74.3 | 80.9 | 87.4 | 100.6 | 126.9 | 108.9 |
| 1 survivor | 74.2 | 79.4 | 87.7 | 113.4 | 185.2 | 108.1 |
| 3 survivors | 74.1 | 80.0 | 87.3 | 112.4 | 182.1 | 108.2 |
| 10 survivors | 74.4 | 80.6 | 87.2 | 108.4 | 166.6 | 109.2 |
| **30 survivors** | 74.5 | 81.1 | 87.8 | 100.3 | **129.5** | 109.1 |
| **30 tries (the code today)** | **80.2** | 80.6 | 87.5 | 113.6 | **185.4** | 108.1 |

1. **A floor in SURVIVORS cannot retire a dead tier.** Where UU finds nothing,
   no survivor floor is ever met, so UU keeps its 15% for good: 74 survivors
   against 80 under a tries floor (8% fewer). The rule of three says why: the
   tries were the evidence.
2. **30 survivors forfeits most of UU's upside.** Where UU is 4x better, 30
   survivors yields 129.5 — barely above never re-ruling (126.9) — against 185
   for a floor of 1 to 3 survivors or 30 tries (30% fewer).
3. **Where UU is worse or KK is better, the floor barely matters** (within about
   2% across every floor): shrinkage at 0.5 caps a wrong move.
4. **30 TRIES, the code's present reading, is at or near the best in every
   world** — it retires a dead tier, captures a better one in the first phase,
   and costs at most about 1% where UU is worse.

**A property of the formula, found, measured, and NOT a defect claim.** The
build blends the prior with rates normalised to sum to one, whose baseline is
an EQUAL split: with equal rates `re_rule` moves KK 50% -> 42% and UU 15% ->
24% (checked on the real function). A prior-weighted form holds the split when
rates are equal. Measured, the build's form behaves as exploration toward UU:
where UU is 4x better it gives 185 survivors against 157 for the prior-weighted
form; where UU or KK is worse it costs 1 to 3%. That trade suits UU's stated
purpose, so it is reported, not routed as a fault; which form R-CL-14 means is
his to say if he wishes.

## 4. Break-test of the recommendation

| Attack | Result |
|---|---|
| A small floor moves budget on noise | Shrinkage 0.5 bounds every move; worst cost across worlds about 2% of survivors |
| A tries floor lets a tier be judged before it has survived anything | That is the point: zero survivors in many tries is a measured low rate (rule of three) |
| Moves happen too fast | The re-ruling is RECORDED, never applied by the loop; applying it is a governance act (`creation_feedback.tier_rerule`'s own note) |
| Does any floor help UU today? | No. UU has 0 tries; CL-34's wiring is the binding constraint, whatever the floor |
| Survival here is the creation pass, not forward survival | True, and the spec says "forward". Forward survival is far rarer and slower; which survival counts is a separate question, stated below |

## 5. The honest limits

- Rates are stationary and independent of the split in the simulation; a real
  tier's rate may change as it is given more tries (crowding, easier cells first).
- Survival per attempt is pooled from KK and KU (11 passes); UU's real rate is
  unknown, so the worlds bracket it rather than estimate it.
- Two years of quarterly phases, one shrinkage weight (the build's 0.5, itself
  UNRULED).

## 6. Formulation offered (engineering's; his words govern)

*"The minimum before R-CL-14 re-rules counts TRIES per tier, not survivors: 30
tries in each tier, as the code already does. A tier with tries and no
survivors is evidence of a low rate and may lose budget. The re-ruling stays
recorded, never applied without a ruling, and the shrinkage stays at 0.5."*

Separate, not decided here: whether "survival" is the creation pass (what the
code counts) or survival in the forward stage (what the spec's word "forward"
says).

**Agreement:** the three legs agree. The rule of three says tries with no
events are evidence; the bandit literature allocates from the first
observation with shrinkage instead of a fixed minimum; and the simulation
measured that a survivor floor keeps a dead tier funded and forfeits a better
one's upside, while 30 tries is at or near the best everywhere.

*Dated note, 2026-10-13, same day:* §6's formulation is RULED by Hussain
(*"yes"*, ledger addendum 702) as R-CL14-FLOOR. The code already counted tries;
only its stated basis changed (`adaptive_apex/research/creation_feedback.py`
`TIER_MIN_BASIS`). The two separate questions in §3 and §6 remain open and
undecided.
