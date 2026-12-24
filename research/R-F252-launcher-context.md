# R-F252 — the launcher's context: whose declaration, which id, whose hand (session A15, 2026-12-23)

Cluster F252-HANDSOFF-LAUNCHER. Rows: CL-1572 (RECAST), CL-1573, and gap 3 (logged in this landing from A12's
draft e8f5228c, provisional id CL-1603 on the door's dry run), plus the failed-launch hand amos-assistant added
(~14:45Z). One landing, by the agreement recorded in my resume note and amos-assistant's message of ~17:10Z.
Plants: `tests/test_f252_launcher_context.py` (12; 7 RED on HEAD c5213cd7,
`research/data/R-F252-busy/plants_on_head_c5213cd7.txt`).

## Route

R4, read in order.

1. **Our own cached data.** `data/governance/launches.jsonl` (live): row 30, A11, 14:25:02Z, verb `failed`,
   words *"No session matching '8e8a2a17-e5ee-412c-b53d-b3cdd720fa73'. Run 'claude agents' to list running
   sessions."*; row 31, A14, the same words for `50235ec2-…`. `research/data/R-F252-busy/claude_agents_20261223.json`:
   each background agent carries a short `id` (A11 `86b94658`) and a `sessionId` uuid (A11 `8e8a2a17-…`). The id
   passed to stop was the uuid. **Step 1 answered CL-1573.**
2. **The failing thing's own docstring.** `adaptive_apex/governance/launcher.py` `decide`:
   `aid = str(agent.get("sessionId") or agent.get("id") or "")` — sessionId first. Its docstring says the launch
   happens on *"its newest row on the states record is a `declared` WAITING-CLEAR"*: no word on WHICH context made
   that row. **Step 2 answered CL-1572's recast**: the docstring never asked that the row be the live context's.
3. **Provenance and its scope.** `shell_law.declared_session` docstring: *"The reading is
   `session_identity.declared`, the one owner."* `session_identity.vouch` docstring: *"an entry whose name the
   registry records as set by a PEER is declared when it is a background session and its `cwd` is the worktree the
   board binds"*; `grep "vouch(" adaptive_apex/governance/*.py` finds it applied only inside `reading`
   (session_identity.py, the routes). The hook path's scope never included the vouch. **Answered gap 3.**
4. **Who consumes the value.** `tools/hooks/turn_state.py` line 49 (`SL.declared_session(...)` then
   `SS.on_stop(event, session=session, …)`): with `session` None nothing is recorded. The launcher reads that record.
5. **The store.** `research/data/R-F252-busy/states_measure.txt`: since 09:40Z the states record holds rows only
   for A4 (interactive, user-named) and amos-assistant, though A1-A15 worked all day.

## Differential

- **CL-1573**: (a) `claude stop` takes the short job id; (b) the uuid was right and the session had already ended.
  Separating evidence: at 14:25Z `claude agents` listed A11 with id `86b94658` running; the error names the uuid as
  "no session matching". (a) holds.
- **CL-1572**: (a) BUSY was wrong (the agent was idle and misread); (b) BUSY was right and the launcher was
  considering a declaration from an earlier context of the same job. Evidence: the 12:55Z "busy" sessions were
  committing work in that hour (git log), and no WAITING-CLEAR row at 12:55Z carried the live agent's sessionId.
  (b) holds: the vault row is recast (strike and date), not withdrawn.
- **Gap 3**: (a) the hook path never vouches; (b) the registry no longer writes `peer`. Evidence: the live registry
  entries for A1, A11-A15 read `nameSource` "peer", `kind` bg, cwd their own wt-Ax (A12's measurement, the draft's
  evidence cell). (a) holds.
- **Failed launch's hand**: (a) the edge hands before it stops, and keeps the hand on failure; (b) the hand came from
  the owner's close submit (CL-667). Evidence: launches row 30 carries `"hand": "pick"` for F330, so the launcher
  made that hand.

## Gap

Missing: (1) a check that the declaration the launcher acts on belongs to the context it will stop; (2) the right
id for `claude stop`; (3) the CL-1553 vouch on the hook path; (4) a give-back of a hand made by a launch that
failed. Today, in their absence: every launch fails (no session matching the uuid), and leaves its hand behind (F330
with A11, F247 with A14); with (2) fixed alone, a 13-hour-old declaration from an earlier context would have stopped
a working A13 at 14:05Z; and no background builder records any turn state, so none can ever be read as WAITING-CLEAR.

## Classification

Not in the delegation interval: no money, venue order, universe or compliance; no §51/§46.3 amendment; no
append-only rewrite (the CL-1572 vault text is struck and dated, not rewritten); no external send. **No new
number** in a decision path: the context check is an equality of two recorded ids. The give-back reuses
`assignments.release` (CL-756), the documented "end the OPEN hand WITHOUT closing it". The vouch on the hook path is
CL-1553's existing PROVISIONAL reading (R-CL643-1 extension, READY), applied where it was missing; it opens no new
reading.

## Pre-mortem

"This failed in a month. Why?" (a) `/clear` might NOT change the sessionId the hook sends: then a cleared session's
new declaration still matches, which is harmless (a fresh context's declaration is the one wanted). (b) The hook's
`session_id` and `claude agents`' `sessionId` might differ in form: measured, the states rows and the agents list
both carry the same uuid form (amos-assistant: `b93eceaa-…` in both). (c) The board read on every Stop hook of a
peer-named builder is slow: it runs only when the hook's own entry is peer-named; under a minute measured by the
claim route that already does it. (d) `release` of a pick could be refused (the hand already moved on): the row
records `hand_released: false` and the refusal, never swallowed. (e) The fallback to `sessionId` when an agent
has no `id`: such an agent is interactive (measured: A4, live-review), which is never stopped.

## Research

| Grade | # | Source | What it says | Used for |
|---|---|---|---|---|
| D | 1 | `claude agents --json` on this machine, 2026-12-23 (`research/data/R-F252-busy/claude_agents_20261223.json`) | background agents carry `id` (8 hex) and `sessionId` (uuid); interactive ones carry no `id` | CL-1573 |
| D | 2 | `data/governance/launches.jsonl` rows 30-31 | `claude stop <uuid>` answers "No session matching" | CL-1573 |
| D | 3 | `data/governance/session_states.jsonl` (`states_measure.txt`) | 0 of 7,047 declared rows lack `session_id`; builders absent since 09:40Z | CL-1572, gap 3 |
| B | 4 | `claude stop --help` / `claude attach --help`, read 2026-12-23 ~17:30Z: *"Usage: claude stop <id> — Stop a background session. Its conversation is kept; resume it later with `claude attach <id>`."*; *"Usage: claude attach <id\|name>"* (the vendor documents its own product, which it sells: say what — Claude Code) | the argument is `<id>`, which is ambiguous between the agents list's `id` and its `sessionId` | CL-1573; the measurement (2) decides |

The source that argues the other way is (4): `<id>` reads as either field, and the agents list calls the uuid
`sessionId`, so the code's sessionId-first reading was a fair reading of it. The measurement (2) overrules it. No literature is relevant beyond the tool's own behaviour; none was leaned on.

## Reconciliation

Code (what runs) handed before stopping and stopped by uuid; the vault (CL-1572 as first written) said BUSY was
wrong; the record (launches, states) shows BUSY was right and the uuid wrong. Why they disagree: the CL-1572 row was
written from the 12:55Z skips alone, before the session states were read against the live sessionIds (a stale
reading, not an overturned assumption). The ruling (R-CL935-1, "a session that has DECLARED it waits to be
cleared") is satisfied more exactly by the context check: a declaration by an earlier context is not the session's
declaration that it waits now.

## Measured on this tree

Derived from data: `research/data/R-F252-busy/states_measure.txt` (the states store, read 2026-12-23 ~17:20Z),
`claude_agents_20261223.json` (the agents list), live `data/governance/launches.jsonl` (rows 29-33). Plants on HEAD
c5213cd7: 7 failed, 5 passed (`plants_on_head_c5213cd7.txt`); on the build 12/12.

## Simulation

**Simulation leg (planted run):** tests/test_f252_launcher_context.py

No gate owed: no figure, threshold or policy moves. The context check is an identity comparison and adds no number;
the caps (`NIGHT_CAP`, `DAY_CAP`, `IDLE_S`) are untouched. Scenario coverage: `tests/test_cl935_launcher.py`'s nine
plants (P1-P9) all still pass, with their fixture rows given the `session_id` every live row carries.

## Break-test

Reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences: not applicable (no fitted
or scored quantity). A settled ruling it re-opens: none (R-CL935-1's conditions are all still checked; CL-1553's
vouch is applied, not changed). An existing module it duplicates: none: the give-back calls `assignments.release`,
the vouch calls `session_identity.vouch` and `board_bindings`, both the one owners.

## What the mechanism does that the check does not require (R3)

The plants require stop-by-job-id, a context check, a vouched hook name and a released pick. The build also records
the uuid beside the job id on every launch row (`old_session_id`, so `claude attach` and the states record can be
joined), names a refused release on the row instead of swallowing it, and reads the board on the hook path only
for a peer-named entry, so no other session's every hook pays for the fix.

**Agreement:** the three legs agree on CL-1573 and gap 3. They DISAGREE on CL-1572: the vault row said BUSY misread
working sessions; the store and the agents list say BUSY was right and the declaration was from an earlier context.
The build follows the store; the vault row is struck and dated.

## Dated addition, 2026-12-23 ~18:05Z: the new id on the launch record

amos-assistant read the first live launches (17:55Z: A10 onto F338, A12 onto F115, A8 onto F03, all live and busy
within a minute; A3 correctly skipped as busy) and found one defect. FILE and QUOTE: `tools/launcher.py` `act`,
`new_id=words.strip().splitlines()[-1]`; the live row for A8 recorded `new_id` *"  claude stop 58455ce6      stop
this session"* (the CLI's usage block, its last line), while its `words` carry the start's own line *"backgrounded ·
58455ce6 · A8"*. Measured on the live `data/governance/launches.jsonl`. Built: `launcher.new_job_id` reads the id
from the "backgrounded" line, "" when none was printed. Plant
`test_plant_a_started_launch_records_the_new_job_id_not_the_usage_line` RED on HEAD 4d941364 (HEAD's source loaded,
no checkout: `research/data/R-F252-busy/new_id_plant_on_head_5405b6e3.txt`), twin
`test_twin_a_start_that_prints_no_backgrounded_line_records_no_new_id`; 30/30 on the two launcher test files.

## Dated addition, 2026-12-23 ~18:55Z: the stop confirmed before the start

amos-assistant: at 17:55Z the launch record shows *"stopped cb940102"* for A12 and a start of 7513a9c3, but job
cb940102 (sessionId a116de7c) was alive and idle at 18:40Z: two A12s in wt-A12, so CL-1553's one-tree rule refused
A12's claims until the assistant ran `claude stop cb940102` by hand. FILE and QUOTE: `tools/launcher.py` `act`,
`rc, words = run(d.stop_argv())` then `if rc == 0: rc, w2 = run(d.start_argv(), cwd=d.tree)`: the stop's exit code
was read as the job's exit. Measured at ~18:45Z (`claude agents --json`): no duplicate left (A8, A10, A12 one
each); A8 and A10 were launched a second time at 18:15Z, each on a WAITING-CLEAR its fresh context declared at
18:03-18:04Z, which is the ruled behaviour (reported, not built on). `claude agents --help`: *"--all With --json:
also include completed background sessions"*, so a job listed without `--all` is live.

Differential: (a) `claude stop` returns before the job exits (asynchronous); (b) the stop failed silently. Either
way the mechanism is the same: the start must wait on the job's ABSENCE, never on the stop's exit code. Built:
`launcher.still_listed` (the stopped job by id or sessionId, or any live agent bearing the name) and
`tools/launcher._wait_gone` (up to `STOP_POLLS` = 20 reads, `STOP_POLL_S` = 3 s apart, chosen a priori: a minute
covers a session finishing its last tool call; on running out nothing starts and the launch is FAILED, so the number
moves only a tick's wait, never what is decided). An unreadable list is not read as gone. Plants
`test_plant_a_stopped_job_still_listed_is_never_joined_by_a_second_session`,
`test_plant_a_namesake_still_listed_after_the_stop_starts_nothing`; twins `..._exits_on_the_third_read_is_started`,
`..._unreadable_agents_list_is_not_read_as_gone`. On HEAD a898b035 HEAD's `act` started a second session beside a
job listed on every read (`research/data/R-F252-busy/stop_confirm_plants_on_head_a898b035.txt`); 34/34 after.

## Dated addition, 2026-12-23 ~19:05Z: the nudge, in the launcher's own pass

**The direction, verbatim (Hussain, relayed by amos-assistant):** *"along with the dispatcher can we have a nudge
setup created as well so whichever agent shows state as waiting on somthing the dispatcher gives them a nudge and th
ones waiting for a clear get swapped"*, narrowed the same hour: *"let's keep it lean by design the dispatcher should
be doing it when it checks for sessions ready to clear. 10 mins per nudge is okay"*. The swap is what this note built
above; the nudge is new. The 10 minutes is his figure (primary source: the message above), so no four-step is owed
for it; no other number is added.

**Gap (R3).** Nothing told a session waiting on an event or on Hussain to re-check: a WAITING-EVENT wait ends only
when the session's own background task notifies it, a claim release posts a notice (`fold_claims.release`, 253
`claim_released` notices on the record, each delivered), or someone relays by hand. **Measured on this tree**
(`research/data/R-nudge/waits_measure_20261223.txt`, script `measure_waits.py.txt` beside it, the live states
record, 7,887 rows, 629 contexts): 3,066 WAITING-EVENT waits closed in the same context, minutes p50 7.6, p90 55.1,
p95 94.6; 251 lasted over 60 minutes and 119 over 120; 57 more are still each context's newest row. WAITING-HUSSAIN:
2,976, p50 2.9, p90 30.9 (the assistant's own 30/55-minute timer shows in that tail).

**What exists and is reused (S3).** `session_state.post_notice` / `pending`; `tools/hooks/notice_wait.py` is WIRED
for every tree in the tracked `.claude/settings.json` (Stop and SessionStart, asyncRewake) and delivers any notice
kind; this session received N1965, N1990 and N2010 through it today. (c), the claim waiters, is covered by that release
notice: verified on the record and by receipt.

**Built.** `launcher.nudge_due` (pure) and `tools/launcher.nudge`, called in the same pass for every session the pass
does not launch. A nudge is owed only for a builder's newest declaration that is WAITING-EVENT or WAITING-HUSSAIN of
its LIVE context (the same session_id check as the swap), at least `NUDGE_S` old, the agent idle, no nudge to it in
the last `NUDGE_S`, and none of its nudges undelivered. **Daily cap: none added.** The churn guard is structural:
nudges never stack (one undelivered at a time) and are 10 minutes apart, so a session waiting two hours is woken
about 12 times, each a short turn. If that cost shows up, a cap is a new number for his ruling, not this build's.
Dropped as the assistant allowed: a separate watcher posting when an ask is RULED (`provisional_build.his_ruled_ids`
could read it, but it would need the 13 MB ledger read every pass; the nudge's re-check covers it within 10 minutes).
amos-assistant is never nudged (its ruled timer, R-CL926-3).

**Plants.** Five nudge tests and one edge test, RED on HEAD 05bb9310
(`research/data/R-F252-busy/nudge_plants_on_head_05bb9310.txt`); 40/40 on the two launcher files after. A read-only
run on the live stores (`research/data/R-F252-busy/nudge_readonly_live.txt`) would nudge A2 and A6, both waiting on
a claim, and no one else.

**Agreement:** the store (long WAITING-EVENT tails), the code (notices already delivered and waking sessions) and
the ruling (his 10 minutes, inside this pass) agree; the one disagreement is cost, which the record cannot yet measure
because no nudge has run. It is named here, not capped.

## Dated addition, 2026-12-23 ~20:50Z: a held hand, and a hand with no live agent (A11; CL-1632 beside it)

**CL-1632, built 86cc60f2.** Correction to the row as logged: `session_state.waiters_on` is not the gap. A4/F118's
wait rows (18:27:54Z, 18:36:14Z) list A3/F268 among their `holders`, so the notice reader finds the claims behind a
reservation. The gap was `fold_claims.release`: *"if k in st.active and live"*, so the release of a WAITING claim
asked nobody. Now `(k in st.active or k in st.waiting)`. Plant RED on f18fbdb5, twins green; focused 500/500.

**A11 (Hussain: "A11 is dead for two hours?", relayed by amos-assistant).** FILES and QUOTES:
`adaptive_apex/governance/dispatcher.py` `dispatched_hands`: *"if row is not None and DISPATCH_TAG in (row.get("why")
or "")"*, so `start_lines` names only hands the dispatcher wrote; F04-SHAPE-MAP-COVERAGE#7 was handed to A11 by
amos-assistant, and `tools/launcher._hand` read "no hand" (18:45Z, skip row of the live
launch record). Then the agent vanished: the launch record's skip rows read *"no live agent bears the name"* (19:35Z)
and nothing told anyone. Measured on the live launch record (skip rows are written once per reason change, so these
are lower bounds): no-agent spells also for A1, A2, A8, A10, A12, A13, each recovered; A11 was the one still holding
an open hand untold.

**Built.** `launcher.held_hand(busy)`: when the start text names no next cluster and the session is not free, its
first hand still its work (`assignments.busy_hands`, a queued close's hand left out) is its hand. And
`launcher.missing_agent_due` + `tools/launcher.flag_missing`: a builder holding a hand with NO live agent, newest
states row at least `IDLE_S` old, is flagged ONCE per newest row to amos-assistant (`agent_missing` notice). **It
starts nothing**: R-CL935-1 rules the stop and start of a declared, idle, LIVE session; starting one that has no
agent is put to amos-assistant as a question, not built. Plants RED on HEAD 86cc60f2
(`research/data/R-F252-busy/a11_plants_on_head.txt`); 46/46 on the two launcher files.

## Dated addition, 2026-12-23 ~21:15Z: the start of a vanished hand-holder (RULED, addendum 1975)

Hussain, "yes" (addendum 1975, relayed by amos-assistant): *"a bound builder session that holds an open hand and has
no live agent is started by the launcher with `claude --bg -n <name> /build-method` in its bound tree, counted
against the same day and night caps as any launch, with the agent_missing notice still sent"*. Built:
`launcher.revive` (pure) and `tools/launcher.act_start`, called in the same pass for a NO_AGENT skip after the flag.
No stop (there is no agent), no hand made or given back (the hand was already its own). Never twice on one newest
state row; HELD after a failed start until a newer row; the same `NIGHT_CAP` / `DAY_CAP` count of attempts. No new
number: the 10-minute floor is `IDLE_S`, the caps are R-CL935-1's as raised by addendum 1881. Plants RED on HEAD
f5e4315f (`research/data/R-F252-busy/revive_plants_on_head.txt`); 50/50 on the two launcher files; read-only on the
live stores no session is without an agent now (`revive_readonly_live.txt`).

### Break test F252-HANDSOFF-LAUNCHER#1
- attack the check's own claim :: `research/data/R-F252-busy/cl1632_plants_on_head.txt` (my own CL-1632 locus, waiters_on, measured wrong against A4's recorded holders and corrected in addendum 1983) and `research/data/R-F252-busy/nudge_readonly_live.txt` (the nudge read against the live stores before it ran)
- include files I did not write :: `research/data/R-F252-busy/focused_cl1632.txt` (500 tests over fold_claims' importers, among them tests/test_cl926_release_tells_waiters.py and tests/test_cl1603_dead_waiter.py, written by other sessions)
- vary the world size :: NOT PERFORMED (no fitted or sampled quantity; each mechanism is a deterministic reading of one record)
- try the obvious fix and show it is wrong :: `research/R-F252-launcher-context.md` dated addition ~20:50Z (the obvious CL-1632 fix, widening waiters_on, would change nothing: A4's wait rows already name A3; the gap was release's active-only branch)
- run it where I did not write the tests :: `research/data/R-F252-busy/focused_a11.txt` and `research/data/R-F252-busy/focused_revive.txt` (each run the store-write census tests/test_f200_append_census.py, not mine)
- reproduce on the unchanged code first :: `research/data/R-F252-busy/stop_confirm_plants_on_head_a898b035.txt`, `research/data/R-F252-busy/a11_plants_on_head.txt`, `research/data/R-F252-busy/revive_plants_on_head.txt`
- walk it on the AST, not on a string :: NOT PERFORMED (no check here reads source text)

## Dated addition, 2026-12-24 ~07:50Z: the notice said "Nothing restarts it" while the same pass revived (CL-1679)

**Route (R4).** The claim, with its file and quote: `adaptive_apex/governance/launcher.py` `missing_agent_due`, the
notice text *"Nothing restarts it: start it in {tree} (claude --bg -n {session} /build-method) or release the
hand"*, and `tools/launcher.py` `main`, which called `flag_missing` BEFORE `L.revive` decided and `act_start`
started. Answered at step 2, the failing thing's own docstring: *"It FLAGS and starts nothing"*, written at bd52486d
before addendum 1975 ruled the revive (cbc4e4f8). Step 5, the store that records what happened: notice N2393 for A9
(~03:40Z 12-24) said "Nothing restarts it" while the same pass revived A9 at 03:35:02Z (new_id 39987af6);
amos-assistant, acting on the notice, started a duplicate A9 (196c288e) and stopped it (as the CL-1679 row records,
vault 7d92c854). Clause (a): two owners (the notice and the launch record) contradict.

**Differential.** (1) The notice's TEXT is stale (a wording gap only): a reword to "may be restarted" would remove
the false sentence but still leave the assistant unable to tell whether to act. (2) The ORDER is wrong (the notice
is written before the revive is decided, so it cannot know the outcome). Separated by the store: N2393 and the
revive row share one pass, and the notice's ref is the newest state row, so it is sent once and before the start;
no wording made at notice time can carry a job id that does not yet exist. (2) is the gap; (1) is its symptom.

**Gap.** Missing: the notice carrying what the pass DID. Today, without it, every revive is preceded by a notice
that says nothing will restart the session and gives the start command, so the reader starts a duplicate.

**Classification.** Inside the delegation interval: no money, venue order, universe, compliance, amendment or
append-only rewrite; no new number (the caps and `IDLE_S` are unchanged; the 200-character reason excerpt is the
existing print's). An internal notice's wording and order, not an external send.

**Pre-mortem.** It fails in a month if (a) the revive's start prints no job id (handled: "id not printed", still
REVIVED, still "do NOT start it again"); (b) a read-only pass is read as a revive (handled: "a read-only pass would
revive it", start command kept); (c) a failed start is told as revived (handled: FAILED carries the start's own
words and the start command); (d) the notice's once-per-row ref changes and the notice repeats (unchanged: the ref
is still the newest state row).

**Research.** None external: a local ordering defect in our own code; the question has no literature leg. Graded
sources: none (E: not a figure).

**Reconciliation.** Code: notice before revive (as built bd52486d, cbc4e4f8). Vault: the CL-1679 row. Ruling:
addendum 1975, *"with the agent_missing notice still sent"*: the ruling keeps the notice; it never said the notice
precedes the start. The disagreement is an unbuilt intent (the revive was added after the notice and the notice's
text was never revisited), not a stale ruling.

**Measured on this tree.** The plants on HEAD 8e77b2e7 (`research/data/R-F252-busy/cl1679_plants_on_head.txt`): 3
RED, the twin GREEN; after a2213a13, 4/4; focused 65 collected, 65 passed (`cl1679_focused.txt`).

**Simulation.** None: no figure, threshold or policy moves (an order and a wording).

**Break-test.** reused holdout, hindsight labels, small N, uncounted trials, cost: not applicable (no fitted
quantity). Settled ruling re-opened: none (addendum 1975 kept: the notice is still sent, the start still made).
Existing module duplicated: none (`act_start` reports through its existing record; no second notice path).

**Agreement:** the route (the store's two contradicting records), the differential (only the order can carry the
job id) and the plants agree; nothing disagrees.

**What the mechanism does that the check does not require (R3).** The plants ask that a revived session be told as
revived and a not-revived one keep its start command. The build also names WHY it was not revived (the revive's own
reason: a cap, HELD, already launched, a failed start's words) and carries the new job id, so the reader can find
the session it must not duplicate.
