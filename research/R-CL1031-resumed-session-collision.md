# R-CL1031 — the SessionStart hook names a resumed session's own process as a namesake (F119 / CL-1031)

Session A14, worktree wt-A14, 2026-12-02. Row logged by amos-assistant from the ~16:38Z restart.

## 1. Route (R4)

**The claim, with its file and quote.** `tools/hooks/session_start.py` `collision_lines`:
`own = [e for e in entries if e.session_id and e.session_id == event.get("session_id")]`. When no
entry's session id equals the event's, `own` is empty, `counted_namesakes(..., actor=None)` counts
every live namesake, the session's own entry included, and the hook prints "NAME COLLISION: 1 other
live session(s) also run as <name> (pid <own pid>)".

1. **Our own data.** This session's start text at the 16:45Z resume read "NAME COLLISION: 1 other
   live session(s) also run as A14 (pid 53160)". `~/.claude/sessions/53160.json`, read 16:4xZ, holds
   `"sessionId":"ce854873-..."`, `"name":"A14"`: the ORIGINAL session id. The resumed session runs
   under another id (its task directory is acebacb2-...). amos-assistant confirmed 53160 is the only
   A14 in the registry. The row records the same shape for A3, A7, A8, A10 and amos-assistant.
2. **The docstring.** `collision_lines`: "one line when ANOTHER live Claude Code session runs under
   this session's declared name". It assumes the event's session id finds the session's own entry;
   it says nothing about a resume.
3. **Provenance and scope.** CL-643 built the line; CL-883 made it read the route's counting rule.
   Neither scoped a session id that changes under a live process.
4. **Who consumes.** Every builder at start. A3 held its commits on the false line (the row). The
   commit route reads `session_identity.observed` (ancestry), so it was right; the hook was not.

**Answered at step 4**, and by clause (a): two owners of one question (the route and the hook) gave
two answers. The defect survives.

## 2. Check what exists (S3, S4)

`session_identity.observed(entries, chain)` and `ancestors(pid, table)` already find an act's own
registry entry by process ancestry; the route uses them. `tools/capability_inventory.py --check
session_identity` (run 2026-12-02) lists 4 modules: `session_identity.py`, `clear_rule.py` (the
one-cluster rule, a docstring match), the gate `scripts/mc_cl643_session_identity.py`, and one more;
`--check "registry entry"` lists 3, led by `session_identity.py`. Nothing else resolves a session's
own entry. The fix reuses `observed` and `ancestors`; nothing new is written.

## 3. Differential (step 4)

- **G1 (taken): the hook finds its own entry by session id only.** Separated by the plant: an entry
  that is this process's ancestor with the original id, and a resume event with a new id, prints a
  collision on HEAD; the same entry with a matching id (twin) prints nothing on HEAD.
- **G2: the registry entry is stale (Claude Code should rewrite its sessionId on resume).** Not ours
  to fix, and the route already copes; the hook must read what the registry holds.
- **G3: the collision is real (two processes).** Rejected on the store: one claude.exe per name,
  one registry file per name (the row's measurement; amos-assistant's registry read).

## 4. Gap (R3)

**Missing:** the hook's way to find ITS OWN registry entry when the event's session id is not the
entry's. **Today:** it counts itself and tells the builder to close a duplicate that does not exist.

**What the mechanism does that the check does not require:** it finds the own entry the way the
route does (one answer, R4 (a)); it applies only to a session that already ran (`source` resume,
clear or compact), so at a fresh start (`startup`, `fork`, or no `source`) the nearest ancestor
entry, which may be an OUTER session that launched this one, is never taken as self; a real second
window, not an ancestor, is still printed.

## 5. Measured on our stores

Measured 2026-12-02 on this machine: `~/.claude/sessions/53160.json` sessionId ce854873 while this
resumed session's id is acebacb2 (its task directory); `tasklist` shows one claude.exe 53160. The
row's measurement, read by amos-assistant at ~16:55Z: one registry entry and one claude.exe per
name for every resumed builder.

## 6. Classification (step 6)

None of the stop classes. A hook's printed text; no number in a decision path. No ruling.

## 7. Pre-mortem (step 7)

- **A real collision silenced.** Only when the namesake is this hook's ANCESTOR, which a separate
  window never is; and only after a resume, clear or compact. Pinned by a test with a live
  non-ancestor namesake.
- **A session launched from inside another of the same name, then resumed.** The nearest live
  ancestor entry is its own once registered, which a resumed process is. LIMIT (a).
- **The process table cannot be read.** Then nothing is found and the line reads as before.

## 8. Research (step 8)

| Grade | Source | Verbatim | Scope |
|---|---|---|---|
| B | Claude Code hooks documentation, code.claude.com/docs/en/hooks, SessionStart input (Anthropic's own docs for its product) | `source`: "How the session started: `"startup"` for new sessions, `"resume"` for resumed sessions, `"clear"` after `/clear`, `"compact"` after compaction, or `"fork"` for a new session forked from an existing one" | The field this build gates on. |
| B | same page, common input fields (**the gap in the source**) | "`session_id` \| Current session identifier" | The docs do not say the id changes on resume; our store says it does (§5). Decided on our measurement, not on the silence. |
| B | same page | "`SessionStart` hooks run again on resume with `source` set to `"resume"`, or `"fork"` if you added `--fork-session`, so they can refresh their context." | A fork is a NEW session: treated as a fresh start. |

No external source argues the other way on a vendor field. The argument the other way is internal:
CL-883's twin treats an ancestor entry with another id as a working namesake. That holds at a fresh
start, and it still holds there.

## 9. Reconciliation (step 9)

- **Code:** the route finds its actor by ancestry; the hook by session id.
- **Vault:** CL-883 ruled one counting rule for both owners.
- **Research:** the vendor's `source` field says whether the session ran before.

**Why they disagree:** an **unbuilt intent**. CL-883 unified the COUNT, not the way each owner
finds its actor.

## 10. Simulation leg (step 13)

No figure moves.

**Simulation leg (planted run):** tests/test_cl1031_resumed_session_collision.py

## 11. Contract (step 11)

**Goes quiet:** no resumed, cleared or compacted session is told its own pid is a namesake.
**Must not move:** a real namesake is printed; a fresh start reads as before (focused set). **By:**
the next restart.

## 12. Build (step 17)

`collision_lines`: when no entry matches the event's session id and the event's `source` is in
`ANCESTRY_SOURCES` ("resume", "clear", "compact"), the own entry is
`session_identity.observed(entries, ancestors(os.getpid(), process_table()))`.

Tests `tests/test_cl1031_resumed_session_collision.py` (10): plant
`test_red_plant_a_resumed_session_is_not_its_own_namesake`, twin
`test_green_twin_a_fresh_start_matched_by_session_id_prints_nothing`, a real second window still
named, the hook and the route one answer, each source, and a fresh start not taking an ancestor
entry as itself. On HEAD's hook (scratch plugin): 6 failed, 4 passed, CL-883's 24 green.

## 13. Proof (step 18)

Focused set (`tools/suite_time.py focused --paths tools/hooks/session_start.py`, 10 files, test-select-4 direct). BEFORE, HEAD's hook loaded through a scratch pytest plugin: 294 collected, 288 passed, 6 failed, all six the CL-1031 plants. AFTER: 294 collected, 294 passed. Plant and twin: HEAD 6 failed 4 passed (CL-883's 24 green); build 10 passed.

## 14. Break-test (step 14)

Reused holdout, hindsight labels, small N, uncounted trials, cost differences: not applicable. A
settled ruling it re-opens: none; CL-883's counting rule is unchanged and its twins stay green. An
existing module it duplicates: none; it calls the route's own `observed` and `ancestors`.

**LIMITS.** (a) A session launched from inside another session's shell under the same name, if
resumed before its own registry file exists, would take the outer entry as itself. (b) "fork" is
read as a fresh start.

**Agreement:** code, vault and the vendor's field agree: the route and the hook now find the actor
the same way after a resume. They DISAGREE only on the vendor docs' silence about the session id,
which our own store answers.
