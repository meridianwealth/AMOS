# R-CL946 — the close queue's backlog: what would cut the lag (F257 / CL-946)

Session A13, worktree wt-A13, 2026-11-20. Asked for by amos-assistant ("take the close-queue backlog; it is
research, so it needs no hand; log it through the door first, then the four steps on what would cut the lag").
Logged as CL-946 (vault 6d4b0883, door lines a86051c7). Research only: nothing here is built. Ruled method: the
four steps in strict order, each its own commit (Hussain, 2026-11-14, tightened 2026-11-17, -18 and -19).

**Four-step: step 1 of 4**

**Settled rulings this note does not re-open** (R2; carried from amos-assistant's list, 2026-11-20): 1116
(R-CL607-1: every selected gate runs, no thinning); 1113 (R-CL604-1: a gate's GREEN is reused only the day it was
earned); 1110 (one automatic re-run of a close whose every red is PEER or ENV); 1114 (seven F140 provisionals
accepted as built); 1493bd2b (CL-676: the runner applies the fold under its own name); 24e394f9 (CL-706 follow-up:
loop-census tests join the focused set); 990 (R-CL441-1: a gate read as the fold's regression is re-run per fold
commit against its parent); 1079 (F139 / CL-554: the nightly promotion is the one full-suite proof). Prior work
read: F233 / CL-878 (`research/R-CL878-close-localisation-cost.md`, addendum 1353) and F237 / CL-891 (addendum
1385, `tools/close_phases.py`).

## 0. Step 1, part A — the measurement (own stores, read-only)

`research/measure_cl946_close_backlog.py` reads the live `data/governance/close_queue.jsonl` (1181 rows, newest
2026-11-20T14:53:31Z) and writes nothing. `tools/close_phases.py --since 2026-11-10 --json` gives the phase split.
Every figure below is **derived from data** from those two, on 2026-11-20 ~15:30Z.

| Day | arrivals | finish events | canceled | open at day's end |
|---|---|---|---|---|
| 11-13 | 48 | 10 | 9 | 36 |
| 11-16 | 58 | 17 | 33 | 56 |
| 11-17 | 61 | 8 | 54 | 55 |
| 11-18 | 19 | 6 | 4 | 66 |
| 11-19 | 35 | 6 | 0 | 97 |
| 11-20 (to 15:00Z) | 28 | 15 | 0 | 115 |

Open now: 115 by the script's fold (a DIED run under three attempts counts as open; 110 by a bare
submitted-minus-finished count), every one a different cluster. Median run 1.89 h (DIED excluded). Two runs at
once (`CLOSE_SLOTS = 2`, `adaptive_apex/governance/close_queue.py`).

**Where 502 slot-hours went, 2026-11-10..20 (120 runs):**

| Kind of run | runs | slot-hours | share |
|---|---|---|---|
| CLOSED | 38 | 103.1 | 21% |
| DIED | 23 | 170.4 | 34% |
| NOT_CLOSED, every red someone else's (PEER, ENV or UNKNOWN) | 47 | 168.9 | 34% |
| NOT_CLOSED with an OWN red | 6 | 25.3 | 5% |
| NOT_CLOSED, no cause recorded | 6 | 34.5 | 7% |

So 5% of the queue's hours went on the one kind of verdict a submitter can act on (an OWN red), and 21% on closes
that passed. Of 23 deaths, 2 were machine stops (`env: MACHINE_STOP`) and 21 carry no cause; 6 of the 23 had
already printed their FAIL verdict before dying (39.9 slot-hours), so the run that died had nothing left to decide.
On the stamped runs (since CL-878's phase lines, 15 runs): DIED runs spent 13.5 of 15.0 h (90%) inside red-cause
localisation, NOT_CLOSED runs 6.9 of 13.7 h (50%). The reds are shared: at head a323b93c,
`tests/test_f199_stepping_view.py::test_census_no_production_engine_steps_a_rule_unviewed` reds 8 runs and four
`tests/test_register_order_is_derived.py` nodes red 3 to 4 runs each; at f301232f the six
`tests/test_f132_station_timing.py` nodes red 4 runs each.

## 1. Step 1, part B — every option broken alone, on our stores

Each option is read for what it does to the two things the row names: the **lag** (submit to verdict) and the
**service rate** against arrivals of about 35 a day (mean of 11-17..20: 143 / 4). At 1.89 h a run, 35 closes are
66 slot-hours a day: 2.8 slots busy around the clock with no deaths, before any re-run.

**O1 — more slots (raise `CLOSE_SLOTS` from 2).** Scales the service rate only if the machine has room. Breaks:
(a) the 21 deaths with no cause are unexplained; if any are contention (the close runs pytest in a fresh worktree
alongside the two standing loops and the sessions' own suites), a third slot raises them, and the record cannot
yet say which (no cause field on 21 of 23). (b) `CLOSE_SLOTS = 2` was chosen by `scripts/mc_cl572_close_queue.py`'s
pre-registered rule "at two gate slots"; a third close beyond the gate slots waits on them whenever its T passes,
though on this record G almost never ran (T failed first in every stamped NOT_CLOSED run). (c) It multiplies the
waste with the work: 75% of the hours were deaths and others' reds, and a third slot spends 75% of itself the same
way. Alone, it moves the backlog's slope and not its cause. Touches no ruling.

**O2 — hold a close whose selection carries a red already seen at the tip.** Measured: of the 47 others'-red runs,
only 6 (5.6 slot-hours) had every red already seen red at the same head by an earlier-finished run. A run repins to
the tip at its start (CL-673, CL-861), and the tip moved between almost every pair of runs, so a red is rarely
known at the head the next run starts on. Yield on this record: about 1% of hours. Breaks also: a held close waits
on someone else's fix with no bound; a red "seen" by another close's selection may be an ENV red that is green in
a clean tree (23 of the 47 others'-red runs carry an ENV cause with a green clean probe). Touches 1110 only in that a
held close is never run, so never re-run.

**O3 — verdict first: free the slot at the verdict, localise apart.** The close's verdict is fixed when T (or G)
fails; red-cause localisation never changes it ("a cause never changes a verdict", close_queue.py's docstring).
Writing the NOT_CLOSED verdict then, and running localisation as its own job, returns the verdict in about the
verify phase (0.13 to 1.29 h on the stamped runs) instead of the whole run. Measured yield: red cause is 50% of
NOT_CLOSED hours and 90% of the stamped DIED hours, and the 6 post-verdict deaths (39.9 h) would not re-run the
close. Breaks: (a) ruling 1110's automatic re-run is triggered by "every red PEER or ENV", which needs the causes:
the re-run must wait on the localisation job, so 1110's path is not faster, only the first verdict is. (b) The
assistant relays a red with its causes (OWN is the owner's to fix); a verdict without causes is a relay the owner
cannot act on yet, so the relay is two messages, or waits. (c) It does not reduce total work: localisation still
runs, so the service rate moves only if localisation runs where a close does not wait on it (lower priority, or a
slot of its own). (d) A localisation job that dies loses only itself; the record must name which. Touches no
ruling if localisation still runs for every red.

**O4 — newest first (LIFO) instead of oldest first.** Puts the verdict in front of a session that still has its
context. Measured: 28 of 115 open were submitted today; under LIFO they would run first, and the 29 from 11-17
would wait until arrivals fall below service. Breaks: (a) starvation: at today's rates (arrivals above service
every day since 11-13) the oldest never run; (b) it changes no hour of work; (c) an old close pinned at submit is
repinned at start anyway (CL-673), so age is not staleness of the code it judges, only of the session's memory.
Touches no ruling.

**O5 — supersede duplicates.** Measured: 110 open, 110 distinct clusters. No duplicate exists to supersede.
Yield zero on this record. The 113 hand cancels of 11-16 and 11-17 were pins before a fix (the census red, and
4016f166), which CL-673's repin-at-start now handles.

**O6 — tell the submitter the wait, at submit.** `submit` returns QUEUED with no depth or expected wait. Printing
the depth and the queue's own measured service rate (closes finished per day over the last N days) changes no hour
of work and cuts no lag. What it changes is the session's next act: today a session clears expecting a verdict, and
it arrives 74 h later at the median (finish day 11-20). Breaks: a printed estimate from a 2-slot queue with 21
unexplained deaths in 23 is wide; it must say it is a rate, not a promise. Touches no ruling.

**O7 — keep the tip green on the shared reds.** 47 runs and 169 slot-hours were others' reds, and those reds
recur across runs at one head (f199 census 8 runs, the register-order nodes 3 to 4 each). Each is some row's open
defect, already routed (PEER causes name a cluster and commit). This is not a queue mechanism; it is the estate's
standing-red route (F74) and the nightly promotion. Break: outside this cluster's files, and it does not bound the
lag: the next shared red refills it. It is the largest single yield on the record, and the queue cannot buy it.

**Step 1 reading.** No option alone cuts both the lag and the slope. O3 cuts the lag to a verdict and removes
post-verdict deaths; O1 adds capacity and multiplies the waste with it; O6 is honest but moves no hour; O2, O4 and
O5 yield about nothing on this record; O7 is the biggest yield and not the queue's. The unexplained deaths (21 of
23, 170 slot-hours, a third of all hours) are the largest unread figure, and every option's yield depends on it.

## 2. Step 1, part C — the 21 deaths with no cause, read run by run; and O8 broken alone

Read from each death's `started` row and its output file under `data/governance/close_runs/` (2026-11-10..20,
`env` empty; the 2 `MACHINE_STOP` deaths excluded). This corrects part B's "the record cannot yet say which": it
can, for all but the empty files.

| Group | runs | slot-hours | what the output says |
|---|---|---|---|
| F96-97 and F114-98, started 11-13 21:51Z and 22:33Z | 2 | 118.7 | nothing: 0 bytes; both marked DIED at 11-16 09:32Z, after 59.7 h and 59.0 h |
| their re-runs and F142-100, F98-101 on 11-16 | 8 | 8.5 | nothing: 0 bytes (two of 3.5 h and 3.9 h, six of 0.0 to 0.3 h) |
| F125-200, F169-201, F84-202, F80-203 (11-18, 11-19) | 4 | 25.0 | died inside "red cause: locating ...", two after "BAD G NOT RUN: T already failed" |
| F161-208, three attempts in 90 s (11-20) | 3 | 0.0 | `FileNotFoundError: [WinError 206] The filename or extension is too long` (CL-899, F241) |
| F147-28 (11-10) | 1 | 2.7 | a gate crashed (`rc 3221226091`) and the run ended |
| F119-29 (11-10) | 1 | 0.8 | nothing: 0 bytes |

So 119 of the 170 DIED hours are two runs that wrote nothing for 59 hours across a weekend. The record cannot say
whether they hung or the machine stopped: CL-861's `MACHINE_STOP` reading was built on 2026-11-19 (1b312637), after
them. No death shows contention (no memory error, no timeout from a resource), so O1's break (a) is not supported
by this record either way. Localisation deaths (25 h) are the second group, and O3 removes them from the verdict's
path. The F161 deaths are F241's open row and spent no hours.

**O8 — bound a run's wall time.** Nothing in `close_queue.py` or `tools/close_queue.py` bounds how long a run may
take (searched for timeout, deadline and budget: only the `wait` verb and two 120 s subprocess calls carry one). A
bound would have ended the two 59-hour runs. Breaks: (a) the longest run that FINISHED with a verdict was 14.7 h
(11-18) and localisation alone has run 6.7 h, so any bound under about 15 h kills real verdicts on this record, and
the bound is a new number whose basis is this record alone (grade D, 120 runs); (b) a killed run goes back to the
queue under `MAX_ATTEMPTS`, so a bound that fires on a long-but-healthy run spends the run three times; (c) its
yield is two events in ten days, 118.7 h, both before CL-861, and the same hours may now read as `MACHINE_STOP`.
(d) A bound on output silence (no new line for N hours) separates a hang from a long run better than a bound on
wall time if a healthy run prints often enough, which this note has not measured; it is still a new number. Under O3 a
run's slot-held length falls to its verify phase (0.13 to 1.29 h on the stamped runs), which makes any bound far
easier to set. Touches no ruling.

## Sources

| Grade | Source | Used for |
|---|---|---|
| D | `data/governance/close_queue.jsonl` read by `research/measure_cl946_close_backlog.py`, 2026-11-20 | every figure in sections 0 and 1 |
| D | `tools/close_phases.py --since 2026-11-10 --json` (F237 / CL-891) | the verify and red-cause split of the stamped runs |
| D | `research/R-CL878-close-localisation-cost.md`, Results (F233, addendum 1353) | localisation 25 to 45% of long closes, before stamps |

**Agreement:** not yet stated. Step 1 is the stores' leg only; the research leg (step 2) and the reconciliation
follow in their own commits.
