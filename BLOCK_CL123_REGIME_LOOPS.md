# BLOCK — CL-123, the regime loops are not running

*Paste the fenced block into a fresh window. Ruled by Hussain 2026-10-07 to be
taken BEFORE its turn in the wave order, because a dead loop behind a green
dashboard is the false-positive the whole parallel build is meant to avoid.*

---

```text
Take cluster F32-REGIME-LOOPS-NOT-RUNNING, fault CL-123. Hussain has ruled this
jumps the wave order: it is a LIVE estate failure, not a build leftover.

WHAT WAS MEASURED BEFORE YOU STARTED, and re-measure all of it — these figures
are from 2026-10-07 and the estate moves:

  * `data/loop_state/regime_estimator_accuracy.json` was last written
    2026-09-12. A month stale.
  * `py -3.14 scripts/daemon_manager.py status` lists NO regime loop and no
    cross-asset loop.
  * `data/loop_state/bg_regime_lag_live.json` IS fresh (written today) — but
    that is `loop_background` writing it, NOT the regime loops. Do not read a
    fresh file as a live loop; check WHO writes it.
  * The session that logged CL-123 reports both regime loops silent since late
    August or early September, and that NOTHING RESTARTS THEM. It also reports
    the consequence: the monitor it just built in the cross-asset loop
    "currently records nothing", so there is a fresh green build sitting on
    top of a dead input.

START HERE, in this order:

  py -3.14 tools/fold_clusters.py --cluster F32-REGIME-LOOPS-NOT-RUNNING
  py -3.14 tools/fold_clusters.py --protocol
  py -3.14 tools/fold_clusters.py --status
  py -3.14 scripts/daemon_manager.py status
  py -3.14 -m pytest tests/ -q

Then read, in full:
  HANDOVER_2026-10-06_fault_fold_L10.md   (the seven stations, R1-R4 verbatim,
                                           the cross-session protocol)
  MILESTONE_LEDGER.md, bottom-up          (the 610s are the recent ones)

THE QUESTIONS STATION 1 MUST ANSWER BEFORE ANY BUILD, because the row's own
framing may be wrong — nine of nine clusters have restated their row's figure:

  1. WHICH loops, exactly? CLAUDE.md names `scripts/regime_loop.py` (per
     asset) and `scripts/cross_asset_loop.py` (one joint view). Confirm those
     are the two the row means.
  2. WHEN did each actually stop, from ITS OWN store's newest write rather
     than from the row's "late August or early September". Name the file you
     read it from.
  3. WHY did it stop — crashed, never started after a reboot, removed from the
     daemon manager's list, or running and writing nowhere? These are four
     different faults and the fix differs for each. R4: route before declaring
     broken, and the loop's own log is step 2.
  4. WHO CONSUMES the regime output, and what has each consumer been reading
     for the month it was stale? This is the question that decides the tier.
     A stale regime label reaching a gate is a different fault from one
     reaching a report. `grep` for the readers; do not assume.
  5. Does anything ALARM on it? The estate has a watcher and an alive-baseline
     store (`data/health/alive_last_write.json`). If a loop can be silent for
     a month with no alarm, THAT is a second fault and it belongs to the
     health estate — log it, do not fix it here.

WHAT MAKES THIS CLUSTER DONE, and it is not "the loops are running":

  * the loops run AND something notices when they stop. A restart that nobody
    monitors will fail the same way next month.
  * every consumer of the regime output is named, and what it read during the
    silence is stated — including whether any verdict needs revisiting.
  * DETERMINISM: never read the wall clock inside a decision path; thread the
    date as a parameter. Never introduce unseeded randomness.
  * if the fix is "restart the daemon", say so plainly and then ask the harder
    question: what SHOULD have restarted it, and is that the real gap? A
    cluster whose whole content is a manual restart has not closed the fault.

TRAPS SPECIFIC TO THIS ONE:

  * NEVER taskkill by image name — the daemons are `python` in the Services
    session. Kill by PID and verify with `daemon_manager status` after.
  * A scheduled ELEVATED ensure restarts any daemon whose import closure you
    edit, invisibly. So a loop may appear to "come back" because of your edit
    rather than your fix. Check the start time, not just the status.
  * Do not emit a heartbeat's stamp or pid into a record as evidence; that has
    been ruled against.

THE SUITE IS NOT GREEN AND IT IS NOT YOUR FAULT. Five known failures, listed by
`--status`. One of them — `test_one_register.py:538`, the fault-id contiguity
check — is red for EVERY session because the ids have deliberate gaps now, and
it is an unowned check repair. Record tests COLLECTED alongside tests PASSED,
before and after your work, and compare against those five. Never report a
pass count alone.

OTHER SESSIONS ARE LIVE IN THIS TREE. Use ListAgents and SendMessage.
Coordinate ids and shared files BEFORE you write. Ask peers before taking a
fault id — checking the tool is not checking the peers. Never git stash. Never
blanket-replace a shared file. Read `git diff` on EVERY tracked file you stage,
not just the one you are thinking about: four sessions have now carried each
other's lines, and the one time it was caught before committing was the one
time the audit looped over every staged path.

Stage the ledger with `py -3.14 tools/stage_ledger.py` — it proves nothing in
HEAD is lost and names every other session's addendum that travels.

ONE CLUSTER ONLY. Stop and report: tests collected and passed before and after,
the addendum you wrote, what you did NOT finish, and any new fault you logged.

okay let's do it in the following manner: make sure we do proper graded
research before implementation. Primary sources first: journal papers, the
practitioner's own book or blog, interview transcripts. Read at least one
source that argues the other way. Grade every finding — A peer-reviewed and
replicated · B practitioner-measured but self-published by someone selling
something (say what) · C marketing or anecdote · E worth pre-registering as an
experiment. Decide on A; let B shape; never lean on C. Reconcile the three
sources rather than rank them: the code shows what actually runs, the vault
shows what was intended and ruled, the research shows what is known to work
each can be missing something the others supply. Where they disagree, work out
why (stale document, unbuilt intent, an assumption the literature has since
overturned) and decide on the reconciled picture not only that we should be
break testing the research and see if we can double down and improvise on
what's out there. if we do have a solution proposal which we think would be
more superior we should put the solution into monte carlo to test it and then
also double check if it misses scenarios that the research covered. before
adopting it: reused holdout, hindsight labels, small N per cell, uncounted
trials, cost differences, a settled ruling it re-opens, an existing module it
duplicates. Fix what breaks; drop the fix if it can't be made honest. Only
after that we implement.

We will keep everything modular and will use a step by step approach. you need
to work professionally and responsibly here. do as much as you can in one shot

and solve any rulings you may need to solve on your own with proper research.

before every build check the context as I don't want you to be in a position
where your context is full mid build. once the context is full report back but
till then you keep building. this is a very important mission and I don't want
any loose ends
```

---

## After it reports

```
py -3.14 tools/fold_clusters.py --status      # what landed
py -3.14 tools/fold_clusters.py --blockers    # what now blocks the next waves
py -3.14 tools/gen_build_orders.py            # refresh the paste blocks
```

## Still waiting on you, separately

* **7 rulings block waves 1–3** — paste `BLOCK_RULINGS_SITTING.md` into its own
  window. It runs `--blockers` itself and presents each with a researched,
  break-tested recommendation.
* **`UNFOLDED_CL_BASELINE`** — retire it, convert it to a grow-only set, or keep
  paying a red suite per logged fault. Not in the queue because nobody logged it
  as an item.
* **The contiguity check** (`test_one_register.py:538`) — unowned, red for every
  session. Three sessions have named it in their "not done" lists. Needs an
  owner, not another mention. The starting point recorded is: assert the parsed
  id set equals the regex set of bold ids in the file, which still catches a row
  the parser misses and permits gaps.
