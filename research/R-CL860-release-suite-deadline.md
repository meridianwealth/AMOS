# R-CL860 — the release gate's compared suite ran with no per-test deadline (F118, session A7, 2026-11-19)

Built 784e31aa. Row logged by A4 (door 67beabab, vault 359a5fb9) while building r20261118-9af1181.

## Route (R4)

The claim: "the release gate's compared suite runs with no per-test deadline". The file is
`adaptive_apex/governance/suite_compare.py` `run_compared`, and the quote is
`plugins = ([GUARD_PLUGIN] if deny_network else []) + ([STORE_GUARD_PLUGIN] if guard_stores else [])`.
The deadline appears nowhere in that function. In `tools/release.py`, `SUITE_ARGV` and `run_suite` carry no `-p amos_test_deadline`.
Step 2 answered: the failing thing's own docstring. `test_deadline.py` says it was built "for the close's test
runs", and its only caller is `handoff_check.run_pytest` (grep, 2026-11-19). The gap is real, so the
claim stands. Step 5 (the store): A4 measured it, at 9,709 CPU-seconds on one base worker, against a whole
suite of 1,390 s.

## Check what exists

`tools/capability_inventory.py --check test_deadline` finds `governance/test_deadline.py` (the mechanism,
with `PLUGIN_DIR`, `PLUGIN_ARGS` and `with_plugin_path`) and `governance/pytest_plugins/amos_test_deadline.py`
(the self-contained hook). Nothing new was needed. The build reuses both and adds no second deadline.

## Differential

1. The gate loads no deadline. Evidence: the code above, and the hang lasting until a person killed it.
2. A deadline is loaded, but the hung test blocks in C code where the watchdog cannot reach. This is
   ruled out by the plugin's own docstring: faulthandler's watchdog is a C thread, and it dumps even then.
3. The test was not hung, only slow under load. The measured 2.7 h is 7x the whole suite and 12x
   the slowest single test (795.6 s, durations store, F140's basis). Either way, nothing named it.

## Gap (R3)

What is missing: a bound on any one test's time inside the release gate, on BOTH sides, and a record
of which test was cut. What the system does today without it: one looping test holds `tools/release.py
build` indefinitely. The build never reaches its gates, stamp or release-acts row, and nothing names the test.

What the mechanism does that the check does not require:
- the base side (an older commit) gets the plugin from the gate, not from its own tree;
- the stack of the cut test is kept in the record (`runs[side]["deadline_dump"]`);
- the plugin now writes the dump past pytest's fd capture (see Measure), which repairs the close path too.

## Classification

Release-gate tooling. It touches no money, venue order, universe or compliance path. It is not a §51 or
§46.3 act, and it introduces no new number in a decision path: DEADLINE_S is F140's 3,600 s, reused.
It stays inside the delegation interval.

## Pre-mortem

- A legitimate test slower than 3,600 s under release load gets cut. The slowest test measured is
  795.6 s, so the margin is 4.5x (F140's basis). `AMOS_TEST_DEADLINE_S` overrides it for one run.
- The serial tail is cut, and the whole side reads INCOMPLETE rather than naming one item. That is the
  intended fail-safe (never PASS), and the dump names the test.
- The base tree shadows `amos_test_deadline`. It cannot: the plugin folder is APPENDED to PYTHONPATH and
  adds one module name.

## Research (graded)

| Source | Grade | Finding |
|---|---|---|
| Python docs, `faulthandler.dump_traceback_later(timeout, repeat, file, exit)` | A (primary, the implementation) | dumps every thread's traceback after `timeout` from a watchdog thread; `exit=True` calls `_exit(1)` |
| pytest docs, "How to capture stdout/stderr output" (fd capture is the default) | A (primary) | under `--capture=fd`, fd 1 and 2 are redirected to temporary files for the test's duration, so a write to fd 2 during the test lands in the capture |
| pytest-timeout README (`timeout_method` signal or thread) | B (a plugin's own author documenting it; it sells nothing but adoption) | the thread method dumps stacks and `os._exit`s, the same shape; AGAINST adding it: not installed here, and F140 already chose the standard library to avoid a dependency |
| pytest-xdist docs, "worker crashed" handling | A (primary) | a worker that dies mid-test is reported as a failure of that test id, and a replacement worker continues |

## Reconciliation

- Code: the close path loads the deadline, but the release gate does not.
- Vault: the row says the same thing, measured by A4.
- Research: faulthandler is the right mechanism, but under fd capture the dump goes to the capture
  file, which `_exit` discards.

So the plugin's docstring ("writes every thread's stack to the worker's stderr") was true only
without capture. That is an overturned assumption in our own code, found here. Under xdist the test is still named by
the crash report, which is why F140's plant passed.

## Measure (on this tree)

- HEAD 7dc858f4, plant: the base side ran into a 150 s bound uncut (`exit None`). RED.
- With the gate wired but the old plugin, the serial plant was cut at 5.7 s (`exit 1`) but `deadline_dump`
  was None: the dump was lost to fd capture. Measured, and that is what produced the fd-dup fix.
- After: all 4 CL-860 nodes pass, and so do the 4 F140 nodes. The xdist plant reads the looping test in
  `blind_spot` (base side failed) with the healthy test passed.

## Simulation

No figure, threshold or policy moves (the deadline is F140's), so no MC is owed by step 13.

## Break-test

Reused holdout, hindsight labels, small N, uncounted trials and cost differences do not apply (no
statistic). The fix re-opens no settled ruling: F140's deadline and basis are unchanged. It duplicates
no module: it reuses `test_deadline`.

**Agreement:** code, vault and research agree on the gap. They disagreed on one point, whether the
dump reaches stderr. The research was right and the plugin's docstring was wrong. Fixed in the plugin.

## Graded sources, grade first (dated addition, 2026-11-19, session A7)

*Added after CL-863's R-24 (c) check (21097e96) read this note as having no graded A/B row: the table
above puts the grade in its second column, and the check reads the first. Same sources, same grades, re-laid.*

| Grade | Source | Finding |
|---|---|---|
| A | Python docs, `faulthandler.dump_traceback_later` | a watchdog thread dumps every thread's traceback after the timeout; `exit=True` calls `_exit(1)` |
| A | pytest docs, "How to capture stdout/stderr output" | fd capture (the default) redirects fd 2 to a temporary file while a test runs |
| A | pytest-xdist docs, worker crash handling | a worker that dies mid-test is reported as a failure of that test id, and a replacement worker continues |
| B | pytest-timeout README (its author; it sells adoption) | thread method: dump stacks and `os._exit`, the same shape. AGAINST adding it: not installed here; F140 chose the standard library |
