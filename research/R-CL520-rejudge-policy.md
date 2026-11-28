# R-CL520 — when is a judged row re-checked after its delay figure changes, and may a re-check promote?

F153 / CL-520, R-CL520-1 (provisional, NOT ruled). Hussain, 2026-11-11: *"can we not just re check the delay itself and then even keep an option of promoting as well? breaktest both proposal"*. Session A6 (worktree wt-A6), 2026-11-11.

Gate: `scripts/mc_cl520_rejudge_policy.py`, pre-registered in its docstring before the first run. Record: `artifacts/mc_cl520_rejudge_policy/trial2_2026-11-11.json`.

## 1. The designs

| Design | What it does |
|---|---|
| **AS-BUILT** (R-CL520-1) | A row priced on the a-priori bound owes ONE re-run when a derived or measured bound appears. Retire-only. A row priced on a derived bound is never re-run again. |
| **P1** | Re-measure the bound and re-check a row only when the new bound moved MATERIALLY from its figure: outside 1.96 bootstrap sd of ln(bound) at that n, both figures' noise counted. Retire-only. |
| **P2a** | AS-BUILT's trigger, and a failed row that passes under the new figure is promoted. The re-check is not counted. |
| **P2b-row** | P2a, with the re-check counted as that row's second look (Šidák, t > 2.24). |
| **P2b-pool** | P2a, with the re-checks added to the KC4 pool count (`pool_deflation.expected_bar_change`: about +10% on the bar). |
| **P2c** | A promotion needs a pass on FRESH bars after the re-check, never the reused holdout. |

**Judge proxy.** A row passes at holdout t > 1.96: `scripts/mc_cl476_fill_convention.py`'s `T_PASS`, one-sided nominal 0.025. This is a proxy, grade E.

**Holdout reuse is modelled explicitly.** A row's noise is (1 − w) shared across delay figures and w redrawn per figure, with w in {0.1, 0.3, 0.6}. T is 5,000 bars.

**Worlds.** Each world has 20,000 nulls, 2,000 fast edges and 2,000 slow edges.
- The fast edges decay with delay (τ 1,800 s; t at zero delay ~ N(3, 1)).
- The slow edges barely decay (τ 360,000 s).
- The old figure is 3,600 s and the new one is 5 s (the cutover).

## 2. Results (seeds 520, 1148, 20261111; ranges across seeds)

**Gate GREEN on every seed.**
- Twin G1: AS-BUILT never adds a pass, held on every world.
- PL1 RED: P2a's null false-pass is materially above AS-BUILT.
- PL2 RED: P1 with no test fires on 100% of stationary worlds (CI 0.975 to 1.0).
- PL3 RED: a silent promotion is caught by G1.
- Trials: 2. Trial 1 crashed at serialisation with no verdict and wrote no record. Amendment 1 fixed numpy booleans and the P2b-pool scale, which had been read as 1 + ratio; the function returns the ratio.

**AS-BUILT (the baseline, C4).**
- **Null false passes, out of 20,000:** retire-only cuts them from 464–527 at the first judgement to 278–315 at w = 0.1, 148–179 at w = 0.3 and 47–65 at w = 0.6.
- **Missed retirements:** those surviving nulls.
- **False retirement of real edges:**
  - Fast edges: 0 of about 125 at w ≤ 0.3, and 6–11 of about 130 at w = 0.6.
  - Slow, delay-insensitive edges: **4–5% at w = 0.1, 6–11% at w = 0.3 and 11–13% at w = 0.6**. The re-look's fresh noise retires real edges that the delay change did not touch. That is a cost of retire-only, not only a benefit.
- **Drift:** a 2x hour-scale drift (1,800 to 3,600 s) flips 325–341 of 407–448 fast-edge passes to fails. AS-BUILT re-checks **none** of them, because the rows are priced on a derived bound.

**P1 (C1–C3).**

| n | Stationary false re-check (CI) | 2x drift fire rate | Cutover |
|---|---|---|---|
| 29 | **19–24% (0.13–0.31)** — FAILS C1's ≤ 0.10 | 58–72% | 100% |
| 100 | 3–4% (up to 0.085) | 80–89% | 100% |
| 200 | 1–5% (up to 0.10) | 97–100% | 100% |

- On the cutover, P1 misses no re-check that AS-BUILT makes (C3 holds).
- The bootstrap sd of a p90 upper bound understates its noise at n = 29.

**P2 (C5): NO VERSION HOLDS the pre-registered tolerance** (CI upper of the difference from AS-BUILT ≤ 0.005) in every w world.

| Design | Null false-pass, w 0.1 / 0.3 / 0.6 (of 20,000) | AS-BUILT | True promotion of fast edges |
|---|---|---|---|
| P2a | 471–540 / 503–530 / 469–509 | 278–315 / 148–179 / 47–65 | 72–78% |
| P2b-row | 327–392 / 308–334 / 249–261 | (same) | 65–71% |
| P2b-pool | 360–425 / 355–385 / 305–325 | (same) | 67–73% |
| P2c (fresh) | 726–789 / 668–686 / 531–546 | (same) | 74–79% |

**P2b-row is closest.** It holds only at w = 0.1 on two of three seeds, and it adds about 0.5 to 1.0 percentage points of null false passes at w ≥ 0.3. Every P2 version recovers about two thirds of the real fast edges that the 3,600 s figure killed.

**Why P2c fails.** It is not the reused holdout. Re-testing every one of about 19,500 failed nulls at α = 0.025 promotes about 2.5% of them. The failure comes from the BASE RATE of re-checked failures.

## 3. What breaks each design

- **AS-BUILT:**
  - It is blind to drift once a row is priced on a derived bound: about 75% of passes flipped in the 2x hour-drift world, and none was re-checked.
  - Its fresh re-look noise retires 4–13% of real delay-insensitive edges.
- **P1:**
  - At n = 29 it fires on noise about one time in five.
  - At n ≥ 100 it holds C1 and catches 80–100% of 2x drift.
  - It never misses the cutover.
- **P2 (all versions):**
  - Re-checking FAILED rows gives every failed null a second chance, so the pipeline's false-pass rate rises above retire-only's.
  - Counting the look (row-level Šidák) halves the rise but does not remove it.
  - Counting it in the pool barely moves the bar (sqrt(ln K'/ln K) ≈ 1.10 for K about 5,000).
  - Fresh data does not help: the problem is how many failures are re-tested, not reuse.
- **The value at stake is real:** about 65–79% of fast edges killed only by the 3,600 s figure come back under P2.

## 4. Literature (graded)

- **A:** Bailey & López de Prado 2014 (the deflated Sharpe: an uncounted look inflates false discovery). Harvey & Liu 2015 (multiple-testing haircuts). White 2000 (the reality check: the universe is every model examined).
- **A, arguing the other way:** Gelman & Loken 2013. A rule chosen after seeing which verdicts it flips is a trial. It applies to the n ≥ 100 floor below, which was read off these results, so that floor is grade E until re-run on fresh seeds.

## 5. Recommendation

1. **Keep AS-BUILT's trigger for the a-priori to derived step,** which is the cutover. P1 also fires on it 100% of the time.
2. **Add P1 as a DRIFT re-check (retire-only) only when both bounds stand on at least 100 decisions.** This closes AS-BUILT's drift blindness. The n ≥ 100 floor is post hoc (grade E): pre-register it and confirm on fresh seeds before relying on it.
3. **Do NOT promote on a re-check** in any tested form. None holds the pre-registered tolerance.
   - If Hussain wants the fast edges back, the honest route is untested: a failed row re-judged under the new figure may enter FORWARD PAPER (T1) only, never a pass, with its re-check counted.
   - That route still needs its own break-test.
4. **State plainly** that retire-only also retires some real edges (4–13% of delay-insensitive ones) through the re-look's noise.

**Limits.** The judge is a t > 1.96 proxy, not the shipped doors. The noise split w is a sweep, not a measurement. Edges are Gaussian. There is one holdout length.

## Graded sources, grade first, and the agreement (added 2026-11-11 by A6 for the conformance reader)

| Grade | Source | Used for |
|---|---|---|
| A | Bailey & López de Prado 2014, the deflated Sharpe ratio | trials raise the bar; a re-check is a look |
| A | Harvey & Liu 2015, "Backtesting" | the haircut by number of tests |
| A | White 2000, the reality check | the universe is the models examined |
| A | Gelman & Loken 2013 (argues the other way) | a measurement chosen after seeing the flips is itself a trial |

**Agreement:** the multiple-testing literature and the simulation agree that promoting on a re-check is another look that the KC4 pool deflation does not absorb (the bar rises about 10%), and the simulation shows the failure is base rate even on fresh data. Where they disagree: the literature counts trials, while the simulation shows a retire-only re-check LOWERS false passes. Reconciled: retire-only re-checks are safe, and promotion needs its own fresh evidence (forward paper), never a re-score.
