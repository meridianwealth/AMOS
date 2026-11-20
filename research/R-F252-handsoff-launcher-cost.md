# R-F252 — the hands-off launcher, researched and costed (F252-HANDSOFF-LAUNCHER, CL-935)

Row CL-935 (K00:design, needs a ruling), session A3, worktree wt-A3, from 2026-11-20. Handed by
amos-assistant on Hussain's answer *"c"* to R-CL926-2 (ledger 500e50f1): *"research and cost the
hands-off launcher, which starts a fresh session for the next hand without him, nothing built until it
comes back as an ask"*. Logged through the door: vault f9a1a43b, door lines 7563a569. **Nothing is
built.** One ask goes to amos-assistant at the end. CL-692 stands as ruled, with its switch as it is.

**The gap (R3).** A session that has finished its cluster cannot begin the next hand until Hussain types
`/clear`. Nothing starts a fresh context without him. Today, in its absence, the session ends its turn
saying it waits to be cleared, and waits: under CL-692 a second build claim in the same context is
refused, and *"No hook, flag or tool can type `/clear`"* (research/R-CLEAR-PER-CLUSTER.md section 1).

**Read in full before this note:** research/R-HANDSOFF-LAUNCHER.md (the launcher's design, 2026-11-11);
research/R-CLEAR-PER-CLUSTER.md (CL-692, sections 1 to 12); CL-692's ruling, the ledger note under
addendum 1166 at dba4b93c (the hand cited it as "under 1182", which is where R-CLEAR-PER-CLUSTER section
12 places it; the note itself sits under 1166); research/R-CL926-idle-session-wake.md (A14, all steps);
A15's message of 2026-11-20 with its hook probes on Claude Code 2.1.329 (scripts in
`wt-A15/research/cl926_hook_probes/`, not yet committed; quoted here from the message).

**What every option must keep.** 28.F: worktrees only through `tools/worktree.py`, never the CLI's
`--worktree`, and one session one tree. The one-hand rule (F191): one cluster per session per context.
His authority: which clusters may run (the approved batch, R-CL658-1), every ruling, and every adoption
of live code (F109). Any option that cannot keep all three fails, whatever it saves.

**Four-step: step 1 of 4**

## 1. Step 1 — each option broken alone, on our own records (2026-11-20)

### 1.1 What was measured, and how

Script `research/measure_f252_clears.py`, committed with this step; its output on 2026-11-20 is
`research/measure_f252_clears.out.json`. It reads the main transcripts of the fifteen worktree sessions
A1 to A15 (one transcript file is one session id, so one context window: a `/clear` starts a new file, a
compaction or `--resume` does not; R-CLEAR-PER-CLUSTER section 1), `data/governance/close_queue.jsonl`
(the `context` row CL-692's C6 writes beside each submit) and `data/governance/clear_rule/refusals.jsonl`
on the live tree. Window: 2026-11-13T20:09Z (A14's day 0) to 2026-11-20T14:00Z, 6.74 days. Prices are
R-CLEAR-PER-CLUSTER section 11.2's cached list-price table, with per-token billing assumed, as that note
says; every dollar below carries those two limits.

### 1.2 The record

**Clears.** 143 contexts began with `/clear` and 42 began as a new process (restarts, crash recovery):
**21.2 clears a day**, inside R-CLEAR-PER-CLUSTER's measured "12 to 24 typed acts a day". By hour (UTC):
140 of the 143 fell between 10:00Z and 20:59Z, 3 at 00:00Z, and **none between 21:00Z and 09:59Z
otherwise**. Every session was cleared at least twice (A11 2 to A5 18).

**The wait before each clear**, three ways, because the record does not say when a session became ready:

| Measure | n | session-hours | median | p90 | max | of which 23:00Z to 10:00Z |
|---|---|---|---|---|---|---|
| from the previous context's LAST end of turn to the clear | 143 | 188.9 | 8 min | 1.2 h | 50.3 h | 76.2 h |
| from the first of the trailing turns that each SAID it waits for a clear (A14's pattern) | 96 | **207.3** | 14 min | 3.4 h | 50.3 h | **103.8 h** |
| from the previous context's last close SUBMIT to the clear | 92 | 184.9 | 29 min | 4.9 h | 20.0 h | 87.8 h |

**A contradiction with A14's 442 hours, and what explains it (R4 clause (a)).** A14 counted 441.6 h of
idle whose last words said *clear*. On the same pattern, over this window, those episodes hold 456.3 h:
**268.4 h ended with a new context and 187.9 h ended with a prompt in the SAME context**. The second part
is a session that said it waited for a clear and was then sent something (a message from the assistant,
a peer, Hussain) without being cleared. A launcher ends only the first part. So the launcher's ceiling
is about **207 to 268 session-hours in 6.74 days (31 to 40 a day), about half of it overnight**, not 442.
Neither owner is wrong: A14 measured idle by what the session said, this measures waits by what ended
them.

**When the submit is the trigger.** Of 188 close submits carrying their context, 169 were followed by a
clear and 19 by a new process. But **120 of the 188 submitting contexts went on being prompted after the
submit** (more than 2 minutes later), so the context was still in use; only 68 sat idle to the clear
(171.7 h, 99.6 h overnight, median 11 min, p90 14.7 h).

**What a fresh context costs to start.** Its first API call writes about 51,000 tokens to the cache
(median; p90 53,400) and reads about 34,500 from it (the part shared across processes). To its first
work act (the first Edit or Write outside the memory folder, or the first claim, commit or fault-door
call):

| Started by | n | minutes, median (p90) | API calls, median (p90) | USD, median (p90) |
|---|---|---|---|---|
| `/clear` in the same process | 131 | 2.1 (5.2) | 16 (34) | 1.26 (2.51) |
| a new process | 41 | 3.8 (15.2) | 19 (42) | 1.61 (3.06) |

A new process costs about USD 0.35 and 1.7 minutes more than a clear to reach its first work act. A
warm call carries a median 210,676 tokens of context (24,126 calls); a fresh one starts at about 85,000.
The fifteen sessions spent about **USD 323 a day** over the window; a cleared context's median spend is
USD 7.74 over a median 1.0 h of activity (p90 USD 18.22).

**What a fresh context loses.** Measured on our records, not argued:
- the conversation, by construction (both a clear and a new process);
- the scratchpad: its path carries the session id, so it is lost at a clear as at a new process (this
  session's scratchpad path, and the 21 resume notes that say so);
- a new PROCESS also loses: its cross-session address (a new pipe; memory note "restart changes the
  address", 2026-11-06), every Bash background job (memory note of 2026-11-04: a suite lost twice at
  99%), and gains a fresh CLAUDE.md and settings, which a `/clear` does NOT reload (memory note of
  2026-11-13: cleared sessions kept the pre-split 185k CLAUDE.md);
- what carries it today: 21 resume notes in the shared memory folder, 1.3 kB to 40.8 kB each (the
  largest four over 38 kB, A5, A6, A8 and A3's own), plus the fix loop's builder log, the board, and
  `/build-method`'s hand. A fresh context that misses one of these starts work the last one already did.

**The sessions as they run today.** `claude agents --json` (2026-11-20): all fifteen A-sessions,
amos-assistant and live-review are `interactive`; none is a background session.

**CL-692's refusals.** 7 refusals and 2 acks in its record since it was built: about one a day, as
R-CLEAR-PER-CLUSTER section 3 predicted.

### 1.3 Each option, broken

The options as handed: research/R-HANDSOFF-LAUNCHER.md section 4's variants A, B and C; a launcher at
night only; a launcher with CL-692's switch left as ruled; and nothing. One more is broken here because
the measurement turned it up: **G**, a background session per hand. Claude Code 2.1.329's own help
(read 2026-11-20, `claude --help`) lists *"--bg, --background  Start the session in the background and
return immediately. Prints the id that `claude attach`, `logs`, `stop` and `rm` take"*, which the
2026-11-11 note had only as *"cannot be combined with `-p`"*.

**A — a new interactive window per hand** (`Start-Process` a terminal running
`claude -n A<k> "/build-method"` in wt-A<k>; "the old window is left for Hussain to close").
- *Break A1, the namesake.* While the old window lives, a second A<k> is alive.
  `adaptive_apex/governance/session_identity.py` `reading(..., refuse_namesakes=...)` (CL-656, RULED in
  addendum 1147) refuses the acts of a session whose name another live session holds. So the new window
  is refused its claims, commits and closes until he closes the old one, which is the act the launcher
  exists to remove. Every one of today's fifteen is interactive (1.2), so this is every launch.
- *Break A2, the old process cannot be ended safely.* `claude stop` takes only background sessions
  (`claude --help`). Ending an interactive one by pid left a terminal in raw mode on 2026-11-17 (memory
  note "stop a bg session with claude stop"), and the estate's rule is never to kill by image. A15's
  probes show a hook can re-prompt and wake a session; neither ends its process.
- *Break A3, the spend.* No budget flag outside print mode (`--max-budget-usd ... (only works with
  --print)`, `claude --help`); the 2026-11-11 note's K1 failure stands.
- *What it reaches:* the 207 to 268 h, if A1 and A2 are solved.

**B — headless per hand** (`claude -p -n A<k> "/build-method" --permission-mode dontAsk
--permission-prompts none --max-budget-usd --max-turns --output-format stream-json`).
- *Break B1, nobody answers.* `--permission-prompts none`: *"anything that would prompt is denied
  automatically"*. A denied step is skipped and the run can end "successfully" (2026-11-11 note, K2).
- *Break B2, it exits.* A print run ends when its turn ends. A15's probe 2 kept a headless session alive
  only because its driver held stdin open for 60 s; an ask that waits on Hussain for hours needs a driver
  process holding the session for hours, which is a daemon of our own.
- *Break B3, unattended judgement.* K3 of the 2026-11-11 note: a provisional or a HALT class met with
  nobody watching. The step 4 asks of this estate are long (R-CL926 took one session most of a day);
  none was ever run headless.
- *Break B4, the allowlist is his elevated act* (R-LAW-3, managed settings), and a bypass launch was
  refused by the permission classifier on 2026-11-10/11 (2026-11-11 note, section 3).
- *What it holds:* the spend cap (`--max-budget-usd`, an estimate). A15's probe 1 shows a Stop hook
  re-prompted a `-p` run three times with no cap from Claude Code itself, so any re-prompt cap is ours.

**C — hybrid** (A for the money path and HALT classes, B for tooling). It inherits A1 and A2 on its A
half and B1 to B4 on its B half, and adds a field on every batch entry that he must set.

**G — a background session per hand** (`claude --bg -n A<k> "/build-method"`, started in wt-A<k>).
- *Break G1, the transition is his.* Today's fifteen are interactive. A background A<k> can be stopped
  by `claude stop <id>` and relaunched; an interactive one cannot (A2). So G works only after each
  session has been restarted once as a background session, a restart of all fifteen.
- *Break G2, who answers a prompt.* A background session's permission prompt waits until someone runs
  `claude attach`; nothing on our record says whether `claude agents` shows that it waits. Unmeasured.
- *Break G3, the daemon respawns.* A killed background pid was restarted by the daemon within about
  20 s, twice (2026-11-17 memory note). Good for a crash; it means only `claude stop` ends one.
- *Break G4, 28.F.* `claude rm` *"If it's safe, remove a background session from the list and delete its
  worktree"* (`claude --help`). A launcher must never call it; a worktree is removed only by
  `tools/worktree.py`. A test must pin that the launcher's code never names it.
- *What it holds:* visible to him (`claude attach A<k>`, `claude agents`), messages by name as today,
  no namesake once the old one is stopped by `claude stop`.

**N — a launcher at night only** (any variant, launching only between his last and first clear).
- *What it reaches:* the overnight part: 103.8 h of the 207.3 h ready-wait, 87.8 h of the 184.9 h
  from submit. By day his clears come at a median 14 minutes.
- *Break N1, a new number in a decision path.* "Night" is a clock window. The record gives one, derived
  from data: no clear between 21:00Z and 09:59Z on six of seven days. A window read from the wall clock
  inside the launcher breaks S8; it must be a parameter.
- *Break N2, the hours nobody is awake are the hours the 2026-11-11 note's K7 is worst:* a crashed run
  holds its claims until a human notices. The 2026-11-18 hard stop left four all-NUL indexes
  (memory note of that day) and the HALT that followed was the assistant's word, at day.

**K — a launcher with CL-692's switch left as ruled (ON).**
- *What holds:* every launch is a new process, so a new context; CL-692's rule refuses nothing a
  launcher does (R-CLEAR-PER-CLUSTER section 6: *"the two do not conflict: under the launcher every claim
  is a context's first"*). If the launcher fails, the session waits for his clear, as today: the switch
  is the fail-safe.
- *Break K1:* CL-692's refusal still fires for a session that took a second build by hand in the old
  context; 7 refusals in a week. The launcher changes nothing there.
- *Break K2:* the launcher's trigger. A submit is a bad trigger: 120 of 188 submitting contexts were
  still prompted afterwards (1.2). Stopping a context that is still being used loses its work in flight.
  A trigger must be "the context has declared itself waiting for a clear and has stayed idle", which is
  R-CL926's (W1) declaration, ruled in (R) but not built.

**D — nothing.** About 207 to 268 session-hours in 6.74 days wait for a clear, about 104 of them
overnight, and he types about 21 clears a day. CL-692 stands. Nothing is spent.

### 1.4 What step 1 hands to step 2

1. The launcher's ceiling is about 31 to 40 session-hours a day, half overnight, not the 442 hours of
   R-CL926 (the rest ended by a prompt in the same context).
2. A and C break on the namesake rule with today's interactive sessions; G removes that break but needs
   every session restarted once as a background session.
3. Any launcher needs a trigger that is not the submit (K2), which points at R-CL926's declared states.
4. A launch costs about what a clear costs (USD 0.35 and 1.7 minutes more); the money a launcher adds is
   the overnight builds themselves, about USD 7.74 a cleared context at the median.
5. Step 2 must read, in full: the CLI's background-session documentation; the hooks reference on Stop
   and SessionStart; and what the literature says about unattended job launchers (supervisors, batch
   schedulers) and about who may start work.
