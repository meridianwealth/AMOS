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
