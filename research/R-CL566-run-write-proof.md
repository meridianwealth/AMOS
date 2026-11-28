# R-CL566 — how a test proves ITS run wrote nowhere live, and the refusal that hung `tempfile` (CL-660)

F106 `SEALED-SUITE`, session A9, 2026-11-11. Rows: CL-566 (the cluster's open
row), CL-660 (found by this build and fixed in it), CL-661 (found by this
build, logged to F22 and left open there).

## Route (R4, in order; stopped at the step that answered)

The defect claim, with its file and quote. `tests/test_f70_data_acts.py`
`test_the_presample_rejudge_runs_the_loops_judge_counted_and_writes_where_it_writes`:

    live = [root / "data" / "loop_state" / f for f in ("bg_passes.jsonl", "bg_failures.jsonl")]
    live += [root / "data" / "trials" / "kc4_pool.jsonl"]
    before = {str(p): (p.stat().st_mtime_ns if p.exists() else None) for p in live}
    ...
    assert after == before

1. **Our own cached data.** The creation loop is RUNNING (`scripts/daemon_manager.py`
   status, 2026-11-11 16:13 UTC, pid 46848). The live pool was last written at 16:03
   and `bg_failures.jsonl` at 16:00. These are stores a standing loop appends to.
2. **The test's own docstring** says *"every store in tmp"*. That is a hermetic
   claim, and the assertion is meant to be its proof.
3. **Provenance and its scope.** The test was written by F70 (addendum 695,
   2026-10-13). That was before the live-store guard (CL-378, 2026-10-23) and
   before one session one tree (ARCH-06 §28.F, 2026-10-28). Its scope assumed one
   tree with live stores, and no concurrent writer while it runs. Neither holds now.
4. **Who consumes the value.** The suite, the nightly promotion's full run and
   every close's serial run read this test's verdict.
6. **The ledger.** CL-88 (`adaptive_apex/research/pool_witness.py`) recorded
   *this exact shape* in a production script. The weekly cost run proved the
   pool untouched by sha256(whole file) before == after, and *"a real leak into
   the pool would read exactly like a normal night"*. **Answered at step 6:**
   CL-566 is CL-88's two-owners-of-one-file mechanism reappearing in a test.

## Differential

Three candidate gaps, and the evidence that separates them:

| Candidate | Predicts | Evidence | Verdict |
|---|---|---|---|
| (a) the assertion is confounded by a concurrent writer (CL-566's own reading) | red only while the loop judges; green when it is idle | MEASURED: three runs in an idle window all passed; the gate's shared-tree foreign worlds read 16 of 16 false reds | **true** |
| (b) the driver really leaks into a live store now and then | a fence on the run would refuse a write under `data/` | MEASURED: fenced, the run refused no write under any live store. Its one out-of-root write was its own temp scratch (`f70_presample_*`) | false for live stores; true for scratch (CL-661) |
| (c) the proof is vacuous outside the shared tree | in a worktree, a sealed lane or a release the three paths do not exist | MEASURED: none of the three exists under `wt-A9/data/`, so the reading is None == None | **true**, and missed by CL-566's own wording |

Premature closure would have stopped at (a), and the build would then have
"fixed" only the false red. (c) is the worse face. A worktree is now the
ruled place for every session to build (§28.F), and there a real leak reads green.

## Gap (R3)

**Missing:** an attribution of the run's OWN writes. Today the test infers
"we wrote nothing" from the state of files other processes write. The state
moves without us (a false red), and outside the shared tree it cannot see us
at all (vacuous).

**What the mechanism does that the check does not require.** It covers every
path, not three, so a write to any live store, any other folder or the
system temp folder is refused and recorded. It names each refused path and
event. It records a refusal the code under test swallowed. It names every child
process it cannot see into. It reads the same in the shared tree, a worktree, a
sealed lane and a release, because it needs no path to the live tree at all.

## Classification

No HALT class: no money, venue order, universe, compliance, §51 or §46.3
amendment, append-only rewrite, external send, or new number in a decision
path. The changes are test code, a gate script, and two TEST-HARNESS audit
hooks (`suite_store_guard`, `write_fence`) that no decision path imports.

## Pre-mortem — "assume this failed in a month: why?"

1. **A refusal inside a retry loop hangs instead of failing.** *It happened
   during this build.* The fenced run hung, and the cause is CL-660 (§5). Every
   other estate loop that handles `PermissionError` is bounded. `locked_append`'s
   lock loops retry `msvcrt.locking` against a deadline, and the hooks never
   refuse a lock call. `durable_replace` reads a refusal with no WinError as a
   sharing refusal and retries a bounded number of times before deferring. So a
   refusal can delay there but cannot hang.
2. **The driver gains a legitimate write outside tmp** (a log under `data/`):
   the test reads red and names the path. That is the intended lead, not a defect.
3. **A write made in C with no audit event** (PEP 578's stated limit). The f70
   run is pure Python, and its one child (`git rev-parse` for the code hash) is
   on the fence's read-only list. The retired mtime proof could, in principle,
   see such a write to its three files. It could not attribute one, and it was
   blind in every tree but one. This limit is carried, not closed.
4. **The fence is process-global.** A second fenced test in the same worker
   would reset the record. Pytest runs a worker's tests serially, and each test
   arms and disarms inside `try`/`finally`.

## Sources, graded

| Grade | Source | What it says, for this |
|---|---|---|
| A | Luo, Hariri, Eloussi, Marinov, *An Empirical Analysis of Flaky Tests*, FSE 2014 (replicated by Eck et al. FSE 2019, Gruber et al. ICST 2021, surveyed by Parry et al. TOSEM 2021) | the top causes of flakiness are async wait, concurrency and test order dependency; a test that reads state another actor changes is flaky by construction |
| A | Gruber, Lukasczyk, Kroiß, Fraser, *An Empirical Study of Flaky Tests in Python*, ICST 2021 | in Python, order dependency (shared state) is the largest category; a "polluter" changes state another reads |
| A | Gyori, Shi, Hariri, Marinov, *Reliable testing: detecting state-polluting tests*, ISSTA 2015 (PolDet) | **argues the other way, and is reconciled below:** PolDet detects polluters by comparing heap and file-system STATE before and after a test — the snapshot method the retired proof used; 194 of 324 flagged were relevant |
| A | Bell, Kaiser, *Unit test virtualization with VMVM*, ICSE 2014 | the strong form of isolation is per-test state isolation; an observer in process sees only what passes through it (carried as limit 3) |
| A | PEP 578, *Python Runtime Audit Hooks* (normative), and CPython 3.14 `Lib/tempfile.py` (the code itself) | audit hooks are "not a sandbox"; `tempfile` raises `tempfile.mkdtemp` / `tempfile.mkstemp` events BEFORE each attempt, and on Windows retries a `PermissionError` as a name collision up to `TMP_MAX` |
| B | Google, *Software Engineering at Google* (O'Reilly 2020) and the Testing Blog's "Test Sizes" (2010) and "Hermetic Servers" (2012) — practitioner, self-published; Google promotes its own build tooling (Bazel) and hermetic-test discipline | a test should own every resource it touches, rather than check afterwards that it left shared ones alone |
| C | none leaned on | — |

## Reconciliation — code, vault, research

- **Code (what runs):** the test reads three live mtimes. `write_fence` (CL-85)
  and `pool_witness` (CL-88) already exist and already solved this shape for
  harnesses. `suite_store_guard` (CL-378) already refuses test writes under
  `data/` and `artifacts/` in the suite's own tree and, from a linked worktree,
  in the main tree's too (F119).
- **Vault (what was ruled):** CL-88's ruling and the F106 mechanism (*"a test
  run is not isolated"*) say a store two owners write is never proof of one
  owner's behaviour. §28.F puts every session in a worktree.
- **Research (what is known):** state comparison (PolDet) is the published
  polluter detector, and it is sound **only when the test is the sole writer of
  the state it snapshots**. PolDet runs each test in its own JVM with nothing
  else writing. Our estate breaks that precondition on purpose, because the
  loops run during the suite.

**Why they disagreed:** an assumption the estate has since overturned (sole
writer, one tree), not a wrong paper. The reconciled picture: attribute by
WRITER (this process's own audited writes) where other writers exist, and keep
the test's resources its own (the B source), which the f70 test already did. The fence
now PROVES that hermeticity instead of inferring it.

**Two claims, two owners, no duplicate.** The row's own recommendation was to
rest the no-live-write claim on `suite_store_guard`, the ruled owner (CL-378,
addendum 879). That holds in every tree: in a linked worktree `conftest.py`
adds the main tree's stores to the guard's roots (F119, `live_root.main_tree_of`),
so only the retired mtime check was vacuous there, never the guard. The test
now asserts the guard is armed and refused nothing in its run. The fence
carries a different claim, the docstring's *"every store in tmp"*: nothing
written outside the run's own root. That covers the system temp folder and
any other folder, which the guard (`data/` and `artifacts/` only) does not
cover. That reach is what found CL-661. For the vault register (the
fault-intake sibling), which the guard does not cover at all, the fence is
the only proof.

## Own measurement (MEASURED on this tree, 2026-11-11)

- Creation loop RUNNING (pid 46848, release r20261111-b88fad4). Live pool
  122,631,565 bytes, last written 16:03:11; `bg_failures.jsonl` 16:00:18.
- `wt-A9/data/trials/kc4_pool.jsonl` and `wt-A9/data/loop_state/bg_failures.jsonl`
  do not exist. The retired proof read None == None there.
- The fenced run's first 40 s recorded **177,857** refused `os.mkdir` calls on
  `f70_presample_*` names in the system temp folder, and the run did not finish.
  That is CL-660 below. `os.TMP_MAX == tempfile.TMP_MAX == 2147483647`.
- **542** `f70_presample_*` folders sit in the user's temp folder. That is CL-661:
  the driver never removes its scratch.
- The vault register (`05-build/open-items.md`, the file the fault-intake audit
  test byte-compared) took 38 commits on 2026-11-11 alone, and more working-copy
  writes, from the door, the ruling writer and the register tools.

## Simulation — `scripts/mc_cl566_run_write_proof.py`

Pre-registered invariants (in the gate's docstring before its first run):
I1 no false red, I2 no missed leak, and I3 the foreign loop's append landed with
every (tree, leak) cell run. The foreign writer is ANOTHER PROCESS fed over a
pipe, as a standing loop is. The worlds cover 2 trees × 5 leaks (none, direct,
swallowed, temporary file, child process) × foreign or quiet.

| Arm | Worlds | False red | Missed leak | Verdict |
|---|---|---|---|---|
| built (fence on the run's root), seeds 566/660/1106 | 360 | 0 | 0 | GREEN |
| built, plus fresh seed 20261111 | 480 | 0 | 0 | GREEN |
| `--arm before` (the retired mtime proof) | 360 | 16 | 169 | RED, expected |
| `--plant-wide-root` | 360 | 0 | 219 | RED, expected |
| `--plant-ignore-children` | 360 | 0 | 74 | RED, expected |

The before arm's cells: shared/none/foreign read touched in 16 of 16 worlds
(every one a false red); every worktree leak read clean (vacuous); and the
shared-tree temporary-file leak read clean (a new file beside the store moves
no store mtime). **The gate's own I3 was wrong twice before it was right.** The
first form compared sizes, and a swallowed truncation the before arm does not
refuse shrank the store. The second read the content after the leak, which the
truncation had erased. It now reads the loop's line at the moment of the
append. Both were found by running the gate, not by reading it.

**Scenarios the research covered and the gate does not:** a C-level write with
no audit event, and a non-Python child (PEP 578). These are carried as limits,
not closed.

## Break test before adopting (the seven)

- **Reused holdout, hindsight labels, uncounted trials:** not applicable. No
  statistic is selected, and the invariants were written before the first run.
- **Small N per cell:** every (tree, leak) cell ran at least 10 worlds per run.
  The fence's verdict is deterministic per cell; N only proves every cell was reached.
- **Cost differences:** the fenced f70 test ran 13.3 s against 17.8 to 21.4 s for
  the unfenced one under heavier load. No cost is observable at this grain.
- **A settled ruling it re-opens:** none. CL-378's folder rule (a temporary
  FOLDER in a store stays allowed) is kept: the guard handles only
  `tempfile.mkstemp`. Its exemptions match by test and store fragment, and a
  temporary name in an exempted store still matches. CL-85's strict and
  coordination modes are unchanged. An in-root `tempfile` name adds no `allowed`
  count (pinned by the twins).
- **An existing module it duplicates:** none. It REUSES `write_fence` (CL-85).
- **The check changed to accommodate the build (R3):** the test IS the defect
  object. Its claim, "the run wrote nowhere live", is kept and widened from
  three files to every path. No scenario, threshold or criterion moved.

## CL-660 — the refusal that hung `tempfile`

On Windows, `tempfile.mkdtemp` and `_mkstemp_inner` both `continue` on a
`PermissionError` when the folder is writable, reading it as a name collision.
They do so up to `TMP_MAX`, 2³¹−1. Both hooks raised a `PermissionError` at the
`os.mkdir` / `os.open` INSIDE that loop, so a refusal never ended the call.
Measured: under the fence `mkdtemp` and `mkstemp` hang; under the guard
`mkstemp` hangs (its folder rule allows `mkdtemp`). `NamedTemporaryFile` and
`TemporaryFile` were already refused at once, because `io.open` audits the
FOLDER path in write mode before `tempfile`'s loop begins (measured; the first
form of the plants assumed otherwise and was corrected). **The fix:** each hook
judges the candidate name at `tempfile`'s own audit event, which fires before
the attempt and outside the retry, so the refusal ends the call. Plants: a child
process per call with a 60 s timeout, so a regression reads RED instead of
hanging the suite. On HEAD's hooks, `mkdtemp`/`mkstemp` under the fence and
`mkstemp` under the guard timed out (RED); after the fix all pass, and the twins
(in-root, outside-store, folder) read unchanged.

**Agreement:** the three legs agree that a store another process writes is no
proof of this run's writes. The research (PolDet's sole-writer precondition),
our measurement (16 of 16 foreign worlds read a false red; three paths absent
in the worktree) and the simulation (fence 0 / 0 over 480 worlds, before arm
16 / 169) say the same. They DISAGREE only at PEP 578's edge: a C-level
unaudited write is seen by neither proof's attribution. That is carried as
limit 3, not closed.

## Results

- `tests/test_f70_data_acts.py`: no live write is asserted on the store guard
  (armed, no refusal in the run). Every store in tmp is asserted on
  `write_fence` armed with the run's `tmp_path`, with `tempfile.tempdir` pointed
  there: no refusal, no unmediated child, and a non-zero allowed count (the
  fence saw the run).
- `tests/test_fault_intake.py` `test_the_audit_reads_every_existing_row_and_rewrites_none`:
  the same mechanism over the live vault register (a sibling instance, fixed in
  the same diff).
- `tests/test_cl566_run_write_proof.py`: four plants (a foreign append, a live
  write, a swallowed live write, vacuous tree paths), a child plant, and the twin.
- `adaptive_apex/research/write_fence.py`, `adaptive_apex/governance/suite_store_guard.py`:
  CL-660, with plants and twins in `tests/test_write_fence.py` and
  `tests/test_suite_store_guard.py`.
- CL-661 (the driver's scratch litter) is logged to F22 and left OPEN: it is
  outside this build's diff, by the LEFTOVERS rule.
