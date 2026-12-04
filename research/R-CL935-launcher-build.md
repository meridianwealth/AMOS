# R-CL935 — the hands-off launcher, the BUILD note (F252-HANDSOFF-LAUNCHER, CL-935)

Session A3, worktree wt-A3, 2026-11-29. The four steps, the cost and the pre-registered gate are
`research/R-F252-handsoff-launcher-cost.md` (prereg 8cc0ce64, gate 698ea1c3, results 59c48aa9); this note
does not redo them. It carries the FIX_DRILL sections the build owes, and it was written BEFORE any code, while
the claim waits on CL-935's register cell (below, Route).

**The ruling built, verbatim from the record** (ledger dated note "R-CL935-1 RULED (CL-935)", ee2fc766,
2026-11-20): *"RULED: the launcher of (GA), at all hours: a session that has DECLARED it waits to be cleared and
has been idle 60 minutes is stopped with claude stop and started fresh on the next cluster of his approved batch;
at most 2 launches per session in the night window 21:00Z-10:00Z; a failed start is held for his morning; CL-692's
switch stays as the fail-safe; never --worktree, never claude rm; built only after R-CL926's declared states have
run a week. His one-time move of the sessions to background sessions stays his act. NOT ruled by this word: a
launch limit inside the day window (asked as "and 2 by day?", not answered); a daily dollar cap (open, as
above)."* The dollar cap was then RULED *"no cap"* (ledger note 0766b79b).

## Route

The defect claim: *"A session that has finished its cluster and submitted its close waits for Hussain to type
`/clear` before it can start the next hand"* (vault `05-build/open-items.md`, row CL-935, Symptom cell).
Step 2 answered it (the failing thing's own docstring): `adaptive_apex/governance/dispatcher.py`, *"after the hand,
the session is cleared and its start hook prints "YOUR NEXT CLUSTER""* — the hand waits on a clear the
dispatcher cannot make, and `NEXT_STEP = "/clear, then /build-method"`. Nothing in `adaptive_apex/`, `scripts/` or
`tools/` calls `claude stop` or `claude --bg` (`tools/capability_inventory.py --check "claude stop"`, `--check
"claude --bg"`, `--check background_session`: no module, 2026-11-29; `--check launcher` names only git_env,
pytest_launch and a gate, none a session launcher; `--check relaunch` names `scripts/mc_f252_launcher.py`, the
step-4 gate, which simulates and launches nothing).

**A contradiction between two owners, found at claim time (R4 clause a), and it IS a finding:** the sitting reads
CL-935 RULED (`fold_claim.py` printed *"CL-935: the sitting reads it RULED: 2026-11-20 ... RULED (ledger note
ee2fc766)"*), yet the claim is refused *"ruling-blocked by CL-935"*, because the register cell still LEADS
`**YES** —` and carries the ruling only as an appended dated note; `tools/record_ruling.py`, the one writer from
ledger to cell, was not run for it. Asked of amos-assistant 2026-11-29; its session's permission check refused
`record_ruling.py`; with Hussain. This note waits on it; no code is written before the claim (§28.F(ii)).

## Differential

- **G1, the start is missing (the one built):** no actor exists that may end a context and start a fresh one on
  the next hand; the dispatcher hands, the start hook prints, and nothing starts. Evidence for: the inventory
  above; the 2026-11-20..29 record below (2 clears in 9 days after 28 WAITING-CLEAR idles of an hour or more).
- **G2, the hand is missing:** the session waits because no next cluster is handed. Evidence against as the whole
  gap: `hand_on_submit` (CL-667) hands at the owner's own close submit, and A3's own start text this morning named
  its next hand. But G2 is PART of the gap when the batch is dry or the session is not free; the launcher must not
  launch then (the ruling's *"started fresh on the next cluster of his approved batch"*), so it reads the
  dispatcher, and hands through `dispatcher.dispatch` only when `read_world` says free with a pick.
- **G3, the rule is the cause:** CL-692 refuses a second build claim in a context; flipping its switch OFF would
  end the wait. Ruled against: *"CL-692's switch stays as the fail-safe"*.

## Gap

**Missing:** a supervisor that, for a BACKGROUND session whose newest declaration is `STATE: WAITING-CLEAR` and
which has been idle 60 minutes, stops it with `claude stop <id>` and starts `claude --bg -n <name>
"/build-method"` in the session's own bound tree, within the night bound, holding a failed start for the morning.
**Today, in its absence:** the session sits until Hussain types `/clear` and `/build-method`; from 2026-11-20 to
2026-11-29 that was 2 clears against 28 hour-long clear waits (measured below).

## Classification

Not money, a venue order, the universe or compliance; no §51 / §46.3 amendment; no append-only rewrite; no new
number in a TRADING decision path. It IS a new actor that spends model tokens and starts processes without him:
that was his to rule and he ruled it (R-CL935-1, ee2fc766; no cap, 0766b79b). The 60 minutes, 2 launches and
21:00Z-10:00Z are his ruled figures, not mine. Built NOT WIRED: the scheduled tick that runs it, and the move of
the fifteen sessions to background sessions, are his typed acts (the ruling says so of the move).

## Pre-mortem

Assume it failed in a month. Why?
1. **It stopped a session the assistant was about to need** (a relayed red, a ruling): the context is gone.
   Measured below: 19 of 21 followed hour-long WAITING-CLEAR idles were prompted again in the SAME context.
   Mitigation built: `claude stop` keeps the conversation (*"Its conversation is kept; resume it later with
   `claude attach <id>`"*, `claude stop --help`), every launch row records the old session id so it can be
   attached, and a pending undelivered notice to the session blocks the launch.
2. **It made a namesake** (two A<k> alive): refused before the start if any live agent bears the name.
3. **It launched into nothing** (batch dry, hand held, not free): it launches only when the dispatcher's start
   text names YOUR NEXT CLUSTER for the session, or `read_world` is free with a pick and the hand succeeds.
4. **It looped on a failing start:** night bound 2; a failed start is HELD (a row) and not retried until a later
   declaration by that session shows somebody restarted it.
5. **It stopped an interactive session's namesake or the assistant:** only `kind == "background"` rows of
   `claude agents --json` are ever stopped; `amos-assistant` and any session without a bound tree are excluded.
6. **It read the clock inside the decision:** `now` is a parameter; the tool's edge reads it once (S8).

## Reconciliation

Code (what runs): declared states are recorded (`session_state.py`, wired 2026-11-20T15:38Z, `.claude/settings.json`
mtime and the record's first row agree); the dispatcher hands at submit; nothing starts a context. Vault (what was
ruled): GA at all hours, 60 min, 2 a night, hold, switch ON, no `--worktree`, no `claude rm`, no cap. Research
(what is known, cost note step 2): background sessions are the only documented stoppable and startable kind;
supervisors bound restarts and hold after a limit (OTP, systemd, HTCondor, B). **Disagreements and why:** (a) the
cost note recommended (GN) night only and a 10 h per-hand cap; the ruling chose (GA) and did not carry the cap, so
the cap is NOT built (unbuilt intent, superseded by ruling, not re-asked). (b) The day window has no launch limit:
the ruling names it unanswered; built with none, and the open part is carried as STILL OPEN, not decided here.

## Measured on this tree (derived from data)

Store: `data/governance/session_states.jsonl` of the live tree, 806 rows, 2026-11-20T15:39:41Z to
2026-11-29T18:18:43Z (752 declared, 42 refused undeclared, 12 re-prompted). Declared states: WAITING-HUSSAIN 436,
WAITING-EVENT 252, WAITING-CLEAR 62, RUNNABLE 12, DONE 2. Of the 62 WAITING-CLEAR declarations, 28 were followed by
60 minutes or more with no row from that session (10 of them starting in 21:00Z-10:00Z), across A2 5, A4 7, A6 7,
A7 3, A9 2 and A3, A8, A12, A15 one each. Of the 21 that WERE followed by a row: 2 by a NEW context (a clear), at a
median 4,276 minutes, 140.5 hours of wait past the hour; 19 by the SAME context, prompted again 144 to 5,881
minutes later; 7 were never followed. This is the cost note's break GN1 again, now on declarations rather than
prose, and worse (19 of 21 against 32 of 51): a session that declares WAITING-CLEAR is usually prompted again
in place, by the assistant's timer send-backs among others. It does not overturn the ruling (R3: the check is
not changed to suit a build); it is why mitigation 1 above is built, and it is carried to Hussain as a finding.

## Simulation

No figure, threshold or policy moves beyond his ruled ones, so no new gate is owed (drill step 13). The policy was
simulated at step 4 (`scripts/mc_f252_launcher.py`, 698ea1c3; PASS on seeds 252, 20261120 and fresh 1141789771,
plants RED, 59c48aa9), including (GA). The built launcher is tested against the gate's own invariants I1 (batch
only), I2 (no namesake) and I3 (at most R a night) as unit plants, below.

## Plants, on paper (written before the fix; run RED on HEAD once the claim stands)

RED plants (each must fail on HEAD, where no launcher exists, and pass after):
- P1 a background session, newest declaration WAITING-CLEAR 61 minutes ago, idle, start text names a next
  cluster: the tick plans STOP then START in its bound tree, `--bg -n <name> "/build-method"`, no `--worktree`.
- P2 the same at 59 minutes: nothing.
- P3 night window, two launches of that session already recorded tonight: nothing, reason the night bound.
- P4 a launch whose start fails: a HOLD row; the next tick does nothing for that session; a later declaration
  from the session clears the hold.
- P5 another live agent already named A<k>: no start (namesake).
- P6 an interactive session, or amos-assistant: never stopped.
- P7 no next cluster and not free: nothing, reason no hand.
- P8 a pending undelivered notice to the session: nothing.
GREEN twin: P1 by day with three launches already that day: launches (no day limit is ruled).

## Legs (carried from the cost note, not redone)

This build note does no research of its own. Its legs are those of `research/R-F252-handsoff-launcher-cost.md`,
which the ruling stands on; the graded rows are copied from that note's section 6.3, and the simulation is
that note's pre-registered gate (prereg 8cc0ce64, gate 698ea1c3, results 59c48aa9: PASS on seeds 252,
20261120 and 1141789771, plants RED). The planted tests P1-P8 above are this build's own proof and are
written only after the claim stands.

| Grade | Source | What it carries here |
|---|---|---|
| A | Parasuraman, Sheridan and Wickens 2000 (cost note, step 2.4) | automate the action of starting an approved hand, keep the decision and a veto with him |
| B | Claude Code's own pages and 2.1.329 help (cost note, steps 2.1, 2.2) | only background sessions have a documented stop; no message or hook can clear or end a session |
| B | METR 2025; Anthropic's agents essay (cost note, step 2.3) | bounds and checkpoints for unattended agents |

**Simulation leg:** scripts/mc_f252_launcher.py

## Contract (drill step 11; filed with `fix_loop.py contract` once the claim stands)

Quiet: a background session's WAITING-CLEAR idle past 60 minutes ends in a launch or a recorded reason, every
tick. Unmoved: CL-692's switch reads ON and its refusals stand; no `claude rm`, no `--worktree` in any launch row;
interactive sessions untouched. By: the first week after Hussain's move to background sessions and his wiring of
the tick.

**Agreement:** code, vault and research agree that only a background session can be stopped and started without
him, that the launch must come from the approved batch through the dispatcher, and that restarts are bounded and
held. They DISAGREE on the hours (research GN, ruling GA: the ruling governs) and the per-hand cap (research yes,
ruling silent: not built). Our own record disagrees with the trigger's premise: 19 of 21 followed WAITING-CLEAR
idles were prompted again in place, so the launch is reversible by design (conversation kept, old id recorded),
and that finding goes to Hussain with the build.

RULINGS: none asked by this note. STILL OPEN under R-CL935-1 (not decided here): a launch limit inside the day
window.

## Built PROVISIONAL (2026-12-03, session A2, worktree wt-A2)

Handed to A2 in batch B-2026-12-03. The claim was taken PROVISIONAL past CL-935 at 861e4949 on
`research/R-F252-handsoff-launcher-cost.md` (ask_readiness READY: prereg 8cc0ce64, results 59c48aa9), because the
register cell still LEADS `**YES** —` with the ruling only as a dated note (the Route section's contradiction, which
`tools/record_ruling.py` from the ledger to the cell would cure; that remains the assistant's act). This note itself
reads NOT READY (it has no step headings) and was not offered as the provisional basis.

What was built, as the sections above planned it:
- `adaptive_apex/governance/launcher.py`: the pure planner `decide`/`plan` (LAUNCH or SKIP with a reason) over the
  live agents, the declared-states record, its own launch record `data/governance/launches.jsonl`, pending notices,
  the bound tree and the hand; `argv_stop`/`argv_start` assert no `rm` and no `--worktree`; `now` is a parameter.
- `tools/launcher.py`: the edge. Read-only by default; `--run` hands first when the dispatcher reads the session free
  with a pick (`dispatcher.dispatch` under `hand_lock`, by `launcher`), then `claude stop <id>`, then
  `claude --bg -n <name> "/build-method"` in the bound tree; each launch, failed start and new skip reason is a row
  carrying the old session id. NOT WIRED: no scheduled task runs it.
- `tests/test_cl935_launcher.py`: P1-P8 and the green twin as written above, plus never-twice-into-one-declaration,
  a newer non-clear declaration, the night window's edges and the once-per-reason skip record. 15 collected,
  15 passed; every RED plant fails on HEAD 861e4949 (no module there).
- Dry run on the live estate, 2026-12-03 ~13:05Z: 15 bound sessions, every one SKIP (11 not declared WAITING-CLEAR,
  4 under the hour); all live agents are `interactive`, so even past the hour each would read "not a background
  session" until Hussain's move. The hand reader read A6 `handed` F211-REGIME-STALL-UNGRADED and A2 `none` (its
  open hand), both as the start hook prints them.

**PROVISIONAL, self-resolved under the standing rule (a ruling never parks a build):** the day-window launch limit
R-CL935-1 left unanswered is built as NONE (`DAY_CAP = None`, one constant). Basis: the ruled option is (GA), which
the cost note researched and gated as "the same at all hours" with its bound R per NIGHT only (section 3, results
59c48aa9), and Hussain asked for the dispatcher "running during the day as well". Break-test: by day his clears come
at a median 14 minutes (cost note section 3.2), so a day launch at 60 minutes idle is rare and races only an absent
operator; the failure a day cap would stop, a restart loop, is stopped instead by the HOLD on a failed start and by
never-twice-into-one-declaration (plants P4 and the twin). If he rules a day cap N, it is `DAY_CAP = N` and a plant.

*Dated note, 2026-12-04 (session A2, worktree wt-A2; F252 / CL-935):* the PROVISIONAL above is OVERTURNED. Hussain
ruled R-CL935-1's day window *"keep it same as night"* (ledger addendum 1609, b08508b1, item 8): at most 2 launches
per session in the day window 10:00Z-21:00Z as well. Built as the note said it would be: `DAY_CAP = 2` in
`adaptive_apex/governance/launcher.py`, with plant P9 (`test_p9_day_two_launches_already_today_third_refused`: two
day launches today, the third refused with DAY_BOUND), which failed on 8228fd62 and passes after. The no-cap twin
(three launches today still launched) is replaced by function identity with
`test_green_twin_by_day_one_launch_today_or_two_yesterday_still_launches` (one today, two yesterday, or two
tonight: each still launches, so the bound counts this day only). The launcher stays NOT WIRED.
