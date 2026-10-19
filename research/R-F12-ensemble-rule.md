# R-F12 — The ensemble station's cost rule (CL-45 / CL-51): a SOLVED proposal

*Session adaptive-apex-oneclick-prod-c5, 2026-10-19. Research handed by Hussain
through amos-assistant (assignments ledger F12-ENSEMBLE-STATION#1), on his hold
of the addendum 772 table — verbatim: "hold and research. there is a reason why
I've asked each session to solve the rulings first with research and
breaktesting for a proposal first. they should solve a ruling and then only
they should bring me a provisional ruling." This note is RESEARCH ONLY: nothing
is built on it, no loop changes, no register row moves. It ends in one
recommendation in the ruling form, which goes to him through amos-assistant.
Companion to `research/R-F12-registered-costs.md` (the table it solves) and
`research/R-F24-evidence-in-the-tree.md` (the five arms).*

## 0. Pre-registration — written and committed BEFORE any measurement

**The question.** Addendum 772's table says the answer to "(A) ensemble or (B)
pooled" is a function of the round-trip cost: the ensemble is level or ahead
where a round trip is near 10 bps and loses where it is 160. §6 of that note
named a THIRD design — pooled by default, ensembled below some round-trip
level — and refused to choose the level because it is a new number in a
decision path. This note derives the level by a rule fixed here, before the
data is read, and break-tests the rule against its neighbours and against
planted worlds where the right answer is known.

**0.1 Objects (fixed).**

* Cells: the same 110 — the 22 `EFFECTS` families of `scripts/loop_background.py`
  on CL-18's five instruments (AMD, BTC, EURUSD, SPY, XAUUSD), every grid member
  of `run_specifications.GRIDS[rule]`, positions by the shipped family rules
  (`run_specifications.SINGLE`), the cache as it stands on the run day.
* Returns at a cost `c` (round trip, fraction): the shipped arithmetic of
  `run_specifications.single_returns` — bar log return while held, `c/2` on
  every position change. Positions do not depend on cost, so they are computed
  ONCE per member and the net stream at any `c` follows; **invariant K0** checks
  the derived stream against `single_returns` itself at one cost on every cell
  and refuses the run on any difference. Every series list is kept alive for
  the run (fault CL-297: `_ema`'s id-keyed cache serves a freed list's EMA to a
  later one; the shipped `real_cells` frees each series before the next).
* Boundary: `holdout.boundary_for_dated` at the ruled 25% on each member's
  dated series — the loops' one owner. The holdout is reserved through
  `holdout.reserve_dated` under the same key the fit-arms gate uses (J4), so
  the look is on the record.
* Nested split INSIDE the development span, so the level is chosen with the
  holdout unread: FIT = the first `int(n_dev * 2/3)` development bars,
  VALIDATE = the rest of the development span.
* Cost sweep G = {0, 2.5, 5, 10, 20, 40, 80, 160} bps round trip, applied
  UNIFORMLY to all five instruments at each point (so every point has 110
  paired cells). Registered per-instrument costs come from the fit-arms gate's
  own lookup (`mc_fit_arms.registered_round_trip`, USD 10,000, share price
  USD 100) on the run day.

**0.2 The policies.**

* **A** — the ensemble: the shipped `spec_ensemble.ensemble` over every member's
  net stream (the object the 772 table measured). Beside it, **A\*** — the
  ensemble that TRADES the averaged position (position `p̄_t` = mean of member
  positions; cost `c/2 · |p̄_t − p̄_{t−1}|`). A\* is never charged more than A
  (triangle inequality), so A is a lower bound on the ensemble's net result;
  the size of the gap is reported (K5), and the decision is read on A.
* **B** — pooled: one member per family, the argmax of the mean development
  Sharpe across the instruments present, the tie-break `(score, key)` as
  `fit_arms.arm_table` has it.
* **C(L)** — the cost-conditional rule: a cell whose round trip `c` is below
  `L` takes A, otherwise B.
* **C2** — the literature's own cost-conditional design, measured as a
  comparator: the ensemble over the members whose annualised cost drag on the
  FIT span, `(round trips per year × c) / σ_annual`, in Sharpe units, is at
  most ONE THIRD of the estate's ruled pass bar (`fit_arms.PASS_BAR` 0.5 →
  0.1667); members above it are excluded with that reason (`omitted`), and a
  cell with no member left takes its cheapest member. The fraction is Carver's
  rule (§5); the Sharpe it is a third of is the estate's own bar, not a new
  number.

**0.3 The rule for the level, fixed now.**

For each `c` in G: select B's member per family on FIT (mean FIT Sharpe across
instruments), evaluate B and A on VALIDATE, and take
`d(c)` = the paired mean over the 110 cells of (B's VALIDATE Sharpe − A's
VALIDATE Sharpe). **L is the first zero-crossing of `d(c)` going up in cost**,
linearly interpolated in `c` between the two adjacent grid points whose signs
differ. If `d(c) ≤ 0` at every point, L = ∞ (C is A everywhere). If
`d(0) > 0`, L = 0 (C is B everywhere). Reported beside it, never used to choose:
the crossing of the per-cell MEDIAN difference, and the crossing with A\* in
place of A.

**0.4 The holdout read (the only one) and the verdict table, fixed now.**

At the registered per-instrument costs, per cell on the HOLDOUT: A, B (its
member selected on the FULL development span, as the 772 table did), C(L),
C(L/2), C(2L), C2. `se` is the paired standard error over cells of the stated
difference (n = 110).

| reading | verdict |
|---|---|
| mean(C(L) − best of A, B) ≥ +1 se | **C WINS** |
| within ±1 se | **INDISTINGUISHABLE** |
| ≤ −1 se | **C LOSES** |
| mean(C(L/2)) and mean(C(2L)) each within 1 se of mean(C(L)) | the line is **STABLE**; else **KNIFE-EDGED** |
| C2 − C(L) ≥ +1 se | C2 replaces C(L) as the cost-conditional candidate |

**Recommendation rule, fixed now:** C (or C2 under its row) only if WINS and
STABLE. Otherwise the better pure policy if it beats the other by at least 1 se
on the holdout at registered costs; otherwise A, by the tie-break the F24 note
stated (the arm that spends no selection trial). Each of the three outcomes is
already a sentence in §9 below, filled in by the measurement and not by me.

**0.5 Materiality is against the quantity's own noise**, as the pre-registration
memory requires: 1 se of a paired mean over 110 cells is about 0.02 Sharpe on
the 772 table, and a difference smaller than that is noise whichever way it
points.

**0.6 Invariants of the gate `scripts/mc_f12_ensemble_rule.py`.**

* **K0** derived streams equal `single_returns` on every cell at one cost.
* **K1** `d(c)` is non-decreasing in `c` on the planted worlds (cost can only
  hurt the policy that trades more), and its sign on the data is reported per
  grid point.
* **K2** on planted worlds whose truth is known (0.7), the rule's L lies on the
  correct side of the world's cost: above it on E-worlds (the ensemble should
  win), below it on P-worlds (pooled should win), in at least 90% of worlds.
* **K3** the null is calibrated: on edge-free planted worlds, C(L)'s holdout
  pass rate at `PASS_BAR` is within 3 binomial standard errors of the analytic
  unselected rate at that holdout length (the fit-arms gate's J1, applied to
  the rule end to end, so choosing L cannot leak the holdout).
* **K4** neighbour stability as in 0.4, reported on data; asserted on the
  planted worlds (L/2 and 2L must not change the policy picked on E- and
  P-worlds).
* **K5** A\* ≥ A net of cost on every cell at every cost (the overcharge
  identity holds in the shipped arithmetic).

**Plants (each rebinds ONE shipped function, restores it in `finally`, and
consumes the identical worlds at the identical seed as its GREEN twin):**

* `--plant-pooled-by-default` — the rule charges the ensemble's cost TWICE, so
  `d(c) > 0` from the first grid point and L = 0: the rule picks pooled on
  E-worlds. **K2 RED.** (The world where the ensemble should win and the rule
  picks pooled.)
* `--plant-ensemble-cost-free` — the ensemble's stream is averaged from GROSS
  member streams whatever `c`, so `d(c) ≤ 0` everywhere and L = ∞: the rule
  picks the ensemble on P-worlds. **K2 RED.** (The reverse.)
* `--plant-line-on-holdout` — `d(c)` is read on the HOLDOUT instead of
  VALIDATE. **K3 RED** (the pass rate rises above the unselected rate).

Seeds: fixed 20261019; `--seed` fresh on the day; `--twice` diffs two runs.

**0.7 The planted worlds (0.7 is cited by K2).** Four instruments, two families,
five members each. A latent trend `s_t` (an AR(1) sign process); member `i`
holds long when a smoothed, noisy read of `s_t` is positive, with member-specific
smoothing length (speeds 1, 2, 4, 8, 16 bars) and independent read noise, so
members share the signal and differ in timing — the ensemble diversifies the
timing noise (gross gain) and trades at the members' mean turnover, while the
slowest member trades least. The bar return is `μ·s_t + ε_t`. The truth of each
world type is MEASURED IN POPULATION, not assumed: one 200,000-bar world per
type at seed 0 gives the cost `c*` at which the best single member's net Sharpe
overtakes the ensemble's; E-worlds are run at `c*/8` and P-worlds at `8·c*`,
and both figures are in the artifact. Edge-free worlds for K3 set `μ = 0`.

**0.8 The two sub-questions, measured on the same cells (gross, so no cost
convention enters a correlation).**

* **(a) The merge window.** Pairwise Pearson correlation of every member pair
  in every cell on FIT, on the full development span, and on the HOLDOUT (read
  for this statistic only; the look is the same recorded reservation). The
  merge set at 0.95 on each window; Jaccard overlap of the dev set with the
  holdout set, and of the FIT set with the holdout set; the share of pairs that
  cross the line between windows; Fisher-z standard error of ρ at 0.95 for
  each window length. **Reading rule, fixed:** the development span is
  recommended unless the FIT window's overlap with the holdout beats the
  development span's by at least 0.05 Jaccard (a priori).
* **(b) The merged member's trial count.** The estate's ruled count is
  CLUSTERED (R-CL-23 through `trial_clustering.cluster_trials`, ONC on lower-tail
  correlation) and the door's earlier-look count is a Slepian block at the
  grid's least-correlated pair (addendum 720). Measured: for N members at
  pairwise ρ ≥ 0.95, the expected maximum of N correlated standard normals
  against one (the size of the "extra trial" a merge hides), by simulation at
  N = 2, 3, 5 and ρ = 0.95, 0.98, 1.0; and whether `cluster_trials` on a real
  cell's members places every merged pair in one cluster. **Reading rule,
  fixed:** a merged member counts as the number of CLUSTERS its members occupy
  under the ruled method — one where the clustering agrees with the merge
  line, which is measured, not assumed.

**0.9 What this pre-registration cannot do.** It fixes how the level is chosen
and how the result is read. It cannot make 110 cells on one holdout split into
more than one point on the curve the F24 note named (the arms' ordering is a
function of sample size); the instruments' registered costs cluster at 5–11 bps
and 160, with nothing between, so the line between those is interpolated from a
UNIFORM sweep and not from an instrument that trades there; and two of the five
registered costs are upper bounds (R-F12-1, R-F12-3).

*(Sections 1–10 below are written AFTER the run; §0 is not edited after this
commit except by dated strike.)*
