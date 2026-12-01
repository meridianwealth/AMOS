# R-CL1004: a fresh seed equal to a fixed seed collapses silently, and a malformed seeds field crashes the census (F236-R24-SIM-LEG-FROM-WORDS)

- **Session:** A6, worktree wt-A6, 2026-12-01.
- **Rows:**
  - CL-1004 (K00:design), logged by A10 from F14 / CL-856;
  - CL-1012 (K00:design), logged by A6 at R-CL958-2 step 4c.
- **Base:** 9c743bb5.

## Route (R4)

**CL-1004.**
- **The claim:** `scripts/mc_cl856_aux_availability.py`'s run of 2026-11-30 was handed the run day
  20261130 as its fresh seed. That value is also one of its fixed seeds ([856, 20261130]). The
  bootstrap holds two keys, not three, and nothing refused or warned.
- **The row's quote:** run_ceadecff.json `bootstrap_same_K` reads `{"856": 0.658, "20261130":
  0.637}`.
- **Step 2, the owner's docstring:** `tools/r24_conformance.py` says *"both on fixed seeds (the
  ratchet) and one fresh seed"*, and reads only the declaration.
- **Step 4, who consumes it:** `release_gates.run_gates` runs every selected gate with `--run-on`
  the run day and records the verdict, and nothing reads whether the fresh leg ran.
- **The step that answered:** 4. The rule asks for a fresh leg, and no consumer checks for it.

**CL-1012.**
- **The claim:** `conforms` reads `seeds` as a dict. Quote: *"seeds = decl.get("seeds") or {} / if
  not seeds.get("fixed")"*. A string crashes it with AttributeError, measured at R-CL958-2 step 4c.
- `survey` calls `sorted(... .get("fixed", []))`, so a prose `fixed` such as mc_cl834's *"none: a
  deterministic replay of git history up to PIN"* becomes a list of its characters.
- **The step that answered:** 2. The function's own input contract stops at R24 being a dict:
  `read_r24` names a non-dict R24 as malformed, *"never handed to `conforms` to crash the census"*.

## Differential

- **G1, CL-1004 (taken): the run-time consumer cannot see a collision.**
  - The collision depends on the DAY, and a declaration alone cannot show it.
  - Evidence: 126 of 404 declarations carry a date- or ordinal-shaped fixed seed beside a run-day
    fresh seed. Each collides on exactly one day, and that day is the gate's writing day.
- **G2, rejected as the whole fix: refuse such declarations in `conforms`.**
  - It would turn 126 conforming gates non-conforming at once, and the ratchet test refuses that
    (`tests/test_r24_two_way.py`).
  - It also cannot catch a collision of a `--seed` value handed at the CLI.
- **G3, CL-1012 (taken): a field-level shape check is missing below the R24-level one.**
  - Evidence: `read_r24` already handles the level above, and the same class one level down is
    unhandled.

## Gap

**What is missing:**
- a reader of a declaration's seeds that names a malformed field instead of crashing;
- a day-aware check that says when a run's fresh seed equals a fixed one;
- that check, applied where the release runs the gate.

**What the system does today without them:**
- the commit route's note admission dies with a traceback (CL-1012);
- a gate's first-day run, often its own close, reports a fresh leg it never ran (CL-1004).

## Classification

Inside the delegation interval.
- **Verdicts:** no gate verdict changes. The release annotates its result (`fresh_collapsed`).
- **Census:** `conforms` names a field it used to crash on.
- **Ruled numbers:** none are touched.
- **Ruling left with Hussain, not taken:** whether a collapsed fresh leg should FAIL a gate. That
  amends R-24's reading (§51 / §46.3 route).

## Pre-mortem

1. **A gate derives its fresh seed one way and describes it another.** The words-based kind then
   misreads it. Mitigation: `collision_days` is in the census for every gate, so a reader can check.
   This is stated as a LIMIT.
2. **The annotation is ignored**, because nothing turns it red. That is the ruling left open, and it
   is carried as a LEFTOVER.
3. **A record-read result (`before`) carries no annotation.** That is a LIMIT: a record read replays
   the earlier run's result.

## Research (graded, light: the mechanism is a reader, not a figure)

| Grade | Source | What it carries here |
|---|---|---|
| A | Hussain's R-24 ruling, ledger addendum 549 (primary, ruled) | *"both on fixed seeds (the ratchet) and one fresh seed"*: a fresh leg is required, so a collapsed one is an absence |
| C | pytest documentation, "How to use skip and xfail" (sells nothing; authoritative only for its own mechanism, no measurement) | a run that did not run what it claims is reported as its own outcome (skip, xfail), not as a pass: *"An xfail means that you expect a test to fail for some reason."* The annotation follows that pattern |

**Reconciliation:**
- **Code:** the conformance tool reads declarations only.
- **Ruled:** R-24 requires the fresh leg to RUN.
- **Research:** a test framework reports a leg that did not run as its own outcome.
- **Why they disagree:** an unbuilt intent. R-24 ruled the run, and the tool was built for the
  declaration.

## Measured on this tree (derived from data)

**The census** (`scripts/mc_*.py` at 9c743bb5 plus this build):
- 404 R24 declarations;
- 126 with a collision day, every one before 2026-12-01;
- 1 malformed `seeds` (`mc_rcl958_2_unbudgeted_slowdown.py`, a string; superseded by `_r2`);
- mc_cl856: collision day 2026-11-30, named as *"the fresh seed (yyyymmdd of the run day 2026-11-30)
  is 20261130, which is also a fixed seed [856, 20261130]: the fresh leg did not run (R-24, addendum
  549)"*.

**The plants**, `tests/test_cl1004_fresh_seed_collision.py`:
- 8 tests, 4 RED plants and 4 GREEN twins.
- On HEAD 9c743bb5: 4 failed (the plants) and 4 passed (the twins).
- After the build: 8 passed.

**Simulation leg (planted run):** tests/test_cl1004_fresh_seed_collision.py

(No figure, threshold or policy moves: the mechanism names, it does not decide. CL-888's planted
form.)

**Agreement:** all three legs agree that R-24's fresh leg must run and that today nothing reads
whether it did. They disagree only on what a collapsed leg should DO: fail, or be recorded. This
build records it, and failing it stays a ruling.

**LEFTOVERS:**
- Whether a run with `fresh_collapsed` should fail: `RULING — R-24's reading, Hussain's`.
- Authors set the writing day as a fixed seed beside a run-day fresh seed in 126 gates, so a
  commit-time warning would stop it at the source: `LIMIT — not built here; a future row if the
  record shows recurrences`.
