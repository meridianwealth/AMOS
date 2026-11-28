# R-F166 — driving one creation-loop stage without the loop's live stores (CL-387, CL-389)

Session A7, worktree wt-A7, 2026-11-13. Cluster F166-LOOP-STAGES-LIVE-ROOT, rows CL-387 and CL-389,
handed 2026-11-13 by amos-assistant. This builds on A3's station-1 to station-3 research,
`research/R-F96-suite-writes-repo-cache.md` (its mechanism M4), and does not repeat it.

## Route (R4)

**The claims, with their files and quotes.**

- CL-387 (vault register): four tests *"overwrite the LIVE creation loop's data-gate state store on
  every suite run"*. The writer is `scripts/loop_background.py` `prepare_instrument`:
  *"_dr.write_text(STATE / "bg_data_gate.json", ..."*, with `STATE = REPO / "data" / "loop_state"`.
- CL-389: a test *"appends a planted parked cell to the LIVE park store"*, depending on order. The
  ledger is `adaptive_apex/research/creation_gate.py` `context`:
  *"ledger=gaps.Ledger(os.path.join(root, gaps.PARK_STORE))"*. Five of the loop's six station-1
  calls pass no root, so `root="."`, the working directory; the context is cached in `_CTX` per
  (run date, root).

**The step that answered: 5, the store that records what happened.** Measured in this worktree on
2026-11-13, which has no link to the live stores (section 28.F):

- the two exempted files, run alone, wrote `data/loop_state/bg_data_gate.json`;
- the worktree's own park store already held the planted row from 2026-11-11, `TINY-USD.CC`,
  `history_floor`, *"10 bars < 504"*;
- re-runs append nothing only because `Ledger.park` writes on a change of state. That is why the
  write showed *"once in six"* runs: it is deterministic on a fresh store, and invisible once the
  row exists.

Step 2, the owner's docstring, gave the governing constraint. `adaptive_apex/research/loop_sandbox.py`
says *"Build-order ruling R-15: the leak is fixed on the harness side; the loop is not edited to
accommodate its sandbox."*

## Differential

1. **The loop's stages have no root parameter (A3's M4 reading).** The fix would be a `root` on
   `prepare_instrument` and `run_cell_pipeline`. Against it: R-15 forbids editing the loop for its
   sandbox, and in production `"."` and `REPO` are the same folder. `scripts/daemon_manager.py:545`
   launches the loop with `cwd=ROOT` and the script path under `ROOT`, so the loop is not wrong in
   production.
2. **The harness's sandbox moves the loop module's paths but not station 1's.** `redirect_loop_paths`
   moves what the loop module binds, which takes the gate state with it (CL-387). It cannot reach
   `data_gaps.PARK_STORE` and `GAP_STATE`, which `creation_gate` joins to the working directory,
   and it leaves `creation_gate._CTX` holding any context built earlier in the process (CL-389).
   Evidence that separates the two readings: with `redirect_loop_paths` applied and nothing else,
   the write fence refused `data\loop_state\bg_parked.jsonl.lock` in the tree, and a context cached
   before the redirect wrote its own ledger. That was the plant run against a no-op station-one
   half. Production writes the right store, so this is a sandbox gap, not a loop defect. **Taken.**
3. **The tests are at fault, not the code.** The fix would be to stub the gate in the tests. That
   removes the coverage the tests exist for: `test_cell_cost` asserts the cost leg that runs AFTER
   the gate. Rejected.

## Gap (R3)

**What is missing:** a harness way to drive a loop stage with station 1's stores and its cached
context inside the scratch. **What the system does today without it:** a sandboxed drive writes the
live park store (one planted row, kept for ever, in an append-only record that
`tools/data_gaps.py` folds into open items). The CL-378 store guard refuses that write, but only
because two file-level exemptions hold it open. Which test writes depends on which test first built
the cached context in that worker.

## Classification

No money, venue order, universe, compliance, amendment, append-only rewrite, external send, or new
number in a decision path. The production loop is not edited. The change is test infrastructure plus
one harness function. Engineering's to make.

## Pre-mortem

*Assume this failed in a month: why?*

- (a) A new station-1 store is named somewhere other than the two modules. **Mitigation:** the moved
  constants are derived from those modules' namespaces, and the plant drives the stage under the
  write fence, which refuses ANY write outside the scratch.
- (b) Moving a shared module's constants leaks into later tests. **Mitigation:** everything is
  restored on exit, and `_CTX` is cleared on exit too. A test pins both.
- (c) An input is moved and a gate reads empty config. **Mitigation:** only relative "data/..."
  constants move. A test pins that `ITEMS` (config) stays.
- (d) Moving `creation_gate.STATE_DIR` changes what the context reads (progress, failures). Inside
  the sandbox it reads the redirected loop's own scratch, which is the consistent reading. Outside,
  nothing changes.

## Research, graded

Sources from the literature as known, the same set A3 graded for F96, re-used and not re-read.

| Grade | Source | Use here |
|---|---|---|
| A | Gyori et al., "Reliable testing: detecting state-polluting tests", ISSTA 2015 | A polluter writes shared state that a victim reads. The fix belongs at the polluter. Here the shared state is the process-wide `_CTX` and the module constants. |
| A | Shi et al., "iFixFlakies", FSE 2019 | A *cleaner* that resets shared state between tests is a legitimate fix for order dependence. That is the `_CTX.clear()` on entry and on exit. |
| A | Luo et al., "An empirical analysis of flaky tests", FSE 2014 | Order dependence comes from state shared outside the test. CL-389 is a case. |
| A, argues the other way | Bell and Kaiser, "VMVM", ICSE 2014 | Full per-test isolation is costly, and many dependencies are benign. So reset the ONE shared object and move the named stores, rather than isolate the process. |
| B | pytest docs, `tmp_path_factory` (the maintainers; they sell nothing) | A fixture's folder must not collide with the test's own `tmp_path`. Found by running it: two tests make `tmp_path/data/loop_state` themselves. |

## Reconciliation

- **Code:** in production the loop writes `REPO` and `"."`, and they are the same folder.
- **Vault:** R-15 rules the harness side. The register rows name the tests.
- **Research:** fix the polluter, and add a cleaner.

The two readings that disagree are A3's M4 ("a `root` parameter on the loop's stage functions") and
R-15. **Why:** M4 was a station-5 question written before R-15 was read against it. R-15 is the
settled ruling, and the harness-side fix needs no loop edit, so the reconciled picture is
harness-side.

## Own measurement (this tree, 2026-11-13)

- **Before:** the 10 + 26 = 36 tests of the two files passed WITH the two exemptions, and wrote
  `data/loop_state/bg_data_gate.json`. The base versions of the files, run against an empty
  exemption list, ERROR at the guard on exactly four tests, CL-387's four:
  `test_the_loop_prices_a_REGISTERED_instrument_from_the_registry_whatever_its_bucket`,
  `test_the_loop_charges_an_unregistered_fx_pair_its_KIND_not_its_bucket`,
  `test_prepare_instrument_returns_a_frozen_cell_when_every_gate_passes` and
  `test_continuous_mode_dates_the_cell_by_the_DATA_and_not_by_run_on`.
- **After:** the same 36, collected and passing, plus the new file, `test_loop_sandbox` and
  `test_suite_store_guard`: 81 passed, nothing written under the tree's `data/` or `artifacts/`,
  and the exemption list EMPTY.

## Simulation

Not run. No figure, threshold or policy in a decision path moves (drill step 13 applies where one
does). The proof is the plants under the write fence.

## Break test (addendum 411's seven)

- **Reused holdout, hindsight labels, small N, uncounted trials, cost differences:** not applicable.
- **A settled ruling it re-opens:** none. It follows R-15, where the alternative would have
  re-opened it.
- **An existing module it duplicates:** none. It EXTENDS `loop_sandbox` (I06), found by S3's
  search, beside `redirect_loop_paths`. It does not replace the write fence; the plants use it.

**Agreement:** the literature, the store measurement and the plants agree on the mechanism: a
shared cached context plus constants the sandbox did not move. They also agree on the fix: move the
stores, and clean the cache on entry and exit. They disagree in one place, the A3 M4 proposal
against R-15, and it is resolved for R-15 above. The production loop is unchanged, so the change
leaves nothing about the standing loop to measure.
