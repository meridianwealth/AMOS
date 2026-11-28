# Split break-test: does the recommended approach survive? (steps 2 to 5, plus ten further questions)

Date: 2026-10-22. Session: adaptive-apex-oneclick-prod (this session). Named by Hussain ("yes", 2026-10-22, relayed by amos-assistant) for a RESEARCH-ONLY break-test of the recommendation in `research/SPLIT-design-alternatives.md` §7, steps 2 to 5. The ten further questions and the scheduled-task census were added later the same day. Step 1 (CL-358) belongs to prod-c5 and was not touched. Step 6 (stop-and-promote) is a separate document: `research/SPLIT-stop-and-promote.md`. **Nothing was built.**

Labels: **MEASURED** = I ran it, command or script named, output kept in the scratchpad `runs/` folder; **READ** = the quoted text is in the file; **INFERRED** = reasoning, not observed.

## 0. How the break-test was kept off the live estate

- **Sealed copy.** `git archive HEAD` (a644c9c) was exported into the scratchpad, with no `.git`. A second copy, `sealB`, holds a COPY of live `data/` (7.23 GB, 22,176 files) and of live `artifacts/` (4.1 GB). Neither copy contains a junction.
- **Allow-list environment.** Every sealed process started under `env -i` with only PATH, the system variables, and these:
  - TEMP and TMP pointed at the scratchpad;
  - HOME and USERPROFILE pointed at a sandbox home, holding a copy of the vault with no `.git`;
  - `GIT_CEILING_DIRECTORIES` set to the scratchpad;
  - no GIT_* variable and no credential;
  - `PYTHONDONTWRITEBYTECODE=1`.
  - `.env` is absent from every copy.
- **An independent guard.** `bt/guard/sitecustomize.py` was loaded into every python process, including the xdist workers. Its audit hook refuses any write, rename, remove or mkdir outside the scratchpad, and any subprocess whose argv or cwd names the live tree, the vault or `releases`. It was proven before use (MEASURED, `bt/guard_probe.py`): a live write was REFUSED, a vault write was REFUSED, `git -C <live>` was REFUSED, sandbox writes were ALLOWED, and git found no repo in the seal.
- **Its known false positives.** In every suite run it refused 13 subprocesses, all inside the scratchpad: test folders named `releases\...`, and git calls on the sandbox vault copy. I count those tests as harness-induced in every comparison, and they cancel between runs.
- **After every suite run,** `git config --local --get core.worktree` in the live repo printed nothing (exit 1), five times.
- The health benchmark, `fix_blast` and `tests/test_health_nightly_smoke.py` were never run; the smoke test was ignored in every suite. No daemon was started, no order was placed, and no secret was read. One attempt to list environment-variable NAMES was refused by the permission classifier and was not retried.

## 1. Verdicts at a glance

| Step | Verdict | Why, in one line |
|---|---|---|
| 2. Stamp each nightly run with its code identity | **survives with changes** | Adding the key to receipt rows crashes the readers (MEASURED). Identity goes in a separate per-run record, and it must cover the dirty tree |
| 3. A sandbox data root for tests and gates | **survives with changes** | A per-process junction is impossible, so run the suite in a sealed export instead (MEASURED). The money-path singletons split across roots (MEASURED). 61 tests need store content and 62 skip silently |
| 4. Regression-only gate, frequent promotion, one loop first | **survives with changes** | It caught a real money-path regression and ignored an identical rerun (MEASURED). It is valid only when base and candidate run in ONE environment in ONE run: a base on other data read 121 false regressions, and the clock flipped 3 tests between runs. SKIP must count. Failing-at-base tests are a blind spot (115 to 173) |
| 5. Data checkpoint at adoption | **survives with changes** | Size and time are trivial (1.2 s, 0.11 s floor form; MEASURED). Attribution is the problem: 129 of 256 jsonl stores carry no code id, including the trial pool, and multi-writer stores cannot be truncated |

## 2. (a) What share of the suite passes with a sandbox data root, and what breaks

MEASURED (`bt/run_suite.sh`, junit under `runs/`). The same code (a644c9c) ran in two data roots:

| Run | Data root | Collected | Passed | Failed+errors | Skipped | Seconds |
|---|---|---|---|---|---|---|
| A | tracked files only (33 MB, the git-tracked fixtures): the sandbox | 10,015 | 9,760 | 173 | 82 | 337 |
| B | a copy of live `data/` and `artifacts/` | 10,015 | 9,880 | 115 | 20 | 472 |
| A2 | rerun of A, unchanged | 10,015 | 9,760 | 174 (169+5) | 81 | 319 |

Of the 10,015 tests:
- **97.5%** pass in the sandbox (9,760). 98.7% pass on live data.
- **61 fail only in the sandbox.** Every one reads live store content (buckets from the failure text: 20 missing store, 7 empty store, 34 other, mostly monitors that read SKIPPED/UNMEASURED with no store).
- **62 more skip themselves** when the store is absent: 82 skipped against 20.
- **3 fail only on live data.** They make claims about live state. One is a live finding in its own right: `test_pending_expiry` found a gap of 5 days on S-BG-7669, 2026-10-14 to 2026-10-19, in the copied data.
- **112 fail in both roots.** These are environment, not data:
  - 11 no `.git`;
  - 16 my guard's false positives;
  - 10 the vault copy without `.git`;
  - the rest charter-tree, CLAUDE.md path claims and census reads.
  - Of the release 0f2d6e1's 38 failures, 35 also fail in B: the seal reproduces the release environment.

The two things a sandbox adds (MEASURED):
1. **Silent skips.** 62 tests become SKIPPED, not FAILED. A gate that counts failures alone never sees them (§4).
2. **Store-content dependence.** 61 tests are really integration checks on live state. They need either a frozen snapshot fixture or a separate read-only "live-reading" mark.

## 3. (b) Windows junctions and permissions

MEASURED (`bt/b_junction.py`, all inside the scratchpad):

| Question | Result |
|---|---|
| `mklink /J` without admin | works (exit 0) |
| a write through a junction | lands in the target |
| a cwd-relative `data/x` from a process whose cwd holds the junction | follows the junction |
| `Path.resolve()` / `os.path.realpath` | **escape** the junction to the target; `abspath` does not |
| `os.path.isjunction` | True; `islink` False |
| re-point a junction (rmdir + mklink) | the old target survives; writes go to the new one |
| a dangling junction (target deleted) | the write and the makedirs **fail loudly** (FileNotFoundError), no fallback |
| an ACL write-deny for the same user | **refuses** the write |

The consequences for step 3:
- **A junction is a filesystem object, so it cannot point at a sandbox "for the test process only"** (design-alternatives §7 step 3). Re-pointing the working copy's `data/` would re-point it for everything that runs from the working copy. That is the nightly and the watcher (MEASURED: the task XML, Q-tasks below), and every session's scripts.
- **An ACL cannot separate sessions from the loops.** Every AMOS scheduled task runs as `info` (S4U, Limited), and so does every session (MEASURED, `Get-ScheduledTask` Principal; `whoami`). A deny that stops a session also stops the release from writing its own data. Enforcement by ACL needs a second Windows account for the loops, which is an operator act and Hussain's.
- **What does work is the form this break-test used:** run the suite in a sealed export whose own `data/` IS the sandbox, with an audit-hook guard. It needs no junction and no ACL, ran in 5 to 8 minutes (MEASURED), and refused every live write. The audit hook covers python processes only: a non-python child (git, cmd) is covered by the argv/cwd check and by `GIT_CEILING_DIRECTORIES`, nothing more.

## 4. (f) Does a regression-only gate catch a real regression and ignore an environmental failure?

Gate rule tested (R-CL244-12's reading, made strict): **FAIL if any test GREEN at base is FAILED, ERRORED, SKIPPED or missing at candidate** (`bt/gate_compare.py`).

Plants (`bt/plant.py`), both real regressions in one copy:
- **P1, money path:** `kill_switch.py` reverts CL-230, so a missing GLOBAL file reads ENABLED again.
- **P2, cost:** `fee_ladder.py` stops raising LadderContradiction when the ladder disagrees with a measured fee. Its one test already fails in the sandbox.

| Pair | Same env? | Regressions | Verdict | Reading |
|---|---|---|---|---|
| A vs A2: identical code, rerun back to back | yes | 0 | PASS | no flake noise in a back-to-back rerun |
| A vs R: plants, sandbox | yes | 17 | FAIL | P1 caught: 16 kill-switch / observer / watcher tests plus `test_cl230_...missing_global_file_reads_stopped`. **P2 missed**: its test fails at base, so it is a blind spot |
| B vs RB: plants, live copy | yes | 21 | FAIL | P1 caught (same 17); **P2 caught** (`test_fee_ladder::test_a_ladder_disagreeing_..._raises`); **plus 3 false regressions**: `test_binance_series_provenance` reads the wall clock ("the final bar no longer looks in-progress"), and the hour between runs B and RB flipped it |
| B vs A: identical code, base on live copy, candidate on sandbox | **no** | **121** | FAIL | an environmental twin: 60 GREEN→SKIP, 61 GREEN→FAIL. This is the 0f2d6e1 mechanism: its base ran on 2026-10-17 data, its candidate on 2026-10-20 data, through the junction |

**Survives with changes.** These four make it hold:
1. **Run base and candidate in ONE sealed environment, in ONE run, interleaved.** Never compare with a stamp recorded days earlier on other data. With a matched environment the noise was 0; with a mismatched one it was 121.
2. **Count SKIP and missing as regression.** Otherwise the 60 tests that skipped would have hidden a regression behind "skipped". Record `collected` on both sides (every stamp today reads `collected: null`).
3. **Retry a new failure once at base and once at candidate, in the same run,** before it counts. The 3 wall-clock flips are this class; such tests also belong on a quarantine list of named time-dependent tests, never a silent one.
4. **The blind spot is the base's own failures**: 173 in the sandbox, 115 on live data. P2 shows they hide real regressions. The gate must report "regressions possible but invisible: N tests failing at base", never just PASS, and the base's failures must shrink (R-CL244 §8's 29 no-git failures are the first to fix).

## 5. (c) How many call sites can send an order or write the money path, and does any read relative to the working directory?

MEASURED (grep in the sealed export; READ for each site).

**Venue order leaves (3):**
- Kraken `AddOrder`: `adaptive_apex/execution/live_kraken_adapter.py:321`, via `_private_request`;
- IBKR `POST /iserver/account/{id}/orders`: `adaptive_apex/connectors/ibkr_adapter.py:211`, reached from `live_ibkr_adapter.py:318`;
- Binance: `live_binance_adapter.py:52`, a stub that raises NotImplementedError.

**Callers of `submit_order` (6 sites in 4 files):**
- `adaptive_apex/runtime/live_bot.py:525`;
- `adaptive_apex/runtime/execution_probe.py:314`;
- `scripts/crypto_probe_run.py:102/112/128` (validate, buy, sell);
- `scripts/t2_live_run.py:185`.

**Cancel paths:** Kraken `CancelOrder` (`live_kraken_adapter.py:617`), IBKR DELETE (`ibkr_state_provider.py:40`), called from `runtime/reconcile.py:165/173` and `live_bot.py:702`.

**Runners:**
- `adaptive_apex/run_live_loop.py` and `run_live_bot.py` take the account lock;
- `adaptive_apex/run_paper_live_loop.py` takes **no** lock and builds the same live adapter (Q10);
- **`scripts/weekly_probe.py` is a MANAGED LOOP** (`daemon_manager.LOOPS["probe_weekly"]`). Every cycle it sends a validate-only AddOrder to Kraken. It sends a **live** order once `data/governance/probe_authorisation.json` exists (READ, lines 8-24). The arm is absent today (MEASURED: no file; `probe_runs.jsonl` reads `"armed": false`, `"release": "r20261017-556c49d"`). **The census's "LOOPS contains no order-sending runner" is therefore not right: one managed loop is order-capable, gated by a data file.**

**Cwd-relative store paths (MEASURED regex count):**
- `adaptive_apex/`: 66 sites in 35 files; `scripts/`: 64 in 53; `tools/`: 5 in 3.
- Money-path ones: `runtime/account_lock.py:101` (`DEFAULT_DIR = data/live/locks`), `runtime/kill_switch.py:43/46`, `runtime/order_event_log.py:64`, `run_live_loop.py:101-102` (live state, kill switch), `run_paper_live_loop.py:53-54`.

**The plants that decide step 3** (`bt/c_lock_switch.py`, two data roots R1 and R2 in the scratchpad; MEASURED):

| Plant | Twin | Result |
|---|---|---|
| P1 holds the Kraken account lock with cwd R1; P2 acquires with cwd R2 | P2 with cwd R1 | **plant: ACQUIRED, two holders of one account**; twin: held by the other |
| a stop (`enabled: false`) is written in R1; a runner with cwd R2 holds a copied `enabled: true` | runner in R1 | **plant: `status OK, enabled true`, the stop is not seen**; twin: enabled false |

Today this is safe only because the release's `data/` is a junction onto the working copy's, so both resolve to one file. **Any second data root, which is what step 3 creates, splits the account lock and the kill switch.** Required change: these singletons resolve against `live_root` absolutely; the order runners refuse to start unless their root IS the live root; and tests pass explicit paths.

**A sandbox seeded from live inherits authorisation** (INFERRED from READ): a copy of `data/` carries the kill switch's `enabled: true` and, once one exists, the probe arm file. A sandbox root must be built with every control file scrubbed: switch absent (reads STOPPED), arm absent, no `.env`.

## 6. (d) Which live stores record a release or code id?

MEASURED (`bt/d_identity.py` over the live-data copy, every `*.jsonl` outside `cache/`; a key counts only when its value is non-null):
- **256 stores, 1,131,419 rows.** 127 stores have any row carrying `release`/`code_hash`/`commit`; **41 have it on all of their last 200 rows**; 8,912 rows carry it.
- **Carry a release id:**
  - tester `t1_state` (200/200 recent);
  - `telemetry` (100/200);
  - `loop_progress` (tester and prospecting);
  - `probe_runs`;
  - kappa samples and summaries;
  - `fill_capture_runs`;
  - venue fee measurements;
  - both regime call stores (partial: 60/200 and 4/200);
  - the alerts outbox;
  - every pid file;
  - `deploy_decisions`.
- **Backtest `post_test.jsonl` rows carry `code_hash`** (most rows).
- **Carry none:**
  - `trials/kc4_pool.jsonl` (172,247 rows, the trial pool);
  - `loop_state/bg_progress` (373,331; it has `run_id`, which joins to no release);
  - `bg_parked`, `bg_predictions`, `bg_failures`, `bg_hunt_allocation`;
  - `prospecting/fabric_ledger`;
  - `health/harness_ledger` (30,595);
  - `health/work_orders`, `findings`, `lineage`;
  - `forward/lessons` and `lesson_resolutions`.

## 7. (e) Is a checkpoint at adoption feasible at the real size, and how long does it take?

MEASURED (`bt/e_copy.py` on the live tree, read-only; `bt/e_checkpoint.py` on the copy). All times are warm-cache on this machine's NVMe; a cold read is unmeasured.

| Form | Scope | Time |
|---|---|---|
| full copy of `data/` | 7.23 GB, 22,176 files | 14.6 s |
| copy excluding `cache/` (the refetchable series) | 669 MB, 797 files | 0.8 to 1.2 s |
| full SHA-256 | the 669 MB | 0.91 s |
| floor form (length + SHA-256 of the last 4 KB, `store_floor`'s own measure) | 797 files | 0.11 s |

**Restore by truncation** on a copy of the largest jsonl:
- a planted 38,000-byte bad suffix was TRUNCATED back to the checkpoint length byte-exact (0.3 ms);
- the twin with no suffix read UNCHANGED;
- a REWRITE inside the checkpointed range was REFUSED, never truncated.

**Survives with changes.** Size is not the obstacle. Attribution is:
1. Truncation removes **every** row after the checkpoint, the candidate's and everyone else's. The harness ledger has at least two writers on two code versions: the nightly from the working copy and the released alerts loop (READ: `releases/r20261017-556c49d/scripts/loop_alerts.py:167-169` appends to it). Truncating it after a bad release would delete the nightly's receipts.
2. The stores with no code id (§6) include the largest decision record, the trial pool. Its post-checkpoint rows cannot be said to be "the candidate's" except by the single-writer argument, and that argument needs a census of writers per store, which does not exist.
3. 541 non-jsonl files (98 MB) are rewritten whole. They need copy-on-checkpoint, which is cheap (above).
4. Venue facts (fills, orders) must never be rolled back.

The revised step 5:
- At adopt, with the loops quiesced (adoption already restarts them), copy the non-cache stores (about 1 s) and record the floor form.
- A rollback then offers, per store: **single-writer stores** of a changed loop are truncated to the floor; **multi-writer stores** are restored only for rows carrying the candidate's `release`; stores with neither are listed for a person, never touched.
- The `cache/` is excluded: it is refetchable, and F29's vintage ledger records its digests.
- Where the checkpoints live: outside `.git`. G13 shows the floors live under `.git`, the directory CL-358 rewrote.

## 8. Step 2 in detail: the identity stamp

MEASURED (`bt/s2_plant.py`): a harness-ledger row carrying a `code_identity` key makes `HarnessLedger.receipts()` raise `TypeError: CheckReceipt.__init__() got an unexpected keyword argument 'code_identity'`. The twin row without the key reads back. 7 sites rebuild rows with `CheckReceipt(**...)`, and 30 files read the ledger. The live release has the same reader (`releases/r20261017-556c49d/adaptive_apex/health/ledger.py:122`, READ).

So the recommendation's "add `code_identity` to nightly receipts; reversible: drop the key" fails twice:
- it breaks every reader the moment one writer adds the key;
- the rows are append-only, so dropping the key later reverses nothing.

**Survives with changes:**
1. Write identity as **one run record per nightly run** in its own store: `run_on`, the root, HEAD, the release graded, and **a digest of the uncommitted files in the closure**. The nightly runs the working copy's uncommitted bytes (83 modified tracked files on 2026-10-22, per the census), so "HEAD" alone misnames the code.
2. Or use expand-contract: ship tolerant readers in a release first, then add the key.
3. Because two code versions write the harness ledger (the nightly and the released alerts loop), the run record must also name the **writer**, or the ledger cannot say which code wrote a row.

## 9. The ten further questions

The scheduled tasks first (MEASURED, `Get-ScheduledTask`, actions and principal):

| Task | Runs | From | Account |
|---|---|---|---|
| AMOS Loop Manager | `python scripts\daemon_manager.py ensure` | **`C:\dev\AdaptiveApex\releases\current`** | info, S4U |
| AMOS Health Checker Nightly | `scripts\run_health_checker_nightly.cmd` (which does `cd /d` into the working copy) | **working copy** | info |
| AMOS Health Watcher | `scripts\run_health_watcher_cycle.cmd` | **working copy** | info |
| AMOS Bridge | `cmd /c cd /d ...\apex_wiring_charter_v41\charter && python bridge\serve.py >> <working copy>\data\health\bridge_run.log` | **the charter tree**, logging into the working copy's data | info |

1. **Backup and recovery.** MEASURED: nothing is copied anywhere else.
   - D: (7.4 TB) holds only system folders, and no backup task exists (searched for robocopy, backup, wbadmin, rclone, restic and sync in non-Microsoft tasks). File History (`fhsvc`) is stopped. OneDrive runs, but holds none of `C:\dev`.
   - The branch is **597 commits ahead** of its GitLab remote (`origin/m14/...` last 2026-10-03). The vault is **260 commits ahead** of its remote (last 2026-09-01).
   - The `evidence/live-stores` branch exists only locally.
   - `releases/` and the 7.2 GB of live `data/` (ignored by git since CL-167) exist on one disk.
   - **Gap: a disk failure loses three weeks of commits, all live stores, all evidence snapshots and the vault's last 260 commits.** Cover: a nightly push of both repos and the evidence branch, plus a copy of the non-cache stores to D: (about 1 s, §7), with the checkpoint at adopt reusing the same copy. Pushing to a remote publishes, so it is Hussain's to authorise.
2. **Environment parity.** MEASURED:
   - `requirements.txt` has 8 lines and `requirements-dev.txt` 2, all **unpinned** (no `==`).
   - The interpreter has 195 packages (pip list), split across a system site and a user site under Roaming.
   - The release stamp's keys are `commit, excluded, exported_on, files, gate, git_root, junctions, live_root, manifest_digest, release_id, tree, tree_check`: **no Python version and no package set**.
   - **Gap: a `pip install -U` changes live behaviour with no commit and no release** (INFERRED from the above). Cover: record `sys.version` and a `pip freeze` digest in the stamp at build; the readiness question compares the running interpreter's freeze with the stamp's.
3. **Config and secrets.** READ and MEASURED:
   - The release reads its **own frozen `config/`** (census 1g: 6 files differ from the working copy, 2 of them real commits). The machine-written universe files live under `data/prospecting/` (CLAUDE.md, CL-244), so they travel with data, not with code.
   - `.env` exists only in the working copy. `live_root.env_file` resolves to it from a release (READ, `live_root.py:155-157`). Every gate environment lacks it.
   - Config changes do travel with code (they are in the commit), but config DATA under `data/` does not.
   - Cover: the readiness question lists unreleased `config/` commits as a decision-path class (the classifier does this).
4. **Branching.** MEASURED:
   - Branches: `m14/kc4-spa-and-library-backtesting` (all work), `master` (last 2026-08-20), `evidence/live-stores`, and two stale ones.
   - There are no git hooks (non-sample) and no server-side protection reachable locally. The branch is the only line and it is 597 commits ahead of its remote.
   - **Gap: the release convention needs a hotfix line rooted at the live release** (stop-and-promote §4.3). `tools/release.py build --commit` already accepts any commit (READ: line 438).
   - Recommended model, INFERRED from the SOURCE practice in the companion document: trunk-based, meaning **trunk = this branch**, short-lived `hotfix/<release-id>` branches cut from the live release commit for the urgent lane only, and a **release tag per adoption** so `previous` survives as a ref and not only as a folder. A long-lived second development branch is not recommended: nine sessions already contend on one tree.
5. **Reproducing a past decision from a commit plus a data snapshot.** **Not possible today.**
   - Backtest rows carry `code_hash` and the judged rows' `data` block names the series digest (CLAUDE.md F29).
   - **But the series cache is disposable and keeps no bars** (F29: "the cache stays disposable and no bar is retained"), live stores left git (CL-167), and the trial pool and creation progress rows carry no code id (§6).
   - So the code is recoverable, but the data the decision read is recoverable only if the vendor has not restated it (2.84% of cells flip between fetches, F29). INFERRED from READ and §6.
   - Cover: the adopt checkpoint (§7) plus a decision-time content digest already recorded (F29) makes a decision **verifiable** (same bytes or not) but not **reproducible**. Reproducing it needs the bars retained per vintage, which the CL-167/F29 rulings chose not to keep (Hussain's).
6. **Urgent fixes.** READ and simulated:
   - There is no fast path today. A release can only be built from a commit, and HEAD carries 158 unreleased commits.
   - **Cover (stop-and-promote §4.3):** fix on trunk with a test, cherry-pick onto `hotfix/<live release>`, build with `--commit`, run the regression gate against the live release (a one-commit diff, so few gates), then adopt.
   - Simulated: 5 h to live with the lane against 17 h without it, and 401 h if no lane exists at all.
7. **Adoption or a machine restart in the middle of a loop cycle.** READ and INFERRED:
   - Adoption restarts loops at the next `ensure`, with a tree kill. A boot also triggers the manager (BootTrigger).
   - **The running release (556c49d) predates F98** (b2eace58), which removed 71 in-place store rewrites a kill could tear (census G9-pre). So a restart today can tear a store.
   - Store floors detect a shrunk or rewritten dedup store but are fail-open where `.git` cannot be read (G13).
   - Cover: adopt only when the release includes F98 (a criterion that any release built now meets); take the checkpoint (§7) before the restart; the readiness question reads floors after it.
8. **The vault.** MEASURED:
   - The vault is its own git repo with a GitLab remote, 311 commits in total, **260 not pushed**, and 18 uncommitted paths right now.
   - A release carries no vault copy. The gate alone reads a committed copy (census 1d), while the running code reads the live vault.
   - Cover: push the vault in the same nightly as the repo (Q1), and record the vault HEAD in the stamp, so a release names the governance state it was gated against.
9. **Access.** READ and MEASURED:
   - `tools/release.py adopt` requires `--by` (free text, `required=True`) and refuses a stamp whose gate is not PASS **unless `--interim`** is given. **The gate status is read from `RELEASE.json`, a plain file in the release folder** (READ, lines 387-396).
   - Every session runs as `info`, the same account as the loops (MEASURED). So adopt, rollback, any write to a live path, and editing a stamp are **agreed, not enforced**.
   - Cover: record the gate verdict in the live state at build as well (a digest of the stamp), and refuse an adopt whose stamp digest differs; require `--by` to quote a ruling or ticket id that `tools/rulings_tickets.py` resolves. True enforcement needs a second account (Hussain's).
10. **Paper and live.** READ:
    - `run_live_loop.py` and `run_live_bot.py` take `AccountLock`; `run_paper_live_loop.py` does **not**.
    - **Both read the same `KillSwitch("data/kill_switch.json")`**: a paper stop stops live and the reverse.
    - Both build the same live adapter (`build_live_adapter`), so the paper loop reaches the venue with the account's credentials.
    - The paper loop writes `data/paper_live_state.json` and `artifacts/paper_live`; live writes `data/live_state.json` and `data/live/order_events.jsonl`.
    - **Gap: when live starts, paper and live share a switch, an adapter and a credential, but not a lock.** Cover: a scoped switch per mode (the scoped-file mechanism exists, `kill_switch.py:44-46`); a read-only credential for paper (Kraken supports query-only keys, INFERRED); the paper runner refuses order endpoints by construction; and the account lock keyed by mode.

## 10. New gaps found (not in the census)

| # | Gap | Evidence | Severity |
|---|---|---|---|
| N1 | Account lock and kill switch split across data roots | §5 plants, MEASURED | CORRUPT when live starts, or under any second data root |
| N2 | An identity key on receipts crashes every ledger reader | §8, MEASURED | CORRUPT the nightly (it stops reading its own ledger) |
| N3 | No backup at all; 597 and 260 unpushed commits; evidence branch local only | Q1, MEASURED | CORRUPT on disk loss |
| N4 | No package pins; the release records no environment | Q2, MEASURED | MISLEAD |
| N5 | Adopt authority is free text; gate status read from a mutable stamp; `--interim` bypass | Q9, READ | MISLEAD (agreed, not enforced) |
| N6 | Paper shares the live switch and adapter and takes no lock | Q10, READ | CORRUPT when live starts |
| N7 | A managed loop (`probe_weekly`) is order-capable, armed by a data file | §5, READ | CORRUPT if a sandbox or copy carries the arm |
| N8 | A sandbox seeded from live inherits control state | §5, INFERRED | CORRUPT |
| N9 | Skips and base failures hide regressions from a regression-only gate | §4, MEASURED | MISLEAD |
| N10 | The grader runs uncommitted bytes, which HEAD does not name | §8, MEASURED (census count) | MISLEAD |
| N11 | Time-dependent tests flip between runs an hour apart | §4, MEASURED (3 tests) | MISLEAD |
| N12 | The harness ledger has two writers on two code versions | §7, READ | MISLEAD (attribution) |

## 11. Revised recommendation

The direction survives: D + E-lite, with B's isolation for tests first. The order and content change:

1. **Step 1 (prod-c5, unchanged).** Add: the scratch-test guard used here, an audit hook plus `GIT_CEILING_DIRECTORIES` (MEASURED working), is a cheap second line for every scratch-copy runner.
2. **Step 3a, first (new, smallest):** anchor the money-path singletons (kill switch, account lock, order journal, live state) to `live_root`, and make the order runners refuse a non-live root. This must precede any second data root (N1). Separate paper's switch scope and lock (N6).
3. **Step 3b: run the suite and the gates in a sealed export** with an audit-hook guard, instead of a junction swap (§3):
   - seed its data from tracked fixtures, never from live, unless the copy is scrubbed of control files (N7, N8);
   - mark the 61 store-reading tests as live-reading, and run them separately against a scrubbed snapshot copy;
   - turn silent skips into named skips.
4. **Step 4: the regression-only gate**, with base and candidate in one sealed environment and one run, SKIP and missing counted, one same-run retry, `collected` recorded, and the base-failure blind spot reported with the aim of shrinking it (§4). It is the precondition of step 6 (stop-and-promote §2e).
5. **Step 2: identity as a separate per-run record**, including a digest of uncommitted closure files and the writer, never a key on receipt rows (§8).
6. **Step 5: checkpoint at adopt** (about 1 s), with per-store rollback policy by writer census and release tag. Venue facts are never rolled back, and the checkpoints are kept outside `.git` (§7).
7. **Before any of these: a backup** (N3). Push both repos and the evidence branch nightly, and copy the non-cache stores to D:. Pushing is an outward act and Hussain's to authorise.

## 12. What I could not establish

- Cold-cache copy and hash times. All of §7's timings are warm.
- Whether the 34 "other" sandbox-only failures each need live content or only a fixture. They were bucketed by message text, not read one by one.
- The writer census per store, which step 5's rollback policy needs. I measured which stores carry an id, not who writes them.
- The time-dependent test set. Three tests were seen to flip; a complete list needs repeated runs over a day.
- Whether a Kraken query-only key would serve paper's needs (INFERRED from the venue's key-permission model, not checked against its documentation in this session).
- My guard's 13 false positives mean the release-model tests (`tests/test_release_model.py`) did not exercise junction creation in the seal. Their behaviour there is untested.

*Dated correction, 2026-10-23 (append; session adaptive-apex-oneclick-prod-18):* §9 Q1's "597 commits ahead of its GitLab remote (`origin/m14/...` last 2026-10-03)", and N3's "597", were measured against a tracking ref that had not moved since 2026-10-03, and they were true when measured. A push at **2026-10-22 13:06** (the reflog of `origin/m14/kc4-spa-and-library-backtesting` reads "update by push") moved the remote. After `git ls-remote` on 2026-10-23 the branch was **20 commits ahead, 0 behind**. The vault's 260 is now 266 (no push since 2026-09-01). The evidence branch has still never been pushed. The no-backup finding stands. See `research/SPLIT-backup-and-account.md` §0, which also records committed credentials found in the pushed history (F-1).
