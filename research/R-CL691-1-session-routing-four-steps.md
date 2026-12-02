# R-CL691-1 — what of the session routing's remaining steps is built, and the prompt hook on peer messages

F171-SESSION-ROUTING-REMAINDER, row CL-691. Session A12, worktree wt-A12,
2026-12-02. Dispatched from batch B-2026-12-02 as research to station 3;
under amos-assistant's correction of 2026-12-02 (*"a ruling never parks a
build"*) the four steps are run here, the recommendation is built PROVISIONAL
where it is not an act of Hussain's own, and it goes to the assistant with its
break-test. One commit per step.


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

*Dated correction, 2026-12-02 (session A12):* step 1 dates its live-tree read
"~18:30Z". That is wrong. The progress record that followed the step-1
commit reads 17:49:18Z, so the read was about 17:45Z. The figure it reports
is unchanged.


## 2. Step 2 — graded sources, full text, at each break

The vendor pages were fetched on 2026-12-02 by a research leg (a subagent
with fetch tools) and read whole: hooks, memory, the `.claude` directory,
data usage and cross-session messaging. The hooks quotes came through the
fetch tool's extractor, so they are as exact as it returns them. The arXiv
quotes are marked second-hand where the leg could not get the exact sentence.
Grades follow addendum 411. A vendor's own technical documentation of its own
product's behaviour is graded A, because it IS the specification. It is not
a measurement.

| Grade | Source | Read | What it bears on |
|---|---|---|---|
| A | Anthropic, Claude Code hooks reference, https://code.claude.com/docs/en/hooks | full page | P0/P1 (who fires the prompt hook); L1 (InstructionsLoaded) |
| A | Anthropic, Claude Code memory, https://code.claude.com/docs/en/memory | full page | S1, S1b (when a nested file loads, its cap, size guidance) |
| A | Anthropic, `.claude` directory, https://code.claude.com/docs/en/claude-directory, and data usage, https://code.claude.com/docs/en/data-usage | full pages | L2 (retention) |
| A | Anthropic, cross-session messaging, https://code.claude.com/docs/en/cross-session-messaging | full page | P1 (what a peer message is) |
| E | Gloaguen et al. (ETH Zurich / LogicStar.ai), "Evaluating AGENTS.md: Are Repository-Level Context Files Helpful for Coding Agents?", arXiv 2602.11988 (preprint, not replicated) | full HTML, through the extractor | the source that argues AGAINST more context (S1, S1b, S2) |
| E | Jaroslawicz et al. (Distyl AI, which sells AI services), "How Many Instructions Can LLMs Follow at Once?" (IFScale), arXiv 2507.11538 (preprint) | full HTML, through the extractor | how far adherence falls as instructions grow |
| — | Liu et al., "Lost in the Middle" (TACL); Chroma, "Context Rot" | not fetched | **NOT USED** |

### At the breaks of P0 and P1: what fires the prompt hook, and what it receives

*"`UserPromptSubmit` hooks don't fire only on prompts you type. Claude Code
also runs them on: ... A session-scoped scheduled task firing, including a
`/loop` iteration; A background subagent reporting back to the session that
started it; A message another session sends to your main conversation"*
(hooks, A). **That confirms P0's cost:** the hook RUNS on every peer, task and
subagent message, which are 4,163 of 5,218 prompts since the fix (step 1, M1).

*"In addition to the common input fields, UserPromptSubmit hooks receive the
`prompt` field containing the submitted text"* (hooks, A). No documented
field names a prompt's ORIGIN. The page does not say what `prompt` holds for
a peer message. Cross-session messaging says *"Claude Code tells B's Claude
that the message came from another session, not from you"* and *"Claude
reads the full message"* (A). That describes the model's view, not the
hook's input.

**So P1 rests on our own evidence, not the vendor's.** Of the 2,841 peer
messages, 0 draw a row on replay against the transcript text, and 0 drew one
in life once E5's queued prompts are reattributed. Had the hook received only
the inner text, without the *"Another Claude session sent a message:"* line
and the tag, the share would still be low, so silence alone does not prove
which text it got. P1 therefore needs a matcher that works on EITHER form,
and a planted run that shows it (step 4).

### At the break of L1: what InstructionsLoaded would add

*"Fires when a `CLAUDE.md` or `.claude/rules/*.md` file is loaded into
context. This event fires at session start for eagerly loaded files and
again later when files are lazily loaded, for example when Claude accesses a
subdirectory that contains a nested `CLAUDE.md` or when conditional rules
with `paths:` frontmatter match"* (hooks, A). Its fields: `file_path`,
`memory_type`, `load_reason` (*"`session_start`", "`nested_traversal`",
"`path_glob_match`", "`include`", or "`compact`"*), `globs`,
`trigger_file_path`, `parent_file_path`. *"InstructionsLoaded hooks have no
decision control. They can't block or modify instruction loading ... It runs
asynchronously for observability purposes."*

**Step 1's break holds, with one addition.** L1's extra over the transcript
record (L2) is the load REASON and the TRIGGER file, and those matter only for
lazy loads, of which the estate has none. It also does not cover auto-memory
(`MEMORY.md`), which the transcript record does (M2: 2,784 AutoMem). If S1b
ever lands, L1 is what would show which file pulled which index in, and that
is the only case where it is worth a `.claude` change.

### At the breaks of S1 and S1b: when a folder file loads, and its size

*"Instead of loading them at launch, Claude Code loads each one once Claude
reads, writes, or edits another file in that subdirectory. Reading includes
viewing the file with a Bash command that counts as a read, such as `cat` or
`head` on a single file"* (memory, A). Step 1's folder count (M3) read only
Read/Edit/Write, so it UNDER-counts loads (a `cat`, `sed -n` or `head` in the
shell also loads one). The S1b cost is therefore a floor.

*"target under 200 lines per CLAUDE.md file. Longer files consume more
context and reduce adherence"* (memory, A, guidance and not a measurement).
On-demand files are capped: *"200K context window: 40,000 characters"*, and
over the cap *"Claude receives only the start of it"* (memory, A). **S1's
break is confirmed by the vendor.** `scripts` at 92,468 chars would be cut
to its first 40,000 in a 200K session, so most of its rows would never arrive.
S1b's largest index, `scripts` at 16,586, fits. In lines, though, it is 93
rows plus headings, inside the 200-line target.

*"Project-root CLAUDE.md survives compaction ... Nested CLAUDE.md files in
subdirectories and rules with `paths:` frontmatter load again on demand"*
(memory, A). So an index is paid again after every compaction that is
followed by a touch.

### At the break of L2: is the existing record kept?

*"Claude Code deletes the files in the paths below once they're older than
`cleanupPeriodDays` ... The default is 30 days"*, and the paths include
`projects/<project>/<session>.jsonl` (`.claude` directory, A). *"Claude Code
clients store session transcripts locally in plaintext under
`~/.claude/projects/` for 30 days by default"* (data usage, A). No settings
file read here sets `cleanupPeriodDays` (step 1, E6). **L2's break (i) is
confirmed.** The record lives about 30 days, so a reader that wants history
must keep a digest of what it read. Step 1's oldest record (2026-10-23) is
older than 30 days because the sweep goes by file age (modification), not
first record.

### At the breaks of S1b and S2: the source that argues the other way

The AGENTS.md study (E, a preprint) reads: *"LLM-generated context files
cause performance drops in 5 out of 8 settings across SWE-bench and
CTXbench"*, with *"the average resolution rate ... reduced by 0.5% and 2% on
average"*. Its cost rise (about 20% and 23%) is second-hand and was not quoted
exactly. It also argues the other way: *"Developer-provided context files
improve agent performance by 2.4% on average"*, at a cost of up to 19%.
Scope: Python repositories; it measures task resolution, not rule-following.
The extractor flagged an internal inconsistency (7% against 2.4%) that the
leg could not resolve. **Bearing:** a GENERATED index (S1b is generated from
`POINTERS.md`) is closer to the study's LLM-generated case than to its
developer-written one only in form. Its content is the developer-written
rows verbatim. The study cannot settle S1b either way. It does say that
added context costs steps whether or not it helps, which is S2's break at
five times the prompt hook's volume.

IFScale (E, a preprint by a seller of AI services): at 500 instructions the
best models score *"o3 (62.8%)"* and *"grok-3 (61.9% at 500 instructions)"*.
Scope: *"We focus exclusively on professional report generation with simple
keyword-inclusion instructions"*. Its bearing is only directional: more
simultaneous instructions, lower adherence.

### At the breaks of H0, H1 and H2: the record, read before any external source (R2, R4 step 6)

**Step 7 is not unruled.** The ledger holds **R-LAW-3, RULED by Hussain,
*"yes"*, addendum 942 (2026-10-28)**, carried in
`adaptive_apex/governance/ruling_register.py` as IN_FORCE: *"the governance
hooks and deny rules live in the Windows managed settings file with
allowManagedHooksOnly and permissions.disableBypassPermissionsMode set,
Hussain's act as the machine's administrator, and the nightly fingerprints
that file."* Its leftovers (ledger lines 91488-91489) read *"the managed file
does not exist yet, so the hooks start in the project file — `LIMIT — his
elevated act when the build is ready to move`"*. A later leftover (line 92746)
reads *"the hooks sit in a project settings file a session can edit — `LIMIT —
R-LAW-3's managed file is Hussain's elevated act, and repo_watch fingerprints
both meanwhile`"*. Read on this machine 2026-12-02: `C:\Program
Files\ClaudeCode\` does not exist. `adaptive_apex/governance/repo_watch.py`
`hook_files` hashes the project and managed files, and `compare` raises
`HOOKS_CHANGED` when the hash moves BETWEEN TWO FINGERPRINTS of one run (a
close, a gate copy). Nothing compares the live tree's settings or hook files
against the COMMITTED bytes, so an uncommitted change made before a window
opens (today's) reads as no change.

R-F164B 11.5 called step 7 *"NEW, Hussain's"* without citing R-LAW-3, which
predates it by fifteen days. That is R4 clause (a), two owners, and the
finding is that the record answers: **hook trust is ruled, and its open act
is Hussain's managed file.** H2, a ConfigChange guard, is a second mechanism
for a ruled one, and it would block his own route. H1 is NOT ruled. It is a
narrow detector for the "meanwhile" that R-LAW-3's leftover says repo_watch
covers and that, measured, it covers only within a window.

### After the sources, by option

| Option | After step 2 |
|---|---|
| P0 | holds; its cost (the hook runs on every non-typed prompt) confirmed by A |
| P1 | holds as a latency fix; the hook's input for a peer message is UNDOCUMENTED, so the matcher must work on either form and be shown in a planted run |
| N0 | holds |
| L1 | dropped, unless S1b lands (its only extra is the reason for lazy loads; it misses auto-memory) |
| L2 | holds; retention of about 30 days CONFIRMED (A), so the digest is part of the option, not an extra |
| S1 | dropped, confirmed by A (the 40,000-character cap cuts `scripts` to under half) |
| S1b | holds as an EXPERIMENT only; benefit unmeasured; cost a floor (shell reads also load) |
| S2 | dropped as built; the contrary source's step cost applies at five times the hook's volume |
| K0, G0, R0 | hold (no source bears; the breaks were duplication and a settled ruling) |
| H1 | holds, report-only, as R-LAW-3's "meanwhile" made true against committed bytes |
| H2 | dropped (blocks the ruled route; R-LAW-3 is the ruled mechanism) |


## 3. Step 3 — refine, and the recommendation

### Found while refining (read on this tree, 2026-12-02)

- **The load record has a consumer.** `scripts/measure_cutover.py` (F173,
  CL-693) cannot read which instruction file a session received, so it
  INFERS it from the first model call's prompt size (R-F171 section 1: OLD at
  117,252 tokens or more). L2 replaces that proxy with the record itself. The
  30-day sweep (step 2) has already deleted part of R-F171's before window
  (2026-11-06 to 11-12 still stands; the placebo window from 2026-10-23 is
  going). So a digest kept now is what any later replay (RP-BUILD-1) would
  stand on.
- **Where a drift line reaches the session.** `tools/hooks/session_start.py`
  `compose` already prints, from the system, what a session must know at
  start, clear and compaction (binding, collisions, progress, the close
  queue), and its output is recorded in the session's own transcript as a
  `hook_success` attachment. One line there, printed ONLY when the tree's
  hook settings or hook files differ from the committed bytes, does two things
  at once: it TELLS the session, and it RECORDS in that session's transcript
  which hook state it started under. Nothing else in the estate records that
  today (step 2, at H).
- **The peer-message forms are measured, not assumed.** Step 1's transcripts
  begin non-typed prompts with *"Another Claude session sent a message:"*
  followed by `<cross-session-message`, or with `<agent-message`,
  `<task-notification>`, or `<cross-session-message` alone (queued forms,
  E5). Because step 2 found the hook's input undocumented for these, the
  skip test reads the prompt's first non-blank line against all of these
  forms.

No new option arises: each refinement is a part of a surviving option (P1,
L2, H1), which step 1 broke on the stores.

### Dropped, with the step that dropped them

P2 (step 1: no target) · L0 (step 1: wrong premise) · L1 (steps 1 and 2: it
duplicates a store, and its extra is lazy-load reasons the estate does not
have) · S1 (steps 1 and 2: the vendor's 40,000-character cap cuts `scripts`)
· S2 (steps 1 and 2: five times the prompt hook's volume, and the contrary
source's step cost) · K1 (step 1: duplicates build-method) · G1 (step 1: the
close already refuses) · H0 (step 1: drift measured) · H2 (steps 1 and 2:
blocks the ruled route, and R-LAW-3 is the ruled mechanism) · R1 (step 1:
re-opens CL-616's ruling).

### Kept, and what each is FOR (R3: what it does that no check requires)

| # | Option | Built here? | What it does that the row's check does not require |
|---|---|---|---|
| 1 | **P1**: `prompt_pointers.py` returns before any search when the prompt's first non-blank line is one of the measured non-typed forms | yes, PROVISIONAL | the row asks only whether to skip; this also names the forms in one place and pins that no typed prompt of the 1,055 changes |
| 2 | **N0**: the note question | nothing to build | answered by 14353a35; recorded so the row's second question is closed with its evidence |
| 3 | **L2**: `adaptive_apex/governance/instruction_loads.py` reads the transcript `instructions` record per session segment (path, memory type, sha256, characters) and KEEPS a digest row per segment in an estate store, so it outlives the 30-day sweep; `tools/instruction_loads.py` reports and keeps | yes, PROVISIONAL | the row asks for a log of loads; this gives the cut-over measurement a READ in place of its token-size proxy, and keeps the evidence the sweep would delete |
| 4 | **H1**: `repo_watch.hook_drift(tree)` names each of `.claude/settings.json` and `tools/hooks/*.py` whose working bytes differ from HEAD (or that is untracked); `session_start.py` prints one line when any does | yes, PROVISIONAL, report-only | R-LAW-3's "meanwhile" (repo_watch fingerprints the project file) made true against COMMITTED bytes, and the session's own transcript records the hook state it ran under. It refuses nothing |
| 5 | **S1b** (with L1): index-only folder files | NO: an experiment, pre-registered as owed | its benefit is grade E; a build would load into every session that touches a folder before anyone knows it helps |
| 6 | **G2**: act-time shell pointers | NO: an experiment, as R-F164B 8 C already says | unmeasured |
| 7 | **K0, G0** | nothing to build | the landing route exists (build-method's close-out list, the close's own `handoff_check`) |
| 8 | **Step 7**: hook trust | nothing to rule | RULED as R-LAW-3 (addendum 942); its open act, installing the managed file, is Hussain's as administrator |
| 9 | **Step 8 (R0)**: role checklists | nothing here | F149 owns the registry and CL-616 holds it open; step 8 belongs there |

### Pre-adoption checklist (addendum 411) on 1, 3 and 4

- **Reused holdout.** P1's replay set is every prompt since the fix. It was
  read in step 1 to find the forms, so step 4 must also run on prompts
  that step 1 did not read: the transcripts written after step 1's run
  (from 2026-12-02T17:40Z), plus planted forms. **Fixed by adding a fresh
  window to the gate.**
- **Hindsight labels.** P1's "typed" label is the transcript's own
  `origin.kind`, recorded at the time, not chosen after the fact. L2 and H1
  label nothing. **Holds.**
- **Small N per cell.** Task-notification and peer cells have 1,322 and
  2,841 prompts; queued typed prompts are few (15 in E5), so the queued form
  gets its own plants. **Fixed by plants.**
- **Uncounted trials.** One replay design, declared in step 1; the 0.2 floor
  is not touched. **Holds.**
- **Cost differences.** P1 lowers the hook's run time and changes no text. L2
  adds a reader and a store, run by hand or by whoever schedules it. H1
  adds about two `git` reads to every session start (measured in step 4).
  **To be measured, gate C4.**
- **A settled ruling it re-opens.** H1 reports and refuses nothing, so it
  does not touch R-LAW-3 (the managed file stays Hussain's act). L2 does not
  touch CL-693's ruled reader (R-CL743-1 (A): no second read). It offers a
  better input for any future one. **Holds.**
- **An existing module it duplicates.** L2: no module reads the
  `instructions` record (inventory, "instructions attachment": none;
  `hook_liveness.py` reads `tool_use`, not loads). H1: `repo_watch.hook_files`
  hashes the same files between two fingerprints. **H1 is built IN
  `repo_watch.py` beside it, reusing its file list, not as a new module.**

### The recommendation

**Build 1, 3 and 4 PROVISIONAL. Close the row's two questions with N0 and
P1. Record S1b (with L1) and G2 as experiments owed, not built. Step 7 is
R-LAW-3's, already ruled, and its act is Hussain's. Step 8 moves to F149.**
The reason: steps 1 and 2 show that the routing's remaining GAP is not
missing hooks. It is that what a session received (instruction files, and
hook settings) is unread and is lost after 30 days or never recorded. Four
of the six steps as written either duplicate something the estate already
has (L1, K1, G1) or a ruling already made (H2 against R-LAW-3), or they fail
on cost against the vendor's own cap (S1). The one hook change worth making
(P1) saves run time and changes no output. None of the three builds is a
`.claude` write, so none waits on a typed act.

**For Hussain, through amos-assistant:** one choice, whether to adopt
that reading of CL-691's ruling cell. Under it, steps 2 and 4 to 8 are each
resolved as above, without a separate ruling per step. And one act already
his: R-LAW-3's managed file.

### The criteria's form, fixed now, before any prediction

The gate will be `scripts/mc_r_cl691_1_routing.py`. It is deterministic, a
replay with plants rather than a sampled world, and seeded where it samples.
Its criteria will be:

- **C1 (P1, no typed change):** on every typed (`human`) prompt since the
  fix AND in the fresh window, the hook with P1 prints byte for byte what it
  prints without P1.
- **C2 (P1, every non-typed form skipped):** every planted form (each of the
  measured leading forms, wrapped and bare, CRLF and LF) returns before any
  search. A planted typed prompt that QUOTES a tag after its first line is
  still served.
- **C3 (L2):** on planted transcripts, the reader recovers each segment's
  files exactly. Keeping twice writes no duplicate. On the live transcripts,
  every `instructions` attachment in a readable file yields a digest row,
  and unreadable files are counted, never dropped silently.
- **C4 (H1):** on a planted tree, each kind of drift (settings modified, a
  hook file modified, a new untracked hook file) is named, a clean tree
  prints nothing, and a tree whose drift is only line endings normalised by
  git prints nothing. The added session-start time is measured and reported.


## 4. Step 4 — pre-registration

Committed before the gate and before any code. Nothing below was run to
write it.

**The gate.** `scripts/mc_r_cl691_1_routing.py`, committed ALONE after this
section and before any result, then not edited before the results. It prints
to stdout only. Every planted repository and transcript is made in a
temporary directory that it removes. It carries the three mechanisms of the
recommendation AS SPECIFIED HERE, as functions of its own, because the
build lands only after these results (the claim needs a READY note). The
build then ports them, and its tests pin the ported functions to the gate's
plants. There is no random sampling. The R24 seed block declares `691` for
form, and nothing draws from it.

**The mechanisms, as specified.**

- **P1** `untyped(prompt)`: True when the prompt's first non-blank line,
  stripped of leading whitespace, begins with one of FORMS = *"Another Claude
  session sent a message"*, `<cross-session-message`, `<agent-message`,
  `<task-notification>`. The hook returns "" before any search when it is
  True. The 0.2 floor and `MIN_WORDS` are untouched.
- **L2** `digest(records)`: one row per `instructions` attachment, as
  (session id, the record's uuid, its timestamp, the tree from `cwd`, and,
  per file, path, memory type, sha256 of the content, characters). `keep`
  appends rows not already kept, keyed by (session id, uuid), so keeping
  twice adds nothing. A line that does not parse is COUNTED and named by
  file and line, never dropped silently.
- **H1** `hook_drift(tree)`: from `git status --porcelain --untracked-files=all
  -- .claude/settings.json tools/hooks`, every path whose status is not
  clean, with its status letters. Git's own comparison is used, so a change
  in line endings alone (`core.autocrlf`) reads clean. The session-start line
  prints only when the list is non-empty.

**Data.** The estate transcripts `~/.claude/projects/C--dev-AdaptiveApex-*/*.jsonl`,
read as step 1 read them. Two windows of typed (`origin.kind` = `human`)
prompts: the REUSED window, from the fix (2026-11-13T10:29:04Z) to
2026-12-02T17:40:00Z, which step 1 read; and the FRESH window, from
2026-12-02T18:00:00Z to the run, which no step read. `POINTERS.md` at the
gate's own commit.

**Criteria (fixed in step 3, thresholds here).**

| # | Criterion | PASS when | Materiality |
|---|---|---|---|
| C1 | P1 changes no typed output | for EVERY typed prompt in each window, `text_for` with P1 prints byte for byte what it prints without P1 (0 differences) | one differing typed prompt is a skipped answer a person typed; a skip must cost a person nothing |
| C1f | the fresh window is big enough to say something | it holds at least 20 typed prompts; if fewer, C1 is reported on the reused window ALONE and the result says so | chosen a priori: under 20, a zero-difference count on fresh data is no evidence beyond the reused set |
| C2 | P1 skips every non-typed form | each planted form returns True (every FORM, wrapped after the *"Another Claude session sent a message:"* line and bare, with LF and with CRLF, and with leading blank lines: 4 × 2 × 2 × 2 = 32 plants); the GREEN twins return False (a typed prompt that quotes `<cross-session-message` on its second line; one that begins *"Another"*; one that mentions `<task-notification>` mid-sentence) | a missed form is a run the build claims to save; a skipped twin is C1's harm |
| C2r | P1 on the record | of the peer and task prompts in both windows, the share that `untyped` marks True is reported (expected about 100%); every one it marks False is listed by its first 60 characters | informs only: it shows any form the plants missed |
| C3 | L2 reads and keeps exactly | on a planted transcript of three segments (two files, one file, and two files including an AutoMem one) with one unparseable line, the digest is exactly the planted files and hashes, the bad line is counted once with its line number, and a second `keep` adds 0 rows; on the live transcripts, digest rows equal `instructions` attachments in readable files, with unreadable files counted | any mismatch means the record kept is not the record read |
| C4 | H1 names drift and only drift | in a planted repository with `core.autocrlf=true`: a modified settings file, a modified hook file and a new untracked hook file are each named; a clean tree, and a tree whose only change is LF to CRLF in a committed file, give an empty list | a false line at every session start is noise in every session; a missed drift is the gap |
| C4t | H1's cost | the median wall time of 5 calls on this worktree is REPORTED | informs only: no threshold is set, because none is in a decision path; the build states it |

**Plants.** RED arm, the fault (each must FAIL its criterion when the
mechanism is broken in the stated way, and the gate checks that it does):
P1 with FORMS emptied fails C2; L2 without the de-duplication key fails C3's
second keep; H1 comparing raw bytes instead of git's status fails C4's CRLF
plant. GREEN arm: the mechanisms as specified pass C1 to C4.

**Exit code.** 0 when every plant behaves (each RED fails, each GREEN
passes); 1 otherwise. C1 to C4 are printed. C1, C2, C3 and C4 decide; C1f,
C2r and C4t inform.

**Predictions, written before the run.** C1: 0 differences in both windows,
because no typed prompt of step 1's 1,055 begins with a FORM. C1f: met (the
estate types more than 20 prompts in an evening). C2: all 32 plants and
three twins behave. C2r: at least 99% of peer and task prompts marked True.
C3 and C4: pass. C4t: under 200 ms.

**Decision rule.** All four deciding criteria pass: the build goes ahead as
step 3 recommends. C1 fails: P1 is not built until the form test is narrowed
and re-registered. C2r below 99%: the forms are re-measured before building
P1, and L2 and H1 proceed. C3 or C4 fails: that mechanism is not built until
its specification is repaired, re-registered and re-run.

*Dated amendment to this pre-registration, 2026-12-02 (session A12),
committed alone BEFORE the gate exists in any commit, as the method allows.*
**H1's specification was wrong.** It said *"from `git status --porcelain
--untracked-files=all` ... Git's own comparison is used, so a change in line
endings alone (`core.autocrlf`) reads clean."* A smoke run of the gate's
PLANTED parts only (no transcript or store was read, so this is not a result)
showed otherwise. In a repository with `core.autocrlf=true`, a committed LF
file rewritten with CRLF reads ` M` under `git status --porcelain`, while
`git diff` reports no change. It was reproduced by hand in a scratch
repository: `git status --porcelain` printed ` M f.py`, `git diff --stat`
printed nothing, and `git ls-files --eol` read `i/lf w/crlf`. Status compares
stat data and size; diff compares content after git's normalisation. **H1 is
re-specified:** the tracked paths whose CONTENT differs from HEAD after
normalisation (`git diff --name-status HEAD -- .claude/settings.json
tools/hooks`), plus the untracked ones (`git ls-files --others
--exclude-standard -- .claude/settings.json tools/hooks`). The criteria,
plants (the RED arm still compares raw bytes), predictions and decision rule
are unchanged.


## 5. Step 4 — results, against the pre-registration 8eacc842 (H1 amended at 0ecefd33)

The gate `scripts/mc_r_cl691_1_routing.py` was committed alone at 0a72353a
(blob 7fa36e84) and run once, unedited, on 2026-12-02 at about 18:45Z. It
exited 0: every plant behaved. Its output is kept whole in
`research/r_cl691_1_gate_run.json`.

| # | Criterion | Predicted | Result | Reading |
|---|---|---|---|---|
| C1 | P1 changes no typed output | 0 differences in both windows | **0 differences on all 1,055 typed prompts of the reused window**; the fresh window held **0** typed prompts | PASS, on the reused window ALONE (see C1f) |
| C1f | the fresh window holds 20 or more typed prompts | met | **NOT MET: 0** | **the prediction was wrong.** Between 18:00Z and the run, no typed prompt reached any estate session; the sessions got peer and task messages only. By the pre-registration, C1 is reported on the reused window alone, and that is what the build stands on: the window step 1 read |
| C2 | 32 planted forms skipped; three typed twins served | all | **32 of 32 skipped, 3 of 3 twins served**; with FORMS emptied, 0 of 32 skipped (RED fails as it should) | PASS |
| C2r | share of the record's peer and task prompts marked untyped | at least 99% | **4,192 of 4,192 (100%)** across both windows; none missed | informs: no form the plants lacked |
| C3 | L2 reads and keeps exactly | pass | planted: files and hashes exact, the bad line counted once as line 3, first keep 3 rows, second keep **0**; the unkeyed RED's second keep added 3 (fails as it should). Live: **2,818 digest rows for 2,818 `instructions` attachments**, 30 unparseable lines counted, 0 unreadable files | PASS |
| C4 | H1 names drift and only drift | pass | planted: clean `[]`, CRLF-only `[]`, drift names `.claude/settings.json` (M), `tools/hooks/a.py` (M), `tools/hooks/new.py` (??); the raw-byte RED flagged the CRLF-only file and missed the untracked one (fails as it should) | PASS |
| C4t | H1's cost on this worktree | under 200 ms | median **144.7 ms** over 5 calls (139 to 272 ms); this tree has no drift | informs: about 0.15 s added to each session start |

**Not predicted, and recorded:** the live digest count (2,818) is 17 above
step 1's M2 (2,801). Step 1 read the files earlier, and the transcripts have
grown since: the gate reads the record as it stands at its own run. The 30
unparseable lines were not seen in step 1, which skipped any file that failed
whole (13 files) rather than counting lines. Both are what C3 asks to be
counted, not dropped.

### The recommendation after the results

**Unchanged: build P1, L2 and H1 PROVISIONAL, as step 3 recommends.** All
four deciding criteria pass. C1f's miss narrows what C1 proves, without
reversing it. P1's claim that it changes no typed output rests on 1,055
prompts step 1 had already read. Step 1 read them to measure the forms, not
to fit the form test against them. The form test itself is fixed by the
pre-registration, and C2r found no peer or task prompt it misses in 4,192.
The build's own tests pin the 32 plants and the three twins, so a later form
change that touches a typed prompt fails a test.

**Simulation leg:** scripts/mc_r_cl691_1_routing.py

**Agreement:** the three legs agree. The code (the replay of the shipped
hook) shows the hook's remaining cost on peer and task messages is run time,
not output: 0 of 4,163 drew a row, and P1 removes the run without changing
any of 1,055 typed answers. The vendor documentation (A) confirms the hook
runs on every such message and documents no origin field, which is why P1
matches the text forms and was planted on both. The record and the
documentation agree that what a session receives is recorded but unread
(2,818 load records) and is deleted at 30 days. The live tree's uncommitted
settings show that hook state is not recorded at all. They disagree in one
place: R-F164B 11.5 treated step 7 as a new question for Hussain, while the
ledger had ruled it fifteen days earlier as R-LAW-3. The record governs, and
its open act (the managed file) stays his.
