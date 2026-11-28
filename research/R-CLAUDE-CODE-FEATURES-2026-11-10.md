# Claude Code features for AMOS agent workflow: research, 2026-11-10

Read-only research. Nothing was changed or committed, and no gate, test, loop or close was run. Repo HEAD b8eacb1c; the vault as it is on disk.
"UNVERIFIED" marks anything I could not check by reading or running it.

## 1. What exists today (measured)

| Thing | Where | State |
|---|---|---|
| SessionStart hook (R-LAW-1) | `.claude/settings.json` -> `tools/hooks/session_start.py` (239 lines) | Wired for the matchers startup, resume and compact. Prints the binding, the first sentence of each standing rule, §28 [AMENDED v1.7] and the close route (`session_start.py:175-177`, via `close_queue.route_lines`). The route lines also tell the assistant whether the close waiter is armed (`close_queue.py:104-115`). |
| PreToolUse shell law (R-LAW-2) | `tools/hooks/pre_tool_use.py`, `adaptive_apex/governance/shell_law.py` | Matcher `Bash|PowerShell` only. Seven rules (`shell_law.py:60-87`): stash, clean -x/-X, rewinding checkout, worktree remove, kill by image, benchmark under hold, protected ref. REFUSES from `ENFORCE_FROM` = 2026-11-04 (`shell_law.py:48-49`). Fails open (R-F121-6). |
| Refusal record | `data/governance/shell_refusals.jsonl` | **2 rows ever**: one `kill_by_image` REPORT (2026-10-28, prod-2f) and one error row (2026-10-29). The scoreboard reads `refusals 0` for every session. UNVERIFIED: whether the hook fires in every session. A quiet record and a dead hook look the same, which is the gap R-F121-6 itself names. |
| Sanction ladder (R-LAW-4) | `adaptive_apex/governance/sanction_ladder.py`, `tools/agent_law.py` | Built (addendum 980). It has nothing to act on yet (0 refusals). |
| Managed settings (R-LAW-3) | `C:\Program Files\ClaudeCode\managed-settings.json` | **ABSENT**. Checked today; the legacy ProgramData path is absent too. A prepared file has sat at `C:/t/f121/managed/managed-settings.json` since 2026-10-29. It sets `allowManagedHooksOnly: true`, carries the deny rules, and scopes both hooks to this estate's trees with an inline wrapper. `disableBypassPermissionsMode` was dropped by ruling. `repo_watch.py:108-114` already fingerprints the managed path. |
| Project skills, agents and commands | `.claude/skills`, `.claude/agents`, `.claude/commands` | None in the repo. None at user level: `~/.claude/agents` and `~/.claude/commands` are absent, and `~/.claude/skills` holds only `synced`. |
| Statusline | project and user settings | None. |
| Permission rules | `.claude/settings.local.json` | Hundreds of allow rules and no deny rules. **Hussain starts sessions with permissions skipped** (dated note under addendum 942, his *"yes"*). That note records that "a bypass session skips the deny rules", so a deny rule does not bind these sessions. |
| Register snapshots | `register_shape.snapshot`, called on each alerts cycle (`scripts/loop_alerts.py:191-200`) | Exists. 56 snapshots kept for open-items. Only SOUND content is copied (`register_shape.py:496-500`). |
| 28.D session-start duty | `tools/assignments.py:87,147`; `promotion.py:627-` | Built: each hand records the line (HEAD, live-ready, attribution). |
| Close route | `close_queue.py`; `tools/close_queue.py` with submit, wait and report | Built. `submit` runs the static verify, LEFTOVERS lint included, before it queues anything (`tools/close_queue.py:344`). A finished close left unrelayed pages hourly (`alerts/rules.py:676-712`). |
| Blind read | `scripts/fix_loop.py`, verbs read and pack (the pack carries no diagnosis, line 87) | Built. FIX_DRILL step 16 requires "a different session". |
| Commit route | `tools/safe_commit.py` | Measured with git log: all 479 commits since 2026-11-01 carry the `Commit-Route` trailer. Not a gap. |
| Codex | `AGENTS.md` (untracked, dated 2026-11-05) | One Codex builder has run here (session `codex-f10-20261106`, addendum 1094). Claude Code hooks do not run in Codex. |

Capability inventory (`tools/capability_inventory.py --check`):
- `subagent`, `statusline`, `Stop hook`, `codex` and `register snapshot` match no module.
- `skill`, `workflow` and `dashboard` match only unrelated modules (forecast skill, judge, health authority).
- `handoff`, `leftovers`, `scoreboard` and `blind read` match the built governance modules listed above.

## 2. Session errors since 2026-11-01, by kind (ledger lines 93400 to 96750, addenda ~1006 to 1116)

These are counted from what the ledger itself records as a session's own error or correction, found by keyword search and then read. It is a crude census, so treat each count as a floor, not a total.

| Kind | Count | Where (ledger, with quote) |
|---|---|---|
| A. A script opened a shared file for WRITING before reading it, and the file was emptied | **3** | 2026-11-06: `id_registry.py` emptied in the shared tree ("a script of mine opened ... for writing before reading it", addendum ~1097, "Corrections of my own" item 3). 2026-11-10 09:50: vault `open-items.md` emptied to 0 bytes (addendum 1111, `open(p, "wb").write(fix(open(p, "rb").read()))`). 2026-11-10 11:15: the same file again (addendum 1112 INCIDENT: "Not recoverable: any other session's uncommitted edit to that file between 09:58:56 and 11:15"). Two of the three addenda say the trap was already in that session's own memory notes. |
| B. A wrong or stale figure or attribution stated to Hussain or in the record | **5** | Addendum 1024's "about 550 family cells a day" was STALE (dated correction 2026-11-02). The wrong owner module near addendum 1033 (dated correction 2026-11-02). "19 of 210 coins ... a new finding" was told to Hussain, and the addendum admits "R4 steps 2 and 3 were skipped before speaking". c5's wrong test attribution (dated correction 2026-11-04). The assistant "had told him about twelve" provisionals when there were up to 119 (addendum ~1104, "A correction, made after his word"). |
| C. No before-suite baseline, because the run was killed by a session restart | **3** | c5, the note under addendum 1061: "its baseline run and one later run were killed by session restarts". The F132 suite: "two earlier runs died in session restarts". The CL-570 build: "first run was lost to a restart". |
| D. A LEFTOVERS tag written in a form the close cannot read | **3** | prod-7a, 2026-11-02 (six lines, found when the close FAILED). c5, 2026-11-04 (`FAULT CL-n` and a semicolon). prod-53, 2026-11-09 (a semicolon). Since 2026-11-06, `close_queue submit` lints this before queueing, so this error now costs minutes rather than a failed close. |
| E. An append-only record deleted | 1 | "I then deleted that first run's two RED gate records when re-running, before committing them" (addendum ~1099, own errors). |
| F. A build that did not read the thing's own docstring (R4 step 2, drill step 3) | 1 | The same addendum: Good Friday is "deliberately EXCLUDED", "unread by me". |
| G. A regression shipped and found by a peer | 1 to 2 | 97178eb2 inflated the loops' import closures from 208 files to 929 (dated note under addendum 1036). A nightly line naming a global that does not exist (addendum ~1099, step 18). |
| H. An addendum number collision | 1 | Addendum 1038: "appended as 1037 while amos-assistant's ... took 1037". |
| I. A non-Claude agent left its build half-folded, left drafts at the repo root, and held claims others waited on | 1 | Notes under addendum 1094: prod-8a finished the fold, the `.codex_f10_` drafts were moved, and CL-580 "waits on codex-f10's claim". |
| J. Wrong tree, a commit outside the route, or a missed hand-off report | **0 found** | The trailer count is 479 of 479, and the ledger records no wrong-tree incident (CL-580 is a code fault in how hands record the tree, not a session act). I found no missed hand-off report in the ledger text, but I did not check this against `assignments.py` report records (UNVERIFIED). |

For context, `tools/assignments.py scoreboard` (all-time) shows about 211 hands, 57 half-finished and 28 reopened. That is the accountability problem Hussain named in addendum 773, and the close route already exists to handle it.

## 3. Claude Code mechanisms: what was checked

From the hooks documentation (code.claude.com/docs/en/hooks, fetched today; I read the first 100k characters of a 292k-character page):
- **Stop** fires "When Claude finishes responding". That is every turn end, not the end of a session. Exit code 2 "Prevents Claude from stopping, continues the conversation"; `decision: "block"` takes a `reason`. A Stop hook therefore cannot know that a build is ending; it can only test a condition at each turn end. `stop_hook_active`, the loop guard, was not in the part I read: UNVERIFIED here, though it appears in earlier versions of the docs.
- **SubagentStop** behaves the same way for a subagent.
- **PostToolUse**: "No [block] | Shows stderr to Claude; the tool already ran". It can report damage at once but cannot prevent it.
- **PreToolUse**: exit code 2 "Blocks the tool call", as does `permissionDecision: deny`. An `Edit|Write` matcher exists. The exact `tool_input` fields for Edit and Write were not in the part I read (UNVERIFIED; `file_path` is expected).
- **UserPromptSubmit** can add context to a prompt or block it.
- Hook types include `prompt` (a single-turn model judgement) and `agent` (marked "experimental and may change").
- **`allowManagedHooksOnly`**: "Your user, project, local, and plugin hooks are blocked." **Consequence: once the managed file is installed, every NEW hook needs Hussain's elevated act.** Either build the new hooks before the install, or accept one elevated act per hook change.
- A hook sees the command text, not what the program does (addendum 941; research note §7). All three kind-A truncations were Python running inside Bash, so neither the shell law nor an Edit/Write matcher would have seen the write.
- The managed path on Windows is `C:\Program Files\ClaudeCode\managed-settings.json` (addendum 942; docs read 2026-10-28, grade A; the ProgramData path is legacy). I confirmed today that the file is absent.
- Whether hooks fire in a bypass-permissions session: I believe they do, because hooks are not permissions, but this is UNVERIFIED.
- Workflow tool: this harness lists a `workflow-authoring` skill. Whether engineering sessions have the Workflow tool enabled is UNVERIFIED.
- Statusline is a `statusLine` setting, not a hook. Whether `allowManagedHooksOnly` affects it is UNVERIFIED.

## 4. The governing record each feature answers to

- **FIX_DRILL.md:**
  - The steps table (lines 21-43), including step 16, a blind read by "a different session" (line 36); step 18, the closure set (line 38); and step 20, commits only through safe_commit (line 40).
  - LEFTOVERS (lines 67-96, addendum 700); HAND-OFF and its five sections (lines 104-150, addenda 718 and 733); ASSIGNMENT (addendum 773); the close route (lines 213-219).
  - Lines 3-5: "The one copy ... `CLAUDE.md` POINT here; none restates it." **A skill that restates the drill breaks this rule. A skill may only point to it.**
- **CLAUDE.md standing rules:** append-only files; R1 to R4; the CL-167 git extension; §28.F(iv) on worktree removal.
- **ARCH-06 §28** (vault `01-architecture/S28-infrastructure-and-deployment.md:64-90`): 28.D, the session-start duty (built). 28.F: "These rules apply to every agent regardless of its vendor or model; an agent that cannot use the estate's message channel hands off by writing its report file".
- **R-LAW-1 to R-LAW-5:** addenda 940-944 (ledger lines 91452-91522).
  - R-LAW-3's reading: "he writes `C:\Program Files\ClaudeCode\managed-settings.json` carrying the two hooks, the deny rules and the two locks".
  - The 2026-10-29 dated notes add the conditions: install AFTER 2026-11-04, with the deny rules added or their absence reasoned, the hooks scoped to the estate's trees, and the bypass lock dropped.
  - R-LAW-5: the 28.H draft is raised "no earlier than one week after the PreToolUse hook's landing". A grep of the ledger since 2026-11-01 finds no 28.H draft.
- **config/delegation_interval.yaml:** HALT classes 1 to 8, including class 5 ("a deletion or rewrite of an append-only record"), class 6 ("an external send") and class 8 ("a mechanical edit across records not individually read"); any ambiguity is a HALT.
  - Precedent, addendum 980: "Writing `.claude/settings.json` is Claude Code configuration, so it waited for Hussain's word at this terminal and was not taken on the relayed hand."
  - So every new hook, agent, skill or settings change needs his word at the terminal, and once R-LAW-3 is installed a hook change also needs his elevated act.

## 5. The starting list, verified

1. **Agent definitions for the drill's roles.**
   - Builder, researcher and close-reader: the work and the tools already exist, and no error in §2 traces to a missing role definition.
   - The blind reader as a subagent of the builder's session conflicts with step 16's "a different session" unless Hussain rules on it, because the builder writes the subagent's prompt and can leak its diagnosis. Blind reads are also rare: one in the November ledger. LOW.
   - The one agent definition the record supports is a read-only **presentation checker** for the assistant. In a fresh context it would run `scripts/check_claim.py`, `tools/id_namespace.py --check` and the record readers, and grep the ledger for RULED or ratified, before a figure or a ruling goes to Hussain. It answers kind B (5 errors). MEDIUM.
2. **Skills.**
   - The procedures are already tools that refuse bad input (`log_fault.py`, `safe_commit.py`, `record_ruling.py`, `close_queue submit`). About 70 project memory notes on their traps are loaded by every session.
   - Kind D is now caught at submit, and kind H happened once. A skill that restates the drill would break FIX_DRILL's "one copy" rule.
   - A thin **`/close-out` pointer skill** that lists only the ordered commands is LOW-MEDIUM: addendum number check -> `verify_citations` -> LEFTOVERS lint -> `safe_commit` -> hand-off -> `close_queue submit`.
   - **Detached baseline runs** (kind C, 3 losses) are a real repeated loss. The fix is a procedure: Start-Process with resumable files, per the memory note "Detached runs survive restarts". It suits a skill or a helper script. LOW-MEDIUM.
3. **Hooks.**
   - (a) *Refuse writes to append-only files outside their route.*
     - Edit/Write matchers cannot see Python inside Bash, which is how every November truncation happened; this kind of guard would have covered kind E (1 error).
     - A PreToolUse hook on Edit|Write that refuses a Write over an existing ledger, CLAUDE.md or artifacts file, and refuses an Edit whose old text does not survive in the new text, is cheap and safe. MEDIUM, as part of the integrity hook below.
   - (b) *Validate the vault register after any edit.* **This is the top finding.** Kind A happened 3 times in five days, and once left a window of edits that could not be recovered.
     - Mechanism, part 1: a **PostToolUse** hook on Bash|PowerShell|Edit|Write. Only when a guarded file's mtime has moved, it checks that the file is non-empty, that the register reads SOUND (`register_shape`), and that the ledger is no smaller than its HEAD blob.
     - On failure it exits 2 with "restore from snapshot now". On a SOUND change it takes a `register_shape.snapshot`, so the unrecoverable window falls from about 76 minutes to one tool call.
     - Mechanism, part 2: a PreToolUse shell-law rule matching `open(<p>, "w...").write(` where the same `<p>` is read inside a heredoc. This is a heuristic. It needs plants to measure false refusals, because the shell law treats heredoc bodies as data today.
     - Limits and cost: it cannot prevent the write, but it detects it within seconds. It costs a stat per tool call, and a register parse only when the file changed. Risk: per-call snapshots rotate through `SNAPSHOT_KEEP` faster, so that needs sizing.
   - (c) *A Stop hook enforcing the hand-off and tagged LEFTOVERS.*
     - Stop fires every turn, so it would nag mid-build. `close_queue submit` and the close already check the hand-off and LEFTOVERS, and I found 0 missed hand-offs. DROP as proposed.
     - A narrow Stop hook for **amos-assistant only** is cheap and uses `close_queue.waiter_alive`: when a close is queued or running and no waiter is armed, it tells the assistant to re-arm. LOW.
4. **Managed settings (R-LAW-3).**
   - Ruled and prepared. Its conditions fell due on 2026-11-04, and it is still not installed six days later. HIGH value at near-zero build cost.
   - What remains Hussain's act is the elevated write (addendum 942's Reading), after the assistant hands him the final contents and the command.
   - Caveat from the docs: `allowManagedHooksOnly` blocks project hooks. Fold any new hook (item 3b) into the file before installing, or every later hook becomes another elevated act.
5. **Workflow scripts.**
   - The method is a chain of judgements with HALT points and Hussain's rulings in between, and `fix_loop.py` already refuses a missing artefact at each ⛔ step. LOW for the method.
   - 28.D is already built into `assignments.py hand`, so a workflow for it would duplicate it. DROP.
   - Whether sessions have the Workflow tool is UNVERIFIED.
6. **A blind reader on Codex.**
   - 28.F allows any vendor. But Codex runs outside every Claude Code hook (shell law, session start), so it is outside R-LAW-1, R-LAW-2 and R-LAW-4.
   - Its one build left the fold to another session and held claims that others waited on (kind I).
   - Sending code to another vendor is arguably HALT class 6, an external send. Hussain ran that one Codex session himself, which implies consent for it, but not for a standing role.
   - Model diversity for independent reads is plausible but unmeasured. LOW; needs a ruling.
7. **A live status board artifact.**
   - The board, the scoreboard, the close report, Telegram /scoreboard and the run-room page already exist, and a claude.ai artifact sends estate data off the machine (HALT class 6). DROP.
   - A local **statusline** showing the session name, bound tree, open hand, claims, any queued or running close, and whether the waiter is armed is local and cheap, and would show a wrong-tree act at a glance. LOW, since I found 0 wrong-tree incidents.
8. **Scheduled tasks.**
   - Register snapshots already EXIST (taken by the alerts loop).
   - Re-arming the close waiter is covered by the session-start route line plus the hourly backstop page; the Stop-hook nudge in 3(c) is a cheaper top-up.
   - Claude cloud routines would be an external send. DROP.

## 6. Added by the record

- **A. Hook liveness, the absence counter.** R-F121-6 was ratified "with the absence counter logged as its own fault row" (presentation list line 667). The refusal record holds 2 rows in 13 days and 0 refusals, and nothing shows that the hook ran at all. The fix is cheap: the hook appends a per-day heartbeat count, and the nightly or `tools/agent_law.py` reads "hook silent today" against "hook ran N times, 0 matches". MEDIUM, and a prerequisite for trusting R-LAW-2 and R-LAW-4.
- **B. The 28.H draft (R-LAW-5)** was due from 2026-11-04, on the week's refusal record, and has not been raised. This is not a Claude Code feature; it is a governance act the assistant owes.
- **C. Codex parity.** If any non-Claude agent keeps working here, the hook law has to exist for it too, or 28.F's "regardless of vendor" stays prose. Codex CLI's own hook and config support is UNVERIFIED.

## 7. Ranked table

| # | Feature | Intention cited | Exists today | Gap and error count | Mechanism | Edge | Cost / risk | Ruling needed |
|---|---|---|---|---|---|---|---|---|
| 1 | Shared-file integrity hook: a PostToolUse check with snapshot, a PreToolUse write-before-read pattern, and a Write/Edit append-only guard | CLAUDE.md append-only rule; HALT 5 and 8; F46 register snapshots | Alerts-loop snapshots and a P1 alert; no check inside the session | Kind A 3, kind E 1 | PostToolUse exit 2 (detects, cannot block); PreToolUse text match | Cannot see a write whose form no pattern matches; detects, does not prevent | A stat per tool call; the heredoc pattern needs plants for false refusals; snapshot rotation needs sizing | His word at the terminal for the settings change (980 precedent); none on substance |
| 2 | Install the R-LAW-3 managed file | Addendum 942 and its dated notes | Prepared at `C:/t/f121/managed/`, not installed | Any session can edit the hooks today; 0 incidents, but it is a precondition | Managed settings with `allowManagedHooksOnly` | An administrator can still edit it; repo_watch would detect that | Every later hook change becomes an elevated act, so bundle with #1 | Already RULED; the elevated write is his act |
| 3 | Assistant presentation checker: an agent definition, read-only, fresh context | R1; R2 ("check the record before raising a ruling"); R4; memory notes "check disposition" and "break-test before presenting" | `check_claim.py`, `id_namespace.py` and the record readers exist; nothing runs them before a presentation | Kind B 5 | `.claude/agents/*.md` with read-only tools | Checks figures against the record; cannot judge whether they are right | Low; adds a step before each presentation | His word for the config |
| 4 | Hook heartbeat (absence counter) | R-F121-6, ratified (presentation list 667) | No | 2 rows in 13 days; liveness unknown | The hook writes a daily count | None noted | Tiny | Covered by R-F121-6 |
| 5 | Detached-baseline procedure (skill or helper) | FIX_DRILL step 18; CLAUDE.md "collected alongside passed" | A memory note only | Kind C 3 | A skill pointing at a helper | None noted | Low | His word for the config |
| 6 | `/close-out` pointer skill | FIX_DRILL steps 19-20, LEFTOVERS, HAND-OFF | The tools and the submit lint exist | Kind D 3 (now caught at submit), kind H 1 | A skill that only points | Must not restate FIX_DRILL | Low | His word |
| 7 | Assistant-only Stop hook: re-arm the close waiter | FIX_DRILL close route, step 3 | The session-start line and the hourly page | Unmeasured since 2026-11-10 | A Stop hook conditioned on `waiter_alive` | Fires every turn while the waiter is unarmed | Low | His word |
| 8 | Statusline (name, tree, hand, claims, close) | §28.F(i), the binding | The board, through commands | 0 wrong-tree incidents found | A `statusLine` command | None noted | Low | His word |
| 9 | Codex blind reader | Drill step 16; 28.F (any vendor) | One Codex builder has run | Kind I 1; outside every hook | AGENTS.md plus a report file | Outside R-LAW's reach | An external send | Yes: HALT class 6, and step 16's "different session" |
| — | Stop hook for the hand-off and LEFTOVERS | None | `close_queue submit` and the close | 0 missed hand-offs found; kind D caught at submit | Stop fires every turn | None noted | Would nag mid-build | DROP |
| — | Workflow for 28.D | None | `assignments.py hand` records the line | None | None | None | Duplicates a built module | DROP |
| — | Claude.ai status artifact or cloud cron | None | The board, Telegram and the run room; alerts-loop snapshots | None | None | None | An external send | DROP |
| — | More permission deny rules | None | None | Sessions run bypassed, so deny rules do not bind them | None | None | None | DROP, except what the managed file already carries |

## 8. The top three, and why

1. **The integrity hook (#1), built first in the project file.** Kind A is the only error kind that recurred in November (3 times in five days), that a memory note did not stop, and that has already lost uncommitted work. Nothing inside a session catches it today.
2. **Install the managed file (#2) with #1 folded in.** It is ruled and prepared, and six days overdue. Building #1 first means one elevated act instead of two.
3. **The presentation checker for the assistant (#3).** Kind B is the most frequent error (5 wrong or stale figures, two of them told to Hussain), and this catches it at the point where a wrong figure costs a ruling.

Also owed, though not features: the hook heartbeat (#4), before anyone trusts the 0 refusals, and the 28.H draft (R-LAW-5).

## 9. Break-test, 2026-11-10 afternoon (amos-assistant, after Hussain asked for a final, break-tested list)

Merges the 11:23 external list and the vault list above. Each claim below was run, not argued.

| Test | Method | Result |
|---|---|---|
| T1. Does the shell law see anything? | `shell_law.judge` replayed over every Bash/PowerShell call since 2026-10-28 (13,347, from the project transcripts) | 4 matches: 3 before the hook landed, 1 its own planted probe (recorded). No forbidden form was attempted after landing, so the empty record is quiet, not dead. The heartbeat (#4) drops to LOW. |
| T2. Would a write-before-read rule catch kind A? | A strict detector (`open(X, "w").write(...open(X).read()...)` in one statement or one `with` block) over 58,805 shell calls plus 2,546 Write and 4,641 Edit `.py` bodies across 48 project folders | 3 of 3 incidents caught: 2026-11-06 16:01 (shell heredoc), 2026-11-10 09:50 (shell), 2026-11-10 11:15 (a Write-tool script run 5 s later, so the matcher MUST include Write and Edit). 5 false hits in ~66,000 calls, all text QUOTING the trap (fix scripts, a memory note, an addendum, this note). The broad form `open(p,"w").write(f())` occurs 902 times and cannot be refused by pattern. |
| T3. Cost of a hook per tool call | Timed in bash with a valid event, rows before = after = 5 | Existing PreToolUse hook 478 to 857 ms per shell call today; bare Python 90 to 1,608 ms under today's load. A second (PostToolUse) process per call roughly doubles it. Replaced by a file watcher (no per-call cost; also sees Obsidian and Codex writes). |
| T4. Blind review before submit | A fresh agent given only `git show 97178eb2` and two lines of repo context | Found the real regression as its HIGH finding (script path in `kappa_estimate` pulled the gate into the loops' closure) and proposed the fix CL-506 actually shipped. Caveat: the context said gate scripts do not run in loops. One replay, not a rate. ~146k tokens, 2 min. |
| T5. Presentation checker | A fresh read-only agent given a 4-claim draft (1 planted wrong, 1 planted stale, 2 "true" controls) | Caught both plants, and found both controls WRONG too: CLAUDE.md is 1,591 lines (my PowerShell count skipped blank lines) and the refusal record holds 5 rows. ~127k tokens, 35 s. |
| T6. Mechanisms, against the docs (fetched today) | claude-code-guide agent | Deny rules "block in every mode, including `bypassPermissions`" (permission-modes) — this CONTRADICTS the 2026-10-29 note under addendum 942 ("a bypass session skips the deny rules"); a live probe was refused by the auto-mode classifier, so the docs are the only grade. Subagents run inside the caller's session ("Only its summary returns to the parent"), so a subagent cannot be step 16's "different session". `/fewer-permission-prompts` writes allow rules, and "Allow rules have no effect in `bypassPermissions`": inert here. CLAUDE.md loads whole at launch, target "under 200 lines"; `@imports` load with it. A `ConfigChange` hook can block config edits; `managed-settings.d` drop-ins exist. |

**My own act on the record:** T3's first run (PowerShell 5.1 piping into the live hook) wrote three `shell_hook_error` rows to `data/governance/shell_refusals.jsonl` at 12:50:09 to 12:50:10. They are my probe, not a live fault, and the record is append-only, so they stay.

**Corrections to my 11:23 list:** item 4 ("turn the shell law from report-only to blocking") was already true since 2026-11-04; item 8 is inert under bypass; item 1 (a method skill) breaks FIX_DRILL's "one copy" rule unless it only points.

## 10. The dropped items, re-run as a three-way ratchet (2026-11-10, on Hussain's ask)

Method, read from the record: R-24 (vault health-checker-closure-build-order §19, addendum 549) and CPB-39f — every verdict is a two-way ratchet (it may move up or down, never silently), and it moves only on three bearings: **S** a graded source, **M** our own measurement, **X** a simulation or replay. A bearing that disagrees is printed as the finding. Lenses (Hussain's): workflow transformation, context preservation, systems followed, clusters solved systematically. Evidence: leg S (claude-code-guide, docs and Anthropic engineering posts, graded A/B), leg M-a (session transcripts since 2026-10-15, scratch leg2a), leg M-b (board, close queue, fix-loop records, scratch leg2b), leg X (run by me, this note's section 9 plus below).

**Measurements that changed the frame (M):** 108 work sessions, ALL in auto mode (none bypass; 5,429 dontAsk headless runs); 151 auto-compactions in 66 sessions, 49 with no context re-read before the session ended; 83 restarts over 11 names (prod-8a 14 ids); 206 hands, 56 of 97 clusters re-handed, 96 hands with no hand-off report, 90 of 160 close events were releases not closes; dead sessions held claims 1.5 to 3.2 days; close results relayed a median 9.4 h after finishing; the drill's fix_loop builder log (`agent_events.jsonl`) has never been written and its blind-read verbs never run (17 reads, all 2026-10-06); 41 commits hand-built with commit-tree/update-ref outside the route; 1 Skill call and 0 Workflow calls in 26 days; 774k characters of assistant briefs.

**Simulations (X):** the SessionStart hook re-injects the same 9,486 bytes at compaction as at startup — identity, rules, close route, and nothing of where the build was; a separate read-only headless session (`claude -p --permission-mode default --allowedTools Read,Grep,Glob`) ran from a scratch folder, found a planted bug, 4.8 s, USD 0.005 on haiku; the board and queue readers take 0.5 to 0.9 s, so a status line must read a cache.

| Dropped item | S | M | X | Ratchet |
|---|---|---|---|---|
| Method skill | A: invoked skills re-attach after compaction (5,000 tokens each); preloadable into subagents | method lives only in addendum 411 and memory; 1 skill call; 151 compactions | method text located; no loadable file | **UP** — a pointer skill that loads 411 verbatim and FIX_DRILL's order, never a copy |
| Close-out pointer skill | A: as above | 96 of 206 hands no hand-off; reopen causes T 21, A 6, L 4 | — | **UP**, folded into the method skill |
| Blind reader | A: a subagent is not a separate session; `claude -p` with dontAsk is | 0 pack/read since 10-06; ~2–3 reads in the ledger | headless read-only run worked | **UP, transformed**: the close runner starts the blind read as a headless read-only session |
| Status line | A: session_name, worktree, context_window, cost fields | 151 auto-compactions against the method's "never auto-compact" | readers too slow, cache needed | **UP** |
| `/fewer-permission-prompts` | A: allow rules inert only in bypass | sessions are in auto: 33 rejects, 29 classifier denials, a 3.9 h human wait | — | **UP to a probe** (third bearing missing): run it, review every proposed rule with Hussain |
| Shell-law heartbeat | A: silent hooks leave no attachment | transcripts: 2 PreToolUse events | replay: 0 forbidden forms attempted | **DISAGREEMENT** (quiet or dead?) — the heartbeat is the third bearing; **UP, tiny** |
| Stop hook for hand-off | A: fires every turn | 96 hands without hand-off is real | — | **STAYS DROPPED** as a mechanism; the gap moves to the progress record below |
| Workflow for the method | A/B: resumable only in the same session; ~15x tokens; coding "fewer truly parallelizable tasks" | 0 uses; the loss is continuity across restarts, which a workflow does not carry | — | **STAYS DROPPED** for the drill; fine for research fan-outs on his opt-in |
| Role agent definitions | A: memory, skills, worktree frontmatter | 89 Agent calls, 65 hand-briefed general-purpose | — | **UP for the assistant's recurring helpers** (checker, measurement leg, source leg); builder role no |
| Status artifact / cloud routines | — | — | — | **STAYS DROPPED** (external send) |
| Codex reader | — | — | — | unchanged: Hussain's ruling |
| Shell law to blocking | — | 41 hand-built commits around the route | — | done; **UP as an extension**: refuse commit-tree/update-ref on the live repo and the vault, pointing at safe_commit |

**New from the legs:**
- **N1 PreCompact plus a compact-aware SessionStart:** A: PreCompact's stdout becomes the summary's instructions (under 10,000 characters); M: 151 compactions, 49 lost; X: today's re-injection carries no progress. **UP, highest.**
- **N2 One per-hand progress record:** B: Anthropic's long-running harness ("claude-progress.txt", read at start); M: 56% of clusters re-handed and the fix-loop builder log never written. **UP**: revive the existing `agent_events` design rather than adding a second record.
- **N3 Dead-session detection:** A: SessionEnd exists with a 1.5 s budget; M: claims held 1.5–3.2 days. **UP, conditional** on a write that fits the budget (Python start alone measured up to 1.6 s under load).
- **N4 Close relay latency:** M: median 9.4 h. **UP**: the assistant's waiter re-arm (item 7 of section 7).

**Correction:** sections 1, 3 and 7 assumed sessions run with permissions skipped; leg M-a found none in 26 days. Deny rules bind in auto mode regardless, so the managed file's deny rules already apply to every work session once installed.

## 11. Role definitions and model tiers (2026-11-10, on Hussain's ask: vendor-neutral roles, cheaper models for small checks)

**Model-tier replays (X), same plants, same brief, only the model changed:**

| Task | Opus (inherited) | Sonnet | Haiku |
|---|---|---|---|
| Figure check against the record (4 claims, 2 planted) | all caught | not run | **all caught**, 42 s, and it read the F119 ratification that landed after the first run |
| Blind review of 97178eb2 (the closure regression CL-506 fixed) | **HIGH, exact mechanism**, the shipped fix | MEDIUM, the right file, the wrong mechanism (missed the loop closure) | **missed** (three cosmetic findings) |

Reading: a check against the record is a lookup task and holds at the smallest tier; an adversarial review is a judgement task and degrades sharply by tier. One replay per cell — a direction, not a rate.

**The largest token sink found was not an agent:** 5,429 headless dontAsk runs since 2026-10-15, all four ask-plant prompts (~1,355 each), on Sonnet, ~1.16 billion input tokens (mostly cache) and 9 million output — tests and gates starting real `claude -p` runs. The live alerts loop sweeps correctly (11 rows a week, `data/alerts/ask_plants.jsonl`). Already measured and fixed as CL-593 / F145 (`research/R-CL593-no-live-claude-in-tests.md`, closed 2026-11-10). In role terms: a role that should have NO model spawned one.

**Roles in use today (from the board, ledger and transcripts):** builder; assistant (router, presenter); live review; blind reader / adversarial break-tester; figure checker; nightly health checker (code, no model); ask-bot (phone, read-only, Opus by ruling); research and measurement legs; one Codex builder. Each is defined today only by a hand-written brief (65 of 89 helper calls were general-purpose with a brief). Authority is already vendor-neutral where it matters: the commit route, the claim route, the close queue and the fault door are Python that any agent must pass; the Claude hooks are extras. ARCH-06 §28.F: "These rules apply to every agent regardless of its vendor or model".

**Proposal (for a ruling, not built):** one role registry in the repo as the single source — per role: purpose, authority (what it may write and through which route), tools, HALT classes, the records it must leave, a model TIER (none / check / review / build) rather than a model name, and a QUALIFYING REPLAY (its planted test). Vendor adapters are GENERATED from it, never hand-edited: `.claude/agents/*.md` for Claude, `AGENTS.md` sections for Codex, a system-prompt and runner config for a local or hybrid model. A model is assigned to a role only after it passes that role's replay, so a cheaper or local model earns a tier by measurement. Default tiers from the table above: check roles on Haiku; review, adversarial and build roles on the strongest model; test and gate roles on none.

*Dated correction, 2026-11-10, later the same day (amos-assistant):* section 11's table says the blind review of 97178eb2 was caught by Opus "HIGH, exact mechanism", and section 9 T4 says the same. **That result did not reproduce.** prod-3d's F149 replay (`research/R-CL616-agent-role-registry.md` lines 188 and 199 to 203, artefacts under `artifacts/cl616_role_replays`) gave the same task from a neutral two-line context, and no model rated the regression HIGH — Opus included (two MEDIUM, three LOW). My brief had said "scripts named scripts/mc_*.py ... are NOT meant to run inside loops", which T4 named as a caveat; the catch rested on that hint. Read the review tier as UNQUALIFIED until a model passes RP-REVIEW-1 from a neutral context. The figure-checker row (Haiku caught all) stands, and prod-3d reproduced it (4 of 4). Section 7's item 3 and the role tiers in section 11 are corrected by this note, not rewritten.

## 12. Qualifying a judgement role: more cases, not repeats (2026-11-10, Hussain asked whether a better fix exists than prod-3d's k-repeats proposal)

- **Source (graded):** Miller 2024, "Adding Error Bars to Evals", arXiv 2411.00640 (A, Anthropic-authored): resampling per question reduces variance only up to a point ("increasing K further will have little effect on the standard error"), compare models paired, and size evals by power. Brown, Cai & DasGupta 2001, Statistical Science (A): use the Wilson interval for small n. Yao et al. 2024, tau-bench (A): pass^k. **Contrary:** Kohli 2026, arXiv 2605.29800 (A-, preprint): judges share mistakes, "the 9 judges effectively provide only about 2 independent votes' worth of information". API docs (A): current models take no temperature, and temperature 0 "never guaranteed identical outputs"; `claude -p` has no seed or temperature flag.
- **Measurement:** 133 register rows are FIXED/BUILT/DONE, carry a commit in their Status cell and name a module path (617 rows read 2026-11-10) — each a blind-read case with a known answer, run at the commit before the fix. Today's qualification uses 2 cases.
- **Simulation** (`qual_mc.py`, seeded, pre-registered in its docstring; per-case accuracy ~ Beta, three difficulty spreads k = 1, 4, 20): today's rule (2 cases x 1) qualifies a good reader (m = 0.85) 72% and a weak one (m = 0.50) 25%; prod-3d's (2 cases x 3, all pass) 40-56% and 2-11%; **30 history cases x 1, Wilson lower bound >= 0.6: 85% and 0.1%**, stable across all three spreads. Majority-of-3 at use adds about 5 points of accuracy and does not touch shared blind spots.
- **Ruled:** CL-616 amended under addendum 1122 — 30-case qualification, bar set by Hussain, blind reader advisory until a model passes.

*Dated note, 2026-11-10, evening (amos-assistant):* **item 10 (the shell law refusing hand-built commits) is DROPPED by Hussain's ruling, his word verbatim "c".** The replay before presenting: 181 recorded commands used `commit-tree` or `update-ref`, 189 of 226 uses in October, almost all vault register commits made by hand before `safe_commit --repo` covered the vault (2026-10-17). Since 2026-10-20 none was an unapproved commit on the live repo or the vault: the rest were tests and scratch repositories, F106's dangling proof commits, one incident repair Hussain approved (2026-10-22), and text naming the commands. The nightly `HC.governance.commit_route` already names any commit without the route's trailer (479 of 479 carried it since 2026-11-01). Option (b), record-only for `update-ref` of a branch, was the stated alternative.
