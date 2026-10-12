# CL-167 (F58-TRACKED-LIVE-STORES): which live stores should leave git (proposal, 2026-10-09)

Status: RESEARCH AND PROPOSAL. Nothing in the estate changed. New files only:
`scripts/mc_cl167_live_stores.py` (modes: census, simulate, dispose) and
`artifacts/cl167_2026-10-09/` (census.json, simulation.json,
simulation_summary.txt, dispositions.json). Read-only on everything else. No
daemon was touched, and every git experiment ran in a throwaway repo under the
system temp folder that was deleted afterwards.

Ruling owed (the CL-167 row's ruling cell reads YES): **which EVIDENCE stores
leave git.** Everything below is the evidence for that ruling. None of it
resolves the ruling.

---

## 1. Census (measured 2026-10-09 on this tree; HEAD at measurement in census.json)

- **604 files under `data/` are tracked.** 100 differ from HEAD right now. The
  row measured 45 on 2026-10-08; the extra are the M/S/R stores the nightly
  rewrote since. 2 files under `data/` are untracked:
  `data/loop_state/bg_trusted_prefix.json` and today's dated universe file.
- `.gitignore` already removes these from git under `data/`: `data/cache/`,
  `data/live/locks/`, the F52 executor nonce journal and fault log, the
  `data/runs/*.tmp` files, `data/governance/register_snapshots/`,
  `data/governance/fold_claims/`, the two CL-131 regime call stores, and
  `*.jsonl.lock`. **Precedent exists five times over: live state goes out of
  git, one store at a time.** CL-131's comment gives the reason: *"committing
  them means committing a moving file."*
- `data/` reaches git by ACCIDENT, not by design. Sessions sweep it into their
  commits. The "WIP: epitaxy pre-switch" commit 346b10c carried 332 `data/`
  paths. So HEAD's copy of a store is whatever state it happened to be in at
  some session's commit, not a dated record.

### Census by class (rules in `dispose`; one file was unclassified and was placed by reading it)

| class | files | MB | changing now | uncommitted rows | proposed |
|---|---|---|---|---|---|
| F fixture (plants, backtests, specifications, …) | 366 | 31.7 | 0 | 0 | keep tracked |
| W write-once (pre-registrations, signoff, goal contract, dossiers, dated universes, mc_*.json, conviction register) | 87 | 13.4 | 0 | 0 | keep tracked; commit on creation |
| D dedup/progress memory that is ALSO evidence | 22 | 158.1 | 11 | 16,650 | live out, snapshot in — **RULING** |
| E append-only evidence ledger | 37 | 121.2 | 21 | 6,689 | live out, snapshot in — **RULING** |
| M learned / baseline / checker memory | 31 | 10.0 | 23 | – | leave git |
| S derived report (rewritten whole) | 26 | 1.9 | 22 | – | leave git; cited copy travels (two are "the record" — see §6) |
| L log | 16 | 4.5 | 9 | 3,284 | leave git; cited excerpt to artifacts/ |
| R runtime (pid, heartbeat, offset, watcher state) | 16 | 0.01 | 14 | – | leave git |
| K control (kill switch, live state, sim kill switch) | 3 | 0.0 | 0 | – | leave git — **FLAGGED** |

### The live stores that matter (writer = the standing process; rate is rows/day over 30 days)

| store | writer | evidence? (L ledger / C CLAUDE.md / T tests / H health pkg, citation counts) | dedup? | churn |
|---|---|---|---|---|
| loop_state/bg_progress.jsonl | creation daemon (`progress_done()` reads it to skip cells) | L35 T24 | **YES: a rewind re-runs sweep cells** | 6,699/d, +14,884 uncommitted |
| trials/kc4_pool.jsonl | creation daemon (trial registry) | L16 T18 H15 | **YES, statistically: a rewind drops trials, so the count the deflation rests on goes DOWN** | 3,553/d, 99 MB |
| loop_state/bg_failures.jsonl | creation | L21 T17 | `_prior_cell_reads` counts holdout reads from it; a rewind undercounts reads | 125/d, 11.9 MB |
| loop_state/bg_passes.jsonl | creation | ledger | same | quiet |
| trials/holdout_reservations.jsonl | creation/tester | – | **YES: a reserved holdout can be re-read** | quiet |
| prospecting/fabric_ledger.jsonl | fabric daemon | L6 T34 H10 | – | 1,563/d, 41 MB |
| tester/telemetry.jsonl | tester daemon | L23 C2 T67 H16 | – | 668/d |
| tester/t1_state.jsonl | tester | L16 T13 | forward state, read by forward_judge / g3 | 333/d |
| tester/loop_progress.jsonl, prospecting/loop_progress.jsonl | tester, fabric | L7/L6 | progress | ~27/d |
| forward/processed.jsonl | tester (decay monitor) | – | **YES: run_decay_monitor dedup** | 9/d |
| runs/runs.jsonl | executor | **CLAUDE.md C1: "the record"** | YES, now backed by F52's journal | quiet |
| alerts/outbox.jsonl | alerts daemon | L2 C1 | **YES: per-key send/repeat/ACK fold; a rewind re-sends to the phone and LOSES the operator's acks** | 109/d |
| health/work_orders.jsonl | health nightly | L11 T22 | admission dedup (F55) | 54/d |
| health/harness_ledger.jsonl | health nightly/watcher | L12 T20 H13 | – | 614/d |
| health/closure_chain.jsonl, findings.jsonl | health | L8/L8 | closure state | ~25/d |
| compliance/screening_register.jsonl | screens | – | "screened once, not once per strategy" | quiet |

Writer attribution: the 9 `daemon_manager.LOOPS` scripts plus the two
scheduled health entries (`run_health_checker.py` for the nightly,
`run_health_watcher.py` every 5 minutes), resolved through
`loop_stages.closure_files`, then confirmed by reading the code for every row
above. The closure method alone over-attributes, because the executor's
closure names nearly everything. Treat `named_by_groups` in census.json as
"could write it", not as the writer.

## 2. Settled rulings and existing tooling (checked, so nothing below re-asks)

- **F52 / addendum 660:** protected the EXECUTOR only, with a nonce journal
  outside git. It says in so many words: *"`runs.jsonl` stays TRACKED: it is
  the record (CLAUDE.md's C1 pointer), and untracking it is CL-167's ruling,
  not this build's."* It also records that `git clean -x` would delete the
  journal.
- **CL-131 / addenda 626 and 633:** Hussain RULED the two regime stores under
  `data/`, still ignored. Rejected: widening the census to `artifacts/`.
  Addendum 626 §7 had already said that moving a gitignored append-only store
  "changes where the estate's evidence lives". That is the same class of
  question as this ruling.
- **2026-10-03 incident (addendum 525 §5):** a `git stash` failed halfway on
  held files and left 59 stores at HEAD (kc4 pool 161,168 → 88,688; harness
  18,643 → 6,407). Memory rule since then: never run a whole-tree git
  operation in this tree.
- **No ruling found on untracking `data/`** by searching the ledger for
  gitignore, untrack, git rm --cached and CL-167. The only CL-167 lines are
  the logging ones.
- **Existing detector:** `AppendOnlyMonitor` (`health/checkers/architecture.py`)
  watches 5 ledgers by prefix hash. Its baseline
  `data/health/append_only_snapshots.json` is ITSELF TRACKED. **Measured on
  HEAD's blobs:** for all four machine stores it watches (harness_ledger,
  fabric_ledger, telemetry, kc4_pool), HEAD's snapshot is a valid prefix of
  HEAD's store. A whole-tree rewind therefore takes the baseline back with the
  stores, and the next nightly reads **GREEN**. The detector cannot see the
  hazard it would have to catch. The prefix rule is also why
  `append_only_changes.jsonl` holds no machine-store RED from 2026-10-03.
- `capability_inventory --check` returned only the F52 pair for "rewind",
  "safe_commit" and two gates for "stash", and nothing that snapshots live
  stores. There is no snapshot committer to reuse. **Duplication risk: none.**

## 3. Research (graded)

- **A (primary, mechanism): git documentation, git-stash.** Plain stash
  *"reverts the working directory to match the HEAD commit"* (tracked files
  only). `-u` also stashes and cleans untracked files but NOT ignored ones.
  `-a/--all`: *"All ignored and untracked files are also stashed and then
  cleaned up with git clean."* So ignoring a store protects it from stash,
  checkout, reset and branch switch, and NOT from `stash --all` or
  `clean -x`. The break test reproduces exactly this.
- **B (practitioner canon, widely adopted): 12-factor, factor VI Processes.**
  *"Any data that needs to persist must be stored in a stateful backing
  service"*; the process filesystem is *"a brief, single-transaction cache"*.
  Factor IV treats a datastore as an attached resource. Option (d) is the
  pure form. The canon argues for state OUTSIDE the deploy artefact, which a
  git working tree is.
- **B (practice): DVC and git-annex.** Data lives in a content-addressed
  cache. Git commits only a pointer carrying the hash, so *"every Git commit …
  has a verifiable, hash-linked record of exactly which version of the data
  was in use"* without the repo growing by the data. This is option (a)'s
  snapshot with git as the content-addressed store.
- **B+ (textbook): Kleppmann, DDIA ch. 11; Fowler, event sourcing with
  snapshots.** The append-only log is the source of truth. Snapshots are
  periodic, immutable copies. A snapshot is never the live writer.
- **A (already graded in the estate, `citation_check.path_states`): Klein et
  al. 2014; Zittrain et al. 2014 on reference rot.** A citation survives only
  where every reader can reach the cited material. An IGNORED file is "in no
  clone, ever". **This is the counter-argument.** Untracking an evidence store
  without a snapshot route breaks every ledger citation to it for any clone or
  worktree. A pointer or snapshot is required, not optional.
- Not fetched this session, from knowledge: Helland's idempotency (already
  cited in `executor_record.py`). Agreement: the A, B and B+ sources agree
  that the live writer belongs outside version control and the record belongs
  in an immutable snapshot. The reference-rot source disagrees only with
  untracking WITHOUT that snapshot.

## 4. Break test (throwaway repos; seeded, seed 167; 3 reps per cell, 6 for the detector ablation)

A simulated daemon reads a DEDUP store (job ids done), does the next job, and
appends to the dedup store and an evidence log every ~10 ms, while a
whole-tree git operation runs. Measured: evidence rows lost by the operation,
jobs EXECUTED TWICE (re-run work), whether a detector fired, and the rows a
fresh clone can see. Totals over 3 runs (≈55-60 live rows per run, 20 of them
committed):

| option | stash | checkout -- . | reset --hard | branch switch (WIP-commit then checkout) | stash --all | clean -x |
|---|---|---|---|---|---|---|
| status quo (tracked) | lost 91, re-run 90 | 99 / 77 | 115 / 80 (1 half-reset) | **refused 3/3** (dirty file) | 104 / 85 | 0 / 0 |
| (b) tracked + detector OUTSIDE git | 99 / 87, **detected 3/3** | 105 / 82, 3/3 | 105 / 85, 3/3 | refused 3/3 | 104 / 86, 3/3 | 0 |
| (b) detector baseline TRACKED (the estate's monitor) | 199 / 172 (6 runs), **detected 0/6** | 207 / 145, 1/6 (and that run was a half-failed checkout) | 200 / 171, **0/6** | – | – | – |
| (a) untrack + snapshot commits | **0 / 0** | 0 / 0 | 0 / 0 | 0 / 0 | **lost ALL (184), re-run** | **lost ALL (200), re-run** |
| (c) split (dedup out; evidence path written only by a committer) | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | lost all (189) | lost all (203) |
| (d) live stores outside the tree | **0 everywhere** | 0 | 0 | 0 | 0 | 0 |

Fresh-clone evidence: status quo and (b) let a clone see only the 20 committed
rows per run. (a), (c) and (d) let it see the last snapshot (~55 rows).

Findings from the break test:
1. **Detection does not prevent re-run work.** (b) caught every rewind when
   its baseline was outside git, but the jobs ran twice all the same.
2. **A detector whose baseline is tracked is blind.** 0 of 12 clean rewinds
   were caught. The real estate's `AppendOnlyMonitor` is in exactly this
   position (§2, measured on HEAD's own blobs).
3. **Ignoring a store converts "rewind" into "survives" for stash, checkout,
   reset and switch, and into "deleted outright" for `stash --all` and
   `clean -x`.** Deletion is worse than a rewind for a dedup memory: the
   simulated re-runs were bounded by the window, but a real loop re-runs from
   zero. So (a) and (c) need a residual guard: a detector whose baseline is
   outside the tree, plus the memory rule extended to name `-a` and `-x`.
4. **Windows half-failures reproduced.** `reset --hard` and `checkout -- .`
   failed mid-way with *"unable to create file data/…: File exists"* while the
   daemon appended. The tree was left half-reset, which is the 2026-10-03
   shape. They only ever happen to tracked files.
5. **Branch switch.** With a daemon appending, git refused the switch because
   the file was dirty. Checked by hand while idle in a throwaway repo, the
   switch to a branch without `data/` DELETED the tracked stores. On this
   tree, `master` (2026-08-20) has none of kc4_pool, bg_progress, runs,
   telemetry, harness_ledger or t1_state. A switch to master while the daemons
   are idle deletes them, and the daemons then restart their memories from
   empty. This is a hazard the row does not name.

Per-store effects found by reading the code. These were NOT executed (no
daemons, by instruction):
- `data/daemon/*.pid.json` rewound means the pid in the file is dead. On the
  next 5-minute `ensure`, `clear_unmanaged()` KILLS the real daemon as a ghost
  and starts a fresh one (`daemon_manager.start` and `_unmanaged`). So a
  rewind restarts all nine daemons, killing them mid-cycle.
- `data/kill_switch.json` rewound means a tripped switch (`enabled: false`,
  uncommitted) reads `enabled: true` again: **the rewind UN-TRIPS the kill
  switch.** A deleted file (branch switch) reads
  `MISSING_FILE_DEFAULT_ENABLED` (`runtime/kill_switch.py`), which is the
  same outcome. `data/live_state.json` rewound means the live lifecycle
  forgets an open entry order.
- `kc4_pool.jsonl`, `bg_failures.jsonl` and `holdout_reservations.jsonl`
  rewound means the multiple-testing count and the record of holdout reads go
  DOWN silently. A later judgement is deflated against fewer trials than were
  run. This is a statistical-integrity loss, not just a re-run.
- `alerts/outbox.jsonl` rewound means acks and sends are forgotten, alerts are
  re-sent, and the operator's acknowledgements are lost from the record.
- `alerts/updates_offset.json` rewound: Telegram has already confirmed the
  updates, so this is probably harmless. Not verified.

## 5. Option comparison

| | rows lost (stash/checkout/reset/switch) | re-run work | evidence a clone sees | code/test churn | health estate | stager (CL-148) | residual |
|---|---|---|---|---|---|---|---|
| status quo | all uncommitted | yes | arbitrary commit-time copy | none | monitor blind | unchanged | everything |
| (a) untrack all live + snapshot | 0 | 0 | the snapshot | `.gitignore` + one `git rm --cached` act; **0 code paths change** (stores stay at their paths) | store_liveness walks the disk, so unchanged; `AppendOnlyMonitor` unchanged, now with nothing to rewind its baseline | an ignored cited file is NOT refused (ledger_stage.py L154-160), so citations go silent without a snapshot route: needs one rule | `stash --all`, `clean -x` |
| (b) keep tracked + detector | all | yes | arbitrary | small | adds a check; existing monitor must move its baseline out of git | unchanged | everything except "silent" |
| (c) split | 0 for the live half | 0 | committer copy at the SAME path | **every writer of an evidence store must change its write path** (dozens of modules) | census sees both halves | unchanged | `-a`, `-x` |
| (d) outside the tree | 0, even for `-a` and `-x` | 0 | the snapshot | **315 code files and 66 test files name `data/...` paths**; 19 CLAUDE.md pointers; needs a state-root setting threaded through everything | store_liveness and loop_stages hard-code `data/` | as (a) | data on one machine only, same as today |

Tests: no CI exists (no `.github/workflows`). 48 live stores are named by path
in 87 test files (an upper bound from name matching). On THIS tree they keep
reading the on-disk files under (a), and the files are not moved. In a
worktree (`.claude/worktrees/m0-ledger`, the Sharia task tree) the untracked
stores would be absent, and tests that read real stores would fail or skip.
That is arguably correct, since today a worktree silently reads stale HEAD
copies.

Snapshot cost (measured): D+E grow ~8.9 MB/day raw. Committing successive
same-path versions of kc4_pool into a throwaway repo cost +4 KB for +56 KB of
rows (deltified) and +2.4 MB for +0.86 MB (plain gc, not deltified). Expect
somewhere from a few hundred KB to ~10 MB a day packed, depending on gc. A
weekly cadence or `gc --aggressive` keeps the low end.

## 6. Recommended per-store disposition (engineering's view; the D/E/K lines are Hussain's)

1. **R runtime (16), M memory (31), L logs (16), S derived (26): leave git.**
   None is a record. Each is either rebuilt or a learned/process state that a
   rewind corrupts. Two exceptions, raised rather than resolved:
   `tester/strategy_metrics.json` is "the record" by a CLAUDE.md pointer
   (metric gate), and `tester/t2_status.json` is named by the evidence-sizing
   pointer. Treat both like E (snapshot), not like S.
   Logs: `runs/executor_run.log` and `health/runner.log` have been cited as
   evidence (CL-153). When a log is cited, the excerpt is copied into
   `artifacts/` with the addendum, which is the existing `artifacts/_*.log`
   precedent.
2. **K control (kill_switch.json, live_state.json, sim_kill_switch.json):
   leave git.** A version-controlled kill switch can be un-tripped by any
   session's rewind or branch switch. FLAGGED: this is on the money path. The
   missing-file default of `enabled: True` is a separate question for the
   runtime owner and is not decided here.
3. **D dedup+evidence (22) and E evidence ledgers (37): the live file leaves
   git, at its current path (no code change), and the record continues as
   SNAPSHOTS.** Preferred mechanism: a committer writes a content-addressed
   snapshot onto a dedicated evidence ref by git plumbing (`hash-object -w`,
   `mktree`, `commit-tree`, `update-ref`). It never touches the working tree
   or the shared index, so it cannot collide with concurrent sessions (the
   CL-103 and safe_commit lessons). The stager and citation route then accept
   an `evidence@<sha>:data/…` reference, or the committer runs at each
   addendum. A weekly (or per-addendum) cadence meets the cost above.
4. **W write-once (87) and F fixtures (366): stay tracked.** Git is the right
   tool for an immutable, timestamped record. Pre-registrations especially
   must stay in git, because their commit time IS the evidence.
5. **Residual guard (needed under every option):** move
   `AppendOnlyMonitor`'s baseline (`append_only_snapshots.json`,
   `append_only_prev/`) OUT of git, and extend it from 5 stores to the D and E
   classes. That detects the residual `stash --all` and `clean -x` deletions,
   and the rewinds that happen until the ruling lands. Extend the memory rule
   to name `stash -a/--all`, `clean -x` and branch switches.

Option (d) is the cleanest on loss and the most expensive by two orders of
magnitude in churn. It can come later behind a state-root setting, and (a)
does not block it.

## 7. The question for Hussain, in plain language

> Today git keeps a copy of about 60 live record files (the trial pool, the
> creation-loop progress, the run-room record, the health ledgers, the
> telemetry). Any session that runs a whole-tree undo in this folder winds
> those files back while the loops keep writing. Work then gets done twice,
> trials go uncounted, and the run-room record loses rows. It happened on
> 2026-10-03.
> **Do you agree that these live record files stop being tracked by git, and
> that their history is kept instead by a dated, hashed snapshot that a
> committer writes to a separate evidence branch (weekly and at each
> addendum)?** If yes, the ledger's citations point at the snapshot. If no,
> the alternative is detection only: we would know when it happened, but the
> work would still be redone.
> Separately, a yes or no on the kill switch and the live-order state leaving
> git, so that no undo can un-trip a tripped kill switch.

## 8. Honest limits

- The break test uses one simulated daemon with a fast tick (10 ms). Rows
  lost scale with uncommitted volume, not with the tick. Three reps per cell
  are enough to show the qualitative split (0 vs. all) and not enough for
  rates. The Windows half-reset rate was not measured.
- The D/E/M/S classification is rule-based by name, then read in code for the
  ~20 stores in §1's table only. The other ~40 D/E members were classified by
  name and append shape. A wrong class costs one line in `.gitignore`.
- The kill-switch, pid-file and outbox consequences are from reading the
  code; none was executed. The pid-file path assumes the next `ensure` runs
  before the daemon rewrites its own pid file. The daemon writes it only at
  start, so this is likely.
- Snapshot pack cost was measured on 4 revisions of one store.
- Citation counts are substring counts (a basename of 12 characters or more
  is counted in the ledger and CLAUDE.md), so they are indicative.
- Web sources: git-stash and 12-factor were fetched this session. DVC came
  from a search summary. Kleppmann, Fowler, Klein and Zittrain are from
  knowledge, not re-read.
- I did not check whether any reader treats a MISSING store differently from
  an empty one beyond the kill switch. That matters after `clean -x` under (a).
