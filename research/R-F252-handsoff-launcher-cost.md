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

## 2. Step 2 — research at each break, graded, quoted from full text (2026-11-20)


**How it was read.** Two research legs of this session read the vendor's pages and the outside literature
on 2026-11-20 by a fetch tool. A third, separate read then checked the eight vendor sentences this step
leans on against the raw page text: six were found word for word, two were NOT (the Stop hook's
continuation cap and the agent-view supervisor's idle stop); those two are marked NOT USED below and
nothing leans on them. Grades: A peer-reviewed; B practitioner or vendor text by someone selling
something (named); C anecdote; E ours to measure; "spec" a maintainer describing its own tool, which
measures nothing. Our own measurements (step 1 and A15's probes) are marked D.

### 2.1 Break A1/A2 (the namesake, the old process): can anything end an interactive session or start a new context?

| Grade | Source (URL, heading) | Verbatim | What it settles |
|---|---|---|---|
| B (Anthropic, sells Claude Code) | code.claude.com/docs/en/agent-view.md, monitor sessions | "Interactive sessions you have open in other terminals don't appear until you background them." | Agent view manages background sessions; an interactive one must first be backgrounded |
| B | code.claude.com/docs/en/cross-session-messaging.md, how a session treats an incoming message | "Commands don't run: a command in the message's text, such as `/compact`, arrives as plain text. Claude Code never executes it." | No peer, assistant or launcher can make a session `/clear` or `/exit` by message |
| B | the same page | "It can't approve anything: a message from another session never counts as your consent, so it can't answer a pending permission prompt on your behalf." | A launcher cannot answer a session's prompts by message either |
| B | code.claude.com/docs/en/hooks.md, command hook fields, `asyncRewake` | "If `true`, runs in the background and wakes Claude on exit code 2." | A hook can wake its own session; nothing on the page lets a hook end, clear or restart it (searched by the leg, silent) |
| D | A15's probes, 2026-11-20, Claude Code 2.1.329 (message to A3; scripts `wt-A15/research/cl926_hook_probes/`, not yet committed) | a Stop hook's `{"decision":"block"}` re-prompted a `-p` session three times in a row; an `asyncRewake` Stop hook woke an idle stream-json session about 10 s after its turn ended | Re-prompting and waking are real here; neither resets the context |
| D | `claude agents --json`, run on this machine 2026-11-20 | 17 rows, every one `"kind": "interactive"` | On this version the JSON list DOES show interactive sessions; none of ours is background |
| NOT USED | hooks.md, the Stop hook's continuation cap ("eight times in a row") | wording not found in the raw text by the checking read | A15 saw three blocks in a row with no cap reached; any cap we need is ours |

**What it settles for A, C and K.** The docs confirm step 1's break: no command, message or hook ends an
interactive session or clears its context; only Hussain's typed `/clear` or `/exit` does, or the
session's window closing. So a launcher that opens a new A<k> beside a live interactive A<k> makes a
namesake that CL-656 refuses, and nothing documented closes the old one cleanly.

### 2.2 Break G (background sessions): what the vendor documents

| Grade | Source | Verbatim | What it settles |
|---|---|---|---|
| B | agent-view.md, dispatch an agent from agent view | "Skills, your own commands, and prompt-expanding built-ins such as `/init` are sent to a new background session as its first prompt." | A skill can be a background session's first prompt, as documented from agent view. **Silent** on `claude --bg "/build-method"` typed in a shell (the leg searched); E until tried |
| B | agent-view.md, manage sessions from the shell, `claude rm` | "Remove a session from the list, along with a worktree Claude created for it when that's safe to delete." | `rm` deletes worktrees Claude created. Ours are made by `tools/worktree.py`; whether `rm` would touch one it did not create is not said. Under 28.F a launcher never calls it |
| B | `claude --help`, 2.1.329, read on this machine | "`--bg, --background` Start the session in the background and return immediately. Prints the id that `claude attach`, `logs`, `stop` and `rm` take" | The launcher gets an id back, and `stop` exists for what it starts |
| NOT USED | agent-view.md, the supervisor stopping an unattached idle session after "about an hour" | not found verbatim by the checking read | If true, an idle background session costs no process; not leaned on |

The leg also reported, from the same pages and not re-checked word for word, that `claude agents --json`
carries a `waitingFor` field (a permission prompt shows as waiting) and that answering a prompt needs
`claude attach`. These shape G (a prompt is visible but waits for him) and are E until seen on this
machine.

### 2.3 Breaks B and K1 to K3 (bounds, triggers, unattended running): what supervisors and schedulers do

| Grade | Source | Verbatim | Scope, and whether it transfers |
|---|---|---|---|
| spec (Ericsson / the OTP team, maintainers of their own tool) | Erlang/OTP Design Principles, "Supervisor Behaviour", erlang.org/doc/system/sup_princ.html | "The supervisors have a built-in mechanism to limit the number of restarts which can occur in a given time interval." | Any launcher that relaunches needs a restart limit per interval. Their crash loops last seconds; ours are runs of hours |
| spec (systemd maintainers) | systemd.unit(5), `StartLimitBurst=` | "Units which are started more than burst times within an interval time span are not permitted to start any more." | The same bound, stated as a refusal to start. Transfers as: a session relaunched more than N times in a window is not relaunched, and he is told |
| spec (HTCondor team) | HTCondor manual, "Automatic job management" | "Often, using a periodic_hold with a paired periodic_release is a good way to restart a stuck job." | A stuck unattended job is put on HOLD, a state a person reads in the morning. This is the night-only launcher's shape: start, and park what fails |
| spec (SchedMD) | Slurm `sbatch` man page, `--time` | "Set a limit on the total run time of the job allocation." | A wall-clock cap per job. An interactive Claude session has no such flag (`--max-budget-usd` and `--max-turns` are "print mode only", `claude --help`) |
| B (Anthropic, sells Claude) | "Building effective agents", anthropic.com/engineering/building-effective-agents | "stopping conditions (such as a maximum number of iterations) to maintain control"; "Agents can then pause for human feedback at checkpoints or when encountering blockers." | The vendor's own advice: bounds and checkpoints. No measurement |
| B (METR, a non-profit evaluator; self-published, not replicated) | Kwa, West et al., "Measuring AI Ability to Complete Long Software Tasks", arXiv 2503.14499v3 | "models' 80% time horizons are 4-6x shorter" | Unattended reliability falls well short of the 50% horizon; our builds run 1 to 10 hours a context (step 1). Benchmark tasks, not our work |

### 2.4 The source that argues the other way: keep the start decision with the human

| Grade | Source | Verbatim | What it says against a launcher |
|---|---|---|---|
| A (peer-reviewed, IEEE SMC-A; a framework, no measured figure) | Parasuraman, Sheridan and Wickens (2000), "A model for types and levels of human interaction with automation", IEEE Trans. SMC-A 30(3):286-297. Full text read through an unofficial copy (slideshare.net/slideshow/psw-67316430), the publisher's page being paywalled | "the recommendation that decision automation should not exceed a moderate level for high-risk situations" (section IV.C); "At a higher level 6, the system gives the human only a limited time for a veto before carrying out the decision choice." | The DECISION to start work should stay low on the scale where the risk is high. What transfers: a launcher automates the ACTION of starting a hand he has already approved (the batch, R-CL658-1), not the decision; the caution then falls on who approves the batch and whether he keeps a veto, which a batch-only launcher keeps |
| NOT USED (scan and second-hand only; no machine-readable full text) | Bainbridge (1983), "Ironies of automation", Automatica 19(6):775-779 | — | Read only through a blog summary; left out under the four-step rule |

### 2.5 What step 2 changes against step 1

1. **A and C are confirmed broken on the namesake.** Nothing documented ends an interactive session or
   clears its context except his typed act, and a message cannot carry `/clear` (2.1).
2. **G is the only variant whose stop is documented** (`claude stop`), and a skill as the first prompt
   of a background session is documented from agent view; from a shell it is unproven (E).
3. **Every launcher needs three bounds the sources agree on:** a restart limit per interval (OTP,
   systemd), a hold-for-morning state for what fails (HTCondor), and a run cap per hand (Slurm). An
   interactive or background Claude session has no run or spend cap of its own (print mode only).
4. **The authority question has a peer-reviewed answer:** automate the action, not the decision, and
   keep his veto (Parasuraman et al.). The approved batch already is that decision.
5. **What no source settles:** how often a fresh session started without him goes wrong. That is E, and
   step 4 can only bound it, not measure it.

## 3. Step 1 again — the refined options, each broken on our records (2026-11-20)

The refined options of step 2, broken before any recommendation.

Steps 1 and 2 leave three options standing, refined by what broke:

- **(GN) a background-session launcher, at night, from the batch only, bounded, with CL-692's switch
  ON.** Each session is restarted ONCE by him as a background session (`claude --bg -n A<k>` in its own
  wt-A<k>; G1). Between his last clear of the day and his first next morning, when a session has
  declared itself waiting to be cleared and stayed idle T minutes, the launcher stops it with `claude
  stop` and starts `claude --bg -n A<k> "/build-method"` in the same tree, only if the dispatcher's
  `next` names a startable cluster of the current approved batch for it. Bounds from step 2.3: at most
  R relaunches of a session a night (OTP, systemd), a session that fails its start or exceeds a per-hand
  wall-clock cap is put on HOLD and left for the morning (HTCondor), and nothing is retried after a hold.
  By day, nothing changes: he clears as now. It never calls `claude rm`, never passes `--worktree`.
- **(GA) the same at all hours.**
- **(D) nothing**, CL-692 as ruled.

A, B and C are not carried: A and C break on the namesake (step 2.1); B's unanswered prompts and its
exit at end of turn (step 1.3, B1 and B2) stand, and it would need his managed-settings allowlist.

**One more measurement, made for this step:** the trigger. "Declared waiting to be cleared" does not
exist yet (R-CL926's (W1), ruled in (R) on 2026-11-20, not built), so its nearest record is the prose:
a turn whose own last words match A14's CLEAR pattern, followed by T minutes with no prompt. Derived
from data, `research/measure_f252_clears.py`, same window and stores as section 1:

| T (minutes) | triggers | of them overnight | fired on a context later prompted again | clear-wait hours after the trigger | of them overnight |
|---|---|---|---|---|---|
| 15 | 103 | 14 | 58 | 255.5 | 153.6 |
| 30 | 82 | 14 | 48 | 245.3 | 152.3 |
| 60 | 51 | 13 | 32 | 232.6 | 149.8 |
| 120 | 37 | 17 | 22 | 215.7 | 144.1 |
| 240 | 30 | 20 | 15 | 185.7 | 130.5 |

(The hours run from the trigger to the next context, a clear or a restart, so they exceed section 1's
207.3 h of clears alone.)

### 3.1 (GN), broken

- *Break GN1, the trigger is wrong more often than right on prose.* At T = 60, 32 of 51 triggers fell on
  a context that was later prompted again in the same window: a follow-up from the assistant (a ruling
  relayed, a red returned, a correction) that a launch would have sent to a fresh context instead, at a
  fresh context's cost (section 1.2: about USD 1.3 to 1.6 and 2 to 4 minutes to its first work act) and
  without the old context's memory. Even at T = 240, 15 of 30. The launcher is only as good as a true
  declaration (R-CL926 (W1)), whose error rate is unmeasured (E).
- *Break GN2, overnight it fires rarely but each firing is long.* 13 triggers overnight in 6.74 days at
  T = 60 (about 2 a night), against 149.8 overnight hours after them: an overnight launch is worth about
  11.5 session-hours of building, if there is work to give it.
- *Break GN3, the supply.* A launch needs a startable cluster in the current batch. Batches are approved
  by day (13 approvals since 2026-11-12, of 6 to 38 clusters, `data/governance/dispatch/batches.jsonl`);
  today at 14:40Z the dispatcher's `next` for this session skipped B-8's first entries as done or held.
  Whether the batch still holds startable work at midnight is not on any record we keep (E). A launcher
  with nothing to hand saves nothing.
- *Break GN4, the transition.* Fifteen restarts by him, once, and from then on he sees sessions through
  `claude agents` and `claude attach`, not fifteen windows. That is a change to how he works, his to
  choose.
- *Break GN5, unattended risk, bounded.* The 2026-11-18 hard stop at about 15:46Z left four all-NUL
  indexes and a HALT given by the assistant at day (section 1.3, N2). At night nobody gives a HALT, so
  the bounds (R relaunches, the hold, the per-hand cap) are what stop a run of failures. CL-692's switch
  ON means a launch that fails leaves the session waiting for his clear, as today: the fail-safe.

### 3.2 (GA), broken

- Everything in 3.1, plus: by day his clears come at a median 14 minutes (section 1.2), so most of the
  day's launches take back minutes, and 38 of the 51 triggers at T = 60 fired by day. By day the launcher mostly races his own clear and the assistant's
  follow-ups.

### 3.3 (D), broken

- As in section 1.3: about 207 to 268 session-hours of clear-wait in 6.74 days, about half overnight,
  and about 21 clears a day typed by him. Nothing is spent and nothing is built.

## 4. Step 3 — the refined set and the recommendation, stated before any pre-registration (2026-11-20)

### 4.1 The recommendation: (GN), and not before R-CL926's declared states exist

**Recommended: (GN), the background-session launcher at night, from the approved batch only, bounded,
with CL-692's switch left ON; built only after R-CL926 (W1) (every session declares its state at the
end of a turn) is built and has run for a week, so that its trigger is a declaration and not prose.**
Until then, (D).

**The reasons, each from a step above.**

1. **Only background sessions can be stopped and started without him** (steps 1.3 and 2.1). A and C
   make a namesake of every launch, since all fifteen sessions are interactive and nothing documented
   ends one; B cannot wait on an ask and nobody answers its prompts.
2. **Night is where the hours are, and where nobody races it** (sections 1.2 and 3.2). About half the
   clear-wait falls between 23:00Z and 10:00Z, while by day his clears come at a median 14 minutes; 140 of
   143 clears fell between 10:00Z and 20:59Z, so a night launcher does not compete with him.
3. **The trigger must be a declaration** (section 3.1, GN1). On prose, 32 of 51 triggers at T = 60 hit a
   context the assistant later prompted again. R-CL926-1's (R), ruled 2026-11-20, already builds the
   declaration; this launcher is its consumer, so it waits for it rather than building a second reader
   of prose (the seven-item check's "existing module it duplicates").
4. **The bounds are the ones every supervisor and scheduler carries** (step 2.3): a relaunch limit, a
   hold for the morning, a run cap. A launch that fails leaves the session as today, waiting for his
   clear, because the switch stays ON.
5. **It keeps his authority as the peer-reviewed source asks** (step 2.4): it automates the action of
   starting a hand he has approved in a batch, never the choice of the hand, never a ruling, never an
   adoption, and he keeps the veto (withdraw the batch, or stop the launcher).

**The parameters, each with its basis, stated now so step 4 can fail them.**

- **T = 60 minutes** idle after a declared wait to be cleared, chosen a priori: R-CLEAR-PER-CLUSTER
  section 11.2 measured that 1 of 466 call gaps exceeded an hour, the one-hour cache lifetime; after an
  hour the old context's cache has expired anyway, so nothing warm is thrown away.
- **R = 2 launches per session per night**, chosen a priori: one failed start is forgiven, a second
  failure is a pattern and goes on HOLD. The OTP default (one restart in five seconds) is for crash loops
  of seconds, not runs of hours (step 2.3), so it does not transfer.
- **A per-hand cap of 10 hours wall clock**, derived from data: the p90 activity span of a cleared
  context is 9.89 hours (section 1.2, `context_hours`). Past it, the session is put on HOLD for the
  morning; it is not stopped mid-turn.
- **Night** is a parameter given to the launcher, never read from the wall clock inside it (S8): by
  default 21:00Z to 10:00Z, derived from data (140 of 143 clears fell between 10:00Z and 20:59Z).
- **A nightly dollar ceiling: none proposed by this note.** His to name, as for R-CL926.

**What it costs, with the basis of each figure** (the cached price table and per-token billing of
section 1.1 apply to every dollar):

- *Build:* about 2 to 3 session-days, from research/R-HANDSOFF-LAUNCHER.md section 6's estimates (a
  launch lock and a dead-holder sweep, 0.5 to 1 day; the launcher, 0.5 to 1 day) plus about half a day to
  read (W1)'s declarations. Not measured; grade E.
- *Per launch:* about USD 1.61 and 3.8 minutes to the first work act (a new process, section 1.2); the
  hand's own build then costs what a cleared context costs, a median USD 7.74 (p90 USD 18.22).
- *Per night, at the record's rate:* about 2 triggers a night at T = 60 (13 in 6.74 days), so about
  USD 20 a night at the median, if the batch has work for each. Up to about 22 session-hours of building
  a night (149.8 overnight hours in 6.74 days), if it has.
- *Once:* fifteen restarts by him, each `claude --bg -n A<k>` in wt-A<k>.

**What it changes, exactly.** Nothing in CL-692: the switch stays ON and its refusal and route stand.
Nothing in F160's dispatcher: the launcher hands only what `tools/dispatch.py next` names, through
`hand`. Nothing in 28.F: the tree is the session's own, made by `tools/worktree.py`; the launcher never
passes `--worktree` and never calls `claude rm`. One new actor: a launcher that may start and stop a
background session at night. That is his to allow.

**What is his to rule.** (1) Whether a launcher may start a session without him at all; (2) the
one-time move of the fifteen sessions to background sessions; (3) T, R, the cap and the night window as
stated or others; (4) a nightly dollar ceiling; (5) whether, until (W1) has run a week, nothing is
built (recommended) or a prose trigger may be used meanwhile (not recommended: GN1).

### 4.2 Why not the others

- **(GA), all hours:** by day it races his clear (median 14 minutes) and the assistant's follow-ups,
  for minutes of wait each; the night is where the hours are.
- **(D), nothing:** about 22 session-hours a night stay idle at the record's rate. It is the right
  answer only until (W1) exists, and the fallback if step 4 fails (GN).
- **A, B, C:** broken in steps 1 and 2 (namesake; unanswered prompts and exit).

### 4.3 What step 4 will test, so the recommendation can fail

- that (GN) never launches a hand outside the approved batch, never starts an A<k> while another A<k>
  lives, and never launches a session more than R times a night;
- that with true declarations it takes back more overnight clear-wait than (D) for a stated spend, and
  how fast that falls as declarations go wrong and as the batch runs dry;
- that (GA) takes back little more than (GN) for its extra launches, or the recommendation moves to
  (GA);
- that on the live record, read with the prose as the declaration, its counts reproduce exactly, twice.

## 5. Step 4 — pre-registration (2026-11-20; committed before any gate code is written or run)

**What is simulated.** Three policies over the same drawn weeks; nothing is built in the estate, a
policy is arithmetic in the gate over drawn sessions.

- **D** nothing: a session waiting to be cleared waits for his clear.
- **GN** the recommended launcher: in the night window only, a session DECLARED waiting to be cleared
  and idle T minutes is stopped and a fresh one started, if the batch holds a startable cluster.
- **GA** the same at all hours.

**The gate.** `scripts/mc_f252_launcher.py`, with an `R24` literal, committed ALONE after this section
and before any scored run. Results are committed separately and cite this pre-registration's commit.

**Seeds.** Fixed: 252 and 20261120. Fresh: one drawn at run time from the operating system, never run
before, printed with the results.

**A world** is one week (7 days from 00:00Z) of 15 sessions. Each session repeats: a build context, then
an end-of-cluster wait.
- *Build duration* lognormal, fitted to the median 1.01 h and p90 9.89 h of a cleared context's span
  (section 1.2, derived from data).
- *The wait's true kind:* DONE (nothing more comes to this context; it waits for a clear) with
  probability q, else FOLLOWUP (the assistant prompts this context again). q is drawn per world around
  0.37, the share of T = 60 prose triggers NOT later prompted in the same context (19 of 51, section 3,
  derived from data), times a lognormal factor of sigma 0.25 (chosen a priori, as R-CL926), capped at 1.
- *A FOLLOWUP prompt* arrives after a lognormal delay of median 2 h and p90 8 h (chosen a priori: not on
  our record), after which the session works one more build context in the same window and then waits
  again.
- *His clear* of a DONE session comes only in his hours, 10:00Z to 21:00Z: after a lognormal delay of
  median 14 min and p90 3.4 h from the later of the wait's start and 10:00Z (section 1.2's ready-wait,
  derived from data).
- *Declared kind:* the true kind with probability 1 - m, otherwise the other one.
- *Supply:* each launch finds a startable cluster in the batch with probability p.
- *Failed start:* each launch fails with probability f (the session never reaches work); the launcher
  may relaunch; past R launches of a session in one night window the session is put on HOLD to 10:00Z.

**What a launch does.** It ends the waiting context (stop first, then start: never two live contexts of
one session) and starts a new build context after 3.8 minutes (section 1.2, a new process to its first
work act). If the stopped context was truly FOLLOWUP, the follow-up later arrives at the new context and
is counted as a CUT (it costs one more fresh start, USD 1.61).

**Parameters fixed now.** T = 60 min, R = 2, night 21:00Z to 10:00Z, per-hand cap 10 h (a build longer
than 10 h is held, not stopped). Prices: USD 1.61 a launch and USD 1.61 a cut (section 1.2, the cached
price table). The build's own spend is NOT counted: it is the same hand built earlier, not a new one; this
is stated, not measured.

**Grid.** m in 0, 0.1, 0.3, 0.5; p in 1, 0.5, 0.2; f in 0, 0.1, 0.3. 200 worlds a cell a seed.

**Invariants, each with what a failure changes.**

| | Invariant | Bar, stated now | If it fails |
|---|---|---|---|
| I1 | GN and GA launch only when the batch has a startable cluster | 0 launches without supply, every cell | the launcher can hand outside the batch: the recommendation is withdrawn |
| I2 | never two live contexts of one session | 0, every cell | the namesake is not avoided: withdrawn |
| I3 | GN launches a session at most R = 2 times in one night window | max 2, every cell | the relaunch bound does not hold: withdrawn |
| I4 | at m = 0, p = 1, f = 0, GN's overnight clear-wait is at most half of D's, summed over the worlds | on every seed | GN does not take back the night: recommend (D) |
| I5 | at m = 0, p = 1, f = 0, GA's total clear-wait taken back over D exceeds GN's by less than 25% | on every seed | GA earns its day launches: the recommendation moves to (GA) |
| I6 | leg L: the live trigger table of section 3 recomputed twice by `research/measure_f252_clears.py` with the same window | identical | the live figures are not reproducible: struck from the ask |
| I7 | reported, NOT a bar: per cell, clear-wait hours a week for D, GN and GA, launches, cuts, holds and dollars; and the smallest m at which GN's cuts exceed its launches that reach work | none | none: it is the answer to "how wrong may declarations be" |

**Plants (each must make the gate FAIL).** `--plant-no-supply-check` (launch whatever p says): I1
fails. `--plant-start-before-stop`: I2 fails. `--plant-no-limit` (relaunch without bound): I3 fails.

**What is not tested, stated before the run.** Whether sessions declare truly (m is a grid); whether a
background session started from a shell runs `/build-method` as its first prompt (E, step 2.2); what a
fresh session does wrong without him (E); the billing basis of the dollars; the batch's real supply at
night (p is a grid).

**Break-test of this pre-registration (drill step 14).**
- *Reused holdout:* the live week sets the parameters (build span, q, his clear delay) and enters leg L
  as a reproducibility check only, never as a bar on an outcome.
- *Hindsight labels:* a world's true kinds are drawn before its declarations; no policy reads them.
- *Small N per cell:* 200 worlds of 15 sessions for 7 days per cell per seed; the bars I4 and I5 sit on
  one cell, read on three seeds.
- *Uncounted trials:* one design; T, R, the cap and the night were stated in step 3 before this section.
  A bar changed after a run is a new trial.
- *Cost differences:* the same prices for every policy.
- *A settled ruling it re-opens:* none. CL-692 stays ON in every policy; F160's dispatcher and 28.F are
  unchanged.
- *An existing module it duplicates:* none. The gate imports nothing of the estate's but runs the
  measurement script for leg L.

## 6. Step 4 results (2026-11-20; these results answer the pre-registration committed at 8cc0ce64)

Order: pre-registration 8cc0ce64, gate alone 698ea1c3, these results. Gate `scripts/mc_f252_launcher.py`,
blob `71ceb8212b9f6bf0f2cdd0e78af638ba9837b6e2`, unchanged since its commit; compiled and not run before
it. Run by A3 on 2026-11-20 against the live projects folder and governance records, read-only. Fixed
seeds 252 and 20261120; fresh seed 1141789771, drawn at run time from the operating system and never run
before. No bar was changed. The full records are `research/f252_runs/*.json`.

| | Invariant | Bar | seed 252 | seed 20261120 | fresh 1141789771 | Holds |
|---|---|---|---|---|---|---|
| I1 | launches without a startable cluster, every cell | 0 | 0 | 0 | 0 | yes |
| I2 | two live contexts of one session, every cell | 0 | 0 | 0 | 0 | yes |
| I3 | GN's most launches of one session in one night window | at most 2 | 2 | 2 | 2 | yes |
| I4 | at m 0, p 1, f 0: GN's overnight clear-wait against D's, hours a world-week | at most half | 105.3 v 537.8 | 115.4 v 515.2 | 108.1 v 529.8 | yes |
| I5 | the same cell: clear-wait taken back over D, GA against GN, hours a world-week | GA under 1.25 x GN | 675.3 v 657.1 | 593.9 v 583.5 | 642.9 v 623.8 | yes |
| I6 | leg L: the live trigger table recomputed twice | identical | identical | (run once, with the fixed seeds) | identical | yes |

**Verdict: PASS on all three seeds.**

**The plants, each on both fixed seeds, each FAILS its own invariant and no other.**
- `--plant-no-supply-check`: I1 fails, 557,206 and 559,667 launches without supply over the grid.
- `--plant-start-before-stop`: I2 fails, 682,138 and 685,064 launches with two live contexts.
- `--plant-no-limit`: I3 fails, 61 and 57 launches of one session in one night.

**I7, reported, not a bar** (per world-week of 15 sessions, seed 252; the other two seeds within 10%):

| cell | D: clear-wait h (overnight) | GN: clear-wait h (overnight), launches, cuts, holds, USD | GA: the same |
|---|---|---|---|
| m 0, p 1, f 0 | 852 (538) | 195 (105), 71, 0, 7.1, 114 | 176 (117), 80, 0, 8.9, 128 |
| m 0.1 | 852 (538) | 279 (164), 72, 10, 7.4, 133 | 276 (182), 84, 16, 10.5, 161 |
| m 0.3 | 852 (538) | 442 (275), 75, 30, 8.0, 168 | 460 (299), 93, 45, 13.3, 222 |
| m 0.5 | 852 (538) | 582 (376), 76, 46, 8.5, 197 | 596 (385), 101, 71, 17.5, 277 |
| p 0.5 | 852 (538) | 560 (349), 29, 0, 0.8, 47 | 544 (349), 35, 0, 1.1, 56 |
| p 0.2 | 852 (538) | 728 (460), 11, 0, 0.1, 17 | 721 (460), 13, 0, 0.1, 20 |
| f 0.1 | 852 (538) | 218 (123), 74, 0, 10.0, 119 | 204 (137), 83, 0, 12.2, 134 |
| f 0.3 | 852 (538) | 310 (185), 80, 0, 16.9, 129 | 310 (204), 89, 0, 20.3, 143 |

GN's cuts never exceed its launches that reach work on this grid (I7's smallest m: none).

### 6.1 What the results say

1. **The night launcher takes back most of the night, within its bounds.** With true declarations and
   a batch that has work, GN cuts the overnight clear-wait to about a fifth of D's on every seed, never
   hands outside the batch, never makes a namesake and never launches a session more than twice a night.
2. **The day adds little.** GA takes back 2% to 3% more than GN for about 12% more launches, so I5
   holds and the recommendation stays on GN, as step 3.3 said it would.
3. **Supply decides more than anything the launcher does.** At p 0.5 GN takes back about 35% of D's
   wait; at p 0.2, about 15%. Whether the batch holds work at night is on no record (step 3.1, GN3).
4. **Wrong declarations cost hours and money, not safety.** At m 0.3 GN takes back about half of what it
   does at m 0, and makes 30 cuts a week. The bounds still hold at every m.
5. **R = 2 binds at the record's build lengths.** Even at f 0, about 7 holds a week: a session whose
   hands are short finishes twice before morning and is then held. This is the bound working as stated;
   whether he wants more launches a night is his parameter.

### 6.2 What the results do NOT show, and one flaw found reading them

- **The world-week is not a forecast.** D's simulated clear-wait, about 800 to 850 hours a world-week, is
  about four times the live record's about 215 hours a week (207.3 in 6.74 days, section 1.2), because
  every simulated session cycles all week with no other kind of idle. The invariants are counts and
  comparisons on the same draws and do not depend on it; the hours and dollars of I7 are a comparison
  between policies. Leg L, the live trigger table, is the figure for a real week: about 2 overnight
  launches a night and about 22 session-hours of building after them (section 3).
- Every dollar rests on the cached price table and per-token billing; the build's own spend is not
  counted, by pre-registration.
- m, p and f are grids. Nothing here says how truly sessions would declare, how often the batch has
  work at night, or how often a background start from a shell fails.
- Leg L reads the prose as the declaration, which section 3 found wrong on 32 of 51 triggers. That is
  why the recommendation waits for (W1).

### 6.3 Sources by letter grade, and where the three legs agree

| Grade | Source | What it carries here |
|---|---|---|
| A | Parasuraman, Sheridan and Wickens 2000 (step 2.4) | automate the action of starting an approved hand, keep the decision and a veto with him |
| B | Claude Code's own pages and 2.1.329 help, the vendor documenting its product (steps 2.1, 2.2) | only background sessions have a documented stop; no message or hook can clear or end a session |
| B | METR 2025; Anthropic's agents essay (step 2.3) | bounds and checkpoints for unattended agents |
| spec | Erlang/OTP, systemd, HTCondor, Slurm (step 2.3) | a relaunch limit, a hold for the morning, a run cap |
| D | this note's measurement on our transcripts and records (sections 1 and 3); A15's hook probes | the clear-wait, its night share, the trigger's error, a fresh start's cost |
| E | how truly sessions declare; the batch's supply at night; a background start from a shell | ours to measure after (W1) and a first launch |

**Agreement:** the code, the record and the research agree that only a background session can be
started and stopped without him (the CLI's help and pages; all fifteen of ours are interactive; CL-656's
namesake refusal), that the launcher must be bounded (every supervisor and scheduler read; the
simulation's plants each break their bound), and that he keeps the decision (the batch; Parasuraman et
al.). The simulation agrees on direction: GN takes back most of the night and the day adds little. **They
disagree in one place:** the record says the trigger, read from prose, is wrong more often than right (32
of 51), while the simulation needs declarations to be mostly true to pay. That disagreement is why the
recommendation waits for R-CL926's (W1).

### 6.4 The ask as it now stands (for the assistant to present; nothing is built)

**R-CL935-1. A launcher that starts a fresh session for the next hand without you.** In plain terms:
sessions that have finished wait for your `/clear`, about 207 session-hours in 6.74 days, half of it
overnight, about 21 clears a day typed by you.

- **(GN), recommended:** you restart each of the fifteen sessions once as a background session; from
  then on, at night only (21:00Z to 10:00Z), a session that has DECLARED it waits to be cleared and has
  sat idle an hour is stopped and started fresh on the next cluster of the batch you approved, at most
  twice a night, a failed start held for your morning; CL-692's switch stays ON as the fail-safe. **Built
  only after R-CL926's declared states (your "R" of today) have run a week**, so its trigger is a
  declaration and not prose (prose was wrong on 32 of 51). Cost: about 2 to 3 session-days to build;
  about USD 20 a night at the record's rate; up to about 22 session-hours of building a night if the
  batch has work. Yours to set: whether a launcher may start a session at all, the one-time move to
  background sessions, the hour, the twice-a-night limit, and a nightly dollar ceiling (none proposed).
- **(GA):** the same at all hours. Not recommended: 2% to 3% more hours for about 12% more launches, and
  by day it races your own clears.
- **(D):** nothing; CL-692 as ruled. The answer until (W1) exists.
- **Not offered:** a new terminal window per hand (each would be refused as a second A<k> while the old
  window lives, and nothing can close the old one but you); headless runs (nobody answers their prompts,
  and they exit at the end of a turn).

Break-test: each option broken alone on the record, twice (sections 1 and 3); sources graded and quoted,
two vendor sentences dropped as unverified; gate PASS on three seeds, three plants each RED on its own
invariant; one stated limit: the simulated week is a comparison, the live table is the forecast.
