# E1-3 builder independence — predictions, BEFORE the repair

**Date:** 2026-08-18 · **Base:** `5247e37` (act 1b-i) with act 1b-ii in the
working tree, uncommitted — see **PREMISE FOUND WRONG (1)**.
**Reference:** `7843eb5`, untouched.

**Ruled (Hussain, 2026-08-18):** pin E1-3's builder to an explicit
`trend_breakout_v1` pipeline. The dependency becomes EXPLICIT rather than
accidental.

**SAME_COMMIT is not available and is not claimed.** That exception is scoped
to a mechanism built in the same act as its first use; `ScenarioChange` and the
ordering rule both already exist and have been used. This act is two commits:
this prediction, then the repair.

**Provenance of every figure (R1):** measured this session against the working
tree at `5247e37`+1b-ii, by swapping the resolved strategy class in process and
restoring it. Nothing is derived from recollection. The method is stated at each
figure.

---

## WHAT THE REPAIR IS, AND WHAT IT IS NOT

`apex_harness.py:872`, inside `e1_3()` (lines 833–905), reads:

```python
pipeline = RuntimePipeline(cost_model=cost_model)
```

No `alpha_model`, so it resolves `strategy.active` from `config/system.yaml`.
E1-3's oracle needs a `HYPOTHESIS_RECONSIDERED` event — a hypothesis refused on
cost that a fee cut makes viable again — and only `trend_breakout_v1` produces
one on this record. The coupling is real and accidental; the repair makes it
declared.

### **THE LIMITATION, STATED FIRST SO IT CANNOT BE READ PAST**

**This does NOT make E1-3 strategy-independent in substance.** After the repair
the scenario tests Apex's reconsideration behaviour **under one strategy** —
`trend_breakout_v1`, named in the builder — which is **narrower than the
scenario's name implies**. E1-3 reads as a claim about Apex's fee-reduction
handling generally; what it demonstrates is that handling for one alpha model.

The repair converts a hidden dependency into a visible one. That is worth
doing — an accidental coupling breaks silently when config moves, a declared
one does not — but **the scenario's evidential reach is unchanged, and nothing
in this act widens it.** The builder's own comment already knew the shape:
*"a marginal cut would leave `newly_viable` False and the scenario proving
nothing."*

---

## SURFACE (a) — THE 116 VERDICTS

**PREDICTED: MOVED 0. E1-3 stays `(True, None)`. Nothing else moves.**

The repair pins E1-3 to the strategy it already resolves today, so its record
is byte-identical and its verdict cannot change. No other builder is touched.

**Baseline, measured across BOTH harnesses:**

```
scored total: 116  (apex_harness_m11 82 + apex_harness 34)
```

**And the coupling this repair addresses, measured by swapping the strategy in
process:**

```
MOVED under ema_regime_v3: 1
  EF:E1-3: (True, None) -> (False, 3)
restored cleanly: True
```

**Exactly one scored scenario moves, and it is E1-3** — the binding finding,
independently reproduced.

## SURFACE (b) — THE PINS

**PREDICTED: `apex_harness:e1_3` moves; no other pin moves.**

```
builder_pin.py:33  apex_harness:e1_3
  pinned : f68154c5862504e1c0a0da9e435aaa9ad25a885c5e6c8d22ef97b1734a4b8d21
  live   : f68154c5862504e1c0a0da9e435aaa9ad25a885c5e6c8d22ef97b1734a4b8d21
  match  : True
```

`sha_before` for the `ScenarioChange` declaration is that value. The repair
edits the function body, so the AST source segment changes and the pin must be
re-recorded. **`builder_pin.py` is a pin: the change is DECLARED via
`SCENARIO_CHANGES`, not edited around.**

`SCENARIO_CHANGES` holds one entry today
(`2026-08-18-declared-overrides`, `HARNESS_CHANGE_OUTSIDE_REPAIR`). This will
be the second, and the first with a `scenario_id`.

**Byte-pinned ORACLE files are untouched** — this is a harness builder, not an
oracle. `test_scenario_oracle_fidelity.py`'s 30 must not move.

## SURFACE (c) — DEFECT-PINS DUE TO FIRE

**PREDICTED: NONE.**

Searched every test mentioning `e1_3`/`E1-3` for a pin written to fail when the
builder becomes explicit. There is no such pin — nothing anticipated this
repair, so nothing is primed by it. **If any test goes red, it is unpredicted
and stops the act.**

## SURFACE (d) — THE DERIVED ASSERTIONS

**PREDICTED: all unchanged, because no verdict moves.**

| assertion | today | predicted after repair |
|---|---|---|
| `test_gate_review` concentration | **2.0** | **2.0** |
| `review.triggered` | False | False |
| `review.affected_families` | `()` | `()` |
| `test_prediction_scoring` divergence set | 10 ids incl. E1-3 | unchanged |
| E1-3 verdict pins (4 tests) | pass | pass |

Measured for comparison, by the same in-process swap:

```
concentration : trend_breakout_v1=2.0   ema_regime_v3=1.5
triggered     : False -> False
affected      : () -> ()
```

---

## PREMISES FOUND WRONG

### **(1) THE BASE IS NOT WHAT THE WORK ORDER STATES.**

It says *"Base: HEAD after 1b-ii"*. **HEAD is `5247e37` — act 1b-i.** Act 1b-ii
is in the working tree, **uncommitted**: `STRATEGY_HISTORY.md`,
`breadth_replay_adapter.py`, `tests/test_breadth_replay_adapter.py`.

**This matters for a prediction-first act.** Addendum 43 requires the
prediction to sit in a strictly earlier commit than the change it predicts. If
this artifact is committed while 1b-ii is still unstaged, the operator either
bundles two acts into one commit or commits a prediction on top of an
undeclared change. **1b-ii should be committed first**, and this prediction
second, so the ordering is clean and `ordering_verdict` returns ORDERED rather
than needing an exception nobody wants to write.

### **(2) "The eight test failures are DERIVED assertions … all computed from the verdict set." TWO OF THE EIGHT ARE NOT.**

Read directly:

* **`test_config_getters_unchanged.py:120`** asserts
  `get_strategy_config(cfg) == {"active": "trend_breakout_v1", …}` — it pins
  the CONFIG VALUE. It fails on any change to `strategy.active` and has no
  connection to any verdict.
* **`test_determinism_harness.py::test_r6_…`** fails because `_run_replay`
  uses a DEFAULT pipeline and `EmaRegimeV3` has no `diagnose`, so
  `alpha_diagnostics` is `None` and R6's sensitivity collapses. Its own
  docstring records the figures. Also not a verdict derivation.

**THE CONSEQUENCE IS THE IMPORTANT PART: this repair clears SIX of the eight
failures, not eight.** After it lands, switching `strategy.active` to
`ema_regime_v3` would still leave:

1. `test_config_getters_unchanged` — owed a deliberate re-pin of the config
   value.
2. `test_determinism_harness::test_r6_…` — owed a decision about running the
   determinism harness under an explicit `trend_breakout_v1` pipeline, exactly
   as this act does for E1-3, or accepting the sensitivity loss.

**Neither is E1-3's doing and neither is in this act's scope.** They are named
here so that "E1-3 repaired" is not later read as "the strategy switch is
unblocked". **It is not.**

### **(3) "Six builders share the shape" — one of the six is not a builder.**

The six `RuntimePipeline(` sites in `apex_harness.py` are:

```
406  _pipeline_eval    <-- a shared HELPER, not a builder
687  e1_1
772  e1_2
872  e1_3   <-- this repair
944  e2_1
1048 e2_2
```

`_pipeline_eval` is the shared 44-field mapper. It takes `pipeline=` and falls
back to a default: **13 call sites, only 4 pass one, so 9 inherit.** Its
exposure is therefore far wider than a single builder's, and calling it "one of
six builders" understates it.

---

## THE OTHER FIVE — RECORDED, NOT REPAIRED

**Sensitivity is MEASURED, not inferred**, by the in-process swap: under
`ema_regime_v3` only E1-3 moved, so every other site's oracle is insensitive
**today**.

| site | is it a builder? | oracle sensitive today? | basis |
|---|---|---|---|
| `_pipeline_eval:406` | **no — shared helper** | **no** (none of its 9 inheriting callers moved) | measured |
| `e1_1:687` | yes | no | measured |
| `e1_2:772` | yes | no | measured |
| `e2_1:944` | yes | no | measured |
| `e2_2:1048` | yes | no | measured |

**"Insensitive" is not "uncoupled", and the distinction is the whole point.**
All five still inherit whatever `strategy.active` names. Their oracles do not
currently discriminate on it — measured against one alternative strategy,
`ema_regime_v3`, which is the only other daily-capable model registered. **A
third strategy could move any of them, and that would be unmeasured.**

They are recorded here rather than repaired because R3 forbids widening a
build beyond the gap it closes, and the gap ruled today is E1-3's.

---

## CONTROLS THE REPAIR MUST SHIP

1. **E1-3 passes under `ema_regime_v3` as `strategy.active`** — the point of
   the act, and unprovable without actually resolving a different active model.
2. **The builder's pipeline is the EXPLICIT one, asserted** — that
   `e1_3`'s pipeline carries a `TrendBreakoutForecastModel` supplied by the
   builder, not inherited.
3. **A control proving that assertion would FAIL if the pipeline were inherited
   again** — otherwise control 2 passes against a builder that quietly reverts
   to the default the day config changes.

## VERIFICATION THE REPAIR MUST PASS

Suite after each file, not batched. Verdict comparison enumerating **both**
harnesses — 82 + 34 = 116 — **MOVED 0 required**. Collected-and-passed before
and after every test-file edit. No commits. No gate criterion moves. Byte-pinned
oracle files and `meridian-reference/` untouched.

**Scores NO scenario. Moves NO verdict. 116 / 52.73, floor 80, shortfall 27.27.**

**Anything red that is not predicted here stops the act.**
