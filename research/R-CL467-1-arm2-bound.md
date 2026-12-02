# R-CL467-1 — mc_size_verdict's arm 2: the exact zero becomes a bound (F123 / CL-467)

Session A2, worktree wt-A2, 2026-12-02. RULED by Hussain, "yes", ledger addendum 1011 (option 1). This note
carries the build. The ruling's own research is in 1011's "What was presented", and it is not repeated here.

## Route (R4, in order)

The claim, with its FILE and QUOTE: `scripts/mc_size_verdict.py` (HEAD 8c03cd6b, before this build) reads
`shape_ok = all(... s[-1]["disagree_rate"] == 0.0 ...)`, and its record `artifacts/mc_size_verdict.json` reads
`"verdict": "RED"`. Run here on 8c03cd6b the gate prints `arm3 n=200 window_within_one_step 0.881 < 0.95` and
`arm2 200: the farthest bin [4,1000000000.0) disagrees at 0.001401 over n=19,986`. These are the row's figures.

1. Cached data: the committed record carries the same figures as the run.
2. Docstring: arm 2's pre-registration says the rate must "fall to zero far from it — the shape, not a threshold".
   The code reads that as an exact 0.0 on a Monte Carlo rate.
3. Provenance and scope: the 2026-10-03 WHY text names the §46.3 repair route.
4. Consumer: the release gate selects this gate on `adaptive_apex/execution/account_conversion.py` changes.
5. Store: release records, RED since 2026-10-27 (the row).
6. **Ledger: ANSWERED.** Addendum 1011 RULES the repair (R-CL467-1). The rest of the steps were not needed.

## Differential

- (a) The gate's criterion is unmeetable (arm 2's exact zero). This is the ruled reading. 0.001401 is 28 of 19,986,
  and its upper 95% limit is 0.00192.
- (b) B' really is broken far from break-even. The evidence against: arm 1 holds (B' equals A on every world and
  size), and the 28 far-bin disagreements are disagreements between B and A, not B' and A. B is the point rule,
  which is not shipped.
- (c) Arm 3's bar is the defect. 1011 rules that it STANDS: the 0.881 is B''s measured conservatism, and every miss
  lands on the safe side (0.99575 inside the truth).

## Gap

What is missing: a criterion for arm 2's far-bin clause that a finite run can meet and a real break would fail.
What the system does today in its absence: the gate is RED forever on that clause. Its RED cannot tell a real break
in arms 1, 4, 5 or 6 from the standing one, so it warns about nothing.

## Classification

The rows that stop at the sitting are the §46.3 amendment and a new number in a decision path. Both are RULED
(addendum 1011: the bound 0.005 and the 95% one-sided Clopper-Pearson limit are named there, chosen a priori). No
money, venue, universe, compliance or external send is involved. The build runs under that ruling, and the claim
skips the queue read (`--no-ruling-check`) because the cluster's other row, CL-588, is the ruling-held one.

## Pre-mortem

Assume this fix failed within a month. Why?
- (1) A future far bin draws enough disagreements for its limit to cross 0.005, and that would be read as a code
  break. The limit is at 0.00192 today against 0.005, and the gate's seed is fixed (20260916), so the reading is
  deterministic until the code changes.
- (2) A deleted test hides behind a pass count. Counts are recorded before and after.
- (3) The arm-3 clause is never entered on the accepted list, so the release gate still reads the gate as FAIL.
  That is LEFTOVERS, and its file is held by A6's F74 claim.
- (4) The old record is overwritten. It cannot be: artifacts are append-only (S6), so the gate now writes
  `artifacts/mc_size_verdict_rcl467.json` and the 2026-09-22 record stays.

## Reconciliation — code, vault, research

The code ran an exact-zero test. The vault (row CL-467) and the ledger (1011) rule the bound. The research is
Gandy 2009 §1, read in R-CL136: a fixed-size Monte Carlo decision near its threshold has "resampling risk", which
"can be substantial". Hanley & Lippman-Hand 1983 (secondary, via a JAMA letter): "if 0 events are observed in N
trials, the upper limit of the 95% confidence interval ... is approximately 3/N". So no run can show an exact zero,
and a bound on the limit is what a finite run can show. The three sources agree. Code and ruling disagreed only
because the 2026-10-03 note flagged the route and no one raised it (the row's own account).

## Measurement — measured on this tree

Measured with `py -3.14 scripts/mc_size_verdict.py` at 8c03cd6b plus this change:
- At n=200 the farthest bin is 28 of 19,986, upper limit 0.001920. At n=30 it is 0 of 7,080, upper limit 0.000423.
  Both are below 0.005.
- Arms 1 and 6 hold.
- Arm 3 at n=200 is 0.881, RED. That is the ruled, accepted clause.

The verdict is RED on one clause, `arm3 n=200 window_within_one_step 0.881 < 0.95`. Re-running is byte-stable: the
record is not rewritten.

### Sources, graded

| grade | source | what it says here |
|---|---|---|
| A | Gandy (2009), *JASA* 104(488), arXiv math/0612488 §1, introduction read in full 2026-12-02 | *"Monte Carlo tests do not satisfy this law"*; resampling risk is *"the probability that p^ and the true p are on different sides of the threshold"*: a point reading against a bar flips by draw |
| A | Morris, White & Crowther (2019), *Stat. Med.* 38(11), full text PMC6492164, Table 1 | *"Choose a value of n_sim that achieves acceptable Monte Carlo SE for key performance measures"* |
| A | Hanley & Lippman-Hand (1983), *JAMA* 249(13), SECONDARY via a JAMA letter, NOT USED for a figure | *"if 0 events are observed in N trials, the upper limit of the 95% confidence interval (CI) for the frequency of events is approximately 3/N"* |
| A | Thulin (2013), arXiv 1303.1288, full text, the source that argues the other way | *"exact intervals have often been deemed to be too conservative"*: an exact limit errs on the side of failing, which for a gate's twin means a false RED is more likely than with Wilson; at 28 of 19,986 the limit sits at 0.00192 against 0.005, so the choice of interval does not move this verdict |

## Simulation

**Simulation leg (planted run):** tests/test_cl467_size_verdict_arm2.py

No new simulation. The gate IS the simulation, and its worlds, seed and other arms are unchanged. The plants are
synthetic arm-2 series fed to the shipped `arm2_shape`:
- a far bin whose limit exceeds 0.005 FAILS;
- a far bin whose POINT rate is under 0.005 but whose limit is over it FAILS;
- the twins (the record's 28 of 19,986, and an exact zero) pass.

The research covered one scenario: a true far-bin rate inside the noise. That is the twin.

## Break-test

- **Reused holdout:** none.
- **Hindsight labels:** the 0.005 bound was set a priori in 1011, from the gate's own 200-world resolution, and
  any bound above 0.0020 would pass today. The plant at 2 of 600 shows the test reads the limit, not the point.
- **Small N per cell:** the far bin's n is 19,986 and 7,080.
- **Uncounted trials:** one build.
- **Cost differences:** none.
- **A settled ruling it re-opens:** none. It applies 1011 as ruled, and arm 3 is untouched.
- **An existing module it duplicates:** none. The Clopper-Pearson limit is one scipy call, the same family as the
  Clopper-Pearson lower bound `research/R-CL554-suite-time-build.md` already uses.

**Agreement:** the code, the ruling and the research agree that an exact zero is unmeetable and that a bound on the
95% upper limit is the testable form. There is no disagreement left among the three legs. The open question is arm
3, and 1011 settles it as an accepted RED rather than a change.

## LEFTOVERS

- The arm-3 clause must be added to `adaptive_apex/governance/accepted_reds.py` with a reader of this gate's print.
  LIMIT: the file is held by A6's F74 claim, so the entry lands in its own commit when A6 releases it. Until then the
  release gate reads this gate as a named FAIL, as 1011's second LEFTOVERS says.
