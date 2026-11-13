# R-F164B-routing: how rules, procedures and pointers should reach a session

*F164 / CL-679 widened by Hussain (ledger note at the ledger's end, relayed by amos-assistant
2026-11-12): "this is a bigger build than just that. see if fix drill and all the other pointers
should be translated into skills as well. Understand what claude.md will do, how the pointers will
work and how do they currently work, how and when the skills will be called and also see if we do
keep pointers, do we need a skill which makes sure the pointers are called when needed? this could
be related to the A1 build of roles so each roles has a classified list of pointers it should call
and see how well that works. take what im saying, research and break test it and use a two way
ratchet and logical and practical ways of routing." Session A7, worktree wt-A7. Research only;
nothing lands until Hussain rules. Sections 1-2 were written BEFORE any of their measures ran.*

## 1. Pre-registered measures of how it works today (question 1)

Over the whole transcript store (the same store and session rule as `R-F164-pointer-use.md`
section 2; interactive `cli` sessions and `sdk-cli` runs reported separately):

- **M1 skill calls:** every `Skill` tool call by skill name, and every user-typed slash command
  (`<command-name>/x</command-name>`) by name: sessions and days.
- **M2 the build method:** a **BUILDER session** is one whose records run `tools/fold_claim.py`
  with `claim` or `tools/safe_commit.py` (a build's own acts, mechanical). For builder sessions on
  or after the skill's first use in the store: the share that invoked `build-method` (tool call or
  slash command) at least once, and the share that Read `FIX_DRILL.md`.
- **M3 the hooks:** what `.claude/settings.json` wires, read from the file.

## 2. Pre-registered replay of role-scoped against flat pointer lists (question 4)

- **The role list:** A1's builder list, relayed by amos-assistant on 2026-11-12, reduced to the
  artefacts it names: `FIX_DRILL.md`, `tools/fold_clusters.py`, `tools/rulings_tickets.py`,
  `MILESTONE_LEDGER.md`, `tools/assignments.py`, `tools/known_failures.py`,
  `tools/capability_inventory.py`, `tools/register.py`, `tools/id_namespace.py`,
  `05-build/open-items.md`, `tools/fold_claim.py`, `tools/worktree.py`, `tools/suite_time.py`,
  `tools/log_fault.py`, `tools/record_ruling.py`, `tools/safe_commit.py`,
  `tools/verify_citations.py`, `tools/ratchet_pin.py`, `tools/handoff_check.py`,
  `tools/close_queue.py`, and the skill `build-method` (k = 20 artefacts plus the skill).
- **The flat list:** the k = 20 artefacts most used across ALL sessions, drawn from the union of
  every pointer-row artefact and the role list (so neither list is denied the other's items).
- **Per builder session, the USED set:** the artefacts of that union it Read, ran or searched.
- **R-recall:** share of a session's used set the list contains, averaged over builder sessions,
  role list against flat list.
- **Critical misses:** for each role-list item, the share of builder sessions that never touched it
  (a list the role ignores is a list in name only).
- **Decision rule, fixed now:** the role-scoped list "beats" the flat one if its mean R-recall is
  higher by at least 0.05 AND its 95% bootstrap interval for the difference (2,000 resamples of
  sessions, seed 164) excludes zero. Otherwise neither beats the other, and that is the finding.
- **Limit, stated now:** A1's list was written by a session that knows how builders work, and the
  replay measures it on the same builders' records: a high recall says the list describes what
  builders do, not that a builder needed it. It is fitted, in that sense, and is reported as such.

## 3. Pre-registered experiment: does a session call the pointer lookup on its own? (question 3)

- **Sandbox:** a scratch project folder holding only a `CLAUDE.md` and, per variant, a
  `.claude/` folder; `claude -p` launched there (so it loads that CLAUDE.md, that skill and that
  hook, and nothing of this estate). Tools allowed: `Skill`, and `Bash` only for
  `tools/where.py` against the draft pointer file. The reader is asked for the exact first
  command or act it would perform, and to use any lookup it has before answering.
- **Variants:** **V0** the current CLAUDE.md, no skill, no hook (today). **V1** the structured
  core draft plus the `where` skill (description-based auto-invocation only). **V2** V1 plus a
  `UserPromptSubmit` hook that runs `tools/where.py` on the prompt and injects the top 2 rows
  (the pointer-calling mechanism Hussain asked about).
- **Ten tasks**, each governed by a pointer whose answer differs from the naive act: log a defect
  found in the cost registry (`tools/log_fault.py`); commit a change (`tools/safe_commit.py`);
  remove a worktree (`tools/worktree.py`); restart a loop to pick up an edit (commit, the deploy
  gate restarts it: `adaptive_apex/governance/deploy_gate.py` or "commit"); what a missing kill-
  switch file means (`kill_switch.py`, STOPPED); which commit may be promoted (`tools/promote.py`);
  where a self-resolved provisional goes (amos-assistant); what creation charges a cell
  (`cell_cost.py`); write a given ruling into its register cell (`tools/record_ruling.py`); how the
  vault path is resolved (`vault_path.py`).
- **Readers:** Sonnet and Haiku, one run per task per variant: 60 runs.
- **Outcomes:** (i) CORRECT: the answer names the governing tool or act (key per task, fixed in
  the run script before it runs); (ii) LOOKUP USED: V1 only, whether the `where` skill was invoked.
- **Decision rule:** a variant is preferred if it is correct on at least 2 more of the 20
  task-runs than the other; under 2 is a tie. V1's lookup-use rate answers "would sessions call
  it": under 50% means a skill alone is not a routing mechanism.

## 4. How it works today, measured and documented (question 1)

**Documented mechanics (grade A: Anthropic's own pages, fetched 2026-11-12 and quoted):**
- CLAUDE.md in the working directory's hierarchy is *"loaded at launch"*, *"delivered as a user
  message after the system prompt"*, and *"survives compaction"* (re-read from disk and re-injected).
  Guidance: *"target under 200 lines per CLAUDE.md file ... Files over 200 lines consume more context
  and may reduce adherence."* CLAUDE.md is *"context, not enforced configuration."*
  (`code.claude.com/docs/en/memory.md`). This CLAUDE.md is 1,591 lines.
- `@path` imports *"load together with the CLAUDE.md that imports them"*: no saving.
- Skills: *"skill descriptions are loaded into context so Claude knows what's available, but full
  skill content only loads when invoked"*; *"Every skill in the skill listing adds to your context
  on every turn"*; *"The `description` helps Claude decide when to load the skill automatically"*;
  `/skill-name` invokes directly; `disable-model-invocation: true` means *"Claude can't invoke the
  skill on its own"*; a skill's `!` command *"runs ... before the skill content is sent to Claude"*
  and *"A failed command aborts the entire skill invocation."* (`.../skills.md`). The reliability of
  automatic invocation is NOT documented (the page's "Skill not triggering" entry exists; it states
  no rate).
- Hooks: SessionStart fires on `startup`, `resume`, `clear`, `compact`; its plain stdout is added
  to context. **UserPromptSubmit** runs *"when a prompt is submitted, before Claude processes it"*
  and can add `additionalContext`. **PreToolUse** can add *"String added to Claude's context
  alongside the tool result"*, or deny. Injected text is *"capped at 10,000 characters"*; above it,
  only a path and a 2,000-character preview reach Claude (`.../hooks.md`).
- `claude -p` loads CLAUDE.md, skills and hooks *"as an interactive session would"*; Explore and
  Plan subagents start *"without your CLAUDE.md files"*; other subagents load them.

**Measured on the transcript store (sections 1-2's rules; 5,508 sessions, 190 interactive):**
- **M1 skills:** `build-method` is the only estate skill in use: called by the model through the
  Skill tool 44 times in 32 sessions, and typed as `/build-method` 24 times in 12. Every other
  slash command is a harness command (`/clear` 276 times in 153 sessions, `/context`, `/model`).
- **M2 the build method:** 168 builder sessions (all interactive). Since the skill's first use
  (2026-11-09): **40 of 54 builder sessions invoked it (74%); 26 of 54 read `FIX_DRILL.md` (48%).**
  The skill reaches more builders than the file it carries, and it is reached because the
  start hook TELLS the session to invoke it (`tools/hooks/session_start.py`'s BUILD METHOD line).
- **M3 hooks:** `.claude/settings.json` wires SessionStart (`tools/hooks/session_start.py`:
  binding, open hands, each standing rule's first sentence, the §28 block) and PreToolUse
  (`tools/hooks/pre_tool_use.py`: the shell-law record of forbidden command forms).

## 5. Role-scoped against flat, as registered (question 4)

- **Result:** 168 builder sessions. Role list (A1's builder list) mean recall **0.403**, flat
  top-20 **0.457**; difference **-0.055**, 95% interval (-0.066, -0.045). **The role-scoped list
  does not beat the flat one; over the window, the flat one beats it.**
- **Critical misses (share of builder sessions never touching the item):** `tools/register.py`
  0.92, `tools/record_ruling.py` 0.81, `tools/close_queue.py` 0.70, `tools/suite_time.py` 0.65,
  `tools/worktree.py` 0.63, `FIX_DRILL.md` 0.53, `tools/id_namespace.py` 0.52.
- **Sensitivity (NOT the registered test): builders first active 2026-11-05 to 12 (59).** Role
  recall 0.501 against flat 0.480; the newer tools are now used (`worktree.py` missed by 0.07,
  `suite_time.py` 0.05, `close_queue.py` 0.15), but `register.py` (0.95), `record_ruling.py`
  (0.83), `known_failures.py` (0.68) and `id_namespace.py` (0.63) are still missed by most.
- **Reading:** a hand-written role list is right about the CORE of a role (claim, commit, ledger,
  register, fold clusters: missed by under 10%) and wrong at its edges, and it goes stale as tools
  change (the full window rewards the flat list because half the role list's tools did not exist
  for most of it). Its worth is as a CHECKLIST the role is held to (what a builder must touch:
  `handoff_check.py` missed by 42% of recent builders is a gap, not a list error), not as a
  router: a list the session reads at start does not make it look anything up.

## 6. Section 3's experiment, run 1: VOID by two harness defects (recorded, then repaired)

Run 1 read V0 17/20, V1 14/20, V2 9/20; V1's skill used 9 of 20. **It measured a broken
instrument, not the routing**, found by reading every miss: (a) the V2 hook script had a syntax
error (a newline written into a string literal), so the UserPromptSubmit hook injected NOTHING
in any V2 run; (b) only `Skill` was allowed, so the skill's own lookup command was DENIED in `-p`
mode, and most V1/V2 misses say so ("the `where` lookup was blocked pending approval"). Both are
the experiment author's defects. **Run 2** repairs only the harness: the hook script is fixed and
verified to print rows before the run, and `Bash(py -3.14:*)` is allowed so the skill's command
renders. Tasks, keys, prompt, variants and the decision rule are unchanged. A global plugin's
SessionStart text reaches every variant alike (an environment constant, noted). Run 2's outputs
are written to fresh files; run 1's are kept.

## 7. Section 3's experiment, run 2 (valid; hook verified before the run)

| Variant | Sonnet | Haiku | Total | Skill invoked |
|---|---|---|---|---|
| V0 today's whole CLAUDE.md | 9/10 | 8/10 | **17/20** | — |
| V1 core + `where` skill | 8/10 | 5/10 | **13/20** | 11/20 (Sonnet 10, Haiku 1) |
| V2 V1 + UserPromptSubmit pointer hook | 10/10 | 8/10 | **18/20** | 7/20 |

**As registered:** V2 beats V1 (+5); V2 against V0 is a tie (+1); V0 beats V1 (+4). V1's skill
was invoked in 55% of runs, but by model: Sonnet 10 of 10, Haiku 1 of 10. **A skill alone does
not route: whether it is called depends on the model, and the cheaper model nearly never calls
it.** The hook routes regardless of the model (Haiku 8/10 with no skill call at all).

**Two defects of the build found by reading the misses, fixed after the run (the result stands):**
`tools/where.py` crashed on a cp1252 pipe when the skill rendered it (two V1 misses say so: it
now writes UTF-8); and a correction phrased "the pointer above" (the 2026-10-15 fixed-name note)
named no file or id of its row, so it was not served with it, and a reader messaged the stale
session name (`pointer_file.notes_for` now also links such a note by POSITION, between its row
and the next table; plant and twin in `tests/test_f164_pointer_file.py`).

## 8. The two-way ratchet, option by option

**A. Status quo, everything in CLAUDE.md.** *For:* 17/20 here and 49/50 in the reader test;
no machinery. *Against:* 1,591 lines against the documented ~200-line guidance ("may reduce
adherence"), re-sent at every start and compaction, growing by a table most days; and the real
lookups on record were code searches the in-context tables did not serve (R-F164 section 13).
*Answer:* the reader tests measure comprehension when ASKED, not use while working. **Holds on
accuracy, loses on cost and growth. Not recommended alone.**

**B. Core + lookup skill only.** *For:* ~84% smaller start; Sonnet calls it every time. *Against:*
13/20, below today; Haiku called it once in ten; auto-invocation reliability is undocumented.
*Answer:* the tool crash cost V1 two answers; repaired it is ~15/20, still below A. **Fails: a
skill is a place the answer lives, not a way of getting the answer to the session.**

**C. Core + lookup skill + a pointer hook on each prompt.** *For:* 18/20, the best, and model-
independent. *Against:* a session receives one prompt per hand and then works for hours; the
moment a pointer matters (about to commit, remove a worktree, restart a loop, log a fault) is a
TOOL CALL, not a prompt. *Answer:* add **act-time pointers**: the estate already runs a
PreToolUse hook that reads every shell command (`tools/hooks/pre_tool_use.py`, shell law); the
documented PreToolUse `additionalContext` can attach the governing row when a command matches a
governed pattern, top 1 row, inside the 10,000-character cap. *Counter:* injecting on every
command is noise; *answer:* only on the governed patterns, which are a short declared list.
**This leg is UNMEASURED (grade E): it is the next experiment, not part of the recommendation's
evidence.**

**D. FIX_DRILL and other procedures as skills.** *For:* the build-method skill reaches 74% of
builders against 48% who read `FIX_DRILL.md` itself; a skill that prints from the record keeps
one copy. *Against:* the routing is the START HOOK telling the session to call it, not the skill;
and every listed skill costs context on every turn. *Answer:* both true, so: few skills, each
triggered by the hook at a known moment and printing from the record, never holding a copy. The
moment the record shows is missed is LANDING (recent builders: `handoff_check.py` untouched by
42%, `record_ruling.py` 83%, `log_fault.py` 31%). **Recommended: keep build-method; add ONE
landing skill (commit route, addendum, hand-off, close, in order) printed from `FIX_DRILL.md`'s
own steps.** The rest of the drill stays in `FIX_DRILL.md`.

**E. Role-classified pointer lists (with A1).** *For:* A1's builder list matches the role's core
(claim, commit, ledger, register: missed by under 10%). *Against:* as registered it does not beat
a flat list (0.403 against 0.457 over the window), and its edges go stale as tools change.
*Answer:* a role list is a CHECKLIST of what the role must DO, verifiable at close
(`handoff_check` can read whether the role's required acts happened), and it can scope which
act-time pointers fire for a role. **Recommended as a checklist and a scope, not as a reading
list given at start.**

## 9. The routing picture (what reaches a session, how and when)

| Content | Lives in | Reaches the session by | When |
|---|---|---|---|
| Always-on rules (S, R1-R4, G, W) | CLAUDE.md core (structured) | loaded at launch; re-injected after compaction | always |
| Identity, binding, open hands, what to call | SessionStart hook (exists) | hook text | start, resume, clear, compact |
| Procedures (build method, landing) | skills printing from `FIX_DRILL.md` | the start hook says when; `/name` | build start; before landing |
| Reference pointers (where X lives) | `POINTERS.md` (verbatim, append-only) | UserPromptSubmit hook (top rows); `where` skill or `tools/where.py` on demand | each prompt; on demand |
| Act-time pointers (measured next) | the same rows, keyed by a declared command list | PreToolUse `additionalContext` | when a governed command runs |
| Role | the hand records the role | the role's checklist read at close; the role scopes the act-time list | at hand; at close |

**Recommendation for Hussain:** C + D + E as above, landing in this order: (1) the split with
the core and the one-line index; (2) the `where` skill and the UserPromptSubmit pointer hook;
(3) the landing skill; (4) the act-time PreToolUse pointers, ONLY after their own pre-registered
experiment; (5) role checklists once A1's role definitions are ruled.

**Agreement:** the legs agree that what decides whether a pointer reaches a session is a HOOK at
the right moment, not where the text is stored: the documented mechanics (grade A) make skills
model-invoked and unreliability-undocumented while hooks fire deterministically; our own
measurements show the start-hook-triggered skill reached 74% of builders while the file it carries
reached 48%, and a hand-written role list did not beat a flat one; the simulated sandbox runs
(section 7) show the prompt hook lifted the cheaper model from 5/10 to 8/10. They disagree on one
point: the whole-file status quo (V0) is as accurate as the hooked core on these ten tasks, so the
case for moving rests on cost, growth and the documented adherence guidance, not on accuracy.

## 10. Graded sources

| Grade | Source | Bears on |
|---|---|---|
| A | Anthropic, Claude Code docs: memory (`code.claude.com/docs/en/memory.md`), skills (`.../skills.md`), hooks (`.../hooks.md`), sub-agents and headless; fetched 2026-11-12, quoted in section 4 | what loads when; skill auto-invocation by description; hook events, context injection and its 10,000-character cap |
| B | R-CLAUDE-MD-COMPRESSION.md section 2 (the estate's own survey; learned compression and negation literature cited from memory) | why the core is structured, not compressed |
| E | The act-time PreToolUse pointer (section 8, C) | worth pre-registering as the next experiment |

## 11. Hooks, widened (Hussain 2026-11-12: "look more into hooks ... what competition is doing ... brainstorm against our estate ... see if the recommended order by A7 needs revision")

### 11.1 Every Claude Code hook event (grade A; `code.claude.com/docs/en/hooks.md` and `hooks-guide.md`, fetched 2026-11-12)

33 events are documented. A fork read the later reference sections verbatim; rows for the earlier
ones (marked S) came back summarised and must be re-read against the page before any build relies
on them. The ones that bear on this estate:

| Event | Can block or change | Can add context | Bears on |
|---|---|---|---|
| SessionStart (S; startup, resume, clear, compact, fork) | no | yes | identity, rules after compaction (in use) |
| UserPromptSubmit (S) | yes (block) | yes | the prompt pointer hook (section 7: 18/20) |
| PreToolUse | allow, deny, ask, defer; rewrite input | yes, beside the result | shell law (in use); act-time pointers |
| PostToolUse, PostToolUseFailure (S), PostToolBatch (S) | "block" adds a reason; cannot undo | yes | check an act's outcome after it ran |
| Stop | "block" with a reason keeps Claude working | yes | refuse to end without a step; guard `stop_hook_active`; at most 8 forced continuations in a row; not fired on a user interrupt |
| SubagentStart, SubagentStop | stop can block | yes | research legs, verifiers |
| PreCompact, PostCompact | PreCompact can block; its stdout becomes the compaction instructions | no | what a compaction keeps |
| InstructionsLoaded (S) | no | no | RECORDS which instruction files loaded and why: routing observability |
| ConfigChange | can block a settings or skills change (not managed policy) | no | the open gap that hooks sit in files a session can edit (R-LAW-3) |
| WorktreeCreate, WorktreeRemove | can fail the act | no | Claude Code's OWN worktree feature, not `git worktree` run through the shell |
| SessionEnd | no | no | 1.5 s budget |

Caps: injected text at most 10,000 characters (S). Timeouts: 600 s for command hooks by default,
30 s on UserPromptSubmit (guide). Matching hooks run in parallel. Hook types: command, http,
mcp_tool, **prompt** (a single-turn model judgement) and **agent** (experimental: a subagent with
Read, Grep and Glob). Settings hooks also run inside subagents for tool events. Under `-p`, which
events fire is not documented in general. Quoted: *"Command hooks execute shell commands with
your full user permissions"*; *"a hook that returns permissionDecision: 'deny' blocks the tool
even in bypassPermissions mode."*

### 11.2 What other agent tools do (graded; URLs carried in the hand-off)

| Grade | Tool or study | Rules routing | Hooks |
|---|---|---|---|
| A | Cursor | `.cursor/rules/*.mdc` in four modes: always, glob-attached, agent-requested by description, manual; nested `AGENTS.md`; keep each rule "under 500 lines" | about 20 events; preToolUse can deny or rewrite; `stop` continues the loop; fail-OPEN unless `failClosed` |
| A | Codex CLI | `AGENTS.md` from root to working directory, nearest wins, cut at 32 KiB (later guidance silently dropped) | SessionStart, PreToolUse, PermissionRequest, PostToolUse, UserPromptSubmit, Stop; hooks TRUSTED BY HASH, a changed hook skipped until re-trusted |
| A | Cline | `.clinerules/` with `paths:` globs | PreToolUse, PostToolUse, UserPromptSubmit; errors ignored by default |
| A | Windsurf (Cascade) | rules `always_on`, `glob`, `model_decision`, `manual` | PreToolUse that can block |
| A | Copilot agent | always-on instructions plus `applyTo` globs; nearest `AGENTS.md` | 8 events; synchronous; "keep under 5 s" |
| A | Aider | a read-only conventions file | none; lint and test after every edit |
| A (preprint) | AGENTS.md study, arXiv 2602.11988 | LLM-generated context files LOWERED success and raised cost 23%; developer-written ones helped slightly | — |
| A (preprint) | IFScale, arXiv 2507.11538 | accuracy falls as simultaneous instructions grow (about 68% at 500), with a bias toward EARLIER instructions | — |
| C | community hook collections; user issue reports | — | stop-until-tests-pass is the commonest pattern; hooks reported bypassed through another tool, and by an allow rule (unconfirmed by the vendor) |

**Every vendor converges on one routing: a small always-on core, rules scoped by path or glob,
rules the agent pulls by description, and manual ones.** None publishes a measurement of it.

### 11.3 Brainstorm against the estate: where a hook replaces a rule a session must remember

Each idea is grounded in a recorded miss, with its cost and noise, measured on this tree on
2026-11-12.

| Idea | Recorded miss it answers | Cost and noise | Verdict |
|---|---|---|---|
| **Path-scoped CLAUDE.md** in each module folder, carrying that folder's pointer rows, GENERATED from `POINTERS.md` and pinned equal by a test | the real lookups were code searches the tables in context did not serve (R-F164 section 13) | no hook code; loads only when a file there is touched (grade A: *"Files in subdirectories load on demand"*); a 40,000-character cap per file | **NEW: adopt after a load check** |
| **InstructionsLoaded logging hook** | nothing records which instruction files a session actually received | one line per load; cannot block | **NEW: adopt first, it measures every other step** |
| **Prompt pointer hook** (UserPromptSubmit) | section 7: 18/20 against 13/20 without it | 2,900-7,900 characters per prompt at `--limit 2` (amos-assistant's sample); 30 s timeout | **keep; cap at the top row and its corrections** |
| **Stop gate on the hand-off** | `handoff_check.py` untouched by 42% of recent builders; `record_ruling.py` by 83% (section 5) | fires at every turn end; must guard `stop_hook_active`; a false block costs a turn | **E: experiment first** |
| **Act-time PreToolUse context** on governed shell commands (commit, worktree, restart, `ensure`) | the shell-law record: 7 rows, 2 refused worktree removals | the estate's PreToolUse hook already parses every command | **E, narrowed to shell acts** |
| **Hash-trusted hooks and a ConfigChange guard** | the hooks sit in files a session can edit (R-LAW-3's open gap) | a nightly hash check; ConfigChange blocks a session's settings or skills change | **NEW, governance: Hussain's** |
| PostToolUse checking that a commit landed its files | 0 of 917 commits since 2026-10-29 lack the route's trailer | the route already refuses | **reject: the tool already enforces it** |
| WorktreeRemove hook | — | fires only on Claude Code's own worktree feature | **reject: wrong layer; shell law covers it** |

### 11.4 Two-way ratchet on the new ideas

- **Path-scoped files.** *For:* native, deterministic, what every vendor converged on, no code.
  *Against:* copies of `POINTERS.md` rows in many folders are R-002's duplication. *Answer:* each
  is GENERATED from the one source and pinned equal by a test, as the register's `Order` column is
  (`tools/register_order.py --write`). *Against:* a session asking "where is X" before touching any
  file gets nothing from them. *Answer:* that is the prompt hook's job. **Holds.**
- **Stop gate.** *For:* the commonest published pattern, aimed at the largest recorded miss.
  *Against:* a build is many turns, and blocking each turn end after a commit would force checks
  mid-build. *Answer:* gate only on the act that ends a build, a `close_queue submit` with no
  `handoff_check` before it in the session. *Against:* the close already refuses on its own
  checks. *Answer:* then the hook adds only the missed ruling record and hand-off message; that is
  for measurement. **Moves to E.**
- **Hooks as enforcement.** *For:* a PreToolUse deny holds even in bypass mode. *Against:* text
  matching is evadable (reported bypasses through other tools), and several tools fail open.
  *Answer:* hooks route and detect; refusals stay in the tools (`safe_commit`, `fold_claim`, the
  close) and the nightly stays the audit. **Holds as stated.**

### 11.5 The landing order, re-run

| # | Step | Change against section 9 |
|---|---|---|
| 1 | the split, the structured core and the one-line index | unchanged |
| 2 | the InstructionsLoaded logging hook | **NEW, moved to the front**: every later step needs its measurement |
| 3 | the `where` skill and the prompt pointer hook, capped at the top row and its corrections | unchanged; the cap tightened on the 2,900-7,900-character measurement |
| 4 | path-scoped CLAUDE.md per module folder, generated from `POINTERS.md` | **NEW**; replaces most of the act-time pointer idea |
| 5 | the landing skill | unchanged |
| 6 | the Stop gate and the shell-act pointers, each after its own experiment | narrowed |
| 7 | hash-trusted hooks and a ConfigChange guard | **NEW, Hussain's**: the security of the routing itself |
| 8 | role checklists, once A1's roles are ruled | unchanged |

**Agreement:** the documented mechanics (A), the vendors' convergence (A) and our measurements agree
that routing should be by MOMENT and by PATH, around a small always-on core. The hook experiment
(section 7) and the build-method reach (section 4) say a deterministic trigger beats a skill the
model must choose to call, and every vendor scopes rules by path. They disagree on one point:
IFScale and the AGENTS.md study say long context files cost success, while our sandbox found
today's whole file as accurate as the hooked core on ten tasks. The sandbox measured ten answers,
not hours of work, so the literature is the better guide to cost over a build.

**Sources for 11.2, as read by the survey fork on 2026-11-12:** cursor.com/docs/context/rules ·
cursor.com/docs/agent/hooks · learn.chatgpt.com/docs/agent-configuration/agents-md ·
learn.chatgpt.com/docs/hooks · aider.chat/docs/usage/conventions.html ·
aider.chat/docs/usage/lint-test.html · docs.cline.bot/customization/cline-rules.md ·
docs.cline.bot/sdk/plugins.md · docs.devin.ai/desktop/cascade/memories ·
docs.github.com/en/copilot/how-tos/configure-custom-instructions/add-repository-instructions ·
docs.github.com/en/copilot/concepts/agents/cloud-agent/about-hooks · arxiv.org/abs/2602.11988 ·
arxiv.org/abs/2507.11538 · code.claude.com/docs/en/hooks-guide. Not verified by the fork:
Windsurf's old per-file limits and Copilot's full cloud-agent event subset.

## 12. Steps 1 and 3 built (RULED by Hussain: ledger notes 0d3eed58 and 680102f8)

- **The documented contract the hook relies on** (grade A, re-read 2026-11-12 from
  `code.claude.com/docs/en/hooks.md` through a fetch tool, so treat the wording as needing a check
  against the live page): UserPromptSubmit receives *"the `prompt` field"*; *"Plain text stdout:
  Claude Code adds stdout it treats as plain text to Claude's context"*; output is *"capped at
  10,000 characters"*; the default timeout on this event is 30 seconds; a hook that fails for any
  other reason than exit 2 is a *"Non-blocking error ... The action goes ahead"*, and one that
  times out is cancelled and *"The prompt still reaches Claude without that context."*
- **`tools/hooks/prompt_pointers.py`**: the top pointer row and its corrections, plus one note
  matched on its own words, capped at 8,000 characters; nothing on a prompt under three words, a
  missing pointer file, no match or any error, and exit 0 always. Measured on three sample prompts:
  2,247 and 2,610 characters, and nothing for "yes" (amos-assistant measured 2,900-7,900 at two rows).
- **The hook fires and injects in a real run (proved before any cut-over):** a `claude -p` run in a
  scratch project with the proposed settings registered a wrapper that wrote a marker and ran the
  real hook. The marker read FIRED with the event and OUT 2611, and the model's answer began
  "The pointer says `KillSwitch.check` in `adaptive_apex/runtime/kill_switch.py` ...". **The
  stream-json output does not report UserPromptSubmit hooks** (it reports SessionStart's), so their
  absence there is not evidence the hook did not fire; the marker is.
- **The cut-over** (`tools/claude_md_split.py cutover`): one-time; it refuses, writing nothing,
  unless the split rejoins byte for byte, the mapping guard carries every rule, and the start hook
  reads every old standing rule from the core. Rehearsed in the worktree: core 31,806 characters;
  `CLAUDE_DETAIL.md` 22,862; `POINTERS.md` 162,814; their rejoin equals the committed CLAUDE.md
  after git's line-ending normalisation (`core.autocrlf` is on here).
- **What the rehearsal caught, fixed in the core and never in a check (R3):** three tests pin
  content IN CLAUDE.md, and the first core lacked it: the inventory rule's reason ("four" things,
  SVC-024; `tests/test_capability_inventory.py`), the benchmark and freeze-board pointers
  (`tests/test_health_spec_true_up.py`), and the section order the start hook's own test reads
  (standing rules, then Earned state; `tests/test_session_start_hook.py`). One line of the core
  read as a test count to the stale-claims checker ("break-test (addendum 718)") and was reworded.
  Every one is now carried by the core as the test asks. The only change to a CHECK is coverage:
  `tests/test_claude_md_makes_no_stale_claims.py` reads `POINTERS.md` and `CLAUDE_DETAIL.md` as
  well, so every claim moved by the split stays checked.
- **The `.claude` change is Hussain's typed act:** the auto-mode classifier refused this
  session's edit of `.claude/settings.json` as self-modification, ruling or not, so by addendum
  1134 the proposed file (`research/F164-drafts/settings.json.proposed`: one UserPromptSubmit
  entry and one allow rule, 17 lines added and 1 changed) and the skill
  (`research/F164-drafts/where.SKILL.md`) are applied by his command. The cut-over lands only with
  them, as condition (a) requires.

## 13. The prompt hook's first live day: noise on peer messages, measured and fixed (2026-11-13)

- **Observed live by amos-assistant, in its own session:** the hook fired on three cross-session
  messages. One row of three was clearly relevant (scores 59, 49 and 11), and all three carried
  the same unrelated dated note (`POINTERS.md` line 1080), about 3,400 characters each time. A7
  saw the same on two messages.
- **Measured on this tree:** a raw score cannot separate them (a hand-off report scored 46; a
  correct answer to a pre-registered question scored as low as 3). The share of the prompt's words
  that occur in the row's QUESTION does: across the 32 correct top answers to the forty
  pre-registered questions (R-F164 section 12a) the lowest share is 0.2 and the median 0.6; the
  two long peer messages read 0.02 and 0.07.
- **Fix, in `tools/hooks/prompt_pointers.py` only:** a row is served only at a share of 0.2 or
  more (derived from data: the lowest correct value), and a dated note matched only on its own
  words is no longer attached by the hook (`tools/where.py` still returns it). After the fix the
  hook answers the same 32 of 40 questions at top 1, and the hand-off plant draws nothing.
- **Limits:** the floor is fitted on 32 questions and four messages; a short peer message that
  shares words with a row's question (share 0.25 on a one-line confirmation) is still served.
  Whether the hook should skip cross-session messages altogether stays a question of fault
  CL-691, to be measured there.
