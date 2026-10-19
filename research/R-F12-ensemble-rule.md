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

*Dated strike on §0.7, 2026-10-19, before any real cell was read:* ~~"A latent
trend `s_t` ... members share the signal and differ in timing"~~ — one latent
gave no E-world: in population the ensemble never beat its slowest member
gross on 7 of 9 (persistence, read-noise) pairs and by under 0.05 Sharpe on the
other two. The planted world now has THREE latent components, member `j`
reading component `j mod 3` with its own speed, so the ensemble holds all of
the signal and each member a part (`synth_cell`'s docstring carries the same
note). Persistence 0.95, read noise 0.5, drift 0.01 per unit drive — chosen so
the population margin clears one world's sampling noise, and recorded. The
rule, the sweep, the split, the verdict table and the plants are unchanged.

## 1. Route (R4, in order)

Not a defect claim: the claim being routed is the ruling's own question, with
its file and quote — `research/R-F12-registered-costs.md` §6, *"a rule that
pooled by default and ensembled only below some round-trip level would be a
THIRD design, and the level would be a new number in a decision path"*, held by
Hussain on 2026-10-19 with "hold and research".

1. **Our own cached data.** The same five series the 772 table stood on (AMD
   9,234 bars to 2026-10-16; BTC 5,896; EURUSD 9,700; SPY 8,487; XAUUSD
   10,001). The registered costs on 2026-10-19: AMD 10.71, BTC 160.00, EURUSD
   5.40, SPY 8.68, XAUUSD 10.48 bps round trip — nothing trades between 11 and
   160 bps, which §0.9 named before the run and §5 returns to.
2. **The failing thing's own docstring.** `fit_arms.py`: *"the arms' ordering
   is a function of sample size and this table is one point on that curve"*;
   `spec_ensemble.py`: the average is *"over the variant RETURN streams, which
   for the estate's long-only single-instrument rules is identical to averaging
   their positions"* — true gross and FALSE net of cost (§5.3).
3. **Provenance and scope.** CL-51's 0.95 is Carver's, a priori; the 772
   table's costs are the registry's at one lookup size, two of them upper
   bounds.
4. **Who consumes.** Nothing yet: `spec_ensemble.ensemble` has no caller
   outside `fit_arms` and tests (CL-51); the loop judges `GRIDS[family][1]`.
5. **The store.** `data/trials/holdout_reservations.jsonl` — the five looks of
   2026-10-08 and 2026-10-16 and now this run's (§12).
6. **The ledger.** Addenda 767 (option D), 772 (the table), 720 (the Slepian
   block count), R-CL-23 (clustered trials), R-CL-17/18 (tail clustering, ONC).
7. **External research** for the combination-under-costs question (§4).

## 2. Check what exists

`tools/capability_inventory.py --check`: *speed limit* → `adaptive_apex/research/robustness_gate.py`
already carries Gate 1's door 5, `cost_speed_limit` — cost in SR/yr against a
family ceiling, **CANNOT_EVALUATE today** because no family ceiling is measured,
with Carver's figure graded B and barred from standing in for a schedule; and
`scripts/mc_size_verdict.py` arm 6 used the same one-third rule as a 3× cost
margin on capture (2026-09-22). *ensemble* → `spec_ensemble.py` (the station),
`fit_arms.py` (the five arms), `creation_route.py`. *trial count* →
`trial_clustering.cluster_trials` (R-CL-23's clustered count, ONC on the lower
tail), `cross_rule_door.effective_looks` (the Slepian block, addendum 720),
`deflated_sharpe.effective_trials` (Kish, unwired). **So the comparator C2 is
door 5 applied at the member level, not a new idea, and sub-question (b) has a
ruled owner already — the question is whether that owner agrees with the merge
line, which §6 measures.** Nothing here builds a second copy of any of them.

## 3. Differential, gap, classification, pre-mortem

**Differential** (what would make the 772 table's reading a cost effect rather
than a fitting-policy effect): (i) the ensemble loses at 160 bps because
averaging a grid trades more — the F24 reading; (ii) the ensemble loses because
the station is CHARGED more than it would pay — the net-stream average charges
the mean member turnover, not the averaged position's; (iii) BTC is one
instrument with no edge in any arm and the gap is noise. §5 separates them: (ii)
is real and is 0.027 Sharpe of the 0.038 gap at registered costs (half of BTC's
0.176); (i) is the rest and is monotone in cost on the uniform sweep; (iii) is
refuted — the holdout curve crosses between 10 and 20 bps on all 110 cells with
t over 2 on both sides.

**Gap (R3).** Missing: a rule that says which object the creation judge sees
for a cell, as a function of something known at spawn. Today in its absence:
the judge sees `GRIDS[family][1]`, the cited default, which the 772 table puts
LAST of five at every cost level. **What a rule does that the table does not
require:** it is evaluable at spawn from the cell's charged cost
(`cell_cost`, F10) with no look at returns, so it adds no trial.

**Classification.** Not a venue order, not the universe or compliance, not a
§51 / §46.3 amendment, not an append-only rewrite, not an external send. The
level L IS a new number in a decision path, which is why it is derived by a
pre-registered rule and presented, never adopted. **Research only; nothing is
built.**

**Pre-mortem — "this ruling failed in a month: why?"** (a) An instrument
registered between 12 and 48 bps appeared (a US small-cap at a wide quote, a
thin fx cross) and the line was read as measured there — it is INTERPOLATED
from a uniform sweep; no instrument in the five trades there (§5.2). (b) The
station was wired charging the averaged position and the ensemble's live cost
came in below the table's: the table is a lower bound on A by construction
(§5.3), so the error is in the conservative direction. (c) A cost correction
moved an instrument across the line after spawn: the policy is frozen at spawn
with the cost it was read at (R-CL-22: a change is a new spawn). (d) The cache
grew and the holdout boundary moved: the look is dated and reserved (§12).

## 4. Sources, graded both ways

| grade | source | what it says | side |
|---|---|---|---|
| A | Smith & Wallis, *Oxford Bulletin of Economics and Statistics* 71(3) 2009, "A simple explanation of the forecast combination puzzle" (abstract read on the publisher's RePEc listing; paraphrased) | the simple average beats estimated-weight combinations because of finite-sample error in the combining weights; the advice to ignore error covariances when weighting is supported | FOR the equal-weight ensemble (A) |
| A | DeMiguel, Garlappi & Uppal, *Review of Financial Studies* 22(5) 2009 (abstract, quoted from the listing) | of 14 optimising models *"none is consistently better than the 1-N rule in terms of Sharpe ratio, certainty-equivalent return, or turnover"*; the estimation window needed to beat 1/N is about 3,000 months for 25 assets | FOR equal weights, and the mechanism — estimation error — again; AND it names TURNOVER as a dimension, which is where cost enters |
| A | Genre, Kenny, Meyer & Timmermann, *Int. J. Forecasting* 29(1) 2013 (already in `fit_arms.py`, quoted from source) | equal weighting is *"optimal in population only under strongly restrictive assumptions"* | AGAINST (A) in population |
| A | Pesaran & Smith, *J. Econometrics* 68 1995 (cited, not quoted; in `fit_arms.py`) | pooled estimators are inconsistent under coefficient heterogeneity | AGAINST pooling (B) |
| A | Bajgrowicz & Scaillet, *J. Financial Economics* 106(3) 2012 (abstract, quoted from the listing) | on 7,846 technical rules over 1897–2011, *"even in-sample, the performance is completely offset by the introduction of low transaction costs"*; the BREAK-EVEN cost — the one-way cost at which a rule's excess return is zero — is the standard object, used also by Bessembinder & Chan 1998 | the METHOD this note uses for the level: a break-even cost read off a sweep. And a warning against every arm here: all five are technical rules |
| B | Maurer, Pezzo & Taylor (with Filippou in the 2020 version), "Importance of transaction costs for asset allocation in foreign exchange markets", AFA 2020 / SSRN working paper (abstract; not peer-reviewed as read) | rules of thumb that cut costs — equal weighting, trading less often, rebalancing bands — *"are inefficient because adverse effects on before-cost performance dominate the cost savings"*; a cost-aware optimisation does better | AGAINST equal weighting as a COST remedy: it is the one source read that argues the ensemble should not be chosen for cost reasons. Its optimiser needs the cost inside the objective, which is C2's shape, not C(L)'s |
| B | Carver, *Systematic Trading* (Harriman House, 2015), ch. 12 "Speed and Size" (quoted through CXO Advisory's notes; the book is sold by its author, who ran a managed-futures book) | *"I recommend that you set a speed limit; a maximum expected turnover you will allow your systems to have"* and the cost of an instrument's system *"should be at most one-third ... of a conservative estimate of the pre-cost Sharpe ratio"* | FOR a cost-conditional design — but Carver's is a CEILING per rule variation (C2), not a switch to a single pick (C) |
| D | this note §5 (own measurement, 110 cells, one holdout) | the holdout crossing lies between 10 and 20 bps; the rule's dev-internal line is 24 bps; C(24) is indistinguishable from B; the station as measured is overcharged 0.027 Sharpe | the data leg |

**Agreement:** (step 15) the three legs agree that the choice is a cost
question and disagree on what the cost-conditional object should be. The
forecast-combination leg (A grade) says average, and says WHY the average wins
— estimation error — which is a reason that weakens as n grows and not a
reason that cost removes. The cost leg (Bajgrowicz-Scaillet, Maurer et al.)
says the break-even is the object and that equal weighting is not a cost remedy.
Our data agree with both: gross the ensemble wins (t 2.7 over pooled on the
holdout), the gap reverses between 10 and 20 bps, and the rule that splits on
cost recovers almost all of pooled's net lead — but not more than pooled, because
the only instrument above the line is BTC and the only instrument where the
ensemble loses BELOW the line is EURUSD, where no arm has an edge at all. **The
disagreement that is the finding:** Carver's design and door 5 both say the
cost-conditional object is a member CEILING inside the ensemble (C2), and C2
measured level with C(L) and with B (every pairwise t under 0.3) — on these
cells the three cost-aware designs are one design, and the choice between them
is not a measurement anyone can make at n = 110.

## 5. Measured on this tree — `scripts/mc_f12_ensemble_rule.py --real --cl297-check --run-on 2026-10-19`

Record `artifacts/mc_f12_ensemble_rule_2026-10-19_real.json` (its planted
section is a 2-world smoke; the gate proper is §7's record). 110 cells, every
one at a registered cost; **K0: 220 derived streams against
`single_returns`, 0 mismatches; K5: 990 (cell, cost) checks, 0 violations.**
The looks are reserved (§12).

**5.1 The rule's own read — `d(c)` on VALIDATE, the pooled member chosen on
FIT, paired over 110 cells (holdout unread):**

| cost (bps, uniform) | d = B − A | se | t | median | A | B | A\* | d\* = B − A\* |
|---|---|---|---|---|---|---|---|---|
| 0 | −0.036 | 0.016 | −2.3 | −0.027 | +0.228 | +0.192 | +0.228 | −0.036 |
| 2.5 | −0.032 | 0.016 | −2.1 | −0.012 | +0.211 | +0.179 | +0.212 | −0.033 |
| 5 | −0.039 | 0.016 | −2.5 | −0.018 | +0.193 | +0.154 | +0.196 | −0.042 |
| 10 | −0.028 | 0.016 | −1.8 | −0.017 | +0.158 | +0.130 | +0.164 | −0.034 |
| 20 | −0.009 | 0.018 | −0.5 | −0.015 | +0.089 | +0.080 | +0.099 | −0.020 |
| 40 | +0.033 | 0.024 | +1.3 | 0.000 | −0.050 | −0.017 | −0.028 | +0.011 |
| 80 | +0.161 | 0.039 | +4.2 | +0.068 | −0.318 | −0.157 | −0.276 | +0.119 |
| 160 | +0.373 | 0.067 | +5.6 | +0.212 | −0.802 | −0.429 | −0.720 | +0.291 |

**L = 24.4 bps** (the first crossing, between 20 and 40). Reported beside it:
the median's crossing is 40.0 bps and the A\* crossing 32.8 bps — all three
between 20 and 40, none knife-edged against the grid.

**5.2 The holdout, read once, at the registered costs:**

| policy | mean | median | P(>0.5) | P(>0) |
|---|---|---|---|---|
| A (ensemble, as the station charges it) | +0.177 | +0.255 | 28.2% | 62.7% |
| A\* (the ensemble trading its averaged position) | +0.205 | +0.260 | 28.2% | 62.7% |
| **B (pooled)** | **+0.215** | +0.258 | **32.7%** | 64.5% |
| C(24.4) — A on 88 cells, B on BTC's 22 | +0.212 | **+0.261** | 30.0% | **65.5%** |
| C(12.2), C(48.8) | +0.212 | +0.261 | 30.0% | 65.5% |
| C2 (speed-limited ensemble) | +0.211 | +0.266 | 28.2% | 62.7% |

Paired differences (n 110): **C − B = −0.003 (se 0.012, t −0.2) →
INDISTINGUISHABLE**; the neighbours L/2 and 2L flip the policy of **zero**
cells, so the line is STABLE by §0.4 — trivially, because no instrument's
registered cost lies between 12 and 49 bps, and that is the honest reading of
"stable" here, not a property of the data between those costs. **B − A = +0.038
(se 0.020, t 1.9)**, over the 1-se bar. C2 − C = −0.002 (t −0.2): C2 does not
replace C. **A\* − A = +0.027 (se 0.021, t 1.3)**.

Per instrument at the registered cost (A / B / A\* / C2, the rule's pick):
AMD 10.71 bps +0.466 / +0.457 / +0.473 / +0.453, A; SPY 8.68 +0.412 / +0.397 /
+0.421 / +0.401, A; XAUUSD 10.48 +0.390 / +0.374 / +0.396 / +0.385, A; EURUSD
5.40 −0.137 / −0.084 / −0.135 / −0.120, A; BTC 160 −0.245 / −0.069 / −0.132 /
−0.065, B. So C(L) is A on four instruments and B on BTC, and loses to B by
0.003 because EURUSD — where every policy is negative — prefers B by 0.053
while the three near-10-bps instruments prefer A by 0.009 to 0.016.

The holdout along the UNIFORM sweep, for the picture (B − A, paired): 0 bps
−0.039 (t −2.7); 2.5 −0.036 (−2.5); 5 −0.029 (−2.0); 10 −0.023 (−1.4); **20
+0.035 (+2.1)**; 40 +0.093 (+3.8); 80 +0.253 (+6.0); 160 +0.525 (+7.6). The
holdout's own crossing lies between 10 and 20 bps; the dev-internal rule said
24. One split, one direction of disagreement, inside a grid step.

**5.3 The station is overcharged, measured.** `spec_ensemble.ensemble` averages
NET streams, so the ensemble pays the MEAN member turnover; the ensemble that
trades the averaged position pays `c/2·|Δp̄|`, never more (K5: 0 violations in
990 checks). On the holdout at registered costs that is +0.027 Sharpe on A, and
on BTC it is +0.113 (−0.245 → −0.132): **0.11 of BTC's 0.176 gap to pooled is
the charging convention, not the trading**. With A\* in A's place, B's lead is
+0.010 (t 0.5) — inside noise. The spec's words are *"average them into the
single entry/hold/exit carried forward"*: a loop that carries one averaged
position forward pays A\*'s cost, so every ensemble figure in the 772 table and
here is a LOWER BOUND on the station. Logged through the fault door (§10).

**5.4 CL-297 did not touch the 772 table.** The shipped `real_cells` path (each
series list freed before the next) and this run's kept-alive path agree on
every (cell, arm) holdout score — 0 of 550 differ; the five arm summaries are
identical to four decimals. The fault is real (its mechanism is id reuse) and
did not fire on this call sequence; the 772 figures stand.

## 6. The two sub-questions, measured

**(a) The merge window.** Gross, 1,570 member pairs. Merged at 0.95: FIT 61
pairs, DEV 53, HOLDOUT 75; bets out of 590 members: 532 / 538 / 523. Jaccard
overlap of the merge set with the HOLDOUT's: from DEV 0.243, from FIT 0.248
(78 and 82 pairs cross the line between the windows); FIT against DEV 0.727.
Median pairwise ρ 0.743 / 0.730 / 0.737; median window 4,490 / 6,736 / 2,246
bars; the Fisher standard error of ρ at 0.95 is 0.0015 / 0.0012 / 0.0021 — the
line is estimated to three decimals on every window, so **the quarter-overlap
is non-stationarity of the correlations, not estimation noise.** By §0.8's
rule (FIT does not beat DEV by 0.05): **read the merge on the DEVELOPMENT
span.** What the instability means for the line itself: a pair merged on
development has about one chance in four of still sitting above 0.95 on the
next 2,246 bars, so the line should err toward merging LESS (0.95 over 0.90,
as the 772 note found), and a merge is a statement about the development span
that the holdout will partly undo. A fixed earlier window buys nothing and
reads less data.

**(b) The merged member's trial count.** The expected maximum of N standard
normals at pairwise correlation ρ (100,000 draws, seed-threaded): at ρ 0.95,
N = 2 → 0.121, N = 3 → 0.187, N = 5 → 0.257 standard deviations; at ρ 0.98,
0.078 / 0.122 / 0.163; at ρ 1.0, 0.00 (two INDEPENDENT trials would read 0.564).
So a pair merged at 0.95 hides at most an eighth of a standard deviation of
selection; counting it as two trials deflates for 0.56 and over-deflates; one
trial under-deflates by 0.12. **The ruled count already settles it:**
`trial_clustering.cluster_trials` (ONC on lower-tail correlation, R-CL-23 /
R-CL-18) placed the merged pairs of the 33 cells that hold one in the SAME
cluster 47 times of 53 (89%); the 6 split pairs are counted by the clustering
as two, which is the conservative side. By §0.8's rule: **a merged member counts
as the clusters its members occupy under the ruled method** — one in 89% of
the real cases, and no new counting rule is needed or proposed. R-CL-22 is
untouched: a merge changes no convention and is not a re-spawn.

## 7. The gate — planted worlds and plants

*(filled from `scripts/mc_f12_ensemble_rule.py --twice` and `--all-plants`,
records `artifacts/mc_f12_ensemble_rule_2026-10-19.json` and the three
`.planted-*.json` beside it — see the run block below.)*

**The planted truth** (one 200,000-bar world, seed 0): c\* = 65.7 bps; the
best single member minus the ensemble is −0.258 Sharpe at the E cost (8.2 bps)
and +1.998 at the P cost (525 bps). **Healthy (seed 20261019, 60 E-worlds, 60
P-worlds, 200 null worlds):** K1 OK; K2 the rule picked the ensemble on 59/60
E-worlds and pooled on 60/60 P-worlds (L median 65.8 and 69.0 bps, never ∞);
K3 on 1,600 null cells gross: C(L) mean −0.004 (z −0.36), paired excess
C − (A+B)/2 = +0.004 (se 0.003, z +1.2), pass rate 0.109 against the analytic
0.111 + 0.024; K4 the neighbours agree on 58/60 and 60/60; K5 0 of 960
violations. **`--twice`: identical.** GREEN, exit 0.

**The plants, each RED on the invariant it was built to trip:**

| plant | what it rigs | result |
|---|---|---|
| `--plant-ensemble-overcharged` | the ensemble charged the sweep's maximum whatever the cost | L = 0 in every world; the rule picked pooled on **0/60 E-worlds** — K2/E RED (K3 and K5 RED too: the rigged stream is below its own A\* everywhere) |
| `--plant-ensemble-cost-free` | the ensemble averaged from gross streams whatever the cost | L = ∞ in 60/60 worlds; pooled picked on **0/60 P-worlds** — K2/P RED (K5 RED: A\* < A at every cost) |
| `--plant-line-on-holdout` | d(c) read on the holdout | K2 and K4 look healthy (58/60, 60/60); **K3's paired excess +0.022 (se 0.003), z +6.9 — RED**; C's own mean read only z +1.38 |

**Two defects in the gate's first form, found by running its plants and fixed
before this rerun** (the first-form records are kept in the session scratchpad,
not published): (i) `population_truth` built the truth through the rebindable
ensemble name, so the overcharge plant moved the truth with it (c\* fell from
65.7 to 17.9 bps) and the consistently-wrong rule read GREEN against the moved
truth — the truth now calls the shipped station by its original binding; and
the "charged twice" plant was too weak (it halves L, which stays above an E
cost of c\*/8) and became the fixed maximum charge. (ii) The leak plant
inflated C's own null mean by one standard error (z +1.38 against a bar of 3)
because the leak acts once per world of eight cells; K3 gained the paired
excess C − (A+B)/2, whose noise is sd(A−B)/2 and which an honest pick leaves
at zero — z +6.9 on the plant, +1.2 on the twin. **Neither change touched the
rule, the sweep, the split or the real measurement**, which were run once and
stand (§5).

Records: `artifacts/mc_f12_ensemble_rule_2026-10-19.json` (healthy, twice) and
`artifacts/mc_f12_ensemble_rule_2026-10-19.planted-ensemble-overcharged.json`,
`...planted-ensemble-cost-free.json`, `...planted-line-on-holdout.json`.

## 8. Reconciliation (step 9)

**Code** judges `GRIDS[family][1]` alone and has the station built with no
caller. **Vault** (CL-45, CL-51) says adopting pooled fits is a ruling and the
0.95 line is a ruling; `amos_creation_loop_v21.yaml` says E1 with a kill
criterion was to decide pooled against per-market, and `[spec_ensemble,
regime_weight_test, "strategy with averaged rule"]`. **Research** says average
unless cost says otherwise, and that cost says otherwise above a break-even
that the data put between 10 and 24 bps. Where they disagree: the spec's edge
carries the AVERAGED rule forward unconditionally; the data say that is right
below the line and wrong on BTC. Why: the spec was written before any cost was
registered (the registry is 2026-08), so its author could not have conditioned
on one.

## 9. The verdict by the fixed rule (§0.4), the applicable sentence marked

- ~~C WINS and STABLE → recommend C(L), L as derived, with its neighbours.~~
  (did not occur: C − B = −0.003, t −0.2)
- **INDISTINGUISHABLE, and B − A ≥ 1 se → recommend B, pooled.** ← applies:
  B − A = +0.038, se 0.020, t 1.9.
- ~~Neither distinguishable → recommend A by the tie-break.~~ (did not occur
  on A as measured; it WOULD occur on A\*: B − A\* = +0.010, t 0.5 — stated,
  not used, because §0.2 fixed the decision on A)

## 10. Leftovers (every line tagged)

- The station's cost convention — `spec_ensemble.ensemble` averages net
  streams and pays the mean member turnover; the carried-forward averaged
  position pays less; +0.027 Sharpe at registered costs, +0.113 on BTC —
  logged through the fault door this session (the id is in the addendum's
  FILES line). `RULING CL-51`
- No instrument in the five trades between 11 and 160 bps, so the line is
  interpolated from a uniform sweep and its neighbours are untested by any real
  cost. `LIMIT — the five registered costs cluster at 5–11 and 160 bps`
- One holdout split, 22 cells per instrument, two registered costs upper bounds
  (R-F12-1, R-F12-3). `LIMIT — the 772 table's limits, unchanged`
- The merge set is a quarter stable across windows; whether a merge should be
  re-read when a strategy is re-judged is not asked here. `LIMIT — out of scope`

## 11. The proposal, in the ruling form — for Hussain through amos-assistant

See the hand-off message of this date (verbatim in the addendum). In one line:
**options A ensemble / B pooled / C cost-conditional at 24 bps; the fixed rule
recommends B; the break-test says C and B cannot be told apart on these cells,
A\* and B cannot either; the residual gaps are §10's.**

## 12. Reproducibility

`py -3.14 scripts/mc_f12_ensemble_rule.py --real --cl297-check --run-on
2026-10-19` on the cache of that day; the five holdout looks are rows in
`data/trials/holdout_reservations.jsonl` dated 2026-10-19 (AMD boundary
2017-06-26 of 9,234 bars; BTC 2022-08-21 of 5,896; EURUSD 2017-12-01 of 9,700;
SPY 2018-05-09 of 8,487; XAUUSD 2018-08-14 of 10,001). The planted gate:
`--twice` and `--all-plants` at seed 20261019. The merge and trial-count
measurements are the same run's `merge_window` and `trial_count` blocks.
