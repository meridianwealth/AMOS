# CL-1339: the runtime reach watcher covers 3 of 15 loops, and its comparison never runs

Cluster F20-HEALTH-ESTATE, engineering row (no ruling for the build; one provisional ask named below).
Session A10, worktree wt-A10, 2026-12-11.

## Route (R4, with file and quote)

The defect claim, vault `05-build/open-items.md`, CL-1339:

> *"`arm` is called in the tester, creation and fabric loops only (12 of today's 15 registered loops record
> nothing ...), the declared `nightly` root never arms, and `static_reach_misses` / `reached_modules` have no
> caller outside the module and its tests"*

- **Step 1, our own data.** The row measured the store at 3,386 rows and 127,717,430 bytes, with three roots
  present.
- **Step 2, the failing thing's own docstring.** `adaptive_apex/health/runtime_reach.py`
  `static_reach_misses` reads: *"This is `R-9`'s own trigger, mechanised ... nothing watched for it"*. The
  function exists, but nothing calls it, so the docstring's claim is unbuilt intent.
- **Step 4, the consumer.** There is none, and that is the finding.

The claim survives routing.

## Differential

- **D1, the loops were never wired.** The watcher was built when three loops existed, and the twelve added
  since were never armed. This predicts no rows for any of them. Measured: 0 rows for any root but tester,
  creation and prospecting. Holds.
- **D2, armed but failing silently.** Fail-open swallows errors, so this predicts arm calls in the twelve
  scripts. A grep finds `arm` only in three. Ruled out.
- **D3, the comparison runs elsewhere.** This predicts a caller of `static_reach_misses`. A grep finds only
  the module and its tests. Ruled out.

## Gap

What is missing:

- a recorder in twelve loops and two scheduled processes;
- a nightly reading of what the recorders saw against the static census.

What the system does today: the static census grades "dormant versus running" alone. For the twelve unarmed
loops, which include the order path, a static miss (a call through getattr, a dict or a lazy import) is
undetectable. The store grows by about 2 MB a day and is read by nothing.

## Classification

- Health recorder and check. No money, venue order, universe, compliance, s51 or s46.3 amendment,
  append-only rewrite or external send.
- **One part touches the order path:** arming `scripts/loop_executor.py` and `scripts/loop_bars.py`. Step 6
  parks a change inside the loop that places venue orders for the sitting, so they are declared roots,
  listed `UNARMED_BY_DECISION`, and reported as such every night.
- **Provisional ask to Hussain** (via amos-assistant): arm them too. My recommendation is yes. The recorder
  is fail-open, measured at +2.2% per call path in the module docstring, and the order path is where a
  static miss would cost most.
- One new number: `FLUSH_EVERY_S` = 3600, chosen a priori (see Pre-mortem). It is not in a decision path.

## Pre-mortem

Assume this failed in a month.

1. **Store flood.** The 1-second shared watch and 5-second loops write a row a cycle and flood the store.
   Answered: `arm_process` arms once per process and writes only pairs the ROOT has never recorded,
   checked against a small per-root summary. Steady state writes nothing.
2. **A test claims a loop's root.** Answered: arming is only in each script's `__main__` block, and refused
   under `PYTEST_CURRENT_TEST`, which covers a test that launches a script as a subprocess. The plants pin
   both.
3. **The recorder credits its own writer to the loop.** Found by the plant: a second flush of nothing found
   20 "new" pairs, all the first flush's own `durable_replace` and summary-reader calls. Events are now off
   for the whole flush, and for the cycle-armed loops' summary merge.
4. **A killed process loses up to an hour of new pairs.** Stated: a lost run reads as absent, never as
   unreached (the module's existing rule). The hour is chosen a priori. A shorter tick costs nothing in
   store growth but wakes a thread more often; an hour bounds the loss to one hour of first-seen pairs.

## Own measurement (derived from data, live tree)

- **The row's own measurement** (A13, 2026-12-10), with the comparison run once by hand:
  - static-unreached modules the three armed loops executed: 0 of 123;
  - static-uncalled functions executed: 6 of 318 (5 class bodies, 1 since-uncalled).
- **Mine, 2026-12-11:**
  - `daemon_manager.LOOPS` holds 15 keys;
  - `store_write_census.scheduled_scripts` returns three scheduled scripts;
  - after the build, every LOOPS key and every scheduled script maps to a declared root (pinned).

## Sources (graded)

| Grade | Source | Quote | Bears on |
|---|---|---|---|
| A | Salis et al. (2021), PyCG, ICSE 2021 | (paraphrase, carried from reach.py, not re-fetched) static Python call graphs reach about 70% recall | why a runtime cross-check is worth having at all |
| B | Python 3.12+ `sys.monitoring` documentation (PEP 669; the CPython project, nothing sold) | (paraphrase, not re-fetched) returning DISABLE from a callback disables that event for that code location until `restart_events` | the first-seen design and its re-arm cost, already measured in the module docstring |
| A | Ball (1999), "The Concept of Dynamic Analysis", ESEC/FSE (argues the other way) | (paraphrase) dynamic analysis is precise but only as complete as the executions observed | a runtime record can prove a static MISS but can never prove code dead; the receipt claims only misses, never absence |

## Simulation

None owed: no threshold or policy in a decision path moves.

**Simulation leg (planted run):** tests/test_cl1339_runtime_reach_roots.py

## Reconciliation

- **Code:** a recorder in three loops, and a comparison with no caller.
- **Vault:** R-9 overturned 2026-10-06 ("WIRED, fail-open, into all three standing loops"), when three loops
  existed.
- **Research:** static and dynamic reach bound each other from opposite sides.

The vault's intent was "every standing loop". The code froze at the count of that day: an unbuilt intent.

**Agreement:** all three legs agree that the runtime record should cover every standing root, and that the
comparison is what makes it worth keeping. They disagree on the order path. The intent and the research
both want it covered, while the drill parks a change inside the order path for the sitting. It is left
unarmed by decision and named every night, and the question goes to Hussain.

## Plants (run on HEAD and seen to fail)

`tests/test_cl1339_runtime_reach_roots.py`, 7 tests:

- **On a HEAD export** (`git archive`, no checkout): 7 failed. The twins need functions HEAD lacks, so on
  HEAD they fail and do not discriminate; the plants do.
- **On the build:** 7 passed.
- **`tests/test_runtime_reach.py`:** 20 collected and 20 passed before the edit, 20 and 20 after. The one
  edited test, `test_the_declared_roots_are_the_three_standing_loops_plus_the_nightly`, was edited by
  function identity to pin the extended tuple, with a dated note in its docstring.
