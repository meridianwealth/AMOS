# R-CL1384 — the CL-1039 gate pins the aux root (F101 / CL-1384)

*Session A4, worktree wt-A4, 2026-12-10. Cluster F101-SIZER-OMITS-DEPLOYED-FLAT; the row was logged by A9
(measured in wt-A9 at d6cefc86) and handed to this session by amos-assistant, first because it fails every
close whose check T selects the census. Base of this build: 0b5f87d4.*

## 1. Route (R4, in order; the step that answered)

**The defect claim, with its file and quote.** `tests/test_cl699_hermetic_aux.py`,
`test_every_forward_reaching_gate_pins_the_aux_root_or_is_declared_price_only`, fails at 0b5f87d4 with
*"these gates reach the forward leg without t0_parity.hermetic_aux and are not declared price-only:
['mc_cl1039_flat_replay']"*. `scripts/mc_cl1039_flat_replay.py` (15173e80, this session's) calls the real
`t1_paper.step_paper`, and its docstring says *"Nothing in the estate is read or written"*.

1. **Our own cached data.** `research/cl1039/r2_seed1039.json`, `r2_seed20261204.json`: the gate's recorded
   PASS runs. They say what the gate measured, not what it read.
2. **The failing thing's own docstring.** The census's comment on `PRICE_ONLY`: *"A gate that starts drawing
   from the full grid must leave this list and pin the root."* `t0_parity.hermetic_aux`'s docstring: *"For a
   gate whose judged leg registers no aux input."* The gate is that case.
3. **The provenance and its scope.** The census exists for CL-699 / CL-700 (`research/R-F22-cl698-cl700.md`):
   a gate beside a live panel read a different VIX on its two legs. Its scope is any `mc_` script matching
   `step_paper`; the gate matches.
4. **Who consumes the value.** The census test, selected by every close's check T that reaches it; the gate's
   own verdict (addendum 1613) consumed by the CL-1039 close.
5. **The store that records what happened.** `t0_parity._rule_signals` -> `with_inputs(family, ...)`:
   *"A family that reads no aux series registers nothing and runs as it always did."* The gate's one family is
   `breakout`, not in `family_scope.AUX_FED_FAMILIES` (`vrp_timing, lead_lag, low_vol_rank, volume_spike,
   aux_trend, aux_extreme`). **This step answered:** the gate reads no aux input today; the defect is the
   missing pin (or declaration), not a contaminated verdict.
6. **The ledger.** Addendum 1613 (the CL-1039 build) does not mention the census; the gate was added without
   reading it. The drill step skipped was step 3 (check what exists): the census is what exists for a new
   forward-reaching gate.

## 2. Check what exists (S3)

`t0_parity.hermetic_aux` (the seam), `tests/test_cl699_hermetic_aux.py` (the census and its `PRICE_ONLY`
dict, 17 declared gates). Precedent: `mc_cl801_paper_rate` was DECLARED price-only (bc769242). Nothing new is
needed; the seam is reused.

## 3. Differential

| Candidate gap | Predicts | Evidence that separates |
|---|---|---|
| G1 a missing declaration: the gate reads no aux, it only lacks the pin or the `PRICE_ONLY` line | the verdict beside a planted estate panel equals the verdict beside an empty root | measured: equal on 6 worlds of seed 1039 (the twin test), and the pinned 1000-world runs are byte-identical to the recorded unpinned ones |
| G2 the gate's forward leg reads live aux files, so its recorded runs are not reproducible | the verdict moves with the root it sits beside | refuted by the same measurement; `with_inputs` registers nothing for `breakout` |

## 4. Gap (R3)

**Missing:** the gate's hermetic claim rested on its family choice alone; no mechanism held it. **What the
system does today in its absence:** the census goes red at HEAD and fails every peer close that selects it.

**What the mechanism does that the check does not require:** a `PRICE_ONLY` line would turn the census green
by declaration and keep holding only while the family stays `breakout`. The pin makes every forward call read
an empty aux root whatever family the gate draws, so a later edit to the gate cannot reintroduce a live read
silently; the RED plant test checks the root at each `step_paper` call, which the census (a text scan) cannot.

## 5. Classification

Test and gate code only. No money, venue order, universe, compliance, amendment, append-only rewrite,
external send, or new number in a decision path. Engineering-only.

## 6. Pre-mortem

*Assume this failed in a month.* (a) Someone adds a second entry point to the gate that calls `_run_seed`
directly, bypassing the seam: the plant test calls `run_seed`, the public one `main` uses; `main` calls
`run_seed`. (b) The seam's tempdir removal fails on Windows while a file is open: `hermetic_aux` removes an
empty directory nobody writes. (c) The gate's verdict changed under the pin: re-run on both fixed seeds,
byte-identical.

## 7. Research, graded

| Grade | Source | What it says | How it is used |
|---|---|---|---|
| A | Luo, Hariri, Eloussi & Marinov (2014), *An Empirical Analysis of Flaky Tests*, FSE 2014 (peer-reviewed; cited from this estate's earlier notes, not re-read this session) | a large share of flaky tests owe their flakiness to shared state outside the test (order dependence, external resources) | shapes: a test's verdict should not depend on the environment it sits beside; the pin removes the external resource |
| B | Google Testing Blog, "hermetic" servers and tests (practitioner, self-published; Google sells cloud and build tooling) | **the other way, in part:** hermeticity has a cost, and a test that never touches a real input can miss a real integration fault | shapes the limit: the seam is for the declared-hermetic case only (`hermetic_aux`'s own docstring); a gate that wants real aux inputs registers them on both legs instead |

Decided on the estate's own measurement (section 9) and the census's ruled purpose; the A source shapes,
it does not decide.

## 8. Reconciliation

Code (`with_inputs`) says `breakout` reads no aux; vault row CL-1384 says *"whether the gate's forward leg
actually reads live aux files ... is unmeasured"*; research says environment-dependence is the fault class.
They agree once measured: the row's unmeasured question is answered NO (section 9). The disagreement was a
gap in measurement, not a stale document.

## 9. Measured on our stores

Measured 2026-12-10 in wt-A4 at base 0b5f87d4 (focused set: research/cl1039/cl1384_focused.txt):
- census at base: 1 failed, 7 passed, naming only `mc_cl1039_flat_replay`; after the fix 8/8.
- the pinned gate, `--seed 1039 --worlds 1000` and `--seed 20261204 --worlds 1000`, written to
  `research/cl1039/cl1384_seed1039.json` and `cl1384_seed20261204.json`: each IDENTICAL as JSON to the
  recorded unpinned `r2_seed1039.json` / `r2_seed20261204.json`, verdict PASS.
- the three plants on seed 1039 (`research/cl1039/cl1384_plant_*_1039.json`): each RED (plant caught), as in
  run 2.

**Simulation leg (planted run):** tests/test_cl1384_gate_pins_aux.py

The plant `test_cl1384_plant_every_forward_call_runs_inside_the_hermetic_seam` FAILED at base (AUX_ROOT None
at each call) and passes after; the twin `test_cl1384_twin_the_verdict_beside_a_planted_estate_equals_the_empty_root`
passed at base and after. No figure moves, so no new mc_ gate: the existing gate's 1000-world reruns are the
simulation evidence.

## 10. Break-test before adopting (drill step 14)

Reused holdout: none (no fit). Hindsight labels: none. Small N per cell: the twin is 6 worlds, but the
1000-world reruns carry the claim. Uncounted trials: none. Cost differences: none. A settled ruling it
re-opens: none; the census's purpose is CL-699's, unchanged. An existing module it duplicates: none; it reuses
`hermetic_aux`. Nothing breaks.

## 11. Triangulation

**Agreement:** the legs agree. Measured: the pinned gate's verdict is byte-identical to its unpinned runs,
and the planted-estate twin equals the empty root. Code: `with_inputs` registers nothing for `breakout`.
Research: the fault class is environment dependence, which the pin removes. Disagreement: none; the row's
open question (does the gate read live aux?) is answered no, so its recorded runs stand.
