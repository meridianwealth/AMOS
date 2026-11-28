# R-CL716: G6-2 gates nothing. Where should it gate? Stations 1 to 3, the drill's research legs, and one ask

Session A3, worktree wt-A3, 2026-11-16. Cluster F181-G62-GATES-NOTHING, row CL-716.
RESEARCH ONLY, because the cluster is ruling-blocked (`fold_claim.py` refuses a claim:
"no ruling given yet"). Nothing is built here. The gate is
`scripts/mc_cl716_g62_money_path.py` (pre-registered at 61fa17a6, trial 2 at a9b49373).

## Route (R4)

**The claim** (vault `05-build/open-items.md`, row CL-716): *"G6-2 edge bound is now
computed as ruled ... but gates nothing: the only reader, the allocator's eligibility
test, has no production caller, and the T1-to-T2 promotion gate tests no returns, so no
strategy is held from live money by G6-2"*, and the row's ground: *"section 43 makes
G6-2 a condition of edge before live money"*.

- Step 2 (docstrings): `adaptive_apex/testing/scheduler.py` `eligibility_from_evidence`
  reads `g62_lower_95` and refuses until the window closes. `allocate`'s docstring
  names "the future production caller". `promotion_judge.t2_promotion_gate`: *"No
  returns anywhere (T-R11)."* Confirmed 2026-11-16 at 4016f166: no caller of
  `allocate(` outside `health/stage_plants.py`, and no reader of `g62_lower_95`
  outside `scheduler.py`, the plants and research scripts.
- Step 3 (provenance and its scope): **this step answered.** ARCH-06 §43
  (vault `01-architecture/S43-governance-gates.md`):
  * *"G5 | Capital or external-user exposure. Authorises non-zero capital. Micro-live
    requires G4 and G5"*;
  * *"G6 | Scale increase. Confers A4"*;
  * *"G6 evidence bar. Four requirements, all necessary"*, of which *"G6-2 REALISED
    EDGE"* is one;
  * *"G6-1 CAPITAL RETENTION. Capital preserved over the Stage-2 operating window"*.
  So G6-2 is a condition of **scale**, not of first money. Its evidence is gathered
  during Stage 2, which is micro-live.
- **R4 clause (a): a contradiction between two owners IS the finding.** The row's
  ground ("before live money") disagrees with §43 ("Scale increase"). §43 owns the
  definition. The row's first half stands: G6-2 is computed and gates nothing. Its
  premise does not: G6-2 is not owed before the pilot.
- Step 5 (what actually happened): real orders leave only at the t2-envelope-v1
  pilot. `data/tester/t2_envelope_v1.json` (addendum 183, ruled 2026-09-03): pilot GBP
  25 per strategy, `max_concurrent_pilots` 40, ceiling GBP 1,000, *"chosen by the slot
  allocator in T2-gate order"*. `scripts/t2_live_run.py` (near line 1252):
  framework sizing *"Nothing here places an order: the pilot path below is
  unchanged"*. The ramp above the pilot, `testing/t2_live_gate.next_ramp_step` (T-R6:
  25/50/100% of target, monthly, *"on measured cost evidence only"*), has **no
  production caller** (searched adaptive_apex/, scripts/, tools/).

## Differential

1. **G1: G6-2 is missing before first money** (the row as written). Ruled out by
   §43. G5, not G6, authorises non-zero capital, and G6-2's own window is the Stage-2
   window. Gating the pilot on G6-2 asks for evidence that only the pilot can produce.
2. **G2: G6-2 is missing on the path that would raise size above the pilot.** That
   path has no caller today, so no money is mis-sized TODAY. Its design (T-R6) steps on
   cost evidence alone. The day it is wired, every holder scales in 63 bars with G6-2
   never asked: the MC's O0 scales 100% of nulls.
3. **G3: the CL-704 build line refuses every slot, pilots included, until the window
   closes.** That clause was not ruled in addendum 1198, which ruled the single look and
   the 30-observation floor. If the allocator gained the production caller the envelope
   names, no strategy would get a pilot for 60 months.

Evidence that separates them: §43's text (G1 against G2), the caller searches (G2 is
latent, not live), and the scheduler docstring against addendum 1198 (G3).

## Gap (R3)

**What is missing:** a G6-2 guard on the step from the pilot to any larger size, and
a split between pilot eligibility (G5, envelope-bounded, no G6-2) and scale eligibility
(G6-2 met at the window close).
**What the system does today without it:** it places only GBP 25 pilots (so nothing is
mis-sized yet). Its only G6-2 reader refuses ALL slots until bar 1,260, and the ramp,
once wired, would scale on cost alone.

## Classification

Money and a venue-order path, plus the reading of a settled ruling (T-R11, §43,
addendum 1198, addendum 183): **STOP, park for the sitting.** One ask via
amos-assistant.

## Pre-mortem

*Assume O3 shipped and failed a month later. Why?*
(a) Someone wires `next_ramp_step` through a path that bypasses the guard.
Mitigation: put the guard IN `next_ramp_step` (or its single caller), plus a plant
that calls the ramp with G6-2 unmet.
(b) Pilot slots fill with nulls for 60 months and starve real candidates. The 40-slot
cap binds. Mitigation: O3v, where a window-closed G6-2 failure vacates its pilot
slot (MC: null pilot-years 6.0 to about 5.0).
(c) Someone reads the GBP 1,000 ceiling as "no-edge money is fine". The ceiling is
ruled (addendum 183), and losses on it are the price of measuring cost (T-R6).

## Research, graded

| Grade | Source | Finding used |
|---|---|---|
| A | Bailey & López de Prado 2012, "The Sharpe Ratio Efficient Frontier", *J. Risk* 15(2) (minimum track record length) | the bars needed to confirm SR > 0 are n ≈ (z / SR)². At annual SR 0.56 to 0.90 that is 8 to 21 years (R-CL666, Research). A pre-pilot G6-2 gate holds money for at least the window, and usually forever. |
| A | Evans 2010, "Mutual Fund Incubation", *J. Finance* 65(4) 1581-1611 | selecting on a short incubation record buys a performance reversal (incubated funds beat by about 3.5% risk-adjusted, and it disappears after opening). **Supports gating SCALE on a pre-registered window**, not on early results. |
| A | Aggarwal & Jorion 2010, "The performance of emerging hedge funds and managers", *J. Fin. Econ.* 96(2) 238-256, **arguing the other way** | the outperformance is in a fund's first 2 to 3 years, and each extra year of age costs about 42 bps. Waiting for a long record forgoes early alpha. Answered by O3: the pilot runs from day 0, so early edge is measured with money, and only scale waits. It also bounds O3: at our GBP 25 pilot, the early-alpha argument buys measurement, not returns. |
| A | §43 itself (G6-2 window clause; "CAPITAL SCALE DOES NOT SHORTEN THE WINDOW") | scaling early does not shorten the evidence window. So holding scale to the window costs no evidence, and holding the PILOT to it costs all of it. |
| B | our own code's ruled text: `t2_envelope_v1.json` (addendum 183), `t2_live_gate.py` T-R6, `promotion_judge.py` T-R11, `scheduler.py` | what each path does. Not an external source; it shapes the options. |

## Reconciliation

- **Code** (what runs): pilot-only money, no G6-2 anywhere on a money path, and the
  ramp unwired.
- **Vault/ruled** (what was intended): §43, where G6-2 gates scale (G6) and G5 gates
  capital. Addendum 183's envelope fills pilots in T2-gate order. T-R11: T2 does not
  re-verify edge. Addendum 1198: a single look and a floor.
- **Research**: confirm scale on a pre-registered window (Evans), and fund early at
  small size (Aggarwal & Jorion).
- **Where they disagree, and why:** (1) the fault row's "before live money" against
  §43 is **a stale reading of the document**: the row was drafted from G6-2's text
  without G5/G6's gate table. (2) The CL-704 line "no slot until the window closes"
  against addendum 1198 is **an unbuilt intent read too widely**: the ruling scoped the
  look, and the build extended it to pilot slots. (3) The ramp without G6-2 against §43
  is **an unbuilt intent**: T-R6 was written for cost, and G6 was never wired to it.
  The reconciled picture is O3.

## Measurement on our stores

Derived from data 2026-11-16 (read-only): `data/tester/t2_envelope_v1.json` (the bound).
The caller searches are in Route. No store records a size above the pilot; the
ramp has no caller, so there is nothing to measure there.

## Simulation (pre-registered; trial 2 GREEN)

`scripts/mc_cl716_g62_money_path.py`, R24 in its docstring. Seeds 716 and 1203 are
fixed; 20261116 is fresh. 4,000 nulls and 2,000 real edges per cell, normal and t(3)
tails.

- **Trial 1, RED** (61fa17a6, `artifacts/cl716/mc_cl716_2026-11-16.json`). K1 held
  (0 disagreements against the built `evidence_sizing` → `eligibility_from_evidence`
  path). K3, the plant, held. K2 was mis-specified: "Wilson upper ≤ 0.025" cannot
  hold for a test of exact nominal size. It stands as a counted trial.
- **Trial 2, GREEN** (pre-registered a9b49373,
  `artifacts/cl716/mc_cl716_trial2_2026-11-16.json`). K2' (CL-666's control form,
  Wilson lower ≤ 0.025, plus path-for-path equality of O3's and O1/O2's scale
  decisions) held. **Disclosed:** trial 2 first executed before its pre-registration
  had committed. A shell chain ended in `tail`, which masked safe_commit's refusal on
  a moved HEAD. That output was set aside; the committed code was re-run on the same
  seeds and is byte-identical in rows and verdict.

| Figure (3 seeds, both tails) | O0 as designed | O1/O2 (G6-2 gates pilot) | **O3 (G6-2 gates scale)** | O3v |
|---|---|---|---|---|
| nulls reaching scale, zero drag | **100%**, at bar 63 | 2.1 to 2.6% at 1,260 | **2.1 to 2.6%** (same paths) | same |
| nulls reaching scale, drag -0.25 SR | 100% | 0.45 to 0.70% | 0.45 to 0.70% | same |
| real SR 0.56 reaching scale by bar 1,512 | 100% | 23.7 to 25.2% | 23.7 to 25.2% | same |
| real SR 0.90 reaching scale | 100% | 51.1 to 54.1% | 51.1 to 54.1% | same |
| real edges given ANY money | 100% from bar 0 | **24 to 54%, from bar 1,260** | 100% from bar 0 | 100% from bar 0 |
| null pilot P&L per strategy over 6 y, GBP (median / p05), drag -0.25 | -5.5 to -6.2 / -21.5 to -22.0 | 0 / 0 | -5.5 to -6.2 / -21.5 to -22.0 | -4.9 / -19.1 to -19.5 |
| null pilot-years per strategy | 6.0 | about 0 | 6.0 | about 5.0 |

**What it says:** O1/O2 buy **no** reduction in false confirmation to scale over O3,
because it is the same single look. They withhold the pilot, and with it T-R6's cost
measurement, from every strategy for 5 years. They also withhold it forever from the
46 to 76% of real edges G6-2 does not confirm. O3's only extra exposure is the pilot
itself, already bounded at GBP 25 a strategy and GBP 1,000 a book by addendum 183.
O0-as-designed is the live hazard: wire the ramp, and every null scales.
Scenario coverage: the research's cases (short-record reversal; early alpha; window
length) are all represented: reversal = nulls (K2'), early alpha = real edges'
first-money row, window length = the 1,260-bar look.
Not modelled: costs beyond the -0.25 SR drag, including the pilot's flat fees, which
dominate at GBP 25. They were accepted by the envelope ruling and are T-R6's object.

## Break-test before adopting (the seven), for O3

1. **Reused holdout:** none. The single look reads the first 1,260 forward bars once,
   and the pilot does not select on returns (T-R11), so nothing re-reads the window.
2. **Hindsight labels:** none. Labels exist only in the simulation.
3. **Small N per cell:** 4,000 and 2,000 per cell; the Wilson half-widths are about
   0.5 pp on nulls.
4. **Uncounted trials:** trial 1 RED and trial 2 are both counted. The pre-commit
   execution of trial 2 is disclosed above and is identical.
5. **Cost differences:** the flat pilot fees are not modelled (see above). They do not
   move any scale decision.
6. **A settled ruling it re-opens:** O3 re-opens none. It is §43's own G5/G6 split,
   it keeps addendum 1198's single look and floor and addendum 183's envelope, and it
   leaves T-R11 untouched. It does **narrow a CL-704 build line** (the window-closed
   refusal applied to pilot slots), which 1198 did not rule; the narrowing is in the
   ask. O2 re-opens T-R11. O1 contradicts addendum 183's "chosen by the slot allocator
   in T2-gate order" in effect.
7. **An existing module it duplicates:** none, provided it reuses
   `scheduler.eligibility_from_evidence` as the scale test and `governance/authority.py`'s
   Stage 2/3 split (MICRO_LIVE = A3, G6 = A4). No new bound and no new number.

**Agreement:** code, vault and research agree on O3. The single disagreement, the
fault row's "before live money", is the row's stale reading of §43 (clause a), and the
MC shows the stricter reading buys no protection at scale.

## For Hussain, via amos-assistant (not resolved here)

**CL-716: where G6-2 gates. Recommendation: (3).**
- (1) The allocator on the money path, as built: no money of any size until G6-2 is met
  at 60 months.
- (2) A G6-2 leg in the T2 gate: the same effect, and it re-opens T-R11.
- **(3) G6-2 gates SCALE (§43 G6), and the pilot stays on G5 and the ruled envelope.**
  Build: (a) a guard in `t2_live_gate.next_ramp_step`, and on any path that sizes above
  the t2-envelope-v1 pilot, that refuses unless `eligibility_from_evidence` is met;
  (b) pilot-slot eligibility drops the "window must be closed" clause (CL-704's line,
  not ruled in 1198), keeping the floor; (c) optionally **O3v**: a window-closed G6-2
  failure vacates its pilot slot (null pilot-years 6.0 to about 5.0; it costs real edges
  that fail G6-2 their post-window cost measurement).
- Figures: false confirmation to scale 2.1 to 2.6% under (1), (2) and (3) alike. Under
  (1) and (2), 46 to 76% of real edges never get a pilot. Under (3) no-edge exposure is
  capped at GBP 25 a strategy and GBP 1,000 a book (addendum 183).
- The break-test (seven checks): above. Nothing re-opened by (3).

## 9. BUILT as ruled (2026-11-16, session A3), and one figure corrected

**Ruling.** Hussain, *"recommendation taken"*. The ledger note under addendum 1231
(0331654a) adopts option (3) parts (a) and (b). (3v) is NOT adopted.

**What was built** (claim at dba19475):
- `adaptive_apex/testing/t2_live_gate.py`:
  - `ScaleNotAuthorised` (a `LiveGateClosed`).
  - `require_g62_for_scale`, which asks the one owner, `scheduler.eligibility_from_evidence`.
  - `order_notional_gbp`: at or below the pilot, no G6-2; above it, G6-2 must be met.
  - `next_ramp_step` now takes `evidence` with no default, and asks G6-2 before any
    step. Every ramp state is above the pilot.
- `scripts/t2_live_run.py` `main`: T2's order notional, live and `dry_order` (which
  `scripts/loop_bars.py` sends), now comes through `order_notional_gbp`.
- `adaptive_apex/testing/scheduler.py`: `pilot_eligibility_from_evidence` (SIZED, the
  floor; no window). `allocate` reads it for its slots, which are the envelope's
  pilots. `eligibility_from_evidence` is unchanged in substance and is now named as
  the scale test.

**Every path that could size above the pilot, searched 2026-11-16** (order call sites
in adaptive_apex/ and scripts/):
- `t2_live_run` and `loop_bars` size at the pilot, now through the guard.
- `run_live_loop` is hard-wired validate-only.
- `run_live_bot` is the legacy single-instrument bot, outside T2 (`config/system.yaml`
  live.enabled false, quantity 0.001).
- `framework_deployment.deploy` sizes the deployed book as a COST BASIS only and
  places nothing (addendum 665, decision 3). It is deliberately not guarded: its size
  prices the forward gates and is never ordered.
- The ramp is guarded in itself.

**What the mechanism does that the check does not require (R3):**
- the guard is in the ramp function itself, not at a caller, with no default, so a
  future caller cannot skip it;
- one sizing function decides T2's order notional, so a later change of the notional
  cannot exceed the pilot without G6-2;
- the pilot/scale split is named in the scale test's own docstring, so the next
  reader sees which test is which.

**Plants.** `tests/test_cl716_g62_gates_scale.py`, 11 tests. Run on base code
(dba19475, exported with git archive, with an import shim in the copy only), 10 fail
per node. The one that passes there is the twin that must hold either way (a
below-floor holder gets no pilot). With the build, 11 of 11 pass.

**Re-score through the BUILT guard** (inline, seed [20261116, 731]):
- nulls: scale allowed at bar 1,512 for 17 of 600 (2.8%);
- SR 0.90 edges: 148 of 300 (49%);
- a ramp step before the window closes: 0 of 900.

These agree with trial 2's O3 (2.1 to 2.6% and 51 to 54%) within sampling.

**Correction to a figure presented in the ask** (R4 step 3, scope of my own figure).
Section 7's row *"real edges given ANY money: (3) 100% from bar 0"* is true of T2's
pilot as it runs today, which does not go through the allocator. Once the allocator
fills pilot slots, a slot also needs a SIZED block. That is addendum 1198's clause
(1), kept by the ruling: a non-positive running mean is sized zero. At bar 60, 203 of
300 SR 0.90 edges and 302 of 600 nulls were SIZED. So under (3), first money through
the allocator follows the evidence sizing's sign, not "day 0 for all". The ranking is
unchanged: (1) and (2) still give no money before bar 1,260, and no money ever to the
46 to 76% that G6-2 does not confirm. Relayed to amos-assistant with the hand-off.

**Changed tests (by function identity), as the ruling requires:**
- `tests/test_t2_live_gate.py` `test_a_ramp_step_needs_all_three_and_no_alarm`: its
  holder now carries met G6-2 evidence.
- `tests/test_scheduler.py` `test_a_callers_eligible_flag_is_overridden_never_restored`:
  the override is now the floor's, via an unsized block, not G6-2's.

**Agreement:** the built path reproduces the ruled option's figures. The one
disagreement, the first-money row, is my own figure read past its scope, and it is
corrected above.
