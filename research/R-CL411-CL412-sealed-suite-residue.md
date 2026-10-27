# R-CL411-CL412 — the sealed suite's residue: a charter reader and a fired tripwire

*Session adaptive-apex-oneclick-prod-18, 2026-10-27. Cluster F106-SEALED-SUITE (rows CL-411, CL-412). The
author of F106's first fold (CL-378, addendum 879) wrote this note, so the defects below include defects in that
fold's own measurement design.*

## 1. The gaps, named before the build (R3)

**CL-411.** `tests/test_command_executor.py` `test_runs_is_in_the_slice_with_declared_sources_and_on_the_emit` called
`l_emitter.build_l(now=T0)` on the repo root. In a worktree at HEAD, `build_l` returned None, and the test failed
`assert obj is not None`. The row puts the cause in the live stores, which left git under CL-167. **That is the wrong
store, read from the code (R4 step 2, the failing thing's own docstring):** `build_l` returns None only when
`_contract_version()` finds no charter contract (`adaptive_apex/reporting/l_emitter.py`, "charter absent: nothing to
emit into"). The charter is a SIBLING repository, `apex_wiring_charter_v41`, resolved beside the live root. With
`APEX_CHARTER_ROOT` pointed at an absent folder, the test failed in the live tree with every live store present.

**Why the F106 manifest missed it, which is the gap behind the row.** CL-378's manifest declares a test live-state
when its outcome differs between two roots: tracked fixtures, and a scrubbed copy of live `data/` and `artifacts/`.
The charter lies outside both roots, so it was constant across them:
- In the first measurement it was found in both roots, because the export's stamp named the live tree. The comment at
  `adaptive_apex/governance/sealed_suite.py` line 300 records that this moved 52 outcomes.
- After that fix it was absent in both roots.

A test that fails identically on both roots cannot move, so it cannot be declared. CL-378's note put such failures in
"the 113 hermetic failures ... the hermetic lane's blind spot, named in the record", and nothing ratchets that set. A
new out-of-repo dependency joins the 113 silently, and a worktree run reads it as a failure of the build being proven.

**CL-412.** `tests/test_pending_expiry.py` `test_gaps_longer_than_one_day_exist_although_none_has_carried_a_decision`
asserted that no pending decision had ever sat before a gap of more than a day between successive STATE rows. It fired
on S-BG-7669, the ledger is append-only, and it failed on every run after. Its docstring read the failure as "the
guard above is what stopped it". The row records as NOT MEASURED whether the guard dropped the order.

## 2. Measurements on our own stores

### 2.1 What happened to S-BG-7669 (MEASURED, `data/tester/t1_state.jsonl` and `data/cache/CHFSGD_FOREX_daily.csv`)

| row | last_date | pending | held | bar_equity dates | trades | pending_expired |
|---|---|---|---|---|---|---|
| 902 | 2026-10-14 | exit | True | 10-14 | 0 | — |
| 908 | 2026-10-19 | None | False | 10-15, 10-16, 10-18, 10-19 | 1 | — |

The cache holds 10-14, 10-15, 10-16, 10-18 and 10-19 (no 10-17). The first bar the resuming call processed, 10-15,
is the series bar after 10-14, so by `t1_paper._carried_is_stale` the decision was FRESH. It filled once and no
expiry was recorded. **The guard was right, and both of the tripwire's readings were wrong.**
- The gap was between tester CYCLES. That is the guard's own documented non-cause: "a day-based rule would wrongly
  ... reject a daily strategy resuming after a weekend".
- The guard did not "stop" anything, and correctly so.

### 2.2 Every carried decision in the live state (MEASURED with the reader, §4)

`pending_carry.live_report` at HEAD 6f199556:
- **17 carried decisions, 17 FRESH_CONSUMED, 0 EXPIRED_STALE, 0 violations, 0 UNVERIFIABLE.** One crossed a cycle gap
  of more than a day: S-BG-7669.
- 10 of the 17 predate `bar_equity` (added under L12, 2026-10-07). Each advanced exactly one series bar, which is how
  the reader infers their first bar.
- **Small N, stated:** 17 events over about six weeks of paper. The live record cannot show that the guard catches a
  stale order, because none occurred. That direction is graded only in simulation (§5).

### 2.3 Which roots the CL-411 test depends on (MEASURED)

| run | charter | live `data/` | outcome |
|---|---|---|---|
| live tree, HEAD code | present | present | passed |
| live tree, HEAD code, `APEX_CHARTER_ROOT` = an absent folder | absent | present | FAILED `assert None is not None` |
| live tree, fixed test, charter absent | absent | present | passed |

The dependency is the charter alone. The measurement of the hermetic lane's residue at HEAD is §6.

## 3. Sources, graded

| Grade | Source | What it says, and what it decides or shapes |
|---|---|---|
| A | Gruber, Lukasczyk, Kroiß, Fraser, *An Empirical Study of Flaky Tests in Python*, ICST 2021 (arXiv 2101.09077) | READ (abstract): "Another 28% were caused by test infrastructure problems, which represent a previously undocumented cause of flakiness". Order dependency causes "59% of the 7571 flaky tests". **Decides** CL-411's class: a test whose verdict depends on what the environment around the repository holds (the charter sibling) rather than on the code. It is the infrastructure class, distinct from the live-store brittles CL-378 declared |
| A | Paine, Goel, Ely, Stave, Stemler, Zander, Bonafide, *Systematic Review of Physiologic Monitor Alarm Characteristics and Pragmatic Interventions to Reduce Alarm Frequency*, J. Hosp. Med. 2016;11:136-144 | READ (PDF, text extracted): "Actionable alarm proportion ranged from <1% to 36%". "Two studies showed relationships between high alarm exposure and longer nurse response time". **And the other way**: "evidence supporting the concept of alarm fatigue is emerging". **Shapes** CL-412: a permanently red alarm on a non-actionable event is the pattern the review measures. The habituation effect itself rests on two studies, so it shapes the fix and does not decide it |
| A | Breck, Cai, Nielsen, Salib, Sculley, *The ML Test Score*, IEEE BigData 2017 (read for CL-378) | "Monitor 2: Data invariants hold in training and serving inputs". **The argues-the-other-way source for CL-412:** checks on live data are worth KEEPING. So the tripwire is replaced by an invariant on every event, never deleted, and it stays in the live lane |
| B | Beyer, Jones, Petoff, Murphy (eds.), *Site Reliability Engineering*, ch. 6 (Google practitioners; the book is free, and Google sells cloud services but not this practice) | READ: "Every page should be actionable"; "When pages occur too frequently, employees second-guess, skim, or even ignore incoming alerts". **Shapes** CL-412: the replacement fires only on an engine defect, which is an act someone can take |
| B | Winters, Manshreck, Wright, *Software Engineering at Google*, ch. 11 and 14 (read for CL-378) | Hermetic tests "should not rely on a shared database". **Shapes** CL-411: the fix plants the charter and the estate root, rather than declaring the test live-state |
| E | this estate's CL-357 fold (`tests/test_l_emitter.py` `test_learned_is_empty_until_receipts_exist`) | A test of `build_l` that read the live estate was re-pointed at a planted root. **The precedent applied to CL-411**, a pre-registered expectation (§5) rather than a finding |

## 4. Reconciling code, vault and research

- **Code vs the CL-412 row.** The row reads the tripwire as reporting an event. The code shows it reports only a
  coincidence of cadence and pending. The reconciliation is the guard's own rule, applied to the series: R4 steps 2
  (docstring) and 5 (the store recording what happened), then the cache.
- **Code vs the CL-411 row.** The row names `data/`. The code names the charter. Clause (a): two owners disagree, and
  the code decides because it is the thing that runs.
- **Vault vs research.** CL-378's ruling-free design (two roots, a manifest by measurement) is right for live-store
  brittles, as Gruber's frame says. It is blind by construction to infrastructure dependence that the two roots share.
  That is not a re-opened ruling: R-CL378-1..4 are about exemptions, the gate and stale entries, and none governs this
  class.
- **What was not taken.** Declaring the CL-411 test live-state would remove a code check from the hermetic lane, which
  SE@Google's hermeticity argues against. Deleting the CL-412 check would drop a live invariant, which Breck argues
  against.

## 5. The design, its break test and its simulation

**CL-412, the reader** (`adaptive_apex/testing/pending_carry.py`): one event per decision carried across a call, and
one verdict per event against the series (FRESH_CONSUMED, EXPIRED_STALE, MISSED_STALE, WRONG_EXPIRY, VANISHED,
UNVERIFIABLE).

*What it does that the check does not require:* it grades both directions of guard error on the real series. The
tripwire could see neither: it could not tell a missed stale order from a fresh fill, nor a wrong drop from a right
one.

*Break-tested before trusting* (the two defects found by reasoning on the first draft, both fixed before any run):
1. A guard that expired a decision because the WINDOW lacked the decision bar would read WRONG_EXPIRY against today's
   cache, which may hold that bar. The expiry record's own `last_in_series: False` is now the witness.
2. My first measurement script read every series as missing, because `series_spec` returns None for most instruments
   and the runner then uses the instrument itself. The reader resolves it the way `scripts/t1_paper_run.py` does.

*Simulation:* `scripts/mc_cl412_carried_decisions.py`, pre-registered in
`artifacts/mc_cl412_carried_decisions/preregistration.md` (sha1 of its LF bytes 6d84ab91, written before the gate's
code). The real `step_paper` runs over seeded worlds: 7-day or weekday calendars, pauses, and rolling windows of 5, 15
or the whole series. Plants: no guard, expire always, the wall-clock rule, a vanished trade, and the old predicate as
the reader. Results are in §7.

**CL-411, the test** plants its own charter and estate root. The general residue is §6.

## 6. The hermetic lane's out-of-repo residue (MEASURED at HEAD)

### 6.1 Two samples at HEAD, before the fold

Two sealed hermetic runs, each with every failure classified by its message:
- `tools/sealed_suite.py` at HEAD 5621ae8: **10,443 collected, 10,306 passed, 115 failed, 22 skipped, 120 deselected by
  declaration**.
- At ded4a04: 108 failed. That run carried a first attempt at the child-root fix, so its 9 fixed and 2 broken tests are
  §6.2's evidence.

The live tree's own suite (my baseline at 6f19955) failed only 3.

| class | in both samples | cause | disposition in this fold |
|---|---|---|---|
| G | 22, plus about 9 more read from the message (`cl255` census, `f36`, `f45`, `f91`, f101, `git_env`, `repo_watch`) | an export carries no `.git`: ancestry, `git log -S`, `ls-files`, `check-ignore`, `git show <old>:path` | **history carried** (§6.2): history up to a commit is a function of the commit |
| C | 55 | the charter sibling is absent, so `build_l` returns None | CL-411's own test is FIXED (it plants a charter and an estate root); the other 54 read the live estate and charter on purpose, and are DECLARED live-state, by function id |
| S | 8 | `data/prospecting/targeting_table.json`, a live store since F58 / CL-167 (2026-10-12) | DECLARED live-state |
| R | 9 (sample 1 only) | the runner's child store guard rooted at the child's own cwd | FIXED in the runner (§6.2) |
| P | 3 | the runner's guard imported the tree's package into every child | FIXED in the runner (§6.2) |
| V | 5 (`id_registry` ×2, `one_register` ×3) | gate mode reads the COMMITTED vault (F100); its build orders at 8c9ce65 issue ids the repo's registry does not describe, while the working vault carries other sessions' uncommitted rows | a true reading at HEAD and NOT this fold's: those rows are other sessions' work in flight; named |
| T | 1 (`r24_proposal_legs`) | nine research notes without legs | carried red since 909, not this fold's |
| F | 1 (`suite_store_guard` UNC plant) | the write fence refuses `\\localhost\c$` spellings of its own root | LOGGED through the door (`write_fence.py`, F22); not this fold's mechanism |

### 6.2 What was built in the runner, each MEASURED against a reproduction

1. **The child store guard guards the LANE's stores.** The runner set `AMOS_SUITE_STORE_GUARD=1` for the lane, and
   that flag's default root is the child's cwd. So an executor test's child, running in the TEST's temporary estate,
   had that estate's `data/` refused (class R, 9 tests).
   - First fix: a global `AMOS_SUITE_STORE_ROOTS`. Measured, it fixed all 9 and BROKE 2, because it overrides the
     roots of tests that arm their own children. Refused.
   - Kept: `suite_store_guard.ENV_LANE_ROOTS`, read only by `child_bootstrap`, additive to an explicit `ENV_CHILD`.
2. **The guard is compiled from the export's source in memory under private names**
   (`_amos_write_fence`, `_amos_pool_witness`, `_amos_suite_store_guard`). It is never imported as `adaptive_apex`.
   - My first hypothesis, that `sys.path.insert` shadowed a test's own package, was REFUTED by a minimal
     reproduction.
   - The reproduction with the real guard showed the cause. `from adaptive_apex.research import write_fence` binds
     `adaptive_apex` in every child, so `run_module_selftest`'s temporary package raised `ModuleNotFoundError`, and
     every loop's import closure read the three injected modules as loaded and unwatched (class P).
   - A third effect, found by reading: the lane fence WAS the tree's `write_fence` module, whose state is
     module-global. So any test calling `write_fence.arm()` or `disarm()` re-pointed or switched off the lane's fence
     for the rest of that worker. The private copy makes them two independent hooks.
3. **History is carried** by `sealed_suite.carry_history`: a `git_env.private_clone` with HEAD detached at the
   exported commit, `core.autocrlf` set (the lane runs with `GIT_CONFIG_NOSYSTEM`), and the excluded `legend/` marked
   skip-worktree.
   - Without the skip-worktree bits, status reads every excluded file as deleted. That is pinned as the twin.
   - Text-mode stdin on Windows wrote CRLF into `update-index --stdin` and silently matched nothing. Found by running
     it; bytes now.
   - The record carries `clean`.
   - **One consequence, measured:** `test_f58_live_stores` `test_the_estates_default_monitor_keeps_its_baseline_out_of_the_tree`
     had passed VACUOUSLY in every export (no `.git`, so an empty common dir made the export root the prefix). With
     history it reads honestly as a LIVE-TREE property and is declared.
4. **The tool is loud.** `tools/sealed_suite.py` prints every hermetic failure by name and exits 3 when there is one.
   It exited 0 with 115.

### 6.3 At a proof commit (MEASURED)

A dangling commit, HEAD plus this fold, built through a private index with no ref moved (`93d4e619`), was run in both
sealed lanes:

| lane | collected | passed | failed | skipped |
|---|---|---|---|---|
| hermetic | 10,402 | 10,375 | **11** | 16 |
| live | 182 | 179 | 3 | 0 |

The partition is OK (10,584). History was carried clean.
- **The 11 hermetic failures:** classes V (5), T (1), F (1), P (3, fixed after this run by item 2) and the `f58`
  vacuous pass (1, declared after it).
- **The live lane's 3:** `l_metamorphic`'s cadence writer (refused by design; CL-378's run 3 recorded the same).
  `claude_md` paths (`legend/` and the vault are not beside an export). And one `l_emitter_chaos` parameter, the vault
  index: the sealed live lane reads a committed vault COPY, so killing the home path changes nothing. It passes in the
  working tree; named.

The second proof commit's results are in §7.

## 7. Results

**The CL-412 gate** (`scripts/mc_cl412_carried_decisions.py`, 300 worlds a seed). Records:
`artifacts/mc_cl412_carried_decisions/run_2026-10-27.json` and its pre-registration. My first draft of
`pending_carry.py`'s blind-spot figure ("about 17 of 170") was read from the missed worlds only. It was corrected to
these totals before landing.

| arm | fixed seeds 20261027, 412, 106 | fresh seeds 7, 1027, 31 |
|---|---|---|
| healthy twin | GREEN 21 of 21 | GREEN 7 of 7 on each |
| `--plant-no-guard` | RED. I2 as first registered FAILED: 117/133, 90/108, 106/122 | RED. I2' 108/108, 94/94, 99/99 |
| `--plant-expire-always` | RED, 299/298/298 affected worlds all flagged | RED, 299/297/299 all flagged |
| `--plant-wall-clock` | RED, 119/116/131 all flagged | RED, 131/129/109 all flagged |
| `--plant-vanish` | RED, 299/298/298 flagged | RED |
| `--plant-calendar-reader` | RED on the HEALTHY engine | RED |
| old tripwire's false-alarm share on violation-free worlds | 0.88 / 0.86 / 0.90 | 0.88 / 0.88 / 0.87 |
| I8, window-only expiries the store cannot grade | 31 / 24 / 33 | 29 / 30 / 17 |

- **I2 failed as registered**, and every miss had one shape. The healthy guard dropped an order because the WINDOW
  lacked the decision bar, while the fill bar was the true successor. Without the guard, that order fills correctly.
  Amendment 1, post-hoc and dated in the pre-registration, grades I2' against the series. I8 counts the shape, which
  the reader cannot see and states as a LIMIT. The amended invariant was confirmed on seeds this session had not run.
- **The live state:** 17 carried decisions, 17 FRESH_CONSUMED, 0 violations, 0 UNVERIFIABLE.

**The sealed runner, three proof commits** (dangling, built through a private index, no ref moved):

| proof | hermetic failed | live failed | what it showed |
|---|---|---|---|
| HEAD 5621ae8 (before) | 115 | — | the residue (§6.1) |
| 93d4e619 | 11 | 3 | history, the lane roots, the declarations |
| 7acd139e | 22 | 4 | the private-NAME loader REFUSED: 14 guard tests and a fence twin failed (§6.2 item 2) |
| d9e2930f | 9 | 5 | the tree-name loader: `component_check` and `daemon_manager` pass; nothing of the guard set fails |

**The 9 at d9e2930f:**
- V (5), T (1) and F (1, logged as CL-417), all named in §6.1.
- `import_closure` (1): a LIMIT of any in-process guard, stated in `guard_source`.
- `test_git_env_census` (1): a peer's newly committed test (CL-404's), visible only because the export now has history.
  Reported to its author, and fixed at 86a94f9.

**The live lane's 5:** `claude_md` paths, `l_metamorphic`'s cadence writer, the chaos test's vault parameter, `f58`
(declared; it fails in the live lane too, as its entry now says), and `loop_stages`. The last was logged as CL-418: a
regression by CL-404 that its author located and fixed at 86a94f9. The same live lane at plain HEAD e06d997b failed 4:
`claude_md`, `loop_stages`, `l_metamorphic` and CL-412's own tripwire. So this fold removes one live-lane red and moves
two tests from the hermetic lane into the live lane.

**Agreement:** the three legs agree on the mechanism, and the measurement corrected me four times.
- **CL-412:** the code shows the guard's rule, the store shows it was followed, and the research (SRE ch. 6, Paine 2016)
  says an alarm on a non-actionable event teaches a reader to ignore the next one. Breck 2017 argues the other way, and
  is why the check was replaced rather than deleted.
- **CL-411:** the row named the wrong store. Gruber's infrastructure class names the right one, and SE@Google's
  hermeticity is why the test plants its charter instead of being declared.
- **Where the legs disagree:** in the vault-lag class (V). The committed vault and the working vault are two owners that
  disagree, which is a finding at HEAD (R4 clause a), not this fold's to settle.
- **The four corrections:** the I2 specification, the CRLF stdin, the private-name loader, and the `f58` live-lane
  claim.
