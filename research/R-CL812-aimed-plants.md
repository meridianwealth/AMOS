# R-CL812 — aimed plants for UNPROVEN health questions, their false-alarm rate, and a standing MISSED hunt list (F20 / L14 (a), (f))

Session A8, worktree wt-A8, 2026-11-19. Researched at the live head after a8ad1c76. Cluster
F20-HEALTH-ESTATE (batch B-7, Hussain 2026-11-19 "yes"). RESEARCH ONLY so far; nothing is claimed.

## Route (R4)

**The claim, with its file and quote.** `adaptive_apex/health/question_proof.py`, docstring:
*"NOT DONE HERE, NAMED. The honest per-question proof is a plant aimed at each UNPROVEN question's own
condition, with that question's false-alarm rate on a healthy copy beside it"*; `receipt_from`:
*"a plant aimed at each UNPROVEN question is the proof owed (not built)"*. And the benchmark's MISSED
grade (`adaptive_apex/health/benchmark.py`, `GRADES`) is printed per run and kept as no list.

Step 2 (its own docstring) answers the ABSENCE: the module names the aimed plant as owed. Clause (c):
that declaration explains the absence of a measurement, never a value. The defect claim survives.

## Own measurement (drill step 10) — derived from data, the store named

`question_proof.question_proof_receipt("2026-11-19", repo=<live tree>, shadow=True)` over the live
`data/health/harness_ledger.jsonl` and `artifacts/health_benchmark/history.jsonl`, 2026-11-19:

- States: **UNPROVEN 897**, FIRED_LIVE 588, NO_VERDICT 372, PLANTED 16 (1,873 question ids).
- Grouped by the first two dot-parts: 309 families; 163 hold an UNPROVEN id; 162 of those hold no
  PLANTED id.
- **Two families are 721 of the 897** (80%): `H38a.chain.*` 619, `ARCH.append_only.*` 102. The next are
  `HC.fixloop` 6, `H32.fabric` 5, `H32.creation` 4; the remaining ~158 families hold 1-2 each.
- Both big families are INSTANCE-parametrised by one code site:
  - `adaptive_apex/health/closure_chain.py:673`, `question_id=f"H38a.chain.{oid}"`: one id per work order;
  - `scripts/run_health_checker.py:176`, `question_id=f"ARCH.append_only.{qname}"`: one id per store.

So the unit `question_proof` counts is the question ID, while the unit a plant can prove is the CODE
PATH that decides it. 619 work-order ids are one condition, asked 619 times.

## Differential (drill step 4)

- **D1, plants are missing per question.** Build one aimed plant per UNPROVEN id. Evidence against:
  897 ids, 721 of them instances of two conditions; a plant per instance proves nothing a plant per
  condition does not, and is 897 builds.
- **D2, the unit is wrong.** The receipt counts instances as questions, so UNPROVEN is inflated and no
  aimed plant could ever empty it (a NEW work order makes a NEW unproven id the next night). Evidence for:
  the two emitting sites above; H38a ids grow with the work-order count.
- **D3, the benchmark plants by class, not by question.** True and stated in the docstring (*"Whether
  any plant was AIMED at it is not recorded"*). This is why PLANTED is 16.

The gap is D2 + D3, with D1 reshaped: a question FAMILY (its deciding code path) is the unit; an aimed
plant and a healthy twin are declared per family; a family is PROVEN when its aimed plant flips it and
its twin does not, with the false-alarm count on the healthy twin recorded beside it.

## Gap (R3)

**Missing:** (i) a family key for each question id (the deciding template); (ii) a register of aimed
plants per family, each with a healthy twin, run by the benchmark, recording flip-under-plant and
alarm-on-healthy; (iii) a standing hunt list: every MISSED (class, plant) the benchmark grades, kept
open until a later run grades it CAUGHT or NOTICED.

**Today, in its absence:** `HC.discrimination.questions` would read "897 UNPROVEN" forever, rising with
each new work order; nothing tells which of the ~163 deciding conditions has never been shown able to
fail; MISSED classes are printed per run and forgotten.

**What the mechanism must do that the check does not require:** key by family so a new instance of a
proven condition is proven on arrival; carry a false-alarm count from the healthy twin (power AND size,
not power alone); and keep MISSED as an open list with first-seen and last-seen, so a class that stays
missed is visible as a streak.

## Classification (drill step 6)

Not a HALT class: health-checker receipts and benchmark plants (Hussain 2026-10-05: health-checker
upgrades need no ruling). No number reaches a decision path; the receipt stays in SHADOW.

## Pre-mortem (drill step 7)

1. The family key is a dot-prefix heuristic and merges two different conditions (e.g. `HC.governance.*`
   holds interval AND commit_route). Mitigation: derive the key from the emitting site's template, and
   name any family whose ids come from two sites.
2. An aimed plant that flips EVERYTHING proves nothing (the module already excludes INDISCRIMINATE, per
   Papadakis et al. 2019). The aimed plant must be scored on its target family and on the twin.
3. The hunt list grows without owners. Mitigation: each entry names its class's owning module.

## Research, graded (drill step 8)

Carried from `question_proof.py`'s own graded basis and the CL-824 leg (research/R-CL824-halt-leg.md):

| Grade | Source | Finding | Bearing |
|---|---|---|---|
| A | Jia & Harman (2011), *IEEE TSE*, mutation-testing survey | a planted fault that changes a verdict is discrimination evidence | aimed plants are the proof |
| A | Papadakis et al. (2019), *Advances in Computers*, mutation testing advances | subsumed and trivially-killed mutants inflate scores | score aimed plants on the target family only |
| A | Just et al. (2014), *FSE*, "Are mutants a valid substitute for real faults?" | mutant detection correlates with real-fault detection | a family plant stands in for real faults of that condition |
| A | Bliss, Gilson & Deaton (1995), *Ergonomics* (abstract) | responders match the alarm's true rate | false-alarm rate must be measured beside power |
| A — argues the other way | Wickens et al. (2009), *Human Factors* 51(4) (bibliographic) | a 45% false rate did not induce cry-wolf where alerts are checkable | a false-alarm count is reported, not thresholded, until a cost is ruled |

## Reconciliation (drill step 9)

- **Code:** `question_proof` counts ids; the benchmark plants by K-class; MISSED is per-run text.
- **Vault:** L14 (a), (f) `CR-CHECK-CAN-ANSWER` OPEN; CL-812's row.
- **Research:** mutation testing scores conditions, not call instances.

Where they disagree: the code's unit (id) is the stale assumption; the docstring's "each UNPROVEN
question" inherited it.

## Simulation leg (drill step 13)

To be pre-registered before the build: on the benchmark's planted copy, the aimed plant for
`H38a.chain` and `ARCH.append_only` must flip ≥1 id of its family and 0 ids outside it, and the healthy
twin must flip none; reported per family as (flips under plant, alarms on twin).

**Agreement:** code, vault and research agree a per-condition proof is owed and absent. They DISAGREE on
the unit: the vault and the docstring say "each question", the code's id is an instance, and the
research scores conditions. The build keys by family, and that choice goes to the sitting as a
provisional.

## Design (drill step 17, before any code; reuse checked against `adaptive_apex/health/benchmark.py`)

The benchmark already runs a HEALTHY CONTROL copy beside every plant (`observe` on both copies,
`noise_keys` for what moved on the control alone, `judge` grading CAUGHT / NOTICED / INDISCRIMINATE /
SHADOW / MISSED). The healthy twin and its false-alarm count are therefore NOT a new mechanism: an
aimed plant is one more `Plant` run through the same `plant` / `observe` / `judge` path, and its
false alarm is a family id that goes non-GREEN on the control copy. Nothing duplicates `judge`.

1. **Family key** (`question_proof.family_of(qid)`): the emitting template, read from the code sites
   that build ids with an f-string (`closure_chain.py:673` → `H38a.chain`, `run_health_checker.py:176`
   → `ARCH.append_only`); any other id is its own family. A family whose ids come from two sites is
   named, never merged silently.
2. **Aimed plants** (`benchmark.AIMED`): family → plant function, starting with the two families that
   hold 721 of 897 ids. Each records, per run, (ids of the family flipped under the plant, ids outside
   it flipped, family ids non-GREEN on the control). A family is PROVEN when the first is ≥ 1, the
   second is 0 and the third is 0, in the same run.
3. **`question_proof`** reads the aimed rows: UNPROVEN becomes a per-FAMILY state, with the per-family
   false-alarm count beside it (reported, never thresholded, as R-CL824-1).
4. **Hunt list**: every MISSED (class, plant) in `artifacts/health_benchmark/history.jsonl` folded to
   an open list with first-seen, last-seen and run count, closed by a later CAUGHT or NOTICED of the
   same class; printed in the benchmark's run output and the question_proof receipt.

The pre-registration (the two aimed plants' targets, the twin rule above, seeds, and what counts as a
fail) is committed ALONE before the plants are written, as drill step 13 and the 2026-11-19 lesson
require.

## Pre-registration (2026-11-19, A8; committed ALONE, before any plant code)

### Hypotheses

- **H1, `ARCH.append_only`** (`scripts/run_health_checker.py:176`, outcome from
  `AppendOnlyMonitor.check_and_update`): rewriting one EXISTING row (not the last) of one watched
  `.jsonl` store in the benchmark's estate copy turns that store's id non-GREEN with the detail
  "MUTATION", and turns no other `ARCH.append_only.*` id non-GREEN.
- **H2, `H38a.chain`** (`adaptive_apex/health/closure_chain.py:673`, AMBER iff the order is in
  `summary["false_closures_caught"]`): planting a non-GREEN receipt for an original question of one
  CLOSED work order, dated after its close, turns that order's `H38a.chain.<oid>` AMBER, and no other
  order's id.

### The twin rule (size)

The benchmark's own healthy CONTROL copy (`benchmark.observe` on the unplanted copy) is the twin. For
each family, the false-alarm count is the number of that family's ids non-GREEN on the control.

### Pass / fail, per family, per seed

PROVEN iff, in the same run: flips of the TARGET id ≥ 1; flips of other ids in the family = 0; flips of
the family's ids on the control = 0. Anything else is a FAIL, recorded with all three counts. The
mechanism's own tests are the plants' RED/GREEN pins; this registration scores the plants on the
benchmark copy.

### Seeds

20261119 and 20261120 (chosen a priori: the build date and the next; the target store and order are
drawn by the benchmark's `_pick` from the seed). No other seed is run before the result commit; any
extra seed run is declared in the results.

### What would make this registration wrong

- If the control copy already reads a family id non-GREEN (a standing false alarm), the family is
  reported FAIL on size, not re-planted until it passes.
- If H2 has no CLOSED order in the copy, H2 is VOID (not passed), and that is the finding.

## Results of the pre-registered run (2026-11-19, A8; gate code b9a8694d committed BEFORE the run; prereg ba1ecb9f)

`py -3.14 scripts/run_aimed_plants.py --seeds 20261119,20261120 --live <live tree> --run-on 2026-11-19`,
started 14:40Z, finished ~19:30Z. Control copy: 3,201.7 s, 967 receipts. Rows:
`artifacts/aimed_plants/history.jsonl` (4 rows). No other seed was run.

| Family | Seed | Planted | target / others / control | Verdict |
|---|---|---|---|---|
| ARCH.append_only | 20261119 | data/cache/vintages/VZ_US_daily.jsonl | 0 / 0 / 0, target NOT ASKED | FAIL |
| ARCH.append_only | 20261120 | data/cache/vintages/9866_HK_15m.jsonl | 0 / 0 / 0, target NOT ASKED | FAIL |
| H38a.chain | 20261119 | RED for a question of CLOSED WO-2026-09-05-0004 | 0 / 0 / 0, target NOT ASKED | FAIL |
| H38a.chain | 20261120 | same order (the only CLOSED one with questions) | 0 / 0 / 0, target NOT ASKED | FAIL |

**Both hypotheses FAIL as pre-registered. The finding (R3: a build that does not move the verdict IS the
finding) is that the AIM was wrong, not that the checks are dead:**
- H1: the planter drew from every `data/**/*.jsonl`, but the nightly watches only the D/E-class stores
  (`governance/live_stores.on_disk(..., SNAPSHOT)`, 109 `ARCH.append_only` ids on the live ledger). Both
  draws were vintage caches the check never asks about. Measured: of the 109 live ids, 1 is a vintage.
- H2: a CLOSED order is not chained again (WO-2026-09-05-0004's last `H38a.chain` receipt is 2026-09-22),
  so its id is never asked after the close. This is the mismatch flagged before the run: the code's AMBER
  is a REMEDIATION_APPLIED order whose symptom returns (`closure_chain.py` ~606-620), not a closed one.
- Size: 0 control alarms in both families, on the one control copy.

**Not done in this act (R3: nothing about the check changes in the same act as reading its result):**
the corrected aims are H1' (draw from the watched D/E set) and H2' (an order at REMEDIATION_APPLIED,
a post-apply RED on one of its questions). They need their OWN pre-registration, committed alone, then
the planter change, then a new run (~5 h at today's copy speed). `question_proof` reads these rows and,
correctly, covers no family: FAIL covers nothing.

## Pre-registration 2 (2026-11-19, A8; committed ALONE, before the planter change) — H1' and H2'

Basis: the results above (10e865c1). The scoring rule, the twin rule and the PROVEN definition are
UNCHANGED from pre-registration 1 (ba1ecb9f); only the aim moves.

- **H1'** (`ARCH.append_only`): the planter draws ONLY from the stores the nightly watches, i.e.
  `adaptive_apex.governance.live_stores.on_disk(<copy>, SNAPSHOT)` filtered to `.jsonl` with >= 3 rows
  (the same list `scripts/run_health_checker.py` reads), and rewrites one existing non-last row. Expected:
  the target id goes RED ("MUTATION"), no other `ARCH.append_only` id goes non-GREEN.
- **H2'** (`H38a.chain`): the planter picks an order whose NEWEST chain row is at `REMEDIATION_APPLIED`
  with questions, and appends a RED receipt for one of its questions dated the run day (after the apply).
  Expected: `resolution` reads RETURNED, the order enters `false_closures_caught`, its `H38a.chain.<oid>`
  goes AMBER, and no other order's id. If the copy holds no order at REMEDIATION_APPLIED, H2' is VOID.
- Seeds: 20261121 and 20261122 (chosen a priori: the next two after pre-registration 1's, so no seed
  is re-used against a corrected aim). No other seed is run before the result commit.
- A FAIL with the target NOT ASKED again is recorded as a second mis-aim, and the family is reported
  UNPROVEN with both attempts named; no third aim in the same act.

## Results of pre-registration 2 (2026-11-19, A8; planters 6d374dc9 committed BEFORE the run; prereg 3e07fdcc)

Run 19:50Z to ~22:40Z; control 3,355.9 s, 969 receipts. Four rows appended to
`artifacts/aimed_plants/history.jsonl`. Their `prereg` field reads "ba1ecb9f" because the runner
hard-codes it: a defect of my runner's record, stated here; these four rows are pre-registration 2's.

| Family | Seed | Planted | target / others / control | Verdict |
|---|---|---|---|---|
| ARCH.append_only | 20261121 | data/loop_state/bar_ticks.jsonl (watched) | 0 / 0 / 0, target ASKED | FAIL |
| ARCH.append_only | 20261122 | data/loop_state/fetch_memory.jsonl (watched) | 0 / 0 / 0, target ASKED | FAIL |
| H38a.chain | 20261121, 20261122 | none: the copy holds no REMEDIATION_APPLIED order | — | VOID |

**H1' FAILS with the target ASKED: a rewritten history row in a watched store did not turn its id
non-GREEN in an estate copy. Routed (R4) before any defect claim:**
- step 2, the monitor's own docstring (`adaptive_apex/health/checkers/architecture.py`,
  `_out_of_tree_baseline`): *"an estate COPY run under the real git dir (the smoke test, the benchmark)
  keeps its baseline in its own tree, as before"*;
- step 5, the store: the in-tree baseline the copy inherits, `data/health/append_only_snapshots.json`, is
  725 bytes dated 2026-10-12 and holds **5** stores (MILESTONE_LEDGER.md, harness_ledger, fabric_ledger,
  telemetry, kc4_pool). The live baseline moved out of the tree on that date (F58 / CL-167).
- So in ANY estate copy, about 104 of the ~109 watched stores read "first sight — snapshot taken"
  (SKIPPED) and a rewrite of them cannot be caught. The live check is not shown dead; the COPY HARNESS
  is blind to it. This is why `ARCH.append_only` reads UNPROVEN (102 ids): no copy-based plant, the
  benchmark's K-classes included, can flip it. Logged through the door as its own fault.

**H2' VOID:** the live chain store holds 951 DIAGNOSED, 2 REMEDIATION_DETERMINED, 1 CLOSED orders and
no REMEDIATION_APPLIED one, so `H38a.chain`'s AMBER condition is unreachable in today's estate; its 619
ids are UNPROVEN because the condition has never been reachable, not because a plant missed.

Per pre-registration 2, no third aim in this act. The corrections (seed the copy's baseline from the live
out-of-tree baseline before planting; an H2'' that plants an order's apply) need their own
pre-registration.
