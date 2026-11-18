# R-CL663 — a strategy in forward paper carries the params it was judged with, and its consumed inputs are recorded (R-CL486-1 and R-CL486-2 as RULED)

*2026-11-12, session A3, worktree wt-A3. Cluster F125-FORWARD-AUX-REPLAY, hand #2, row CL-663. The ruling is the dated note under ledger addendum 1146 (Hussain, "yes", to the option `research/R-PAPER-PARAMS-PROVENANCE.md` recommended). This note does not re-open it; it builds it and runs the plants that note reasoned.*

## 1. Route (R4, in order)

The defect claim, with its file and quote. CL-663's row: *"A strategy admitted to forward paper does not carry the params it was judged with: `averaged_position.forward_params` re-derives them from (family, instrument, interval), reads the base grid and not the family's ruled convention version, and a T0 params-pin change does not hold the strategy; aux inputs are rebuilt live with no record of the values first consumed"* (vault `05-build/open-items.md`).

1. **Our own cached data.** `data/tester/registry.jsonl`: 49 strategies, 35 buy-and-hold and 14 point strategies in unscoped families; no row carries `judged_object`. `data/loop_state/bg_passes.jsonl`: 57 rows, none with `judged_object`, newest 2026-10-29. `config/family_conventions.yaml` reads `versions: {}`. Measured today; it matches the ratchet's §3.
2. **The failing thing's own docstring.** `forward_params` (HEAD 391fd012) says a non-station strategy *"runs exactly what it always ran — the family's cited grid point"*. That is the claim as built; the ruling supersedes it.
3. **Provenance and its scope.** `intake.VerifiedStrategy.judged_object`'s comment: *"None for a point strategy, and then the key is not written at all"*. The judged params existed on the ledger row since F12 and intake dropped them by design (ratchet F7).
4. **Who consumes the value.** `scripts/t0_parity_run.py` and `scripts/t1_paper_run.py` call `forward_params`; `forward_holds.hold_reason` calls it for stations. `t0_parity.freeze_params` raises a `ParityDefect` on drift; T1 reads nothing of T0's (ratchet F9; confirmed by reading `t1_paper_run.main`).
5. **The store of what happened.** `data/tester/t0_frozen.jsonl` holds 49 pins, one per leg; every leg is pinned.
6. **The ledger.** Addendum 1146 and its two dated notes: R-CL486-3 ratified, R-CL486-1 and -2 ruled together to the ratchet's option.

Step 6 answers: the gap is ruled; this is its build.

## 2. Check what exists

`tools/capability_inventory.py --check`, run 2026-11-12: *judged params*, *convention version* and *params pin* match no module (not proof of absence, so the owners below were read); *consumed* matches 47 modules, of which the forward-stage ones are `testing/holder_restatement.py`, `testing/forward_series.py` and `testing/pending_carry.py` (all price bars), and `runtime/candidate_values.py` is a cross-SOURCE comparison of one quantity, not a consumed-input record:
- `holder_restatement` (F16 / CL-480) records first-consumed PRICE bars; its shape is reused for inputs, its module is not extended, because its key is a price series and its reader (`measure`) re-reads price caches.
- `family_convention.convention` is the one owner of a convention version; `averaged_position.convention_as_of` reads it and copies nothing.
- `forward_holds.hold_reason` already HOLDS an unreproducible station (AVERAGED_HOLD). See §6: this is why intake does not refuse stations.

## 3. Sources, graded

| Source | Grade | What it supports |
|---|---|---|
| Breck, Cai, Nielsen, Salib, Sculley, "Data Validation for Machine Learning", SysML 2019 | A | Training-serving skew from "different code paths used for generation of training and serving data"; the remedy is one stored artefact read by both paths, which is what the stored judged params are |
| Sculley et al., "Hidden Technical Debt in Machine Learning Systems", NeurIPS 2015 | A | Configuration debt: a model's parameters re-derived from a mutable config, rather than versioned with the model, drift silently |
| Polyzotis, Roy, Whang, Zinkevich, "Data Lifecycle Challenges in Production Machine Learning: A Survey", SIGMOD Record 2018 | A | Serving data are validated against what the model was trained on, which needs a record of the inputs consumed; supports recording inputs so a later change is attributed (paraphrased, not quoted) |
| MLflow model registry documentation (Databricks) | B, sells a hosted MLOps platform | Store params with the model version at registration; shapes the field, not the decision |
| The argument the other way: this estate's own R-002 and the ratchet's round 1 (`research/R-PAPER-PARAMS-PROVENANCE.md` §4) | D, our own record | A stored copy beside `GRIDS` is a second owner of the same values, the defect R-002 was. Answered in §6: the stored copy is compared with the derivation at admission and the leg is held whenever they part, so it is never a silent second owner |

Decide on A; B shaped the field name only.

## 4. Differential

Two candidate gaps, and what separates them:
- **(G1) The forward runs the wrong params today.** Refuted by measurement: 14 of 14 point strategies' runtime params equal their T0 pin, and 0 of 49 legs would be held by the new check (§7).
- **(G2) Nothing ties the forward's params to what was judged, and nothing stops T1 when they part.** Supported: intake drops the judged params for a point row; the fallback reads `GRIDS[family][1]` (version 1) whatever version is ruled; a T0 pin drift raises in T0 and T1 steps on.

The evidence that separates them is the live hold count: 0. The gap is G2, latent.

## 5. The gap (R3)

What is missing: a stored record of the judged params, compared at admission; a derivation that reads the ruled convention version; a T1 hold on a pin drift or a moved derivation; a record of the input values first consumed.
What the system does today in its absence: re-derives a point strategy's params from the book on every run, so a later convention or scope edit would move a strategy already in paper; T0 would refuse the drift and T1 would trade it; an input rewrite of a consumed date reaches T0 as an unattributed data revision.

**What the mechanism does that the check does not require:** the hold names which of the two (pin, derivation) moved and both values; the consumed-inputs record is keyed by the input's own name, so two strategies reading one input share one record and a rewrite is named once, with its first and current value.

## 6. Classification

Not money, not a venue order, not the universe or compliance, not an amendment, not an append-only rewrite, not an external send. **No new number:** the hold reads existing equality; the input window is admission to the newest kept bar, both existing. The intake refusal is the ruled behaviour.

One reading of the ruled words is mine, and is PROVISIONAL (R-CL663-1, §9): a STATION is not refused at intake. Its record is already stored (F102) and `forward_holds.hold_reason` already holds one that does not re-derive, lifting when it does. A second refusal at intake would duplicate that module and be harsher than it, which is the break test's last item.

## 7. Measured on this tree (derived from data: the live stores, read-only, 2026-11-12)

- `params_basis` over `data/tester/registry.jsonl`: 35 buy-and-hold, 14 derived (named fallback), 0 stored, 0 station.
- `params_hold` per leg against `data/tester/t0_frozen.jsonl`: 49 legs, 0 unpinned, **0 held**. The fold changes no live strategy's behaviour.
- The fallback's params for the 14 point strategies are unchanged: `versions: {}`, so the convention is version 1, the book's own candidate.
- Consumed inputs: 0 aux-fed strategies in paper, so the record starts empty. Its value is zero until one is admitted, as the ratchet said.

## 8. Simulation leg

Not required. No figure, threshold or policy number moves: every decision here is an equality between two dicts or two values. The ratchet's §5 table, which was reasoned and not run, is run as tests instead: each of its six rows is a plant or twin in `tests/test_cl663_params_provenance.py` (scope edit after admission, an old row with no store, a station, buy-and-hold, a hand-admitted row through the fallback, a wrong derivation at admission).

## 9. Break test before adopting

- **Reused holdout, hindsight labels, small N, uncounted trials:** none: nothing here judges or selects.
- **Cost differences:** none.
- **A settled ruling it re-opens:** none. R-CL486-3 (the freshness block) is untouched; the hold sits after it.
- **An existing module it duplicates:** the first form refused an unreproducible STATION at intake; `forward_holds` already holds one. Dropped (R-CL663-1, provisional).
- **A wrong hold of a healthy strategy:** measured 0 of 49 (§7).
- **The judged date:** a version effective after the judge ran is not read (`convention_as_of(on=judged_on)`), pinned by a twin. A pass row without `run_on` falls back to the admission date.
- **A ruled v2 of a SCOPED family:** the creation loop's `apply_grid` scopes `GRIDS`, not a ruled version's candidate, so the judge would run v2's candidate unscoped while the derivation scopes it. Intake would then REFUSE that pass, by name. Refusing is the safe direction; the creation-side question is outside this row (LEFTOVERS).

## 10. Pre-mortem

Assume this failed in a month. Likely causes: a convention v2 is ruled and every new point pass is refused at intake because the judge's candidate and the derivation disagree on scope (§9, refused by name, visible as an intake halt lesson); or the tester loop's T0 runs after T1 in a cycle, so a new leg's first step has no pin yet (the hold reads None for an unpinned leg, by design, and T0 pins it the same cycle).

## 11. Results

`tests/test_cl663_params_provenance.py`: 21 collected, 21 passed. Against HEAD 391fd012's code (with the new store module copied in): 15 failed, 6 passed. The 6 are the consumed-inputs store's own tests; every plant fails at HEAD, and the twins there fail only because the API they call does not exist.

## 12. Reconciliation

The code ran the re-derivation; the vault ruled the stored params; the research (A) says one artefact read by both paths, and the estate's own R-002 says that artefact must not become a silent second owner, which the compare-and-hold answers. Where code and ruling disagreed, the cause was an unbuilt intent, not a stale document. The ratchet's claim that no strategy in paper runs on unjudged params is confirmed (0 held).

**Agreement:** the three legs agree that the forward must run what was judged and stop when it cannot; the measurement shows no live strategy affected today. They DISAGREE on one point, carried rather than closed: the A source on inputs (Polyzotis et al.) supports recording without freezing, which is what was ruled, so a rewritten consumed input is named and never prevented, and an aux-fed strategy's paper P&L recorded before the rewrite is not recomputed.

*Dated addition, 2026-11-18 (session A6, F74 / CL-322; a restatement, not new research):* this note grades
its sources in a table whose grade sits in a later column, and `tools/r24_conformance.py` reads a grade only in a
table's FIRST column. The rows below copy this note's OWN grades, unchanged, each citing the line it restates.
No source is added and none is regraded.

| Grade | Source, as graded in this note |
|---|---|
| A | Breck, Cai, Nielsen, Salib, Sculley, "Data Validation for Machine Learning", SysML 2019 (line 29) |
| A | Sculley et al., "Hidden Technical Debt in Machine Learning Systems", NeurIPS 2015 (line 30) |
| A | Polyzotis, Roy, Whang, Zinkevich, "Data Lifecycle Challenges in Production Machine Learning: A Survey", SIGMOD Record 2018 (line 31) |
