# R-F140 — what a hand-off close costs, and a queue so a session need not hold it

*Session adaptive-apex-oneclick-prod-18, 2026-11-06. Cluster F140-CLOSE-COST, rows CL-572 and CL-573; CL-574 went to F139.
Hussain asked why closes take so much longer than they did and eat more tokens, and how a session can clear and take other
work while its close runs. He approved the form at the terminal: "okay let's do it then".
Grades: D is our own measurement or simulation, E is chosen a priori. No external source decided anything here: the
question was what our own close reads and spends, so the routing stopped at our own records.*

## 1. Route (R4)

1. **Our own data.** Saved close outputs under the shared scratch folder, the project's transcripts, the release gate's budget
   table, and `release_gates.select` over the board. All read-only.
2. **The docstring.** `adaptive_apex/governance/handoff_check.py` `read_fold_gates` states its reading; the code below it
   reads `b` only when `h` is failing.
3. **The ruling.** Addendum 937 rules that a close runs each selected gate on the fold's commit and on its base. Its reading
   is what blocks. Its running both sides is the part this build changes, on his word.
6. **The ledger.** Addendum 773: the owning session closes its own assignment. It stands, section 3.

## 2. Measurements

| Grade | What | Figure |
|---|---|---|
| D | Close time, file birth to last write; rough, since a reused file inherits an older birth | about 1 h before check G (my notes); 6 to 9 h on 2026-10-28 and 29; mostly 8 to 29 h after |
| D | Gates in the tree | 242 on 2026-10-15, 356 on 2026-11-06 |
| D | Budgeted gates a data-module change selects | 9 to 11, budgets 18.7 to 23.1 h, so about 7.7 slot-hours a side at the budgets' stated three times timed |
| D | Runs per cluster, by week | 1.8, 2.0, 2.2, 1.9: flat, so retries are not the cause |
| D | Close-related calls per session, W42 to W45 | 9.7, 14.3, 21.2, 16.8 (W45 partial) |
| D | Cached tokens re-read by an average turn | about 270k, flat |
| D | Turns between a cluster's first and last close run in one session | 9,515 of about 111,000; includes unrelated work; median 0 |
| D | F16's close output | 674,060 characters, 2,118 of 2,351 lines slot waits |
| D | `data/governance/gate_verdicts.jsonl` two days after its build | absent: it was written only when a whole side ended |

**The main cause, measured.** Two slots serve every session. 7.7 slot-hours a side, on both sides, is at least 7.7 h of wall
time for one close with the machine to itself, and the slot is the bound whatever the machine does. Grade D, and it needs
the budgets' own "three times timed" to be right.

## 3. What was built, and why each survives

**The base runs only where the head failed (CL-573).** `read_fold_gates` and `check_gates` read a base verdict only for a gate
failing at the head, so the reading cannot change. The gate's I1 proves it on the real reader over random verdicts, rulings
and attributions. `BASE_RUNS = "all"` reverts it in one word. One thing a green head's base did give: nothing in the code reads
it. A flaky gate green at the head and red at the base read GREEN before this, and still does.

**A close reads this cluster's commits (CL-573).** `own_commits` sets a commit aside only on positive evidence that another close
answers for it: it names another cluster of this session whose close has not happened, or happened on or after that commit,
and it names neither this cluster nor its rows, nor touches its files. A commit naming nothing stays. The gate's I2 holds
that no commit goes unread. **Its known hole:** a commit whose message names the wrong cluster moves to that cluster's close,
which still runs its gates, so the gate is run by the wrong close rather than lost.

**Each gate's record is written as it ends, and the head is pinned at submission (CL-573).** Resuming needs the same commit
under the same key: the record keys on the commit, and HEAD moves all day. T stays at HEAD. Only G pins, and a pin the fold
has moved past is ignored and said so, because the newest head is the safe reading.

**The queue (CL-572).** One append-only record, one runner, the existing `tools/handoff_check.py --close` as the act. The owner's
submit is the close: submit refuses anyone else, and refuses what the cheap checks already fail, which is also what keeps
doomed closes out of the slots. Addendum 773 stands. A red goes through the assistant to the owner. **The runner is not a
standing loop:** it starts when there is work and exits when there is none, so no daemon registration and no release is needed.

**Wait lines (CL-572).** A line when the holder changes, otherwise every 900 s (grade E). The 60 s poll for a line is unchanged, so
a test of it holds; I5 measures at least ten times fewer lines.

## 4. Pre-registration and gate

`scripts/mc_cl572_close_queue.py`, written before its first run, carries I1 to I5 and seven plants in its docstring. Every plant
went RED and every invariant GREEN on seeds 11, 23 and 47, on the first run. **That first-run green is a reason for suspicion, not
comfort, so read what the plants actually catch.** They catch the shape each names. They do not test the real detached runner
surviving a shell's death: that was proved live, section 6.

## 5. Sizing, and what the simulation cannot say

Rule, fixed before running: the smallest `CLOSE_SLOTS` such that no larger value improves the p95 from submit to verdict by more
than twice the seed-to-seed sd, at 50 closes a week over the measured figures in the gate. Grade D.

| Closes at once | p95, new (sd) | p95, old (sd) |
|---|---:|---:|
| 1 | 74.7 h (18.8) | 1587 h (55) |
| 2 | 34.3 h (9.4) | 1419 h (57) |
| 3 | 33.3 h (9.1) | 1418 h (57) |
| 4 | 33.2 h (9.1) | 1418 h (57) |

**The rule chooses 2. Do not read the hours as forecasts.** The old column is an unstable queue that grows for the whole run, and
real closes never waited 1,400 h, because many of the 50 runs a week ended early, were killed, or never reached their slow gates.
So the model is uncalibrated in level, and it is used here only to compare settings. What it does say: above 2, a further close
buys nothing, because the two gate slots are the constraint. **At a full 50 closes a week the new design still queues for over a
day at p95.** The slots stay the limit, and a real answer to that is cheaper budgeted gates, not more closes at once.

## 6. Replay on the real board, and the live proof

Over the 68 open clusters with commits, read-only with the real `close_range`: gates 10,073 to 7,221, 28% fewer. Budgeted
slot-hours, both sides before against the head side after: 888 to 304, plus about 10% for what fails at the head, so about 335,
or 62% fewer. Not every cluster gains: F14 stays at 161 gates, because it really does touch the data modules. F91 goes 165 to 48,
F129 163 to 51, F116 285 to 59. My first figure for F109 (285 to 2) used a looser rule that could have lost a commit; the rule as
built reads 286 to 173.

The live proof is in the addendum: this cluster's own close, through the queue, with the runner killed part way.

## 7. What this does not do

- Nothing wakes a reader when a close ends. The assistant reads `report`; a session sees its own at its next start.
- A close started by hand is not on the record and takes slots beside the queue. Nothing stops one.
- A retry finds its record only while the pin holds. A session that commits to its fold after submitting moves past the pin.
- The closes already running when this landed keep the code they loaded.
- The test half: 80 modules read as harness where conftest loads 15. Correcting that takes 764 test files to 606 on a data
  module, and it changes what a close proves, so it is CL-574 under F139, waiting on the replay.
- The token and money figures given to Hussain before the build were estimates. Nothing here measures them after. The
  comparison is `tools/close_queue.py` usage and the same transcript count in a few weeks.


## 8. Dated correction, 2026-11-06, same day: four gate slots

Hussain, at this terminal, shown one reading of the machine (64 logical cores, about 56% CPU, 37% of 127 GB, at least eight closes running): *"yes"* to raising the budgeted cap from 2 to 4. Chosen a priori, grade E, and **not measured under four budgeted gates**. Budgets are three times a solo run, so a timeout under this load is what to watch. `BUDGETED_CONCURRENCY` reverts it. Each run still holds at most two (`BUDGETED_PER_RUN`), because the budgeted pool comes out of `WORKERS`, and at the cap's new value a close's other gates would have dropped to one worker.

Section 5's sizing, re-run at four slots, grade D and still not a forecast:

| Closes at once | p95, new (sd) | p95, old (sd) |
|---|---:|---:|
| 1 | 12.5 h (3.7) | 482 h (26) |
| 2 | 7.4 h (1.2) | 242 h (28) |
| 3 | 7.2 h (1.2) | 238 h (29) |

**The pre-registered rule now reads 1, and `CLOSE_SLOTS` stays 2. That is a stated override, not the rule's answer.** Two beat one on 20 of 20 seeds by 5.1 h on average, while the rule asks the gain to clear twice the seed-to-seed sd (7.4 h), which is a poor test on seeds that are paired. I tried a paired version after seeing the result, it read 1 as well, and I reverted it rather than amend the rule again until it agreed. Nothing here says the rule is right to be ignored in general: the choice between 1 and 2 costs only machine load, which the reading above shows to be spare, so the override is cheap to undo.

Section 5's sentence that the two gate slots are the constraint now reads four; they remain the constraint: a third close still buys nothing.
