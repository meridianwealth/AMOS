# R-CL1540 O4 — every red-cause probe is timed by phase, so a week of closes says where an hour goes

Session A13, 2026-12-24, F345 / CL-1540 (eng). The ruling this builds is R-CL1540, RULED by Hussain 2026-12-24,
ledger addendum 2047: *"ys"* — O2 (a whole-localisation budget) declined; no number set; **O4 first: one week of
per-probe phase timing on the existing Cause.seconds path; any later per-probe bound returns to him as a numbered
proposal with its basis, and a timed-out probe never reads RED.** The four-step note it was presented from is
`research/R-CL1540-close-localisation-budget-four-steps.md` (read before this; its sources are not re-researched).

## 1. Route (R4)

**The claim, with its file and quote.** The four-step note, step 1: *"Where an hour inside one probe goes is NOT
located: the worktree, the vault copy, collection or contention for the machine are all candidates."* The code at
f43cee9f confirms there is no reading to locate it with: `adaptive_apex/governance/red_cause_probe.py`
`default_probe` runs `HC.HeadWorktree(...)`, `VP.gate_environment(...)` and `HC.run_pytest([node], ...)` with no
clock, and `close_causes` reads the clock only around a whole red (`c.seconds = took(t_red)`). Step 2 (the probe's
own docstring) and step 3 (CL-878's provenance: "times each red and the whole") answer it: the per-red time is
the finest grain recorded. The claim survives: no store holds a probe's phases.

## 2. Check what exists

`py -3.14 tools/capability_inventory.py --check "phase timing"`: no module. `--check localis`: 12 modules, of which
the relevant are `governance/red_cause.py` (the pure search) and, by reading, `governance/red_cause_probe.py` and
`governance/close_phases.py` (F237 / CL-891: the close's phase stamps and their reader). The close-level phases
(`verify`, `T`, `G`, `red cause`) exist; nothing goes inside a probe. pytest has its own per-node timing
(`--durations`), unused by `run_pytest`. **Built on, not beside:** the probe line is made and read in
`close_phases` (the module that already says where a close's hours went, writer and reader sharing one function as
CL-891 ruled), and the week's report is a `--probes` view of the existing `tools/close_phases.py`.

## 3. Differential

- **G1 (taken): no phase reading exists inside a probe.** The record can say a red took an hour in two probes, and
  nothing more. Separates from G2 by the code: no clock read between the worktree, the vault copy and pytest.
- **G2: the per-red seconds already locate it, read differently.** Rejected: a red's seconds are the sum of its
  probes and the search between them; no arithmetic on that one number splits a probe into its phases.
- **G3: the hour is the node itself (a slow test), so the existing `test_deadline` limit is the whole answer.**
  Not separable without the measurement, which is the point of O4. One real probe (section 10) spent 0.0 s in the
  node and 49 s making the worktree, so G3 is at least not the only reading.

## 4. Gap (R3)

**Missing:** a per-probe phase reading. **Today:** a close prints `red cause: <node> finished in N s, P probe(s)`,
and an hour-long probe is one opaque number; any per-probe bound would be set blind (the four-step note, step 3).

**What the mechanism does that the check does not require:** (i) the node's own seconds come from pytest itself
(setup + call + teardown), so pytest's start (interpreter, imports, conftest, collection) is separated from the
test rather than guessed; (ii) a phase the probe never reached is left off the line and read as not read, never 0,
and a share is computed only over the probes that read that phase; (iii) the line is printed even when the probe
raises or its worktree cannot be made, so the slow failures are not the ones that go missing; (iv) the writer and
the reader share `close_phases.probe_line`, so they cannot drift.

## 5. Classification

Engineering, inside the delegation interval. No new number in a decision path: the clock only times (S8: threaded
from `tools/handoff_check.py`'s edge, `time.monotonic`, as CL-878 already does); no verdict, label or bound reads
the line. `LONG_PROBE_S = 3600` in `tools/close_phases.py` is a REPORTING cut, chosen a priori (the ruling asks
where an hour goes; the four-step note's long reds have a median 3,964 s a probe) and read by no decision. No
money, venue, universe, compliance, amendment, append-only rewrite or external send.

## 6. Pre-mortem

Assume in a month it failed:
- (a) **The probe lines are not there.** A close's red cause runs from `tools/handoff_check.py` `print_causes`
  with `clock=time.monotonic` and `log` defaulting to `print`, which the queue's run file captures. Read in
  `tools/close_queue.py` (`start`): each close runs `tools/handoff_check.py` from a clean worktree at its pin, the
  working tip (CL-608, CL-861), so the lines appear on the first close that runs after this commit lands, with no
  release act. The week starts at that close, and the report is read with `--since` that day.
- (b) **`--durations` changes a probe's verdict.** It adds a report section only; the FAILED/ERROR parse and the
  last summary line are unchanged (pytest prints durations before the short summary). The real-pytest twin pins
  the unasked run, and the asked run reads the same red.
- (c) **The timing itself costs time.** Seven clock reads and one `--durations` report a probe; measured on the
  live probe, the report adds no visible phase (node 0.0 s, pytest 16.1 s).
- (d) **A probe that raises loses its exit times.** The teardowns run in `finally` and are timed there.
- (e) **CL-611's re-run check (`tools/close_queue.py`) and W3's `reason_probe` are untimed.** They are probes too.
  Left untimed by scope: the ruling's question is the localisation's hour. Stated as a LIMIT.

## 7. Research, graded

The four-step note's table stands and is not re-read: Henderson et al. ICST 2023 and 2024 (A, unreplicated);
Berndt, Baltes and Bach ICSE-SEIP 2024 (A, unreplicated, ARGUES THE OTHER WAY: tight timeouts manufacture
failures); git-bisect's spec. They bear on a later bound, not on this measurement. The one new source:

| Grade | # | Source | Finding |
|---|---|---|---|
| A | S0 | Henderson, Dorward, Nickell, Johnston and Kondareddy, "Flake Aware Culprit Finding", ICST 2023 (Google; A, unreplicated), read in full for the four-step note on 2026-12-23 and not re-read: "resource exhaustion due to a noisy neighbor resulting in a test exceeding its time limit" | a probe's slowness can be the machine, not the test: the phase split must separate the node from what surrounds it, which `node` against `start` does |
| spec | S1 | pytest 9.0.3's own `--help` on this machine, 2026-12-24 (the tool's own spec; pytest sells nothing): "--durations=N Show N slowest setup/test durations (N=0 for all)"; "--durations-min=N Minimal duration in seconds for inclusion in slowest list. Default: 0.005 (or 0.0 if -vv is given)." | `--durations=0 --durations-min=0` reports every node's setup, call and teardown; the probe sums them |
| D | S2 | one timed probe on this tree, section 10 | worktree 49.0 s, removal 14.5 s, pytest 16.1 s, node 0.0 s of 83.2 s |
| B (argues the other way) | S3 | the four-step note's own reading: a single probe of about an hour may be machine CONTENTION, which a phase split cannot name (it shows where the wall time went, not why it was slow) | the report says WHICH phase; why that phase was slow stays a second question |

S0 was read in full for the four-step note and is not re-read; the measurement is our own (grade E in the
four-step note: no source measures the per-probe tail, so this is ours to make).

## 8. Reconciliation

Code: CL-878 times a red, not a probe. Vault/ledger: addendum 2047 rules the probe's phases be timed for a week.
Research: no source measures the per-probe tail. They disagree only in grain, and the cause is an **unbuilt
intent** (CL-878's own LEFTOVERS waited on "a week of phase lines" without the lines that could say where inside a
probe). Reconciled by timing inside the probe, on the same edge clock.

## 9. Measured on our stores

Measured on this tree, 2026-12-24, read-only: `py -3.14 tools/close_phases.py --probes --since 2026-12-17` reads
48 runs on the close queue's record and **0 probe lines** (as expected: no close has run this code). The week starts
at the first close run after this commit lands. Derived from data: the four-step note's per-red figures stand
(`research/data/R-CL1540/localisation_time_2026-12-23.txt`).

## 10. Simulation leg

**Simulation leg (planted run):** tests/test_cl1540_probe_phase_timing.py

No figure, threshold or policy moves, so no Monte Carlo (FIX_DRILL step 13 applies where one does). The plants run
the probe on a staged clock (every phase a known amount) and on a real pytest. One live probe was run end to end,
unlinked (no link onto any store), at HEAD f43cee9f on
`tests/test_cl1591_mc_f168_r24_dict.py::test_twin_a_conforming_gate_still_reads_conforming`
(`research/cl1540/one_live_probe_f43cee9f.txt`):

`probe phases: at f43cee9f97 absent=0.1 worktree=49.0 vault=2.8 pytest=16.1 node=0.0 vault_release=0.6 removal=14.5 total=83.2 result=green`

One probe is not the week and decides nothing; it shows the line is made on the real path, and that on an
unlinked probe the worktree (which checks out data/ and artifacts/) and its removal took 76% of the time.

## 11. Break-test before adopting (addendum 411's seven items)

1. **Reused holdout:** none; nothing is fitted or judged. The week's report reads closes not yet run.
2. **Hindsight labels:** none; phases are read as they happen, by the close's own clock, not reconstructed.
3. **Small N per cell:** the risk is real for the REPORT: probes of an hour or more were 60 reds in five weeks.
   The report prints each phase's `read` count beside its share and median, so a share on few probes is visible
   as such. No decision is taken on it here.
4. **Uncounted trials:** none; no gate or threshold is tried.
5. **Cost differences:** a timed probe asks pytest for durations, which an untimed one does not; the verdict path
   is unchanged (twins), and the cost was not visible on the live probe.
6. **A settled ruling it re-opens:** none. It is the act R-CL1540 rules; it sets no bound, and a timed-out probe
   is not introduced (nothing times out here). CL-891's close phases and CL-878's per-red lines are unchanged.
7. **An existing module it duplicates:** none; it extends `close_phases` (writer and reader together, CL-891's
   rule) and `tools/close_phases.py`, and uses pytest's own timing instead of a second one.

## 12. Plants

On HEAD f43cee9f (`research/cl1540/plants_on_head_f43cee9f.txt`): 16 collected, 13 failed (11 plants and 2 tests of
the new line's surface), 3 passed (the twins: an untimed probe reads the same and asks no durations; an unasked
`run_pytest` reports no seconds; a caller's probe is never replaced). Built: 16 passed. With the neighbours
`tests/test_cl891_close_phase_split.py`, `tests/test_cl878_close_localisation_cost.py` and
`tests/test_cl1348_absent_node_window.py`: 70 passed. The first focused run (940 passed, 1 failed) found the
selection census (`tests/test_cl899_selection_by_file.py`) red on the new splat of the two `--durations` flags; it is
declared in `pytest_launch.BOUNDED_SPLATS` (two fixed flags or none), and the focused re-run, 6 paths, 61 files:
focused: 968 collected, 968 passed (`research/cl1540/focused_build.txt`).

## 13. Agreement

**Agreement:** the ruling, CL-878's leftover and the code agree that no reading exists inside a probe, and the
build adds exactly that reading on the existing edge clock. They DISAGREE on what the week will show: the
four-step note's candidates were "the worktree, the vault copy, collection or contention"; one live probe points at
the worktree, and contention cannot be named by a phase split at all (S3). That disagreement is what the week
measures; nothing is decided on one probe.
