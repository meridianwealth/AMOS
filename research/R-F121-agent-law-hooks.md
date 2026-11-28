# R-F121 — the agent law built: the session-start hook, the shell law, the sanction ladder

*Session adaptive-apex-oneclick-prod-2f, 2026-10-28. Cluster F121-AGENT-LAW-HOOKS, rows CL-446 (R-LAW-1,
ledger addendum 940), CL-447 (R-LAW-2, 941) and CL-448 (R-LAW-4, 943), handed by Hussain to this session as
one cluster and relayed by amos-assistant; the wiring of both hooks into `.claude/settings.json` was
confirmed by Hussain at this session's terminal ("yes"). The design is the parent note's —
`research/R-AGENT-LAW-CONFINEMENT-AND-SANCTIONS.md` §6 and §8. This note records what BUILDING it found.*

## Route (R4)

The claim: *"six standing rules have no mechanical enforcer"* (addendum 941). Step 1 (our own data): the
transcript replay below finds 133 forbidden acts in 49,379 shell commands, none of them refused at the time.
Step 2: `repo_watch`'s docstring says it fingerprints the repository around a window; it cannot see a
stash, a kill or a removal that leaves no ref behind. Answered at step 1: the absence is real and the acts
happened.

## Gap

Missing: a reader of the command TEXT before it runs, a record of what it would refuse, a ladder that acts
on that record, and a start-of-session presentation of the clauses. Today: CLAUDE.md states the rules, the
session reads them if it reads the file, and nothing records a violation.

## Classification

Not a HALT class: no money, order, universe, compliance, threshold or scenario moves; no append-only record is
rewritten (two NEW stores are created, `data/governance/shell_refusals.jsonl` and the hold control
`data/governance/benchmark_hold.json`); no external send. Claude Code configuration changes
(`.claude/settings.json`), confirmed by Hussain at this terminal before it was written.

## Research, graded

| Grade | Source | What it says that this build uses |
|---|---|---|
| B | Claude Code hooks reference and hooks guide (Anthropic, who sells Claude Code), read 2026-10-28 | PreToolUse stdin carries `tool_name` and `tool_input.command` for Bash and PowerShell; exit 2 blocks with stderr to the model; any other non-zero code is non-blocking; SessionStart stdout is added to context, capped at 10,000 characters; `session_title` is present only when a name is set; the exec form (`command` + `args`) runs without a shell |
| A | Saltzer and Schroeder, "The Protection of Information in Computer Systems", Proc. IEEE 63(9), 1975 | ARGUES THE OTHER WAY: fail-safe defaults (decide on permission, not exclusion) and complete mediation. This hook is a denylist that fails open, so it is not a protection mechanism in their sense — which the ruling already says ("isn't a security boundary") |
| A | Greenberg and Blatt, "Executable Formal Semantics for the POSIX Shell", POPL 2020 | the meaning of a shell command depends on expansion at run time (variables, `cd`, quoting), so no text reader can be complete — the basis for reading a folder named through a variable as UNKNOWN, never as the live tree |
| A | Cox, Arnold and Villamayor Tomás, "A Review of Design Principles for Community-based Natural Resource Management", Ecology and Society 15(4), 2010 (a meta-analysis of Ostrom's principles) | graduated sanctions are among the principles best supported across 91 studies; the parent note adopts them for proportion and reversibility, not because a session responds to them |

The A sources DECIDE two things: the hook is the civil law and not the wall (Saltzer and Schroeder — the
sandbox and the nightly remain the backstop), and an unexpandable folder is unknown (Greenberg and Blatt).
The B source SHAPES the wiring.

## Measured on our stores

**The transcript replay.** Every Bash and PowerShell call in this project's Claude Code transcripts
(6,054 files, 49,379 commands — 49,179 Bash, 178 PowerShell — from 2026-09-19 to 2026-10-28) was run
through the matcher; only counts and the deduplicated matched SEGMENTS were kept, never a whole command
(a command may carry a credential).
- First form: 298 matches. Read one by one, they held four FALSE classes: a checkout in a throwaway worktree
  named through a variable (`git -C "$W" checkout`) read as the live tree; a redirect (`2>/dev/null`) read as
  a revision; a shell keyword (`do cd $w && ...`) hid the `cd`; and heredoc bodies (scripts written to a
  file) read as commands. Each was fixed and is pinned by a test.
- Final form: **133 matches, every one a real forbidden form** on reading: 114 plain worktree removals (4 since
  the §28.F(iv) ruling of 2026-10-28), 15 stashes, 3 checkouts of a stash ref, 1 `taskkill /IM python.exe`.
  1,980 commands carried a segment the tokenizer read whole (first form); 392 in the final form.
- **This corpus tuned the parser**, so it cannot also prove its false-refusal rate (a reused holdout). The
  ruled report-only week is that measurement, on commands nobody has seen.

**The session's name.** No environment variable carries it; the engineering sessions are not started with a
name, so `session_title` is absent for them. Claude Code's own session registry
(`~/.claude/sessions/<pid>.json`) holds `sessionId` and `name` (`nameSource` "derived") — read on this
machine, undocumented, so it is the SECOND source after `session_title` (R-F121-4).

**The size.** CLAUDE.md's standing-rules section is 10,495 characters, over the documented cap, so the hook
prints each rule's own first sentence verbatim (20 rules, 2 of them the dated extensions) and the §28
[AMENDED v1.7] block verbatim: 9,629 characters for this session today.

**The cost.** Each shell call pays the hook: 0.15 to 0.2 s measured end to end through `py -3.14`.

## Simulation

`scripts/mc_f121_agent_law.py`, seeds 20261028 and 121 (and fresh 777), 400 worlds each: every rule's
forbidden forms and the ordinary forms, spelled eight ways (bare, chained, `bash -c`, an env assignment, a
redirect, a `for ... do` loop, an `if ... then`) and placed five ways (the live tree, its worktree, another
repository, a folder named through a variable, a heredoc body); random refusal histories for the ladder
against an oracle written from addendum 943's words; the real hook on random days around ENFORCE_FROM with a
planted secret in each command. **GREEN, 8 of 8 invariants**, every one of six library plants RED on its
target.

## Break-test

- **The gate's own invariant, attacked.** Four mutations beyond the plants: `-C` ignored (RED, I1 and I3),
  inner shell scripts ignored (RED, I1), `cd` not followed (RED, I1), the shell keywords removed (GREEN — a
  blind spot: no spelling put a command after `do`). The `for`/`if` spellings were added and the mutation now
  reads RED. Dated in the gate's docstring.
- **The gate's own defect.** Its first run read RED on ten worlds, every one the GATE's: it placed `-C` on the
  decoy of a chained spelling. Fixed by placing before spelling; dated.
- **The library's defect.** The first run raised on a `Path` cwd; the hook fails open, so it would have lost
  rows silently. Fixed.

## Before adopting

- *Reused holdout:* the replay corpus tuned the parser (above); the report-only week is the test.
- *Hindsight labels:* "real forbidden form" was read by one session; the segments are kept so another can
  re-read them.
- *Small N per cell:* one `taskkill`, no `git clean -x` in the final form: no rate is claimed per rule.
- *Uncounted trials:* three parser versions on the corpus, all reported here.
- *Cost differences:* 0.2 s per shell call; the ledger is read only when a session has a refused act.
- *A settled ruling it re-opens:* none; it builds 940, 941 and 943 as read.
- *An existing module it duplicates:* none — `tools/capability_inventory.py` found no hook; `repo_watch` sees
  after the window, this sees before the act.

## Self-resolved readings (PROVISIONAL, sent to amos-assistant)

- **R-F121-1** — "a second refusal within 14 days" and "a third" count REFUSE rows of one declared session in
  the 14 days ending on the reading day, that day included; rung 2 is three or more.
- **R-F121-2** — an explanation is a line `REFUSAL EXPLAINED: <row id>` in a ledger addendum whose heading names
  the session; rung 1's claim refusal lifts when every refusal in the window is explained; the rung stays.
- **R-F121-3** — a reversal is a line `SANCTION REVERSED: <row id>` in an addendum the committed ledger records
  RULED or RATIFIED by Hussain.
- **R-F121-4** — the declared session is `session_title`, else Claude Code's session registry by `session_id`,
  else `AMOS_SESSION`; each row says which.
- **R-F121-5** — "taskkill by image" includes PowerShell's `Stop-Process -Name` and `Get-Process <name> |
  Stop-Process`, the same act; `pkill`/`killall` are excluded (in Git Bash they reach MSYS processes only).
- **R-F121-6** — the hook fails OPEN on its own error (exit 0), because a fail-closed parser defect would stop
  every session's shell; a lost row is the cost.

## Limits

- The hook reads the command text, not the program: a script that runs git itself, or a heredoc fed to a
  shell, evades it (addendum 941's own limit).
- The benchmark rule is DORMANT: it matches only while `data/governance/benchmark_hold.json` says held, and
  nothing writes it — who declares a hold is Hussain's.
- Rung 1's "open claims released" is not automated (943's code reading names the claim refusal only); until
  built, the assistant applies it by hand. Rung 3 is a ruling and is not computed.
- The hooks sit in the project settings file a session can edit until R-LAW-3's managed file exists;
  `repo_watch` now fingerprints both files (HOOKS_CHANGED, SUSPECT).
- The SessionStart matchers are the ruled three; `clear` and `fork` are not presented.
- R-LAW-1's measurement is read by `tools/agent_law.py week` from the transcripts, where Claude Code records
  each SessionStart run as a `hook_success` attachment; "cites a clause" is the pre-registered token list in
  that tool. The shell hook's own cost cannot be read there: a PreToolUse run that prints nothing leaves no
  attachment (measured with the live probe below). `tools/agent_law.py refusals` lists the record for the
  report-only week's adjudication.

**The live probe, 2026-10-28.** After `.claude/settings.json` was written, one never-executed forbidden form
(`true || Stop-Process -Name zz_f121_probe`) was run from this session: the hook fired without a restart, wrote
ONE report-only row (`a0b0daae52b4-0`, rule `kill_by_image`), resolved the session's name from the registry,
and let the call through. That row is the probe's, not a violation; the ladder never counts a REPORT row.

**Agreement:** the three legs agree that a text reader can enforce the standing rules only as civil law —
the documentation says a hook sees text and can block, the replay finds the rules broken 133 times in six
weeks with nothing refusing, and the gate holds every forbidden spelling refused and every ordinary one
passed. They DISAGREE on completeness: the formal semantics says no text reader is complete, the replay
needed four corrections to reach zero false classes on its own corpus, and so the false-refusal rate is
unmeasured until the report-only week runs on fresh commands.

*Dated note, 2026-10-29 (prod-2f):* R-F121-1 and R-F121-2 are RATIFIED by Hussain, each "yes": R-F121-1 in ledger
addendum 982 (the 14-day window includes the reading day; rung 2 is three or more) and R-F121-2 in addendum 983 (one
`REFUSAL EXPLAINED: <row id>` line per refusal, in an addendum whose heading names the session; rung 1's claim block
lifts when every refusal in the window is explained, and the rung stays on the record). Both stand as built, with no
code change. R-F121-3..6 remain IN FORCE, AWAITING PRESENTATION. The same day the hooks' output encoding was
fixed in the build's own diff (CL-451, commit 0df82c6a): both hooks now write UTF-8 bytes.

*Dated note, 2026-10-29 (prod-2f), same day:* R-F121-3 is RATIFIED by Hussain, "yes", in ledger addendum 985 (commit
282eae98): a sanction is reversed only by a SANCTION REVERSED line inside an addendum the committed ledger records
RULED or RATIFIED by him, and a session's own addendum reverses nothing. It stands as built, with no code change. The
gap recorded there stands with it: the reader does not check who wrote a line inside a ruled addendum, and the commit
route's session stamp and the nightly ledger monitor are the backstop, a gap shared with `adopt_authority`.
R-F121-4..6 remain IN FORCE, AWAITING PRESENTATION.

*Dated note, 2026-10-29 (prod-2f), later the same day:* R-F121-4, R-F121-5 and R-F121-6 are RATIFIED by Hussain, each
"yes", in ledger addenda 994, 995 and 996, all as built with no code change; all six of F121's provisionals now read
RATIFIED.
- 994 is the declared session's order (`session_title`, then the session registry by `session_id`, then
  `AMOS_SESSION`, with the source named on every row). The registry is undocumented, and that stays a stated limit,
  not a row.
- 995 is the kill-by-image reading.
- 996 is fail-open. Its absence counter, how many shell calls ran while the hook was erroring, is logged through the
  door as CL-458 into F121 with 996 as its ground. It records and never blocks.
R-LAW-3's install (the dated note under addendum 942, Hussain "yes") follows the report-only week, on 2026-11-04 or
after. The prepared managed file settles the note's three points:
- It adds the deny rules: 18 prefix rules for the forms destructive in any repository (`git stash --all`,
  `git clean -x`/`-X`, `git worktree remove`, kill by image), plus the managed file's own path. Checkout, switch,
  reset and restore are left to the hook, because a prefix rule cannot tell the live tree from any other.
- It scopes both hooks to this estate's trees. A stdlib-only wrapper runs the hook only when the project's `.git`
  is the live tree's, or points inside it. That was probed True on the live tree and on four worktrees of it, and
  False on three unrelated folders.
- It leaves the bypass-permissions lock to Hussain, as his question.

*Dated note, 2026-10-29 (prod-2f), CL-458, the absence counter of addendum 996:* each shell call the hook raises on
is now ONE row of kind `shell_hook_error` in the same record. A row holds when, the exception TYPE, the tool and the
session id, and never the command or the exception's message, either of which can carry the command. The ladder
reads `shell_refusal` rows only, so these rows count against no session.
- `tools/agent_law.py errors` lists them per day.
- The session-start hook prints a `SHELL HOOK FAILING` line naming the day's count, so a broken hook is seen by the
  next session the same day, not at the next nightly.
- The gate's I9 (fixed before its first run) holds at seeds 20261028, 121 and fresh 291029. Its two plants turn it
  RED: `counter_silent` (the code before) and `error_as_refusal`.
- A live probe on 2026-10-29 fed the real hook non-JSON input. It exited 0, wrote one `JSONDecodeError` row, and the
  session-start line named it. That row is the probe's, not a fault.
- Limit: a hook that cannot import the library at all, or whose interpreter does not start, counts nothing. The
  nightly and the sandbox stay the backstop for that, as addendum 980 states.
