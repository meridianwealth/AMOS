# R-CL378 — the sealed suite: a live-store write boundary and two declared lanes

Date: 2026-10-23. Session: adaptive-apex-oneclick-prod-18. Cluster F106 `SEALED-SUITE`, row CL-378. Build commit and gate record: ledger addendum of this fold.

Labels: **MEASURED** = I ran it, the command or script named, the output kept in the scratchpad `runs/` folder; **READ** = the quoted text is in the file; **INFERRED** = reasoning, not observed.

## 1. The gap, named before the build (R3)

CL-378, as logged on 2026-10-22: *"The suite cannot run isolated: 61 tests fail without live store content and 62 more skip silently, and the release gate runs the suite inside a candidate whose data/ is the live store"*; *"the conftest guard covers data/health only"*.

What the system did in the gap's absence, re-measured at the current commit (§3):

- **Writes.** Only `data/health/` was guarded (I02, `conftest.py`). Every other store under `data/` and `artifacts/` could be written by a test. That includes the release gate's runs: the candidate's `data/` and `artifacts/` are junctions onto the live tree. Since CL-370 (484c5a4) the gate runs a base side as well, and that side is an older commit whose conftest has no guard at all.
- **Reads.** Nothing said which tests check CODE and which check the LIVE ESTATE. On tracked fixtures alone, 120 tests fail or skip that pass on live content. A sealed run read them as code failures, or hid them as skips. The only place they ran at all was the working tree, against whatever the loops had just written.

## 2. Sources, graded

| Grade | Source | What it says, and how it is used |
|---|---|---|
| A | Gruber, Lukasczyk, Kroiß, Fraser, *An Empirical Study of Flaky Tests in Python*, ICST 2021 (arXiv 2101.09077) | READ: order dependency causes "59 % of the 7 571 flaky tests"; a "brittle" test "needs s to set up a shared state ... When run in isolation, a brittle fails"; a "victim" is broken by a "polluter" that "changes a shared state". **Decides** the frame: the 120 are brittles whose state-setter is the live loops, and the 59 writers (§3) are polluters of state that other readers share |
| A | Gyori, Shi, Hariri, Marinov, *Reliable Testing: Detecting State-Polluting Tests to Prevent Test Dependency*, ISSTA 2015 | READ: PolDet flags tests that modify shared heap or file-system state; "324 polluting tests ... 194 are relevant". **Shapes** two things. PolDet detects pollution AFTER it lands; this build refuses it AT the write site. And a flag is a lead to read, so every one of the 59 was read to its producer (§3.2) |
| A (contrary) | Breck, Cai, Nielsen, Salib, Sculley, *The ML Test Score*, IEEE BigData 2017 | READ: "Monitor 2: Data invariants hold in training and serving inputs"; tests and monitoring are scored as separate rubrics. **The source that argues the other way:** checks on live data are worth having. So the 120 are neither deleted nor rewritten onto fixtures; they move to their own lane, which still RUNS them against live content |
| A (normative) | PEP 578, *Python Runtime Audit Hooks* | READ: audit hooks are "not a sandbox"; C writes without an event, `ctypes` and child processes are not mediated. **Bounds** the guard: a tripwire on Python-level writes, with child Python processes armed through `sitecustomize` and non-Python children stated as unmediated |
| A | Bell, Kaiser, *Unit Test Virtualization with VMVM*, ICSE 2014 | READ: per-test isolation by restart is costly; VMVM cut suite time "up to 97% (on average, 62%)". **Shapes**: isolation by a per-process hook, not a process per test. Measured cost of the hook, §6 |
| B | Winters, Manshreck, Wright, *Software Engineering at Google*, ch. 11 and 14 (practitioners, not selling a product) | Hermetic tests "should not rely on a shared database"; larger tests may be nonhermetic and are kept as their own class. **Shapes** the two lanes |
| B | I02 HC-BOUNDARY (this estate, 2026-10-02) and `research/write_fence.py` (CL-85, CL-233, CL-289) | The estate's own precedents: an audit-hook boundary with named exemptions; the lock-sidecar and bytecode allowances. **Reused, not duplicated**: the guard restates write_fence's two allowance rules because it may import nothing from the tree (§5) |

Nothing here leans on a C source.

## 3. Measurements on our own stores

### 3.1 Two roots, two samples (MEASURED)

The suite was run four times in sealed exports of a77951a, with no `.git`, an allow-list environment, `GIT_CEILING_DIRECTORIES`, a committed vault clone, and an audit-hook guard refusing every write outside the scratchpad:

| Run | Data root | Collected | Passed | Failed + errors | Skipped |
|---|---|---|---|---|---|
| A | tracked fixtures | 10,167 | 9,914 | 171 | 82 |
| B | scrubbed copy of live `data/` + `artifacts/` (6.8 GB) | 10,167 | 10,033 | 114 | 20 |
| A2 | tracked fixtures, again | 10,167 | 9,915 | 171 | 81 |
| B2 | live copy, again | 10,167 | 10,033 | 114 | 20 |

- Between A and B, 121 tests changed outcome: 60 skip→pass, 58 fail→pass, 1 error→pass, 2 skip→fail.
- Between A2 and B2, 120 changed. The intersection is **120**, and that is the manifest.
- The one test that differed in a single sample, `test_f48_cited_evidence_unstaged::test_heads_own_debt...` (a `git add` in a scratch repository failed once), is named in the manifest as a flake, not declared.
- Back to back, A flipped against A2 on two tests and B against B2 on none. That puts sandbox flakiness at about 2 in 10,167.

Each test's stores were measured by re-running the 121 in the live copy under a hook that recorded every open under `data/` and `artifacts/`:

- **108 entries carry measured reads.**
- **12 carry reads taken from the test's own code** (`basis: "read"`). Parallel workers interleaved some lines of the read log, and some tests only stat a path.
- No declared store is a tracked fixture (`tests/test_suite_lanes.py` pins this).

### 3.2 The write census (MEASURED), and a measurement of mine that was void

**The first census was void, and it read as "zero".** My runner spelt the store roots `$SW\$SEAL\data`. Inside bash double quotes, `\$` is a literal dollar, so the recorder watched a path that does not exist. The read log came back empty, which gave it away. Corrected and re-run (A2/B2):

- 1,020 to 1,090 test-time store writes per run, outside `data/health/`, the `.rwlock` lock sidecars and bytecode.
- Made by **exactly 59 tests**, the same 59 on both roots, in three families. Each family was read to its producer:

| Family | Tests | Producer (READ) | Fault |
|---|---|---|---|
| `artifacts/paper_test/` decision, entry and exit logs | 41 | `adaptive_apex/scenarios/apex_harness_m11.py:1875` — `recorder=TradeRecorder(output_dir="artifacts/paper_test")`, cwd-relative | **CL-386** (logged through the door, F96) |
| `data/cache/vintages/` (the F29 vintage ledger) | 14 | `adaptive_apex/data_vendors/market_data.py:309` — `VINTAGES = CACHE / "vintages"`; `vintage_path` returns `VINTAGES / (stem + ".jsonl")` whichever folder the cache file is published in | **CL-333** (already logged by prod-e0, 2026-10-19; this is its second half, measured) |
| `data/loop_state/bg_data_gate.json` | 4 | `scripts/loop_background.py:2493, 3641` — the gate state written under the module-level `STATE` | **CL-387** (logged through the door, F96) |

The defect claims carry their quotes (R4):

- the live `artifacts/paper_test/decisions.jsonl` read **3,996,233,343 bytes**, last written 17:09, and its newest row is a planted scenario event: *"FIELD_MALFORMED: the event's `ts` could not be read as a timestamp"*;
- the live vintage ledger holds 6,462 files and receives test publishes for real symbols (AMD_US_15m, EURUSD_FOREX_daily, CHFZAR_FOREX_daily);
- the live `bg_data_gate.json` is 11 MB and is rewritten by a temp file and a rename.

## 4. Reconciling code, vault and research

- **Code.** I02 guarded one folder. CL-370's gate injects a network guard into both sides as a plugin, and it now has a second plugin seam. No lane concept existed. `release.export(junctions=(), exclude=("legend",))` already produces exactly a sealed root.
- **Vault.** CL-378's row asks for isolation, and its note in the cluster says the fix must be "in the tests, not in the gate". Ruling 869 (R-CL244-12, option A) fixed the gate's data as "the same data" on both sides, which today means live data through the junctions.
- **Research.** It separates hermetic tests from monitors (Breck; Google), and polluters from victims (Gruber; Gyori).

**Where they disagree, and why.**

The vault's "isolated" could be read as moving the GATE onto a sealed root. That would re-open ruling 869's data choice, and the cluster note says not the gate. So the gate keeps its ruled data. This build makes that data write-proof on both sides (the plugin) and gives the suite itself a sealed form (the hermetic lane) that any gate can run.

The research's "make every test hermetic" (Google) would rewrite 120 checks onto fixtures. Breck says those checks are the point of monitoring. Reconciled: declare them, run them in their own read-only lane, and never delete them.

## 5. The design, and what it does that the check does not require

1. **`adaptive_apex/governance/suite_store_guard.py`**, a self-contained audit hook.
   - Refuses a test's write under `data/` and `artifacts/` under both spellings of a junction, lexical and real. A `Path.resolve()` write is caught: measured on a real junction.
   - Leaves `data/health/` to I02.
   - Allows and counts lock sidecars and bytecode, by write_fence's own rules.
   - Records each refusal and fails the test that provoked it, even when the code swallowed the exception.
   - Loads as the tree's module (`conftest.py`), as a gate plugin (`suite_compare.run_compared(guard_stores=True)`, recorded as `stores` in both sides' fingerprints), or as `sitecustomize` in a child Python process.
2. **`tests/live_store_exemptions.json`**, the measured 59 as (test, store fragment, fault).
   - Allowed and recorded; any other store write is refused.
   - The list may only shrink, which is pinned.
   - An entry whose test ran and wrote nothing is named STALE by the sealed run.
3. **`adaptive_apex/governance/suite_lanes.py` and `tests/live_state_tests.json`**, 120 declared live-state tests, each with its stores, the basis of that list and why.
   - `AMOS_SUITE_LANE=hermetic` deselects them by name; `live` runs only them; unset runs everything, exactly as before.
   - The census refuses a stale, reasonless or storeless entry.
4. **`adaptive_apex/governance/sealed_suite.py` and `tools/sealed_suite.py`**: one commit exported twice by `release.export`, so the folder is proven to be the commit.
   - The hermetic lane runs on the commit's fixtures, or over a scrubbed copy for a gate.
   - The live lane runs on junctions onto live, writes refused.
   - Both run under an allow-list environment with write_fence over the work folder and a committed vault copy.
   - One record carries per-lane counts with `collected`, every non-pass by name, the partition check, stale exemptions and fence refusals.

What the check (CL-378's row) does not require and this does:

- it names the store each live-state check reads, so the live lane IS the estate's list of what live content the suite depends on;
- it found three polluting producers and logged them;
- it guards an older base commit that cannot guard itself;
- it says which commit and which vault commit graded each lane.

**Alternatives considered and rejected:**
- a per-process junction swap (impossible: a junction is a filesystem object, SPLIT-breaktest §3);
- an ACL deny (sessions and loops run as one account);
- PolDet-style post-hoc diffing (detects after the write lands, and a 4 GB append-only file cannot be un-appended);
- marking each test in its own file (120 edits across files peers hold; a manifest with a census keeps one owner).

## 6. Break test and simulation

The gate is `scripts/mc_cl378_sealed_suite.py`.

**Arena.** Every plant and twin is a real pytest run in a planted tree. Seeds 20261023 and 7 gave **GREEN 10 of 10**:
- **B1:** a swallowed lexical write, a `resolve()` write through a real junction and an `os.replace` into a store are refused on BOTH sides of `run_compared`, and the store is never created. Twin: the guard off, and every write lands.
- **L1:** an undeclared live-reading test differs between two roots. Twin: declared, it is deselected by name and the roots agree.
- **L2:** a stale, a reasonless and a storeless entry are refused; the twin is clean.
- **L3:** an overlapping or an uncovered lane partition reads BROKEN; the twin reads OK.

**MC.** 10,000 synthetic suites per seed, parameters from §3.1. MEASURED: live share 121/10,167 and the skip/fail split. Chosen a priori: vacuous-pass share 3%, write rate 0–1%, swallow rate 50%, child share 5%.

| Policy | live dependencies shown in a sealed run | store writes landed | live checks reaching a verdict | data-caused entries in the hermetic blind spot / suite |
|---|---|---|---|---|
| status quo (failures only) | 0.47 | 1.00 | 0 | 117 |
| CL-370 (skips counted) | 0.97 | 1.00 | 0 | 117 |
| PolDet-style diff | 0.47 | 1.00 | 0 | 117 |
| **this build** | **0.97** | **0.05** (the child share) | **1.00** | **0** |

**The finding the simulation forced: SHOWING live dependencies is CL-370's, not this build's.** Both read 0.97. The build's contribution is the other three columns.

**Amended after the first run, recorded in the gate's docstring:**
- MC first read RED. Its criterion compared the sampled landed-write share, 0.0503, with 0.05, the very child share the model puts in.
- L1's first run read its twin wrong, because the arm passed `tests/` and the kept ids, so pytest ran the whole folder. That was a harness defect, not a design one.

**What the build MISSES, which the research covers:**
- a test that passes VACUOUSLY on both roots (outcome-identical, so no two-root diff can see it; about 3% by assumption);
- writes by a non-Python child (PEP 578);
- order-dependent victims among the HERMETIC tests (Gruber's 59%), which this build reduces only by removing store pollution and does not detect.

**The checklist:**
- **Reused holdout:** not applicable.
- **Hindsight labels:** the manifest is derived from outcomes, so it is re-measured by the gate's REAL part at the build commit, never assumed.
- **Small N per cell:** the polluter families are small (4, 14, 41), but each was read to its producer.
- **Uncounted trials:** the amendments are recorded.
- **Cost differences:** §7.
- **A settled ruling re-opened:** none; ruling 869's data choice stands.
- **A duplicated module:** write_fence's two rules are restated for self-containment and cite their owner.

## 7. Results at the build commit

**Pre-commit proof** (MEASURED, the build overlaid on an export of 64af2b6; runs C, D, E). It found two gaps in the guard before anything reached the live tree:

1. **Refusing a missing folder's creation made outcomes depend on TEST ORDER.** In a fixtures-only root, whichever test ran first owned the creation: 67 refusals across 56 tests, none of them a content write. Folder creation is now counted, not refused.
2. **The park store (`data/loop_state/bg_parked.jsonl`) was written by one test, in one of six full runs.** The cause was state another test left in the same worker; the write never appeared in either serial order of its own file. Logged as CL-389, and its family is exempted by FILE.

After the fixes, C and E agree test for test, with zero live-store refusals.

**The gate's real part at ca4ac3a** (`artifacts/mc_cl378_sealed_suite/`):

| Run | Verdict | What it showed |
|---|---|---|
| 1 (record `run_2026-10-23.json`, kept) | RED, 13 of 15 | R2: 90 tests moved between fixtures and copy, because the runner fenced its work folder but not the copy (277 refusals). R4: the live lane's refusals were would-be LIVE writes, the guard working |
| 2 (scratch, described in the gate's docstring) | RED, 13 of 15 | R2 still moved on 52 tests. **The runner's hermetic export carried the release stamp naming the LIVE tree as its live root, so every `live_root()` reader read the live tree from inside the "sealed" lane.** A hermetic lane is now its own live root. Three refusals were one write_fence defect (CL-391) |
| 3 (record `run_2026-10-23_green.json`) | **GREEN, 15 of 15** | partition true; hermetic on fixtures = over the copy, 10,027 passed / 113 failed / 21 skipped of 10,161, **0 moved**; all 120 live-state tests ran live (117 passed; one refusal, I02's named cadence writer; two live findings); 55 exempted polluters wrote on both roots; census clean |

The two cl243 vintage writers read STALE in run 3 but wrote in A2 and B2, which is why a stale exemption is named and not failed (R-CL378-4).

**The 113 hermetic failures** are this commit's own environment. They fail on fixtures and on the copy alike: no `.git` in an export, the charter tree not beside it, CLAUDE.md's live paths, the vault at a pinned commit. They are the hermetic lane's blind spot, named in the record. They are not this build's to fix.

## 8. Provisional readings (self-resolved, break-tested, in force awaiting presentation)

- **R-CL378-1:** the 59 polluters ship EXEMPTED BY NAME, not refused. Refusing them would fail 59 passing tests, which the standing rule forbids. Their fixes are CL-386, CL-333 and CL-387, outside this diff. The alternative, which I did not take, is to refuse now and accept 59 reds.
- **R-CL378-2:** the release gate keeps ruling 869's data (live, through the junctions), now write-guarded on both sides, rather than moving to the sealed root. Moving it would change which tests the gate grades.
- **R-CL378-3:** folder creation and `locked_append`'s `.lock` sidecar are counted, not refused. This widens write_fence's CL-233 rule by measurement: refusing them manufactured order dependence (§7).
- **R-CL378-4:** a stale exemption is NAMED in the sealed record, not failed. The cl243 writers wrote in 2 of 4 runs of one code, so a stale reading can be order rather than a fix; the shrink-only count is what is enforced.

**Agreement:** the three legs agree on the mechanism, and the measurement is what corrected me.
- The graded sources (Gruber's brittle and polluter, Breck's separate monitor class) predict the two-lane split.
- The measurement on our own stores found the 120 brittles and the 59 polluters, and it refuted my first, void census.
- The simulation agrees the build adds nothing to SHOWING dependencies over CL-370, and everything to writes refused, live checks reaching a verdict and data-caused blind-spot entries.

They disagree only on the vacuous-pass share, which no leg here measures.

---

*Dated correction, 2026-10-27, by this note's own author (session adaptive-apex-oneclick-prod-18, F106 / CL-411 and CL-412, research note `research/R-CL411-CL412-sealed-suite-residue.md`).* §7 said of the 113 hermetic failures: "They are this commit's own environment ... the hermetic lane's blind spot, named in the record. They are not this build's to fix." **That classification was wrong in part.**
- Two sealed samples at HEAD (115 and 108 failed) showed that 12 of them were manufactured by THIS build's own runner:
  - 9 came from the child store guard rooted at each child's cwd;
  - 3 came from the guard importing the tree's package into every child.
- About 31 more were a missing `.git` that the export can carry, because history is a function of the commit.
- 63 more were live-store and charter readers that the two-root method cannot declare by construction (they fail the
  same on both roots).
- The fold of CL-411 fixes the runner, carries the history and declares the readers. At its proof commit the lane read
  11 failures, each named in §6 of the note above.
- The original sentence stays, because it is the evidence that the blind spot was unratcheted. And the vacuous-pass
  share this note says no leg measured now has one measured instance (`test_f58_live_stores`, §6.2 there).
