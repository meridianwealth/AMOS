# R-CL926-3 — part (3) of R-CL926-1: a mid-build check, not an idle timer (F250-IDLE-SESSION-WAKE)

**Four-step: step 1 of 4**

Row CL-926, part (3) only. Session A15, worktree wt-A15, 2026-11-20. Handed by amos-assistant on Hussain's
direction of 2026-11-20 (ledger 0f00d029), verbatim: *"4 hours is a bit too much considering every build lasts
30 minutes or so? we should be checking to see if the build assigned is working as it should and the pace is going
so mid build we should be checking."* and *"check properly with these directions first and bring back a more
refined proposal"*. Parts (1), (2) and (4) were ruled (R) (ledger 199f1283) and are built after this note's ask;
nothing of part (3) is built before he rules on it.

**The gap (R3), as his direction widens it.** Nothing reads a RUNNING build's pace or soundness while it runs.
A build that stops mid-way, or goes the wrong way, is seen when a person or the assistant happens to message the
session, or when its close comes back red. A14's note (`research/R-CL926-idle-session-wake.md`) measured idle
sessions; this note measures builds.

## 1. Step 1 — each option broken alone, on our own records (2026-11-20)

### 1.1 What was measured, and how

All figures are **derived from data**: the transcripts of wt-A1 to wt-A15 under the Claude projects folder, the
live tree's `data/governance/close_queue.jsonl` and `data/health/fix_loop/agent_events.jsonl`, the commits at
HEAD 27ace47f (their `Commit-Session` trailer), and amos-assistant's own transcripts, from 2026-11-13T20:09Z (the
coordinator block's day 0, as A14) to 2026-11-20T13:49Z. Scripts, committed with this step:
`research/measure_cl926_3_midbuild.py` (a, b, c) and `research/measure_cl926_3_assistant_wake.py` (d).

**A build** is one (session, cluster): from the first prompt that HANDS the cluster (the prompt names it in full
and carries "HANDED", "you are handed", "YOUR NEXT CLUSTER", "your hand" or "hand you": chosen a priori from the
words the hand messages use) to that session's first `submitted` row for the cluster. 159 hands were found;
**87 reached a submit** and are the base below. Idle episodes and their kinds are A14's, by A14's patterns
verbatim (an end of turn to the next prompt, at least 5 minutes).

### 1.2 (a) How long a build lasts — is "about 30 minutes" true?

| From the hand to | n | p10 | p25 | median | p75 | p90 |
|---|---|---|---|---|---|---|
| the first commit naming the cluster's F-number | 66 | 6.7 min | 12.5 | **29.2** | 63.5 | 205.8 |
| the last such commit before the submit | 66 | 36.5 | 48.3 | 98.6 | 345.2 | 1,623 |
| the close submit (wall clock) | 87 | 39.7 | 67.4 | **99.1** | 552 | 1,626 |
| the close submit, less the session's own idle | 87 | 22.0 | 37.9 | **62.3** | 133.3 | 229.0 |

**His "about 30 minutes" is the time to a build's first commit** (median 29 minutes). The whole build, hand to
submit, is a median 62 minutes of the session working and 99 minutes of wall clock, with a long tail: a tenth of
builds run past 27 hours. **The median build is idle half of its own span** (median idle share 0.50). 21 of 87
builds landed no commit naming their F-number (door lines, notes and ledger commits name rows, not clusters, so
this undercounts commits; it does not count builds with none).

### 1.3 (b) What a stalled or wrong-going build looked like, and how long before anyone noticed

**Stalled.** Idle inside the 87 builds, by the session's own last words (A14's kinds):

| kind | episodes | hours | median min | p90 min | over 30 min |
|---|---|---|---|---|---|
| CLEAR (waits to be cleared) | 68 | 166.8 | 49.5 | 488 | 51 |
| HUSSAIN (waits on him) | 37 | 91.8 | 23.7 | 604 | 15 |
| **NEXT (names its own next step)** | **52** | **80.4** | **32.3** | **148.7** | **26** |
| NONE (no pattern) | 146 | 232.9 | 13.0 | 82.3 | 47 |
| PEER (waits on the assistant, a peer, a queue) | 143 | 73.3 | 10.4 | 47.8 | 22 |

A build stalled with its next step known (NEXT) stood a **median 32 minutes, p90 2.5 hours**, before something
woke it: the assistant (33.6 h of the 80.4), a prompt typed at the terminal (21.2 h), a restart (18.5 h), its own
task (6.8 h). **That is the time to notice today: whoever next messaged it.** Under a build whose median working
time is 62 minutes, one NEXT stall of median length is half a build again.

**Wrong-going.** The one record of a build that went wrong is a close that came back red: **17 of 87 builds**,
read a **median 47 hours after the submit** (p25 23 h, p90 92 h). That delay is the close queue's, after the
build; nothing on record says a build was going wrong WHILE it ran. Mid-build, wrong-going is not measured
because nothing records it.

### 1.4 (c) What is readable mid-build without asking the session

| Signal | Where | Timed? | Coverage on the record |
|---|---|---|---|
| commits | `Commit-Session` trailer | to the second | 66 of 87 builds; median 4 a build |
| builder progress rows | `agent_events.jsonl` (`on` + `at`) | to the second | 432 rows in all, ever: sparse |
| claims (claim, wait, release) | `fold_claims/claims.jsonl` | **date only** (`on`) | every build; cannot time within a day |
| close-queue rows | `close_queue.jsonl` | to the second | the end of a build only |
| transcript turn times | the session's own transcript | to the second | complete; read-only on disk |
| the stall reader | `tools/stall_reader.py` | p90 thresholds of each record's own history | today: hand silence p90 1.8 h, n = 3,401; close p90 70.6 h, n = 111 |

**Measured: does silence in the records find a session that is not working?** At every 5 minutes inside each of
the 87 builds, the truth is whether the session was idle (from its transcript), and a records-first reader flags
it when its newest commit, progress row or close row is at least T minutes old:

| T (minutes of record silence) | share of truly-idle instants flagged | share of flagged instants truly idle |
|---|---|---|
| 15 | 0.916 | 0.860 |
| 30 | 0.848 | 0.879 |
| 45 | 0.792 | 0.886 |
| 60 | 0.752 | 0.894 |
| 90 | 0.696 | 0.900 |
| 120 | 0.657 | 0.903 |

Record silence finds an idle session well, with no model and no question asked of the session. **It cannot say
WHY it is idle**: of the 645 idle hours inside builds, 80 (12%) are NEXT; the rest wait on a clear, on Hussain, on
a peer, or say nothing (1.3). Silence alone is A14's break a1 again, inside builds.

### 1.5 (d) The price of waking amos-assistant, measured on its own transcripts

1,007 assistant turns over 6.74 days, read from the usage block of each call; priced with the same cached Opus
5.5 list table A14 used (input USD 4, cache read 0.20, one-hour cache write 8, output 20, per million tokens; not
fetched live; per-token billing assumed; Fable and Sonnet calls are priced on the same table, so this overstates
them):

| turns | n | median USD | p90 USD | context per call, median |
|---|---|---|---|---|
| all | 1,007 | 0.235 | 0.731 | 377,492 |
| at most 3 calls (a wake that finds little) | 776 | 0.172 | 0.388 | 518,485 |
| **warm: under 60 min since its last turn** | 986 | 0.228 | 0.656 | 392,193 |
| **cold: 60 min or more since its last turn** | 11 | **4.588** | 5.711 | 534,703 |

**The assistant's context is larger than the sessions' A14 measured** (377k to 518k per call against 210k to
282k), and **a cold wake costs about twenty times a warm one.** Today the assistant almost never pays the cold
price (11 of 1,007 turns) because something wakes it at least hourly while people work. All its turns together
cost about USD 56 a day on this table.

### 1.6 Each option, broken alone

**(T15) the assistant checks every 15 minutes.**

- *Price:* 96 wakes a day, always warm: about USD 16.5 a day at the short-turn median, USD 37 at its p90.
- *Break: it pays a model to read what a script reads.* Every signal it can read without asking the session
  (1.4) is a file a script reads for nothing. Of the 96 wakes a day, most fall in builds that are working or
  idle for a reason no wake can end (1.3, 88% of mid-build idle is not NEXT).
- *Break: each wake grows the assistant's own context,* which is already 377k a call, and so raises the price of
  every later turn until it is cleared (CL-692's standing rule clears it; more wakes, more clears).

**(T30) every 30 minutes.** 48 wakes a day, warm, about USD 8 to 19 a day. Sees a median build (99 minutes) about
three times. *Break:* the same as T15 at half the price: a model reading files, and blind to why a session is
idle.

**(T60) every 60 minutes.** *Break, and the decisive one: 60 minutes is the cache's lifetime.* When nothing else
has woken the assistant in the hour, which is the night, every wake is COLD, about USD 4.6 (1.5): up to 24 x 4.6
= about USD 110 a day for the coarsest of the three intervals. An interval at or past the cache's lifetime is the
worst of both: slow to notice and dearest per wake.

**(E) events with a slow timer behind.** *Break: a stall is an ABSENCE.* A build that stops emits nothing; there
is no event for "nothing happened". Commits time well, but 21 of 87 builds named none; claim rows carry a date and
no time (1.4), so a claim taken or released cannot be ordered within a day; progress rows are sparse. Events
serve part (4) (a release telling its waiters) and do not see a stall at all; only the timer behind them does.

**(R) a records-first reader in code, messaging only on a named stall signal.** *Price:* nothing per check: the
reader is a script, as `tools/stall_reader.py` already is. *Break: on silence alone it is wrong most of the time
about what to do* (1.4): it finds idle sessions with precision 0.88 at 30 minutes, but 88% of their idle hours are
waits no message can end. It needs each session's declared state, which is exactly part (1), ruled and not yet
built. *Break: where its message lands.* If it wakes the assistant on every flag it pays a model for each false
alarm; if it messages the session directly it bypasses the assistant's routing (addendum 1134 routes asks
through the assistant, not this). *Break: the stall reader's thresholds are p90s of all history* (1.8 h hand
silence), four times a median build's working time; a mid-build check at that threshold notices after most
builds have ended.

**(W) "working as it should" — what can it be checked against, mid-build?**

- *The hand's own plan* (the progress row's `next`): 432 rows in all, so most builds have no plan on record to
  check against.
- *The pre-registration:* only four-step research has one; most builds are fixes under the drill, without one.
- *Focused tests:* the session's tree has uncommitted work mid-build; running its tests from outside reads a
  moving tree and costs minutes of CPU per check. Nothing on record shows a mid-build test run catching a fault
  the close later caught.
- *What is checkable for nothing:* pace against the record's own spread (time to first commit, median 29,
  p90 206 minutes; working time, median 62, p90 229), and declared state against silence.
- *Break: wrong-going is not on any record mid-build* (1.3). A check of soundness has nothing measured to stand on;
  only pace does.

**(d) nothing / A14's 4 hours.** A 4-hour timer misses the median build whole (99 minutes) and pays the cold price
on every night wake (1.5). NEXT stalls of median 32 minutes go on as now.

### 1.7 What step 1 hands to step 2

1. Pace is measurable from records at no model cost; soundness mid-build is not on any record.
2. The price of a model check turns on the cache's lifetime, not on the interval's length: under 60 minutes it is
   warm and about USD 0.17 to 0.23; at or past it, about USD 4.6.
3. Silence finds idle sessions but not stalled ones; the declared state of part (1) is what separates them.
4. For step 2: what is known about heartbeat and watchdog intervals against the cost of a check, about cheap
   pre-filters in front of costly checks, and about checking a worker's progress against its own plan.

### 1.8 Hook probes made for this row (Claude Code 2.1.329, 2026-11-20)

Not an option, a fact the options rest on, settled by test as the hand asked. Scripts in
`research/cl926_hook_probes/`; scratch project, `claude -p --model haiku`, about USD 0.02 in all.

- A Stop hook printing `{"decision": "block", "reason": ...}` RE-PROMPTS the session: 3 blocks in a row ran 3
  re-prompts (result `STEP3`, 4 turns), so Claude Code does not cap the chain; `stop_hook_active` is false on the
  first Stop and true after; `prompt_id` is the same across the chain.
- An `asyncRewake` hook on STOP that exits 2 WAKES an idle session: it slept 8 s after the first turn ended and the
  session ran a new turn about 10 s after it had stopped, answering the hook's stderr. This is the first
  confirmation on record of what F151's LEFTOVERS left open (ledger, addendum 1135).
- Limits: haiku, one run each, a headless stream-json session, idle no longer than 60 s.

## 2. Step 2 — research at each break, sources quoted from full text (2026-11-20)

**How it was read.** Our own record by this session directly: `adaptive_apex/governance/stall_reader.py` (its
docstring, read whole), and the CL-692 and addendum 1134 rulings as A14's note quotes them (step 2.1 and 2.2 there,
not re-read here). The outside literature by one research leg (full text where reachable), then every quote this
step leans on was re-read word for word by a second, separate fetch. **FOUND** below means that second read found
the string exactly. Four sources the leg read from PDF text extraction could not be re-read (the PDFs have no text
layer the fetch could read) and are **NOT USED**: Chandra and Toueg 1996, Hayashibara et al. 2004, Viola and Jones
2001, Ananthanarayanan et al. 2010 (Mantri). What they were reported to say is not leaned on anywhere below.

### 2.1 Our own record: the stall reader already exists, and so does its threshold rule

- `adaptive_apex/governance/stall_reader.py` is *"the coordinator's duty 2, CATCH STALLS FIRST, as code with no
  model"*. It reads exactly step 1.4's signals: *"ACTIVITY is any timed record by that session: a commit carrying
  its `Commit-Session` trailer, a row on the builder progress log (F148), or a close-queue event it submitted."*
- Its thresholds are ruled, not chosen: *"THRESHOLDS FROM EACH RECORD'S OWN HISTORY (duty 2's words), never a
  guess"*, at *"QUANTILE = 0.90"*. Today that reads 1.8 h for hand silence (step 1.4).
- It already knows its own blind spot: *"a hand waiting on a ruling reads as silent here, and the coordinator (who
  carries the ruling) reads why."* That is step 1.4's finding (silence cannot say why), stated in the code.
- It runs **only when the coordinator acts** (*"whenever the coordinator acts"*): nothing runs it on a timer.

**So the mid-build check is not a new reader.** Any option that reads records in code duplicates this module
unless it extends it. Break-test item "an existing module it duplicates" applies to every option of step 1 that
reads records.

### 2.2 Outside sources, graded

| Grade | Source | Verbatim (re-read FOUND) | Scope, and whether it transfers |
|---|---|---|---|
| A | Drew, B.J. et al. 2014, "Insights into the Problem of Alarm Fatigue with Physiologic Monitor Devices", *PLOS ONE*, doi:10.1371/journal.pone.0110274 | "88.8% of the 12,671 annotated arrhythmia alarms were false positives." | ICU monitors and human responders. What transfers is the base rate: our silence flags are about 12% real stalls (step 1.4), worse than the ICU's. That a model checker tires as a nurse does is NOT shown |
| A | Dean, J. and Ghemawat, S. 2004, "MapReduce: Simplified Data Processing on Large Clusters", OSDI '04 (usenix.org, full HTML) | "The master pings every worker periodically." ... the sort "takes 44% longer to complete when the backup task mechanism is disabled" | Liveness by a CHEAP periodic ping; acting on slow workers pays. Tasks there are interchangeable and safe to duplicate; a coding session holding a claim is neither. The 44% is one benchmark |
| A | Mogul, J.C. and Ramakrishnan, K.K. 1996, "Eliminating Receive Livelock in an Interrupt-Driven Kernel", USENIX (full text; re-read FOUND by A14's note, step 2.3) | "During low loads, packet arrivals are unpredictable and we use interrupts to avoid latency." | THE OTHER WAY for events alone: polling wins under overload. A dozen sessions is far from overload, so it argues for events here, with a poll behind |
| B | Beyer, Jones, Petoff and Murphy (eds.) 2016, *Site Reliability Engineering*, ch. 6 "Monitoring Distributed Systems" (sre.google, full chapter). Google sells cloud and SRE services | "Every page should be actionable." "If a page merely merits a robotic response, it shouldn't be a page." "such frequent measurements may be very expensive to collect, store, and analyze." | The costly reader there is a human on call; here it is a model turn. What transfers: a wake of the costly reader should need its judgement, and what a script can do, a script should do |
| B | Chen, L., Zaharia, M. and Zou, J. 2023, "FrugalGPT", arXiv:2305.05176v1 (full HTML). Self-published preprint; the authors sell nothing, so B for unreviewed | "FrugalGPT can match the performance of the best individual LLM (e.g. GPT-4) with up to 98% cost reduction" — and against: "However, FrugalGPT is unsure if the first LLMs are correct, resulting in the need to query all LLMs in the chain." | A cheap stage in front of a costly model cuts cost when the cheap stage is sure; when it is unsure, every stage runs and nothing is saved. The 98% is on one dataset with a trained scorer; we have 87 builds and no labelled stall set |
| E | whether a scripted filter in front of a model check finds the stalls a model would; the right interval | none on record | ours to simulate (step 4) and then to measure after a build |

### 2.3 What the sources support, and what they do not

**Support.** (1) A cheap check in front of a costly one, where the cheap one is enough most of the time (Dean and
Ghemawat's ping; FrugalGPT's cascade; SRE's "robotic response" rule). (2) A costly reader woken mostly for
nothing degrades or wastes (Drew's 88.8%; SRE). (3) Events at low load, a poll behind them (Mogul, read with A14's
step 2.3 sources: Kubernetes, Slurm, ZooKeeper).

**Do not support.** No source prices a check like ours or gives an interval derived from a price; the interval is
ours (step 1.5 found the price turns on the cache's 60 minutes, which no source knows of). No source measures what
a scripted filter misses against a full model reading of a stalled agent: FrugalGPT's own limit is that an
unsure first stage saves nothing. And no source checks a worker's SOUNDNESS mid-task; the straggler work checks
pace only (step 1.6 (W) found the same in our records).

### 2.4 What step 2 hands to step 3

1. Extend `stall_reader`, do not build beside it: its signals and its p90 rule are ruled and running by hand.
2. The scripted stage must be SURE before the model is woken, or the cascade saves nothing: silence alone is not
   sure (12%); silence plus a declared RUNNABLE state (part 1) is the candidate for sure.
3. Pace is the checkable thing; soundness mid-build has neither a record nor a source.
4. Any model wake must fall inside the cache's hour, or it pays the cold price (step 1.5).

## 3. Step 3a — the refined set (2026-11-20; no recommendation yet)

Steps 1 and 2 change what part (3) is for. **Parts (1) and (2), ruled, change the problem part (3) faces:** once a
session declares its state at every turn's end and a RUNNABLE session is sent straight back by its own Stop hook,
the NEXT stall of step 1.3 (median 32 minutes) is ended at its source, while the cache is warm, for about USD 0.20
(A14's step 2.2). What is left for a mid-build check is what a session's own hook cannot see: **a session that is
not ending turns at all** (killed, crashed, a tool call hung), **a loop part (2) has already named**, a **build
running slow against the record's own pace**, and a **declared wait whose event has passed**.

The options, refined:

- **(K) a code check on a short timer, a model only on a named signal.** `stall_reader` gains a mid-build reading
  and is run every few minutes by a waiter process (the `close_rearm` pattern: an `asyncRewake` hook on
  amos-assistant's own Stop, now confirmed to wake an idle session, step 1.8). It reads, for free: the declared
  states (part 1's record), each session's transcript activity time, commits, progress rows and claims. It wakes
  the assistant ONLY when it names one of: DEAD (an open hand, a RUNNABLE or mid-turn session, no transcript
  activity past a threshold), LOOP (part 2's cap reached), SLOW (no commit past the record's p90 time to first
  commit, while declared RUNNABLE), EVENT_PASSED (a declared wait whose named event has happened). The assistant
  then decides whom to message, as it does now (addendum 1134's routing unchanged).
- **(K+S) (K), plus a model sweep at an interval under the cache's hour while any build is open.** The sweep is
  the assistant reading the open builds against their plans (progress `next`, the hand) for soundness.
- **(T30o) a model check every 30 minutes, only while a build is open,** reading what (K) reads, by itself.
- The baselines of step 1: **(T15), (T30), (T60)** always on; **(E)** events with a slow timer; **(d)** nothing,
  that is, parts (1), (2) and (4) alone.

(K), (K+S) and (T30o) are new since step 1, and each is broken on the stores in the next commit before any
recommendation.

## 4. Step 1 again — the options step 3a added, each broken on our records (2026-11-20)

**One more measurement for this step**, derived from data by `research/measure_cl926_3_step1b.py` (the same 87
builds, the same records): gaps INSIDE a turn of at least 30 minutes (a hung tool or model call, which part (2)'s
Stop hook never sees): **0 in 87 builds**. A foreground tool call is capped at 10 minutes by the harness, so a hung
call ends its own turn. Builds with no F-numbered commit by the record's p90 time to first commit (205.8 min):
**27 of 87, 21 of them with no such commit at all** (door lines, notes and ledger commits name rows, not
clusters). **At least one build was open for 100% of the window; 5.07 open at once on average.**

### 4.1 (K) a code check on a short timer, a model only on a named signal

- *Break: two of its four signals have little to fire on.* DEAD by a hung turn: 0 in 87 builds. A session that is
  gone is `stall_reader`'s STOPPED_HOLDER already (6 on today's reading, all prod-* names from before the A1..A15
  renaming). LOOP is named by part (2) itself, with no reader needed.
- *Break: SLOW by commits is wrong a quarter of the time.* 27 of 87 builds pass the p90, and 21 of those simply
  name no F-number in any commit. SLOW must read the transcript's activity and the declared state, not commits.
- *Break: it needs a process that runs between turns.* The waiter pattern exists (`tools/hooks/close_rearm.py`),
  and an `asyncRewake` Stop hook now wakes an idle session (step 1.8). A waiter dies with its session or at its
  12-hour deadline and re-arms at the next Stop, so an assistant idle more than 12 hours has no check: CL-599's
  hourly page is the backstop the close waiter already relies on.
- *What it costs:* nothing per check; per signal, one assistant wake, warm (about USD 0.17 to 0.23) by day and
  cold (about USD 4.6) at night unless another wake came within the hour (step 1.5).

### 4.2 (K+S) (K) plus a model sweep under the cache's hour while builds are open

- *Break: "while builds are open" is always.* A build was open 100% of the window, so the sweep is (T30) or (T45)
  always on: 48 warm wakes a day at 30 minutes, about USD 8 to 19 a day.
- *Break: the sweep's soundness reading has nothing to read against* (step 1.6 (W): 432 progress rows ever; no
  pre-registration for most builds; no source checks soundness mid-task, step 2.3). Its value is unmeasured (E).

### 4.3 (T30o) a model check every 30 minutes, only while a build is open

- *Break: it equals (T30).* A build is always open, so the condition saves nothing.

## 5. Step 3b — the recommendation, stated before any pre-registration (2026-11-20)

**Recommended: (K). Check every running build every 5 minutes, in code, at no model cost; wake amos-assistant only
when the code names a stall; never wake it on a timer.**

1. **What runs.** `stall_reader` gains a mid-build reading (not a second reader, step 2.1). A waiter process (the
   `close_rearm` pattern, an `asyncRewake` hook on amos-assistant's Stop, step 1.8) runs it every **5 minutes**.
   5 minutes is chosen a priori: it is step 1's sampling step, finer than every threshold read, and a check costs
   no model call, so a finer step costs only CPU.
2. **What it reads.** Part (1)'s declared states; each session's transcript activity time (its file's newest event:
   the truth step 1.4 scored against, free to read); commits; progress rows; claims; the close queue.
3. **When it wakes the assistant**, each a named signal, and nothing else:
   - **STALLED**: a session with an open hand, declared RUNNABLE at its last turn's end, whose transcript has been
     silent for at least **15 minutes**. 15 is chosen a priori: the smallest row of step 1.4's table (silence
     finds idle at 0.92 recall, 0.86 precision), and half the median time to a first commit (step 1.2). Part (2)
     re-prompts a RUNNABLE session at its turn's end, so this fires on what part (2) cannot reach: a re-prompt cap
     reached, a session killed or exited, a misdeclaration.
   - **LOOP**: part (2) named a session to the assistant (its cap of two reached). Read from part (2)'s record.
   - **EVENT_PASSED**: a session declared WAITING on a named event that the records show has happened (a claim
     released, a close finished, a ruling recorded) and the session has not run since.
   - It **never** wakes for a session declared WAITING on Hussain or WAITING to be cleared.
4. **What the assistant then does** is unchanged: it reads the signal and messages the session or Hussain by the
   routing of addendum 1134.
5. **"Working as it should"** is checked against **pace** only: transcript activity and the declared state. A
   check of soundness mid-build is NOT recommended: nothing on record or in the sources has a mid-build soundness
   signal to read (steps 1.3, 1.6 (W), 2.3). The close remains the soundness check.

**Reasons.** The scripted stage is SURE before the model is woken, which is FrugalGPT's condition for a cascade to
save anything (step 2.2): declared RUNNABLE plus silence, not silence alone (silence alone is 12% stalls, step
1.4). It extends the ruled reader rather than duplicating it (step 2.1). It pays a model only on a signal, so its
price does not grow with the check's frequency, and the check can be finer than any affordable model interval.

**Expected daily spend, and its basis.** Per signal, one assistant wake: warm about USD 0.17 to 0.23 by day, cold
about USD 4.6 at night (step 1.5). How many signals a day is NOT on any record: it depends on how truly sessions
declare (A14's m) and how often part (2)'s cap is reached, neither measured before parts (1) and (2) run. Step 4
simulates it over a grid.

**Ceiling, and its basis.** Proposed: **the price of the timer it replaces, (T30), about USD 8.3 a day** (48 warm
wakes at the 0.172 median short-turn price, step 1.5). Basis: (K) must never cost more than the simplest option
that does the same job. Past the ceiling in one day, signals are held and handed to the assistant at its next wake
from any other cause. The ceiling is Hussain's to name; this is a proposal.

**What it changes in CL-692's ruling.** One thing, as A14's (R) did: a third cause that may wake the assistant,
here a named signal from code rather than a timer.

**Why not the others.** (T15) and (T30) pay a model to read what a script reads (step 1.6). (T60) sits on the
cache's lifetime and pays the cold price every night (step 1.6). (E) cannot see an absence (step 1.6). (K+S) and
(T30o) are (T30) always on (step 4.2, 4.3), and their soundness reading has nothing to read against. (d), parts
(1), (2) and (4) alone, leaves a killed session, a capped loop and a passed event to whoever next looks.

**What step 4 will test, so this can fail:** that (K) costs less than (T30) in every simulated week; that its
p90 delay to notice a stall is no worse than (T30)'s; that with true declarations it never wakes the assistant for
a session waiting on Hussain or a clear; and how wrong declarations may be before (K) costs more than (T30).

## 6. Step 4 pre-registration (2026-11-20; committed before any gate code is written or run)

**What is simulated.** Policies over the same drawn weeks of builds. Nothing is built in the estate; a policy is
arithmetic in the gate script.

**The gate.** `scripts/mc_cl926_3_midbuild.py`, with an `R24` literal, committed ALONE after this section and
before any scored run. Results are committed separately and cite this pre-registration's commit.

**Seeds.** Fixed: 926 and 20261120. Fresh: one drawn at run time from the operating system, never run before,
printed with the results.

**Worlds.** 500 a seed in each cell of a grid: r (the share of builds with a residual stall that parts (1) and (2)
leave) in 0.05, 0.10, 0.20, chosen a priori because nothing is measured before parts (1) and (2) run; m (the share
of wrong declarations, A14's grid) in 0, 0.1, 0.2, 0.3, 0.5.

- *A world* is one week, 10,080 minutes, of **90 builds** (derived: 87 builds in 6.73 days, step 1.1), each
  starting uniformly in the week.
- *A build's working time*: lognormal fitted to step 1.2's working-time median 62.3 and p90 229.0 minutes.
- *A residual stall*: with probability r a build has one, starting uniformly inside its working time; true state
  RUNNABLE; its length under no policy is lognormal fitted to step 1.3's NEXT median 32.3 and p90 148.7.
- *Legitimate waits*: per build a Poisson count of mean 4.53 (derived: 68 + 37 + 143 + 146 waits of the kinds
  CLEAR, HUSSAIN, PEER and NONE in 87 builds, step 1.3), each of a kind drawn by those counts, with a lognormal
  length fitted to that kind's median and p90 in step 1.3, starting uniformly inside the build.
- *Declared state*: the true state with probability 1 - m; otherwise one of the other four of RUNNABLE, HUSSAIN,
  CLEAR, EVENT (PEER and NONE are both declared EVENT), uniformly.
- *The assistant's cache*: warm from its other work between 10:00 and 23:00 UTC; between 23:00 and 10:00 a wake is
  COLD unless this policy woke it within the previous 60 minutes. Derived approximately from A14's step 1.2 (no
  commit on record in 23:00 to 10:00) and step 1.5 (11 of 1,007 turns cold).
- *Prices* (step 1.5's medians): warm USD 0.172, cold USD 4.588 a wake.

**Policies.**

- **D** nothing: a stall lasts its drawn length; USD 0.
- **T15, T30, T60**: the assistant is woken every 15, 30 or 60 minutes all week; at each wake it reads declared
  states and transcript silence and names every episode then ongoing that is declared RUNNABLE.
- **K** the recommendation: a code check every 5 minutes names an episode declared RUNNABLE once its silence
  reaches 15 minutes; the checks that name at least one episode wake the assistant once each (one wake carries
  every episode named at that check). Never wakes otherwise.

A stall's **delay** is the time from its start to the first wake that names it, or its drawn length if no wake
names it first. A **false wake** is a wake naming an episode whose true kind is HUSSAIN or CLEAR.

**Invariants, each with what a failure changes.**

| | Invariant | Bar, stated now | If it fails |
|---|---|---|---|
| I1 | for every r and every m at most 0.2: K's mean weekly dollars against T30's | lower, on every seed | (K) is not cheaper than the timer it replaces: the ask carries (T30) with its measured price beside (K) |
| I2 | for every r, at m = 0: K's p90 stall delay against T30's | no greater, on every seed | (K) notices the long stalls later than (T30): the ask says so, and offers a smaller silence threshold as a new trial |
| I3 | at m = 0: K's false wakes | exactly 0 in every world | the declared state does not keep (K) off blocked sessions: (K) is withdrawn |
| I4 | the gate run twice on seed 926 | identical output | its figures are struck from the ask |
| I5 | reported, NOT a bar: per (r, m), each policy's mean weekly dollars, p50 and p90 delay and false wakes; and the smallest m on the grid at which K's dollars reach T30's | none | none: it answers "how wrong may declarations be" |

**Plants (each must make the gate FAIL).**

- `--plant-silence-only`: K ignores the declared state and names every episode silent 15 minutes. I3 must fail.
- `--plant-model-every-check`: K wakes the assistant at every 5-minute check. I1 must fail.

**What is not tested, stated before the run.** r: nothing is measured before parts (1) and (2) run, so it is a
grid. m: a grid, as in A14's note. Whether the assistant, once woken, acts well. The billing basis of every dollar
(step 1.5). Soundness, which no policy here checks.

**Break-test of this pre-registration (drill step 14).**

- *Reused holdout:* the week of step 1 shaped the options; it enters only as stated parameters (counts, medians,
  p90s), never as a bar.
- *Hindsight labels:* a world's true kinds are drawn before its declarations and read by no policy.
- *Small N per cell:* 500 worlds of 90 builds per cell, 15 cells, three seeds.
- *Uncounted trials:* one design. 5 and 15 minutes were stated in step 3b before this section; a changed bar after
  a run is a new trial.
- *Cost differences:* the same two prices for every policy.
- *A settled ruling it re-opens:* none. CL-692 is read, not changed; the one addition (a third wake cause) is named
  in step 3b. Parts (1), (2) and (4) as ruled are assumed built.
- *An existing module it duplicates:* none in the gate; the recommendation extends `stall_reader` (step 2.1).

## 7. Step 4 results (2026-11-20; these results answer the pre-registration committed at 38c23093)

Order: pre-registration 38c23093, gate alone 76acd816 (`scripts/mc_cl926_3_midbuild.py`, compiled and not run
before its commit, unchanged since), these results. Run by A15 on 2026-11-20. Fixed seeds 926 and 20261120; fresh
seed 498883722, drawn at run time from the operating system and never run before. 500 worlds a cell. No bar was
changed. Records: `artifacts/mc_cl926_3/` (four JSON files: the fixed seeds, the fresh seed, each plant).

| | Invariant | Bar | seed 926 | seed 20261120 | fresh 498883722 | Holds |
|---|---|---|---|---|---|---|
| I1 | K's weekly USD below T30's, every r, m up to 0.2 | lower | 6.49 to 40.25 v 62.04 | 6.87 to 40.12 v 62.04 | 6.85 to 40.34 v 62.04 | yes |
| I2 | K's p90 stall delay no greater than T30's, m = 0 | no greater | 19.2 to 19.3 v 24.9 to 25.4 min | 19.3 to 19.4 v 24.8 to 25.0 | 19.2 to 19.3 v 24.6 to 25.0 | yes |
| I3 | K's false wakes at m = 0 | 0 in every world | 0 | 0 | 0 | yes |
| I4 | seed 926 twice | identical | identical (byte compare) | | | yes |

**Verdict: PASS on all three seeds.**

**The plants, each on both fixed seeds, each FAILS.** `--plant-silence-only`: I3 fails in all 500 worlds of every
cell at m = 0, and I1 fails with it (K at about USD 123 a week against T30's 62), which was not named in advance.
`--plant-model-every-check`: I1 fails in every cell, USD 351 a week.

**I5, reported, not a bar** (seed 926, r = 0.1; per week; the other seeds within 4%):

| m | D: USD, p50, p90 min | T15 | T30 | T60 | K |
|---|---|---|---|---|---|
| 0 | 0, 33.0, 149.9 | 119.83, 6.9, 13.2 | 62.04, 11.8, 25.0 | 364.34, 17.6, 44.8 | **13.48, 16.6, 19.3** |
| 0.2 | 0, 32.4, 149.2 | 119.83, 8.0, 30.1 | 62.04, 13.0, 30.1 | 364.34, 19.0, 52.7 | 32.21, 16.8, 30.1 |
| 0.5 | 0, 32.9, 160.7 | 119.83, 11.2, 90.8 | 62.04, 16.7, 90.8 | 364.34, 22.8, 90.8 | 54.50, 17.8, 90.8 |

K's dollars never reach T30's on the grid (I5's crossing is "none" for every r, all three seeds).

### 7.1 What the results say

1. **(K) notices a stall within about 20 minutes at the p90, for about USD 1 to 4 a day** with true declarations
   (USD 6.5 to 25 a week across r), against **(T30) at about USD 9 a day for a p90 of 25 minutes.**
2. **At the median, (K) is slower than the timers:** 16.6 minutes against T30's 11.8, because it waits 15 minutes of
   silence before it names anyone, where a timer names any declared-RUNNABLE episode it happens to land on. That is
   the threshold's price, stated in step 3b; it buys I3.
3. **(T60) is the dearest of all, USD 364 a week, about USD 52 a day,** because every night wake falls at or past
   the cache's hour and pays the cold price. Step 1.6's break, confirmed.
4. **Wrong declarations cost every policy alike.** At m = 0.2 every policy's p90 delay converges (30.1), because a
   stall declared as a wait is named by no policy; (K)'s false wakes then run near the timers' (2,331 against
   T30's 2,538 a cell). The declaration's truth, not the check, bounds what any check can do.

### 7.2 What the results do NOT show, and one reading stated

- **r and m are grids.** How many stalls parts (1) and (2) leave, and how truly sessions declare, are unmeasured
  until those parts run. Every dollar rests on step 1.5's cached price table and per-token billing.
- **"Within the previous 60 minutes" was read as a gap strictly under 60.** So a 60-minute timer's night wakes are
  all cold. Read as 60 or under, T60's figure would fall; it would not change I1 to I3, which do not involve T60.
- **The ceiling was not simulated.** (K)'s highest week on the grid, USD 54.50 at m = 0.5, is under (T30)'s 62.04,
  so a ceiling at (T30)'s price would not have bound in any cell.
- **Soundness is not checked by any policy.** The close stays the soundness check.

### 7.3 Sources by letter grade, and where the legs agree

| Grade | Source | What it carries here |
|---|---|---|
| A | Drew et al. 2014 (step 2.2) | most alarms of a silence rule are false: the base rate (12% here) |
| A | Dean and Ghemawat 2004 (step 2.2) | a cheap periodic ping for liveness, a costly act only on a slow worker |
| A | Mogul and Ramakrishnan 1996 (step 2.2, A14) | events at low load, a poll behind |
| B | SRE book ch. 6, Google (sells cloud and SRE services) (step 2.2) | a page must need judgement; a script does the robotic part |
| B | FrugalGPT 2023, self-published preprint (step 2.2) | a cascade saves only when its cheap stage is sure |
| E | how many stalls parts (1) and (2) leave; how truly sessions declare | ours to measure after the build |

**Agreement:** the code (`stall_reader` reads these signals in code, by a ruled p90 rule, step 2.1), the record
(record silence finds idle at 0.88 precision but not why, step 1.4; a cold wake costs twenty times a warm one,
step 1.5) and the research (a sure cheap stage in front of a costly one, step 2.2) agree on (K): code checks
often, a model only on a sure signal. The simulation agrees on price (about a sixth of T30's) and on the p90; **it
disagrees at the median**, where a timer that happens to land early beats a 15-minute threshold. **The record and
Hussain's direction disagree in one place:** he asked that soundness be checked mid-build, and nothing on record or
in the sources gives a mid-build soundness signal to read; this note recommends pace only and says so.

### 7.4 The ask (for amos-assistant to present)

**R-CL926-3. The mid-build check (part 3 of R-CL926-1), refined at his direction of 2026-11-20.** Plain terms:
check every running build every 5 minutes in code, which costs nothing, and wake the assistant only when the code
can name a stall.

- **(K), recommended.** Interval: a code check every **5 minutes** (chosen a priori: the code check is free).
  Reads: each session's declared state (part 1), its transcript activity time, commits, progress rows, claims and
  the close queue, as an extension of `stall_reader`. Wakes amos-assistant only on: STALLED (declared RUNNABLE,
  transcript silent **15 minutes**, chosen a priori), LOOP (part 2's cap reached), EVENT_PASSED (a declared wait's
  event has happened). Never for a session waiting on Hussain or a clear; never on a timer. The assistant then
  messages the session or him as it does now. **Expected spend: about USD 1 to 4 a day** with true declarations,
  up to about USD 8 a day at half of them wrong (simulated; step 1.5's price table). **Ceiling, proposed: USD 9 a
  day**, the simulated price of the 30-minute timer it replaces (USD 62.04 a week); past it, signals wait for the
  assistant's next wake from another cause. The ceiling is his to name.
- **(T30):** the assistant every 30 minutes, about USD 9 a day, p90 25 minutes to notice. Not recommended: it pays
  a model for what a script reads.
- **(T60):** not recommended: about USD 52 a day, because night wakes pay the cold price.
- **What is NOT offered:** a mid-build check of soundness. Nothing on record or in the sources has a signal for it;
  the close remains the soundness check.

It adds one thing to CL-692's ruling, as (R) did: a third cause that may wake the assistant, here a named signal
from code. Break-test: each option broken alone on the record, twice (steps 1 and 4); gate PASS on three seeds;
two plants RED.
