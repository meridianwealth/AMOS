# R-CL1263: the Loop Manager's starts and launch refusals reach no record, and the page for a loop that stays down cannot say why (F120 / CL-1263), four steps for R-CL1263-1

Session A6, worktree wt-A6, 2026-12-11, base 976394e1. Hand F120-NIGHTLY-OVER-ITS-LIMIT, reopened by amos-assistant
on 2026-12-11 ("Build CL-1263, PROVISIONAL if unruled"). The row was logged from A6's own R12 audit challenge
(2026-12-10), with a dated note by A12 as R09 (2026-12-10).

**Four-step: step 1 of 4**

## 1. Step 1: the claim routed, then every option broken alone on our stores

### 1.0 Route (R4)

**The claim, with its file and quote.** `scripts/daemon_manager.py`, `start()`: `if py is None:` /
`return f"{name}: REFUSED — {_launch_refusal()}"`, a string that `ensure()` passes to `print(start(n))` and nothing
else. And `adaptive_apex/governance/deploy_gate.py`, `record()`: `if last and last.get("action") == d.action and
last.get("fp_disk") == fp_disk:` / `return False`, which drops every START onto the code a loop last started on.

- Step 1 (our own cached data): measured in 1.1.
- Step 2 (the failing thing's own docstring): `record()` says *"Append the decision when it differs from this loop's
  last one (action or the on-disk fingerprint), so a deferral is one row, not 288 a day."* The dedup was written for
  a DEFERRAL, a standing verdict repeated every five minutes. A START is not a standing verdict: it is an act, and a
  second START onto the same code is a second process. The docstring scopes the dedup more narrowly than the code
  applies it. **Step 2 answers the START half.**
- Step 3 (provenance and scope): `_store_guard`'s docstring says a refused loop *"is simply not running, so the P0
  'DAEMON NOT RUNNING' alert already raised for any `LOOPS` member tells a person"*. That page says THAT the loop
  is down, not WHY (`rules.daemons_down`: *"has no live pid after the manager's ensure cycle"*).
- Step 4 (who consumes the value): `deploy_decisions.jsonl` is read by `health/daemon_code.py` `_held_since`
  (walks back over contiguous `DEFER_UNCOMMITTED` / `REFUSE_PREFLIGHT` rows only). `guard_refusals.jsonl` has no
  reader outside `store_floor.py` (grep over `adaptive_apex/` and `scripts/`). Nothing that pages reads either.
- Step 5 (what actually happened): 1.1. **R4 clause (a): two owners disagree, and the disagreement is the finding.**
  The row and A12's note say a store-guard refusal and a store-guard stop are print-only. The code records both
  (`store_floor.record_refusal`, action `start` or `stop-running`), out of tree under git's common directory, and
  the store holds 3 refusals and 24 not-judged rows. That half of the row does not hold. The half that holds is
  the launch refusal and the dropped STARTs, and the gap that both halves share is that no record reaches the page.

### 1.1 Measured (2026-12-11, live tree, read-only; loops on release r20261207-0ba5bb7)

- `data/daemon/deploy_decisions.jsonl`: 648 rows. DEFER_UNCOMMITTED 355, RESTART 115, START 109, RESTART_RELEASE 65,
  START_UNCOMMITTED 2, REFUSE_TAMPERED 1, NOT_JUDGED 1. No row has a launch-refusal kind; none exists.
- **Third boot, 2026-12-10 23:32Z.** All 15 managed loops' `data/daemon/<loop>.pid.json` carry `started_at` between
  2026-12-10T23:32:47 and 23:35:49 (release r20261207-0ba5bb7). `deploy_decisions.jsonl` has **0 rows** between
  2026-12-10T23:00 and 2026-12-11T01:00, and 0 for 2026-12-05 12:30-15:00 and 2026-12-09 23:00 to 2026-12-10 01:00,
  the two boots the row and A12's note name. **3 boots, 45 loop starts, 0 recorded.** The pid file is overwritten
  at each start, so after the next restart the start before it is gone.
- Out-of-tree records (`.git/amos-live-stores/1e8b05291ab5/`): `guard_refusals.jsonl` 3 rows (newest: creation,
  2026-11-18, `bg_progress.jsonl SHRUNK`), `guard_not_judged.jsonl` 24 rows. `data/daemon/ghost_kills.jsonl`
  records ghost decisions (`_record_kill`), as A12's note says.
- The launch refusal (`release_env.launch_python` gives no interpreter, so the release's own environment is absent)
  cannot be counted, because it is never recorded. That is the defect, not a measurement of zero (R4 clause (b)).

### 1.2 The gap (R3)

**Missing:** a record of each act the manager takes on a loop (each START, each refusal to launch), and a page
that names the recorded reason a loop is down. **Today, in its absence:** a refused launch prints to a console the
scheduled task does not keep, and a boot or crash restart leaves only an overwritten pid file. When a loop stays
down, the P0 page says it is down and the person starts the diagnosis from nothing.

### 1.3 Classification

Not money, a venue order, the universe or compliance. No §51 or §46.3 amendment. No append-only rewrite: rows are
added, none changed. No external send beyond the page the estate already sends, which gains a line. **No new
number**: no threshold or window is introduced. Engineering's to build, PROVISIONAL where it chooses between options.

### 1.4 R-CL1263-1, the options, each broken alone

- **O1, record every act.** `deploy_gate.record` always appends an act (START, START_UNCOMMITTED, RESTART,
  RESTART_RELEASE) and keeps its dedup for the standing verdicts it was written for (DEFER_UNCOMMITTED,
  REFUSE_PREFLIGHT, REFUSE_TAMPERED, NOT_JUDGED). `start()` records a new standing verdict, LAUNCH_REFUSED, with the
  refusal's reason. *Break:* volume. The acts are bounded by real process launches: 45 in three boots, plus the
  crash restarts (a crash-looping loop starts at most once per five-minute ensure, 288 a day, and each of those IS
  a launch worth a row). `daemon_code._held_since` walks back over holds only, so a START between holds ends the hold
  where a new process began, which is correct. `tests/test_deploy_gate.py`
  `test_a_deferral_is_recorded_once_not_every_ensure` pins the dedup for a deferral, which O1 keeps. **Holds.**
- **O2, a manager event log of every printed line.** *Break:* about 15 lines per ensure, 288 ensures a day, so
  about 4,300 rows a day, nearly all "running, source unchanged — skipped". It duplicates three records that exist
  (`deploy_decisions.jsonl`, `guard_refusals.jsonl`, `ghost_kills.jsonl`): an existing module it duplicates.
  **Fails.**
- **O3, redirect the scheduled task's console to a file.** *Break:* the task definition is outside the repository
  and changing it is Hussain's act (CL-244 R-CL244-10 made the cutover his GO). The output is prose, not rows, so
  no rule can read it, and it grows without bound inside a frozen release folder or the live tree. **Fails as the
  fix.** It stays available to Hussain as a diagnostic.
- **O4, the page names the cause.** `rules.daemons_down` gains the newest recorded reason for that loop: its
  newest `deploy_decisions` row (LAUNCH_REFUSED, REFUSE_TAMPERED or a hold) and its newest guard refusal. *Break:*
  alone, it can name only what is recorded, and the launch refusal is not. **Fails alone; holds with O1.**

**Leaning: O1 with O4.** O1 makes the act and the refusal readable, and O4 carries the reason to the person the
page already reaches. Step 2 grades the sources on recording each event versus deduplicating it.
