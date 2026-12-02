# R-CL691-1 — what of the session routing's remaining steps is built, and the prompt hook on peer messages

F171-SESSION-ROUTING-REMAINDER, row CL-691. Session A12, worktree wt-A12,
2026-12-02. Dispatched from batch B-2026-12-02 as research to station 3;
under amos-assistant's correction of 2026-12-02 (*"a ruling never parks a
build"*) the four steps are run here, the recommendation is built PROVISIONAL
where it is not an act of Hussain's own, and it goes to the assistant with its
break-test. One commit per step.

**Four-step: step 1 of 4**


## The question

CL-691 (vault `05-build/open-items.md`), its ruling cell verbatim: *"steps 2
and 4 to 8 of the landing order in research/R-F164B-routing.md section 11.5,
each to be put to Hussain by amos-assistant"*. Its impact cell adds two
questions *"to MEASURE before any change to the hook: should it skip
cross-session messages, and should a dated note need a higher score than two
shared words to be served"*.

The six steps (R-F164B section 11.5): **2** the InstructionsLoaded logging
hook; **4** path-scoped CLAUDE.md per module folder, generated from
`POINTERS.md`; **5** the landing skill; **6** the Stop gate and the shell-act
pointers, each after its own experiment; **7** hash-trusted hooks and a
ConfigChange guard (marked there *"Hussain's"*); **8** role checklists, once
A1's roles are ruled.

What is not in question: steps 1 and 3 (RULED, ledger notes 0d3eed58 and
680102f8; built at 243d1fb3, the noise fix at 14353a35); that a `.claude`
write is Hussain's typed act (addendum 1134; the classifier refused A7's
edit, R-F164B section 12); CL-616's ruling that it stays open until all eight
roles are defined (ledger, dated note under addendum 1174, *"2 for 2"*).


## 1. Step 1 — each option broken alone on the stores

### The measurement

`research/measure_r_cl691_1.py`, read-only, run 2026-12-02 on this machine's
Claude Code transcripts of this estate (`~/.claude/projects/C--dev-AdaptiveApex-*/*.jsonl`,
2,681 files, 13 unreadable), on `POINTERS.md` at HEAD 6c21fcf3, and on git
log. Two passes: the default pass (M1 to M5) and `--extra` (E1 to E6). The
replay runs the hook AS IT STANDS (`tools/hooks/prompt_pointers.py` `text_for`)
on every prompt since the 14353a35 fix (2026-11-13T10:29:04Z), classed by the
transcript's own `origin.kind` field. Uptake: a served row counts as taken up
when any tool call among the next 20 of the same session names one of the
row's artefacts (20 chosen a priori, generous, so uptake is an UPPER bound on
use).

| # | Measured | Figure |
|---|---|---|
| M1 | prompts since the fix, by origin: human / peer / task-notification | 1,055 / 2,841 / 1,322 |
| M1 | the hook as it stands WOULD serve a row on | human 238 (22.6%); peer **0**; task-notification **0** |
| M1 | characters it would add, human | 366,029 in all, median 1,500 a firing |
| M1 | uptake of a served row within 20 tool calls, human | 34 of 238 (14.3%) |
| M1 | what the hook DID serve since the fix (`hook_success` attachments), by the origin of the last origin-tagged prompt before it | human 246 (378,171 chars); peer 16 (27,099 chars; misattributed, see E5); task-notification 1 |
| M2 | transcript `instructions` attachments (the files loaded, with path, type and content) | 2,801; files typed Project 2,746, AutoMem 2,784 |
| M3 | `POINTERS.md` rows; rows naming a module folder | 121; 113 |
| M3 | WHOLE rows a per-folder file would carry (largest) | `scripts` 93 rows, 92,468 chars; `tools` 34, 37,181; `adaptive_apex/governance` 27, 31,855; `adaptive_apex/research` 25, 26,709; `adaptive_apex/health` 20, 16,873 |
| M3 | module folders a session touches (Read/Edit/Write), per transcript | median 0, 90th percentile 4 (subagent and short sessions included) |
| M5 | commits since 2026-10-01 to `.claude/settings.json`; to `tools/hooks/` | 12; 29 |

E1 to E6 are in the subsection after the options.

### The options

**Q1 — the prompt hook on cross-session messages.**
- **P0** keep: the share floor (0.2, 14353a35) is the only filter.
- **P1** skip a prompt that is a cross-session, agent or task message, by its
  leading tag (`<cross-session-message`, `<agent-message`, `<task-notification>`),
  before any search.
- **P2** a higher share floor for long prompts.

**Q2 — a dated note served on two shared words.** One option only, **N0**:
the question is already answered by 14353a35, which stopped the hook
attaching a note matched on its own words (`tools/where.py` still returns it).

**Step 2 — a record of which instruction files a session received.**
- **L0** none.
- **L1** an InstructionsLoaded command hook appending one line per load to an
  estate log (a `.claude/settings.json` change).
- **L2** a reader over the record that already exists: the transcript's
  `instructions` attachment (M2).

**Step 4 — pointers routed by path.**
- **S0** none (the prompt hook and `where` serve pointers).
- **S1** a CLAUDE.md in each module folder carrying that folder's WHOLE rows,
  generated from `POINTERS.md` and pinned equal by a test (R-F164B 11.3).
- **S1b** the same files carrying an INDEX only: each row's question and its
  artefact, one line, the row itself one `where` call away.
- **S2** a PreToolUse hook on Read, Edit and Write serving the row(s) whose
  artefact is EXACTLY the file touched (a `.claude` change).

**Step 5 — the landing skill.**
- **K0** none: the build-method skill already prints *"Where each close-out act
  lives"* (addendum, commit, LEFTOVERS and hand-off, handoff_check then close
  submit, in order), and the close runs `tools/handoff_check.py --close` itself.
- **K1** a landing skill printing FIX_DRILL steps 18 to 23 from the record.

**Step 6 — the Stop gate and act-time pointers.**
- **G0** none.
- **G1** a Stop hook that blocks a turn which ran `close_queue.py submit` with
  no `handoff_check` before it in the session.
- **G2** PreToolUse act-time pointers on a declared list of governed shell
  commands (R-F164B 8 C, unmeasured there).

**Step 7 — trust in the hooks themselves.**
- **H0** none beyond today (the classifier refuses a session's `.claude`
  edit; every settings change lands as Hussain's typed act).
- **H1** a nightly check that the live `.claude/settings.json` and
  `tools/hooks/*.py` equal the committed bytes of the code the estate runs.
- **H2** a ConfigChange hook that blocks a session's settings or skills change.

**Step 8 — role checklists.**
- **R0** none here: the role registry is F149's, and CL-616 stays open until
  all eight roles are defined.
- **R1** a builder checklist read at close, built now.

### The second pass (E1 to E6)

| # | Measured | Figure |
|---|---|---|
| E1 | an INDEX-only folder file (each row's question and artefact, one line) | `scripts` 16,586 chars; `adaptive_apex/governance` 6,053; `adaptive_apex/research` 6,000; `tools` 5,819; `adaptive_apex/health` 3,316 |
| E2 | Read/Edit/Write calls since the fix; those whose file is EXACTLY a row's artefact | 7,390; 1,168 (15.8%) |
| E3 | `close_queue.py submit` calls since 2026-11-20; those with a `handoff_check` earlier in the same session | 158; 141 (89%) |
| E4 | Edit tool calls on a tree's `.claude/settings.json` | the live tree 2026-11-30T13:33 and 2026-12-02T12:16 (the second landed as 065d11ec on Hussain's word); wt-A7 2026-11-12T18:14 and 18:15 (R-F164B section 12: refused) |
| E5 | the 16 firings M1 attributed to a peer message (`--peer-diag`) | **15 were a queued HUMAN prompt** the hook serves, whose own user record lands after the hook's (an attribution error in M1's first pass, found here); **1 at 2026-11-13T10:29**, the minute 14353a35 landed. So **no peer message has drawn a row since the fix** |
| E6 | transcript retention | oldest record 2026-10-23T10:59Z; oldest live-tree file by mtime 2026-11-02; no `cleanupPeriodDays` in either settings file read (`~/.claude/settings.json`, the tree's) |

**Read on the live tree at 7dafcd14, 2026-12-02 ~18:30Z, outside the
script:** `git status` shows `.claude/settings.json` MODIFIED, uncommitted:
`coordinator_stop.py --mode report` changed from `"timeout": 90` to
`"async": true` on UserPromptSubmit, and from `"timeout": 30` to
`"async": true` on Stop. No worktree `wt-A*` carries a change to
`.claude/settings.json` or `tools/hooks/`. **So every session in the live tree
runs hook settings that no commit records, and the worktree sessions run
different ones.** No defect claim is made here (it is likely the assistant's
in-flight work on Hussain's 12:55 prompt *"claude code is unusually slow"*);
it is the measured case for step 7, and it is reported to amos-assistant.


### Each option broken

| Option | Broken on the stores | Survives? |
|---|---|---|
| **P0** keep | Output holds: **0** of 2,841 peer and 0 of 1,322 task messages replayed draw a row; no peer firing since the fix (E5). Cost left: the hook still RUNS on every one, about 3 s unloaded, and it timed out under load before 065d11ec raised its limit to 90 s. While `coordinator_stop` ran synchronously beside it, the wall time was the slower of the two; in the live tree that hook is now async (uncommitted, above), so `prompt_pointers.py` is the ONLY synchronous UserPromptSubmit hook there | yes |
| **P1** skip tagged messages | Changes NO output (P0 serves none). Its whole gain is run time on peer and task messages: 4,163 since the fix, about 220 a day, about 3 s each unloaded. Break: it relies on the hook's `prompt` field carrying the tag; the TRANSCRIPT's text begins *"Another Claude session sent a message:"* and then the tag, and what the hook's input carries is not verified (step 2). A typed prompt that begins with a quoted tag would be skipped; none of the 1,055 human prompts does | yes, as a latency fix, if step 2 confirms the input |
| **P2** a higher floor on long prompts | Nothing to cut on peer messages (none served); it would only cut human firings, whose correct answers reach down to a share of 0.2 (R-F164B section 13) | **no**: no target |
| **N0** the note question | Answered by 14353a35: the replay serves rows only, no note | yes (nothing to build) |
| **L0** no record | Wrong premise: a record EXISTS (M2: 2,801 `instructions` attachments naming every Project and AutoMem file loaded, with content). The gap is that nothing in the estate READS it, and that it is pruned (E6) | no, as stated |
| **L1** InstructionsLoaded hook | **Duplicates an existing store** (addendum 411's checklist): M2 already records what loaded. Its only addition is the load REASON, which matters only for files loaded on demand, and there are none (no CLAUDE.md below a tree root) unless step 4 lands. A `.claude` change, Hussain's typed act | **no**, unless S1b lands |
| **L2** read the existing record | Holds on content (2,746 Project loads named by path). Breaks: (i) retention, the store is pruned (oldest record 2026-10-23; the default period is read in step 2), so a reader must keep what it needs; (ii) the format is Claude Code's own and undocumented (13 of 2,681 files unreadable); (iii) it lives outside the repository | yes, with a kept digest |
| **S0** none | Pointers reach a session only on a prompt: 238 firings for 1,055 human prompts since the fix, and a builder gets about one prompt per hand. Of the served rows, 14.3% had an artefact named within 20 tool calls (an upper bound on use) | yes (the baseline) |
| **S1** whole rows per folder | `scripts` would be 92,468 chars, over the 40,000-character per-file figure R-F164B 11.3 quotes (re-read in step 2); `tools` 37,181, `governance` 31,855. A session touching four folders (the 90th percentile) would load about 100,000 to 180,000 chars, against the prompt hook's 1,500 a firing. It copies 113 rows into up to 17 files | **no**: cost |
| **S1b** index per folder | `scripts` 16,586 chars, `governance` 6,053, `tools` 5,819: inside the cap. Four folders cost about 30,000 chars (about 7,500 tokens) once per segment. Its BENEFIT is unmeasured: whether an index line is followed is grade E | yes, as an experiment |
| **S2** exact-path PreToolUse | Would fire on 1,168 of 7,390 file calls (15.8%) since the fix, about five times the prompt hook's 238; at about 1,500 chars each, about 1.75 million chars against 366,029. Precise (the exact file) but repeats on every touch unless it serves each row once a session. A `.claude` change | only if de-duplicated; then E |
| **K0** none | Holds: the build-method skill prints the close-out list in order from the record (read in this session), 141 of 158 submits ran `handoff_check` first, and the close runs `handoff_check.py --close` itself | yes |
| **K1** a landing skill | **Duplicates** build-method's *"Where each close-out act lives"* and FIX_DRILL steps 18 to 23 (addendum 411's checklist); a `.claude` skill write | **no** |
| **G0** none | 17 submits in 12 days had no `handoff_check` first; the close's own checks catch what it would, so the cost is a red close cycle, never a wrong close | yes |
| **G1** Stop gate on a submit | Acts on the same 17; adds only an earlier failure; a `.claude` change; a false block costs a turn | **no**: the close already refuses |
| **G2** act-time shell pointers | Unmeasured (R-F164B 8 C: *"the next experiment"*); no store reads it | grade E only |
| **H0** none | Broken: session edits of `.claude/settings.json` DO happen (E4), and the live tree runs an uncommitted settings change right now. The classifier refused A7 once; the live-tree edits were on Hussain's word and went through. Nothing records which hook settings a session ran | **no** |
| **H1** nightly: live hook bytes against committed | Would have caught today's live-tree drift. No `.claude` change: a health check reading git. Break: Hussain's own route lands a settings change by a session editing first and committing after (E4: the 12:16 edit, then 065d11ec), so it must REPORT, never refuse, and a window between edit and commit is normal | yes, report-only |
| **H2** ConfigChange guard | Would BLOCK the route by which Hussain's settings changes land (a session edits on his word, E4); a hook cannot tell his word from a session's own. A `.claude` change | **no** |
| **R0** none here | Holds: CL-616 OPEN (roles 4 to 6 unruled, CL-989); F149 owns the registry (`adaptive_apex/governance/agent_roles.py`, `role_cases.py`) | yes |
| **R1** a builder checklist now | **Re-opens a settled ruling** (CL-616 stays open until all eight roles are defined) and **duplicates** F149's registry | **no** |

### Left open for the sources

1. What the UserPromptSubmit hook's input carries for a cross-session
   message (P1).
2. The InstructionsLoaded event's fields and reasons, and whether a nested
   CLAUDE.md loads on Read or only on Edit (L1, S1b).
3. The transcript retention default, `cleanupPeriodDays` (L2).
4. The per-file size guidance for a CLAUDE.md (S1, S1b).
5. A source that argues AGAINST path-scoped files or hook-served context
   (S1b, S2).
