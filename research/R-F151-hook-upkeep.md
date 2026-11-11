# R-F151 — hook upkeep: the finish notice that re-arms itself, the PreToolUse heartbeat, and the permission probe (CL-632, CL-633, CL-634)

Session A7, worktree `C:\dev\AdaptiveApex\wt-A7`, base 94fbd730. Handed by Hussain in the assistant session
2026-11-11 ("yes" to items 9 and 11 of the Claude Code feature list), relayed by amos-assistant. Method:
addendum 411 and `FIX_DRILL.md`.

## 1. Route (R4), per defect claim

| Claim | File and quote | Step that answered |
|---|---|---|
| CL-632: the finish notice is not re-armed | `tools/close_queue.py` `cmd_wait`: *"RELAY these, then record it ... (and re-arm: py -3.14 tools/close_queue.py wait --by"* — the re-arm is a printed instruction to a model | 2 (the tool's own docstring and output): the re-arm was designed as a person's act. The defect SURVIVES (clause b): nothing does it |
| CL-633: a dead hook reads like a quiet day | `tools/hooks/pre_tool_use.py` `decide`: *"exit 0, nothing printed      no forbidden form, or report-only (recorded)"* — on no match it writes nothing | 2 and 3: R-F121-6's ratified absence counter (`count_error`) covers a hook that RAN and raised, by its own docstring *"a hook that cannot even import this file is a limit it cannot count"*. Clause (c): a declared gap explains the absence of rows, never that the hook ran |
| CL-634: routine acts are refused by the classifier | `.claude/settings.json` carries no `permissions` block | 5 (the store that records what happened: the transcripts' tool results). Measured below: the claim is only partly true |

## 2. Differential

**CL-632.** (a) The wait exits per close by design, and the missing piece is a re-arm. (b) The wait could stay
armed for ever and stream every close. (b) is refuted by the mechanism: the only wake a background command gives
a session is its EXIT (and Claude Code does not restart background commands on resume, scheduled-tasks page,
A), so a never-exiting waiter wakes no one. (c) Claude Code's Monitor tool streams lines, but each watch has *"a
deadline: 5 minutes by default, at most 30 minutes"* (tools reference, A): a 9.4-hour median gap is far beyond
it. **Separating evidence:** the hooks reference documents `asyncRewake`, *"an asyncRewake hook that exits with
code 2 wakes Claude immediately even when the session is idle"*. A hook can be the waiter, and the turn end that
follows every wake can re-arm it.

**CL-633.** (a) The gap is no record of the hook RUNNING. (b) The gap is no denominator: a heartbeat alone reads
"no beats" the same on a day no session ran as on a day the hook was dead. Both hold, and the build needs both:
the heartbeat (numerator) and the transcripts' `tool_use` records (denominator, Claude Code's own record of every
call the model made). Measured: on 2026-11-10, 14 estate sessions made 2,111 calls the hook's matchers cover and
the transcripts carried zero PreToolUse attachments, so the transcripts cannot stand in for the heartbeat
either.

**CL-634.** (a) The classifier refuses routine reads that an allow rule should free. (b) The classifier refuses
acts that are not routine, and the cost to Hussain is a governance design (an override flag that is his act), not
a missing allowlist. Measured below: (b) carries most of the count.

## 3. Gap (R3)

- **CL-632:** missing: anything that starts the finish notice again after it fires or after a restart. Today:
  the assistant re-types the wait (about fifteen times on 2026-11-10/11), and a forgotten re-arm leaves a
  finished close to the hourly backstop page. **What the mechanism does that the check does not require:** it
  arms on every start, resume and compaction too, it stands down when the session it would wake has ended (so a
  dead session's waiter never holds the lock against the next one), and it ends itself before the hook timeout
  kills it mid-write.
- **CL-633:** missing: a record that the hook ran. Today: a hook Claude Code never calls writes nothing and reads
  like a quiet day. **Beyond the check:** the reader names WHICH class and WHICH hours went silent (a dead Write
  matcher beside a live Bash one reads PARTIAL, naming "file"), counts an hour the hook ran and raised as an hour
  it ran, and reads UNMEASURED, never a pass, when no transcript was readable.
- **CL-634:** missing: a reviewed allowlist. This build does not write one: it measures what one would free and
  brings the proposal to Hussain (row: needs_ruling YES).

## 4. Classification (step 6)

None of the three touches money, a venue order, the universe, compliance, a §51 or §46.3 amendment, or an
append-only rewrite. **The settings change is a governance act** (addendum 980: a `.claude/settings.json`
change waits for Hussain's word at the building terminal), and every allow rule for CL-634 is his ruling. New
numbers: `ARM_DEADLINE_S` / `HOOK_TIMEOUT_S` (12 h, chosen a priori, section 7) and `HEARTBEAT_FROM` — none is in
a decision path of the trading estate.

## 5. Graded sources (addendum 411's scale)

| Grade | Source | What it says | Used for |
|---|---|---|---|
| A | Claude Code hooks reference, code.claude.com/docs/en/hooks (read 2026-11-11) | *"an asyncRewake hook that exits with code 2 wakes Claude immediately even when the session is idle"*; stderr *"shown to Claude as a system reminder"*; *"Claude Code still enforces timeout on a hook you run with asyncRewake"*; Stop input carries `stop_hook_active`, `session_id`, `transcript_path` | the re-arm mechanism and its deadline |
| A | Same page, async limits | *"Claude Code delivers an async hook's results only while the session runs"*; print mode kills async hooks at teardown; interactive exit is **not documented** | the session-gone stand-down |
| A | Same page | *"For most events, Claude Code writes stdout to the debug log and doesn't show it in the transcript"* | why the transcripts cannot show a silent PreToolUse run |
| A | Same page, `allowManagedHooksOnly` | *"Your user, project, local, and plugin hooks are blocked"* | the managed fold must carry every hook, F148's included |
| A | permission-modes page | *"broad allow rules that grant arbitrary code execution are dropped ... Narrow rules like Bash(npm test) stay in effect"*; *"Actions matching your allow, ask, or deny rules resolve immediately"* | an allow rule SKIPS the classifier: the reason every proposed rule is a ruling |
| A | scheduled-tasks page | background commands and monitors are not restarted on resume; Monitor's deadline 5 to 30 minutes | why a background wait or a monitor alone cannot hold the notice |
| B | Anthropic engineering, long-running harness posts (seller: Anthropic, who sells Claude Code) | progress files and hooks as the continuity layer | shaped, not decided on |
| A (contrary) | hooks reference: no per-session hook scope, and no session-name variable documented | a hook cannot be scoped to one session by configuration | the script checks the session itself (`shell_law.declared_session`, R-F121-4, which reads the measured `session_title` first) |

**Not documented, therefore UNVERIFIED until the install's confirming session reads it:** whether `asyncRewake`
is accepted on Stop (it is documented for SessionStart and in general for command hooks), and whether an async
hook outlives an interactive session's exit. The design survives both: a SessionStart arm still runs at every
start, and a surviving process stands down once its session's pid is gone.

## 6. Own measurements (D) and the simulation

**Measured on this tree and its transcripts, 2026-11-11:**
- 2026-11-10: 461 transcripts touched in 3 days, 14 estate sessions with matched calls, 2,111 calls
  (Bash, PowerShell, Write, Edit); PreToolUse attachments 0; SessionStart `hook_success` 354.
- The liveness reader on 2026-11-10 (heartbeat absent by construction) read every session DEAD, 8,994
  transcripts read without a modification-time floor; with the floor (a file last written before the day holds
  none of it) the read takes well under a second.
- CL-634, derived from data (every tool result in the estate's transcripts since 2026-10-15, joined to the call
  it refused): **33 auto-mode classifier denials and 8 user rejections in 27 days.** By reason: Safety Bypass Flag
  12 (all but one are `tools/fold_claim.py claim ... --no-ruling-check`, the override a ruling check exists to
  stop), Instruction Poisoning 4, Modify Shared Resources 3, Auto-Mode Bypass 3 (two of them
  `tools/fold_clusters.py --status` run through the interpreter's full path), Interfere With Workloads 3
  (killing a pid, a close-queue cancel), Bot Check Circumvention 2, Production Deploy 1 (`tools/release.py
  adopt`), Credential Exploration 1, Irreversible Local Destruction 1, no verdict 3. The estate's own tools
  were called many thousand times in the same window (safe_commit 2,603, fold_claim claim 1,036, fold_claim
  status 954, log_fault 821, fold_clusters 489): the read verbs are almost never refused.

**Simulation:** `scripts/mc_f151_hook_upkeep.py`, pre-registered P1–P5 in its docstring, 3,000 worlds on each
fixed seed (151, 633) and a fresh seed; every world writes real beats through `hook_liveness.beat` and real
transcript lines and is read by the shipped functions. Trial 1 (500 worlds) read RED on P5 because the clause
counted a correct catch as a miss (a session that called only file tools); the clause was restated, stated in
the gate, and P1–P4 unchanged. Results: section 8.

## 7. Pre-mortem and break-test

**Assume it failed in a month — why?**
1. Claude Code does not accept `asyncRewake` on Stop, so only the SessionStart arm runs: the notice arms at
   start and after each compaction, and re-arms only then. Mitigation: the confirming session reads whether the
   Stop arm ran (the waiter lock is held during a turn's idle time); CL-599's hourly backstop page remains.
2. The hook timeout is capped below 12 h by Claude Code: the arm dies early, silently, and the next turn's Stop
   re-arms it. The cost is a window, not a loss; the page covers it.
3. A waiter from a dead session holds the lock: covered by the pid stand-down; the registry pid read is
   undocumented, so the nearest `claude` ancestor is the fallback, and with neither it waits only to the deadline.
4. The heartbeat's marker cache is shared by every session on the machine and grows: pruned to a day on every
   written row.
5. A latency over an hour between the transcript's record and the hook's run reads a false silent hour. Covered
   up to the next full hour; the gate's tail goes to 50 minutes (5 queued foreground calls of 600 s).

**Addendum 411's seven checks:** reused holdout — none (no fitted figure); hindsight labels — the gate's worlds
are generated, labels are the planted truth; small N per cell — 600 worlds per kind per seed; uncounted trials —
three trials recorded (trial 1 RED, the two fixed seeds); cost differences — the heartbeat costs one existence
check per call and one locked append per session-hour, the re-arm one async Python process per turn in every
session (it exits at once outside the assistant's); a settled ruling it re-opens — R-F121-6 (fail open) is kept:
a heartbeat failure never stops a judgement; addendum 980 (settings change by Hussain's word) is kept: nothing
is written to `.claude/settings.json` by this build; **a module it duplicates** — `tools/close_queue.py wait` is
reused, not copied (the hook calls `cmd_wait` itself, with two new optional callbacks); `shell_law.
declared_session` and `count_error`'s rows are reused; `shared_watch.py` and the alerts heartbeat are LOOP
liveness (a process that runs), which is a different object from a HOOK that Claude Code may never call.

**Alternatives dropped:** a synchronous Stop hook that blocks the turn until the assistant re-arms (exit 2) —
costs a forced continuation every turn the waiter is down and hits the documented 8-continuation cap; an
always-on `/loop` — fires only while idle and costs a model turn per poll; a per-call heartbeat row — two
orders of magnitude more writes for no more resolution than the hour the reader judges at.

## 8. Reconciliation and agreement

Code (what runs): the wait exits per close; the hook writes only on a match. Vault (what was ruled): CL-599 built
the notice "not its re-arm"; R-F121-6 ratified the absence counter and named the heartbeat as its fault row.
Research: asyncRewake exists for exactly this wake; a silent hook leaves no transcript trace. They disagree on
nothing; the vault's rows describe the code accurately, and the research supplies the mechanism neither had.

**Agreement:** the three legs agree that the re-arm must be a process started by Claude Code itself and that
liveness needs a numerator the hook writes and a denominator the transcripts carry; the measurement and the
research DISAGREE with the row's framing of CL-634 — the classifier's refusals are mostly correct refusals of
override flags and deploys, so an allowlist frees about three denials a month, and the cost to Hussain sits in
the `--no-ruling-check` flow, which is a governance question, not a permissions one.

MC results (`scripts/mc_f151_hook_upkeep.py`, 3,000 worlds on seeds 151 and 633, 1,000 on fresh seed 20261111; all
GREEN after the stated P5 amendment; records under the f151_hook_upkeep folder in `artifacts/`): the shipped
reader read every DEAD world DEAD, every LIVE and ERRORING world LIVE, and named exactly the dead class on every
CLASS-DEAD world. The alternatives lost where predicted: SAME_HOUR false-alarmed on 440 and 411 of 600 LIVE
worlds (the latency tail crosses the hour), and DAY_ANY read LIVE on 578 and 580 of 598 CLASS-DEAD worlds with a
file call, missing the dead matcher.

## 9. CL-634 — the probe's proposal, for Hussain through amos-assistant (NOTHING written)

Candidate allow rules, each narrow, each a read-only verb that the measurement found refused or that sessions run
hundreds of times; every one is his to accept or strike:

| # | Rule | Basis |
|---|---|---|
| 1 | `Bash(py -3.14 tools/fold_clusters.py --status)` | refused twice (Auto-Mode Bypass), read-only |
| 2 | `Bash(py -3.14 tools/assignments.py status:*)` | 355 calls, read-only |
| 3 | `Bash(py -3.14 tools/close_queue.py status:*)` | 55 calls, read-only (its `report --ack` and `cancel` write and are NOT proposed) |
| 4 | `Bash(py -3.14 tools/fold_claim.py status:*)` | 954 calls, read-only |
| 5 | `Bash(py -3.14 tools/capability_inventory.py --check:*)` | 152 calls, read-only |
| 6 | `Bash(py -3.14 tools/agent_law.py:*)` | reads only, by its docstring |

**Deliberately NOT proposed:** `fold_claim.py claim` with `--no-ruling-check` (12 of 33 denials; an allow rule
would turn Hussain's override into a session's act), `tools/release.py adopt` (F109: adoption is his), killing a
process, `close_queue.py cancel`, and anything under a scratch path. The decision the measurement does put to him
is not an allow rule: whether a session may run `--no-ruling-check` on a recorded "yes" of his, or whether it
stays his typed act (memory: auto mode denies it even after his yes).
