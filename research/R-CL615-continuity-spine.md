# R-CL615 — the continuity spine: a build's progress outside a session's context

F148-CONTINUITY-SPINE / CL-615, handed to adaptive-apex-oneclick-prod-6c on
2026-11-10 by amos-assistant on Hussain's "yes" in the assistant session.
Repo base f80319bd. Work by FIX_DRILL.md and the method of ledger addendum 411.
Research first: nothing in this note is built yet, and nothing in
`.claude/settings.json` changes without Hussain's word at this terminal
(addendum 980 precedent).

## Route (R4)

**The claim:** a build's progress lives only in a session's context, so
compaction, a restart or a re-hand loses it.

- Step 1, our own data. `research/R-CLAUDE-CODE-FEATURES-2026-11-10.md` §10
  (amos-assistant, 2026-11-10) records 151 auto-compactions in 66 sessions, 49
  of them followed by no context re-read before the session ended; 56 of 97
  clusters re-handed; dead sessions' claims held 1.5 to 3.2 days. Its leg X
  records that the start hook re-injects "the same 9,486 bytes at compaction as
  at startup — identity, rules, close route, and nothing of where the build was".
- Step 2, the failing thing's own docstring. `tools/hooks/session_start.py`
  says what it prints: *"reads `tools/assignments.py`'s board for the invoking
  session, the standing rules of `CLAUDE.md` and the `[AMENDED v1.7]` block"*.
  Progress is not in its declared scope. It is not broken; it never carried
  progress.
- Step 3, the provenance and its scope. `adaptive_apex/health/fix_loop.py`
  declares the builder's record: `AGENT_LOG = "agent_events.jsonl"`, verbs
  `("taken", "diagnosed", "contracted", "proved", "recorded")`. Its writer
  `agent_event` refuses any row the checker did not open:
  *"{row} is not a live row in the queue ... only the checker opens rows"*.
  The checker opens `FX-` rows from HEALTH WORK ORDERS only.
- Step 5, the store. Measured on this tree, 2026-11-10: the fix-loop folder
  holds `checker_events.jsonl` (283 rows) and `reader_events.jsonl` (17 rows,
  all 2026-10-06). **`agent_events.jsonl` does not exist.** Nothing outside
  `scripts/fix_loop.py` calls `agent_event`.

The claim SURVIVES the routing (clause (b): the steps returned no explanation
of the gap, they confirmed it). Clause (c) applies to the log's absence:
"never written" is an absence of a record, and step 3 explains it.

## Differential

1. **Sessions don't use the drill's verbs (a discipline gap).** The verbs exist,
   so the fix would be a memory note or the start hook telling sessions to run
   them.
2. **The verbs CANNOT be used for a hand (a structural gap).** A hand is a
   board cluster (`F148-CONTINUITY-SPINE#1`, rows `CL-615`), while `agent_event`
   accepts only an `FX-` row that `checker_events.jsonl` opened.

The evidence separates them. Run `fix_loop.py take CL-615`, or take the
cluster key, and it is refused by the code path quoted above: the row is not
live in the queue. Every build since 2026-10-05 has been a CL row from the
fault door, handed on the board. So no session could ever have written the
log, however disciplined. **(2) is the gap; (1) is not separable from it
until (2) is closed.**

A third candidate, considered and set aside: (3) *the start hook should read
the transcript*. The transcript is the context that was lost; reading it back
whole at compaction re-creates the compaction problem. A short record the
builder writes as it goes is the documented pattern (Sources, B1).

## Gap (R3)

**Missing:** a durable, per-hand record of where a build is (its drill step, the
next act, the files and commits in flight), which the board's hand opens and
the building session writes, plus three readers:
- the compaction summary (PreCompact),
- the re-injection after compaction and at restart (SessionStart),
- a status line.

Also missing: a detector for a holder whose session is gone.

**What the system does today in its absence:** at compaction, Claude Code's
own summariser decides what survives, with no instruction from the estate. The
start hook then re-injects identity and rules only. A restarted or re-handed
session rebuilds its state from the ledger, its own memory notes and git, and
in 49 of 151 compactions it did not re-read at all. A dead session's claims
stay HELD until a person notices: `adaptive-apex-oneclick-prod-2f` holds three
F131 files from 2026-11-06, and it is absent from the session registry today
(measured below), while F131 is now handed to prod-a1.

**What the mechanism does that a check does not require:** it carries the NEXT
ACT, not only the step number, so a re-handed session starts where the last one
stopped. It also carries the evidence already gathered, so step-1 research is
not redone.

## Classification (delegation interval, HALT classes 1–8)

- No money, venue order, universe, compliance, §51/§46.3 or new decision-path
  number.
- The progress record is a NEW append-only store and rewrites no existing one.
- **Freeing a dead session's claims is a write to the claims ledger's
  state.** It is done by appending a `released` row, which is the claims
  ledger's own verb, so no row is ever rewritten. It is still an act on
  another session's holding, so it is designed REPORT-FIRST: the detector names
  the dead holder and the release is a separate act. A session-end release is
  made by the session itself, on its own claims.
- `.claude/settings.json` and the managed file are Claude Code configuration:
  they wait for Hussain's word at the terminal (addendum 980). That is a
  ruling-gated step, not a HALT.

## Pre-mortem — "this failed in a month: why?"

1. **Nobody writes the record.** The verbs exist and go unused, as `diagnose`
   and `read` have since 2026-10-06. Mitigation: the PreCompact hook and the
   status line print "no progress recorded for F148#1" when the record is empty,
   so absence is visible at the moment it costs. Writes stay cheap (one CLI
   line), and `close_queue submit` can later refuse a close with no progress
   rows (a separate decision; not built here).
2. **The re-injection pushes rules out of the 10,000-character cap.** The start
   output already measures 9,486 bytes. Mitigation: the progress block gets a
   reserved budget, and `fit()` drops whole §28 clauses first, as it already
   does, never the progress block.
3. **The status line goes dark when the managed file is installed**
   (Sources, A3). Mitigation: fold the status line into the managed file's draft.
4. **The dead-session detector releases a live session's claims.** A restart
   under the same board name gets a new pid. Mitigation: liveness is ANY
   registry entry for the name with a live pid whose process start time
   matches `procStart`. The detector only reports, and the release is a
   separate act.
5. **SessionEnd never fires on a kill or crash.** The docs list only
   `clear`, `resume`, `logout`, `prompt_input_exit` and `other`. Mitigation: the
   registry detector is the backstop, and SessionEnd is the fast path only.

## Sources (graded)

| # | Grade | Source | Says | Use |
|---|---|---|---|---|
| A1 | A (vendor primary, fetched 2026-11-10 via claude-code-guide) | code.claude.com/docs/en/hooks | PreCompact: *"Claude Code uses its stdout as instructions for the compaction summary. Keep that stdout under 10,000 characters per hook."* Matchers `manual`, `auto`; exit 2 blocks compaction | Mechanism 2 |
| A2 | A | same | SessionEnd: *"default timeout of 1.5 seconds. It applies when you exit, run `/clear`, or switch sessions with interactive `/resume`"*; the per-hook `timeout` raises it (to 60 s); reasons `clear`, `resume`, `logout`, `prompt_input_exit`, `other`. Kill or crash: NOT FOUND | Mechanism 4; the 1.5 s constraint in the brief is a DEFAULT, not a ceiling |
| A3 | A | code.claude.com/docs/en/statusline | stdin carries `session_name`, `workspace.git_worktree`, `context_window.used_percentage`, `exceeds_200k_tokens`; debounced at 300 ms. *"If your organization sets `allowManagedHooksOnly` ... your custom status line disappears without warning"* | Mechanism 3; it must be in the managed fold |
| A4 | A | hooks page | SessionStart sources include `compact`; plain stdout capped at 10,000 characters; over the cap, a 2,000-character preview | Mechanism 2's budget |
| B1 | B (Anthropic engineering, self-published; sells the product) | "Effective harnesses for long-running agents" (claude-progress.txt read at start), as cited in R-CLAUDE-CODE-FEATURES §10 N2 | A progress file the agent writes and reads at the start of every context | The pattern; graded B because it is the vendor describing its own harness |
| B2 | B, argues the other way | the same docs: compaction keeps a summary, and `/compact` takes custom instructions | The vendor's summariser already carries "where it was"; a second record duplicates it | Answered by M: 49 of 151 compactions were followed by no re-read, and the summariser's output is unseen by any other session, so it cannot serve a re-hand |
| UNVERIFIED | — | `shell_law.declared_session` relies on a documented `session_title` in hook input; today's docs read found the session name ONLY in the status line's JSON | Disagreement recorded, not resolved here: the hooks keep the registry fallback, which the estate measured on 2026-10-28 |

## Measured on this tree (2026-11-10)

- `data/health/fix_loop/agent_events.jsonl`: absent. checker 283 rows, reader 17.
- Session registry `~/.claude/sessions/*.json`: 8 entries, 7 named sessions
  with a live pid (tasklist). The board's claims ledger holds
  `adaptive-apex-oneclick-prod-2f` on three F131 files (claim rows dated
  2026-11-06); prod-2f has no registry entry. **A dead holder, four days.**
- Claim rows carry `session` (the name) but no pid or session id, so liveness
  must be read by NAME against the registry.
- Python start-up: `py -3.14 -c pass` measured 941 to 1,100 ms, and 902 to 1,318 ms
  with `-S`. Inside a 1.5 s default budget that leaves less than 0.6 s, which is
  not enough for an import of the claims module. **A per-hook timeout (A2) is
  required.**

## Design (proposed; built only after this note)

1. **The record (one, revived).** `agent_events.jsonl` accepts a HAND row keyed
   `H-<cluster>` with the board's instance as `inst`. Its opener is the board's
   `handed` event, read when the record is read: the board plays the checker's
   part, so "the agent never opens a row" still holds. One new agent verb,
   `progressed`, carrying `step` (a FIX_DRILL step number), `next` (the next
   act, one line), and optional `files`, `commits` and `evidence`. The existing
   verbs work on hand rows unchanged. CLI: `scripts/fix_loop.py progress
   H-F148-CONTINUITY-SPINE --step 8 --next "..."`.
2. **PreCompact** (`tools/hooks/pre_compact.py`): prints the session's open
   hands' latest progress, plus an instruction to keep it verbatim in the
   summary, under 10,000 characters. It never blocks. **SessionStart** on every
   source prints the same block in a reserved budget ahead of the §28 clauses.
3. **Status line** (`tools/hooks/statusline.py`): reads ONE cache file, which
   the progress writer and the start hook refresh. It prints the session name,
   tree, hand, drill step and the context percentage from stdin. It never
   imports the board.
4. **Dead sessions.** The session-end hook appends a `session_ended` row naming
   the session (a per-hook timeout of 10 s) and releases ONLY the ending
   session's own claims, and only on `logout` or `prompt_input_exit`, never on
   `clear` or `resume`. The registry detector names claims whose holder has no
   live registry entry, for the board and `fold_claim status`. It REPORTS and
   frees nothing.

## Rulings and words this build needs

- **Hussain at this terminal:** the `.claude/settings.json` change, adding the
  PreCompact and SessionEnd hooks and `statusLine`.
- **Prepared, not installed:** the fold of the same three into the managed
  file's draft, for amos-assistant to present.
- **Provisional (R-CL615-1):** a hand row opened by the board's `handed` event
  extends who may open a fix-loop row, from "the checker" to "the checker or the
  board". Researched and break-tested before it is presented.

## Simulation, break-test, agreement

To be filled when built: the plants (an empty record; a compaction that drops
progress; a same-name restart read as dead; a cap overflow) and the gate
`scripts/mc_cl615_continuity_spine.py`.
