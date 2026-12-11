# R-CL1263: the Loop Manager's starts and launch refusals reach no record, and the page for a loop that stays down cannot say why (F120 / CL-1263), four steps for R-CL1263-1

Session A6, worktree wt-A6, 2026-12-11, base 976394e1. Hand F120-NIGHTLY-OVER-ITS-LIMIT, reopened by amos-assistant
on 2026-12-11 ("Build CL-1263, PROVISIONAL if unruled"). The row was logged from A6's own R12 audit challenge
(2026-12-10), with a dated note by A12 as R09 (2026-12-10).

**Four-step: step 1 of 4**

**Four-step: step 2 of 4**

**Four-step: step 3 of 4**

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

## 2. Step 2: the sources at each break, graded, and the stores re-read

The sources were fetched by a research leg on 2026-12-11. WebFetch renders a page through a summariser, so each
quote is the fetch's rendering of the page. NIST SP 800-92 and the csrc pages of SP 800-53 did not fetch (503, and
the PDF came back as binary), so neither is cited. SP 800-53 AU-3 is cited from a mirror and marked as such.

| Grade | # | Source | Read | Grade detail | Quote (verbatim, as fetched) | Bears on |
|---|---|---|---|---|---|---|
| A | S1 | NIST SP 800-53 Rev. 5, AU-3 "Content of Audit Records" (https://csf.tools/reference/nist-sp-800-53/r5/au/au-3/) | control text, from a mirror | A as an official federal standard; not a measurement; secondary copy | *"Ensure that audit records contain information that establishes the following: What type of event occurred; When the event occurred; Where the event occurred; Source of the event; Outcome of the event"* | What a row must carry (O1's row: action, at, loop, release, reason). It says what a record contains, not which events (AU-2, not fetched) |
| B | S2 | OWASP Logging Cheat Sheet (https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html) | page | B-equivalent: a community standard, not peer-reviewed; OWASP sells nothing | *"Application and related systems start-ups and shut-downs, and logging initialization (starting, stopping or pausing)"*; *"It is important not to log too much, or too little."* | For O1 (a start is an event to log), and the other way on volume (against O2) |
| B | S3 | supervisord, "Logging" (https://supervisord.org/logging.html) | page | B: the tool's own specification; open source, sells nothing | *"INFO spawned: 'listener_00' with pid 27349"*; *"INFO exited: listener_00 (exit status 2; not expected)"* | An established supervisor writes one line per spawn and per exit with its cause, no dedup seen, and keeps the child's console in a SEPARATE channel (O1, and O3 as a different channel) |
| B | S4 | rsyslog, "$RepeatedMsgReduction" (https://docs.rsyslog.com/doc/configuration/action/rsconf1_repeatedmsgreduction.html) | page | B: Adiscon sells rsyslog support | *"many people, including the rsyslog authors, consider this to be a misfeature."*; *"most log analysis tools need to see the repeated messages, they can't handle the 'last message repeated' format."* | Against deduplicating repeated EVENTS: even a counted collapse loses what readers need. Our dedup keeps no count at all |
| B | S5 | systemd, journald.conf(5) (https://www.freedesktop.org/software/systemd/man/latest/journald.conf.html) | page | B: the tool's own specification; open source | *"A message about the number of dropped messages is generated."* | Where suppression is needed for volume, the drop is itself recorded. Our dedup drops silently |
| B | S6 | Microsoft Learn, "schtasks create" (https://learn.microsoft.com/en-us/windows-server/administration/windows-commands/schtasks-create) | page | B: Microsoft sells Windows | *"Users can't see or interact with programs or tasks run with system permissions."* | Confirms the console the Loop Manager prints to has no viewer (the row's premise) |

**The other way.** S2 warns against logging too much and against *"alarm fog"*. It is the case against O2, which
would write about 4,300 rows a day of "skipped". It does not argue against O1, whose rows are bounded by real
launches. No fetched source argues that a redirected console should replace a discrete event record.

### 2.1 The stores, re-read

- Volume O1 would add, derived from data: the starts that the dedup dropped are at least the 45 boot starts of 1.1
  over 6 days. Every other START, RESTART and RESTART_RELEASE is already written (289 rows in 648), because the
  dedup only drops a repeat of the same action on the same fingerprint. O1 adds, at most, one row per real launch.
- `daemon_code._held_since` re-read on 976394e1: it starts from the loop's newest row and returns None unless that
  row is a hold. A recorded START after a hold is correct there: the held process was replaced.

## 3. Step 3: the options refined, and the recommendation

### 3.1 R-CL1263-1: RECOMMEND O1 with O4 (PROVISIONAL, self-resolved, routed to amos-assistant)

- **(a) Every act is a row.** `deploy_gate.ACTS = (START, START_UNCOMMITTED, RESTART, RESTART_RELEASE)`.
  `record()` appends an act always. It keeps its dedup (same action and same on-disk fingerprint as the loop's last
  row) for the standing verdicts only, which is the scope its own docstring gives it (1.0 step 2).
- **(b) The launch refusal is a row.** `deploy_gate.LAUNCH_REFUSED`, a standing verdict, deduplicated like a
  deferral. `daemon_manager.start()` records it with the refusal's reason in `note`, and `release` and `root` in the
  row, before it returns the refusal line. A refusal that cannot be recorded is printed and never raises (the
  manager's existing fail-open shape for its recorders).
- **(c) The down page names the cause.** `rules.daemons_down(daemon_alive, root=None)`. For each loop it pages, it
  adds one line: the loop's newest `deploy_decisions` row when that row is not an act (LAUNCH_REFUSED,
  REFUSE_TAMPERED, REFUSE_PREFLIGHT, DEFER_UNCOMMITTED or NOT_JUDGED), and the loop's newest guard refusal
  (`store_floor` REFUSALS) when it is dated on or after the loop's newest recorded act. If neither applies, the line
  says that no recorded refusal names a cause, so the person knows the record was read. The page key stays
  `daemon:<name>`, so the queue's repeat and acknowledgement are unchanged. A record that cannot be read gives a
  diagnostic and never suppresses the page.

**What the mechanism does that the check does not require (R3).** The row asks for the refusal to be kept. This
also keeps every boot and crash restart, with its release, so "which code did each loop come back on, and when"
can be answered from a record after the pid file has been overwritten. And it carries the cause to the page that
already reaches a person, which the row names as the consumer (W08.05) but does not ask to be built.

**What stays open, stated.** The scheduled task still has no redirect, so a line the manager prints and does not
record (the per-loop "skipped" lines and the not-judged notices, which `guard_not_judged.jsonl` already records)
is still lost. That is by choice: O3 is Hussain's act, and O2 fails. The guard refusal store lives under git's
common directory, and a root that is not a git tree cannot resolve it. There, the page says the guard record was
unreadable.

### 3.2 The seven break-test items, against the recommendation

- **Reused holdout, hindsight labels, small N per cell:** no statistical judgement is made. The replay in step 4 is
  exact over the real decision record and planted worlds.
- **Uncounted trials:** none. No figure is tuned.
- **Cost differences:** none. No cost figure is touched.
- **A settled ruling it re-opens:** CL-244's ruling (addendum 717) made the deferral one row, *"not 288 a day"*.
  The recommendation keeps that for every standing verdict. CL-540's DAEMON_PAGE_AFTER_S = 660 is untouched; the
  page gains a line, not a new trigger. CL-1264 (recovery A0, F203) is a different row and is not touched.
- **An existing module it duplicates:** none. It extends `deploy_gate.record` and `rules.daemons_down`, and reads
  `store_floor`'s refusals through `store_floor` (O2's duplication is why O2 fails).

## 4. Step 4: pre-registration (committed before the gate script and before any code)

**Simulation leg:** scripts/mc_cl1263_manager_acts.py

The gate is committed ALONE after this section and before any build code or scored run. Fixed seeds 20261211 and
1263; one fresh seed at run time, named in the results. Every invariant is exact: one missing act row, one
duplicated standing verdict, or one page that drops or invents a cause is the defect itself, so no tolerance is
meaningful.

**The interfaces the build will expose, named now so the gate is written against them:**
- `deploy_gate.ACTS = (START, START_UNCOMMITTED, RESTART, RESTART_RELEASE)` and `deploy_gate.LAUNCH_REFUSED =
  "LAUNCH_REFUSED"`. `deploy_gate.record(root, d, ...)` appends when `d.action in ACTS`; otherwise it appends when
  the loop's last row differs in `action` or `fp_disk`, as today. The row shape is unchanged.
- `daemon_manager._record_launch_refusal(name, reason)`, called by `start()` before it returns the refusal line;
  the row carries `note` = the reason, `release` and `root`.
- `store_floor.refusal_rows(repo, root=None) -> list[dict]`, the reader of `guard_refusals.jsonl`, shaped like
  `not_judged_rows`.
- `rules.down_cause(root, name, *, guard_rows=None) -> str`, and `rules.daemons_down(daemon_alive, root=None)`, which
  adds `down_cause`'s line to each page when `root` is given. The key stays `daemon:<name>`. `rules.evaluate` passes
  its root.

**The invariants.**
- **G1, the real record replayed.** The live `data/daemon/deploy_decisions.jsonl` (read-only), replayed row by row
  in file order through the built `record()` into a throwaway root. PREDICTED: 648 rows in and 648 out, as of
  2026-12-11 13:15Z. The count at run time is read and reported: every row of the file passed the old dedup, and the
  new rule keeps every row the old one kept, so in = out at any count.
- **G2, planted sequences.** 200 worlds per seed: 1 to 15 loops, 5 to 80 events per loop, interleaved. Each event
  is an act or a standing verdict (DEFER_UNCOMMITTED, REFUSE_PREFLIGHT, REFUSE_TAMPERED, NOT_JUDGED,
  LAUNCH_REFUSED), drawn on 1 to 4 fingerprints, with repeats. TRUTH: every act is a row, and a standing verdict is
  a row when it differs in action or `fp_disk` from that loop's previous ROW. The built `record()` equals TRUTH
  exactly in every world.
- **G3, the gate's own plants**, each of which must differ from TRUTH in at least one world per seed:
  - (a) the old rule (acts deduplicated too);
  - (b) no dedup at all;
  - (c) LAUNCH_REFUSED treated as an act.
- **G4, a planted boot.** 15 loops, each with a last row START on fingerprint f, each STARTed again on f: 15 new rows
  (the old rule: 0).
- **G5, the page.** In planted roots:
  - (i) a down loop whose newest row is LAUNCH_REFUSED after a START: the page carries a line with the refusal's
    reason;
  - (ii) a down loop whose newest row is a START, with no guard refusal: the line says that no recorded refusal
    names a cause;
  - (iii) a guard refusal dated before the loop's newest act is not named, and one dated on or after it is;
  - (iv) a loop that is up gives no candidate;
  - (v) an unreadable decisions file still pages, with a diagnostic;
  - (vi) every key is `daemon:<name>`.

**Plants and twins in the test file** (`tests/test_cl1263_manager_acts_recorded.py`). Each plant is RED on HEAD
before the build.
- P1: a second START onto the same fingerprint is a second row. TWIN: a second identical DEFER_UNCOMMITTED is not.
- P2: `start()` with no launch interpreter records LAUNCH_REFUSED with the reason. TWIN: a repeated LAUNCH_REFUSED on
  the same fingerprint is one row.
- P3: `daemons_down` with a root names the LAUNCH_REFUSED reason. TWIN: a loop whose newest row is an act gets the
  "no recorded refusal" line, and a loop that is up gets no page.

## 5. Step 4c: results, against the pre-registration at 63fa5258

The gate `scripts/mc_cl1263_manager_acts.py` was committed ALONE at e8e8ccdb and is unchanged since. It ran on the
build to its record with the fresh seed 51263: `artifacts/mc_cl1263_manager_acts/run_2026-12-11.json`, **verdict
GREEN**, seeds [20261211, 1263, 51263], 0 failures.

- **G1.** The live record replayed: 648 rows in, 648 out, in the same order (the predicted 648; the count did not
  move).
- **G2.** 200 planted worlds per seed: the built `record()` equals TRUTH in every world (0 mismatches on each seed).
- **G3.** Each plant differs from TRUTH. Worlds differing per seed (20261211 / 1263 / 51263): acts deduplicated
  193 / 188 / 187; no dedup 192 / 189 / 191; LAUNCH_REFUSED as an act 151 / 145 / 140.
- **G4.** A planted boot of 15 loops onto unchanged code adds 15 rows (the old rule: 0).
- **G5.** All six page cases hold: the LAUNCH_REFUSED reason named; the "no recorded refusal" line; a guard refusal
  named only on or after the newest act; an up loop not paged; an unreadable record still pages, with a diagnostic;
  every key `daemon:<name>`.

**Gate run on HEAD before the build: not run to the end.** Its file-backed G2 is slow, and on HEAD G5 would raise
(`daemons_down` takes no `root` there). The plants were shown RED on HEAD by the test file instead (below).

**Plants and twins** (`tests/test_cl1263_manager_acts_recorded.py`, 9 tests). On an export of HEAD 7248aa83's
tree (`git archive`), 7 failed, including every plant (P1, P2, P3). The 2 that passed are the deferral twin and
the page without a root, both of which are correct on HEAD. On the build, 9 passed. With `tests/test_deploy_gate.py`: 21
collected, 21 passed.

**Focused** (`tools/suite_time.py focused --scanners --run`, 116 files, with the loop and store-write censuses):
1882 collected, 1864 passed, 2 skipped, 10 failed, 6 errors. All 16 reds came from git harness fixtures. The 11
files carrying them were rerun alone: 264 collected, 263 passed, 1 error. Every one of the 16 passed alone. The one
error is a different test in `test_cl907_import_check_blind_spot.py`, where git said *"unable to write file
.git/objects/...: Permission denied"*, the shared `.git/objects` denial already with Hussain (ENV). The live lane
did not run, for the same reason: its snapshot's `git add` was refused with Permission denied. Output:
`research/data/R-CL1263/focused_build.txt` and `focused_reds_rerun_alone.txt`.

**Agreement:** the three legs agree that a supervisor's every start and refusal is an event with its time and
cause. Code: `record()`'s own docstring scopes the dedup to a deferral. Vault: CL-1263, W08.01 and W08.05.
Research: S1's what-a-record-carries, S2's start-ups and shut-downs, S3's one line per spawn and exit, and S4 and S5
against silent collapse. They DISAGREE on one point: S2 warns against logging too much. That binds O2, a row per
printed line, and not O1, whose rows are bounded by real launches. It is why O2 was rejected and O1 built.
