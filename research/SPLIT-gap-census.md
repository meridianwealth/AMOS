# Release / working-copy split: gap census (read-only, 2026-10-22)

Labels: MEASURED = I ran a read-only command and saw the number; READ = the quoted text is in the file; INFERRED = my reasoning, not observed.
Paths are relative to C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod (WC) unless they start releases/ (C:/dev/AdaptiveApex/releases).
Severity: CORRUPT = can corrupt live data or a live decision; MISLEAD = can only give a wrong picture; COSMETIC.

## 0. Ground truth established first

- READ+MEASURED: scheduled task "AMOS Loop Manager" runs `python scripts\daemon_manager.py ensure` with working dir `C:\dev\AdaptiveApex\releases\current` (Get-ScheduledTask). The tasks "AMOS Health Checker Nightly" (`scripts\run_health_checker_nightly.cmd`) and "AMOS Health Watcher" run from the WORKING COPY. "AMOS Bridge" runs from a third tree, `C:\dev\AdaptiveApex\apex_wiring_charter_v41\charter`.
- MEASURED: data/governance/releases.json: current = r20261017-556c49d, previous = null, one history row (adopt, 2026-10-19). Every pid file in data/daemon/*.pid.json names `"release": "r20261017-556c49d"`; deploy_decisions.jsonl last rows are 2026-10-20 11:32 UTC. `git rev-list --count 556c49d..HEAD` = 151. 175 paths in `git status`, 83 of them tracked-and-modified (uncommitted).
- MEASURED: `releases/r20261017-556c49d/data` is a mount-point reparse point (fsutil: 0xa0000003 Mount Point); RELEASE.json `junctions` = {artifacts, data} -> the WC folders; `live_root` = WC.
- The user's "2556c49d" is 556c49d (the adopted release's commit).

## 1. What is shared, and what else

| # | Shared surface | Evidence | Label |
|---|---|---|---|
| 1a | `data/` (6.8 GB) and `artifacts/` by junction | releases/r20261017-556c49d/RELEASE.json `junctions`; `adaptive_apex/governance/release.py:58` JUNCTIONS | MEASURED |
| 1b | `.env` / credentials: the release has none; code asks `live_root.env_file` / `secret_env.env_file_path` which resolves to the WC `.env` | adaptive_apex/secret_env.py:76-88; live_root.py:`env_file`; `ls releases/r20261017-556c49d/.env` -> absent | READ+MEASURED |
| 1c | `MILESTONE_LEDGER.md`, CLAUDE.md: release holds a frozen copy; readers that go through `ledger_path()` read the WC's | live_root.py `ledger_path` | READ |
| 1d | The vault `~/Documents/AMOS-vault` is read by whoever runs, live (the gate alone gets a committed copy) | adaptive_apex/governance/vault_path.py `default_vault()`; tools/release.py `gate` wraps only the GATE in `VP.gate_environment()` | READ |
| 1e | The charter tree `apex_wiring_charter_v41/charter` (bridge, `l_emitter`) | adaptive_apex/reporting/l_emitter.py:55 `os.path.join(os.path.dirname(base), "apex_wiring_charter_v41", "charter")` | READ |
| 1f | One Python install and its site-packages. Release has no venv. Two interpreters are present on the box (3.14 pythoncore and `Python313`, pid 9940) | process list; run_health_checker_nightly.cmd pins the 3.14 path | MEASURED the processes; "a package upgrade changes the loops' behaviour with no release" is INFERRED |
| 1g | `config/` is NOT shared: the release has its own frozen copy. 6 files differ from the WC: 2 are real HEAD commits (theme_variants.yaml, protocol_reference.yaml: `git diff --stat 556c49d HEAD -- config`), 4 differ only by CR (config_loader.py, cost_schedules.yaml, data_gate_checks.yaml, hunt_config.yaml: `diff --strip-trailing-cr` identical) | `diff -rq` | MEASURED |
| 1h | git hooks, caches under user profile, Temp: pytest basetemp in `C:\Users\info\AppData\Local\Temp\pytest-of-info\pytest-current` is shared by every concurrent suite | release 0f2d6e1 / 2cda514 gate tail: `PermissionError: [WinError 5] Access is denied: '...\\pytest-of-info\\pytest-current'` | MEASURED (gate tail), cause INFERRED (concurrent suites; 7+ python/pytest processes were live when I looked) |
| 1i | The scratch folder `amos_gate_runs` under Temp is shared | gate_report.py `scratch_path` | READ |

Resolution of paths in a release: live_root.py docstring says it "resolves no data path: a release's `data/` reaches the live stores through a directory junction and every existing repo-relative literal keeps working" (READ). The saved inventory under artifacts/release_inventory/ exists ONLY for `r20261017-2b96bbe-hermetic` (MEASURED: `ls artifacts/release_inventory` shows one folder), i.e. NOT for the adopted 556c49d. Its inventory.json: `live_direct: {}`, `inside_writes: {}`, `holds: true`, 11 loops listed (LOOPS has 12; probe_weekly absent), budget 180 s per loop, hermetic estate copy, `env_carried: ['EODHD_API_KEY']`, one git subprocess ("rev-parse --git-common-dir" from the alerts loop). That is real positive evidence (no absolute-path write found) but it is a 180 s, one-pass, key-injected view of a different commit.

### Gap G1. The adopted release (556c49d) has no path inventory of its own
Evidence: above. Failure: a loop in 556c49d reaches a live path the 2b96bbe inventory never saw. Label: MEASURED the absence; effect INFERRED. Severity: MISLEAD (verification gap). Fix line: run inventory against the adopted commit.

### Gap G2. Cwd-relative store paths survive the move
Evidence: adaptive_apex/runtime/kill_switch.py:43 `self.path = Path("data/kill_switch.json")`; order_event_log.py:64 `DEFAULT_PATH = os.path.join("data", "live", "order_events.jsonl")`. READ. These resolve against the PROCESS cwd, not against live_root. Under the manager the cwd is the release (junction -> live) so they land in the live data; in a scratch copy, a hermetic export, or a tool shell started elsewhere they resolve elsewhere (a copy of the switch that nobody can flip). Failure: a gate/benchmark that "kills the switch" in its copy proves nothing about the live switch, and a session that flips the live one from a different cwd writes a stray file. Missing-file reads STOPPED (MISSING_FILE_FAIL_CLOSED, CLAUDE.md) so the direction is safe. Severity: MISLEAD (fail-closed). Fix line: resolve via live_root.

## 2. Who writes to data/ and artifacts/

Writers (all of them share the same files):
1. The 12 loops from the release (daemon_manager.LOOPS has 12 entries: tester, creation, fabric, cost_sensitivity, venue_fees, executor, alerts, regime, cross_asset, fill_capture, kappa_collector, probe_weekly). MEASURED.
2. The nightly and the watcher from the WC (tasks above). MEASURED.
3. Sessions from the WC: scripts/ and tools/ (this moment, MEASURED live: `mc_f102_averaged_trading.py`, `mc_f100_vault_readers.py`, two `pytest` runs, two `safe_commit.py`, plus ~25 xdist workers).
4. The tests, and the release GATE (below).
5. The bridge (charter) writing `data\health\bridge_run.log` (READ, task action).

Counts (MEASURED unless noted):
- scripts/mc_*.py = 282; 216 mention `artifacts`; 111 mention `data/`. tests/test_*.py = 657 files; 339 mention tmp_path/tempfile/mkdtemp; of the 318 that do not, 3 contain direct write calls (test_cl303_census_keys, test_data_profile, test_l_metamorphic). The metamorphic one is explicit: it appends a row to the LIVE `data/health/watcher_cadence.jsonl` and then writes the earlier bytes back (tests/test_l_metamorphic.py:110-127, READ).
- `gate_report.LEGACY_RECORD_WRITERS` = 220 sources (READ docstring: "A backlog of LEADS, not of proven rewriters ... 12 of 22 sampled new members able to write under the folder"); `NON_RECORD_SITES` has 50 gate entries.
- The only test-time write guard is the pytest audit hook in `conftest.py`: it refuses writes under `data/health/` only, computed from the conftest's own location. READ: "Stores outside `data/health/` are not guarded here. A child process a test spawns carries no hook. The loops and the watcher are separate processes."

### Gap G3. The release gate runs the whole test suite INSIDE the candidate release, whose data/ and artifacts/ are the LIVE stores
Evidence: tools/release.py `run_suite(root)` runs `pytest tests/ -n 16` with `cwd=str(root)` where root is the candidate release (READ); the hermetic copy is used only for the simulation gates: tools/release.py `_gate_body` comment: "Run the gates in a HERMETIC export ... never in the candidate: inside the candidate `artifacts/` is a junction onto the live tree, and 143 gates still rewrite their record in place". So the authors saw the problem for gates and not for the ~10k tests. Failure: a test (or any code it calls with a default path) writes the junctioned `data/loop_state`, `data/tester`, `data/forward`, `data/alerts` or `artifacts/` while the live loops are running; the audit hook covers `data/health` only, and from a release its `_LIVE_HEALTH` is the release-side textual path (INFERRED: it would not match a write made through the WC path, e.g. via live_root). Severity: CORRUPT (potential; I did not observe a corrupted store). Evidence it is exercised: the suite ran 3 times in releases (RELEASE.json suite.seconds 440, 602, 788). Fix line: run the suite in the hermetic copy like the gates.

### Gap G4. xdist suites from sessions and the nightly/watcher/loops all write the same stores concurrently
Evidence: process list (MEASURED) above; memory note "7 concurrent suites ran ~25%/hour" is background, not re-measured. Failure: two suites racing on one store/lock produces flaky failures that then enter a release baseline. Severity: MISLEAD (flaky baseline). CORRUPT only where a writer is non-atomic; F98 (b2eace58) removed 71 in-place sites from the loops, but that fix is not in the running release (see G10).

## 3. Schema / version drift

- Versioned fields found: `LABELLER_VERSION = "FILTERED-2"` with `LABELLER_DEPTHS` and `labeller_depth()` that "Refuses an unknown version" (regime_estimator.py:161-170, READ) - the safe pattern. `ROUTE_VERSION = "route-v1"`: rows without a `route` key read UNRECORDED, never guessed (creation_route.py:67-93, READ). `FORM_VERSION = "e-form-1"` (HEAD only, added after 556c49d: `git diff 556c49d HEAD` shows it; loop_background.py HEAD adds `"form": form_record(family)` to judged rows). `PANEL-I2` (cross_asset_panel.py:141-152) with `validate()` refusing a redefined panel.
- MEASURED: creation_route.py exists in 556c49d (`git cat-file -e`), so route-v1 is in the release; FORM_VERSION/creation_form.py (211 new lines) and cost-registry growth are not.
- I did NOT find a pair where HEAD writes a format the frozen release refuses. The readers I checked use `.get`: `grep` finds only two readers of `["form"]`/`get("form")` (scripts/mc_f49_windowed_rho.py:449, mc_f88_creation_form.py:189), both gates, so a release reader never sees the field. So the answer to Q3 is: the drift that exists is on VALUES, not formats, below.

### Gap G5. Registry content drifts, so the same decision day prices differently in the two trees
Evidence (MEASURED): count of markers `version=3 | NON_US_EQUITY_TIERED | US_EQUITY_QUOTE_SPREADS_V2 | minimum_form` in cost_registry.py = 2 at 556c49d vs 9 at HEAD; `git diff --stat 556c49d HEAD -- adaptive_apex/execution` = cost_registry +228 lines, live_kraken_adapter 12, venue_fee_measure 1. CLAUDE.md: CHFSGD/CHFZAR/MXNZAR v3 (2026-10-19), AMD/CHRW spread v2 (2026-10-16), non-US equity tiers are CORRECTIONS restated over old ranges. Concrete pair: the running creation/tester loops (556c49d registry) charge the pre-correction figure that HEAD sessions, gates and the nightly (HEAD registry) already call refuted, and rows written by the loops carry `code_hash`/`release` of the old code. Label: difference MEASURED; "decisions would differ" INFERRED for the specific instruments (the replay at 0f2d6e1 compared 30 bars of paper legs and read UNCHANGED for the legs it covered: RELEASE.json replay.legs, MEASURED, but that replay covers paper-trade bars, not creation-loop cost charges). Severity: CORRUPT a decision (stale cost -> a cell judged on a known-wrong charge) - bounded because nothing live trades.

### Gap G6. Reads in the opposite direction: HEAD code reading release-written data
Evidence: none of the stores gained a required field; absence reads UNRECORDED (route) or "UNBUILT" (form). Severity: none found. (INFERRED safe; I did not run the readers.)

## 4. Rollback

- READ adaptive_apex/governance/release.py:402-427 `rollback`: verifies the previous release folder, appends a history row, swaps `current`/`previous` in releases.json, re-points the `current` junction. It touches no data, no config, no store floors.
- MEASURED: `previous` is null today, so `rollback` raises ReleaseRefused("no previous release to roll back to") right now. There is no way back from 556c49d except building another release.
- Data written by a bad release stays: the junction means the bad release wrote directly into the live stores. The only attribution is the `release` field on rows: `live_root.stamp_row`/`release_id_here` is used by 15 modules (MEASURED grep: alerts/outbox, fill_capture, venue_fee_measure, command_executor, t1_paper, telemetry_store, the 6 loop scripts, ...). The nightly's harness ledger does NOT carry it (G8).
- Store floors (adaptive_apex/governance/store_floor.py): a floor per dedup store kept "OUT of the tree (`live_stores.home`, under git's common directory)", never lowered, refuse restart on SHRUNK/REWRITTEN/DELETED. They detect a rewound store; they do not undo a bad release's appended rows, and the floor files themselves live under the live `.git` - the same directory CL-358 rewrote (G9).
- Data checkpoint tied to a release: none. MEASURED: `grep -n "checkpoint|snapshot" adaptive_apex/governance/release.py tools/release.py` finds nothing. Evidence snapshots (branch evidence/live-stores) are weekly + per addendum and cover only the dedup/evidence stores (live_stores.py).

### Gap G7. No data checkpoint per release and no previous release
Failure: release B writes a new row shape or poisons a dedup store; rollback re-points code only; rows stay; the loop on A's code either misreads them or re-does work. Severity: CORRUPT (for the stores the loops share). Fix line: snapshot the dedup/evidence stores in `adopt`, and keep N-1.

## 5. Promotion: why 151 commits behind, and what the gates really say

Gate history (MEASURED from each RELEASE.json):
| release | gate status | suite (failed/passed) | baseline | notes |
|---|---|---|---|---|
| r20261017-3ced892 | PASS | 38 / 9416 | self | never adopted |
| r20261017-556c49d (CURRENT) | PASS | 41 / 9440 | "self (first release)" | replay NONE; `collected: null` in every stamp; no mc_gates block |
| r20261020-0f2d6e1 | FAIL | 40 / 9861 | 556c49d | 9 new failures; replay RUN, `changed: {}`; mc_gates: 48 failing of 186 selected |
| r20261020-2cda514 | FAIL | 43 / 9769 | 556c49d | 11 new failures; replay RUN, `changed: {}`; no mc block |

Only the first release ever passed, and it passed against itself. The adopted release's own suite exit code is 1 (41 failures) and the gate accepts exit 0 or 1 (tools/release.py `_gate_body`: `suite["exit"] not in (0, 1)`).

### Gap G8-pre. The gate's baseline is 41 standing failures that mostly fail only because a release has no .git
Evidence: 556c49d failed_names are in 24 files (test_done_index, test_change_ordering, test_scenario_changes, test_artifact_records `test_the_census_cut_is_in_this_repository`, test_f58_live_stores, test_claude_md_makes_no_stale_claims...). research/R-CL244-release-model.md:306-312 READ: "29 fail ONLY in a release, all readers of git history or of tree-only files ... a property of the TEST environment". Consequence: any real regression in those ~29-41 tests is invisible forever because it is already in the baseline (G in top-10). Severity: MISLEAD. Fix line: teach those tests `live_root` or run them against the WC.

### Environmental vs real in the two failed releases
- 0f2d6e1 MC gates (MEASURED classification from each result's tail): of 48 failing, 8 TIMEOUT at 900 s; 8 `git ... returned non-zero exit status 128` / `not a git repository` (hermetic export has no .git; e.g. mc_cl240_floor_lock, mc_cl242_sitting_reach, mc_f44, mc_f66, mc_f66b, mc_f88, mc_f98); 3 `EODHD_API_KEY not found` (mc_cost_corrections, mc_joint_signal_replay, _v2: the hermetic copy has no .env); 1 `ModuleNotFoundError: No module named 'adaptive_apex'` (mc_two_log_register); 3 `unrecognized arguments: --run-on` (mc_f69_ghost_identity, mc_loop_stage_noop, and mc_cl199 prints help); the remaining 25 I could NOT classify from the 1500-byte tails (several, e.g. mc_order_races "RED - BLOCKED_FOREVER, DIVERGED", mc_cl88_pool_witness, mc_throttle_reliability, look substantive). The MC reading is absolute ("FAIL when any selected gate reads RED, TIMEOUT or ERROR", release_gates.py:48, :304) - there is no per-gate baseline, so a gate that is RED at the base commit also fails the candidate. I did not run any gate at the base, so "RED at base" is UNKNOWN for all 48.
- Suite new failures: 0f2d6e1: 9 (test_creation_cost_block_as_of x5, test_creation_reads_cost_block, test_f91_session_accountability q16c, test_health_benchmark, test_pending_expiry); 2cda514: the same plus test_addendum_citations..., test_cl132_sitting_ruling_route. Which are real is UNKNOWN to me; the cost-block ones read live data through the junction, so they may be real code/data skew (INFERRED, not tested).
- The saved tails end in `PermissionError ... pytest-current` (a Temp-folder clash, environmental).

### Gap G8. Promotion cannot succeed as built, so fixes pile up
Evidence: rows above. Failure: the money-relevant fixes below are not running. Severity: MISLEAD about what is live; CORRUPT-adjacent for decisions.

Fixes landed since 556c49d that matter to money-path/decisions (git log, subjects, most recent first; none are in the running release):
1. 4c2c6d8d F12 ENSEMBLE-STATION (CL-45, CL-51, CL-326)
2. 421d9e62 + 707dded2 F101 SIZER-OMITS-DEPLOYED-FLAT (CL-346)
3. b2eace58 F98 / CL-336: no standing loop rewrites a store in place any more (71 sites a restart's tree kill could tear)
4. 8ea08f31 F90 / CL-301: paper charges a spot metal its OWN registered cost schedule
5. a9887eef F95 PAPER-FX-NOTIONAL-FREE (CL-332)
6. 375f9191 + db4617f9 F82 non-US equity cost (CL-282, CL-300; fx crosses' USD 2.00 is a floor)
7. 83185644 F97: scorecard workbook retired from the tester (its tearing stalled 14 of 15 forward strategies for five days)
8. 1e09f73f F74 / CL-317: cost blocks keyed by instrument in loop_background
9. afaa89b9 F10 CL-329: creation's fx commission floor = registry minimum
10. 5d1cb86b + 4a9b9c1e F88 / F92: creation loop records the full e-form
11. b9638dcc F14 FX aligned candle; 2c2c6f8e F14 vendor fetch memory and time (CL-10/16/66/72/214)
12. dd25f057 / fb81af0c: the CL-358 poisoning and its repair
Plus UNCOMMITTED working-copy edits to money-path-adjacent modules (git status, MEASURED): adaptive_apex/testing/t1_paper.py (+150 lines, `step_paper_averaged`), testing/intake.py, runtime/kill_trial.py (+133), runtime/durable_replace.py (+228), scripts/loop_background.py, testing/forward_intake.py, forward_holds.py, framework_deployment.py, capital_framework.py, t0_parity.py. A release can only be built from a commit, and the nightly runs these uncommitted bytes today.

### Gap G9-pre (cost of being behind). F98 tearing fix not live
The running release still has the 71 in-place rewrites that F98 (b2eace58) removed; a kill during `ensure`-driven restart can tear a store (the 2026-10-14 incident tore the tester workbook; READ in store_write_census.py header). Severity: CORRUPT (stores torn on kill). Note: restarts now only happen on release adoption, which lowers exposure; a power loss or crash does not.

## 6. The nightly

- Code and place (MEASURED): the task runs `scripts\run_health_checker_nightly.cmd`, which does `cd /d C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod` and runs `scripts\run_health_checker.py` with the pinned 3.14 interpreter, appending to data\health\runner.log. So the nightly runs the WORKING COPY INCLUDING UNCOMMITTED EDITS, while the loops it grades run commit 556c49d. The deploy-gate/`HC.daemon_code` question is what is supposed to bridge that; it compares loops to HEAD.
- Stores read/written: data/health/* (harness_ledger.jsonl 30,595 rows, freeze_board, work orders), the loops' stores (read), data/receipts/chain.jsonl (tracked in git and currently modified).
- Receipts and code identity: MEASURED over all 30,595 rows of data/health/harness_ledger.jsonl: the only keys are checker, component_label, component_no, detail, finding_id, inputs_note, outcome, question_id, run_on, seed. No commit, no release, no code hash, no root. data/receipts/chain.jsonl (15 rows) keys: event, hash, kind, prev_hash, seq, signed, t. Also none.

### Gap G10. Nightly receipts carry no code identity
Failure: a GREEN receipt cannot be tied to the code that produced it or to the release it graded; when the WC has uncommitted edits (83 now) the same question gives different answers from the same HEAD. Severity: MISLEAD. Fix line: stamp `release_id_here()` / HEAD+dirty-hash on every receipt.

### Gap G11. The grader and the graded run different code
Failure: a monitor added at HEAD asserts a property (e.g. "station writes key X") that the frozen loops cannot satisfy; the ledger itself records this: addendum 846 says "Q28 RED (the running release predates the ensemble station's writer)". READ in MILESTONE_LEDGER.md:88504. Severity: MISLEAD (RED that is a version skew, not a fault). It also trains operators to ignore RED.

## 7. Isolation leaks of the CL-358 kind

Facts:
- Call sites that run `git` from Python (MEASURED, files containing a git subprocess invocation pattern): scripts 49, tools 19, tests 31, adaptive_apex 26 (a file can appear once; overlap possible).
- Files that CREATE scratch repos (`init -q` or `commit -q`): 36 (20 in tests/). Of these, only 2 mention any env scrubbing at all (MEASURED).
- The only place that scrubs GIT_DIR is `adaptive_apex/governance/vault_path.py:75` `_GIT_ENV_SCRUB`. `commit_guard.py:109`, `scripts/mc_commit_route.py:101`, `scripts/mc_f21_commit_route.py:116`, `tests/test_commit_guard.py:35`, `tests/test_cl304_vault_route.py:35`, `tests/test_commit_route.py:44` pop only `GIT_INDEX_FILE` (READ). So: 1 scrub site versus 34+ scratch-repo sites that inherit `GIT_DIR`/`GIT_WORK_TREE`.
- Sites that SET GIT_DIR to the live `.git`:
  - scripts/run_health_benchmark.py:69 `_env()`: `env.update(GIT_DIR=os.path.join(REPO, ".git"), GIT_WORK_TREE=work, ...)` - unchanged after the incident (MEASURED: `git status` shows the file not modified; vault CL-358 row still OPEN).
  - scripts/fix_blast.py:63 `_env()`: identical code (READ).
  - tests/test_health_nightly_smoke.py:57: identical; this is a TEST, run by every full suite and by the release gate (READ).
  - scripts/mc_f58_live_stores.py:441 sets GIT_DIR to a scratch git dir and restores it (safe).
  - tests/test_f58_live_stores.py:155-171 deliberately points it at the real git dir to prove the guard (READ).
- Root cause of CL-358, INFERRED but strongly matched: scripts/mc_f21_commit_route.py:99-110 does `git init -q -b main; config user.email t@t; config user.name t; ...; commit -q -m base` with `env = dict(os.environ)` minus GIT_INDEX_FILE, in a temp dir. With GIT_DIR=<live .git> inherited, `git init` reuses the live git dir, the `config` calls rewrite the LIVE .git/config (user t@t) and the commit "base" lands on the live branch - which is exactly the fb81af0 "base" by author `t` (vault open-items.md CL-358 row, READ). I did not find which harness ran in that nightly copy; the identity and message match this and mc_commit_route.py (`user t`, `commit -q -m base`) exactly.
- This was already known: adaptive_apex/governance/live_stores.py:520-530 (READ) records on 2026-10-12 that the smoke test and the benchmark run the nightly "in an ESTATE COPY with GIT_DIR pointed at the REAL .git" and let a copy write a snapshot onto the real evidence branch. It was patched at that site (`is_live_tree`) only.

### Gap G12. 34+ scratch-git writers inherit GIT_DIR; the three launchers set it to the live repo; one scrub site exists
Failure: any of the three launchers (or a user shell with GIT_DIR exported) turns every scratch-repo test into a write against the live repo's config, refs and objects. Severity: CORRUPT (it did, on 2026-10-22: 1,730 tracked files recorded as deleted, 688 added, core.worktree rewritten). CL-358 is still OPEN, and the benchmark, fix_blast and smoke test are unchanged.

### Gap G13. Store floors and the evidence-branch tooling live under `.git`
The floors (`live_stores.home`, git's common dir) and evidence snapshots are exactly what a poisoned `.git` can rewrite; the guard is FAIL-OPEN where git cannot be read (store_floor.py docstring READ: "FAIL-OPEN where git or the floor file cannot be read"). Failure: a poisoned or rewritten `.git` makes the restart guard stop guarding. Severity: CORRUPT (compounding). INFERRED consequence; the fail-open text is READ.

## 8. Live-trading exposure

- MEASURED: no live order has ever been written. data/live/ holds only `execution_delay.json` and an empty `locks/` folder; `data/live/order_events.jsonl` does not exist. daemon_manager.LOOPS contains no order-sending runner (12 entries listed above); `account_lock` is taken "by both order-sending runners", which are run by hand (scripts/run_live_loop.py, run_paper_live_loop.py are named in kill_switch.py:36-38 READ). So today's live-trading exposure is nil; the exposure is what a first live run would inherit.
- Kill switch: `data/kill_switch.json` last written Jun 10 2026 (`{"enabled": true}`), read through a cwd-relative path (G2). Protection: the fail-closed reading (missing file or non-object body -> STOPPED; CLAUDE.md F73) and `KillSwitch.observe` single reader. It is a plain file in the shared `data/`; any process or test with the WC as cwd can write it; no write guard (the conftest hook covers `data/health`).
- Account lock: `data/live/locks/live-<key>.lock` (msvcrt LK_NBLCK) - an OS lock on a file in the shared data; it protects against two runners on the same machine only, and a runner started from the release and one from the WC both lock the same file, which is the desired behaviour (INFERRED, correct).
- Order journal: `data/live/order_events.jsonl` (cwd-relative default, G2). Intent-before-send is in `order_event_log.py` (READ docstring). Not exercised.
- Venue guard / paper store: paper state lives under data/forward and data/tester, written by the release's tester loop (rows stamped `release`), and read/rewritten by WC sessions and gates (`mc_f95_paper_fx_notional.py` is RED in the 0f2d6e1 gate: not classified).
- Credentials: `.env` only in the WC; the release finds it through the stamp. A release run with no WC reachable (or the junction target changed) loses all keys; a hermetic gate copy has none (G14).

### Gap G14. Credentials are single-homed in the WC and absent from every gate environment
Evidence: `ls releases/.../.env` absent; 3 MC gates fail with `EODHD_API_KEY not found` (MEASURED); inventory had to inject the key via `env_carried`. Failure: environmental gate RED trains people to override gates; or a future fix that "copies .env into the release" would put a secret in a non-git folder with no protection. Severity: MISLEAD now.

## 9. Documented design versus code/records

1. R-CL244 says the gate is "ruling 1's gate: the suite inside the release, compared with the last release's" and that mc gates are "owed". Code now has the MC gate (release_gates.py) but it is absolute (no base comparison), and its environment cannot satisfy ~15 of its gates (see 5). Doc and code agree that the suite is in the release; neither flags that this puts live data under the suite (G3).
2. CLAUDE.md (CL-244 standing instruction) says "Once a release is CURRENT, only the manager inside it may start, restart or ensure the loops: the working tree's STANDS DOWN". True of the manager (task wd = releases\current, MEASURED); NOT true of the nightly, watcher, and bridge which keep running the WC (MEASURED tasks), and sessions run mc gates and scripts against the same stores (MEASURED processes).
3. CLAUDE.md CL-244 pointer: "the gate compares a release with the last RELEASE, never with the tree". With `previous = null` and one PASS release, the only baseline is itself.
4. CLAUDE.md standing rule: "Report tests collected alongside tests passed". The gate stamps `collected: null` in all four releases (MEASURED), so a deleted test is undetectable by the gate (passed counts differ: 9440 / 9861 / 9769, never reconciled).
5. live_stores.py (2026-10-12) documents the GIT_DIR hazard and fixes one reader; the same hazard struck at repo level on 2026-10-22 through the unfixed launchers (G12).
6. CL-244 research note says inventories prove loop paths; the saved inventory is for 2b96bbe (hermetic, 180 s, key injected), not the adopted commit (G1).
7. CLAUDE.md claims the standing loops "restart only onto committed code" (deploy gate, 2026-10-16). After the release model the loops restart only on adoption; the deploy_gate protection of the closure no longer governs them, while the nightly (the grader) runs uncommitted bytes. READ+MEASURED (task wd; 83 modified tracked files).

## 10. Top 10 by severity

1. G12 - Any scratch-repo harness inherits GIT_DIR; benchmark, fix_blast and the smoke test (inside every suite and gate) set it to the live .git; 1 scrub site vs 34+ writers; CL-358 still open. Already corrupted the live repo once.
2. G3 - The release gate runs ~10k tests inside the candidate whose data/ and artifacts/ are live stores; the audit hook protects data/health only.
3. G7 - Rollback is code-only: no data checkpoint per release, no previous release now (rollback refuses), floors cannot undo appended rows.
4. G8-pre - The only adopted release's baseline is 41 failing tests (29 fail only for lack of .git); real regressions in those tests are masked forever; stamps record `collected: null`.
5. G8/G9-pre - Promotion cannot pass as built (the MC gate is absolute and its hermetic env has no .git/.env: ~15 of 48 RED are environmental, 8 time out, 25 unclassified); live loops run 151 commits stale, without F98's tear-safe writes, F90/F95/F82 cost fixes, F101 sizer.
6. G5 - Cost registry drift: running loops price from a registry HEAD calls refuted (v1/v2 vs v3 corrections); decisions and the nightly's expectations disagree.
7. G11/G10 - The nightly (WC, uncommitted bytes) grades loops on older code and its 30,595 receipts carry no code identity; RED from version skew is indistinguishable from a fault.
8. G13 - Store floors, evidence snapshots and the restart guard live under `.git` and are fail-open: the same poisoned directory disables the guard.
9. G2 - Kill switch and order journal use cwd-relative paths; a different cwd reads/writes a different file (fail-closed for a missing switch, but a copy's switch is a decoy).
10. G14/G1 - Credentials only in the WC (every gate env lacks them) and no inventory exists for the adopted commit.

Not investigated / limits: I ran no test, gate or loop. I could not classify 25 MC-gate REDs or the 9-11 new suite failures (stamps keep only the last 1500 bytes of output). I did not read data/ stores beyond the listed ones, nor the executor loop (its log last wrote 2026-10-08, MEASURED; whether that is stale or merely quiet is UNKNOWN).
