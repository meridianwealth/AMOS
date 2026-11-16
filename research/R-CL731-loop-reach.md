# R-CL731: the standing loops reached the close through the dispatcher (F140-CLOSE-COST, session A9, 2026-11-16)

CL-731 was logged by A3 (vault 68606c05, code lines 3d902686). It is CL-601's mechanism by a second route.

## Route (R4)

**The claim:**
- `tests/test_f98_store_writes.py::test_the_census_reaches_what_the_loops_launch` asserts *"not any(p.startswith("scripts/mc_") for p in ex)"*.
- That test, and `test_no_standing_loop_rewrites_a_store_in_place`, fail on the working line.

**Step 2, the docstrings.** `red_cause.py` says the alerts loop must not reach the close: *"with them here, the alerts and executor loops' closure reached `handoff_check`, the release export and the gate scripts"* (CL-601).

**Step 5, measured on this tree (dba19475 + sync).** `import_closure.closure` of `dispatcher.py` and of `clear_rule.py` both contained `handoff_check.py` and `release_gates.py`. The chain:
1. `alerts/rules.py` imports `clear_rule`;
2. `clear_rule.red_returned` lazily imports `dispatcher` (bd42c7ad, A10 F172);
3. `dispatcher.read_world` lazily imported `handoff_check` (2c408339), and only to call `_tools_module("fold_clusters")`.

## Differential

- **G1:** the dispatcher borrows a loader from the close. *Evidence:* the only `handoff_check` use in `dispatcher.py` was `H._tools_module`.
- **G2:** `clear_rule` should not import the dispatcher. That file is held whole by A10, and the narrower cut is G1. With G1 fixed, the dispatcher's closure no longer reaches the close, so G2 is not needed.

## Gap

The dispatcher has no loader of its own for `tools/` modules. So every reader of the dispatcher (`clear_rule`, and through it `alerts/rules.py`) carries the close's whole closure into the standing loops.

## Classification

Engineering: an import edge. No decision path, money, venue, universe or compliance is touched.

## Pre-mortem

- **A second copy of `fold_clusters` loaded under another name** would split its caches. *Answer:* the loader uses the SAME module key `_hc_fold_clusters`, so a process holds one copy whichever loader ran first.
- **A future reader re-adds a lazy close import.** *Answer:* the plant reads the census's own walker, so it reds on any route.

## Research

No external source moves this. It is the estate's own CL-601 rule, applied again, and no figure moves, so no simulation is owed. The census's walker is the evidence.

## Build

`dispatcher._tools_module(name)` loads `tools/<name>.py` under the key `_hc_<name>`, and `read_world` uses it. `handoff_check` is no longer imported by the dispatcher.

**What it does that the check does not require:** it removes the close from every importer of the dispatcher, not only from the alerts loop.

**Plants:** `tests/test_cl731_loop_reach.py`.
- The dispatcher's and clear_rule's closures do not reach `handoff_check` or `release_gates`. Both were RED before the fix.
- The twin: the close's own entry still reaches both.

**Tests:** focused (four dispatcher test files plus the plants) and the F98 census: 184 collected, 183 passed, 1 failed.
- `test_the_census_reaches_what_the_loops_launch` is GREEN now.
- `test_no_standing_loop_rewrites_a_store_in_place` still fails on ONE site: `adaptive_apex/governance/scratch.py:99 make_root`.
- That reaches the loops by a DIFFERENT route: `alerts/rules.py:822` imports `estate_copies` (0070d78b, A5 F182 / CL-717), which imports `scratch`.
- It is not CL-731's chain, so it is routed to amos-assistant and not touched here.

**Agreement:** the walker, the census and CL-601's docstring agree on the close's reach. **Disagreement:** none.

## Route 2, 2026-11-16, same day (session A9): the census at the loop, before and after

amos-assistant made A9 the one owner of CL-731. The aim is that no standing loop reaches the close machinery, measured with `store_write_census.loop_reach`.

**Before** (A5's census at cb248c7e): the alerts and executor loops each reached 527 files. Among them were `handoff_check`, through the dispatcher, `assignment_health` and `red_cause_probe`, plus `estate_copies` and `scratch`.

**After route 1** (9d98ae2e): 470 files each. The only close files left were `estate_copies` and `scratch`, by one path: `scripts/loop_alerts.py` -> `alerts/rules.py` (`disk_space`, A5 F182 / CL-717, 0070d78b) -> `estate_copies` -> `scratch`. Traced shortest-path on the census's own import edges.

**Gap.** `disk_space` only READS the temp-folder census. But the census lived in `estate_copies`, the close's maker of estate copies, which imports `scratch` and so `make_root`'s in-place owner write.

**Built.**
- `governance/scratch_owner.py` holds `OWNER_FILE` and `owner`, read-only. `scratch` re-exports both.
- `governance/estate_census.py` holds the family prefixes, `family` and `census`, read-only. `estate_copies` re-exports them (`_family` is now `family`).
- `rules.disk_space` imports `estate_census`.
- No behaviour moved: the twin asserts the same census from both modules on a planted temp folder.

**After route 2:** alerts and executor each reach 470 files, and **no close file** (handoff_check, release_gates, red_cause_probe, estate_copies, scratch, sealed_suite, release).

**Plants:**
- `test_plant_no_standing_loop_reaches_the_close_machinery` was RED on 9d98ae2e and is GREEN now.
- `test_twin_the_read_only_census_reads_what_the_estate_census_read` is GREEN.

**Tests.** Focused over the seven changed paths (31 files) plus `test_f98_store_writes`: 804 collected, 802 passed, 1 skipped, 1 failed. The failure was `test_cl717_disk_watch.py::test_the_page_names_the_temp_census`, which stubbed `estate_copies.census`, the old seam. Its stub now targets `estate_census` (one import line, edited by function identity); what it asserts is unchanged. That file is now 16 passed. **Both F98 census tests are GREEN.**
