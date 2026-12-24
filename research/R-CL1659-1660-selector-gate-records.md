# R-CL1659 / R-CL1660 — the two F139 gates read RED at test-select-5 on harness drift and unrun records (F139, session A14, 2026-12-24)

Rows: CL-1659 (logged by A5) and CL-1660 (logged by A7), both under F139-SUITE-TIME-ONE-RUNNER, hand #4
held by A14. Worktree wt-A14, synced to fcbad6b27 before any run. Claim taken at fcbad6b27.

## Route (R4)

**CL-1659, the claim:** `scripts/mc_f139_selector_reach.py` crashes before it judges anything. FILE and QUOTE,
reproduced on this tree (`research/data/R-CL1659/gate_on_head_fcbad6b2.out`, rc 1, 71 s):
`TypeError: plants.<locals>.eager_only() got an unexpected keyword argument 'below'`, raised at
`adaptive_apex/governance/test_select.py` line 363, `harness(self.root, self.imports, self.text, graph=self.graph, below=below)`.

1. Cached data: the gate's own output, above. It reproduces.
2. The failing thing's docstring: P3 is "import-time only", the harness with its one-hop ring removed. Nothing in
   it makes the call contract part of the plant.
3. Provenance and scope: the plant was written when `harness` had five parameters; `below` was added by f03bd404
   (A8, F139 / CL-1252, 2026-12-22). The plant's scope is the ring, not the signature.
4. Consumer: `Index.__init__` is the only caller and passes `below=` by keyword, so ANY substitute without it dies.
5. Store: `artifacts/mc_f139_selector_reach/` has records at test-select-4 only.
6. Ledger: the row's own text; no disposition exists. Answered at step 4: the defect stands.

**CL-1660, the claim:** `scripts/mc_cl554_suite_time.py` reads RED, "no replay on record: UNMEASURED". Reproduced
on this tree (`research/data/R-CL1660/gate_on_head_fcbad6b2.out`, rc 1): all seven plants RED as designed, then
`no replay on record: UNMEASURED, and the recall is what this gate exists to hold` / `CL-554 gate: RED`.
Step 2 answers: the gate's docstring says "a selector changed without a new replay reads RED". The gate is doing
what it is for; the record it reads was never written at `VERSION = "test-select-5"` (`test_select.py` line 67).

Found in the act (same cause, same row family): once CL-1659 is fixed the selector-reach gate RUNS, all six plants
fire, and it still reads RED on four records missing at test-select-5: the H1 probe, the CL-554 replay (H2), the
CL-625 nightly arms, and the CL-554 dynamic sample (H4) (`research/data/R-CL1659/gate_after_build.out`). Two of
those are CL-1660's own records; the probe and the nightly are this gate's. All four are owed by the same bump.

## Check what exists (S3)

`tools/capability_inventory.py --check` on "plant signature", "harness signature", "selector version record":
no module. Grep for `inspect.signature` across `tests/`, `scripts/mc_*.py`, `adaptive_apex/governance/`: used in
unrelated tests, none pins a gate plant to the function it replaces. The stdlib's `mock.create_autospec`
exists (below) and was considered. The version-keyed record check exists already: it is each gate's own default
mode, and it is what caught CL-1660.

## Differential

- **(a) a one-off omission:** f03bd404 bumped the version and ran neither long mode. Evidence for: every record
  dir has -1..-4 and no -5; the bump's hand (F139 #4) has no submitted close yet, so its close never ran these gates.
- **(b) a missing mechanism tying a version bump to its records:** evidence against: the mechanism exists and
  fired, the default mode of both gates reads RED on a missing record, and the release gate surfaced it
  (A5's triage: one of the 20 gates GREEN in r20261207 and RED in r20261223). A new check would duplicate it.
- **(c) for CL-1659, a plant written to a signature, not to the function:** evidence for: the plant omits two
  parameters it ignores (`rule`, `graph` were present only by accident of the original signature) and one it
  must forward (`below`); nothing in the estate holds a plant's signature to its original.

(a) and (c) are the gaps; (b) is rejected on the evidence above.

## Gap (R3)

- **CL-1659:** missing is a contract between a gate plant and the function it stands in for. Today, when the
  real function gains a parameter, the plant dies on the first call and the gate reads RED on code it never
  measured, found only by a 70 s gate run at a release review. The build gives the plant the full signature and
  forwards `below`, and adds a one-second test that holds the plant's signature to `test_select.harness`'s.
  **What it does that the check does not require:** the gate only needs the TypeError gone; the test fails the
  NEXT parameter added to `harness`, within the fast closure set, before any gate run. And forwarding `below`
  keeps P3 faithful (without it every `import_time_edges` call recomputes `deep_names`, and a dotted import
  below a root would be planted out as a second, unplanned defect).
- **CL-1660 and the selector-reach records:** missing is the measurement, not a mechanism. The four records at
  test-select-5 are run and committed. There is no mechanism to build: the existing one (version-keyed records)
  caught it. Stated plainly so the row does not read as a fix of a mechanism.

## Classification

No money, venue order, universe or compliance; no §51/§46.3 amendment; no append-only rewrite (new record files
only; `write_record` writes new paths); no external send; no new number in a decision path (the 0.95 recall,
the arm rule and the budget are pre-registered, `research/R-CL554-suite-time-build.md` §2 ae245438 and
`research/R-F139-selector-reach.md` §9.3 01744ddb, and are read unchanged). Engineering, in the interval.

## Pre-mortem

Assume in a month these gates are RED again: (1) the next `VERSION` bump lands without its long modes again;
this build does not prevent that, the default modes still catch it, and the cost is a release triage; recorded as
the honest limit. (2) A future plant elsewhere drifts the same way: the parity test covers this plant only; other
gates' plants that replace a function (`mc_cl554_suite_time.py` P7 patches `direct_edges` with `lambda *a`, which
survives keyword-free calls only) carry the same exposure. (3) The replay's shipped recall falls below 0.95 at
test-select-5: then the gate is RED on a real measurement and that is a selector defect for F139, not this row.

## Research (graded)

| Source | Grade | Finding | Use |
|---|---|---|---|
| CPython 3.14.3 `unittest.mock.create_autospec` docstring, read in full from the installed stdlib | primary documentation (sells nothing; not a research claim) | "Functions or methods being mocked will have their arguments checked to check that they are called with the correct signature" | considered and NOT the fix: autospec checks the call against the REAL signature, which accepts `below`, then forwards to the side effect, which still raises. It guards the caller, not the substitute |
| Argues the other way: the same mechanism, autospec, says signature drift is the CALLER's error | same | by its design a mismatch is caught at the call site | rejected here: the caller is right (it matches the real function); the substitute is wrong, so the check belongs on the substitute |

| Grade | Source | Verbatim | Use |
|---|---|---|---|
| A | Gligoric, Eloussi, Marinov 2015, "Practical regression test selection with dynamic file dependencies" (Ekstazi), ISSTA; full text read this session by the R-CL1676-1 research leg (author page PDF) | §1: "RTS is safe if it guarantees that the subset of selected tests includes all tests whose behavior may be affected by the changes." | the property both gates exist to measure; a gate that dies on its own plant measures none of it, and a record never run leaves it unmeasured at the shipped version |

No literature beyond this was needed or read; the defect is a contract between two functions in this tree.
NOT USED: no external paper was requested.

## Reconciliation

Code: `harness` takes `below` (f03bd404); the plant does not; both gates key records by `TS.VERSION`. Vault: the
two rows describe exactly that, and CL-1660's own text names the fix (the replay run and its record). Research:
the stdlib's autospec guards callers, not substitutes. No disagreement on the defect; the one disagreement is the
FIX CL-1659's row names ("add the keyword to the plant"): it fixes this crash and not the next one, so the build
also adds the parity test. Why the row is narrower: it was written as triage of a release gate, scoped to unblock.

## Measured on this tree

Store: `artifacts/mc_cl554_suite_time/` and `artifacts/mc_f139_selector_reach/` on fcbad6b27, -1..-4 only.
Derived from data: the gate runs above; plants `tests/test_cl1659_selector_reach_plant.py` 2 RED + twin green
on the HEAD copy of the gate (`research/data/R-CL1659/plants_on_head_fcbad6b2.out`), 3/3 after
(`plants_after_build.out`). The nightly arms at test-select-5: 327 clusters, N0 12,443, N1 12,251, budget_ok,
direct_lost [], reach_ok (`research/data/R-CL1659/nightly_test-select-5.out`).

## Simulation

**Simulation leg (planted run):** tests/test_cl1659_selector_reach_plant.py

None beyond the planted run: no figure, threshold or policy moves. The records are the pre-registered gates' own measurements, run in
their own long modes against their own committed pre-registrations, read unchanged.

**Agreement:** the code, the two rows and the stdlib's documentation agree that the plant must accept what the real
harness is called with and that the records owed at test-select-5 are measurements, not a mechanism. They
disagree only on scope: the row asks for the keyword, the build also holds the signature, because a fix that
matches only this keyword reopens at the next one.

## Results

All runs 2026-12-24 in wt-A14, outputs under `research/data/R-CL1659/` and `research/data/R-CL1660/`.

- **CL-1659, FIXED.** Plants `tests/test_cl1659_selector_reach_plant.py`: on the HEAD copy of the gate, 2 failed and
  1 passed (the twin), `plants_on_head_fcbad6b2.out`; after the build, 3 collected, 3 passed, `plants_after_build.out`.
  The gate no longer crashes: it runs, its 6 invariants hold healthy and all 6 plants fire RED
  (`gate_after_build.out`, `gate_after_records.out`).
- **CL-1660, the record written, and it does not turn the gate GREEN.** `replay_test-select-5.json` (rc 0,
  `replay_test-select-5.out`): shipped recall 0.956 (N 412), but the pre-registered arm rule picks `all`, the
  selector ships `tests`, and the regex-retirement rule reads False. On the fixed co-change history every arm
  is identical to test-select-4 (n 295: tests 282, all 286, none 274, regex 275); the whole change is the
  nightly stream from the live `promotion_acts.jsonl` (117 events against 9). That is a finding, logged
  **CL-1676** (K06, needs a ruling; four steps under way, `research/R-CL1676-1-replay-population.md`, steps 1-3
  at 3fa20685, d7ebd876, 86233155). The gate reads RED on it: `gate_after_records.out`.
- **The selector-reach gate's own records**, all written at test-select-5:
  - nightly arms: 327 clusters, N1 12,251 of N0 12,443, direct_lost none, reach_ok (`nightly_test-select-5.out`);
  - H1 probe: one-hop and static each miss exactly `adaptive_apex/token_owner.py`, which the shipped selector
    carries through `boot` (CL-1251), not the harness the probe scores. That is a repair of a registered check,
    logged **CL-1677** (K05, needs a ruling);
  - H4 dynamic sample (`dynamic_test-select-5.out`): 59 of 59 tests read a Python miss, every one `token_owner.py`,
    because `run_dynamic` copies the reach as `closures | harness` without `boot`, logged **CL-1678** (K05, eng). The
    -3 baseline H4 compares against sampled a disjoint set of tests (0 of 60 shared), stated in the row.
- **Gates after the build:** F139 selector-reach RED on H1 (CL-1677), H2 via the replay (CL-1676) and H4 (CL-1678);
  CL-554 suite-time RED on the arm rule (CL-1676). Neither is GREEN, and neither reads RED on the crash or on a
  missing record any longer: each RED now names a measured cause with an owner.
- **Contract** (written here; `scripts/fix_loop.py` refuses CL rows): goes quiet, the TypeError and "no replay on
  record" lines; must not move, `test_select` (untouched), `TS.ARM`, `HC.REGEX_RETIRED`, the six plant verdicts.

**Where a build does not move the verdict, that is the finding (R3):** CL-1660's row read the RED as a missing
record; with the record written, the RED stands on the measurement. The three rows above are what it found.
