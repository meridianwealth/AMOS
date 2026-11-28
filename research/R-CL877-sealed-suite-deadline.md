# R-CL877 — the sealed suite ran lanes with no per-test deadline (F118, session A7, 2026-11-19)

Logged by A7 through the door while building CL-860 (`research/R-CL860-release-suite-deadline.md`,
which carries the graded sources, the faulthandler and fd-capture measurements, and the mechanism).
This note covers only what differs.

## Route (R4)

The claim: the sealed lanes carry no per-test deadline. In `adaptive_apex/governance/sealed_suite.py`, the quote is
`timeout: Optional[float] = 3600` in `run`, and `except subprocess.TimeoutExpired as e: rc, tail = None,
f"timed out after {timeout} s: ..."` in `_pytest`. There is no `amos_test_deadline` anywhere in the module.
Step 4, who consumes it: `tools/promote.py` passes `SEALED_TIMEOUT_S = 7200`, and its own comment at
lines 86-90 records a lane already stopped by that bound ("the lane read INCOMPLETE and refused the
promotion with no verdict"). Clause (b) does not apply: the steps found the gap, so it was not silence.

## Differential

1. No per-test bound. Evidence: the code.
2. The whole-lane bound is enough. Ruled out: it ends a lane at 7,200 s, names no test, and voids
   the lane (INCOMPLETE), so a hang costs the whole night's verdict.

## Gap (R3)

What is missing: a per-test bound inside each sealed lane, and a record of which test was cut.
What the system does today: a looping test holds the lane to 7,200 s, then the promotion is refused
unnamed. What the mechanism does that the check does not require:
- the cut test reads as a failure by name, and the rest of the lane runs on in a replacement worker,
  so the promotion still reaches a verdict;
- the stack is kept in `run["deadline_dump"]`;
- the operator's one-run override (`AMOS_TEST_DEADLINE_S`) now passes the lane's allow-listed environment.

## Classification

Promotion tooling. There is no new number: DEADLINE_S is F140's 3,600 s, half the lane bound. It
stays inside the delegation interval.

## Pre-mortem

- A legitimate test is slower than 3,600 s under 16-worker promotion load. The slowest test measured
  is 795.6 s (F140's basis); the hermetic lane ran alone in 1,627 s at 625d5818 (`tools/promote.py`'s
  own SEALED_TIMEOUT_S comment). The 3,606 s stop recorded there was the WHOLE lane under load, not
  one test, so the per-test limit of 3,600 s is far above any single test seen.
- The plugin folder shadows a module in the export. It is APPENDED after the guard folder and adds one
  module name.

## Research (graded)

The sources are R-CL860's, read again for the one question that differs here (does the plugin work through
a subprocess with an allow-listed environment and a PYTHONPATH it is appended to):

| Grade | Source | Finding |
|---|---|---|
| A | Python docs, `faulthandler.dump_traceback_later` | the dump and `_exit` act inside the pytest process, whatever launched it |
| A | Python docs, "The initialization of the sys.path module search path" | PYTHONPATH entries are searched in order, so an appended folder cannot shadow the guard folder before it |
| A | pytest docs, "Writing plugins" (`-p name` early loading) | `-p` imports the named module during argument parsing, before fd capture starts, which is where the plugin's dup of fd 2 is taken |
| B | pytest-timeout README (its author; it sells adoption) | AGAINST: a whole-run or per-test signal method; not installed, and F140 chose the standard library |

## Reconciliation and measurement

- Code: the deadline was loaded by the close and, since 784e31aa, by the release gate, but not by the promotion.
- Vault: the row CL-877.
- Research: as in R-CL860.

Measured on this tree, through the lane's own `BASE_ARGV` and `environment()`: on HEAD, the looping
test ran into a 150 s outer bound uncut, and the healthy tree did not load the plugin (3 of 3 RED). After
the fix, it was cut at the 5 s deadline and named in the dump. The focused set ran 134 collected, 134 passed.
A sealed live lane on the landed commit is the remaining proof, recorded in the addendum.

## Simulation and break-test

No figure moves, so no MC is owed. The fix duplicates nothing (it reuses `test_deadline` and
`suite_compare.deadline_dump`) and re-opens no ruling.

**Agreement:** code, vault and research agree. There is no disagreement beyond the one R-CL860 records.
