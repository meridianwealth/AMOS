# R-CL1661 — a gate that needs arguments crashes when run bare, and reads RED

Session A7, 2026-12-24, F140-CLOSE-COST / CL-1661 ([HARNESS], logged by A5, owner A7). Base bfd3e7f39.

## Route (R4)

Claim: `scripts/mc_r_cl1103_1_read_index.py` `main`, at bfd3e7f39, line 132:
"rec, close_runs = Recording(argv[1]), argv[2]". Run with no arguments it raises
`IndexError: list index out of range`, rc 1.

- Step 1 (own cached data) ANSWERED: the row's own measurement, F214's close record
  `data/governance/close_runs/F214-20261201T020015Z-376-run1.txt`, and base r20261207-0ba5bb7's stamp carry the
  traceback tail, rc 1 in 0.8 s. Reproduced on this tree: `tests/test_cl1661_gate_argv_refusal.py`'s RED plant.
- Step 2 (the consumer's docstring): `adaptive_apex/governance/release_gates.py` `read_run`, the CL-543
  comment: "an argparse usage exit gave no verdict, so it is NEEDS_ARGS and never a RED"; CL-1094 D4 reads an exit-1
  refusal only for a `raise SystemExit("<message>")` in a branch reading the parsed arguments. An IndexError is
  neither, so `read_run` returns `GREEN if r["rc"] == 0 else RED`: RED.
- Step 4 (who consumes): `run_gates` in the release build and the nightly promotion, which run each selected gate
  bare.

Clause (b) does not apply: step 2 answers; the claim SURVIVES as a defect (the gate gives no verdict and is read
as one).

## Differential (FIX_DRILL step 4)

- G1, the gate lacks an argument refusal the runner can read: separated by the twin. With argparse positionals a
  bare run exits 2 with `usage:` and `read_run` reads NEEDS_ARGS with no change to the runner.
- G2, the runner should read any crash before measurement as NEEDS_ARGS: rejected. A crash is not distinguishable
  from a real fault in the gate (CL-997's rule: a refusal on anything the run computed stays RED); widening the
  reader would hide broken gates.
- Class check, measured on this tree: an AST scan of every `scripts/mc_*.py` `main` for `argv[k]`, k >= 1, outside
  a branch whose condition reads argv, finds TWO: this gate and `scripts/mc_cl1200_settle_lag.py` line 325,
  "cache = pathlib.Path(argv[1])" (A8, F43 / CL-1200; its run of record is done, addendum 1774). A third hit,
  `scripts/mc_f58_ratified_followups.py`, is inside `if argv and argv[0] == ...` worker branches: guarded.

## Gap (FIX_DRILL step 5, R3)

Missing: a gate that needs positional inputs has no way, as written, to say "not run: needs arguments" to the
runner, and nothing stops the next gate from being written the same way. Today such a gate is a permanent RED on
every release and close it is selected for, which no fix of the code it gates can clear.

What the mechanism does that the check does not require: the census test refuses the SHAPE in every
`scripts/mc_*.py`, so a third gate written this way goes red in its own build, before any release runs it; the
check (this gate reading NEEDS_ARGS) needs only the one edit.

## Classification (FIX_DRILL step 6)

Harness: an argument parser in two research gates and a test. No money, order, universe, compliance, amendment,
append-only rewrite, external send or new number. Within the delegation interval. The scored paths of both gates
are unchanged: only how the same argv is parsed.

## Pre-mortem (FIX_DRILL step 7)

Assume it failed in a month: (1) a new gate indexes `sys.argv` at module level, outside `main` (the census reads
`main` only; `mc_build_sandbox.py`'s module-level `sys.argv[1]` is inside its PROBE child source string, not run
bare); (2) a gate reads `argv[1]` behind a guard that is not about argv. Both stay possible; (1) is named here as
the census's limit. (3) The argparse form rejects an argv a past run of record used: both docstrings' usage lines
(`RECORDING_DIR CLOSE_RUNS_DIR [--out FILE]`, `cache [--out]`) parse the same under argparse.

## Research (FIX_DRILL step 8)

| Source | Grade | Finding |
|---|---|---|
| `release_gates.read_run`, CL-543 and CL-1094 D4 comments | own code | a usage exit 2 reads NEEDS_ARGS; an IndexError reads RED |
| Python `argparse` documentation, positional arguments (docs.python.org/3/library/argparse.html) | primary, vendor documentation | a missing positional makes `parse_args` print usage and exit 2 |
| A | Rausch, Hummer, Leitner, Schulte, "An Empirical Analysis of Build Failures in the Continuous Integration Workflows of Java-Based Open-Source Software", MSR 2017, doi:10.1109/MSR.2017.54. NOT USED: not read in full | would bear on how often CI reds are harness or configuration failures rather than faults in the code under test; nothing here rests on it |

Arguing the other way: G2 (the runner should absorb crashes) above, rejected on CL-997.

**Graded leg: none read in full** (no external source bears on this; the vendor documentation was read for the
exit-2 behaviour and is matched by the twin).

**Simulation leg (planted run):** tests/test_cl1661_gate_argv_refusal.py

## Reconciliation (FIX_DRILL step 9)

Code (crash, RED) against record (the row, F214's close run, the release stamp: RED) agree on what happens; the
vault row says it should read NEEDS_ARGS; the runner's own rules (CL-543) already say how. Cause of the gap: an
unbuilt intent, the gate was written before the CL-1094 D4 idiom settled and never run bare.

## Measured on this tree (FIX_DRILL step 10)

Measured on this tree at bfd3e7f39: both gates run bare exit 1 with IndexError and `read_run` reads RED (the
plants); after the edit both exit 2 with `usage:` and read NEEDS_ARGS (the twins); the census finds 2 before and 0
after. `py -3.14 -m pytest tests/test_cl1661_gate_argv_refusal.py`: 6 collected; on HEAD 3 failed, 3 passed (the
plants pass, the twins and census fail); after 6 passed.

## Contract (FIX_DRILL step 11)

Quiet: `scripts/mc_r_cl1103_1_read_index.py` and `scripts/mc_cl1200_settle_lag.py` RED on a bare run in the
release and promotion gate results. Unmoved: every other gate's verdict; both gates' scored output for the same
inputs. By 2026-12-31.

## Plants (FIX_DRILL step 12)

RED plant: `tests/test_cl1661_gate_argv_refusal.py::test_plant_the_unguarded_argv_shape_run_bare_reads_red`
(the gate with an unguarded positional read put back as main's first statement, run bare: IndexError, RED).
GREEN twin: `tests/test_cl1661_gate_argv_refusal.py::test_twin_the_gate_run_bare_reads_needs_args` (the
shipped gate, same bare run: NEEDS_ARGS).

## Simulation (FIX_DRILL step 13)

None: no figure, threshold or policy moves.

## Break-test before adopting (FIX_DRILL step 14)

Reused holdout, hindsight labels, small N, uncounted trials, cost differences: not applicable (no figure). Settled
ruling re-opened: none; CL-543 and CL-1094 D4 are used as ruled, and the two gates' pre-registrations (7824fd53,
d9a79991) are untouched in what they score. Module duplicated: none; `tests/test_cl956_gate_argument_refusal.py`
and `tests/test_cl1094_exit_refusal.py` census the refusals the runner reads, neither the crash shape.

## Triangulation (FIX_DRILL step 15)

**Agreement:** the record (rc 1 IndexError, RED), the runner's code (an IndexError is RED, a usage exit is
NEEDS_ARGS) and the vault row (should read NEEDS_ARGS) agree; the only disagreement was the gate, which now refuses
as the runner reads, and a second gate of the same shape found by the census is fixed with it.
