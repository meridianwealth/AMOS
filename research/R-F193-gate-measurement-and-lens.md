# R-F193 — H45's gate measurement called on the sealed plants, and the break-test lens's rates read nightly (F193-GATE-MEASUREMENT-UNCALLED: CL-748, CL-781)

Session A11, worktree wt-A11, 2026-11-19. Research measured at b4f12a5b; build claimed at that base.
Dispatched from batch B-7 (Hussain, 2026-11-19: "yes").

## 1. Route (R4)

**CL-748, the claim:** H45's ratified gate measurement has no caller.
FILE and QUOTE: `adaptive_apex/health/full_assurance.py` line 279, `("gate_measurement", ("gate adaptability",)),`,
an inventory entry and not a call. A grep of `adaptive_apex/`, `scripts/` and `tools/` for
`gate_measurement|measure_gate|GateObservation` finds only that line, a docstring in
`opportunity_replay.py`, a benchmark comment and `tests/test_health_full_assurance.py`.

1. Our own cached data: the harness ledger holds no H45 receipt (the row's evidence: live-review batch 2).
2. The docstring: *"false-negative measurement uses passed-over counterfactuals of the same kind the
   allocator already writes (M-R7's paper-counterfactual pattern) and the planted worlds the CORRECT
   checker already owns; this module consumes their outcome records"*.
3. Provenance and scope: RATIFIED (addendum 222). The scope names two truth sources; it names no caller.
4. Who consumes it: nobody.
5. The stores: `data/plants/verdicts_<seed>.jsonl` plus the sealed `truth_<seed>.json` exist (8 seeds,
   7 sound). No store gives a rejected live cell a matured outcome: 0 `ALLOC-` batches in
   `data/tester/telemetry.jsonl` (1,351 rows, all `FJ-`), 0 of 6,864 judged rows carry `paper_replay`,
   and `data/trials/pit_replays.jsonl` does not exist.
6. The ledger: H45 ratified, addendum 222.

The claim SURVIVES at step 4. Step 5 adds a second finding: the docstring's counterfactual source does
not exist for the creation judge. That is a contradiction between the docstring and the stores, and by
R4 clause (a) it is a finding of its own (fault 2, §11).

**CL-781, the claim:** the lens record's rates are read by no nightly question.
FILE and QUOTE: `adaptive_apex/research/breaktest_record.py`, `def rates_from_store(path) -> Rates:`.
Its only importers are `scripts/mc_breaktest_record.py` and `scripts/mc_effective_n_floor.py`.
1. Cached data: the live store `data/research/break_tests.jsonl` has 19 rows over 3 tests, all from
   2026-10-06.
2. The docstring: *"The ordering is the evidence and is enforced, not trusted."* But
   `append` never calls `check_order`.
3. Provenance: X24 ratified (addendum 602); the thresholds 0.06 / 0.20 are grade D crossovers in
   `config/delegation_interval.yaml`.
4. Consumers: the two MC gates only.
5. The store: the record exists and has not grown since 2026-10-06.
6. The ledger: row I57 (addendum 597) orders this after X24's ratification, which happened (addendum 602).

The claim SURVIVES at step 4. Step 2 adds that "enforced, not trusted" was not true at write time, and
`rates()` read the store with no ordering at all.

## 2. Check what exists (S3, S4)

`tools/capability_inventory.py --check`:
- "gate measurement": no module.
- "gate adaptability": `health/gate_measurement.py`.
- "break-test lens" and "skim rate": `research/breaktest_record.py` and `scripts/mc_breaktest_record.py`.
- "false rejection": `scripts/mc_anytime_valid_gate.py` (a different gate).

Reused, not duplicated:
- `plant_weekly.complete_seeds`, `sealed_truth` and `verdict_rows`: factored out of its own
  `newest_complete_seed` and `tally`, so H45 and I23 read the plants one way.
- `gate_measurement.measure_gate` and `gate_receipt`.
- `breaktest_record.check_order`.
- `governance/locked_append.append_line` and `pair_lock`.
- The thresholds in `config/delegation_interval.yaml`.
- The H68 shadow pattern from `environment_pins`.

## 3. Differential

CL-748:
- **G-a: no caller.** The measurement is correct and nothing runs it. Evidence: §1 step 4.
- **G-b: no truth.** Even when called, it has nothing to measure. Evidence: §1 step 5. The live
  cells have none; the plants have it.
- **G-c: wrong truth.** The plants' power line counts reversion families as owed a pass on TREND.
  Evidence: `plant_strategies.py`, *"the edge the trend families are FOR; reversal families should not
  own it"*, against `plant_weekly.tally`'s `by_class` with no family split.
- **What separates them:** G-a alone would make a caller enough. Running a caller on the live stores
  shows G-b: truth exists on the plants only. Reading the plants shows G-c: the obvious truth label is
  the power line's, and it is wrong for this purpose. **The gap is G-a, with G-b and G-c bounding it.**
  G-b's live half is logged (fault 2). G-c is logged against the power line (fault 1) and is NOT
  repeated in the measurement.

CL-781:
- **L-a: no reader.** Evidence: §1 step 4.
- **L-b: no admission at write or read.** `append` skips `check_order`, and `rates()` ignored order, so
  an inadmissible row was counted (planted and seen RED on the unchanged code).
- **L-c: nothing writes.** The store stopped at 3 tests.
- **What separates them:** a reader over a store that admits anything reports a number that is not
  §25 evidence, so L-a needs L-b. L-c is a process question: whether the drill's step 14 writes the
  record is a drill change, which is not this build's to make (§5).

## 4. Gap (R3)

**CL-748.**
- **Missing:** any caller of H45, a truth label for its observations, and a window that respects its
  floor.
- **Today:** the doors' false-rejection rate is unmeasured anywhere. The nearest reading,
  `HC.plants.power`, is a per-class pass rate over a denominator that includes cells nobody owes a pass.
- **What the mechanism does that the check does not require:**
  - It measures EACH of the seven doors, G1, KC4 and the final verdict, not only the final one.
  - It names the seeds it pooled, so a judge change between them is visible.
  - It skips and names a seed whose seal is broken.
  - It states in every receipt that its truth is the plants' and not the live rate.
  - It factors the plant reading so I23 and H45 cannot drift apart.

**CL-781.**
- **Missing:** a nightly reading of both rates beside their thresholds, and §25 enforced at write and
  at read.
- **Today:** the 20% limit the lens's adoption rests on is reported nowhere, and a row written out of
  order would be counted.
- **What the mechanism does that the check does not require:**
  - `record()` refuses inside the store's lock, so two writers cannot both pass the check.
  - `admissible()` orders by `seq` (the module's own invariant) and NAMES what it sets aside.
  - The receipt prints the store's size, so a stalled store is visible night on night.
  - The thresholds are read from the ratified file and are an ERROR when absent, never defaulted.

## 5. Classification

Health measurement and governance tooling. No money, no venue order, no universe or compliance change,
no §51/§46.3 amendment, no append-only rewrite, no external send.
- **No new number in a decision path.** H45's floor of 20 and the lens's floor of 30 are ruled, and
  the 0.06 / 0.20 thresholds are ratified (X24). The window rule ("as few seeds as reach the floor") is
  derived from the floor.
- **Provisional, reported:** the truth label (TREND owed a pass by the trend families only) and the
  window rule are this build's readings. They go to amos-assistant as provisionals.
- **Not taken here:** whether FIX_DRILL step 14 should write the lens record is a drill change.

## 6. Pre-mortem — "this failed in a month: why?"

1. **The plants stop.** `plant_weekly` crashed once on every cell (seed 20261004). Answer: the window
   reads sound seeds only, and with none it reads one SKIPPED `H45.plants`.
2. **A judge change sits between the two pooled seeds**, so FN mixes two judges. Answer: both seeds
   are named in every receipt. The window is the fewest seeds the floor allows; it cannot be fewer
   without quoting below the floor.
3. **Someone reads `H45.final FN=0.96` as the live false-rejection rate.** Answer: TRUTH_NOTE is in
   every receipt's inputs. Fault 2 carries the live half.
4. **The lens store never grows, and the receipt reads UNMEASURED forever.** This is likely. Answer:
   the store's size is printed every night, and the question of who writes is surfaced as a drill
   ruling (§5), not built around.
5. **The `seq` ordering admits a row a reader thinks inadmissible** (a PERFORMED with the same seq as
   its prescription). Answer: that is the pinned invariant
   (`test_rates_is_pure_and_order_independent_given_seq`, which shares one seq between the two rows);
   changing it would be changing the check to fit the build (R3).

## 7. Research, graded

| Grade | Source | Read | Finding used |
|---|---|---|---|
| A | ANSI/ISA-18.2 and IEC 62682 (alarm management standards, in force); carried in `gate_measurement.py`'s ruled docstring, not re-read this session | docstring | detection separated from setpoint change: the receipts measure and never move a gate |
| A | White 2000 (*A Reality Check for Data Snooping*, Econometrica) and Hansen 2005 (SPA, JBES); wired in `research/hansen_spa.py` | docstring | a gate adapted on observed outcomes is data snooping: no code path from a rate to a threshold |
| A | Jia and Harman 2011, *An Analysis and Survey of the Development of Mutation Testing*, IEEE TSE; cited from knowledge, not re-read this session | cited | a check is measured by its catch rate on PLANTED faults of known truth; the sealed plants are that, for the judge |
| A (contrary) | Morris, White and Crowther 2019, *Using simulation studies to evaluate statistical methods*, Statistics in Medicine; cited from knowledge, not re-read this session | cited | a method's performance in simulation holds only for the data-generating mechanisms simulated, so the plant FN is NOT the live FN; this shaped TRUTH_NOTE and fault 2 |
| A | Nosek et al. 2018, *The preregistration revolution*, PNAS; cited from knowledge, not re-read this session | cited | a prediction counts only if registered before the outcome: §25's order, enforced at write and read |
| B | Leveson 2011, *Engineering a Safer World* (MIT Press; the author sells the STAMP method and training) and the Nimrod Review 2009 (the UK government inquiry, sells nothing; graded B in X24's record); carried in `config/delegation_interval.yaml` | yaml | an unenforced constraint is a hope: the 20% limit must be read where it can be acted on |
| D | this note §9 and `scripts/mc_cl748_gate_measurement.py` | measured | below |

The contrary source changed the build: without Morris et al. the receipts would read as the doors'
false-rejection rate. With it, every receipt is scoped to the plants, and the live half is logged as
its own fault.

## 8. Reconciliation

- **Code** (what runs): the measurement and the record are built; neither is called. `append` writes
  unchecked; `rates` reads unordered.
- **Vault and ledger** (what was ruled): H45 ratified (222); X24 ratified (602) with thresholds; I57
  ordered after X24.
- **Research** (what is known): measure against planted truth; scope it to the planted mechanism;
  register before the outcome.
- **Where they disagree, and why:**
  - The H45 docstring promises counterfactuals "the allocator already writes". That is an **unbuilt
    intent**: none exist for the creation judge (fault 2).
  - `breaktest_record`'s "enforced, not trusted" was true of `check_order` and false of `append`. That
    is also an **unbuilt intent**: the enforcement existed and was never on the write path.
  - The power line against the plant author: a **stale reading** of the plant's own definition
    (fault 1).

## 9. Own measurement (derived from data: the live stores, read-only, 2026-11-19)

- **H45 on `data/plants`** (seeds 20261108 and 20261101; 24 owed TREND cells, 48 NULL cells; 0.23 s):

  | Gate | FN | FP |
  |---|---|---|
  | final | 0.96 | 0.04 |
  | G1 | 0.92 | 0.06 |
  | KC4 | 0.54 | 0.27 |
  | sample_sufficiency | 0.71 | 0.12 |
  | kc3_fragility | 0.62 | 0.25 |
  | kc2_return_floor | 0.46 | 0.35 |
  | parameter_plateau | 0.33 | 0.42 |
  | cost_speed_limit | 0.33 | 0.44 |
  | kc1_risk_gate | 0.33 | 0.33 |
  | regime_lag | 0.00 | 1.00 |

  - `regime_lag` passes every null: it is not a discriminating door on these plants.
  - At the plant's sizing (perfect-follower Sharpe 1.0, a real follower's capture 0.5), the first
    door's arithmetic ceiling is 0.57 (`plant_weekly.first_door_ceiling`). So an FN of at least about
    0.43 is owed by arithmetic alone, and the measured 0.96 is the other doors on top of it. That is
    the same signal as I49/I50's power line, now per door.
- **One seed holds 12 owed cells** (6 TREND symbols × 2 trend families), under the floor of 20. That is
  why the window is two seeds.
- **The lens on `data/research/break_tests.jsonl`:**
  - skim UNMEASURED (19 of 30 prescribed items; 0 skipped) over 3 tests;
  - misclassification UNMEASURED (13 of 30 found faults; 0 outside the prescription);
  - 0 rows inadmissible.
  - All 13 CAUGHT rows were written by the break test's own session, so a catcher outside the
    prescription is near-impossible by construction. That is the lower-bound caveat the module states,
    seen in the data.

## 10. Simulation leg

`scripts/mc_cl748_gate_measurement.py`, with an R24 literal. Recorded:
`artifacts/mc_cl748_gate_measurement_2026-11-19.json` (seed 7, 400 worlds, **GREEN**).
- **Arm M** (H45 over k = 1..4 planted seeds):
  - FN quoted in 302 of 302 multi-seed worlds, always over exactly two seeds; never in the 98 one-seed
    worlds.
  - Every quoted FN is within 3 SE of the planted rate; mean signed error −0.0076.
  - Seeds 11 and fresh 20261119 (300 worlds each): GREEN, mean errors −0.0009 and +0.0047.
- **Arm L** (lens stores shuffled, half with a PERFORMED sequenced before its prescription):
  - the rates are identical shuffled and sorted in 400 of 400 worlds;
  - the injected row is never counted and is always named in 191 of 191.
- **Plants, each RED on its own invariant:**
  - `--plant-all-families`: I1 RED, mean signed error +0.128 (seed 7) and +0.125 (seed 11). This is
    what the power line's denominator would do to H45.
  - `--plant-one-seed-window`: I2 RED, FN never quoted.
  - `--plant-count-all`: I4 RED.
- **Scenarios the research covered that this misses:**
  - **Regime dependence**: the plants carry no regime label, so it reads UNMEASURED by design.
  - **The live rate**: fault 2.
  - **Drift across judge versions inside the window**: named, not modelled.

## 11. The two faults logged from this build (drafts, for the door; owner routed by amos-assistant)

1. **F20-HEALTH-ESTATE, K01:** the weekly plant power line counts TREND cells judged by the two
   REVERSION families as owed a pass.
   - Measured on seed 20261108: it reads 1/24 where the true figure is 1/12. The colour does not
     change on this seed; the figure and its floor do.
2. **New cluster F230-REJECTED-CELL-OUTCOMES, K00:design:** no rejected creation cell is followed
   forward to a matured outcome, so H45 has truth only on the plants.
   - CL-748's words *"on live cells"* cannot be met until this is built.

## 12. Break-test before adopting

- **Reused holdout:** none. The plants are sealed per seed; the window reads newest seeds and refits
  nothing.
- **Hindsight labels:**
  - The truth is the seal, hashed against the manifest before reading.
  - The trend-family split is the plant author's, written before the judge looked, and is pinned
    against the script's own `DEFAULT_FAMILIES` by a test.
- **Small N per cell:**
  - Both floors are ruled (20, 30), and below them each rate reads UNMEASURED.
  - Per door the n is 24 / 48. Regime n is zero and reads UNMEASURED.
- **Uncounted trials:** none. Measurement only; nothing is selected on it.
- **Cost differences:** none. No cost figure is read.
- **A settled ruling it re-opens:** none.
  - H45's posture (measure, never act) is enforced by a test that no alarm literal appears in the
    module.
  - X24's thresholds are read, never restated.
  - The lens pin "order-independent given seq" was first broken by this build's file-order reading,
    caught by `tests/test_breaktest_record.py`, and fixed by ordering on `seq`. The pin was not changed.
- **An existing module it duplicates:** none.
  - The plant reading was factored out of `plant_weekly`, not copied.
  - The G1 door list is a pinned copy of `robustness_gate.GATE_ONE_DOORS`, to keep the health module
    import-light.

**Agreement:** the three legs agree that the measurement is right to run and is scoped to the plants.
- The code had the measurement and no caller.
- The ruling (H45, X24) requires it measured and never acted on.
- The research says to measure against planted truth and to scope the result to the planted mechanism.

They DISAGREE in one place, and that is the finding: the H45 docstring's counterfactual source does not
exist for the creation judge, so the live half of CL-748 is not buildable without a new outcome source
(fault 2). The simulation and the live reading agree that the trend-family label matters by about 0.13
in FN, which is why the power line's denominator is a fault and not a style.
