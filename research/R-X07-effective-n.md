# R-X07 — is §46.2's effective-N floor reachable, and is it needed?

*Research, break tests, simulation and build, 2026-10-06, under Hussain's
standing instruction for graded research before implementation. Register row
`X07 GOV-Q1`: "Is the effective-N floor reachable at all? Four rows say no —
it swings 3.3x at constant coverage, in the wrong direction", blocked on "an
architecture ruling (S51 route)", sources legacy 28 / 50 / 55 / 58.*

**Hussain's framing, carried verbatim because it set the scope:** *"we'll
have to check it and if not we drop the effective N either the threshold or
the N floor itself. you have to solve this ruling yourself with research and
triangulation."* That is explicit authority to recommend dropping either. The
recommendation is to drop neither, and the reason is a refutation rather than
a preference.

## 1. Route — the claim, with its file and quote (R4)

The row's claim has two halves and they route differently.

**Half one, "it swings 3.3x at constant coverage, in the wrong direction."**
Step 1, our own cached data: `scripts/icc_sensitivity.py` reproduces it on
the live tree — holding coverage at 147 scenarios and changing only which
verdicts fail, effective N on the measured basis ranges **50.72 .. 147.00**,
and four failures spread one-per-family report **147.00** against **50.72**
for four concentrated in one family. More failures, more apparent evidence.
**The claim survives step 1 and is true.**

**Half two, "is the floor reachable at all."** Step 2, the failing thing's
own docstring: `gate_scorer.estimate_icc` says it takes rates *"not binary
verdicts"*. Step 3, the provenance and its scope: `PLANNING_ICC`'s own
comment cites ARCH-06 §46.2 v1.3 — *"176 nominal scenarios in 44 families of
4, sized to hold 80 effective at ICC 0.40"*. Neither answered it.

**Step 4 — who CONSUMES the value — answered it, and this is the step the
routing exists for.** `gate_scorer.evaluate_gate` is not the live gate.
`scripts/m14_gate_score.py:149` calls
`adaptive_apex/scenarios/apex_gate.evaluate_apex_gate`, which overrides the
ICC:

> `effective_n=eff_n, design_effect=deff, icc=PLANNING_ICC,`
> `measured_icc=base.icc, ... measured_basis_effective_n=base.effective_n`

**So the swing does not reach the criterion, and has not since 2026-08-07.**
`adaptive_apex/scenarios/gate_review.py`'s own docstring records why, in the
words of the ruling that produced it — open item **#58**, Hussain: *"we can
have an ICC value set when everything is coherent and working fine but then
set a threshold on when things need to be put on performance review"*. The
criterion runs on a fixed planning ICC and is a pure function of coverage;
the measured figure is carried beside it and governs nothing.

**X07's blocker was therefore stale.** The architecture ruling it waited for
was taken on 2026-08-07 and the amendment shipped the same day. Nothing here
needed a §51 route.

## 2. Gap

**Missing:** nothing in the mechanism. Three things in the EVIDENCE.

**What runs today, and what went wrong because of it:** X07 was composed from
`icc_sensitivity.py`'s printed conclusion, which was a hardcoded string —
*"every row above is below it"*, *"these 76 scenarios"*, *"44 vs 76"* — and
by 2026-10-06 **all three clauses were false beside live numbers that
contradicted them**: the set had grown to 147 and six of seven arrangements
cleared the floor. The script reports the measured basis and never named the
planning basis as the live criterion, so a reader concludes the gate swings.
`estimate_icc`'s docstring separately asserted a protection that cannot
operate. **The gap was a document gap in X07's own cited evidence, which is
why diligence on the row's prose could not close it.**

## 3. Differential

Three candidate causes for "the floor is unreachable":

**(a) the statistic is unsound** — true on the measured basis and already
ruled; it does not reach the criterion.
**(b) the floor is set too high** — refuted: at the registered 176 in
families of 4 the criterion reads **exactly 80.0**. The floor and the
register's own sizing are one decision met with zero headroom.
**(c) coverage is short** — **this is it.** 147 of 176, a gap of **29
scenarios**, and `147 / 2.2 = 66.82` is why §46.2's reason fires tonight.

(c) is not a governance question. It is scenarios on the M14 track.

## 4. Pre-mortem

The way this goes wrong is adopting a replacement statistic that reads
better and measures less. Two candidates were tried before anything was
built, and both fail:

* **unify the two `m` values** (`estimate_icc` uses 3.5122, `effective_n` is
  called with 3.3409): moves the figure 97.75 → 95.41, **2.4%**, and leaves
  the entire 3.34x placement swing. It fixes an inconsistency and calls it a
  defect fix.
* **eigenvalue Meff.** Each scenario sits in exactly one family, so the
  family indicator matrix is **orthogonal by construction**; Nyholt returns
  **43.98** and Li & Ji **43.00** against 44 families, carrying no
  information about the verdicts at all.

The second failure mode is the one that nearly happened: proposing to drop
the floor because the bootstrap beside it looks equivalent. §5's contrary
source and §8's break test are both aimed at that.

## 5. Sources, graded

| Grade | Source | What it establishes |
|---|---|---|
| A | Kish, *Survey Sampling* (1965), the design effect `DEFF = 1 + (m−1)ρ` | Derived for **the mean of a single-stage cluster sample with EQUAL cluster sizes**. Apex's families run 1..4 and the quantity is a pass proportion, so two derivation assumptions are violated before any estimate is made. |
| A | The one-way ANOVA ICC estimator's small-sample behaviour (standard result; negative estimates conventionally truncated at zero) | The estimator is **always negatively biased**, and truncation at zero is the convention — which is exactly what `estimate_icc`'s `max(0.0, ...)` does. So the shipped clipping is correct practice, not a shortcut. |
| A | Cheverud (2001); Nyholt (2004); Li & Ji (2005) — eigenvalue "effective number of tests" | The standard alternative to a design effect when observations are correlated, and the obvious candidate replacement here. |
| **A, and it argues the other way** | arXiv **1612.04535** on effective-number-of-tests methods | *"none of these methods use the concept of FWER in the derivation of Meff, and there is no mathematical justification that FWER is controlled"*; Cheverud and Nyholt **overestimate**; Meff is **not additive over blocks**. **This refutes the replacement this note would otherwise have proposed**, and it is why §7 classifies the measured basis as unsalvageable rather than fixable. |
| D (our own measurement) | `scripts/icc_sensitivity.py`, `scripts/m14_gate_score.py`, `scripts/mc_effective_n_floor.py` on the live tree, 2026-10-06 | Live: nominal **147**, families **44**, criterion effN **66.82**, measured basis **97.75**, concentration **1.50**, measured-basis range **50.72 .. 147.00** at constant coverage. |
| RULING | Open item **#50**, ratified 2026-08-07, decision record `ARCH06-Amendment-S46-deterministic-oracles.md`, ledger addendum 26 | Every oracle is deterministic, so a scenario rate cannot take an interior value. |
| RULING | Open item **#58**, ratified 2026-08-07 | The planning/review split that `gate_review.py` implements. |

**Measured on this tree:** all **147** live scenarios reach the scorer at
`n_runs == 1` (`score_scenario([run])`, one run per scenario), so `rate =
passed / 1` is exactly 0.0 or 1.0 — **the rate IS the binary verdict**, by
construction and independently of #50's determinism ruling.

## 6. Reconciliation

The three sources disagree, and the *why* matters in each case.

**The code and the architecture agree, and the DOCUMENTS were stale.** §46.2
requires a floor of 80 and sizes the register to meet it exactly; the code
meets that requirement and fires the reason honestly at 147. What disagreed
was X07's prose and two docstrings, both of which described a state that had
been amended fourteen months of ledger earlier. **Cause: unbuilt intent is
not the failure here — it is an investigation artifact that outlived its
investigation and was still read as current.**

**The literature and the code disagree about the ESTIMATOR, and the code is
already on the right side of it.** Kish's derivation does not hold for
unequal clusters on a proportion, and the eigenvalue alternative is refuted
by a grade-A source arguing the other way. So **no sound statistical
effective-N is available for a suite of deterministic single-run binary
verdicts** — and `gate_review` does not use one. It uses a planning constant
published in the architecture, which makes the criterion a coverage
requirement rather than a statistical estimate. **That is the right answer
and it was reached before this note, on a ruling.**

**Where the code and the literature still disagree and nobody acted:**
`estimate_icc`'s `m` (3.5122) is not the `m` its DEFF is evaluated at
(3.3409), which the Kish form does not permit. **Recorded, not corrected** —
it moves a descriptive figure by 2.4% and the criterion by nothing, and
changing a published number for no decision benefit is not a fix.

## 7. Classification

**The measured basis is a whole-family-failure detector, not a clustering
measurement.** `gate_review`'s docstring has said so since 2026-08-07;
nothing pinned it, so the claim rested on prose. Measured and now pinned: it
reads **0.0** whenever failures are spread and **1.0** whenever whole
families fail, for 1, 2 or 4 failing families alike. A statistic with two
reachable values cannot express a degree of clustering, and its range is
exactly **[family count, scenario count] = [44, 147]** — which end it lands
on is decided by failure placement.

**It is not salvageable, and that is a finding rather than a gap.** Both
repairs fail (§4), the contrary grade-A source refutes the general
alternative (§5), and `gate_review.concentration` already measures the thing
directly and monotonically with no ANOVA and no distributional assumption.
So the measured basis stays diagnostic, permanently.

## 8. Break tests, in the order they bit

Registered through `adaptive_apex/research/breaktest_record.py` as
**`X07-EFFN`**, claim type DEFECT, **before the test ran** (ARCH-06 §25 — a
prediction *"written after the result was known"* is inadmissible). This is
that record's first real use; both its rates read UNMEASURED at 6 prescribed
items and 4 found faults against the ruled floor of 30, which is correct.

**The prescribed claim, verbatim:** *"The effective-N floor of 80 (ARCH-06
§46.2) is REDUNDANT: the cluster bootstrap over families, already live in the
same gate, refuses every suite the effective-N floor would refuse for a
reason about independent evidence, so dropping the effective-N floor loses no
protection."*

**It was REFUTED, and the refutation is this note's main result.** Over
**3,873** generated suites scored through both criteria, **478 were refused
by the effective-N floor and not by the bootstrap.** The cleanest
deterministic form, now pinned:

> **44 scenarios in 11 families where EVERYTHING passes: bootstrap lower
> bound 1.0000, effective N 44.00.**

The bootstrap cannot refuse a suite in which nothing failed. **The bootstrap
bounds what the evidence SAYS; the floor bounds how much of it THERE IS.** No
amount of passing makes a small suite a large one, so the two are not
substitutes and **the floor is load-bearing** — it is the only criterion in
the gate that speaks to sufficiency of evidence. Dropping it on the grounds
that the bootstrap covers it would admit an arbitrarily small suite on a
perfect pass rate.

Second, at the registered size: **176 scenarios, one whole family failing →
measured effN 44.00, refused; bootstrap 0.9318, passes; planning criterion
80.0, clears.** A 45% collapse caused by WHERE one failure sits, at full
coverage. That is the whole argument for the planning basis in one row.

**The four new pins were themselves break-tested** by planting a regression
in the live files and reverting byte-for-byte: the struck docstring restored,
a count hardcoded back into the conclusion, the criterion priced at the
measured ICC, and the floor moved off the registered size — **all four RED,
twin GREEN**. Two earlier plants are recorded in the harness because they
could not fire: `base.icc if False else PLANNING_ICC` is a no-op and stayed
GREEN, and a one-line replacement of a two-line call left a dangling
continuation that would have gone RED on a `SyntaxError` rather than on the
assertion. **A plant that cannot fire reads as a pin that holds.**

## 9. Simulation — `scripts/mc_effective_n_floor.py` (R24; both plants RED)

4,000 worlds over families 8..60 at unequal sizes 1..5, seeds 20261006 and
20261007, printed `WORLD_FLOOR` of 400. Six invariants:

| | invariant | live |
|---|---|---|
| I1 | the floor refuses suites the bootstrap does not | **2,345** of 4,000 |
| I1b | those refusals are not all tiny suites | **1,403** at 88+ scenarios |
| I1c | above the registered size the floor NEVER refuses — its scope | **0** |
| I2 | the disagreement runs both ways | **66** bootstrap-only |
| I3 | the criterion is a pure function of coverage | 0 off-formula, 1 distinct value under 200 placements |
| I4 | the measured basis moves and the bases disagree on verdicts | 4 distinct, **1,857** disagreements |

**I1c is the honest statement of the floor's scope** and was added because I1
alone is too easily satisfied: most randomly generated suites are simply
under-covered, so a floor-only refusal there is not an interesting finding.
Above 176 the criterion clears 80 by construction and the floor never
refuses — it is a coverage gate and nothing else. Plants:
`--plant-bootstrap-subsumes` (the refuted proposal as a rule) drives I1 to
**0** and exits 1; `--plant-criterion-from-measured` breaks I3's purity and
exits 1.

## 10. Result on the estate, and what it does not reach

**Built:** `scripts/icc_sensitivity.py`'s conclusion is now DERIVED from the
rows it prints and names the planning basis (its figures were the drift
mechanism, so the mechanism was removed rather than the string updated);
`estimate_icc`'s false paragraph is **struck with the measurement beside it**
rather than deleted, per append-only correction;
`tests/test_x07_effective_n_reachability.py` (12 pins);
`scripts/mc_effective_n_floor.py` (6 invariants, 2 plants RED).

**X07 closes as ALREADY-RULED-AND-BUILT.** No §51 route, no ruling raised,
and neither the threshold nor the floor is dropped — Hussain's authority to
drop either was exercised by declining, on the break test.

**What this does not reach.** The 29-scenario coverage gap is not closed and
is not this row's — §46.2's reason will keep firing until the suite reaches
176, which is M14 work. Whether **80** is the right amount of evidence is not
a question a Monte Carlo can answer and is not asked anywhere here; it is
§46.2's number, met exactly at §46.2's own registered size, and the two can
only move together. One pin — `test_the_live_suite_is_short_of_the_registered_size`
— **retires deliberately** when coverage lands, and its docstring says so, so
that a future session reads the failure as the milestone rather than as a
regression and does not relax the bound to keep it green.

**Agreement:** the three legs agree on the mechanism and disagree only about
the estimator, which is why the reconciled answer is neither half of X07's
own question. The literature (Kish's equal-size derivation, the ANOVA ICC's
negative bias, and the contrary grade-A refutation of eigenvalue Meff) says
**no sound statistical effective-N exists for this design**; our own
measurement on the live tree says the criterion **does not use one** —
`PLANNING_ICC` makes it a pure coverage requirement reaching 80 exactly at
the registered 176; and the simulation says the floor is **not redundant**
with the bootstrap beside it, refuting this note's own opening proposal over
478 counterexamples. All three therefore converge on: **keep the floor,
keep the threshold, keep the measured figure diagnostic, and close the gap
with 29 scenarios.** The single disagreement left unresolved is the two-`m`
inconsistency, which the literature forbids and the code carries; it is
recorded in `estimate_icc`'s docstring and pinned as a condition rather than
corrected, because it moves a descriptive figure by 2.4% and the criterion
by nothing.
