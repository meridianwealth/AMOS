# R-CL991: the landing-turn tests ordered events by the clock (F232-COMMIT-STARVATION, CL-991)

Session A4, worktree wt-A4, 2026-12-01. Dispatched from batch B-2026-12-01 (Hussain: "12 ready clusters are
approved"). The row was logged by A4 on 2026-11-29 (vault c9bb98b5's predecessor row, open-items CL-991).

## Route (R4)

The claim: `tests/test_cl874_landing_turn.py` reds closes that it has nothing to do with, and the turn is not at
fault. File and quote: `test_a_waiter_lands_after_the_holder_lets_go`, `assert waited > 0.2` against
`_hold_in_child(repo, 1.0)`, failing as `assert 0.0009651000145822763 > 0.2` (close output
`data/governance/close_runs/F141-20261118T173644Z-260-run1.txt`, line 10).

1. **Our own cached data.** The close outputs carry the reds: F175 -236, F122 -264, F128 -256 and F141 -260. The
   twin is red as well as the waiter: `test_twin_two_landers_inside_the_turn_both_land`, `AssertionError: assert
   ['land b.md'] == ['land a.md', 'land b.md']` (F141 -260 and F128 -256). So the row as logged named one test of
   at least two.
2. **The failing thing's own docstring.** `landing_turn.turn`: "Yields the seconds waited." Its clock starts at
   `t0 = clock()`, after `turn_dir(repo)` (a `git rev-parse`) and `mkdir`. **This step answered:** the yield is
   the wait for the LOCK, and the test read it as the time the holder kept the waiter out. Under load the setup
   consumes the 1.0 s hold.
3. Provenance and its scope: the 0.2 s floor, the 1.0 s hold, the 0.3 s sleep and the 30 s join carry no stated
   basis in the test file. They are margins, and no measurement bounds them (R4 (c)).
4. Consumers of `waited`: `tools/safe_commit.py:233` does not bind it (`with LT.turn(...):`). The one other reader
   is the `TAKEN after` line. Only the tests read the figure.

Steps 5 to 7 were not needed.

## Differential

* **G1, the tests order concurrent events by elapsed time.** The waiter's floor, the plant's sleep and the twin's
  join are all smaller than one step that the machine can slow down.
* **G2, `turn` does not exclude under load.** Two landers inside the turn at once would show as a MOVED refusal
  inside the twin, or as the waiter entering while the holder held it.
* **G3, `waited` is mis-measured by `turn`.** That is, the clock should start before `turn_dir`.

**What separates them.** I ran the file 8 times concurrently at 5a72378c, measured on this tree. The result was
23 reds over three tests: the waiter 9, the twin 9 and the plant 5. Every twin red had one lander **missing** from
`out`, never REFUSED. There were no thread-exception warnings, so the missing lander was still running at
`join(30)`. Every plant red had **a.md** refused, meaning the first lander's landing outran the 0.3 s sleep. That is
G1 in each test, and there is no instance of G2. The 2026-11-29 probe (6 runs, 5.0 s hold) had the parent enter
5.02 to 5.06 s after HELD every time, so exclusion held, while `waited` read up to 1.08 s short. That separates G3
from G1. The shortfall is real, but `waited` is only wrong if it promises the call's whole duration. Step 2 says it
promises the lock's wait, and no consumer acts on it. **G1 is the gap. G3 is a documentation gap, closed by a
docstring note, and not a code change** (see Break-test).

## Gap (R3)

Missing: an ORDER in three tests whose job is to prove an order. They prove exclusion, the refusal of the stale
lander, and both landers landing, by durations that load can invert. In its absence today, a close whose T
selection carries `test_cl874_landing_turn.py` comes back NOT_CLOSED on a red that is not its fold's, and the
localiser books it UNKNOWN ("not located: over the 4-red budget", F141 -260).

## Classification

Engineering. The build touches no money, venue order, universe, compliance, §51 or §46.3 amendment, append-only
rewrite or external send. It puts no new number in a decision path: `JOIN_S` is a TEST bound, set equal to the
existing `LT.TURN_WAIT_S`, and it orders nothing. No ruling is needed.

## Pre-mortem

Assume these tests are red again in a month. Possible reasons:

1. **A new elapsed-time assertion is added to the file.** Guard: the plants inject the slow step at each place the
   machine was slow, so a regression to a duration-ordered form reds them deterministically. Each plant has been
   seen red on the cl874 build.
2. **A bound is hit.** `JOIN_S` is 900 s, and a run that slow is a hung run, which should fail loudly. It now says
   which lander or waiter was still running, rather than a misleading list comparison.
3. **The holder child's stdin pipe breaks** (it dies before "go"). Then the waiter enters early, the test fails
   naming that, and `p.kill()` in `finally` cleans up.
4. **Other tests in the file are also load-sensitive.** `test_a_dead_holder_releases_the_turn` (`waited < 5.0`)
   and `test_a_wait_past_the_bound...` (a 1.0 s bound with a 0.2 s line) start their clocks after setup, so setup
   cannot spend them. They did not red in the load runs.

## Research, graded

| Grade | Source | Finding used | Scope |
|---|---|---|---|
| A | Luo, Hariri, Eloussi & Marinov 2014, "An Empirical Analysis of Flaky Tests", FSE ([pdf](https://mir.cs.illinois.edu/marinov/publications/LuoETAL14FlakyTestsAnalysis.pdf)) | Async Wait is the largest root cause, 74 of 161 (45%), and Concurrency is 32 (20%). "the fixes where sleep calls are used to fix Async Wait flaky tests are only decreasing the chance of a flaky failure"; "Using a waitFor is the most efficient and effective way to fix Async Wait flaky tests." | Java, Apache projects, fixes judged by reading. Not measured under load, and no elapsed-time assertions or cross-process locks. |
| A | Lam, Muşlu, Sajnani & Thummalapenta 2020, "A Study on the Lifecycle of Flaky Tests", ICSE ([page](https://www.microsoft.com/en-us/research/?p=671544)) | Replicates Luo's leading cause at Microsoft: "asynchronous calls are the leading cause of flaky tests". It warns that claimed fixes did not always fix. | Abstract only (the full text would not fetch). Six proprietary projects. |
| A | Gruber, Lukasczyk, Kroiß & Fraser 2021, "An Empirical Study of Flaky Tests in Python", ICST ([arXiv](https://arxiv.org/pdf/2101.09077)) | In Python, 59% of flaky tests depend on test order. In a sample of 100 order-independent flaky tests, Async Wait was 3 and Concurrency 3: "only little evidence of these categories". | Mostly single-process suites. Finds causes, does not study fixes. A counterweight on base rate, not on remedy. |
| B | Micco 2016, "Flaky Tests at Google and How We Mitigate Them", Google Testing Blog ([post](https://testing.googleblog.com/2016/05/flaky-tests-at-google-and-how-we.html)), **arguing the other way** | Mitigate rather than fix: automatic re-runs, a failure counted only after "3 times in a row", and quarantine. "the insertion rate is about the same as the fix rate." | Fleet-wide, causes not broken down. Self-published by Google about its own internal tooling, with no product sold. |
| E | Pei, Sohn, Habchi & Papadakis, "Time-based Repair for Asynchronous Wait Flaky Tests in Web Testing" ([arXiv 2305.08592](https://ar5iv.labs.arxiv.org/html/2305.08592)), **arguing the other way** | "The most common way to resolve Async Wait flakiness is by increasing or adding the wait time", as a hotfix when the thing to wait for is hard to name. | Web UI tests. Venue not confirmed. Tunes wait lengths without showing they hold under load. |

The source grades are from the research leg run in this session. Its finding that **no source measures whether
event ordering removes timing reds under machine load** is graded E, and it is pre-registered below as our own
measurement.

## Reconciliation

* **The code** (what runs): `turn` excludes, as the probe and all 23 reds show, and `waited` is the lock's wait.
* **The vault** (what was ruled): CL-874's row asks for a turn that ends starvation, and CL-991's row names the
  choice it leaves to this cluster: "a hold long enough to dwarf setup, or assert on order". No ruling binds either.
* **The research** (what is known): A says to replace the sleep with a wait on the event. The counter-sources
  (B Google, E Pei) say longer waits or re-runs are the common hotfix.

They disagree on one point: the counter-sources would lengthen the hold. The reason is that their scope is a test
that waits for an asynchronous result it cannot name. Ours CAN name every event: HELD, the waiter's WAIT line, the
release mark, and a's landing. So the A remedy applies, and the B/E remedy only lowers the probability of a red, as
Luo's quote says. A longer hold would also make every run of the waiter test slower by the hold.

## Own measurement

Measured on this tree, 2026-12-01: `tests/test_cl874_landing_turn.py` run 8 times concurrently (xargs -P 8).
At 5a72378c (before) it gave **23 reds**: waiter 9, twin 9, plant 5. Logs are in the session scratchpad
`lt_run1..8.log`.
**Pre-registered expectation for the after-run** (written while that run was in progress, before its result was
read): 0 reds over the same 8 concurrent runs, with exclusion unchanged.
**After** (same 8 concurrent runs, this build): **0 reds**, 8 × "12 passed" (476-492 s each), logs scratchpad
`lt_after1..8.log`. The expectation held.

## Simulation

**Simulation leg (planted run):** tests/test_cl991_landing_turn_timing.py

No figure, threshold or policy moves in a decision path, so no `mc_` gate is owed (drill step 13 applies "where a
figure, threshold or policy moves"). The 8-concurrent-run replay above is this row's stand-in for one: the same
load, before and after. **Scenarios the research covered that the replay does not:** order-dependent flakiness
(Gruber's 59%). The cl991 plants import cl874's tests and its fixture, but each scenario builds its own scratch
repository, and the file passed in both orders in this session (cl991 first, and cl874 alone).

## Break-test

* Reused holdout, hindsight labels, small N per cell, uncounted trials: there is no fitted figure. The before/after
  replay is n = 8 runs per side, which is small. That is why the plants inject the slow step deterministically
  rather than relying on the machine's load.
* Cost differences: the waiter test no longer sleeps 1 s for a hold, and the plant no longer sleeps 0.3 s.
* A settled ruling it re-opens: none. CL-874's turn, its bounds and its non-FIFO statement are unchanged.
* An existing module it duplicates: `capability_inventory --check flaky` names `suite_compare`, `gate_closure` and
  `suite_store_guard`. Those CLASSIFY flaky reds and offer no ordering helper, so nothing is duplicated.
* **Option G3 broken (start `t0` before `turn_dir`):** under the same load, `test_a_wait_past_the_bound...`
  (`timeout=1.0`) would spend its bound on the ~1 s setup. It would refuse after one try without a WAIT line, and
  its `any("holder-proc" in ln ...)` would red, and so would a real short-bound caller. That swaps one timing
  dependence for another, so it is dropped. The docstring now states what `waited` measures.
* **Option "lengthen the hold" broken:** it only lowers the chance of a red (Luo), and the 2026-11-29 probe
  measured setup up to 1.08 s, so no hold is safe by construction. Dropped.

## Build

* `tests/test_cl874_landing_turn.py`:
  * `JOIN_S = LT.TURN_WAIT_S` (a bound, never an ordering).
  * `_two_landers`: b lands after **a's event**, not after a 0.3 s sleep. A raising lander records `RAISED`, and a
    lander still running at the bound is **named**.
  * `test_a_waiter_lands_after_the_holder_lets_go`: the holder child (`_HOLD_UNTIL_TOLD`) keeps the turn until
    told. The waiter must say it waits and name the holder, must not enter while held, and on entry must find the
    release mark the holder wrote inside its turn.
  * Collected 12 before and 12 after. Functions were edited by identity (S2).
* `tests/test_cl991_landing_turn_timing.py` (new, 6): three plants that inject the slow step (setup 1.5 s against
  the hold, a 0.8 s first landing, a lander blocked past `JOIN_S`), each with a twin that injects nothing. **On
  the cl874 build all three plants are RED** (`assert 0.00088 > 0.2`; `{'a.md': 'REFUSED ... MOVED'}`; `Regex
  pattern did not match ... 'still running'`). On this build there are 18 of 18 passed (cl991 6, cl874 12).
* `adaptive_apex/governance/landing_turn.py`: a dated docstring paragraph only, saying what `waited` and the bound
  count. No code change.

**What it does that the check does not require.** It proves exclusion directly: the waiter is seen waiting on the
named holder and is seen not to enter while that holder holds the turn. The old test inferred exclusion from a
duration. A lander that raises or hangs now says so, instead of reading as one that never landed, and that covers
any future cause, not just load.

**Agreement:** all three legs agree that the defect is in the tests' ordering and not in the turn. The code leg
showed exclusion held in every red. The research leg (A: Luo; Lam) names waiting on the event as the fix that
removes a red, not one that only makes it rarer. Our measurement went from 23 reds to 0 under the same load, and the
plants red deterministically on the old form. They DISAGREE in one place: the counter-sources (B Google, E Pei)
would lengthen waits or re-run. That was rejected here because every event in these tests can be named, which is
outside the scope those sources cover. The stated limits: n = 8 runs per side is small, which the deterministic
plants cover; `waited` still excludes setup, which is documented and deliberate (Break-test, G3).
