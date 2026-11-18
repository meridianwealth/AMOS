# R-CL831 — a tester-cycle station left unstubbed in its driver tests

Session A5, worktree wt-A5, 2026-11-18. Cluster F11-REGIME-MODULES-UNREACHED, but the
claim was REFUSED at eb1510a2 (CL-52 is unruled). amos-assistant has asked Hussain to
split CL-831 into its own cluster. This note is the research, written while that waits.
Nothing in it is built yet.

## Route (R4)

**The claim.** Vault row CL-831 (769af4b3) says: *"The tester cycle calls the
regime-sizing shadow writer with the hard-coded live repo root,
`_rs_measure(str(REPO), on)`, not the root the cycle was given."*

The routing, step by step:

- **Step 2, the failing thing's own docstring.** `tests/test_f132_station_timing.py`'s
  fixture `cycle` promises: *"`one_cycle` over fake stations ... and no live store is read
  or written."* The CL-557 test says *"the same stations `tests/test_f132_station_timing.py`'s
  fixture stubs, so no live store is read or written."* Both promises are broken, by the
  station `regime_sizing_shadow`, which neither stubs.
- **Step 3, provenance and its scope.** `scripts/loop_tester.py` `one_cycle(on, recorded_at=None)`
  is given NO root. Every station in it is rooted at the module constant `REPO` by design:
  - `append_resolutions(str(REPO), on)` at :399;
  - `_hr_measure(str(REPO), on)` at :425;
  - `_rs_measure(str(REPO), on)` at :438.

  So the row's "not the root the cycle was given" names no root that exists. That is a
  contradiction between the row and the code, and by clause (a) it IS the finding.
- **Step 5, the store that records what happened.** The close run named in the row
  reports "this test wrote, or tried to write, a live store". That is the `conftest.py:346`
  fixture over `adaptive_apex/governance/suite_store_guard.py` (CL-378). **The guard worked.**
  The defect is upstream of it: a station reached a real writer from a test.

The step that answered was step 2 (the fixture's own promise), with step 3 correcting the
row's wording.

## Check what exists

- `tools/capability_inventory.py --check "live store write test"`: no module matches.
- The guard exists: `suite_store_guard.py`. It is not duplicated by this build.
- No shared stub set for `one_cycle` exists. The two drivers repeat ten `monkeypatch`
  lines each, by hand: `tests/test_f132_station_timing.py:44-71` and
  `tests/test_cl557_tester_bar_refresh.py:231-259`. The CL-557 copy says it mirrors f132's.
- `tests/test_f57_isus_research_proxy.py:240` reads `one_cycle`'s SOURCE and does not drive it.
- The two `tests/test_f72_fill_capture.py` drivers drive `capture_venue_telemetry.one_cycle`, a
  different function.

## Differential

- **G1 (the row's reading): the station is passed the wrong root.** Predicts that
  `one_cycle` has a cycle root in scope that the call ignores. It has none (see Route).
  Predicts that the sibling stations, also `str(REPO)`, would red the same tests. They do not,
  because they are stubbed. **Rejected by the code.**
- **G2: the new station is unstubbed in the driver tests.** Predicts that the reds appear
  exactly where the shadow has input to write, and only from `af5823d2` (CL-04) on. It also
  predicts that the tests pass where there is no input.
  - **Measured, and both predictions hold:** the eight tests pass in wt-A5 (8 passed, 0.58 s),
    because this worktree has no `data/tester/` stores.
  - `measure(<live root>, "2026-11-18", write=False)` returns `written=761` over 47 strategies.
    A real run there tries 761 appends, and the guard refuses them.
- **G3: the guard is wrong to refuse.** Rejected. The test fixtures promise no live
  write, and CL-378 exists to refuse exactly this.

**The evidence that separates G1 from G2:** the sibling stations take the same `str(REPO)`
and stay green, and the only difference between them is the stub lines.

## Gap (R3)

**What is missing:** one source of truth for which stations `one_cycle` runs, with a check
that the driver tests stub every one of them.

**What the system does today without it:**
- a station added to the cycle is reached, LIVE, by every test that drives the cycle;
- its author's own focused run stays green in any tree without the station's input stores
  (every worktree);
- the red lands later, in another session's close run in a linked tree, classed ENV or
  UNKNOWN, with no owner. That is what happened to F122 and F114.

## Classification

The build edits tests only: a shared stub helper, the two drivers, and a coverage test.
- No money, venue order, universe or compliance.
- No §51 or §46.3 amendment.
- No append-only rewrite, no external send.
- No new number in a decision path.

**Inside the delegation interval.**

## Pre-mortem

Assume this fix failed within a month. The likely reasons:

1. **Someone adds a station without the `_timed` wrapper,** so the census does not see it.
   *Mitigation:* the census also lists every name the cycle IMPORTS inside its body (the
   `from X import Y` lines in `one_cycle`), and each of those must be stubbed or declared
   inert.
2. **A driver test stops using the shared helper and stubs by hand again.**
   *Mitigation:* the census asserts that both known drivers import the helper. It also scans
   `tests/` for `lt.one_cycle(` / `loop_tester.one_cycle(` callers that do not use it.
3. **The helper stubs by NAME, and a station's import target moves module,** so the stub
   patches a dead attribute.
   *Mitigation:* the behavioural leg. Run the cycle over a PLANTED root where the shadow
   would write, and assert that no file under that root changed.

## Research (graded)

| Grade | Source | Finding | Scope |
|---|---|---|---|
| A | Luo, Hariri, Eloussi, Marinov, "An Empirical Analysis of Flaky Tests", FSE 2014, pp. 643-653, doi 10.1145/2635868.2635920 (record confirmed 2026-11-18 at bibtex.github.io/FSE-2014-LuoHEM.html); partly replicated by Eck et al., ESEC/FSE 2019 (arXiv 1907.01466) | Over 201 flaky-test fixes in 51 Apache projects, ten root causes. Async wait, concurrency and TEST ORDER DEPENDENCY rank top three. A verdict that depends on what state the environment holds is the class, and it is ours: green with no stores, red with them | Apache Java projects; the CAUSE class carries over, the rates do not. The per-category fix figures were not retrieved, so none is used |
| B | Meszaros, *xUnit Test Patterns* (2007): Test Double, Fresh Fixture, "Interacting Tests" (a practitioner's book, sold) | One creation method for a test's doubles, not a copy in each test; a test that reaches a real dependency it meant to replace is a named cause of erratic tests | patterns, not measured; from the book as known, not re-fetched |
| B | Fowler, "Mocks Aren't Stubs" (martinfowler.com, 2007; a consultant's blog, selling consulting and books) | Stubs replace collaborators BY NAME, so a moved collaborator escapes the stub silently. That is the case for the behavioural leg beside the census | argument; not re-fetched |
| B | **Arguing the other way:** Beck, *Test-Driven Development by Example* (2002; a book, sold), and the London-vs-Classic school debate | Heavy patching couples tests to the implementation: a central stub table makes every station rename a test edit. Inject the dependencies (a `root` or `stations` parameter on `one_cycle`) instead | design trade-off; not re-fetched |

Only the A row was re-checked today. The B rows SHAPE the design and decide nothing. The
decision rests on our own code and measurement (D).

## Reconciliation

- **Code:** the cycle is REPO-rooted, and its stations are imported lazily inside guarded
  `try` blocks.
- **Vault:** the row prescribes passing "the cycle's root". The row was written from the
  close run's message, not from `one_cycle`'s signature: a stale reading of the code, not an
  unbuilt intent. No ruling backs it (it is K00:design, no ruling).
- **Research:** source 4 favours injection.
  - Injecting a `root` into `one_cycle` changes production code that has run since
    2026-09. It touches 4 REPO-rooted stations plus `run_stations`' subprocess `cwd`.
  - It still leaves the test free to forget a stub for a non-root dependency (the clock,
    `receipt_events`).
  - The shared stub set plus the census closes the gap with no production change. I
    therefore reconcile on G2's build, and record injection as the alternative, for a
    later production touch.

## Own measurement (D)

Measured on this tree (wt-A5 at eb1510a2) and on the live root, read-only:

- The 8 driver tests: 8 collected, 8 passed in wt-A5. There are no `data/tester/` stores
  here, so this is a false green.
- `measure(<live root>, "2026-11-18", write=False)`: written 761, strategies 47.
- The live store `data/tester/regime_sizing_shadow.jsonl` does NOT exist. The current
  release `r20261111-b88fad4` predates `af5823d2`, so the live loop has never run the
  station. Only tests have ever reached it.

## Plant and twin (to write at build)

- **RED plant:** the HEAD fixture's stub set, driven over a tmp root that `lt.REPO` points
  at, planted with a registry, t1 and cross-asset rows so that the shadow WOULD write.
  Assert that no file under the root changed. It reds on HEAD, because the shadow appends.
  - This reproduces the close's fault in ANY tree, which the existing tests cannot.
- **GREEN twin:** the same planted root and the same drive, under the shared helper.
  Nothing changes.
- **Census:** every `_timed(timing|_TAIL, "NAME")` station and every in-body import of
  `one_cycle` is covered by the helper's table. It reds on HEAD for `regime_sizing_shadow`.

## Simulation (to run at build, before adoption)

No figure, threshold or policy moves, so drill step 13 does not strictly apply. R-24 (c)
binds every note (CL-322, O1), so the simulation leg tests the mechanism itself.

- **The gate:** `scripts/mc_cl831_station_census.py`, a MUTATION run over 200 worlds per seed.
- **What a world is:** a copy of `one_cycle`'s source with one station added. The station is
  drawn from four shapes:
  - `_timed`-wrapped;
  - bare, with no wrapper;
  - import-aliased;
  - a moved module (the old name kept but dead).
- **Scored:** the census leg alone, the behavioural leg alone, and the two together.
- **Pre-registered bar:** the pair catches 100% of the four shapes. A shape that only one leg
  catches is recorded as that leg's reason to exist.
- **Plants:** the HEAD stubs score RED; the shared helper scores GREEN on the unmutated
  cycle. Fixed seeds plus one fresh seed.

## Break-test before adopting

| Check | Result |
|---|---|
| Reused holdout, hindsight labels, small N | n/a: no estimate |
| Uncounted trials, cost differences | n/a |
| A settled ruling it re-opens | none; CL-831 is K00:design, unruled; the row's prescribed fix is wording, not a ruling |
| An existing module it duplicates | none (check above) |
| Does the plant prove the real fault? | yes: it writes through the same `append_line` that the guard refused in the close |

**Agreement:** code and measurement agree on G2. The vault row disagrees on the mechanism
because it read the close message, not the signature. The research is split (stub table vs
injection), and I resolve it on the no-production-change side, recording injection as the
alternative.

## Pre-registration of the simulation (2026-11-18, after the hard stop; committed before its first run in this context)

*Dated note, 2026-11-18 (A5).* A hard stop at about 15:46Z left this note with one appended
line turned to NUL bytes, so that line is lost. The repair restored the note to db40cd4b. A
dead context of this session also left `scripts/mc_cl831_station_census.py` and four test
files uncommitted. Nothing on record shows whether it ran the gate, and the artifact
`artifacts/mc_cl831_station_census.json` does not exist. The bar below therefore
re-registers what the section above fixed, at the gate's own resolution, and it is committed
before this context runs the gate even once.

- **Gate:** `scripts/mc_cl831_station_census.py`, as it stands in the residue, read line by
  line against `one_cycle` (9 timed stations, 8 body imports, all in the table).
- **Worlds:** 200 per seed. Shapes are drawn uniformly from timed, bare, aliased and moved.
  The moved shape retargets the `regime_sizing_shadow` import to a dead module. **Chosen a
  priori:** 200 gives each shape about 50 worlds, enough to see a 100% bar fail at least
  once if the true catch rate is 95% or lower (probability 0.95^50 = 0.077 that it does
  not, per shape).
- **Seeds:** fixed 831 and 20261118, plus one fresh seed, 4417, chosen now and run once.
- **Invariants:**
  - **I1:** the pair (census OR behavioural) catches 100% of worlds in every shape, on every seed.
  - **I2:** the unmutated cycle under the stub set raises no census and no behavioural alarm.
  - **I3:** the HEAD hand list (every station stubbed except `regime_sizing_shadow`), on the
    unmutated cycle, is RED on the behavioural leg.
- **Verdict:** GREEN only if I1, I2 and I3 all hold. No threshold, seed or shape changes
  after the first run. A failure is recorded as it lands, and it goes back to the
  Differential.
