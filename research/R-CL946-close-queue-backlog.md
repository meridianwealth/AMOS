# R-CL946 — the close queue's backlog: what would cut the lag (F257 / CL-946)

Session A13, worktree wt-A13, 2026-11-20. Asked for by amos-assistant ("take the close-queue backlog; it is
research, so it needs no hand; log it through the door first, then the four steps on what would cut the lag").
Logged as CL-946 (vault 6d4b0883, door lines a86051c7). Research only: nothing here is built. Ruled method: the
four steps in strict order, each its own commit (Hussain, 2026-11-14, tightened 2026-11-17, -18 and -19).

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

## 4. Step 1, part D — O3's two scheduling variants, broken alone before step 3

Refining O3 raises a question step 1 did not break: once the verdict frees the slot, WHEN does the localisation
job run? Two variants. Measured on the same record by replaying its events (derived from data, 2026-11-20).

**O3-idle — localise only when no close is waiting.** Measured: since 2026-11-13 00:00Z there were 0.0 hours, of
183.1, in which no close was waiting. Under this variant no localisation would have run for a week, so no cause
would exist, ruling 1110's automatic re-run (which needs every red to be PEER or ENV) would never fire, and the
assistant would relay verdicts with no cause. **Broken beyond repair on this record: dropped.**

**O3-fifo — the localisation job joins the same queue behind the closes already waiting, in a close slot.**
Every red is still localised (1110 and the relay's causes are kept), the verdict arrives at the verify phase, and
a localisation that dies costs only itself (the 25 h of step 1 part C, and the 39.9 h of post-verdict deaths, no
longer re-run a close). Breaks: (a) total work is unchanged, so the backlog's slope is unchanged: O3-fifo cuts
the lag to a verdict, not the queue's length; (b) a cause now arrives one queue-wait after the verdict, which at
today's depth is days, so 1110's re-run comes later than today, not sooner; (c) a NOT_CLOSED run localises a median
of 2 reds (max 17, n 59): a localisation job per red, or per run, is a choice the pre-registration must fix.
Touches no ruling: every red is localised, every gate runs.

## 3. Step 2 — graded sources, quoted from full text, at each break

Fetched 2026-11-20 by a research leg, then re-fetched by this session as raw text and every quote below checked
VERBATIM against it (21 of 21 found; whitespace and dash forms normalised only). Grades: A peer-reviewed and
replicated, B practitioner self-published (seller named), C anecdote, E worth pre-registering. None of the industry
papers is independently replicated, so "A, single site" is written where the paper is peer-reviewed but one site.

| Grade | Source | Depth | Bears on |
|---|---|---|---|
| A | Little, "Little's Law as Viewed on Its 50th Anniversary", Operations Research 59(3), 2011 | full text | O1, the slope |
| A, single site | Memon et al., "Taming Google-Scale Continuous Testing", ICSE-SEIP 2017 | full text | O1, O3, the lag |
| A, single site | Henderson et al., "Flake Aware Culprit Finding", ICST 2023 (Industry) | full text (author's HTML) | O3 |
| A, single site | Henderson et al., "SafeRevert", ICST 2024 (Industry) | full text (author's HTML) | O3, O7 |
| A, single site | Jin and Servant, "What helped, and what did not?", arXiv 2102.06666, 2021 (venue not verified) | full text | contrary: O3, O4 |
| B (Uber, its own system; sells nothing, promotes it) | Juloori et al., "CI at Scale: Lean, Green, and Fast", arXiv 2501.03440v2, 2025 | full text | O1, O4, O7 |
| B (the Zuul project documenting its own tool) | Zuul, "Project Gating" documentation | full text | contrary: speculation |
| B (the bors-ng project's own text) | bors-ng README | full text | contrary: batching |

**NOT USED** (could not be read in full text, or not checked verbatim): Ananthanarayanan et al., EuroSys 2019
(read only through a blog summary); Fallahzadeh et al., arXiv 2308.13129 (fetch returned an image page; its 40%
threshold is itself second-hand from a TSE 2021 paper not read); Bansal and Harchol-Balter, SIGMETRICS 2001;
Maister 1985; Pender et al. 2016; GitLab merge-train documentation; the "not rocket science rule" post.

**At O1's break (capacity multiplies the waste) and the slope.** Little: "the only way to reduce inventory" is to
reduce the wait per item when the arrival rate is fixed, and as the arrival rate approaches the service rate the
queue and the stay grow "slowly at first and then rapidly". Our arrivals exceed service, so there is no steady
state at all; either capacity or work per close has to move. Memon: "Even with Google's massive compute resources,
TAP is unable to keep up with the developers' code churn rate", and "we have observed unacceptably large delays of
up to 9 hours" — capacity alone did not close it at Google either. Scope: Memon's failure rate is "Less than 0.5%"
of changes, ours is most closes, and the paper says its relationships "may not generalize to other companies".

**At O3 (verdict first, localise apart).** SafeRevert describes the arrangement O3 proposes: "Tests are
periodically run in Testing Cycles", and "When breakages inevitably occur culprit finding is conducted using the
FACF algorithm to locate the offending change" — the cycle's verdict, then culprit finding as its own step. FACF:
"We measure cost as the number of test executions performed by the algorithm", which is the cost our close pays
inside the slot. SafeRevert also bounds O3's value: the usefulness of acting on a culprit "is critically dependent
on its latency from the point of discovering that a breakage exists", so localisation moved out of the slot must
still run soon, or 1110's re-run (which needs the causes) waits. Scope: Google postsubmit, culprits per test target;
neither paper measures the queue lag the separation saves.

**Contrary, at O3 and O4 (cutting or reordering work).** Jin and Servant, 100 open-source projects: "the decisions
that made techniques save higher cost also made them make more mistakes", and "the build-selection techniques that
produced higher cost savings also introduced higher delays in build-failure observation". O3 skips nothing (every
red is still localised), which is why it is not the kind of saving Jin and Servant warn against; an option that
dropped localisation would be. On ordering they found prioritisation "had a very low impact ... because builds very
rarely occurred concurrently" — the opposite of our queue, so their null result on ordering does not transfer.

**At O7 (green tip) and speculation.** Juloori et al. (Uber): under speculative builds "A significant number of
builds are prematurely aborted, with an estimated 40-65% of builds being affected"; their fixes cut "P95 waiting
times by 37%" (the abstract's figure; the per-repository figures in their section X-C do not match it, a defect of
the source). Zuul, against speculation when failures are common: "it assumes that all jobs will succeed"; "In the
worst case, changes are tested one at a time"; and if failures are frequent, "Zuul can end up using increasingly
large amounts of test resources for little gain". bors-ng's batching likewise rests on "the assumption that the
tests usually pass". With most of our closes red, batching or speculating closes would be the worst case these
sources name; no option here proposes it, and these sources are why.

**At O4 (newest first).** Juloori et al. name the starvation cost of ordering: "smaller changes that arrive after
larger conflicting changes are often delayed". No full-text source read here measures LIFO under overload; O4's
starvation break stands on step 1's own arithmetic.

**At O6 (tell the wait) and O8 (run bound).** No source read in full text bears on them; both stand on step 1 alone.

## 5. Step 3 — the options refined, and the recommendation

From steps 1 and 2 only; no simulation has run. Every option below is one broken alone in step 1 (parts B to D);
nothing new is raised here.

**Refined set offered.**
- **A = O3-fifo plus O6.** The close writes its verdict when T or G fails and frees its slot; the red's
  localisation runs as its own job of the same queue, behind the closes already waiting, one job per run (not per
  red; the pre-registration fixes it); the relay carries the verdict first and the causes when that job finishes;
  ruling 1110's automatic re-run fires from the localisation job's finish. `submit` prints the depth and the queue's
  own measured finish rate, stated as a rate and not a promise.
- **B = O3-fifo alone**, with no wait figure at submit.
- **C = no queue change; O7 routed instead**: the standing reds that recur across runs (f199 census, the
  register-order nodes, `test_protocol_lens` k17, `test_f132_station_timing`) go to their owners through F74's
  route as the queue's first priority.
- **D = O1 alone**: a third close slot.

**Not offered.** O2 (about 1% of hours on this record), O4 (starves the oldest at today's rates and moves no hour),
O5 (no duplicate exists), O3-idle (0 idle hours in a week: no cause would ever exist), O8 now (its basis is two
events, both before CL-861; it becomes easier to set under A, and is left for after A is measured).

**RECOMMENDATION: A**, with C done beside it as a routing act, not a build.

**Reason, from steps 1 and 2.** The record says the lag a submitter feels is the whole run (1.9 h median, up to
14.7 h, and 59 h when it hangs), while the verdict is fixed at the verify phase (0.13 to 1.29 h on the stamped
runs). A is the only option that returns the verdict at that point; it removes the 39.9 h of post-verdict deaths
and the 25 h of in-localisation deaths from the close's path; and it skips no work, so it is not the kind of saving
Jin and Servant found costs accuracy (every red is still localised, every selected gate still runs: rulings 1116,
990 and 1110 stand). It is the arrangement SafeRevert describes at Google (the test cycle's verdict, then culprit
finding as its own step). O6 is added because A leaves the slope unchanged (step 1 part D, break (a)), so the wait
stays long and the submitter should be told it. D is not recommended now: about 75% of the hours went on deaths and
others' reds, so a third slot buys mostly more of the same, and Memon's "unable to keep up" at Google says capacity
alone does not close an overloaded verification queue; D is re-read after A is measured. C carries the largest
single yield on the record (169 slot-hours of others' reds) but it is the owners' work, not the queue's; the
recommendation is that amos-assistant route it, not that this cluster build it.

**What A changes, and what it must not.** Changes: the close's runner (`adaptive_apex/governance/close_queue.py`:
a second job kind, localisation, with its own record rows), the close's split (`tools/handoff_check.py --close`
writes the verdict before red-cause; red-cause runs from the new job), the relay (two reports per red close),
1110's trigger, and `submit`'s printout. Must not move: what a close proves (T and every selected gate, unchanged),
the verdict of any close, the per-red cause labels, and addendum 773's owner-closes rule.

**Its known costs, carried into the pre-registration.** A cause arrives a queue-wait after the verdict (days at
today's depth), so 1110's re-run comes later than today; the relay becomes two messages; total slot-hours do not
fall. The pre-registration must measure all three, not only the lag A shortens.

**Is this an ask?** Yes: it changes when the assistant relays a cause and when 1110's re-run fires, which are
ruled routes. Provisional **R-CL946-1**: adopt A. To amos-assistant with this note, once step 4's results land.

## 6. Step 4 — pre-registration (committed alone, before any gate code is written or run)

**Gate:** `scripts/mc_cl946_verdict_first.py`, committed alone after this section and before any scored run.
A trace-driven replay of the close queue. It is NOT the shipped scheduler: no code for A exists yet. So the
adoption proof after any build must replay the same trace through the built `close_queue` scheduler and read the
same metrics. This is stated now so the simulation is not mistaken for that proof.

**Trace (fixed, derived from data):** every `submitted` row of the live record from 2026-11-10T00:00Z to
2026-11-20T15:00Z, at its own time, in order. Before a world's first job runs, jobs open at 2026-11-10T00:00Z are
placed at the head of the queue.

**Job attributes, drawn per world (bootstrap, seeded):** from the record's runs finished 2026-11-10..20.
- outcome and total run hours drawn jointly from one finished run;
- for a NOT_CLOSED run, the verify share f drawn from the 10 stamped NOT_CLOSED runs' verify / (verify + red cause);
  verdict at f x hours, localisation for the rest;
- a CLOSED run has no localisation;
- a death occurs with the record's per-run rate 23 / 120, at a time drawn from the 23 DIED runs' hours, both 59-hour
  runs included.

**Arms.** BASE: today's rule. Two slots, FIFO; a run holds its slot for verdict plus localisation; a death re-runs
the whole close, up to `MAX_ATTEMPTS` = 3. A: the verdict frees the slot; the localisation joins the same FIFO
queue as its own job, one per run; a death before the verdict re-runs the close, a death after it re-runs only the
localisation job, each up to 3. D: BASE with three slots. PL (the plant, `--plant`): A with the localisation job
dropped.

**Metrics,** per world, over jobs submitted by 2026-11-18T00:00Z, so every counted job had at least 63 h to finish.
A job not finished by trace end counts at the trace end, a floor, and the count of such jobs is reported per arm.
- M1, submit to verdict, median hours.
- M2, submit to cause, median hours, red closes only.
- M3, total slot-hours.
- M4, jobs open at trace end.
- M5, the share of red closes whose cause exists by trace end.

**Hypotheses, each pooled over the whole trace (not per cell), judged across worlds:**
- **H1, the lag.** A's M1 is at most 0.5 x BASE's M1 in at least 95% of worlds. Materiality, chosen a priori: the
  lag today is about 74 h at the median, so halving it is about a day and a half, the smallest change that moves a
  verdict back inside one working session's memory. A smaller cut is not worth a changed relay route.
- **H2, no added work.** A's M3 is at most 1.02 x BASE's M3 in at least 95% of worlds. 2% chosen a priori, as the
  noise of one re-drawn death.
- **H3, the cost, judged and not only reported.** A's M2 is at most 1.5 x BASE's M2 in at least 50% of worlds. If H3
  fails, A delays the cause and 1110's re-run materially; the recommendation then returns to step 3 with B and C
  weighed again, and A is not presented as is.
- **H4, against capacity.** A's M1 is at most D's M1 in at least 50% of worlds. If it fails, step 3 is restated with
  D in view.
- **H5, the plant must read RED.** PL's M5 is 0 while A's M5 is at least BASE's M5 in at least 95% of worlds. The gate
  fails if PL passes, or if A loses causes BASE would have had.

**Seeds:** fixed 946 and 20261120; fresh: the run day and hour as YYYYMMDDHH, passed with `--seed`, run once after
the fixed seeds. **Worlds:** 1,000 per arm per seed, chosen a priori: the standard error of a 95% share is then
under 0.7 points. Every run is counted in the results, red ones included. The results commit cites this section's
commit.

## 7. Step 4 — results (pre-registration 65a5b1a9, gate c346f8c8, every run counted)

Three runs, all with `--plant`, 1,000 worlds per arm, on the live record read 2026-11-20 ~15:30Z (325 trace jobs, a
pool of 95 finished runs, 23 deaths, death rate 0.195 per run, 10 stamped verify shares). Seeds 946 and 20261120
(fixed), then 2026112015 (fresh, the run's day and hour). All three: **FAIL**, the same way.

| Seed | H1 (A halves lag) | H2 (A adds <= 2% hours) | H3 (A cause latency <= 1.5x) | H4 (A lag <= D's) | H5 (A keeps causes; plant RED) |
|---|---|---|---|---|---|
| 946 | 0.0 FAIL | 1.0 pass | 0.994 pass | 0.0 FAIL | 0.0 FAIL; plant RED |
| 20261120 | 0.0 FAIL | 1.0 pass | 0.982 pass | 0.0 FAIL | 0.0 FAIL; plant RED |
| 2026112015 | 0.0 FAIL | 1.0 pass | 0.986 pass | 0.0 FAIL | 0.0 FAIL; plant RED |

Medians across worlds, seed 946 (the other two within 0.7 h on every lag):

| Arm | M1 lag h | M2 cause h | M3 slot-h | M4 open at end | M5 causes by end |
|---|---|---|---|---|---|
| BASE | 76.9 | 77.5 | 505.3 | 180 | 0.59 |
| A | 65.2 | 87.4 | 505.3 | 158 | 0.45 |
| D | 31.6 | 32.4 | 728.8 | 117 | 0.86 |
| PL (plant) | 27.8 | 162.1 | 477.1 | 111 | 0.00 |

**Calibration:** BASE reproduces the record it was drawn from. It spent 505 slot-hours against the 502 measured in
section 0, at a median lag of 77 h against the record's 74 h on finish day 11-20.

**Reading.**
- **A is not adopted.** It cuts the median lag by 15%, not the pre-registered half. The localisation jobs it frees
  from the close still queue for the same two slots, total work is unchanged (H2 holds exactly), and in a queue with
  no idle hour a freed slot is taken at once by the next job, often another close's localisation. A also loses
  causes: 45% of red closes have a cause by the end against BASE's 59% (H5). H3 passes only because BASE's cause
  latency is itself the whole lag.
- **This is the finding, under R3:** verdict first moves the verdict only when the queue has slack. Step 1 part D
  broke O3-fifo as "cuts the lag to a verdict, not the queue's length"; the simulation shows that under overload it
  hardly cuts the lag either. Step 2's SafeRevert arrangement is Google's, where culprit finding runs on capacity
  apart from the test cycle; it does not transfer to two shared slots, which is the scope limit section 3 named.
- **H4 fails decisively** (A's lag is below D's in no world): a third slot cuts the median lag to 32 h, the cause
  latency to 32 h and the open count to 117. It does that by doing more of the queued work (729 slot-hours against
  505), not by wasting less. The simulation assumes a third slot runs as fast as two. Step 1 part B's break (a),
  contention on this one machine, is NOT tested here; the record has no figure for it.
- **The plant** (PL, localisation dropped) reads RED on H5 in every world, as required. It also shows what
  localisation costs this queue: PL's lag of 28 h is the lag with that work gone. Dropping it would re-open ruling
  1110's re-run and the relay's causes, so it is not an option, but it bounds what any localisation saving could buy.

**What the pre-registration sends back.** H4's failure: "step 3 is restated with D in view." H1's failure: A is not
presented. So no ask goes to amos-assistant on this cycle. Provisional R-CL946-1 (adopt A) is WITHDRAWN before
it was sent. The next cycle starts at step 3 with D in view, and must also carry what this run did not measure:
D's contention on this machine (step 1's open break), and a D-plus-A combination. Any new or combined option is
broken on the stores in its own step-1 commit first, then re-registered and re-simulated.

**Agreement:** the three legs agree that the queue is overloaded and that most of its hours do not produce a
verdict a submitter can act on. They **disagree** on the remedy, and the disagreement is this cycle's result. The
research leg (SafeRevert) supports separating culprit finding from the verdict. Our stores and the simulation say
that separation buys about 15% when both share two saturated slots. What moves the lag on this record is capacity
or less work per close, and capacity's cost on this machine is unmeasured.

## 8. Step 1, part E (cycle 2) — D's contention, and D with A, broken alone on the stores

Cycle 2 opened 2026-11-20 at amos-assistant's word ("go ahead with the next cycle as you set it"), after section
7 sent step 3 back with D in view. Measured on the same record, read 2026-11-20 ~15:30Z (derived from data).

**D's open break (a): does a third concurrent close slow the others?** The record cannot say. Of the 92 runs since
2026-11-10 that finished with a verdict, 90 spent at least 80% of their time beside another run, and 2 spent at
most 20% (one CLOSED, 1.02 h, and one NOT_CLOSED, 1.83 h); the medians beside another are 1.76 h CLOSED (n 37) and
1.89 h NOT_CLOSED (n 53). Two runs alone is no comparison, and a run's length is driven by its cluster's selection,
not only by its neighbours. So the slowdown at two is unmeasured, and the slowdown at three cannot be read from the
past at all. **D's simulated gain (section 7: lag 77 h to 32 h) assumes no slowdown; it is an upper bound, not an
estimate.** Measuring it needs a trial (grade E: worth pre-registering as an experiment): a fixed set of closes run
at two and at three slots on the same commits, with each run's per-phase stamps (CL-878, CL-891) compared. Breaks
of such a trial: it spends slot-hours the backlog needs, and it shares the machine with the standing loops and the
sessions' own suites, whose load varies by hour.

**D with A (three slots, verdict first).** Section 7 shows why A bought little: no slack. A third slot adds slack
(D left 117 open at the end against BASE's 180), so A on top of D may return verdicts sooner, but it inherits D's
unmeasured contention, and A's own costs stand: a cause later than its verdict, two relays, and fewer causes by the
end if the queue stays overloaded (section 7, H5). Not testable honestly before D's contention is measured.

**Cycle 2 so far:** the step-1 reading now is that no queue rule moves the lag on this record without more capacity,
and the capacity's cost on this machine is the unmeasured figure every option depends on. Step 2 for cycle 2 (sources
on CPU contention in parallel test runs) and step 3 come next, in their own commits.

## 9. Step 2, cycle 2 — graded sources on contention between concurrent jobs on one machine

Fetched 2026-11-20 by a research leg, re-fetched by this session as raw text, and every quote below checked
verbatim (all found; markup such as emphasis dropped, whitespace normalised). **The gap first:** no source read
measures per-job wall time against the number of concurrent independent test or build jobs on one workstation,
and none covers a step from two jobs to three. Any slowdown factor for D is therefore unsourced as well as
unmeasured (section 8).

| Grade | Source | Depth | Bears on |
|---|---|---|---|
| A, single study (ICPE 2020; replication not checked) | Bulej et al., "Duet Benchmarking: Improving Measurement Accuracy in the Cloud", arXiv 2001.05811 | full text | trial design; co-run slowdown |
| B (unreviewed preprint; academic, sells nothing; the scale has no closer slot) | Ranjan et al., "The Cost of Downgrading Build Systems: A Case Study of Kubernetes", arXiv 2510.20041v1, 2025 | full text | contrary: diminishing returns |
| B (as above; venue unconfirmed) | Kalibera and Jones, "Quantifying Performance Changes with Effect Size Confidence Intervals", arXiv 2007.10899 | full text | trial analysis |
| B (as above; venue unconfirmed) | Leitner and Cito, "Patterns in the Chaos", arXiv 1411.2429 | full text | contrary: blocking by hour |
| B (Gunther sells capacity-planning books, training and USL tools) | Gunther, "A General Theory of Computational Scalability Based on Rational Functions", arXiv 0808.1431v2 | full text | fitting a curve |
| B (as above) | Gunther, "How to Quantify Scalability", perfdynamics.com | full text | fitting a curve |
| B (Microsoft sells Windows) | Microsoft Learn, "Dev Drive" | full text | Windows file-scan cost |
| C (measured anecdote; sells nothing) | Dawson, "24-core CPU and I can't move my mouse", 2017 | full text | contrary: more parallel processes on Windows |
| C (measured anecdote; sells nothing) | Szorc, "Surprisingly Slow", 2021 | full text | Windows per-process and per-file cost |

**NOT USED** (not read in full text): Candido et al. ASE 2017; Kalibera and Jones ISMM 2013; Laaber et al. EMSE
2019 (search summary only); Gunther et al., "Hadoop Superlinear Scalability" (403); Mytkowicz et al. ASPLOS 2009.

**At D's contention: our workload is the kind that contends on Windows.** A close is many short Python processes
and fresh worktree checkouts. Szorc: "On Windows, assume a new process will take 10-30ms to spawn", and of file
closes, "These calls were often taking 1-10+ milliseconds to complete", because the close callback "triggers
scanning of written data". Microsoft: "Antivirus filters, including both Microsoft Defender and 3rd-party
antivirus filters, are attached to a Dev Drive by default." Dawson, against the expectation that more parallel processes run faster: "adding
more cores to my workstation makes the UI less responsive. That is because Chrome's build system is smart enough to
spawn more processes if you have more cores", and of the serialised step, "more cores can't help with that".
Scope: these are per-operation costs and one large build, not a curve; they say a third close may slow the other
two, and do not say by how much.

**Contrary, diminishing returns.** Ranjan et al., one 16-core host: "the median build durations for Bazel are
60.40, 24.19, 13.00, 9.46, and 9.13 minutes" across rising parallelism, and "a parallelism setting of 32 is likely
to be excessive for both tools". Scope: parallelism inside one build, not independent jobs.

**Co-running slows each job, and is also the best way to measure.** Duet: "the same workloads take longer when
executed as A/A duet measurement" — two jobs together are each slower than alone — and co-running both arms means
"any external interference on the virtual machine impacts both workloads simultaneously", though it "can introduce
competition on the resources between the paired workloads". Scope: small cloud VMs; and our two arms are two
concurrency LEVELS, which cannot run at once, so the duet design does not apply directly.

**How small a trial can say anything.** Gunther's model is for "nonlinear statistical regression of performance
data", and beyond its peak "the throughput becomes retrograde"; his own page wants "a sparse set of load
measurements—at least half a dozen data points". A trial at two and three slots gives two points: a RATIO, not a
curve. Kalibera and Jones give that ratio's form: "We propose to construct a confidence interval for the ratio of
mean execution times", warning that "Such a wide interval would not be useful in practice, but this example has
used only very small repetition counts", and "We do not address paired comparisons in this work". Leitner and Cito,
contrary to blocking by hour: they were "not able to observe any strong indication that would support an impact of
the time of the day or the day of the week", in public clouds and over "a relatively short period of time"; our
host's load (standing loops, sessions' suites) is a different process, so blocking is kept as a precaution, not
dropped on their evidence.

## 10. Step 1, part F (cycle 2) — the store that could measure contention, and the trial option broken alone

Raised after section 9: a trial at three slots (D-trial). Broken on the stores before step 3, in its own commit.

**Can an existing store measure the slowdown instead of a trial?** `data/governance/test_durations.jsonl` (F139 /
CL-554; 5,521 rows, every pytest controller session's per-file seconds with a timestamp) was joined to the number of
close runs active at each row's time. Unpaired, a test file's time per test against its own median at no close
active reads 0.78 with one close active and 0.88 with two: faster under load, which is impossible as a causal
reading and is the era confounded with it (the rows with no close active are mostly from before the queue began on
2026-11-06, on older code and other machines' loads). Paired by file and commit, serial runs only, the store holds
1 group for one-versus-none, 12 for two-versus-one (ratio 0.96, 95% bootstrap 0.77 to 1.19) and 4 for two-versus-none
(2.90, 1.06 to 18.7): too few to read. **No store on this tree measures the slowdown.** Derived from data,
2026-11-20, seed 946 for the bootstrap.

**D-trial — raise `CLOSE_SLOTS` to 3 for a bounded, pre-registered period, and measure.** What it would read: the
same test file at the same commit inside close runs at three concurrent against two, from the durations store that
every close already writes, plus the queue's own finish rate and the deaths, all compared with the period before.
Breaks, measured or argued from the record: (a) it spends no extra slot-hours, since the third slot runs real
queued closes (115 wait), but if the slowdown is large it slows the other two closes for the trial's length; a
stopping rule must bound that; (b) pairs by file and commit will come only from closes pinned to the same commit at
once, and the tip moves often (section 1, O2: the tip moved between almost every pair of runs), so the pairs may stay
few; the trial must read the pairs it gets and say so, not pad them; (c) the load around it varies (standing loops,
sessions' suites) and the step-2 source on blocking by hour (Leitner and Cito) does not transfer, so the trial runs
in blocks and keeps its comparison inside them; (d) a two-level trial gives a ratio, not a curve (Gunther), so
it cannot say what a fourth slot would do; (e) `CLOSE_SLOTS = 2` was chosen by `scripts/mc_cl572_close_queue.py`'s
pre-registered rule at two gate slots, so the trial re-reads that choice and must name it; no ruling in the
settled list fixes the slot count. (f) A death during the trial must be read run by run, as section 2 did, to
separate contention from the hangs already on the record.

## 11. Step 3, cycle 2 — the options refined, and the recommendation

From cycle 1's results (section 7) and cycle 2's steps 1 and 2 (sections 8 to 10). Every option here was broken
alone on the stores first.

**Refined set offered.**
- **E = the D-trial.** `CLOSE_SLOTS` is 3 for a bounded, pre-registered period on the real backlog, measured
  against two, with a stopping rule and a read of each death. Section 10 sets out what it reads and its six breaks.
- **F = D adopted now**, unmeasured.
- **G = no change.** The queue stays at two slots; the standing reds are routed as they appear (section 7's C).

**Not offered.** A, D with A and O8, for the reasons in sections 7 and 8; they are re-read after E's figure exists.

**RECOMMENDATION: E.**

**Reason.**
- **Capacity is the only lever left.** Cycle 1 showed that no queue rule moves the lag on this record without more
  capacity: A's 15% against D's simulated cut from 77 h to 32 h.
- **Nobody knows the third slot's real cost.** That cut assumes no slowdown (section 8). The record cannot measure
  one (90 of 92 runs overlapped another), the durations store cannot either (1, 12 and 4 paired groups, section 10),
  and no source read gives a two-to-three figure (section 9). The sources say our workload is the contending kind on
  Windows (Szorc, Dawson, Microsoft).
- **Why not F:** it would take an unmeasured figure into a route every session's close depends on.
- **Why not G:** it leaves the backlog growing by about 20 a day (section 0).
- **Why E:** it buys the missing figure at little cost, because the third slot runs real queued closes, not test
  jobs. The pre-registration must also bound its harm with a stopping rule and a fixed length.

**What E changes, and what it must not.**
- **Changes:** the slot count, for the trial period only, then back to two unless the results are adopted.
- **Adds:** a concurrency tag, the number of runs active, recorded on each `started` row so the analysis can read it.
- **Must not move:** what a close proves, any verdict, rulings 1116, 1113, 1110 or 990, and the gate-slot count
  (`gate_slots`, separate from close slots; a third close whose T passes waits for a gate slot as today).

**What the pre-registration must fix before any change:**
- the trial's length, in closes and in days, whichever comes first;
- the stopping rule, on deaths and on the other closes' per-phase times;
- the analysis, as a ratio of mean per-test times with a confidence interval (Kalibera and Jones), paired by file
  and commit where pairs exist, and otherwise each run's phase time against the same cluster sizes at two slots;
- the threshold for adopting three. It is a new number and must state its basis.

**Is this an ask?** Yes. It changes the close queue every session uses, and it re-reads the slot count chosen by
CL-572's pre-registered rule. Provisional **R-CL946-2: run trial E as pre-registered.** It goes to amos-assistant
with this note once the pre-registration and its analysis gate are committed. This session does not change
`CLOSE_SLOTS` before the ruling.

## 12. Step 4, cycle 2 — pre-registration of trial E (committed alone, before its analysis gate exists)

**What runs only after R-CL946-2 is ruled yes:** a small build that writes `concurrent` (the number of runs active,
the new one included) on every `started` row of the close queue; then `CLOSE_SLOTS` set to 3 for the trial period;
then back to 2 when the trial ends, unless the adoption rule below says 3. Nothing of that is done before the ruling.

**Analysis gate:** `scripts/mc_cl946_slot_trial.py`, committed alone after this section. It reads the queue record,
the run outputs' phase stamps (CL-878, CL-891) and `data/governance/test_durations.jsonl`, and prints the verdict
below. Before the trial, it is proved on synthetic worlds only (plants below); those runs are the only results this
note can carry until the trial has run.

**The trial's length.** The trial runs until 40 runs have started at three concurrent, or for 4 days, whichever comes first.
- 40 is chosen a priori from Kalibera and Jones's starting count of "say 30" repetitions, plus a margin of 10 for
  deaths, which run at 0.195 per run on the record.
- 4 days is derived from data: cycle 1's simulated D finished about 15 to 20 closes a day, so 40 runs take about 2
  to 3 days; 4 caps a slow trial.

**The comparison period** is the 4 days before the trial starts, at two slots, read from the same stores. The
trial's runs are compared with that period, never with the whole record, so that era effects (section 10) stay
small.

**Primary measure:** the verify phase's hours per run (stamped since CL-878).
- It is the part of a close that every run performs.
- It is the most stable measure on the record: 0.13 to 1.29 h on the stamped runs.
- R is the ratio of the mean verify hours at three to the mean at two.
- R's 95% interval comes from a bootstrap of runs, 10,000 resamples, seed 946. This follows Kalibera and Jones's
  ratio-of-means form, unpaired, which their paper covers.
- **Secondary measure, reported but not decisive:** the per-test time ratio from the durations store, paired by file
  and commit, with the count of pairs stated however few there are.

**THE ADOPTION RULE (a new number; derived, not chosen).** Adopt three slots if and only if both of these hold:
1. The upper 95% bound of R is below 1.5. Basis: three slots finish more closes than two if and only if 3 / R > 2,
   that is R < 1.5. Requiring the UPPER bound below 1.5 means the gain is shown, not hoped for.
2. The trial's deaths per run, excluding `MACHINE_STOP` and the CL-899 command-line death, do not exceed the
   comparison period's rate by more than its own 95% upper bound (a binomial interval on the comparison runs).

Otherwise the slot count returns to two, and the result is recorded as the measured slowdown.

**THE STOPPING RULE (checked after every 10 trial runs, from the 10th).** Stop and return to two slots if either holds:
- the LOWER 95% bound of R is above 1.5, which means three is already shown worse than two;
- the deaths per trial run exceed twice the record's 0.195, i.e. 0.39. The 2x is chosen a priori: a doubled death
  rate costs more slot-hours than a third slot adds at R = 1.

**Plants that prove the gate before the trial** (synthetic worlds, seeds 946 and 20261120, 1,000 worlds each):
- RED: worlds with a true R of 1.8 and 40 runs a side, drawn from the stamped verify hours. The gate must read "do not
  adopt" in at least 95% of them.
- GREEN twin: worlds with a true R of 1.0. The gate must read "adopt" in at least 80% of them. The 80% is the trial's
  power, chosen a priori as the conventional figure.
- RED stop: worlds with a true R of 2.5. The stopping rule must fire by the 20th run in at least 95% of them.
- **If the GREEN twin's power is below 80% at 40 runs,** the gate prints the run count that reaches it, and the
  trial's length is restated in a new pre-registration before any ask. It is not quietly lengthened.

## 13. Step 4, cycle 2 — results of the gate's plants (pre-registration 6f9926cb, gate 5260bf91)

One run, `--plants`, seeds 946 and 20261120 (fixed), 1,000 worlds each, every run counted. Its pool was the record's
12 stamped verify-phase times, read 2026-11-20 ~~~16:30Z~~ *(corrected 2026-11-20 by A13: the run was at about 15:20Z, read from the shell's own `date -u` at 15:37Z just after; the earlier time was a guess)* (0.13 to 1.29 h). **PASS on both seeds.**

| Seed | RED (true R 1.8) adopted | GREEN (true R 1.0) adopted | RED-stop (true R 2.5) stopped by run 20 |
|---|---|---|---|
| 946 | 0.0% (needed at most 5%) | 91.1% (needed at least 80%) | 96.8% (needed at least 95%) |
| 20261120 | 0.0% | 92.4% | 97.3% |

**Reading.** At 40 runs a side, the gate rejects a three-slot setup that slows each run by 1.8x in every world. It
adopts one that does not slow them in 91 to 92% of worlds. It stops a trial that slows runs by 2.5x by the 20th
run in about 97% of worlds. The trial's pre-registered length therefore stands, and no restatement is needed.

**Limits, stated.**
1. The worlds are drawn from only 12 stamped verify times, a small pool (step 14's small-N item). The trial's own
   comparison period will hold its own runs, and the gate's power on those runs is not this figure.
2. Deaths were drawn at the same rate in both arms. So the plants test the slowdown rule, and the death rule only
   for false alarms.
3. These are synthetic worlds. The trial itself has not run, and it runs only after R-CL946-2 is ruled.

**Agreement (cycle 2):**
- **Where all three legs agree:** the only lever left is capacity, and its cost on this machine is unknown. Our stores
  cannot measure it (sections 8 and 10). The sources give no 2-to-3 figure, and say our workload is the contending
  kind (section 9). The simulation's 77 h to 32 h is an upper bound (section 7).
- **Where they disagree:** the SafeRevert literature points to separating culprit finding from the verdict. Our
  record makes that worth little at two saturated slots.
- **The measured trial is how the disagreement gets settled,** and the gate that will judge it is proved.

## 14. Trial E — running log (observations during the trial; not a step, and no rule changed)

**2026-11-22T20:10Z (A13), read by `research/measure_cl946_trial.py` and the live record:**
- **Progress:** 13 runs started three-wide, 7 of them timed. The comparison side has 14 timed runs.
- **Deaths:** 3 in the trial and 4 in the comparison. The trial's 3 in 13 is 0.23 per run, below the 0.39 stop.
- **R = 4.83, with a 95% interval of 1.07 to 20.98.** The stopping rule is checked from the 10th timed run, so it has
  not been read yet. Its lower bound would not fire at 1.07 even if read.

**OBSERVED HARM NOT IN THE PRE-REGISTRATION: the trial takes the nightly promotion's gate slots.** Reported by
amos-assistant from `data/governance/promotion_runs/2026-11-22.log` (20:00Z). Tonight's promotion attempt (pid 64864,
started ~04:00Z on 11-22) is past 16 h, waiting "for one of 4 slots". All four slots are held by two pids: 5388
(`mc_f102_averaged_trading.py`, `mc_f12_station.py`) and 69496 (`mc_f100_vault_readers.py`, `mc_cl460_label_drift.py`).
- **Who holds the slots:** the queue record shows both are trial closes started three-wide. F180-228 (pid 5388)
  started 2026-11-22T05:54:57Z, `concurrent: 3`. F38-226 (pid 69496) started 18:36:28Z, `concurrent: 3`. Both
  processes are alive.
- **What section 11 assumed:** a third close whose T passes waits for a gate slot as today, and on the record G almost
  never ran.
- **Why that was wrong here:** two closes passed T and each holds two gate slots. That starves the promotion, which
  shares the same four slots. The cost lands on the nightly, the one full-suite proof (ruling 1079), and no stopping
  rule reads it.
- **What this does to R:** the promotion's own gates and the closes ran beside each other since about 04:00Z. So the
  load around the trial's runs today includes a promotion the comparison period may not have had, and R's high point
  reading is not cleanly the third slot's cost. The verdict must say so.

**What is done about it now: nothing to the trial.** amos-assistant: "Don't change the trial before its own end", and
the pre-registered rules stand. This observation is recorded for the verdict and for Hussain's review of R-CL946-2.
The verdict will state the slot-hours the promotion waited during the trial, read from its logs.

## 15. Step 4, cycle 2 — trial E results (pre-registration 6f9926cb, gate 5260bf91, build b6ee4c6c): STOPPED, two slots stand

**The pre-registered act, done.** The trial ran three-wide from 2026-11-20T15:59:05Z.
- **The reading:** `research/measure_cl946_trial.py` (the gate's rules, unchanged) at 2026-11-24 ~10:47Z read 17
  three-wide starts and 11 timed runs, against 14 timed comparison runs (38 comparison runs in all, from 11-16T15:59Z).
- **The stopping rule fired at the 10-run checkpoint:** R = 7.52, 95% interval 2.34 to 29.42. The lower bound is above
  1.5.
- **Deaths:** 3 of 17 trial runs against 4 of 38 comparison runs, within the death rule.
- **The stop:** A13 ran `tools/close_queue.py trial-stop` at 2026-11-24T10:47:31Z, and the runner returned to two
  slots. *(Dated correction, 2026-11-24 by A13: the stop row's own text says "read ~10:55Z". The shell's `date -u`
  read 10:47:32Z just after it, so ~10:55Z was a guessed time. The row is append-only and stays as written.)*
- **Verdict by the adoption rule:** do not adopt; two slots stand.

**WHAT R MEASURED — and it is not the third slot's cost.** Read by splitting each timed run's verify phase into T and
G (the CL-891 stamps):
- **7 of the 11 trial runs passed T and ran G inside their verify phase,** for 7.4 to 39.5 h of G each (5 CLOSED and
  2 NOT_CLOSED).
- **Only 1 of the 14 comparison runs reached G** (one CLOSED, 15.3 h of verify).
- **So R compares mostly-G runs against mostly-T runs.** It measures the change in how many closes reached their
  gates, while three closes and the nightly promotion shared four gate slots (section 14). It does not measure how
  much a third concurrent close slows a close.
- **T alone, the part every close runs:** the trial's median is 0.33 h (n 11, 0.11 to 0.78 h). The comparison's T was
  stamped on only 1 run (0.58 h), because T was first stamped apart from G by CL-891 on 2026-11-20, so no T ratio can
  be read.
- **The pre-registration's error, named:** section 12 called the verify phase "the part of a close that every run
  performs". That is true of verify, and false of its length, which includes G whenever T passes. The skipped check
  was step 14's "small N per cell" and outcome mix: the comparison's outcome mix was never compared with the trial's.
  **The rule is not changed after the fact.** The stop stands as registered, and this paragraph says what its figure
  means.

**What the trial did show (derived from data, `data/governance/close_queue.jsonl` and `data/governance/promotion_acts.jsonl`
(evidence@8d753b66c899), and the promotion logs under `data/governance/promotion_runs/`, which are not a snapshot store):**
- **Three closes that pass T hold the gate slots.** Tonight's promotion waited for a slot: 51 waits logged on 11-22
  over an 18.2 h run, and 65 on 11-23 over 16.6 h. The 11-21 log has none. Close runs active averaged 3.0 through
  every one of those windows.
- **The promotion's own verdict moved on unchanged code.** Seq 15 (11-21) and seq 16 (11-22) ran the same commit and
  tree, be4a4175 and aeece20b, and read 58 and 69 new failures. Seq 17 (11-23), on 2b0dafe9, which is be4a4175 plus
  one research note (checked: one commit, one file), read 105. amos-assistant reports 56 stable across all three.
- **The record cannot say the trial caused that rise.** All three promotions ran inside the trial, at three closes
  active, so none is a control. The rise tracks the slot waits (0, 51, 65) across three nights. That is consistent
  with contention, but it is three points with no comparison night, and it proves nothing.

**The finding (R3).**
- **The trial answered "may we adopt three slots?": no.** Three-wide closes starve the gate slots the nightly
  promotion needs, and the promotion's verdict moved on unchanged code while they ran.
- **It did NOT answer "how much does a third close slow a close?".** Its measure mixed in G. A future trial must
  measure T (or a fixed selection) on both sides, and must count gate-slot waits as a harm with its own stopping rule.
- **CL-946's gap stays open:** the service rate is below the arrival rate. Capacity at the close layer contends at the
  gate layer.

## 16. The two-slot control nights after trial E (an observation, not a step; trial E's verdict is unchanged)

Read 2026-11-29 ~18:05Z, at amos-assistant's word ("append the control reading as section 16 ... with the trial E
verdict unchanged"). Read-only. Sources:
- **Wait lines:** the count of `waited for one of` lines in `data/governance/promotion_runs/2026-11-<dd>.log`.
- **New failures and code identity:** `data/governance/promotion_acts.jsonl`, each row's `event.new_failures`,
  `event.commit` and `event.tree`.
- **Close width:** the `concurrent` tag on close starts in `data/governance/close_queue.jsonl`.

All three are live stores in the live tree, not a snapshot, so the figures are true at the read time only.

| Night | Close slots | Commit / tree | Act seq | Wait lines | New failures |
|---|---|---|---|---|---|
| 11-21 | 3 (trial) | be4a4175 / aeece20b | 15 | 0 | 58 |
| 11-22 | 3 (trial) | be4a4175 / aeece20b | 16 | 51 | 69 |
| 11-23 | 3 (trial) | 2b0dafe9 / 860c50d9 | 17 | 65 | 105 |
| 11-24 | mixed | 2b0dafe9 / 860c50d9 | 18 | 16 | 66 |
| 11-25 | 2 | f1519d91 / 447cb870 | 19 | 7 | 65 |
| 11-26 | 2 | f1519d91 / 447cb870 | 20 | 49 | 73 |
| 11-27 | 2 | f1519d91 / 447cb870 | 21 | 22 | 81 |
| 11-28 | 2 | f1519d91 / 447cb870 | 22 | 10 | 72 |

- **11-24 is mixed.** Its slot holders were started from 03:31Z, and trial-stop came at 10:47:31Z, so it is counted
  on neither side.
- **Every close start from 11-24T10:48Z to 11-29 is tagged `concurrent` 2** (11 starts), so 11-25 to 11-28 are true
  two-slot nights.
- **Correction:** A13's resume note named 11-25's act as seq 18. It is seq 19, and seq 18 is 11-24.

**What the control nights show (derived from data, the stores above):**
- **New failures move on unchanged code without a third slot.** Four nights ran one commit and one tree, and new
  failures ranged from 65 to 81. That is a noise floor of about 16 between nights, with no change to the code and none
  to the close width.
- **Gate-slot waits still happen at two slots:** 7, 49, 22 and 10 wait lines. The mean of 22 is below the two trial
  peaks (51 and 65). One control night, 11-26 with 49, is close to them.
- **So section 15's reading of 105 on 11-23 is only weakly tied to the third slot.** It is 24 above the control
  range's top, on a different commit (one research note more, checked in section 15). Three trial nights against four
  control nights cannot separate the third slot from night-to-night variation in which gates run, and which hold a
  slot. This tells nothing new about the third slot's cost: section 15 said R does not measure it, and this says the
  promotion's count cannot either, at this N.

**For the next cycle:** gate-slot waits occur at two slots too, with a control spread of 7 to 49 wait lines a night.
A stop rule on waits must be set against that spread, not against zero. A rule that fires on any wait would fire on
every control night.

## 17. Step 1, part G (cycle 3) — where the closes' hours go now, and the T-only trial broken on materiality

**Four-step: step 1 of 4 (cycle 3).** Asked for by amos-assistant, 2026-11-29: "Start the new cycle as its own
four-step ask under F257 / CL-946: measure T alone, with gate-slot waits as a stop rule. Write the pre-registration
before any code, and put materiality on every clause." Why: "about 20 closes LATE, queued since 11-17/18 with zero
runs". Read-only, 2026-11-29 ~18:30Z, on the live stores. Each is named where it is used.

**The backlog now** (derived from data: `research/measure_cl946_close_backlog.py --since 2026-11-21` over
`data/governance/close_queue.jsonl`, 1,364 rows, newest 2026-11-29T18:03:09Z):
- **Open:** 110 closes. By submit day: 11-13 4, 11-17 4, 11-18 19, 11-19 35, 11-20 46, 11-26 1, 11-29 1.
- **Flow from 11-21 to 11-29:** arrivals 2, finishes 25 (1 to 5 a day).
- **What a finished run ended as:** 8 CLOSED, 7 NOT_CLOSED on others' reds only, 3 with an OWN red, 4 with no cause,
  3 DIED. Median run 16.0 h.
- **At that rate the queue takes about 40 days to drain** (110 open over about 2.8 finishes a day), even with no new
  arrivals.

**Where a close's hours go** (derived from data: `tools/close_phases.py --since 2026-11-21 --json`, 24 finished runs,
CL-891 stamps):

| Phase | Hours, sum | Share of verify |
|---|---|---|
| verify, in all | 467.6 | 1.00 |
| T (the tests) | 15.6 | 0.033 |
| G head | 127.6 | 0.27 |
| G base | 78.7 | 0.17 |
| G attribution (CL-441 re-runs along the fold) | 252.6 | 0.54 |

- **Per run:** the median T is 0.68 h (n 24), and the median G is 26.4 h (n 17). The median G attribution is 15.0 h
  (n 17).

**The gate slots are oversubscribed** (derived from data: `data/governance/gate_verdicts.jsonl`, rows `on` 11-21 to
11-29, by `source`):
- **Demand:** gates of the closes 376.8 h, attribution 272.7 h, and the nightly promotion (`release_gate`) 391.7 h.
  In all, 1,041 gate-hours.
- **Capacity:** about 840 slot-hours in the same window (4 gate slots over about 8.75 days, the 11-29 day partial).
- **So demand exceeds capacity by about a quarter,** which is why section 16 finds slot waits at two close slots too.
- **TIMEOUTs:** 410 of the 1,041 gate-hours ended in TIMEOUT (close 206.4, promotion 149.7, attribution 53.6). A
  TIMEOUT is not a verdict, and a gate that times out at the head and not at the base is attributed.
- **Standing reds:** 573 of the 649 close and attribution gate-hours (88%) were spent on a gate that was not GREEN in
  that day's promotion (955 close rows and 838 attribution rows). The promotion runs on its own commit, not on each
  close's head, so this is an association, not a proof that each close re-ran the tip's own red.

**Options, each broken alone on the stores:**

- **E2: a 3-slot trial measured on T alone, with gate-slot waits as a stop** (amos-assistant's ask). **BROKEN on
  materiality.**
  - (a) T is 3.3% of a close's verify hours. If a third slot left T entirely unchanged, the trial would show "no
    harm" on a phase that cannot move the lag. If it doubled T, a close would lose about 0.7 h out of a 26-h G.
    Neither result can decide anything, so the measure has no materiality threshold that could fire.
  - (b) A close's hours are G, and G draws on the gate-slot pool, which is already oversubscribed. A third close slot
    adds G demand to that pool; it adds no capacity. Trial E showed this (section 15: three closes held all four gate
    slots). Section 16 shows the pool is short even at two.
  - (c) A stop rule on waits would have to be set against the 2-slot spread of 7 to 49 wait lines a night (section
    16), so it could fire only on a large rise.
  - **Kept only as a bound:** E2 can say a third slot does not slow T. That is true, cheap and immaterial. **Not
    carried to step 3 as the cycle's subject.**
- **G1: attribution reads the same-day gate record before it re-runs.** This applies the head and base sides'
  existing reuse to the attribution side: a GREEN on the same closure digest the same day (1113, R-CL604-1; CL-592),
  and a non-GREEN on the same commit the same day (R-CL592-2). Today attribution writes the record and never reads it
  (`adaptive_apex/governance/handoff_check.py` `attribute_fold_gates`: "the attribution's runs are written to the
  gate-verdict record (write-only)").
  - **Measured:** of 885 attribution rows (272.7 h) from 11-21, 188 rows (58.9 h, 22%) had an earlier row the same
    day: 161 (50.1 h) a GREEN on the same closure digest, and 27 (8.9 h) a non-GREEN on the same commit. That is
    about 6.7 gate-hours a day, about 6% of gate demand.
  - **Breaks to test in step 2 and the gate:**
    - Attribution builds its export `with_artifacts=True` and carries history. Does the closure digest cover what
      that adds, or could a GREEN read from a close side be a different run?
    - Does a reused RED keep 990's per-commit reading intact? It reads the same commit's own verdict, so it should,
      but the code must show it.
  - **No settled ruling is re-opened** on its face: 1113 permits same-day GREEN reuse, and 1116 is untouched because
    every selected gate is still judged.
- **G2: a red the tip already carries is not re-attributed fold commit by fold commit.** 88% of the close gate-hours
  sit on gates that were not GREEN in that day's promotion.
  - **BREAK (a settled ruling):** 990 (R-CL441-1) says a gate read as the fold's regression is re-run per fold commit
    against its parent. A close that skipped attribution for a tip red would re-open 990 unless the gate is read as
    not the fold's regression before attribution, for example a red at the close's own base. That is already what
    `check_gates` does (`bad` keeps only gates failing at the head and NOT failing at the base).
  - **So the question for step 1, still open:** why are the gates the tip carries red at the head and not at the
    base? Candidates are a base older than the tip's breakage, a TIMEOUT on one side only, and a flaky gate. Measure
    this before G2 can be shaped: per attribution, its `attribution_of` verdict and the head and base verdict kinds,
    from the close run outputs under `data/governance/close_runs/`.
- **G3: a TIMEOUT is not read as a red that needs attribution.** 410 gate-hours ended in TIMEOUT.
  - **Hypothesis (grade E, not measured):** slot contention lengthens gates past their timeouts. The timeouts become
    head-side failures, the failures are attributed, and attribution adds load. That is a loop.
  - **Break:** the record has no slot-wait time per row, so it cannot separate a slow gate from a starved one. Step 1
    continues by reading each TIMEOUT's per-gate limit, and whether the same gate passes on an uncontended run.
  - **Any change to how a TIMEOUT is judged touches 1116** (every selected gate runs) only if it skips a gate. It does
    not, if it re-runs the gate rather than attributing it. That is to be argued in step 3.

**What this part changes:** the cycle's subject moves from close slots to gate-slot demand. In order of measured
hours: attribution 54% of verify, TIMEOUTs 39% of all gate-hours, and 88% of close gate-hours on tip-red gates. E2 is
dropped as the subject on materiality. **Step 1 is not finished.** G2's base-versus-head reading and G3's timeout
reading are each owed their own part before step 2.

## 18. Step 1, part H (cycle 3) — G2 read: why a gate is red at the head and not at the base

**Four-step: step 1 of 4 (cycle 3), part H.** Asked for by section 17 and by amos-assistant ("G2 re-opens 990, so
step 3 must name it as a ruling question, not fold it into a build"). Read-only, 2026-11-29. Source: each finished
run's output file under `data/governance/close_runs/` (the `G` line of the `HANDOFF CHECK` block and its `RED CAUSE`
rows), joined to `tools/close_phases.py --since 2026-11-21 --json`.

**Which runs attributed:** 17 of the 24 finished runs since 11-21 spent hours in G attribution.
- **6 CLOSED,** with 5.8 to 20.4 h of attribution each. In those runs attribution cleared every gate it ran on, so
  the close closed.
- **9 NOT_CLOSED,** with 7.4 to 37.8 h each.
- **2 DIED,** with 1.1 and 7.0 h.

**The gates still blocking after attribution in the 9 NOT_CLOSED runs (28 gates),** by head kind, base kind and
attribution verdict:

| At the head | At the base | Attribution | Gates |
|---|---|---|---|
| TIMEOUT | GREEN | UNATTRIBUTED | 8 |
| TIMEOUT | GREEN | FOLD | 6 |
| TIMEOUT | ABSENT (new in the fold) | UNATTRIBUTED | 5 |
| TIMEOUT | ABSENT | FOLD | 1 |
| RED | GREEN | FOLD | 3 |
| RED | ABSENT | UNATTRIBUTED | 3 |
| RED | GREEN | UNATTRIBUTED | 1 |
| RED | ABSENT | FOLD | 1 |

- **20 of the 28 (71%) are TIMEOUTs at the head, not reds.** 7 of those 20 were read FOLD, meaning a fold commit's
  pair went GREEN to TIMEOUT. One example is F132's `mc_f12_station.py` ("2d833e06 GREEN->TIMEOUT").
- **Each such gate's own RED CAUSE row reads ENV:** "timed out or errored, not a verdict on the code". 24 gate rows
  in these runs are labelled ENV this way, and 4 are labelled OWN.
- **A further 122 UNKNOWN rows in the same runs** are reds the localiser could not narrow, for example "57 commit(s)
  by A1, A10, ... select it". These are reds older than the fold or many-owner reds. They are not the attribution's
  subject, and none of them alone made a run NOT_CLOSED here.
- **Runs by label set:** ENV and UNKNOWN 6; no blocking label 4; ENV, OWN and UNKNOWN 3; ENV only 1. An ENV-only
  close is what 1110's one automatic re-run covers, and that re-run adds the same load again.

**G2 read.**
- **The case section 17 framed is mostly G3's.** Section 17 framed G2 as a gate the tip already carries, re-attributed
  in close after close. On the record, the gates red at the head and not at the base are mostly TIMEOUTs (20 of 28).
- **The reds proper, red at the head with a verdict, are 8 gates in 9 runs.** 4 of them were read FOLD, which is the
  case 990 exists for and must keep.
- **So G2 as a reds-only option has a ceiling of about 4 gates' attribution across 9 days.** Not measured in hours
  per gate here. It re-opens 990.
- **G2 is carried to step 3 only as a ruling question:** whether 990 applies to a TIMEOUT. It is not carried as a
  build. The material part, the timeouts, moves to G3 (part I).

## 19. Step 1, part I (cycle 3) — G3 read: the timeouts, and whether contention makes them

**Four-step: step 1 of 4 (cycle 3), part I.** Asked for by amos-assistant: "G3's loop hypothesis needs its own measure
in step 1 before it is offered as an option". Read-only, 2026-11-29. Sources:
- `data/governance/gate_verdicts.jsonl`, rows `on` 11-21 to 11-29.
- The 24 close run outputs (section 18), and `data/governance/promotion_runs/2026-11-21..28.log`.
- The measuring script, carried in full at the end of this section so the reading can be repeated (its scratch copy
  is not kept).

**The timeouts, split by whether the same inputs ever passed** (same gate and closure digest):

| TIMEOUT rows from 11-21 | Rows | Gate-hours |
|---|---|---|
| all | 643 | 409.7 |
| the same inputs went GREEN in another run | 204 | 183.7 |
| the same inputs never went GREEN | 439 | 226.1 |

- **204 timeouts (183.7 h) are not verdicts on the code.** The same inputs passed elsewhere: 103 in closes, 92 in the
  promotion, 9 in attribution.
  - On those inputs, the timeout ran a median 1.09 times the median GREEN time (lower quartile 1.06, n 204).
  - 145 of 260 GREEN rows on the gates that time out ran above 80% of that gate's timeout.
  - **So these gates pass close to their limit,** and a slowdown of about a tenth turns a GREEN into a TIMEOUT.
- **439 timeouts (226.1 h) never passed on those inputs.** They fall in two groups.
  - **(a) Five gates on declared budgets timed out under them:** `mc_f12_station` 18 times at ~9,428 s (47.1 h),
    `mc_f91_session_accountability` 32 at ~2,818 s (25.0 h), `mc_f100_vault_readers` 12 at ~7,342 s (24.3 h),
    `mc_hunt_by_shape` 15 at ~5,172 s (21.5 h), and `mc_f102_averaged_trading` 4 at ~13,007 s (14.5 h). That is
    132.4 h in all, each at its own `GATE_BUDGETS_S` entry (`adaptive_apex/governance/release_gates.py` lines 233 to
    246).
    - `release_gates.py` says of these budgets: "the first TIMEOUT under a three-times budget re-opens CL-423".
    - The register's CL-423 Status cell reads "~~OPEN~~ FIXED 2026-11-04".
    - No open row names these timeouts.
    - **That contradiction between two owners is the finding (R4 (a)), and it is logged as CL-990** (2026-11-29,
      F118-RELEASE-GATE-CLEARING, owner A7, needs a ruling: no).
  - **(b) Gates on the 900 s default that never finish:** for example `mc_cl594_cl605_tree_lifecycle` and
    `mc_cl607_heavy_gates`, 46 runs each at ~903 s. 17 gates never went GREEN at all from 11-21, for 75.0 h.
    - Several of them are already owned (CL-958, CL-588, CL-689 are named in the RED CAUSE rows of section 18). Others
      read "NO fault row names it". **Routing those belongs to the standing-reds route (F74's), not to this cycle.**

**Does contention make the timeouts? The loop hypothesis, measured as far as the record allows.**
- **The proxy the record has:** a gate-slot WAIT before a gate starts. It is logged only for budgeted gates, which
  take the cross-session slots.
- **The rates:**
  - Across all 6,246 gate results in the 32 files, gates that waited timed out at 14.5% (47 of 325). Gates that did
    not wait timed out at 9.5% (563 of 5,921).
  - Within the 25 gates seen both ways, the waited rate is 14.5% (47 of 325) and the no-wait rate 21.9% (113 of 517):
    **the reverse of the hypothesis.**
- **So the proxy does not support the loop.**
  - A wait at the start says the pool was full at that moment. It does not say how loaded the machine was while the
    gate ran.
  - The record carries no per-row CPU load or concurrent-gate count.
- **The loop stays grade E (unmeasured).** The record shows the fragility it needs (GREEN runs near the limit) but not
  the contention it claims.
- **Prior evidence on the record, grade D, in the code:** `release_gates.py` lines 147 to 149 say five gates "that
  timed out on the same dry-run ran alone well under 900 s ... their TIMEOUT was load". That is load as a cause for
  some timeouts, measured on one day, solo against loaded.

**G3 refined for step 2 (each still to be broken by sources and in step 3):**
- **G3a (fragility): a TIMEOUT on inputs that went GREEN the same day is read as that GREEN.** This is G1's reuse,
  extended from attribution to the head and base sides for the TIMEOUT case. It is ceilinged at 183.7 h over 9 days,
  and only rows where the GREEN came first can be read. Today the head and base sides already read a same-day GREEN
  before running (CL-592), so the remainder is ordering: the GREEN landed after the TIMEOUT run began.
  - **Break:** this re-orders nothing that already ran. Its real reach needs replaying the rows in order. That is
    for the gate (step 4), not asserted here.
- **G3b (budgets that no longer hold): routed, not built here.** It is CL-990's mechanism, owned by F118 (A7). The
  132.4 h ceiling is the largest single block, and its route is CL-423's own rule: measure alone, re-budget or fix,
  under addenda 950 and 984. **Any budget change is a ruled number (984), so it is a ruling question for step 3,**
  not a build of CL-946's.
- **G3c (the loop): not offered as an option.** It is unmeasured, and the one proxy reads against it.

**Step 1 for cycle 3 is complete with parts G, H and I.** The options going to step 2:
- G1, attribution reads the same-day record.
- G3a, a same-day GREEN covers a TIMEOUT on the same inputs.
- The two routings, named as ruling questions for step 3:
  - G2, whether 990 applies to a TIMEOUT.
  - G3b, CL-990 under F118.

**The measuring script (`waits_vs_timeouts.py`, run with the `close_phases --json` dump as its argument):**

```
import re,json,collections,os,sys
ph=json.load(open(sys.argv[1]))
files=[r['output'] for r in ph['runs'] if os.path.exists(r['output'])]
P=os.path.join(r'C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod\data\governance','promotion_runs')
files+=[os.path.join(P,'2026-11-%d.log'%d) for d in range(21,29)]
wait=re.compile(r'gate-slot WAIT (scripts/\S+\.py): (\d+) s waited')
res=re.compile(r'^\s+gate (scripts/\S+\.py): (GREEN|RED|TIMEOUT|ERROR)\S* rc \S+ in ([\d.]+) s')
tab=collections.Counter(); gb=collections.defaultdict(collections.Counter)
for f in files:
    w={}
    for l in open(f,encoding='utf-8',errors='replace'):
        m=wait.search(l)
        if m: w[m.group(1)]=max(w.get(m.group(1),0),int(m.group(2))); continue
        m=res.match(l)
        if m:
            g,v,s=m.groups(); k='waited' if w.pop(g,0)>0 else 'no wait'
            tab[(k,v)]+=1; gb[g][(k,v)]+=1
for k in ('no wait','waited'):
    n=sum(v for (a,b),v in tab.items() if a==k); t=tab[(k,'TIMEOUT')]
    print(k,'n',n,'TIMEOUT',t,round(t/n,3) if n else None,{b:v for (a,b),v in tab.items() if a==k})
wa=wn=tw=tn=ng=0
for g,c in gb.items():
    nw=sum(v for (a,b),v in c.items() if a=='waited'); nn=sum(v for (a,b),v in c.items() if a=='no wait')
    if nw and nn: ng+=1; wa+=nw; wn+=nn; tw+=c[('waited','TIMEOUT')]; tn+=c[('no wait','TIMEOUT')]
print('gates seen both ways',ng,'waited rate',round(tw/wa,3),tw,'/',wa,'no-wait rate',round(tn/wn,3),tn,'/',wn)
```

## 20. Step 2 (cycle 3) — graded sources on verdict reuse, timeouts and culprit finding under flakiness

**Four-step: step 2 of 4 (cycle 3).**
- **How the sources were found and read:** by a research leg on 2026-11-29. Every quote below was then checked a
  second time, against the page text by a separate fetch.
- **The check:** 19 of 19 load-bearing quotes were FOUND verbatim. Where a sentence exceeds the fetch tool's
  125-character limit, the fragment is quoted and the rest is described, never quoted.
- **Not used (no full text read):** Luo et al. 2014 (FSE), Parry et al. 2021 (TOSEM survey) and Memon et al. 2017
  (ICSE-SEIP) came back as unreadable PDFs. The body of Micco's 2016 Google Testing Blog post did not render. Lam et
  al. 2019 and 2020, and Silva et al. 2020 (Shaker), were not read.
- **Grades:** A/B/C/E (addendum 411). "A, partly" means peer-reviewed but from a single site with no replication
  found.

| Grade | Source | Used for |
|---|---|---|
| A, partly | Henderson, Dorward, Nickell, Johnston, Kondareddy, "Flake Aware Culprit Finding", ICST 2023 Industry Track (Google), hackthology.com/flake-aware-culprit-finding.html | culprit finding spent on flakes; contention timeouts named |
| A, partly | Berndt, Baltes, Bach, "Taming Timeout Flakiness: An Empirical Study of SAP HANA", ICSE-SEIP 2024, arxiv.org/html/2402.05223v3 | timeouts as the main flake; flakes near the limit; real hangs |
| A, partly | Shi, Zhao, Marinov, "Understanding and Improving Regression Test Selection in Continuous Integration", ISSRE 2019, par.nsf.gov/biblio/10175678 | what a dependency key misses |
| A, partly (qualitative, interviews) | Habchi, Haben, Papadakis, Cordy, Le Traon, "A Qualitative Study on the Sources, Impacts, and Mitigation Strategies of Flaky Tests", arXiv:2112.04919 | the contrary source: discounting flakes hides defects |
| A, partly | Gruber, Lukasczyk, Kroiß, Fraser, "An Empirical Study of Flaky Tests in Python", arXiv:2101.09077 | reruns needed to confirm a flake (paraphrase only, not quoted) |
| B | Bazel documentation: "Remote Caching", "Test Encyclopedia", "User Manual" (`--cache_test_results`), bazel.build. Specifications by the tool's maintainer (Google, which also sells remote build execution through Google Cloud). They describe behaviour and measure nothing. | the conditions for sound reuse; a killed run is not a pass |
| E | Silva et al., "The Effects of Computational Resources on Flaky Tests", arXiv:2310.12132, an unrefereed preprint as read | resource-affected flakes (no timeout share read) |
| C | reader comments on Google Testing Blog posts of 2016-05-27 and 2017-04-17 | not leaned on |

**At each break, with the quotes:**

- **G1 (attribution reads the same-day record): the condition for soundness.**
  - Bazel: "If your build is reproducible, the outputs from one machine can be safely reused on another machine". "If
    tests are not properly hermetic then they do not give historically reproducible results."
  - Against it, Bazel's Known issues: "two users with different compilers installed will wrongly share cache hits"
    "because the outputs are different but they have the same action hash".
  - Shi et al. found the unsafety of a dependency key in what the key leaves out: "Thus, Ekstazi has a relatively high
    risk to miss selecting a test affected by non-source-code changes." They also report that "almost all the test
    failures (38 out of 39) from RetestAll that any RTS technique missed are undesirable", and the sentence goes on to
    call them flaky failures.
  - **Reconciled with the code:** our record already answers those hazards for the head and base sides
    (`adaptive_apex/governance/gate_verdicts.py`, module docstring):
    - a gate that declares live state is never read ("its verdict is a function of files outside the commit, so the
      key would lie");
    - a gate that reads the clock or names a live store carries the run date in its key (R-CL592-1);
    - a verdict past its bound is never read;
    - "a TIMEOUT or ERROR is never read (load, not code)".
  - **So G1 needs no new reuse rule.** It needs attribution to call the same `GV.split` the head and base sides call.
    The open break is the one Bazel names: attribution builds its export `with_artifacts=True`. The gate must show
    that the closure key covers what that adds, or that the declared-state exclusion removes every gate that reads it.
- **G1 against Bazel's default (failures are re-run).** Bazel's default re-runs a test "only" on listed conditions,
  and one of them is that "the test failed". It caches only passes.
  - **Reconciled:** R-CL592-2 already reads a RED, but only a base-side RED on the same base commit and closure key.
    G1's RED reuse at a fold commit is wider than that ruling and wider than Bazel's default.
  - **So G1 is split.** G1-green (read a same-day GREEN by closure key) is inside 1113 and R-CL592-1. G1-red (read a
    same-day RED at the same commit) is a ruling question that extends R-CL592-2. Its ceiling is 27 rows and 8.9 h
    (section 17), which is small.
- **G3a (a same-day GREEN covers a TIMEOUT on the same inputs): broken as worded.**
  - Bazel's runner rule: "The runner must not report the test as passing after sending a signal to the test process
    or any children thereof."
  - SAP HANA: "Blocked tests can occur for various reasons, e.g., deadlocks, asynchronous calls to unresponsive
    systems". So some timeouts are real hangs.
  - Habchi et al., a practitioner (P1): "People ignore the flaky test results because it is just a flake, except it
    is an actual problem in a product". And: "with reruns, you do not understand the issue and you can ignore actual
    problems".
  - **So a TIMEOUT that already ran is not overwritten by another run's GREEN.** G3a as worded is dropped.
- **G3a' (raised here): a TIMEOUT whose inputs have a same-day GREEN is RE-RUN once at the head before it is
  attributed.**
  - SAP HANA measured timeouts as the main flake in its suite: "Test timeouts account for 70% of flaky test failures."
    It also found them where we found ours: "When the test's average execution time approached the configured timeout
    value, the test began to show flaky results." That matches section 19's 1.09 times.
  - Google's culprit finder spent much of its searching on flakes: "Approximately 60% of the items had a culprit
    version and 40% did not (as these were caused by a flaky failure)." It names our cause: "resource exhaustion due
    to a noisy neighbor resulting in a test exceeding its time limit". And it names the limit: "a production culprit
    finder cannot know a priori if a breakage was caused by a flake."
  - On reruns as a fix: "when using k-reruns to deflake the search accuracy plateaus while build cost continues to
    increase linearly". So one bounded re-run, not k.
  - SAP's own practice: "SAP applies an industry standard approach here, where failing tests are re-executed three
    times."
  - **Its cost:** one gate run at the head, against attribution's two runs per fold commit.
  - **What it keeps:** a TIMEOUT that times out again is still a TIMEOUT and still FAILS (CL-423: "a TIMEOUT still
    FAILS"), and it is attributed as today.
  - **What it does not do:** it never reads another run's GREEN in place of the re-run, so Bazel's runner rule holds.
  - **Against it:** a re-run that passes hides a gate that times out intermittently on a real hang. Habchi's P1 is that
    risk. Mitigation to test: the re-run's pass is recorded as a FLAKY-like row, not silently. Bazel's own third status
    is "A test that initially fails but eventually succeeds is reported as `FLAKY`".
  - **A cost-only source:** SAP: "Therefore, the additional test execution costs caused by flaky tests scale linearly
    with the test failure rate".
- **The contention loop (G3c), for the record:** Google names noisy-neighbour timeouts as a cause, and SAP notes
  higher production load would raise flakiness. Neither measures contention between concurrent jobs. The Silva
  preprint (grade E) caps resources rather than sharing them. **No source measures our case:** long simulation gates,
  4 shared slots, demand about 1.25 times capacity. G3c stays unoffered.

**Reconciliation of the three legs** (code, record and rulings, and research):
- **Code:** `gate_verdicts.py` already says a TIMEOUT is "load, not code" and never reads one.
- **Rulings:** CL-423 (addenda 950 and 984) rule that a TIMEOUT FAILS. 990 rules that a gate read as the fold's
  regression is attributed per commit.
- **Research:** timeouts near the limit are mostly flakes, but some are hangs.
- **The disagreement, and why:**
  - **The cause is an unbuilt intent:** the record learned "load, not code" in CL-592, and the attribution path never
    did. So a TIMEOUT is treated as load when the record is read and as code when a close attributes it.
  - **G3a' closes that gap without re-opening either ruling.** A TIMEOUT that re-times-out still FAILS (CL-423) and is
    still attributed (990). Only a TIMEOUT that passes on its one re-run is not read as the fold's regression.
  - **Whether that reading is inside 990 or an amendment of it is the ruling question G2 already carries,** and step 3
    must ask it as one.

## 21. Step 1, part J (cycle 3) — G3a' broken alone on the stores (raised in step 2)

**Four-step: step 1 of 4 (cycle 3), part J.** Section 20 raised G3a' after step 1 had closed. By the ruled method,
an option raised later is broken on the stores in its own step-1 commit before step 3. Read-only, 2026-11-29.
Source: `data/governance/gate_verdicts.jsonl`, rows `on` 11-21 to 11-29, grouped by gate and closure digest in
record order.

**G3a': re-run once at the head a TIMEOUT whose inputs have a same-day GREEN, before attributing it.**
- **What a re-run would see (derived from data).**
  - After a TIMEOUT, the next run on the same inputs, from any source, was TIMEOUT 403 times, GREEN 41 and RED 4
    (n 448). The same day only: TIMEOUT 181, GREEN 23, RED 2.
  - **So a TIMEOUT on these gates is mostly persistent.** About 9 in 10 re-runs time out again.
  - On the trigger subset (a GREEN earlier the same day on the same inputs), the next run was GREEN 7 times and
    TIMEOUT 13 times (n 20).
- **Reach.** Of 193 close head-side TIMEOUT rows, 5 (8.2 h) had a GREEN earlier the same day on the same inputs.
  Attribution spent 114.3 h on gates with a same-day close head TIMEOUT. The trigger covers almost none of it.
- **Broken on materiality.** At most 5 head TIMEOUTs in 9 days qualify, and about 7 in 20 of those would pass a
  re-run. Each re-run costs a full timeout (900 s to 13,000 s).
- **Dropping the same-day-GREEN trigger does not save it.** A re-run of every head TIMEOUT passes about 9% of the
  time, at the cost of one more full timeout each. That adds gate-hours to an oversubscribed pool and removes little
  attribution.
- **G3a' is dropped.**

**What this changes in section 20's reading.**
- Section 19's 204 "inputs that went GREEN elsewhere" rows are real: the code did not decide those timeouts. But the
  GREEN was mostly on another day or another run. **On a given day the same inputs mostly time out again.**
- The SAP HANA reading (timeouts are mostly flakes) does not transfer to the per-day picture here. Our timeouts are
  mostly persistent at the current budgets and load. This is the scope limit section 20 named: "No source measures our
  case".
- **So the material lever on timeouts is the budgets and the standing timeouts themselves, not re-running them.**
  - CL-990 (F118): 132.4 h on five budgeted gates.
  - The default-budget gates that never finish (section 19 (b), 75.0 h): the standing-reds route.
  - Both are routings and ruling questions for step 3, not CL-946 builds.

**Options into step 3:**
- G1-green (attribution reads a same-day GREEN by closure key; ceiling 50.1 h over 9 days).
- G1-red (a ruling question; 8.9 h).
- G2 (a ruling question: does 990 apply to a TIMEOUT).
- The two timeout routings (CL-990; the standing default-budget timeouts).

## 22. Step 3 (cycle 3) — the options refined, and the recommendation

**Four-step: step 3 of 4 (cycle 3).**
- **Built on:** step 1 parts G to J (sections 17, 18, 19 and 21) and step 2 (section 20).
- **The gap (R3):** the close queue's service rate is below its arrival rate because the four gate slots are
  oversubscribed: 1,041 gate-hours demanded against about 840 in 11-21 to 11-29.
- **What the system does today in its absence:** every close spends its hours in G. Attribution is 54% of verify,
  and TIMEOUTs are 39% of all gate-hours. So about 110 closes wait about 40 days.
- **No option changes how many closes run** (E2 was dropped in section 17).

**Section 20's open break on G1, closed on the code.**
- Attribution builds its export with `with_artifacts=True` (`adaptive_apex/governance/handoff_check.py` line 1865).
- The head and base sides build theirs the same way (line 1953, inside `run_fold_gates`).
- **So the rows G1-green would read were written from exports identical in kind to the ones attribution builds.** The
  closure key that already governs the sides' reuse governs attribution's equally.
- The live-state exclusion and the run-date key (R-CL592-1) apply unchanged.

| Option | What it does | Ceiling, 11-21..29 (derived from data) | Route |
|---|---|---|---|
| **K1** | CL-990: CL-423's re-open rule gets a mechanism, and the five budgeted gates that time out under budget are re-measured and re-budgeted or fixed (addendum 984's rule) | 132.4 gate-h | F118 (A7). A budget is a ruled number (984), so a re-budget is a ruling question, but measuring needs none (CL-423's own cell) |
| **K2** | the default-budget gates that never finish (17 gates, e.g. `mc_cl594_cl605_tree_lifecycle`, `mc_cl607_heavy_gates`) are owned and fixed or budgeted | 75.0 gate-h | the standing-reds route (F74). Some are already owned (CL-958, CL-588, CL-689 in section 18's RED CAUSE rows) |
| **H** | G1-green: attribution calls the record's existing `GV.split` before each side of each pair, and a same-day GREEN by closure key is read instead of re-run | 50.1 gate-h (161 rows) | CL-946 (F257). 990 is the ruling question it touches (below) |
| **I** | G1-red: attribution also reads a same-day non-GREEN at the same commit | 8.9 gate-h (27 rows) | extends R-CL592-2. A ruling question |
| **J** | G2: 990 does not apply to a TIMEOUT, so a head TIMEOUT green at base FAILS without attribution | at most 114.3 attribution-h on gates with a same-day head TIMEOUT | re-opens or amends 990. A ruling question |

**Each option broken (step 14's checklist):**
- **K1.**
  - **Breaks:** none against the record. A settled ruling it re-opens: no. CL-423's own rule asks for it, and it
    measures before any budget moves.
  - **The cost difference:** re-measuring five gates alone takes about 9 to 36 gate-hours once (their recorded solo
    times, tripled for budgets), against 132.4 h over 9 days.
- **K2.**
  - **A module it duplicates:** F74 exists for this. It is a routing.
- **H.**
  - **Reused holdout and hindsight labels:** none. It reads only rows written before it runs.
  - **Small N:** the ceiling counts 161 rows. The real reach depends on order (a GREEN must land before the pair
    runs), so the gate must replay in record order.
  - **A settled ruling it re-opens:** 990 says a gate read as the fold's regression is "re-run per fold commit
    against its parent".
    - Reading a same-day GREEN of the same bytes under the same key is the evidence a re-run would give, by the rule
      CL-592 already applies to the sides (1113).
    - Whether 990's "re-run" admits that reading is a question to state, not to assume. **So H is PROVISIONAL R-CL946-3,
      self-resolved with its break-test** (addendum 718), and it goes to amos-assistant with the recommendation.
  - **Cost:** about 6% of gate capacity. That is material at an oversubscription of about 25%, not decisive alone.
- **I.** 8.9 h is under 1% of demand. It extends a ruling for a small gain. **Not asked now.**
- **J.**
  - **Unmeasured:** whether attribution of a TIMEOUT is what lets some closes close. The 6 CLOSED runs spent 5.8 to
    20.4 h in attribution and ended with nothing blocking (section 18). Whether those cleared gates were TIMEOUTs was
    not read. If they were, J would turn closes that close today into NOT_CLOSED runs and 1110 re-runs, and that adds
    load.
  - **So J is not recommended, and it is not asked until that is read.** It is named as the open ruling question
    amos-assistant asked for, not folded into a build.

**RECOMMENDATION.**
1. **Route K1 first.** It is CL-990, logged today: the largest single block, 132.4 gate-hours in 9 days, with no
   ruling needed to measure. It belongs to F118 (A7).
2. **Route K2 to F74.** 75.0 h.
3. **Build H under F257 as CL-946's own mechanism, PROVISIONAL R-CL946-3.**
   - What H does that no check requires (R3): it removes a write-only seam. Attribution writes the gate record and
     never reads it, so the same bytes are run again the same day.
   - Its pre-registration and analysis gate come first: a replay of the record in order, with no recorded RED hidden.
   - Materiality is set in the pre-registration with its basis.
4. **Hold I and J.** J's question is stated above with the reading it needs first.

**What the recommendation does not claim:**
- K1, K2 and H together reach at most about 257 of 1,041 gate-hours (about 25%). That is near the oversubscription,
  not past it with margin.
- Each figure is a ceiling read from 9 days. None is a measured saving.
- The promotion's own 391.7 h is untouched by every option here, by 1079 (the nightly promotion is the one full-suite
  proof).

## 23. Step 4 (cycle 3) — pre-registration of H (committed alone, before its analysis gate exists)

**Four-step: step 4 of 4 (cycle 3), the pre-registration.**
- **What it fixes:** what the analysis gate `scripts/mc_cl946_attribution_reuse.py` will read, compute and decide.
- **Why it is committed now:** before that script is written or run, and before any change to
  `adaptive_apex/governance/handoff_check.py`.
- **The proposal (H, section 22):** `attribute_fold_gates` consults the gate-verdict record before each side of each
  pair, and reads a usable same-day GREEN instead of running the gate.
- **PROVISIONAL R-CL946-3.**

**The rule H applies, imported and not copied.** `adaptive_apex/governance/gate_verdicts.py` `find_closure(rows,
gate, digest, date, on, side, commit, python)`, unchanged, called with:
- **`side="head"` for both sides of a pair.** The head bound is the tighter one, and with `side="head"` a failing row
  is never returned. So H reads GREENs only (option I stays out).
- **The pair row's own `closure_digest`, `date`, `on` and `python`.**
- **Only the rows that precede the pair row in record order.**

A gate that the commit's `scripts/gate_state_manifest.json` declares as live state is never read, as in `GV.split`.
The manifest is read at each row's commit with `git show <commit>:scripts/gate_state_manifest.json`, and where it
cannot be read, the gate is treated as declared.

**Data, fixed now.**
- **Windows:**
  - **HOLD-OUT:** rows with `on` from 2026-11-10 to 2026-11-20. This is before every figure of cycle 3, which were all
    read on 11-21 onward, and after the closure digest began on 11-09 (CL-592).
  - **IN-SAMPLE:** rows with `on` from 2026-11-21 to 2026-11-29.
- **The record:** `data/governance/gate_verdicts.jsonl`, read once. Its byte length and sha256 are printed, and only
  rows up to the last row with `on` 2026-11-29 count.
- **The replayed rows are those with `source` "attribution".** For each one, every earlier row of any source is
  visible to `find_closure`, because the record already holds promotion and close rows and `GV.read` reads all rows.

**Metrics, for each window.**
- **M1, gate-hours saved a day:** the summed `seconds` of the attribution rows for which H returns a GREEN, divided by
  the number of calendar days in the window.
- **M2, hidden REDs:** the count of attribution rows for which H returns a GREEN while the row's own verdict is RED.
  Each is listed with its gate, commit and the GREEN row it would have read.
- **M3, reported, not decided on:** the same count where the row's own verdict is TIMEOUT or ERROR. These are
  load-not-code by the record's own rule ("a TIMEOUT or ERROR is never read (load, not code)").
- **M4, reported:** the share of section 17's ceiling (161 rows, 50.1 h in-sample) that record order lets H reach.
- **A day-block bootstrap of M1** (resampling whole days, 10,000 draws), with seeds 946 and 20261129 plus one fresh
  seed of the form YYYYMMDDHH taken at the run. The 95% interval is reported.

**The adoption rule, all clauses fixed now.**
- **ADOPT H iff all three hold:**
  - (a) M2 = 0 in both windows;
  - (b) M1 >= 3.0 gate-hours a day in the HOLD-OUT window;
  - (c) M1 >= 3.0 gate-hours a day in the IN-SAMPLE window.
- **Otherwise do not adopt.**
- **Basis for 3.0 h a day (chosen a priori):**
  - The pool's capacity is about 96 slot-hours a day: 4 slots for 24 h, which is section 17's 840 over 8.75 days.
    Its oversubscription is about 24 h a day (25%).
  - H's in-sample ceiling is 5.6 h a day.
  - 3.0 h a day is just over half that ceiling and about an eighth of the oversubscription. Below that, record order
    eats most of H's reach, and the code and its seam are not worth their maintenance against K1 and K2.
- **Materiality of clause (a):** a single hidden RED means H would have closed a fold on a GREEN where the same day's
  run of the same bytes said RED. That is the failure 990 exists to prevent. One is enough, and the threshold is zero
  by design, not by measurement.
- **The bootstrap interval decides nothing.** It is reported so the decision's spread is visible.

**Plants: synthetic records, RED-plant and GREEN-twin, run first. The gate's figures are not read unless every plant
behaves.**
- **P1 (order):** a GREEN written after the attribution row on the same key is not read, so M1 counts 0.
- **P2 (key):** a GREEN on a different closure digest, or a different `date` or `python`, is not read.
- **P3 (live state):** a GREEN for a gate declared in the manifest is not read.
- **P4 (day):** a GREEN from an earlier day is not read. `find_closure` alone allows up to `MAX_AGE_DAYS["head"]`
  (2 days at this commit). The module's `CROSS_DAY_REUSE` (False, R-CL604-1, addendum 1113: "a gate's GREEN is
  reused only on the day it was earned") is applied on top: where it reads False, the GREEN's `on` must equal the
  pair row's `on`. The gate prints both values and applies them as found.
  - **Disclosed:** CL-604's own replay found "2 in 390" hidden reds for same-day reuse on the sides, and Hussain
    accepted that for the sides. H's clause (a) is stricter than that ruling (zero), by choice, because amos-assistant
    relayed "your replay must show no recorded RED hidden".
- **P5 (hidden RED):** an attribution row whose own verdict is RED, preceded by a usable same-day GREEN on the same
  key, is counted in M2. Its twin, with the row's verdict GREEN, is not.
- **P6 (cancel):** a GREEN followed by a TIMEOUT on the same key, before the attribution row, is not read. This is
  `find_closure`'s "the newest matching row decides".
- **The twin of each plant is the healthy case,** a usable same-day earlier GREEN on the same key, and it is read.
- **Plant power:** every plant must give its expected outcome in 100% of its cases. Plants are deterministic, so one
  failure stops the gate.

**What is not changed by the results.** The windows, metrics, threshold and plants above stand as written. A result
that suggests a different threshold is recorded as a finding for a new pre-registration and is not applied to this
one.

**After the gate.**
- **If ADOPT:** build H in `handoff_check.attribute_fold_gates` with a RED plant and a GREEN twin test first, under a
  provisional claim on F257, then an addendum marked PROVISIONAL R-CL946-3 and a report to amos-assistant.
- **If not:** record the figures and the reason, and H is dropped. K1 and K2 stand as routings either way.

## 24. Step 4 (cycle 3) — results (pre-registration 407457e7, gate 17ee3851, every run counted): DO NOT ADOPT H

**The runs.**
- **The plants, before the gate's commit:** synthetic rows only, no record read. 16 of 16 were as registered.
- **The one scored run:** 2026-11-29, in hour 19Z (the fresh seed 2026112919 dates it; `date -u` read 19:38Z just
  after), `py -3.14 scripts/mc_cl946_attribution_reuse.py --json`, exit 0.
  The plants ran again at its start, 16 of 16.
- **The record:** `data/governance/gate_verdicts.jsonl`, 7,979,293 bytes, sha256 706314de71016ad4. 21,164 rows were
  used, cut after the last row with `on` <= 2026-11-29.
- **The bounds the gate printed and applied:** `MAX_AGE_DAYS['head']` = 2 and `CROSS_DAY_REUSE` = False.
- **No other scored run was made.**

| Window | Attribution rows | Read by H | Gate-h saved | M1 (h/day) | 95% day-bootstrap (seeds 946 / 20261129 / 2026112919) | M2 hidden RED | M3 TIMEOUT or ERROR |
|---|---|---|---|---|---|---|---|
| HOLD-OUT 11-10..20 | 405 | 77 | 8.38 | 0.761 | 0.278-1.383 / 0.277-1.375 / 0.281-1.373 | 1 | 0 |
| IN-SAMPLE 11-21..29 | 889 | 159 | 45.25 | 5.028 | 2.216-8.228 / 2.099-8.097 / 2.135-8.264 | 1 | 6 |

- **M4:** 159 of section 17's 161 ceiling rows were reachable in record order, 90.3% of its 50.1 h. So order costs
  little in-sample.
- **VERDICT by the rule: DO NOT ADOPT H.**
  - Clause (a) fails in both windows, with one hidden RED each.
  - Clause (b) fails: 0.761 h a day in the hold-out, against 3.0.
  - Clause (c) holds: 5.028 h a day in-sample.
- **PROVISIONAL R-CL946-3 is WITHDRAWN.** No ask goes to Hussain.

**The two hidden REDs, read row by row** (derived from data, the same record):
- **HOLD-OUT:** `mc_f91_session_accountability`, commit 2ece1243, 11-11. H would have read a close head-side GREEN
  on the same commit and the same day. The attribution row on the same bytes read RED.
  - The gate's own entry in `release_gates.py` says its time "is the real-record leg, `HC.verify` on every cluster
    the live assignments ledger holds", and that ledger moves during the day.
  - The run-date key (R-CL592-1) separates days, not hours. So a same-day GREEN of this gate can disagree with a
    later same-day run of the same bytes.
- **IN-SAMPLE:** `mc_cl351_cache_pair_journal`, commit aa0cb61d, 11-26. The close base side read GREEN in 245.9 s;
  attribution's head-side run of the same commit read RED in 258.4 s.
  - This gate is in `SOLO_GATES` (CL-469): "J5's 10x shared-publish bar is read solo". The ruling's own stated limit
    is "Peers' sessions are outside this rule".
  - So its verdict depends on the machine's load from other sessions. That is the declared limit, and it explains
    why such a disagreement can occur (R4 (c): it explains the absence of a solo measurement, not this value).
- **Neither is a new fault.** Both are the residual R-CL604-1 accepted for the sides: CL-604's replay showed "2 in
  390" hidden reds for same-day reuse. H's clause (a) was set stricter than that ruling (zero), by choice, and it
  caught exactly that residual.

**What the result says (R3: where a build does not move the verdict, that is the finding).**
- **H's saving is real in-sample but not stable:** 5.0 h a day from 11-21, and 0.8 h a day in the 11 days before. It
  tracks how much attribution ran (405 rows against 889). It is not a property of H.
- **Same-day reuse of the same bytes is not hazard-free on this estate.** Two gates read live or load-dependent state
  inside one day, so H would need those gates' keys widened, or the gates excluded, before it could be honest. Step
  14's rule: drop the fix if it cannot be made honest. **It is dropped here.** Widening keys or excluding gates would
  be a new pre-registration, not this one re-scored.
- **CL-946's gap stays OPEN.** The levers with material size remain the two routings, now with their owners:
  - K1: CL-990, F118 / A7, 132.4 h.
  - K2: the standing default-budget timeouts, F74 / A6, 75.0 h.
- **Not done here:** the measurement J needs (whether attributing timeouts is what lets CLOSED runs close) stays
  owed, if J is ever asked.

## 25. Step 1, part K (cycle 4) — a weekly full close against a close per cluster, measured on the record

**Four-step: step 1 of 4 (cycle 4).** Asked for by amos-assistant, 2026-11-30, at Hussain's ask: "is one WEEKLY FULL
CLOSE, over every cluster built that week at one pinned commit, better than a close per cluster? His aim: if the
weekly close fails, we get the list of clusters solved and troubleshoot the reds, rather than reopening each
cluster." Then a hybrid, "e.g. a weekly G with per-cluster R/B/T". Research only; nothing is claimed.
- **How it was read:** read-only, 2026-11-30 ~14:50Z (`date -u` 14:52Z), by `research/measure_cl946_weekly_close.py`
  (committed with this section). The script reads `data/governance/close_queue.jsonl`,
  `data/governance/gate_verdicts.jsonl` and `data/governance/promotion_acts.jsonl` under the live root, plus
  `git log --first-parent` of the live line.
- **The weeks:** Monday 00:00Z to Monday, 11-09, 11-16 and 11-23. The closure digest begins 11-09 (CL-592), so
  nothing earlier is read.
- **One approximation, stated:** a commit's gates are selected with `release_gates.select` over the gate index of
  THIS tree (568 gates), not each week's own index. The selection counts below are therefore approximate.

**What the record already holds: a full G at one pinned commit, every night.**
- The nightly promotion (`adaptive_apex/governance/promotion.py`, ARCH-06 §28.A-D) runs the gates at ONE commit a
  night. It writes them to the gate record with `source` `release_gate`.
- From 11-21 it ran 524 gates a night (568 are in the tree today). That cost 40.9 to 45.6 gate-hours a night,
  median about 44.
- **It read 128 to 139 gates non-GREEN on every night.**
- **None of the 24 promotion acts on record promoted.** Each carries 8 to 105 `new_failures` (gates and tests) "not
  carried by name with a fault id".
- **So a weekly close read as ONE verdict would fail every week on the record.** The all-or-nothing form is broken
  before it starts. Only the form Hussain named can work: a per-cluster list, with the reds sent to troubleshooting.

**Per week, the two designs side by side** (derived from data):

| Week of | Closes submitted (clusters) | Runs CLOSED / NOT / DIED | Per-cluster G today, h (close + attribution) | Promotion G, h | Commits on the line | Clusters named in subjects |
|---|---|---|---|---|---|---|
| 11-09 | 129 (71) | 39 / 32 / 2 | 213.4 (185.9 + 27.5) | 158.7 | 740 | 104 |
| 11-16 | 220 (126) | 6 / 34 / 24 | 269.5 (172.7 + 96.8) | 218.5 | 1,631 | 137 |
| 11-23 | 8 (8) | 4 / 12 / 0 | 510.2 (281.2 + 229.0) | 309.1 | 103 | 21 |

- **The weekly design's G, if its pin is the week's last promotion commit:**
  - The head side is that night's record: no new runs.
  - The base side is the week's first night: no new runs.
  - What remains is attributing the gates new in the week: non-GREEN on the last night, GREEN on the first.

| Week of | Non-GREEN on the last night | of which standing (non-GREEN on the first night too) | absent on the first night (new gates) | NEW in the week | Linear pairs (CL-441), gate-h | Bisection, gate-h | Clusters touched by a new red | Clusters per new red, median |
|---|---|---|---|---|---|---|---|---|
| 11-09 | 66 | 60 | 4 | 2 | 214.8 | 4.3 | 83 of 104 | 53 |
| 11-16 | 130 | 65 | 42 | 23 | 1,747.5 | 72.0 | 113 of 137 | 28 |
| 11-23 | 138 | 130 | 0 | 8 | 10.0 | 3.5 | 12 of 21 | 3 |

- **How the two culprit-search costs are computed:**
  - Linear is 990's rule as built: two runs per commit that selects the gate.
  - Bisection is red_cause's model for tests: ceil(log2(n+1)) + 2 runs per gate, at the gate's median GREEN time.
- **What the weekly form saves, read as a ceiling:**
  - Bisection: 4 to 72 gate-hours a week, against 213 to 510 today.
  - Linear attribution at a week's width costs up to 1,748 gate-hours. That is more than the pool's 672 a week (96 a
    day), so **the weekly form is affordable only with bisection, which re-opens 990**.

**Each break, measured on the stores.**
- **(a) The noise floor: a "new red" is often not a change.** On consecutive promotion nights at the SAME commit
  (11-21/22, 11-23/24, 11-25/26/27/28), 2 to 8 gates went GREEN to non-GREEN on the same bytes, a median of 4 a
  night. Most were TIMEOUT. A week's "new" reds therefore include flips that no commit made.
  - red_cause's guard, the head probed first, catches these, at one gate run each.
  - Section 21 found that a head TIMEOUT re-run times out again about 9 in 10 times. So the guard will often read
    such a red as still red, with no culprit.
- **(b) The blast radius: an unattributed red holds most of a busy week.**
  - In the weeks of 11-09 and 11-16, a new red was selected by a median of 53 and 28 clusters' commits.
  - 83 of 104 and 113 of 137 clusters were touched by at least one.
  - Attribution's success rate on the record, from the test causes of 11-09..29 (211 causes): OWN 3, PEER 43, ENV
    72, UNKNOWN 93. **44% UNKNOWN.**
  - Applied to the weekly list, an UNKNOWN red either holds every cluster it touches (most of the week) or holds none
    of them, and the second hides a regression.
- **(c) The culprit windows widen.**
  - Today's test-red windows (the first probe of each cause, n 135) have a median of 292 commits (quartiles 92 and
    660, max 1,304).
  - A week is 103 to 1,631 commits, inside MAX_PROBES 14 for bisection. But UNKNOWN's recorded reasons ("the probe at
    the window's start could not run", "1304 commits in the window need 15 probes, over the budget of 14", "red
    already at the window's start") grow with the window.
- **(d) R/B go stale while a close waits.**
  - Of the 130 finished runs from 11-09 that read a verdict, 7 failed R or B. Their median wait from submit to start
    was 5.2 days, against 0.4 days for the other 123.
  - The hand moved under the queued close (for example F184's CL-978, F104's CL-974).
  - A weekly close checked R/B up to 7 days late would do the same. **R, B, A, L and H are minutes of reading and
    belong at submit.**
- **(e) T is already proved nightly.**
  - The promotion's sealed suite runs every test (1079), and its acts name 1 to 44 failing tests a night.
  - Per-cluster T is a median 0.68 h (section 17), 3.3% of verify. **T is not where a weekly design saves.**
- **(f) It duplicates an existing module unless it reads it.**
  - A weekly G that ran its own 44 h at its pin would duplicate the night's promotion run.
  - Reading the promotion's record by commit key is what `gate_verdicts.split` already does for a GREEN.
  - But a head-side non-GREEN is never read (`side="head"` returns no failing row). So a close pinned at the
    promotion's commit would still re-run about 130 non-GREEN gates, many of them TIMEOUTs at 900 to 13,000 s.
  - **Reading a head non-GREEN at the same commit on the same day is a new rule.** It is option I of section 22,
    moved to the head side. Reading a RED or a TIMEOUT never hides one (it blocks or is attributed); what it changes
    is a flake that a re-run would have passed.
- **(g) The same measures, night to night** (the nightly variant). 10 pairs of consecutive promotion nights on
  different commits:
  - New non-GREEN per night: 1 to 13. Commits between: 1 to 650. Bisection: 0 to 23.1 gate-hours a night.
  - Clusters touched by a new red: 0 to 74.
  - On three quiet nights, 13 new reds (all but two TIMEOUT) were selected by NO commit in the window. Those read ENV
    without a run.

**The options, for step 2 and step 3** (each broken above; none recommended yet):

| Option | What it is | G cost a week, ceiling (derived from data) | Latency to a verdict | Breaks carried to step 3 |
|---|---|---|---|---|
| **W0** | today: a close per cluster | 213 to 510 gate-h | backlog about 40 days (section 17) | — |
| **W1** | Hussain's form: one weekly close at the week's last promotion commit; G read from that night and the week's first; new reds bisected over the week; R/B/A/L/H/T per cluster at the pin; out: a CLOSED list and a red list with culprits | 4 to 72 gate-h of bisection (plus re-runs of the head non-GREEN unless (f) is ruled) | up to 7 days, then bisection | (a), (b) at the week's width, (c), (d), 990 (bisection), (f) |
| **W2** | the nightly variant: each cluster's close is judged on the first promotion night whose commit holds its fold; new reds bisected over that night's commits | 0 to 23 gate-h a night, the same total, smaller windows | at most one night, then bisection | (a), (b) per night, 990, (f) |
| **W3** | the assistant's hybrid: R/B/A/L/H (and T) per cluster at submit; G from W1 or W2 | as W1 or W2 | R/B at submit; G as W1 or W2 | the same as its G; fixes (d) |

**Settled rulings each option meets** (R2: read, not re-asked):
- **1116 (every selected gate runs).** Kept by W1 to W3: the promotion runs every gate in its tree.
- **1113 / R-CL604-1 (same-day GREEN reuse).** Kept for the GREENs. Cycle 3 found one hidden RED in each window for
  same-day reuse on two live-state or load-dependent gates (section 24). Those gates would need excluding or a
  re-run.
- **990 / R-CL441-1 (re-run per fold commit against its parent).** Every W option needs bisection in place of pairs at
  this width. **A ruling question.**
- **773 / CL-572 (the owner's submit is the close).** W2 and W3 keep it: the submit enrols the cluster, and the
  verdict comes at the night's or the week's read. W1 batches the verdict; whether that is still the owner's close is
  for step 3 to state.
- **1079 (the nightly promotion is the one full-suite proof).** W1 to W3 read it rather than duplicate it.
- **1110 (one automatic re-run of an all-PEER/ENV close).** Under W2, the re-run is the next night.

**Not measured here, owed to the gate:**
- How many clusters W1 and W2 would CLOSE. That needs the record replayed in order: each cluster's fold placed at
  the first promotion commit that holds it, and its selected gates read from that night.
- How a bisection over gates would label reds. No gate bisection has ever run here, so its UNKNOWN rate is not on
  the record. The test causes' 44% is the nearest reading, and it is a reading of a different kind.

## 26. Step 2 (cycle 4) — graded sources on periodic batch verification, culprit finding and its noise

**Four-step: step 2 of 4 (cycle 4).**
- **How the sources were found and read:** by a research leg on 2026-11-30. Every quote below was then checked
  verbatim against the page text by a second, separate fetch: 14 of 15 FOUND.
- **The one miss:** the FACF sentence reads "... than all versions of Bisect (Figure 2)." It is quoted below with
  its figure reference, as the page has it.
- **Not used (no full text read):**
  - Najafi, Rigby and Shang, ESEC/FSE 2019 (the PDF did not render).
  - Beheshtian, Bavand and Rigby, TSE 2021 (no open copy).
  - Memon et al. 2017 (it was read in cycle 1, section 3, and is not re-quoted here).
  - Dorfman 1943 (read only through Wikipedia, grade C, not leaned on).
- **The second-hand figure:** a search snippet attributes a flakiness claim to Najafi et al. It was not read and is
  not used.

| Grade | Source | Used for |
|---|---|---|
| A, single site per dataset (a replay of historical results, not live runs) | Fallahzadeh, Bavand, Rigby, "Accelerating Continuous Integration with Parallel Batch Testing", ESEC/FSE 2023, ar5iv.labs.arxiv.org/html/2308.13129 | batching's saving, and its limit at a high failure rate |
| A, single site | Henderson et al., "Flake Aware Culprit Finding", ICST 2023 Industry (Google), hackthology.com/flake-aware-culprit-finding.html | culprit finding over periodic postsubmit ranges, and flaky ranges |
| A, single site | Henderson et al., "SafeRevert", ICST 2024 Industry (Google), hackthology.com/saferevert-when-can-breaking-changes-be-automatically-reverted.html | per-change culprit accuracy in production; the retest cost of a failed batch |
| B (the Zuul project documenting its own gate; the OpenInfra Foundation promotes Zuul) | Zuul, "Project Gating" documentation, zuul-ci.org/docs/zuul/latest/gating.html | the contrary case: frequent failures |
| C | Wikipedia, "Group testing" (Dorfman 1943, Ungar 1960, second-hand) | not leaned on: the classic pooling threshold, as orientation only |

**At each break, with the quotes:**

- **Batching pays, at low failure rates.** Fallahzadeh et al.: batching "provides a constant execution reduction of up
  to 75%". That figure is for Chrome, where "The rate of failures for the builds in this project is about 8.5%."
  - The paper names its own limit: "the reduction is limited by the number of failing tests because a failure
    requires additional executions"; and, under threats to validity, "the higher the failure rate is, the higher the
    cost of culprit finding would become".
  - It carries the one threshold found, from the TSE paper (not read here): "when fewer than 40% of builds fail,
    batching and bisection effectively reduce overall feedback time".
  - **Scope:** flakiness is not modelled. "Therefore, we only batch tests that Ericsson guarantees are independent."
  - **Reconciled with section 25:** our failure rate depends on what is counted.
    - Counted as non-GREEN gates, it is about 25% (130 of 524), all standing reds.
    - Counted as changes that break something new, it is small: 1 to 13 new non-GREEN a night over 1 to 650
      commits.
    - Counted as clusters, an OWN red appeared in 9 of the 153 runs that finished from 11-09 (about 6%).
    - **The rate that governs bisection's cost is the second.** The first is the standing set, which a base reading
      removes, and the third is under the 40% threshold. On those two readings, batching is inside the region where
      the source found it pays.
- **Periodic postsubmit is what Google runs, and its noise is ours.** Henderson et al. (FACF): "This means that TAP
  does not run every test at every version." "At Google, we consider all tests to be at least slightly flaky".
  - On real search ranges: "we actually see approximately twice as many flaky ranges as non-flaky ones". "All versions
    of FACF were more accurate overall than all versions of Bisect (Figure 2)."
  - **Reconciled:** section 25 (a) found a median of 4 same-bytes flips a night against 1 to 13 new non-GREEN on
    changed nights. A ratio near Google's is plausible here, but it is not measured.
  - red_cause already carries FACF's two guards (its docstring: "the head is probed first", "the located pair is
    re-run once"). A gate bisection would need the same two.
- **Culprit accuracy in production, and the retest cost of a failed batch.** SafeRevert: per-change culprit accuracy
  "is only 77.37% in the last 28 day window as of this writing" (against a configured 99.99%).
  - When a batch is rejected, "the remaining changes in the batch must be retested (at least doubling the total
    testing time)".
  - Batches grow: "the number of changes per batch will continue to grow".
  - **Reconciled:** this is section 25 (b) from the other side. A wrong or missing culprit either holds the innocent
    or passes the guilty.
  - Hussain's form does not retest the batch. It lists the clusters and troubleshoots the reds, so the doubling does
    not apply as such. The cost moves into the held list instead.
- **The contrary source.** Zuul: "In the worst case, changes are tested one at a time", and "If this happens
  frequently, then Zuul can end up using increasingly large amounts of test resources for little gain". "Each time a
  change fails, the window is halved."
  - **Scope:** Zuul gates speculatively in series before merge. Periodic batching after merge, which is our
    promotion, is not what Zuul describes.
  - The lesson that transfers is adaptive width: **a narrower batch when failures are frequent.** That is the case for
    W2's night over W1's week.
- **Width, in the sources' terms.** Fallahzadeh et al. studied batch sizes of 2, 4 and dynamic. Henderson's FACF
  searched single test ranges. None measured a week-wide batch of 100 to 1,600 commits, or gates of minutes to hours.
  **That is our case, so the sources shape the design and do not decide it** (grade E: worth pre-registering).

**Reconciliation of the three legs** (cycle 4).
- **Code:** the promotion already runs a full G at one commit nightly, and red_cause already bisects tests with
  FACF's guards. But gates are attributed only by CL-441's linear pairs. A head non-GREEN is never read from the
  record.
- **Rulings:** 990 (pairs per fold commit), 1113 (same-day GREEN), 1116 (every gate), 1079 (the promotion as the
  full proof), 773 / CL-572 (the owner's submit is the close).
- **Research:** periodic batching with bisection pays at a low new-failure rate, degrades with width and failure
  rate, and must be flake-aware.
- **Where they disagree, and why:**
  - **An unbuilt intent:** the promotion's nightly record is the batch the literature describes, but closes do not
    read it. They pin their own heads and re-run.
  - **A rule older than the batch:** 990's linear pairs are affordable at one cluster's width (a handful of commits)
    and not at a night's or a week's (section 25: 1,748 gate-hours at a week's width).
- **Not decided here.** Whether a nightly or weekly width, with bisection, holds few enough innocent clusters is not
  in the record or in the sources. It is the question for the gate (step 4).

## 27. Step 3 (cycle 4) — the options refined, and the recommendation

**Four-step: step 3 of 4 (cycle 4).**
- **Built on:** step 1 part K (section 25) and step 2 (section 26).
- **The gap (R3):** the system has a full G at one pinned commit every night (the promotion) and a culprit search
  that scales by bisection (red_cause, for tests). Closes use neither.
- **What it does in their absence:** each close pins its own head and re-runs its selected gates. Gate reds are
  attributed by linear pairs. Per-cluster G was 213 to 510 gate-hours a week, and the queue is about 40 days behind.

**One refinement, read on the code before the options.** The hybrid's "per-cluster R/B" already exists at submit.
- `tools/close_queue.py` (line 22): "`submit` runs the cheap checks now and refuses if they already fail". Line 537
  calls `HC.verify(... run_tests=False, run_gates=False, static_tests=True)`.
- Section 25 (d)'s stale R/B failures happened after a median 5.2 days in the queue, when the hand had moved.
- **So the fix for (d) is a short wait to the verdict, not moving R/B.** At the verdict the cheap checks are read
  again, in minutes.

| Option | What it is | Carries | Ruling questions |
|---|---|---|---|
| **W0** | today: a close per cluster at its own head | 213 to 510 gate-h a week; backlog about 40 days | none |
| **W3n** (the hybrid, nightly) | the cluster is enrolled at submit (cheap checks, as today). Its verdict is read at the first promotion night whose commit holds its fold: R/B/A/L/H re-read; T run per cluster at that commit (median 0.68 h); G read from that night's record against the base night before the cluster's first commit. A gate GREEN at base and non-GREEN at the verdict night is bisected, flake-aware (head probed first, located pair re-run), over the nights' commits that select it. Out each night: the CLOSED list and the red list with culprits or UNKNOWN | 0 to 23 gate-h of bisection a night; the night's record read, not re-run | 990 (bisection in place of pairs); head non-GREEN read from the record at the same commit and day; the verdict waits for the night |
| **W3w** (the hybrid, weekly: Hussain's cadence) | the same, read once a week at the week's last promotion night | 4 to 72 gate-h of bisection a week | the same three, and a 7-day wait |
| **W1** (one verdict for the week) | — | — | **dropped in section 25**: 0 of 24 promotions passed, so one verdict fails every week |

**Each option broken (step 14's checklist):**
- **W3n and W3w alike.**
  - **An existing module it duplicates:** none, if it READS the promotion's record. It reuses `promotion.py`'s run,
    `gate_verdicts`' record and `red_cause`'s bisection with its FACF guards. What is new is a gate leg for the
    bisection, and the enrolment and the read.
  - **A settled ruling it re-opens:**
    - 990's linear pairs. At a night's width they cost up to 1,748 gate-hours a week, so they cannot stay.
    - The head-side read of a non-GREEN (it extends R-CL592-2 from base to head). Without it, about 130
      non-GREEN gates re-run at every verdict, most of them TIMEOUTs.
    - **Both are asked, not assumed.**
  - **1116** holds: the promotion runs every gate in its tree.
  - **1113** holds for GREENs. Cycle 3's two live-state or load-dependent gates (section 24) are read as they are
    today: a gate that declares live state is never read from the record, so it runs at the verdict.
  - **773 / CL-572** holds: the owner's submit is still the act, and the verdict is read later. It is the same shape
    as today's queue, only shorter.
  - **Reused holdout and hindsight labels:** the gate replays 11-09..29, which every figure in section 25 also read.
    There is no clean hold-out, and the replay is read as a bound, not a forecast. A trial in shadow is the honest
    next measure.
  - **Small N:** 3 weeks, about 200 clusters, 17 promotion nights. Per-week figures are reported, not only pooled.
  - **Uncounted trials:** this is cycle 4 of CL-946. Cycles 1 to 3 each failed their pre-registered rule (A, trial E,
    H), and each is on record.
  - **Cost differences:** bisection costs gate-hours that compete with the promotion's 44 a night in a 96-a-night
    pool. That is counted in the gate.
- **W3w against W3n.**
  - **Latency:** up to 7 days against 1 night. SafeRevert: acting on a culprit "is critically dependent on its
    latency" (section 3).
  - **Width:** a median 28 to 53 clusters per new red at a week's width, against 0 to 74 per night but mostly fewer.
    Zuul's lesson is to narrow the window when failures are frequent.
  - **What W3w could gain:** a cluster whose own red is fixed within the week by a later commit reads clean at the
    week's end. The gate measures whether that happens enough to matter (its clause on W3w).
- **The unmeasurable part, named:** a gate bisection has never run here, so its UNKNOWN rate is not on the record.
  - The test causes' 44% UNKNOWN is the nearest reading, of a different kind.
  - The gate therefore reports a **G-clean share**: clusters with nothing to attribute, whose verdict needs no
    bisection at all.
  - The adoption clause rests on that share, not on a guessed bisection accuracy.

**RECOMMENDATION.**
1. **W3n, the nightly hybrid,** subject to the gate's pre-registered rule (section 28).
   - It is Hussain's idea at a nightly width: a batch read from one pinned commit, a list of what closed, and the
     reds troubleshot with their culprits.
   - Its cost is the same order as the weekly form's.
   - It has a seventh of the wait and narrower windows.
2. **W3w** only if the gate shows its clean share materially higher than W3n's (the clause is in section 28).
3. **If the gate passes, the ask is PROVISIONAL R-CL946-4,** with three parts for Hussain:
   - (i) 990: gates new between two promotion nights are attributed by flake-aware bisection over the nights'
     commits, not by pairs per fold commit;
   - (ii) a promotion's non-GREEN is read at the head, at the same commit on the same day;
   - (iii) the build starts in SHADOW beside today's closes for two weeks, writing its list without closing
     anything, so that the gate bisection's UNKNOWN rate is measured before any verdict depends on it.
4. **If the gate fails, no ask.** The figures are recorded.

**What the recommendation does not claim:**
- The gate's figures are bounds from a replay of 3 weeks, not a measured saving.
- The bisection's accuracy on gates is unknown until the shadow runs.
- The promotion's own 44 gate-hours a night are untouched (1079).

## 28. Step 4 (cycle 4) — pre-registration of the batch-close replay (committed alone, before its gate exists)

**Four-step: step 4 of 4 (cycle 4), the pre-registration.**
- **What it fixes:** what the gate `scripts/mc_cl946_batch_close.py` will read, compute and decide.
- **When it is committed:** before that script is written or run.
- **The designs replayed:** W3n and W3w (section 27), against W0 as the record shows it.

**Data, fixed now.**
- **Window:** submissions with `t` from 2026-11-09T00:00Z to 2026-11-30T00:00Z, read from
  `data/governance/close_queue.jsonl`.
  - **One job per cluster:** its FIRST `submitted` row in the window. A cluster's later submissions are dropped.
  - Both the byte length and sha256 of the record are printed.
- **The nights:** rows of `data/governance/gate_verdicts.jsonl` with `source` `release_gate`, grouped by `on`.
  - A night's commit is its most common commit, and each gate's verdict is its newest row on that commit.
  - **A FULL night has at least 300 gates.** Only full nights are verdict or base nights.
  - A night's verdict is taken as available at `on` + 1 day, 00:00Z. That is an upper bound, because the record
    carries no clock time.
  - The byte length and sha256 of the record are printed.
- **A job's fold:** commits on the live line (`git log --first-parent`) that meet all of these:
  - committed in the 14 days up to the job's submit time;
  - an ancestor of the job's `at_head`;
  - carrying `Commit-Session` equal to the job's session;
  - naming the cluster's F-number (the key's leading `F\d+`) as a whole word in the subject.
  - A job with no fold commit is counted as NO-FOLD and left out of every share.
- **A job's selected gates:** `release_gates.select` over the union of its fold commits' changed paths, with the gate
  index of THIS tree (the approximation stated in section 25). Only gates present in the verdict night's record
  count.

**The replay, for each design.**
- **The base night:** the latest full night whose commit is NOT a descendant of the job's earliest fold commit, and
  that comes before the verdict night. A job with no such night is NO-BASE and left out of every share.
- **The verdict night:**
  - **W3n:** the earliest full night with `on` >= the submit date whose commit is a descendant of, or equal to, every
    fold commit.
  - **W3w:** the last full night of the ISO week (Monday to Sunday) that holds W3n's verdict night. If that night
    does not hold the fold, the next week's last full night.
  - A job with no verdict night is CENSORED (at 2026-11-30T00:00Z).
- **The blocking set B:** the selected gates that read non-GREEN on the verdict night, and GREEN or absent on the
  base night. An absent gate is new in the fold and blocks, as CL-567 reads it today.
- **G-CLEAN:** B is empty, so the job's G needs no attribution.
- **Attribution windows:** each distinct (gate, base commit, verdict commit) in any job's B.
  - n is the number of first-parent commits in base..verdict that select the gate.
  - **The cost** is (ceil(log2(n+1)) + 2) runs at the gate's median GREEN seconds over the whole record, or 900 s
    when the gate has no GREEN. When n = 0 it costs 0: the red reads ENV without a run.
  - Each window is costed once, however many jobs share it, and in the week of its verdict night.

**W0, from the record, for the same jobs.**
- **Latency:** from submit to the job's first `finished` row with outcome CLOSED or NOT_CLOSED. Without one, the job
  is censored at 2026-11-30T00:00Z.
- **G-hours a week:** the `close` plus `attribution` rows of `gate_verdicts.jsonl`, by the week of `on`.

**Metrics, per design (W0, W3n, W3w), per week and pooled.**
- **M1:** G gate-hours. For W3n and W3w this is the summed attribution-window cost. The verdict nights' own runs are
  the promotion's, and they are not counted (1079).
- **M2:** median latency in days, censored jobs included at their censor time, with the censored share reported.
- **M3:** the G-CLEAN share, of jobs with a fold, a base and a verdict night.
- **M4, reported:**
  - the median number of jobs per attribution window;
  - the share of (job, gate) pairs in B where the job's own fold commits are the ONLY commits in the window that
    select the gate ("sole selector": the culprit is the job, with no bisection precision needed);
  - the NO-FOLD, NO-BASE and CENSORED counts.

**The rule, all clauses fixed now.**
- **Recommend W3n (the ask PROVISIONAL R-CL946-4) iff all of these hold:**
  - **(a)** W3n's M1 <= 25% of W0's M1 in each of the three weeks;
  - **(b)** W3n's pooled M2 <= 2.0 days;
  - **(c)** W3n's pooled M3 >= 50%.
- **Recommend W3w instead iff:**
  - it meets (a);
  - its pooled M2 <= 7.0 days;
  - its pooled M3 >= W3n's pooled M3 + 10 percentage points.
- **If neither, no recommendation and no ask.** The figures are recorded.
- **The bases, each chosen a priori:**
  - **(a) 25%.** Close plus attribution was 649 of the 1,041 gate-hours demanded over 11-21..29, against 840 of
    capacity (section 17). Cutting three quarters of it removes about 487 h, more than twice the 201-h excess. A
    smaller cut does not clear the oversubscription with margin.
  - **(b) 2.0 days.** One night, plus one day for the bisection. A slower verdict loses the nightly form's reason to
    exist against W3w.
  - **(c) 50%.** Below half, most clusters' verdicts would rest on a gate bisection whose accuracy is unmeasured here
    (grade E). The recommendation would then stand on its unmeasured part.
  - **W3w's +10 points.** A week's wait has to buy a material rise in clean closes. Ten points is about one cluster
    in ten.
- **Materiality.** Each clause decides between asking and not asking, and each threshold names the quantity it
  protects. No clause is decided by a bootstrap interval. The weekly figures are printed so the spread is visible.

**Plants: synthetic jobs, nights and commits, run first.** The gate's figures are not read unless every plant
behaves.
- **P1:** a selected gate GREEN on the base night and RED on the verdict night is in B (not clean). **Twin:** RED on
  both nights, so not in B (clean).
- **P2:** a gate that turns RED but is not selected by the job's paths is not in B.
- **P3:** a gate absent on the base night and RED on the verdict night is in B.
- **P4:** a job whose fold no full night holds is CENSORED.
- **P5:** W3w's verdict night is the last full night of W3n's verdict week, and is never earlier than W3n's.
- **P6:** a window with n = 0 costs 0; one with n = 3 costs 4 runs at the median; two jobs sharing a window cost it
  once.
- **P7:** a job with no fold commit is NO-FOLD and enters no share.
- **Plant power:** every plant must give its expected outcome. Plants are deterministic, so one failure stops the
  gate.

**Runs.**
- One scored run, with `--json`, its time read from `date -u` and stated.
- There are no seeds: the replay is deterministic.
- A smoke run on the real record is a scored run and is counted as one.

**What is not changed by the results.** The data, the replay, the metrics, the thresholds and the plants stand as
written. A result that suggests a different threshold or definition is recorded as a finding for a new
pre-registration, and is not applied to this one.

## 29. Step 4 (cycle 4) — results (pre-registration a0211088, gate 5d30b8a8, every run counted): NO RECOMMENDATION

**The runs.**
- **The plants:** 8 of 8 as registered, on synthetic data, before the gate's commit and again at the start of the
  scored run.
- **The one scored run:** `py -3.14 scripts/mc_cl946_batch_close.py --json`, started 2026-11-30T15:11:57Z (`date -u`),
  exit 0. It is deterministic, with no seeds.
- **The records it read:**
  - `close_queue.jsonl`: 978,774 bytes, sha256 cbbe5e9576523149.
  - `gate_verdicts.jsonl`: 8,186,007 bytes, sha256 608511a8f4add44b.
- **What it covered:** 150 jobs, one per cluster, and 16 full promotion nights.
- **No other scored run was made.** One diagnostic run followed. It is labelled below, and it scores nothing.

| Design | G gate-h, weeks of 11-09 / 11-16 / 11-23 | M2 median latency, days (censored share) | M3 G-CLEAN share | Status (CLEAN / BLOCKED / NO-BASE / CENSORED / NO-FOLD) | M4: windows; jobs per window, median; commits per window, median; sole selector |
|---|---|---|---|---|---|
| **W0** (the record) | 213.4 / 269.5 / 510.2 | 10.27 (69.3%); CLOSED 17.3% | — | — | — |
| **W3n** (nightly) | 28.4 / **456.0** / 0.0 | **1.40** (0.7%) | **2.1%** | 3 / 138 / 8 / 1 / 0 | 266; 2.5; 29; 0.1% |
| **W3w** (weekly) | 27.1 / **452.0** / 0.0 | 3.32 (0.7%) | **0.0%** | 0 / 141 / 8 / 1 / 0 | 231; 5; 46; 0.1% |

- **The clauses:**
  - **W3n:** (a) FAILS, because 456.0 > 0.25 x 269.5 = 67.4 in the week of 11-16. (b) holds, at 1.40 <= 2.0. (c) FAILS,
    at 2.1% < 50%.
  - **W3w:** (a) FAILS. Its latency holds, at 3.32 <= 7.0. Its clean share FAILS, at 0.0% < 2.1% + 10.
- **VERDICT by the rule: NO RECOMMENDATION. No ask.** PROVISIONAL R-CL946-4 is not raised.
- **W0's latency is understated.** 69% of W0's jobs had no verdict by 11-30, and they are counted at their censor time,
  so W0's true median is above 10.3 days. That changes nothing, because only clause (b), which both designs pass,
  reads latency.

**Why the clean share is near zero: a diagnostic, run after the scored run.** It imported the same gate's `load` and
`replay`, unchanged, for W3n, and split each BLOCKED job's B. It decides nothing, and the rule is not re-applied to it.
- **Each blocked job carried a median of 7 blocking gates** (quartiles 6 and 12). In all there were 1,493 (job, gate)
  pairs.
- **By the base night's reading:**
  - GREEN at base in 920 pairs (62%). Those are real GREEN to failing turns inside the job's window.
  - ABSENT at base in 573 pairs (38%). Those gates were new on the verdict night: the promotion grew from about 350
    gates to 524 between 11-12 and 11-21.
  - **Only 1 blocked job was blocked by absent gates alone.** So the promotion's growth does not explain the result.
- **By the verdict night's reading:** RED 908, TIMEOUT 379, NO_SIGNAL 125, NEEDS_ARGS 81.
- **The windows are wide because a cluster's base is the night before its EARLIEST fold commit.**
  - The most common windows were 11-12 to 11-17 (51 jobs, 633 commits between) and 11-19 to 11-21 (38 jobs).
  - In such windows, every red a cluster's broad selection reaches lands on that cluster.
  - **The cluster's own commits were the only selector in 0.1% of pairs.** Every other red window also held other
    sessions' commits.
- **So the batch's reading cannot clear a cluster without the culprit search,** and the search, costed once per
  window, came to 456 gate-hours in the busy week. That is section 25 (b)'s blast radius, now measured per cluster
  rather than per gate.

**A defect of the pre-registration, recorded and not applied.**
- Section 28 defines B over "non-GREEN". Today's close blocks only on `release_gates.FAILING` (RED, TIMEOUT, ERROR;
  `check_gates`' `bad`).
- So 206 of the 1,493 pairs (NO_SIGNAL 125 and NEEDS_ARGS 81) are blocks that W0 itself would not make.
- How many jobs those pairs alone block was not computed. With a median of 7 blocking gates a job, and RED plus
  TIMEOUT making 86% of pairs, they cannot plausibly lift the clean share from 2% to 50%.
- **A new pre-registration would define B by FAILING.** This one stands as written, and its verdict is unchanged.

**What the result says (R3: where a design does not move the verdict, that is the finding).**
- **Hussain's aim holds in part.**
  - A batch read from one pinned commit does give a verdict sooner: 1.4 days nightly or 3.3 days weekly, against
    10+ days today.
  - It also gives a single list.
- **But the list would be almost all red.**
  - Of 141 clusters with a verdict, 138 (nightly) or 141 (weekly) carry at least one gate that turned red in their
    window.
  - In 99.9% of pairs, other sessions' commits share the window.
  - So "the clusters solved" would be about 3, and "the reds to troubleshoot" would be about 1,500 cluster-gate
    pairs over 266 windows.
- **Troubleshooting those reds by bisection costs more than today's closes in a busy week:** 456 h against 270 h. In
  a quiet week it costs almost nothing.
- **The weekly cadence is the worse of the two on every measure.**
  - Its windows are wider: a median of 46 commits against 29.
  - Its clean share is lower: 0% against 2%.
  - Its wait is longer: 3.3 days against 1.4.
- **The lever under both designs is the same one cycles 1 to 3 found: the reds themselves.**
  - Gates turn red faster than they are fixed: 128 to 139 non-GREEN on every night, and 1 to 13 new ones a night.
  - A batch exposes that more plainly, but does not reduce it.
  - The routings stand: K1 (CL-990, F118 / A7) and K2 (the standing default-budget timeouts, F74 / A6).
- **CL-946 stays OPEN.**

## 30. Step 1, part L (cycle 5) — where a blocked close's hours go now, and cycle 3's open question on J read (session A9, F257, 2026-12-04)

**Four-step: step 1 of 4 (cycle 5).** F257 was handed to A9 on 2026-12-04 (batch B-2026-12-04b, Hussain *"unpool 1"*,
ledger addendum 1609 item 12). Everything here is read-only, on the live record, measured on this tree's scripts.

**The queue today** (`tools/close_queue.py status`, 2026-12-04): 143 ahead of a new submit, 4.0 closes ended a day
against 15.3 submitted over 7 days, a median wait of 325 h, and the oldest waiting 15.0 days. That is worse than section
29's figures.

**M1, the runs since 2026-11-24** (`research/measure_cl946_close_backlog.py --since 2026-11-24 --json`, record 1,754
rows, newest 2026-12-04T11:33:20Z):
- 41 runs: 3 CLOSED (67.5 slot-h), 34 NOT_CLOSED (372.3 slot-h), 4 DIED (54.8 slot-h). The median run is 2.95 h.
- 329.8 slot-h were spent on NOT_CLOSED runs whose every red cause is someone else's (PEER, ENV, UNKNOWN), and 39.2 on
  runs with an OWN red.
- **The reds are diffuse, not concentrated.** 146 distinct red nodes across the 34 NOT_CLOSED runs. No node blocks more
  than 8 runs. The 40 most frequent reds fully explain only 7 of the 28 runs with reds. **Fixing a few shared reds cannot
  clear the queue**, which section 1's O7 could not yet show.

**M2, which check failed** (each NOT_CLOSED run's output under `data/governance/close_runs/`, its `BAD` lines, NOT RUN
lines excluded):

| Failing checks | Runs | Slot-h |
|---|---|---|
| G alone | 8 | 303.4 |
| T alone | 17 | 56.8 |
| A alone | 5 | 7.7 |
| B and R | 3 | 4.3 |
| A, L and T | 1 | 0.0 |

**G is 81% of the NOT_CLOSED hours in 8 runs**, each 16.6 to 63.7 h long over 111 to 509 selected gates. T fails
twice as often, and cheaply.

**M3, what blocked G** (the 8 runs' `BAD G` lines): 28 blocking gates, **23 TIMEOUT (82%)** and 5 RED. Attribution read
18 of them UNATTRIBUTED and 10 FOLD. 15 were GREEN at base, and 13 were new in the fold.

**M4, where a blocked G run's gate-hours go** (the per-gate lines `gate <path>: <verdict> rc <n> in <s> s`, the head
side being the lines before the first `base:` marker). These are summed gate-seconds, not wall-clock: gates share slots.
- The head side: 152.0 gate-h. The first gate that ends up blocking finishes after 29.8 gate-h.
- **After the head (the base side for the failing gates, and attribution's pairs): 314.6 gate-h, twice the head.**
- So the dominant cost of a blocked close is attributing its failing gates, which are mostly TIMEOUTs, pair by pair (990).

**Cycle 3's open question on J, read.** Section 22 held J (*"990 does not apply to a TIMEOUT, so a head TIMEOUT green
at base FAILS without attribution"*). Its stated reason was *"whether attribution of a TIMEOUT is what lets some closes
close ... was not read"*. Read now, over all 190 close-run outputs (51 CLOSED):
- In CLOSED runs, attribution cleared **20 TIMEOUT gates as NOT_FOLD in 10 runs** (16 GREEN at base, 4 absent at base).
- In NOT_CLOSED runs it cleared 35 more.
- **J is BROKEN on the record.** It would have turned up to 10 of the 51 closes that closed into NOT_CLOSED runs, and
  then into 1110 re-runs. J is dropped, not asked.

**A within-G stop, broken alone.** No option on record stops G at its first unexcused block (`FAIL_FAST` stops G only
when another check failed). Its ceiling on M4 is the head side after the first blocker (122.2 gate-h of 152.0).
- But the after-head phase (314.6) runs only for the gates that fail at the head. A stop at the first block would still
  have to attribute that one gate, and the others would surface on the next run, each paying its own close.
- A cluster with 2 to 6 blockers (M3) would need 2 to 6 runs to learn what one run tells it today.
- At a 325 h median wait a run, that multiplies the lag. **Broken on the round trips**, so it is not carried.

**What step 1 of cycle 5 leaves.**
- Every queue-side lever now on record is broken: sections 1, 7, 15, 24 and 29, and J and the within-G stop here.
- **The hours are TIMEOUTs and their attribution.** That is K1 (CL-990, F118 / A7: `health/gate_budgets.py` built in
  shadow 2026-12-01, 10 of 26 budgeted gates BREACHED on 2026-11-30, 212 timeouts, 363.2 gate-h) and K2 (the
  default-budget gates that never finish, the standing-reds route under F74).
- A budget is a ruled number (984), so re-budgeting is a ruling question. Measuring a breaching gate alone needs none
  (section 22).
- **No option for step 2 is carried from the queue side.** The route out is K1's measurement-alone of the breaching
  gates, which is CL-990's open residue. It goes to amos-assistant as a routing (who measures, under which cluster),
  not as a CL-946 build.

**Scripts (inline, read-only, as run 2026-12-04):** M2 to M4 and the J reading parse the close-run outputs with the
regular expressions quoted above. M1 is `research/measure_cl946_close_backlog.py` unchanged.

## 31. Step 1, part M (cycle 6: throughput) — where a close's hours go, how many gates it needs, and four options broken alone (session A9, F257, 2026-12-04)

**Four-step: step 1 of 4 (cycle 6).** Asked by amos-assistant for Hussain, 2026-12-04: *"let's consider more slots"*.
The ask: measure where a close's hours go (T, G and waits) and how many of G's gates each close needs. Then break
the options: (a) more close slots with gate slots raised together, (b) a gate-slot reservation for the nightly, (c) a
lighter G, (d) cure the slow and growing gates. A fresh trial follows in step 4, with gate-slot waits counted as a harm
with its own stop. Every reading below is read-only, on the live stores, 2026-12-04.

**The queue** (amos-assistant, 2026-12-04): 146 queued, 4.0 ended a day against 15.9 submitted, a median wait of 325 h,
and the oldest waiting 15.2 days.

**M5, where a close's hours go since 11-29** (`tools/close_phases.py --since 2026-11-29 --json`, 31 runs, plus each
run output's `gate-slot WAIT` lines, the largest wait per gate):

| Phase | Hours |
|---|---|
| verify, in all | 105.1 |
| T | 38.9 |
| G head | 50.9 |
| G base | 28.1 |
| G attribution | 48.2 |
| gate-slot waits (the largest wait per gate, summed) | 31.5 |

- 2,208 gate runs, of which 300 were TIMEOUT (14%), for 365.6 summed gate-hours.
- 25 of the 31 runs ended at T within about 1 h. The other 6 ran G, each with **141 to 575 gate runs**: F202, F183,
  F164 twice, F87, F125 and F100.

**M6, how many gates a close needs: selection breadth on the import graph** (`release_gates.gate_index` today, 633 gates,
against each gate's DIRECT imports, `release_gates.gate_modules`, and those plus one hop of `module_graph`):
- **160 of the 838 reached modules each select 400 or more gates transitively.** They are a densely connected core,
  held together by package `__init__` imports. Examples (transitive / direct importers):
  - `research/__init__.py`: 584 / 192
  - `research/holdout_discipline.py`: 583 / 4
  - `contracts/regime.py`: 582 / 0
  - `runtime/session_calendar.py`: 582 / 13
- A close touching any core module selects about 580 gates. That is the 500-gate closes.

| Selection rule | Median gates for a core module | Mean gates, all 838 modules |
|---|---|---|
| transitive closure (today) | 581 | 143.6 |
| depth at most 2 (direct import, or one hop further) | 19 | 13.1 |

**M7, how far a real regression sits from the gate that caught it** (`data/governance/gate_verdicts.jsonl`, source
`attribution`, side head: 1,254 rows over 299 commits). A regression is a gate GREEN at a commit's parent and RED at the
commit (TIMEOUT excluded). Distance is from the commit's changed files to the gate over `module_graph`:
- **8 regressions on the record:** distance 1 in 5, distance 2 in 2.
- 1 could not be placed (`mc_f52_executor_writes`, commit da3d8f64, changing `health/benchmark.py` and
  `tools/fold_clusters.py`). `module_graph` omits `tools/`, which the selector's closure reads.
- None was observed at distance 3 or more. **N = 8 is small.** It supports a pre-registration (E), not a decision.

**M8, the machine:** 32 cores and 64 logical processors, at about 45% CPU busy with 148 python processes (one sample).
60.1 GB of 127.4 GB memory free.

**The options, each broken alone.**

**(a) More close slots, with gate slots raised together.**
- *For:* the CPU has headroom (M8).
- *Breaks:*
  - Some timeouts are load, measured. R-CL990-1 section 6 found f46, f56 and f21 GREEN under budget alone and TIMEOUT in
    the lanes. More concurrent gates raise exactly those.
  - Trial E (section 15) stopped at 3 slots, and its measure was confounded (outcome mix; slot waits on the nightly).
  - It multiplies whatever G costs: at about 580 gates per core-touching close, a third close slot is about 580 more
    gate runs competing for the same pool.
- **Breakable, not broken:** only a trial that counts timeouts and slot waits per gate-hour, alone against loaded,
  can say whether the added slots produce verdicts or timeouts.

**(b) A gate-slot reservation for the nightly.**
- *What it does:* protects the promotion (1079's one full proof), which was cut at PT3H on 12-01 (CL-1029).
- *Breaks:* it adds no close throughput. Every slot reserved for the nightly is one the closes lose at night, so it is
  zero-sum for the queue.
- **Broken as a throughput lever.** It is kept as a guard any slot increase must carry, so that (a) cannot starve the
  promotion.

**(c) A lighter G: only gates whose code or stores the cluster touched, read as import depth at most 2.**
- *For:* about 11x fewer gate runs (M6). It also shrinks G base and G attribution, which run only on the head's
  failing gates.
- *Breaks:*
  - Safety: a regression three or more imports away is not selected (M7: none observed, N = 8, one unplaced).
  - Stores: a gate that reads a store the cluster's code writes, with no import edge, is missed. The unplaced regression
    may be that case.
  - Rulings: the selection is CL-591's rule (`gate_closure`, the import closure), and 937 has the close re-run
    `release_gates.select`'s selection. A narrower selection is a ruling question, so it is PROVISIONAL.
  - Its safety net is 1116: the nightly promotion runs every gate, so a deeper regression surfaces within a night. Its
    culprit is then found by the existing red-cause route, not by the close.
- **Survives step 1, conditional on a safety measure the trial must make:** the share of nightly-caught regressions
  that a depth-2 close would have missed.

**(d) Cure the slow and growing gates.**
- *Measured alone* (this cycle's solo runs, `gate_copy.run`, cap 2x in-process):
  - `mc_cl404_receipt_chain_anchor`: TIMEOUT even at 2x (over 6,064 s, budget 3,032).
  - `mc_cl242_sitting_reach`: RED by a MemoryError in its own process (`run_l3`, `re.split` over the 11.3 MB ledger),
    with 60 GB free.
  - `mc_cl460_label_drift` and `mc_executor`: running.
- *Breaks:* materiality. These gates are four of 633. Each cure saves its own budget in every close that selects it,
  but it does not change the selection breadth that makes a close run about 580 gates.
- **Survives as a per-gate build (CL-990's residue), not as the throughput lever.**

**What step 1 of cycle 6 leaves.**
- (c) is the one option that cuts G's work by an order, and its safety rests on the nightly.
- (a) may add throughput, but only a trial with a timeout-and-wait stop can tell.
- (b) is a guard, not a lever.
- (d) continues as CL-990's residue.
- Step 2 grades the sources on shallow versus transitive selection. A research leg is running.

**Scripts (inline, read-only, as run 2026-12-04):**
- M5: `tools/close_phases.py --json`, then the `gate-slot WAIT` and `gate ...: VERDICT rc .. in .. s` lines of each run
  output.
- M6: `release_gates.gate_index`, `gate_modules` and `module_graph`.
- M7: the attribution rows paired by `git rev-parse <c>^`, and `git show --name-only`, as distance over `module_graph`.

## 32. Step 2 (cycle 6) — graded sources on shallow against transitive test selection (session A9, F257, 2026-12-04)

**Four-step: step 2 of 4 (cycle 6).** Fetched 2026-12-04 by a research-leg agent under this session's brief. The PDFs
were read in full text; Machalica was read as full HTML (ar5iv). Grades are addendum 411's scale. Industry papers are
peer-reviewed but not replicated, and their authors sell nothing, so they are graded B, with the reason given.

| Grade | Interest | Source | Quote (verbatim, full text) | Bears on | Scope limit |
|---|---|---|---|---|---|
| B (peer-reviewed industry track, Google data, not replicated, sells nothing) — **ARGUES THE OTHER WAY** | none sold | Memon et al., "Taming Google-Scale Continuous Testing", ICSE-SEIP 2017 | *"This shows that most of our non-flaky edge test targets have MinDists between 5 and 10."* / *"we could save 42% and 55% resources if we executed only test targets within MinDist=10 and MinDist=6, respectively. We also note that for this simulation we did not miss a single breakage or fix."* | On Google's graph a depth-2 cut would drop most breaking targets; cuts at 6 and 10 lost none | Bazel package graph, one month in 2016, post-submit; a hop there is not a Python import hop; the authors say the relationships *"may not generalize"* |
| A-candidate (peer-reviewed FSE; replication not checked) — **ARGUES THE OTHER WAY** | none sold | Legunsen et al., "An Extensive Study of Static Regression Test Selection", FSE 2016 | *"any RTS technique can be simply made faster by not selecting to run some tests, but then it risks missing regressions."* / *"An unsafe RTS technique is bad in a non-obvious way because it can be deceivingly fast but risk missing regressions"* | Safety is defined as the full transitive closure; static closure was unsafe in only 0.2% of revisions (reflection) and imprecise in 33.0% | 22 single-module Java projects; no depth-limited selection tested |
| A-candidate (peer-reviewed ISSRE; replication not checked) | none sold | Gyori et al., "Evaluating Regression Test Selection Opportunities in a Very Large Open-Source Ecosystem", ISSRE 2018 | *"various class-level RTS variants select, on average, 7.8%–17.4% of tests selected by project-level RTS."* | Where closure selects nearly everything, the measured remedy is a FINER dependency unit, keeping the closure transitive: about 10x fewer | Maven Central; selection ratios only, no miss measurement |
| B (peer-reviewed industry track, Facebook data, not replicated, sells nothing) | none sold | Machalica et al., "Predictive Test Selection", ICSE-SEIP 2019 | *"we can catch over 95% of individual test failures and over 99.9% of faulty code changes."* / *"Note that any faulty change that makes it into the master branch will be detected in the stabilization stage."* / on distance: *"although important, it is not sufficient to conduct accurate test selection on its own."* | Industry accepts unsafe pre-merge selection when a full post-merge run is the net | Facebook monorepo, learned selector, not depth-k; backstop runs every few hours |
| B (peer-reviewed FSE, Google dataset, not replicated, sells nothing) | none sold | Elbaum, Rothermel and Penix, "Techniques for Improving Regression Testing in Continuous Integration Development Environments", FSE 2014 | *"Since delayed test suites are eventually executed during post-submit testing, delayed faults are still detected later"* | A full post-submit run carries the faults a pre-submit selection defers (20 to 30% of failing suites there) | Selection by failure history, not distance; post-submit latency 1.2 to 2.5 h |
| abstract-only, **NOT USED** | — | Shi, Zhao and Marinov, "Understanding and Improving Regression Test Selection in Continuous Integration", ISSRE 2019 | — | — | search snippet only |

**What step 2 changes against step 1.**
1. **(c), a depth-2 cut, is weakened.** The one large dataset that measures distance against failure (Memon) puts most
   breaks at 5 to 10 hops. Our 7 of 8 at distance 2 or less is a small sample on a different graph. A depth cut is not
   adoptable on our 8.
2. **The literature's remedy for a dense closure is a finer unit, not a shorter radius** (Gyori, Legunsen). Here that
   means cutting the `__init__` re-export edges that make 160 modules select about 580 gates, or tracing the imports a
   gate actually loads at run time. That is grade E: pre-register before relying on it.
3. **Every practitioner source runs a full post-merge pass as the net, and accepts unsafe selection only before it**
   (Machalica, Elbaum, Memon). That is the shape of Hussain's batched close (amos-assistant, 2026-12-04): one full
   suite and G on the tip per cycle, with per-cluster cheap checks, and culprit-finding only on NEW failures.
   - Cycle 4 (sections 25 to 29) replayed a batched read and found 2% G-clean. It did so with each cluster's window
     reaching back to its earliest fold commit, and with linear-pair attribution costed per window.
   - The new design bisects only NEW failures against the last green batch tip, one test or gate at a time (log2 of
     the commits). That is a different design, owed its own step 1.
4. **What no source answers:**
   - the miss rate of a depth-k cut on a Python import graph;
   - how a NIGHTLY (not hourly) net changes the cost of a deferred miss;
   - whether simulation gates behave like unit tests for selection.

**The next act (cycle 6 step 1, continued):** the batched close as Hussain directed. Its own measurements go in a
section of their own: the known-failure baseline, the commits per batch window, the bisection cost per new failure,
and the edges amos-assistant named (flaky or ENV, two clusters on one test, a commit outside any cluster, live-store
tests).

## 33. Step 1, part N (cycle 6) — the BATCHED close as Hussain directed it, measured and broken alone (session A9, F257, 2026-12-04)

**The design, as amos-assistant relayed it** (Hussain, 2026-12-04: *"give it to A9 and also see how we can run it so we're
able to check exactly which cluster is failing as im sure it is possible we just have to be logical with this"*):
- one full suite and G run on the tip per cycle;
- each queued cluster's cheap checks (R, B, A, L, H);
- on red, subtract the known-failure baseline. Bisect each NEW failure over the commits since the last batch tip,
  running only that test or gate. The first bad commit names the cluster (safe_commit stamps each commit's session).
  Cross-check the impact. Every other cluster closes.

**How it differs from cycle 4's W3n (sections 27 to 29), which failed:**
- W3n's window for a cluster reached back to the night before its EARLIEST fold commit. Its blocks were every red in
  that window (median 7 per job), found by linear pairs, and only 2.1% of clusters read G-clean.
- Here the window is ONE batch: the previous tip to this tip. Only failures NEW in it are bisected, and each is
  bisected for its own first bad commit.
- A red standing at the previous tip is the baseline. It blocks no one but its OWNER: the row `red_routing` names
  (CL-958), whose cluster cannot close while it stands. That is ruling 937's own reading at batch width: *"RED on both
  is NAMED with its fault id and never blocks"*.

**M9, the baseline and the new failures per night** (`gate_verdicts.jsonl`, source `release_gate`, 10 promotion runs,
11-24 to 12-04; commits by `git rev-list --count prev..tip`):

| Night | Commits since the previous tip | Bisection steps (ceil log2) | New GREEN->RED | New GREEN->TIMEOUT | Bisect gate-h, RED (median time) | TIMEOUT (at its slowest) |
|---|---|---|---|---|---|---|
| 11-25 | 2 | 2 | 1 | 2 | 0.2 | 2.1 |
| 11-26 | 0 | 0 | 0 | 8 | 0 | 0 |
| 11-27 | 0 | 0 | 0 | 3 | 0 | 0 |
| 11-28 | 0 | 0 | 2 | 0 | 0 | 0 |
| 11-29 | 1 | 1 | 1 | 5 | 0.1 | 1.3 |
| 11-30 | 100 | 7 | 6 | 14 | 2.0 | 53.2 |
| 12-02 | 238 | 8 | 4 | 11 | 1.3 | 32.6 |
| 12-03 | 450 | 9 | 5 | 2 | 0.2 | 4.6 |
| 12-04 | 210 | 8 | 4 | 5 | 12.6 | 24.9 |
| **all** | | | **23** | **50** | **16.5** | **118.6** |

- **The baseline is never green.** 131 to 199 gates are non-GREEN every night, and the count is rising (135 on 11-24,
  199 on 12-04). There is no "last green tip"; the baseline must be the previous batch's own failures.
- **Bisecting new REDs is cheap:** 23 in 9 nights, 16.5 gate-h in all, under 2 h a night. Today a single blocked close
  spends up to 315 gate-h in attribution (section 30, M4).
- **New TIMEOUTs are the costly and noisy half.** 50 in 9 nights, 118.6 gate-h if bisected at their slowest. 13 of the
  50 (and 2 REDs) appeared on nights with NO new commit (11-26, 11-27, 11-28: the same tip f1519d91). Those are
  load, flake or live state, and **no bisection may name a cluster for them**.
- Trunk volume: 98 to 401 first-parent commits a day (11-29 to 12-04), so a nightly window is 7 to 9 bisection steps.
- Gate times on the record: median GREEN 26.4 s per gate (median over gates), p90 666 s.

**The edges amos-assistant named, each read against the record.**
- **Flaky or ENV.** Measured: 15 of 73 new failures appeared with zero commits. Rule: before bisecting, re-run the gate
  at the tip ALONE (R-CL990-1's solo method). GREEN alone means load or flake: not attributed, counted. A RED that
  fails at both the culprit and its parent is ENV, not the cluster's.
- **TIMEOUT.** Never bisected on a lane TIMEOUT. A TIMEOUT that reproduces alone is GROWTH: CL-990's route
  (A7's cures, section 30), not a cluster's red, unless its bisection at twice the cap finds a first bad commit.
- **Two clusters breaking one test.** Bisection finds the FIRST bad commit, so a second culprit is masked while the
  first stands. Rule: after the culprit, re-check the gate at the culprit's next commit on the trunk. The masked
  second culprit surfaces in the next batch at worst. One night's delay, stated.
- **A commit outside any cluster** (the assistant's, a ledger-only or door commit): the culprit is NAMED with its
  session and logged through the door. No queued cluster is blamed.
- **A live-store test or gate** (one that declares live state, 1113): its result moves with the stores, not the
  commit. It is never bisected. It is read as today: run at the verdict, owned by its row.

**Broken alone.**
- *Breaks on TIMEOUTs if they are bisected:* 118.6 gate-h, mostly noise. Answered by the solo re-run rule. Its cost is
  one solo run per new TIMEOUT (50 in 9 nights at about the gate's time). Bounded, stated, and measured in the trial.
- *Breaks on the never-green baseline if ownership is missing:* a baseline red with NO owning row blocks no one and
  stays named (HC.release.promotion names each UNOWNED red nightly, CL-958). That is today's reading, not a new gap.
- *Breaks on CL-572/773 if the submit is not the act:* the owner's submit ENROLS the cluster in the next batch. The
  verdict is read at the batch.
- **Survives step 1.** Its cost is one full suite and G per night (the promotion already runs it, 1079), the cheap
  checks, and bisection of the new REDs (under 2 gate-h a night measured). Against that, today's closes take 2 slots
  around the clock.

## 34. Step 3 (cycle 6) — the options refined, and the recommendation (session A9, F257, 2026-12-04)

**Four-step: step 3 of 4 (cycle 6).** Built on sections 31 to 33.

| Option | What it is | Breaks (steps 1 and 2) | Carried |
|---|---|---|---|
| (a) more close slots, with gate slots | 3+ close slots, gate slots raised with them | load-driven timeouts (R-CL990-1 s6); multiplies ~580-gate G runs | only as a trial arm, never alone |
| (b) nightly gate-slot reservation | slots held for the promotion | zero-sum for closes | as a GUARD on any design that adds load |
| (c) depth-2 selection | gates within 2 imports | Memon 2017: breaks at 5-10 hops; our N = 8 | dropped as the lever; a finer unit is E, later |
| (d) cure slow and growing gates | CL-990 residue | four of 633 gates | continues per gate, beside |
| **(e) the batched close (Hussain)** | one full run on the tip per batch, cheap per-cluster checks, new REDs bisected to a commit | TIMEOUT noise and ENV, answered by the solo re-run rule | **recommended** |

**RECOMMENDATION: (e), the batched close, PROVISIONAL R-CL946-5, built in SHADOW first.**
1. **The batch reads the nightly promotion's own run** (1079: the one full proof). No second full run is added, and
   (b) holds by construction.
2. **The enrolment and the verdict.** A cluster enrols at submit (today's cheap checks run at submit, as now). Its
   verdict is read at the first batch whose tip holds all its commits. R, B, A, L and H are re-read there, in minutes.
3. **The attribution.**
   - A failure NEW against the previous batch is re-run alone at the tip first. GREEN alone is load: counted, not
     attributed.
   - A RED that reproduces is bisected over the window, running only that gate or test, at twice its cap. The first
     bad commit's `Commit-Session` trailer and the claim ledger name the cluster.
   - The impact cross-check: the culprit commit's paths must be in the gate's or test's closure. Otherwise the culprit
     is UNATTRIBUTED and named, and blocks no one.
   - Then the culprit's next commit is re-checked.
   - ENV (red at both the culprit and its parent) and live-state nodes are never attributed.
4. **The result.** The batch closes every enrolled cluster with no culprit and no owned baseline red. Only the culprit's
   close reads red, with its node, its commit and the bisection log.
5. **Shadow first, two weeks.** The batch writes its list beside today's queue and closes nothing. The trial measures
   whether its attribution is right before any verdict depends on it (section 27's lesson: an untested bisection's
   UNKNOWN rate).

**The rulings it touches, each asked (none assumed):**
- **937:** today the close re-runs each cluster's selection at its fold head and base. The batch reads one run at the
  tip. Its base-red reading is the same rule at batch width.
- **990:** linear pairs give way to bisection (cycle 4 raised the same).
- **1110:** the automatic re-run of an all-PEER close becomes the next batch.
- **773 / CL-572:** the submit stays the owner's act, as enrolment.

**The break-test of the recommendation (the seven items):**
- **Reused holdout and hindsight labels:** the measurements read 11-24 to 12-04, which this recommendation was built on.
  The shadow trial reads only batches after its pre-registration.
- **Small N:** 9 promotion nights and 23 new REDs. The shadow trial's floor is set in step 4.
- **Uncounted trials:** this is cycle 6 of CL-946. Cycles 1 to 5 each failed their own rule, and each is on record.
- **Cost differences:** bisection under 2 gate-h a night measured, plus one solo re-run per new failure (73 in 9
  nights). Both are counted against the slots in the trial.
- **A settled ruling it re-opens:** 937, 990, 1110 and 773, each asked above as part of R-CL946-5.
- **An existing module it duplicates:** none. It reads the promotion (`promotion.py`), the verdict store
  (`gate_verdicts`), red routing (`red_routing`, CL-958), the solo harness (`gate_copy.run`) and the commit trailers.
  What is new is the batch reader and the bisector.
- **What would overturn it:**
  - in shadow, the bisection names a culprit that the impact check refutes in more than a pre-registered share;
  - or the share of enrolled clusters the batch would close, against today's queue over the same days, is not
    materially higher.

**What it does not claim:** the throughput gain is not measured. The 146-deep queue draining in one night is the
design's intent, and the shadow trial measures it.

## 35. Step 4 (cycle 6) — pre-registration of the batched close in SHADOW (committed alone, before any build or gate code) (session A9, F257, 2026-12-04)

**Four-step: step 4 of 4 (cycle 6), the pre-registration.** It fixes, before any code exists:
- what the shadow batch computes;
- what the gate `scripts/mc_cl946_batched_close.py` plants;
- what the shadow trial reads, and what decides it.

amos-assistant, 2026-12-04: *"Go to step 4 and the shadow build. I'll carry the four rulings it touches (937, 990, 1110,
773/CL-572) to Hussain with the shadow result, not before."*

**What the shadow batch computes, for each nightly promotion run P_n after the build lands** (it writes a record, and
closes nothing):
1. The window is the first-parent commits P_(n-1).commit..P_n.commit.
2. NEW failures: gates (and, where the nightly records them, tests) non-GREEN at P_n and GREEN at P_(n-1).
3. Each NEW failure is re-run ALONE at P_n's commit through `gate_copy.run`, at its own budget:
   - GREEN alone means LOAD: counted, never attributed.
   - TIMEOUT alone means GROWTH: routed to CL-990, never attributed to a cluster.
   - RED alone is bisected.
4. The bisection runs over the window's commits, only that gate, at twice its cap. It yields the first bad commit C:
   - Its parent C^ must read GREEN.
   - A RED at both C and C^ (a re-run disagreeing with the window's ends) is ENV.
   - A gate that declares live state (1113) is never bisected.
5. Impact: C's changed paths must intersect the gate's closure (`release_gates.gate_index`). Otherwise the culprit is
   UNATTRIBUTED.
6. The culprit's cluster comes from C's `Commit-Session` trailer and the claim ledger (`fold_claims`). A commit with no
   cluster is NAMED.
7. The masked-second-culprit check: the gate is run at C's next first-parent commit. RED there with C's fix absent is
   inconclusive and is recorded, never re-bisected the same night.
8. For every cluster whose close is QUEUED (`close_queue.jsonl`) and whose commits all lie at or before P_n, the batch
   writes:
   - CLOSABLE: no culprit, no owned baseline red (`red_routing`'s owner is the cluster's row), and its cheap checks R,
     B, A, L and H passing;
   - or BLOCKED, with the culprit node and commit, or the owned baseline red, or the failing cheap check.

**The gate, `scripts/mc_cl946_batched_close.py`.** It is committed ALONE after this section and before any scored read.
It runs the batch's pure functions on synthetic windows: a planted repository of 16 commits, with gates as small
scripts. Plants (each must read RED on a naive reader and be handled right by the batch):
- **P1, a planted culprit:** a gate turns RED at commit k of 16. The bisection must name k, and only k's cluster
  BLOCKED.
- **P2, ENV:** a gate RED at both ends with no change. Never attributed.
- **P3, LOAD:** a gate that is non-GREEN in the lane and GREEN alone. Never attributed.
- **P4, an empty window:** zero commits and a new failure. No attribution.
- **P5, an impact miss:** the first bad commit touches no path in the gate's closure. UNATTRIBUTED.
- **P6, a commit outside any cluster:** NAMED, and no cluster BLOCKED.
- **Twin:** an all-GREEN window, where every enrolled cluster is CLOSABLE.
- Seeds 946 and 20261204 (fixed), and the run day (fresh). Each draws the planted k and the cluster assignment.
- **VOID** if any plant reads wrong or the twin reads red. Repaired under a new pre-registration, never in place.

**The shadow trial: what it reads and what decides it.**
- **Floor:** at least 10 promotion nights with a batch record, and at least 10 NEW REDs bisected in all. Below either,
  the trial is VOID by count and runs on. It does not decide.
- **H1, attribution holds:** of the bisected REDs, the share whose culprit is refuted is at most **20%**. A refutation is
  the impact check failing, the masked-second check RED, or a later re-run of the gate at C^ reading RED.
  - Basis, chosen a priori: Machalica 2019 (section 32) targets 95% individual recall with a full net behind it. A 20%
    refutation ceiling on a nightly net is looser by design and stated so; it is not that paper's figure.
- **H2, materiality:** over the same nights, the share of enrolled queued clusters the batch reads CLOSABLE is at least
  **3x** the share of today's finished close runs that CLOSED.
  - Today's share: 3 of 41 since 11-24 (section 30, M1).
  - Basis, a priori: under 3x the queue is not materially faster, given the cheap checks' own failures (A, B and R,
    9 of 34 NOT_CLOSED runs, section 30, M2).
- **H3, cost:** the batch's solo re-runs plus bisection are at most **10%** of the same nights' promotion gate-hours.
  - Basis, a priori: the promotion is 1079's one full proof, and a tenth of it is the most a shadow may borrow.
- **HARM STOP (its own, read nightly):** if the nightly promotion is cut (PT3H) on a night the batch ran inside its
  window, or the promotion's summed gate-slot waits rise above 1.25x their median over the 7 nights before the build,
  the shadow STOPS.
  - The bisection is then moved outside the promotion's window, and the move is recorded and never folded into H1-H3.
- **Reading:**
  - H1 and H2 pass, and H3 holds or is stopped: R-CL946-5 goes to Hussain with the record (amos-assistant carries it).
  - H1 fails: no ask, and the bisection's design goes back to step 3.
  - H2 fails: the batch is not material, and that is the finding (R3).
- **Uncounted trials:** this is cycle 6 of CL-946 (cycles 1 to 5 failed their rules, on record). This pre-registration
  is the cycle's one scored trial.

**What the build is (stated so the shadow cannot exceed it):**
- a pure batch reader and bisector in `adaptive_apex/governance/batch_close.py`;
- a CLI `tools/batch_close.py` that writes `data/governance/batch_close.jsonl` through the estate's locked append;
- tests with plants and twins.

It closes nothing, edits no close record, and runs only when called (by hand or by the nightly in a later act). Wiring
it into the nightly is a separate act, carried with the shadow's first run.

## 36. The shadow BUILD and its gate (cycle 6, R-CL946-5 PROVISIONAL) (session A9, F257, 2026-12-04)

Hussain said "yes" to the shadow build (amos-assistant, 2026-12-04: *"Nothing changes how clusters actually close until
he rules on the shadow result together with 937, 990, 1110 and 773/CL-572"*). Built exactly to section 35.

**What landed.**
- 28dcb78f: `adaptive_apex/governance/batch_close.py`, the pure reader and bisector. It reuses `red_cause.find_turn`
  for the bisection and adds no second search. A red at the window's start, or at the located commit's parent on the
  confirming re-run, reads ENV. Impact is checked against `release_gates.gate_index`. The cluster comes from
  `Commit-Session` plus the newest claim on or before the commit's day.
- 28dcb78f: `tools/batch_close.py`, the CLI. It reads `promotion_acts`, `gate_verdicts` (source `release_gate`),
  `close_queue` and the claim ledger. Solo runs and 2x-cap probes go through `gate_copy.run`. It writes one line to
  `data/governance/batch_close.jsonl` by locked append. It closes nothing and writes no gate verdict.
- 28dcb78f: `tests/test_cl946_batched_close.py`, the plants P1-P6, P2b, live state and the twin. They fail on HEAD
  (module absent): 11 collected, 11 passed on the build. Focused (`suite_time.py focused`, 4 paths): 11 collected,
  11 passed; no changed path is in a standing loop's reach.
- df520e27: `scripts/mc_cl946_batched_close.py`, committed ALONE. Before that commit it was smoke-run on UNSCORED seeds
  1 and 2 only. The first smoke found a bug in the gate's own set-up: P4's empty window must carry a failure that
  reproduces at the tip, or it reads LOAD. It was fixed before the commit; no scored seed had run.

**The gate's scored run** (after df520e27, `--run-on 2026-12-04`): **GREEN.**

| Seed | P1 (k, named, blocked) | P2 | P3 | P4 | P5 | P6 | Twin |
|---|---|---|---|---|---|---|---|
| 946 | k=12, 12, F0 only | ENV | LOAD | UNKNOWN | UNATTRIBUTED at 6 | NAMED at 7 | all CLOSABLE |
| 20261204 | k=12, 12, F3 only | ENV | LOAD | UNKNOWN | UNATTRIBUTED at 6 | NAMED at 4 | all CLOSABLE |

- A P1 bisection took 8 probes in a 16-commit window. The naive reader (blame the newest commit) is wrong on every plant.
- **The fresh leg collapsed:** the run day 20261204 IS a fixed seed, so the fresh leg repeated it. CL-1004 names this
  collapse; it is not a pass. The fresh leg is owed on a run day after 2026-12-04, and it is recorded with the
  shadow's first night.

**The first read of the record** (`tools/batch_close.py --dry-run --no-runs --no-cheap`, no gate run):
- Night 2026-12-03 (1a251a24) against 2026-11-30 (a2ccc15f): 688 first-parent commits, 23 new failures, 145
  baseline reds, 120 queued closes enrolled.
- The 12-02 night carries no gate record in `promotion_acts`, so the window spans two nights. A 688-commit window is
  14 probes, `red_cause.MAX_PROBES` exactly. A longer gap reads UNKNOWN by budget.

**Two findings for the trial, stated before it starts (R3: the check is not changed in the build's act).**
1. **H1's masked-second clause cannot discriminate.** Section 35 step 7 and H1 count "the masked-second check RED"
   as a refutation. But the gate reads RED at the culprit's next commit whenever the window did not revert the
   culprit, which is the normal case. Read literally, H1 refutes nearly every true culprit. The build records that
   reading as `masked_next: "RED (inconclusive)"` and decides nothing on it. **The clause needs a repair
   pre-registration before H1 is scored** (section 35's own rule: never in place). The other two refutations, the
   impact miss and a later RED at C^, stand.
2. **The cost of a probe is an estate copy.** Each solo run and each bisection probe goes through `gate_copy.run`,
   minutes of copying before the gate runs (`research/R-CL594-CL605-tree-lifecycle-and-gate-copy.md`). Take
   12-03's 23 new failures: if most reproduce alone at up to 14 probes each, that is hundreds of copies.
   - **H3 (at most 10% of the promotion's gate-hours) is at real risk.** That is the trial's to measure, not
     assumed away.
   - A cheaper probe (one copy per commit, every failing gate run in it) is E, and would be its own pre-registration.

**Not done here (each a separate act, as section 35 says):** wiring the CLI into the nightly, and the first scored
shadow night. Until then the trial has 0 of its 10-night floor.

RULINGS: R-CL946-5 (the batched close, shadow first; touches 937, 990, 1110, 773/CL-572) stays PROVISIONAL. Hussain
said "yes" to the shadow BUILD only; the ruling is asked with the shadow result. The H1 repair is a new
pre-registration, not a ruling.

## 37. Repair pre-registration of H1 (CL-1081), committed alone before any scored shadow night (session A9, F257, 2026-12-04)

**Why (CL-1081, logged through the door).** Section 35 counts "the masked-second check RED" as a refutation of a
bisected culprit (step 7 and H1). That check reads RED at the culprit's next commit whenever the window did not
revert the culprit, which is the normal case. On the gate (df520e27, seeds 946 and 20261204), every correctly named P1
culprit read it RED. A clause that fires on right answers cannot reject a wrong one. Section 35's own rule is to repair
it under a new pre-registration and never in place. **No shadow night has been read** (0 of the floor), so this repair
sees no trial data.

**What changes. Only this; every other clause of section 35 stands as written.**
- **H1, repaired.** Of the bisected REDs, the share whose culprit is REFUTED is at most **20%** (the figure and its
  basis unchanged, section 35). A refutation is one of:
  - (i) the impact check failing (UNATTRIBUTED);
  - (ii) a later re-run of the gate at the culprit's parent C^ reading RED (ENV after the fact);
  - (iii) NEW: the culprit's cluster, once the gate is GREEN again on a later night, had NO commit in the window from
    that night back to the culprit that touches the gate's closure. A fix came from elsewhere, so the named cluster
    was not the cause.
  - Basis for (iii): chosen a priori. A true culprit's cluster is, in the commonest case, the one that repairs it. A
    repair by another session is evidence against the attribution, though not proof, and it is read only once the
    gate is GREEN again. A culprit whose gate is still red at the trial's end is not scored on (iii).
- **The masked-next reading** (step 7) is RECORDED and never a refutation. It reads RED (inconclusive) or GREEN. A GREEN
  at C's next commit with no revert of C is recorded as a FLAKE signal, counted beside H1, not in it.

**The gate.** `scripts/mc_cl946_batched_close.py` (df520e27) is unchanged. Its plants test the attribution's labels,
not H1's scoring, and none of them reads the masked clause.

**Uncounted trials.** This is a repair of cycle 6's one scored trial before it starts, not a second trial.

## 38. Step 1 (cycle 7) — where a batch can run without contending with the promotion (session A9, F257, 2026-12-07)

**Four-step: step 1 of 4 (cycle 7).** The shadow is HARM-STOPPED (3c372d81; the correction under addendum 1637). On
12-05 and 12-07 the nightly launched the batch seconds before it started the attempt, so the two always ran together.
The 12-05 attempt was LOST. amos-assistant, 2026-12-07: *"then the new step 3 on CL-946 (run after the attempt ends,
or on idle slots only), re-registered fresh."*

**M10, the promotion's own window** (`data/governance/promotion_runs/<day>.log`: the first UTC stamp is its start, and
the file's last write is its end; next start taken as about 03:30Z, the nightly's measured launch):

| Day | End | Free until the next nightly (h) |
|---|---|---|
| 11-22 | 21:56 | 5.6 |
| 11-23 | 22:22 | 5.1 |
| 11-24 | 18:12 | 9.3 |
| 11-25 | 17:56 | 9.6 |
| 11-26 | 23:13 | 4.3 |
| 11-27 | 19:48 | 7.7 |
| 11-28 | 18:27 | 9.1 |
| 11-29 | 19:28 | 8.0 |
| 11-30 | 21:44 | 5.8 |
| 12-02 | 16:34 | 11.0 |
| 12-03 | 22:17 | 5.2 |
| 12-04 | 22:23 | 5.1 |
| 12-05 | 13:26 (LOST) | 14.1 |
| 12-06 | 15:42 | 11.8 |
| 12-07 | 11:42 | 15.8 |

- Attempts start 02:50Z to 06:00Z and run 8 to 19 h. **The free window after one is 4.3 to 15.8 h, median 8.0 h.**
- **The batch's measured cost** (both runs inside a window, so an upper reading): night 12-04 took 25,616 s (7.1 h),
  9 new failures, 210 commits. Night 12-06 took 8,066 s (2.2 h), 5 new failures, 365 commits.
- At 7.1 h, night 12-04's batch would NOT fit 6 of the 15 windows above.
- **Measured 2026-12-07 at about 12:00Z** (the machine probe's load reading): with no attempt running, 0 gate slots
  were held and 0 closes ran. Closes and the batch compete for the same 4 slots outside the window, but no promotion
  does.

**What this says for step 3 (not decided here):**
- "Run after the attempt ends" fits only with a stop deadline before the next nightly, and with RESUME, since one
  night's batch can exceed a window.
- "Idle slots only" needs a reading of the slots before each probe. `gate_slots.holders` gives it (used by the
  machine probe, CL-1087).
- Both must also yield to closes, which hold the same slots.

## 39. Step 2 (cycle 7) — graded sources on running a batch in another job's gaps (session A9, F257, 2026-12-07)

**Four-step: step 2 of 4 (cycle 7).** Gathered by a research-leg agent this session. The depth read is stated per row.

| # | Source | Depth | Finding | Scope | Grade |
|---|---|---|---|---|---|
| 1 | Litzkow, Livny, Mutka, "Condor: A Hunter of Idle Workstations", UW TR730, 1987 (http://digital.library.wisc.edu/1793/58896) (NOT USED: a scanned PDF with no text read) | none | not read | | n/a |
| 2 | UW, "Hunting for wasted computing power" (https://chtc.wisc.edu/doc/WiscIdea.html) | SECONDARY | when the owner returns the job "must be interrupted and moved"; without a fresh checkpoint that "can mean losing up to an hour's work" | institutional narrative, desktop era | C |
| 3 | HTCondor admin manual, policy configuration (https://htcondor.readthedocs.io/en/latest/admin-manual/ep-policy-configuration.html) | PRIMARY (partial) | PREEMPT is true when "the resource owner has started using the" machine; MaxJobRetirementTime "determines how long to wait" | the tool's own specification, not evidence it works | B (open-source project documenting its own tool; sells nothing) |
| 4 | Ryu & Hollingsworth, "Linger-Longer", SC98 (https://www.cs.umd.edu/users/hollings/papers/sc98.pdf) | PRIMARY (garbled text) | "improve the throughput of foreign jobs on cluster by 60% with only a 0.5% slow-down of foreground jobs", the parallel case only at local CPU use "20% or less" | trace-driven simulation; memory and cache not measured | A (replication not verified) |
| 5 | Mu'alem & Feitelson, IEEE TPDS 12(6), 2001 (https://cris.huji.ac.il/en/publications/utilization-predictability-workloads-and-user-runtime-estimates-i/) | ABSTRACT | "Backfilling actually works better when users overestimate the runtime by a substantial factor." | IBM SP2 logs, parallel jobs | A |
| 6 | Tsafrir, Etsion, Feitelson, IEEE TPDS 18(6), 2007 (https://cris.huji.ac.il/en/publications/backfilling-using-system-generated-predictions-rather-than-user-r/) | ABSTRACT | "Users will not tolerate jobs being killed just because system predictions were too short"; fix by "divorcing kill-time from the runtime prediction" | HPC logs | A |
| 7 | Lifka, EASY, 1995 (doi:10.1007/3-540-60153-8_35) (NOT USED: not retrieved) | none | not read | | n/a |
| 8 | Ambati et al., Harvest VMs, OSDI 2020 (https://www.usenix.org/conference/osdi20/presentation/ambati) | ABSTRACT | a Harvest VM "is only evicted/killed when the provider needs its minimum set of resources"; "65% of the Harvest VMs will survive more than a week" | Azure, cloud scale; says nothing of harm to the primary | A (Microsoft authors, who run Azure) |
| 9 | Mars et al., Bubble-Up, MICRO 2011 (https://research.google/pubs/bubble-up-increasing-utilization-in-modern-warehouse-scale-computers-via-sensible-co-locations/) | ABSTRACT | **against:** "performance degradation due to contention for shared resources" has led to "simply disallowing the co-location of high-priority, latency-sensitive tasks" | Google warehouse servers, memory contention | A |
| 10 | Lo et al., Heracles, ISCA 2015 (https://research.google/pubs/heracles-improving-resource-efficiency-at-scale/) | ABSTRACT | **against:** "the contention for shared resources can cause latency spikes that violate the service-level objectives"; held only by active isolation | Google latency-critical services | A |

**Decide on A, let B shape.**
- Harvesting works only when the primary can take the resource back at once (rows 3, 4, 8).
- Work that does not fit a window must checkpoint, or it loses what it did (row 2, C, noted only).
- Runtime estimates are wrong as a rule, and a kill set by an estimate is what users reject (rows 5, 6). So the stop
  deadline must be the next nightly's start, never the batch's own estimate.
- **Arguing the other way (rows 9, 10):** co-location harms the primary through shared cache, memory and disk unless
  actively isolated. That matches what we measured: the 12-05 attempt was lost with the batch inside its window.

**E, owed a pre-registration:** the interference of a batch run in the free window with the closes that hold the same
slots. No source measured a batch-primary, shared-slot machine.

## 40. Step 3 (cycle 7) — the options broken, and the recommendation (session A9, F257, 2026-12-07)

**Four-step: step 3 of 4 (cycle 7).**

| Option | What it is | Breaks on | Carried |
|---|---|---|---|
| (a) launch from the nightly, before the attempt (built, 867cf91e) | as built | ran inside the window on 12-05 and 12-07; that attempt LOST (section 38) | **dropped** (HARM STOP) |
| (b) start when the attempt ENDS, run to a hard deadline, resume next window | the free window, 4.3 to 15.8 h | a night's batch (7.1 h) does not fit 6 of 15 windows, so without resume it never finishes; a deadline set by an estimate is rejected (section 39, rows 5 and 6), so the deadline is the next attempt's start, not the batch's estimate | **recommended** |
| (c) idle slots only | take a slot only while enough stay free | alone it still overlaps an attempt; closes hold the same slots (section 39 E) | **with (b)**, as its per-probe guard |
| (d) a second machine | no contention | no such machine; an external spend | out of scope |

**RECOMMENDATION: (b) + (c), PROVISIONAL R-CL946-6. The HARM STOP is cleared only by this act.**
1. **The trigger is the health watcher** (every 5 minutes, live tree). It launches `tools/batch_close.py --window`
   detached only when ALL of these hold:
   - no promotion attempt is running (`promotion.running_attempt`);
   - a night is owed, or a part-done night is open;
   - no batch process is alive (its own pid file);
   - the time is before the deadline.

   The nightly no longer launches it.
2. **Per probe, the batch re-checks before taking a slot.** If an attempt is running, or the time is past the
   deadline, it STOPS, keeping what is done. If more than 2 of the 4 slots are HELD (`gate_slots.holders`), it waits
   and re-reads (a priori: one slot is always left beside the two close slots, `CLOSE_SLOTS = 2`).
3. **The deadline is 02:30Z** (a priori: 20 minutes before the earliest attempt start measured, 02:50Z, section 38). It
   is a time of day, never an estimate of the batch.
4. **Resume.** Each finding is appended as it completes (`event: "finding"`). A stopped night has `event: "paused"`.
   The next launch for that night skips the gates already found. Only when every new failure is read does it write the
   night's `event: "batch"` record.
5. The trial restarts from the first night whose batch ran wholly under these rules. The two harm-stopped records stay
   outside H1-H3 (section 35).

**What it does that the check does not require (R3):** the batch can never run inside an attempt, and it can never
take the last free slot from a close. A night too big for one window still finishes, across windows.

**Break-test (the seven items).**
- Holdout and hindsight: the free-window figures are measured, and the trial reads only nights after the new
  pre-registration.
- Small N: 15 windows measured; the trial floor stays 10 nights.
- Uncounted trials: cycle 7 of CL-946, with cycle 6's shadow harm-stopped on record.
- Cost: the same probes as before, now only in free windows. A night may take two or three windows (stated).
- A settled ruling it re-opens: none new. R-CL946-5 is still unruled, and this changes only WHEN the shadow runs.
- An existing module it duplicates: none. It reuses `promotion.running_attempt`, `gate_slots.holders` and the
  watcher.
- What would overturn it: a close's slot wait rising while the batch runs (section 39's E). The new
  pre-registration's harm stop reads it.

## 41. Step 4 (cycle 7) — pre-registration of the windowed batch (committed alone, before any build or gate code) (session A9, F257, 2026-12-07)

**Four-step: step 4 of 4 (cycle 7), the pre-registration.** It replaces section 35's WHEN, and nothing of its WHAT:
the batch's attribution (steps 1 to 8 of section 35) is unchanged. H1 is as repaired in section 37.

**What is built, and no more:**
- the nightly's batch launch is REMOVED;
- `tools/batch_close.py --window` and the window guard (pure, in `batch_close.py`): stop on a running attempt or at
  02:30Z, wait while more than 2 of 4 slots are HELD, append each finding, pause and resume;
- one launch line in the health watcher: no attempt running, a night owed or part-done, no batch alive, before the
  deadline;
- `HARM_STOP` cleared in the same commit, citing this section.

**Simulation leg:** scripts/mc_cl946_window_batch.py
- It runs the window guard and the resume reader on synthetic nights. Each night has a list of new failures, probe
  times, attempt start and end times, and a slot-held trace.
- Plants (each must read RED on the as-built cycle 6 reader, which never stops):
  - **P1 an attempt starts mid-batch:** the batch stops before its next probe and the night reads PAUSED. No probe
    starts while the attempt runs.
  - **P2 the deadline passes:** it stops at the first probe after 02:30Z, with no probe started after it.
  - **P3 slots busy:** 3 of 4 held for a stretch. No probe starts in that stretch; it resumes when one is freed.
  - **P4 resume:** a paused night relaunched skips every gate already found. No gate is probed twice.
  - **P5 a night larger than a window** finishes across two or three windows, with every new failure read once.
- **Twin:** a free window with no attempt and the slots idle. The night finishes in one window with the same findings
  as an unguarded run.
- Seeds 946 and 20261207 (fixed), and a run day that is NOT a fixed seed (fresh). The two collapses on 12-04 and 12-07
  are why the fresh day must differ.
- VOID if a plant reads wrong or the twin differs. A repair goes under a new pre-registration, never in place.

**The trial.** It replaces section 35's harm stop. Its floor, H1 (as repaired), H2 and H3 are unchanged.
- **Floor:** 10 nights whose batch ran wholly under these rules, and at least 10 bisected REDs.
- **HARM STOP:**
  - any probe recorded as started while an attempt ran, read from `batch_close_runs` against `promotion_attempt`
    and its log; or
  - the closes' summed slot waits on batch days above 1.25x their median over the 7 days before the build.

  Either one stops the batch again.
- **H3 is read per window:** solo and bisection gate-hours at most 10% of the same nights' promotion gate-hours, as
  section 35 has it.

## 42. Step 4 results (cycle 7) — the windowed batch built, and its gate (session A9, F257, 2026-12-07)

**Read against the pre-registration d7616f39 (section 41). Built as section 41 says, nothing more** (a915cae0):
- the nightly's batch launch is removed;
- the health watcher launches `tools/batch_close.py --window` only with no attempt running, outside the 02:30-06:00Z
  quiet hours, and with no batch alive (`batch_close.running_batch`);
- before every probe, `window_stop` raises Paused on an attempt or the quiet hours, and `may_take_slot` waits while
  more than 2 of 4 slots are HELD;
- each finding is appended as it completes, and a paused night resumes, skipping the gates already found
  (`found_so_far`, `walk`);
- `HARM_STOP` is cleared by this act.

**Proved.**
- `tests/test_cl946_batched_close.py`: 18 collected, 18 passed.
- With the four store-write censuses: 83 collected, 83 passed.
- Focused (6 paths, 43 files): 470 passed, 0 failed. Live lane: 4 collected, 4 passed.

**The gate** (`scripts/mc_cl946_window_batch.py`, 0e6cad87, committed alone). It drives the shipped `walk`,
`window_stop` and `may_take_slot` on a simulated clock. Run after its commit on seeds 946 and 20261207 (fixed) and
20261208 (fresh): **GREEN.**
- On every seed, every plant finished with no probe started inside an attempt, inside the quiet hours, or with 3
  slots held, and no gate was probed twice.
- P5 (20 to 23 gates) took 3 or 4 windows. The twin finished in one.
- **The fresh seed is the day after the run** (20261208). The run day, 20261207, is itself a fixed seed: the
  CL-1004 collapse, which section 41 told the gate to refuse.

**Before the gate's commit** (unscored seeds 1 to 3 only):
- One set-up fix: the twin drew a night too large for one window, which section 41's twin excludes.
- A mutation check: with `window_stop` forced to None and `may_take_slot` forced True (the cycle 6 reader), P1, P2
  and P3 each read wrong ("probed inside an attempt at 16:01", "probed in the quiet hours at 02:42", "probed with 3
  slots held at 13:18").

**The trial** starts at the first night the watcher batches wholly under these rules. The two harm-stopped records
stay outside H1-H3. 0 nights so far.

RULINGS: R-CL946-6 (the batch runs only in the promotion's free window, stops on an attempt or the quiet hours, yields
slots to closes, and resumes) is PROVISIONAL, self-resolved here. R-CL946-5 (the batched close itself; touches 937,
990, 1110, 773) stays unruled, and is asked with the shadow result.

## 43. Step 1 (cycle 8, CL-1223) — routed, what exists, measured, and the differential (session A9, F257, 2026-12-14)

**Four-step: step 1 of 4 (cycle 8).** The row: the close route almost never closes, and CL-946's Status word FIXED hides the open throughput gap from every open-row reader.

**Route (R4).** Defect claim, with its file and quote: `adaptive_apex/governance/handoff_check.py` `_check_tests` returns False with "failing test(s) of this cluster's selection" for every red at HEAD that `_judge_reds` does not excuse, and `_judge_reds` says of itself "R-F91-7 (RATIFIED, E0-E6): each red is excused only by an OPEN fault row that passes `judge_excuse`". Step 1, our own data, answered: `data/governance/close_queue.jsonl` in the live tree, read by `research/measure_cl1223_close_yield.py`. Step 6, the ledger, bounds the remedy: R-F91-7 was RATIFIED 2026-10-19 (under addendum 785), and CL-706's per-commit record was built on the terms that "the close is unchanged" (`research/R-CL706-per-commit-baseline.md`, break test).

**What exists.**
- `adaptive_apex/governance/red_routing.py` (F74 / CL-958, owner A6): it routes each standing promotion red to an owner (CARRIED, ACCEPTED, DECLARED, OWN ROW or UNOWNED) and names UNOWNED ones. It excuses nothing.
- `red_cause` in the close runner labels each red OWN, PEER, ENV or UNKNOWN. No label changes a verdict.
- G (CL-421, RULED at addendum 937) reads a gate at the fold's base and head; RED on both never blocks. T has no base reading.
- A run starts at the working-line tip as of its start (CL-861, the record's `repinned` events), not at the head its session submitted.

**Measured on this tree** (derived from data: the live `close_queue.jsonl`, 2,068 rows, and `promotion_acts.jsonl`, read 2026-12-14 ~20:30Z; outputs in `research/cl946/cl1223_*.txt`):
- Since 2026-11-25, 74 finished: CLOSED 2, NOT_CLOSED 57, DIED 14, REFUSED 1. 2 of 57 NOT_CLOSED name an OWN red.
- Since the audit (2026-12-09 17:30Z), 28 finished: CLOSED 0, NOT_CLOSED 20, DIED 8. 0 of 20 name an OWN red.
- Submit to finish: median 14.0 days (n = 74) since 11-25; median 21.1 days (n = 28) since the audit. 130 submitted closes have no finished or canceled event.
- The failing checks of the 57 NOT_CLOSED: T alone in 32, T with others in 7, G alone in 9, A in 6, R and B in 3. Of the 57, 31 fail on T alone with no OWN cause located: an upper bound on what any T change could clear, since G did not run on them.
- Each night's promotion carries 11 to 48 new TEST failures against the release anchor (2026-12-08 to 12-13, `promotion_acts.jsonl`). A close at the tip reads whichever of them its selection holds.
- **The excuse reading.** There were 138 unowned T red readings in 38 NOT_CLOSED closes (65 distinct nodes). By the close's own printed refusals: **99 had no OPEN row naming the test's file at all**, 35 had a row that names it but fails the exact-node rule (NOT_EXACT), 2 NO_HOLDER, 2 HOLDER_IS_CLOSER. The most repeated: `tests/test_single_history_channel.py::test_no_bar_endpoint_lives_outside_the_single_channel`, red in 10 closes.

**Differential** (at least two candidate gaps; the evidence that separates them):
- **D1. T lacks G's base reading.** This is true, and it would clear reds that stood before the fold. But it excuses a red that no row owns, which is exactly what R-F91-7 (RATIFIED) refuses, and it changes the close, which CL-706's terms rule out. It can only be ASKED as a ruling; it cannot be self-resolved.
- **D2. Standing reds never reach an exact-node OPEN row**, so the ratified excuse route has nothing to excuse with. In 99 of 138 readings no row names the file, and in 35 a row names the file but not the node. This is the route working as ratified, starved of input. The input is F74's mechanism (`red_routing`, CL-958, A6): it NAMES unowned standing reds and stops, with no route to the door. Building it here would duplicate F74's module (break-test item 7).
- **D3. The open-row readers read only the Status cell's first word** (`tools/fold_clusters.py` `status_reads_open`, `red_routing.row_reads_open`: `.upper().startswith("OPEN")`). A settled word over an open residual (CL-946: "FIXED PROVISIONAL ... Still OPEN: the throughput gap") reads finished to the dispatcher, red routing and the nightly. CL-1223, now OPEN, carries the residual, so today's instance is answered. Nothing stops the next one.
- **D4. The wait is the yield's multiplier.** At 14 to 21 days from submit to verdict, the tip a close runs on carries the reds of every landing in between. This is CL-946's own throughput gap: the windowed batch is in its trial, 0 nights counted, and no OPEN row besides CL-1223 now carries it.

**Gap (R3), named.** CL-1223's own mechanism gap is D3: nothing keeps a partial fix's residual in an OPEN row. Today, a session writes FIXED over a cell that says "Still OPEN", and every reader counts the row finished. D2 is real, and it is F74's (A6); this note hands it there with the measurement. D1 is a ruling ask, not a build. D4 stays on CL-946's trial.

**Classification.** Engineering. D3 touches register-reading code and adds no number to a decision path. D1, if ever taken, re-opens a RATIFIED ruling: STOP for the sitting, asked through amos-assistant with this measurement, never built here.

**Pre-mortem** (assume the D3 fix failed in a month: why?):
1. It parsed prose. A residual written as "remains open", "not yet built" or "the rest waits" slips past a phrase list. *Answer:* do not parse prose into a verdict. Make the residual declarative, and give the shape check one marker to read.
2. It flipped settled rows back to OPEN and flooded the dispatcher. *Answer:* the readers stay first-word. Only the shape check reads the marker, and its remedy is a new OPEN row through the door, never a rewrite of the old cell (S6).
3. It went RED on the historical register on day one. *Answer:* census first. Measure how many settled cells assert an open residual today, and route each before the check gates anything.

FILES. `research/R-CL946-close-queue-backlog.md` (this section), `research/measure_cl1223_close_yield.py`, `research/cl946/cl1223_yield_since_1125.txt`, `research/cl946/cl1223_yield_since_audit.txt`, `research/cl946/cl1223_excuse_reading.txt`.

## 44. Step 2 (cycle 8, CL-1223 D3) — graded sources, and the census of settled cells over an open residual (session A9, F257, 2026-12-14)

**Four-step: step 2 of 4 (cycle 8).** The question is how a partial fix's remaining work is kept where readers will count it as outstanding.

**Census, measured on this tree** (derived from data: the live register through `id_registry.build_index()`, the fault-log site `FAULT_LOG_SITE`, struck text removed as the readers remove it; `research/measure_cl1223_residual_census.py`, output `research/cl946/cl1223_residual_census.txt`, read 2026-12-14):
- There are 1,451 CL rows (one more than at the first run that day: a peer logged a row). 254 read OPEN, 65 settled cells carry an upper-case OPEN token after the first word, 20 more carry a residual phrase from a fixed list, and 1,112 carry neither.
- Read by eye, token by token, most of those 85 are history or vocabulary, not residuals. Examples: "Was: OPEN", "Earlier state of this cell, kept: OPEN", the CL-770 dated notes ("the unstruck leading OPEN struck"), "OPEN row" used as a noun in a mechanism description (CL-158, CL-291, CL-730, CL-770, CL-982, CL-1228), "the residual is closed" (CL-360), and pointers to rows that do carry the work (CL-227 to CL-280, CL-290 to CL-289, CL-1114 to CL-1437 and CL-1442, CL-1143 to CL-1398, CL-946 to CL-1223).
- **About five assert a live residual that no OPEN row carries.** The carrier search read every cell of every OPEN row; the rows it hit (CL-77, CL-1094, CL-1156, CL-1392, CL-1416) mention the words incidentally and do not carry the work.
  *(Dated note, 2026-12-18, session A9: "about five" counts only what the token and phrase list flagged, so it is a floor, not the count. The hand labels of section 47 put about 51 uncarried residuals (95% interval 22 to 112) among the 811 settlings since 2026-11-01 alone. The list missed wordings like "NOT LOCATED", "asked through amos-assistant", "waits on" and "are amos-assistant's". This bullet's own last line predicted that miss. Checked by reading the 80 sampled cells whole.)*
  - CL-95: "record BUILT 2026-10-05 (addendum 571); wiring OPEN". The whole cell is that, and no row carries the wiring.
  - CL-22 and CL-76: "its peek-fold plant did not breach at n = 180 (owed re-run)". No row carries the re-run.
  - CL-301: "OPEN for the rest: whether the parse should read the universe's own `commodity:` key". This sits inside a dated earlier note, so whether the FOLDED_DONE answer covered it is not decidable from the cell. Ambiguous.
  - CL-1086: "R-CL1086-2 ... OPEN with Hussain". That is stale: R-CL1086-2 was RULED in addendum 1654, "built when (d) first reads a live sample". The deferred build has no OPEN row. The rulings queue (`alerts/rulings.py` line 482) and the dispatcher read only OPEN rows, so they cannot see it. CL-703's DEFERRED state reads the Needs-a-ruling cell, not Status.
- **A token or phrase reading would be wrong about 15 times in 16** (about 5 true of 85 flagged), and it would still miss a residual written in other words. This is REG-35e's finding measured again: `done_index.py` records that "a claim cannot be recognised by its words".

**Where the check could sit, read from the code.** `register_schema.violations` reads only `ISSUANCE_SITES[0]`, the live register table, and `safe_commit.plan` calls `register_schema.regressions` on that path under the census rule. **The fault-log table (`FAULT_LOG_SITE`, the CL rows) has no Status-shape guard on the commit route.** Its Status words (FIXED, FOLDED, FOLDED_DONE, DONE) lie outside `STATUS_VOCABULARY`, which belongs to the live register.

**Graded sources** (read by a research leg, 2026-12-14; every source at ABSTRACT depth or less, because PDF text was not readable in that run. Stated so no figure below is read as full-text):

| Source | Finding, with scope | Depth | Grade |
|---|---|---|---|
| Yin, Yuan, Zhou, Pasupathy, Bairavasundaram, "How Do Fixes Become Bugs?", ESEC/FSE 2011 | "at least 14.8% to 24.4% of sampled fixes for post-release bugs" are incorrect. Linux, OpenSolaris, FreeBSD and one commercial OS. "Incorrect" means a buggy fix, not a partial one | abstract | A |
| Park, Kim, Ray, Bae, "An empirical study of supplementary bug fixes", MSR 2012 | 22.5% to 32.8% of bug ids appear in more than one fixing revision. Eclipse JDT, SWT and Mozilla | snippet of the abstract (second-hand figure) | A |
| Zimmermann, Nagappan, Guo, Murphy, "Characterizing and Predicting Which Bugs Get Reopened", ICSE 2012 SEIP | Reopens read as instability. Windows only, plus a survey of 358 | abstract | A, single case |
| Tagra, Zhang, Rajbahadur, Hassan, "Revisiting reopened bugs in open source software systems", arXiv 2202.08701 (2022) | About 6.1% of bugs reopened (25,376 of 413,780) across 589 Apache JIRA projects. It also finds a data leak in Shihab et al. 2013's Apache data (the final status field already read "reopened") | primary, partial | A (replication) |
| Herzig, Just, Zeller, "It's Not a Bug, It's a Feature", ICSE 2013 | 33.8% of 7,000+ reports misclassified. The misclassified field is a CONTROLLED type field | abstract | A |
| **Against:** Aranda, Venolia, "The Secret Life of Bugs", ICSE 2009 | The tracker record gives "incomplete and often erroneous accounts". Ten Microsoft bug histories | abstract | A |
| **Against:** Bird et al., "Fair and Balanced? Bias in Bug-Fix Datasets", ESEC/FSE 2009 | "only a fraction of bug fixes are actually labelled", with systematic bias. Explicit links are themselves missing, and not at random | abstract | A |
| Mozilla Bugzilla bug 653231 | The venue blocks reopening old FIXED bugs and asks for a NEW bug | primary (the venue's own record) | C (practice, not a measurement) |
| Which leaves fewer items counted finished: reopen, or a new linked row? | No source measures it | none | E |

**What the sources say for this row.** (1) Partial and incorrect fixes are common: 15 to 33% need more work, against about 6% reopened. Most residual work is therefore not recorded as a reopen; that gap is an inference, not a measured figure. (2) Free text is unreliable as machine input, and so are controlled fields: Herzig's 33.8% is a controlled field. A field fails when its WRITER is not made to answer it at the moment it matters (Shihab's leak is a field read at the wrong time). (3) Links are missing systematically (Bird). A mechanism that leaves a link optional inherits that bias, which argues for a REQUIRED declaration at the moment of settling rather than an optional marker. (4) The one practice source favours a new row over a reopen. That matches S6 (never rewrite the settled cell) and this estate's door (`tools/log_fault.py`).

**Reconciliation.** The code reads first words (fold_clusters, red_routing, rulings, dispatcher) and guards Status shape only on the live register. The vault's ruled intent (S6, the door, CL-703's DEFERRED state) is that a cell is corrected by appending and that work lives in an OPEN row. The research says a declaration is only as good as the moment it is forced. They disagree in one place: the code lets a fault-log Status settle with no declaration at all. The cause is an unbuilt intent. CL-1009's guard was scoped to the table its test reads, and the fault log never got its own guard.

FILES. `research/R-CL946-close-queue-backlog.md` (this section), `research/measure_cl1223_residual_census.py`, `research/cl946/cl1223_residual_census.txt`.

## 45. Step 3 (cycle 8, CL-1223 D3) — the options broken, and the recommendation (session A9, F257, 2026-12-14)

**Four-step: step 3 of 4 (cycle 8).** Read from the code before choosing: no tool writes a settled fault-log Status. Every settling is a session's hand edit, landed in the vault through `tools/safe_commit.py --repo <vault>`, whose `plan` already calls `register_schema.regressions` on `05-build/open-items.md`. **That call is the one place every settling write passes.**

| Option | What it is | Breaks on | Carried |
|---|---|---|---|
| O1 a word reader | readers or a check search a settled cell for OPEN tokens or residual phrases | wrong about 15 times in 16 on our register (section 44), misses other wordings, and reads quoted history; REG-35e already measured the same failure | **dropped** |
| O2 a marker that reads OPEN | a settled row carrying a residual marker reads OPEN to every reader | the row then never settles; the first-word readers are pinned as agreeing (`tests/test_cl958_red_routing.py`), and the dispatcher would hand finished work again | **dropped** |
| O3 a declaration forced at settling | on the vault commit route: a fault-log row whose Status reads OPEN at HEAD and settled in the commit must say `Residual: none` or `Residual: CL-n[, CL-m]`, and each named row must read OPEN in the committed text | the declaration can be false (`Residual: none` over real work). Herzig: a controlled field is wrong about a third of the time. The guard forces the question to be answered, not answered truly | **recommended** |
| O4 a convention in FIX_DRILL | write the residual as a new row by hand | links left optional go missing systematically (Bird 2009); CL-946 was settled with its residual in prose by this session | **dropped** |
| O5 the same check at the close only | `handoff_check` refuses a cluster whose rows settled without a declaration | settling happens mid-build, in any vault commit; the close sees only its own cluster's rows, weeks later (section 43: median 21 days) | **folded into O3**: the commit route is earlier and covers every settling |

**RECOMMENDATION: O3, PROVISIONAL R-CL1223-1** (engineering by classification; self-resolved and routed to amos-assistant under addendum 718 with its break test).
1. **Where.** `adaptive_apex/governance/register_schema.py` gains a check `settled-residual-undeclared`, read over `id_registry.FAULT_LOG_SITE`. `regressions(head, new)` already runs on the register path; the new check joins it there. It refuses only a row whose Status is OPEN-first at HEAD and settled in the commit (a TRANSITION), so the history of 1,451 rows is never read and nothing inherited can refuse.
2. **The grammar is one token, not prose.** `Residual: none`, or `Residual: CL-n` with one or more CL ids. Each id must name a fault-log row that reads OPEN (`red_routing.row_reads_open`, the readers' own reading) in the committed text. Any other text in the cell is free. A residual not yet logged is logged through the door first (`tools/log_fault.py`), so its row exists and reads OPEN when the settling commit lands.
3. **Struck text is not read**, as every reader ignores it. A row re-settled after a reopen declares again.
4. **The escape is the route's existing one:** `--allow-register-schema CL-n`, named in the commit message, as for every other schema check. No new bypass is added.
5. **The five census residuals are routed, not grandfathered silently.** CL-95's wiring, the CL-22/CL-76 re-run, and the CL-1086 deferred build each get an OPEN carrier through the door, owner from the record, if the code shows the work still undone. CL-301's parse question goes to the assistant as a question, since its cell cannot say whether it was answered. Each is checked against code first (R4); none is a rewrite of the old cell (S6).

**What it does that the check does not require (R3):** the residual becomes a row the first-word readers already see: the dispatcher, red routing, the rulings queue and the nightly. No reader changes. The rulings queue, blind today to a ruled-but-deferred build under a settled row (CL-1086), sees the carrier.

**Break-test (the seven items).**
- Reused holdout: none fitted. The gate replays the vault's own git history of settling transitions; that set is read once, and the plants are separate.
- Hindsight labels: the by-eye residual labels of section 44 are mine. Step 4 fixes the replay's expected labels in writing before the gate runs, and the gate scores the guard against them, never the reverse.
- Small N per cell: about 5 real residuals in the census. The guard is a deterministic rule, not an estimate, so N bounds what the replay can show, not the rule. Stated.
- Uncounted trials: five options counted here; this is the first build cycle on D3.
- Cost differences: one clause per settling commit, and one door entry when there is real residual work. Step 4 measures settlings per day from vault history and fixes a ceiling.
- A settled ruling it re-opens: none. REG-37c's vocabulary and CL-1009's census rule are kept and extended to a second table. R-F91-7 and CL-706 are untouched. S6 is honoured: no old cell is rewritten.
- An existing module it duplicates: none. It extends `register_schema` (the route's one schema check), reuses `row_reads_open`, and leaves `done_index` (BUILT claims against commits) and CL-703's DEFERRED (the ruling cell) to their own questions.
- What would overturn it: settling commits refused more than the ceiling a day, or `Residual: none` written over a census-shaped residual in the first weeks (read by the same census script, re-run).

FILES. `research/R-CL946-close-queue-backlog.md` (this section).

## 46. Step 4 (cycle 8, CL-1223 D3) — pre-registration of the settling declaration (committed alone, before any label, gate or build code) (session A9, F257, 2026-12-18)

**Four-step: step 4 of 4 (cycle 8), the pre-registration.** It fixes section 45's O3 before anything is scored. Nothing here changes O3's WHAT.

**The cost leg, measured** (derived from data: `research/cl946/cl1223_settlings.txt`, ddd0f110, the vault's first-parent history of `05-build/open-items.md` since 2026-11-01):
- 811 settling transitions in 525 commits, on 27 days. Commits with a settling: median 15 a day, max 59 (2026-12-11). Transitions: median 23 a day, max 96.
- **0 of the 811 carry `Residual:` today**, in the first 200 characters the file prints. The gate reads full cells.
- So, once built, every settling commit must carry one clause per settled row. That is the friction the trial below watches.

**What is built, and no more:**
- `register_schema.py`: a check `settled-residual-undeclared`, read over `id_registry.FAULT_LOG_SITE`, joined to `regressions(head, new, allow)`. A TRANSITION is a CL row that reads OPEN at HEAD (`red_routing.row_reads_open`) and settled in the commit. A transition is refused unless its Status, struck text removed, carries `Residual: none` or `Residual: CL-n[, CL-m ...]`, and every named id is a fault-log row that reads OPEN in the committed text.
- The refusal text names the grammar and the door (`tools/log_fault.py`).
- No reader changes. No other check moves. No new bypass: the escape is the existing `--allow-register-schema CL-n`.
- **Stated limits, carried into the build's docstring:**
  - A row ABSENT at HEAD and settled in the commit is not a transition. The door logs rows OPEN, so a row born settled is a hand write. This is not read.
  - The guard forces an answer, not a true one (Herzig 2013; section 44).
  - `safe_commit` records no refusals anywhere (read 2026-12-18: `tools/safe_commit.py` writes no refusal store), so refusals a day cannot be read. The trial reads what the vault history does record.

**The hand labels, fixed before they are read.** `research/sample_cl1223_settlings.py` draws 80 of the 811 with `random.Random(1223)`. It prints each sampled row's FULL Status at its settling commit to `research/cl946/cl1223_settling_sample.txt`. n = 80 is chosen a priori: about a tenth of the set, and at a rate near section 44's (about 5 in 85) a 95% Wilson interval spans roughly 2% to 14% (4 of 80: 2.0% to 12.2%; 5 of 80: 2.7% to 13.8%), which is enough to size the door cost to within a factor of a few.
- Each row gets one label in `research/cl946/cl1223_settling_labels.tsv`, committed BEFORE any gate code exists:
  - **N**: no work in the row's own scope is stated as still to do;
  - **RC**: the cell states remaining work AND names a row that carries it;
  - **RU**: the cell states remaining work and names no carrier;
  - **A**: undecidable from the cell.
  - History quoted inside a dated note ("Was: OPEN") and the word OPEN used as a noun are N, as in section 44.
- **What the labels are for:** the base rate of real residuals, and so the expected door entries a day (the RU share times 23 transitions a day). They are NOT the guard's score. The guard is a rule on syntax, and the labels cannot grade it.

**Simulation leg: `scripts/mc_cl1223_settling_residual.py`** (committed alone after the labels; it carries an `R24` literal naming this section). It drives the SHIPPED `register_schema.regressions` on register texts read from the vault at a pinned commit, with rows picked by seed.
- **Plants** (each must be refused with `settled-residual-undeclared`; on HEAD before the build each reads NOT refused, which is the fault):
  - **P1:** an OPEN row settled with no declaration.
  - **P2:** `Residual: CL-n` where CL-n reads settled in the committed text.
  - **P3:** `Residual: CL-n` where no row CL-n exists.
  - **P4:** the declaration only inside struck text.
  - **P5:** a malformed declaration (`Residual: see CL-n`, `Residual: TBD`).
- **Twins** (each must NOT be refused by this check):
  - **T1:** `Residual: none` on a settling.
  - **T2:** `Residual: CL-n` naming an OPEN row, including one the same commit logs new and OPEN.
  - **T3:** a row settled at HEAD, edited with no declaration.
  - **T4:** an OPEN row edited and still OPEN.
  - **T5:** a P1 commit carrying `allow=[CL-n]`.
- **Replay** of all 811 historical transitions, each as (parent register, commit register):
  - **R-a:** as written, every one is refused by this check. 811 of 811, less any whose full cell already carries a valid declaration, which is counted and printed.
  - **R-b:** with `Residual: none` appended to each settled row's Status, 0 are refused by this check.
  - **R-c:** for a seeded 50 non-settling commits, this check adds 0 refusals.
  - **R-d:** the existing checks' refusals on every replayed pair are identical before and after the build.
- **Seeds:** 1223 and 20261218 (fixed), and one fresh seed that is neither, recorded with the run.
- **VOID** if any plant reads wrong, any twin is refused, or R-a to R-d miss. A repair goes under a new pre-registration, never in place.

**The trial: 14 calendar days from the first vault commit after the build lands.** Read from vault history and the census script. Every threshold is chosen a priori, with the reasoning given.
- **HARM STOP 1, the escape replaces the answer:** settling commits whose message names `--allow-register-schema` for this check exceed 10% of settling commits in the window. Reasoning: the answer costs one clause, so a session reaching for the escape more than 1 time in 10 says the grammar does not fit how rows settle.
- **HARM STOP 2, a false `none`:** `research/measure_cl1223_residual_census.py`, re-run over rows settled in the window under `Residual: none`, finds 3 or more cells that assert remaining work, each confirmed by reading. Reasoning: at the labels' expected RU rate the window holds a handful of real residuals, and 3 written as none means the question is being answered by reflex.
- **Either one stops the guard back to step 3.** The guard stays in force while it is re-read; the stop is a review, not a revert. An unwired guard would restore the gap.
- **Floor:** at least 30 settling commits in the window, or the trial extends until there are 30. Reasoning: below that, 10% is three commits.

**After the gate:** the five census residuals are routed as section 45 item 5 says (CL-95, CL-22/CL-76, CL-1086 through the door after a code check; CL-301 to the assistant as a question). The build and the routing land through `tools/safe_commit.py` under a claim on `register_schema.py`.

FILES. `research/R-CL946-close-queue-backlog.md` (this section), `research/sample_cl1223_settlings.py` (the sampler; NOT yet run).

## 47. Step 4 labels (cycle 8, CL-1223 D3) — the fixed sample, labelled before any gate code (session A9, F257, 2026-12-18)

**Read against the pre-registration 68220be6 (section 46).**
- The sampler drew seed 1223, n 80, as fixed there. Its one change since 68220be6: it now writes UTF-8 stdout (`console.utf8_stdio`). A first draw in the console codepage mangled dashes. The re-draw picked the same 80 rows.
- Labels: `research/cl946/cl1223_settling_labels.tsv`. Cells: `research/cl946/cl1223_settling_sample.txt`. One labeller (A9), read once, not blind.

**Result** (derived from data: the 80 cells, read whole; intervals are 95% Wilson):

| Label | n of 80 | Share | Among the 811 settlings | Per day, at the median 23 |
|---|---|---|---|---|
| N none | 66 | 82.5% | | |
| RC remaining work, carrier named | 7 | 8.8% (4.3 to 17.0) | about 71 (35 to 138) | 2.0 (1.0 to 3.9) |
| RU remaining work, no carrier | 5 | 6.3% (2.7 to 13.8) | about 51 (22 to 112) | 1.4 (0.6 to 3.2) |
| A undecidable | 2 | 2.5% | | |

- **RU:** CL-550 (the cause of the holds NOT LOCATED), CL-994 (R-CL994-1 asked, no row), CL-1144 (the §46 question with Hussain, and a limit on three modules), CL-1266 (re-marking waits on Q1), CL-1222 (vault acts left to amos-assistant).
- **RC:** CL-823 to CL-837, CL-883 to CL-767, CL-1056 to CL-1064, CL-1084 to CL-1007, CL-1143 to CL-1398 and CL-1399, CL-1402 to CL-1433, CL-1415 to CL-1433.
- **A:** CL-490 (an operator rebase holds T2 promotion), CL-624 (a managed-settings fold not installed).

**What it says.**
1. **Remaining work at settling is common: 15% (12 of 80; 8.8% to 24.4%).** That sits at the bottom of the 15 to 33% partial-fix range the A sources give (section 44). In 7 of those 12, the cell names a carrier. So the estate's sessions already write the RC form unprompted most of the time, and O3's grammar asks for what they mostly do.
2. **Section 44's "about five" was a floor** (dated note added there). A forward guard does not reach the backlog of about 51 uncarried residuals since 11-01. Routing all of them means reading all 811 cells, which is outside D3's mechanism. That backlog is logged through the door as its own row, with this sample and estimate, rather than routed here. The 5 sampled RU are routed with section 45's five after a code check, and none of their cells is rewritten (S6).
3. **Cost.** The declaration a settling needs is `Residual: none` about 85% of the time. A door entry first is needed about 1.4 times a day (0.6 to 3.2), and a named carrier about 2 times a day. Both sit well under the trial's floor and its stops. Neither threshold of section 46 moves.
4. **The two A cells are operator acts** (a rebase, a settings install). Under O3 the session writes `Residual: none` or names a row. The guard cannot tell a Hussain act from engineering work. Stated, not built: CL-703's DEFERRED and the rulings queue own that reading.

FILES. `research/R-CL946-close-queue-backlog.md` (this section, and the dated note under section 44), `research/sample_cl1223_settlings.py`, `research/cl946/cl1223_settling_sample.txt`, `research/cl946/cl1223_settling_labels.tsv`.

## 48. Step 4 results (cycle 8, CL-1223 D3) — the settling declaration built, and its gate (session A9, F257, 2026-12-18)

**Read against the pre-registration 68220be6 (section 46), the labels d6d26d91 (section 47) and the gate 61d9f4f4 (committed alone; RED on HEAD before the build). Built as section 46 says, nothing more.**
- `register_schema.py` adds `residual_declaration`, `settling_breaches` and the check `settled-residual-undeclared`, joined to `regressions`.
- The refusal names the grammar, the door and the route's existing escape. No reader changes and no other check moves.
- The docstring states the three limits of section 46.

**Proved.**
- **Plants:** `tests/test_cl1223_settling_residual.py`, 19 collected. On HEAD's `register_schema.py` bytes, 9 failed: every plant, which is the fault. The 10 twins passed. With the build, 19 of 19 pass.
- **Existing route and schema tests** (`test_cl1009`, `test_cl1014`, `test_cl599`, `test_register_schema_conformance`, `test_cl958`): 80 collected, 80 passed.
- **Focused** (`tools/suite_time.py focused --paths` on the 3 changed paths, `--scanners`): 1,126 collected, 1,125 passed, 1 ERROR. The error is ENV: `tests/test_vault_path.py`'s fixture `git add` hit "unable to write file .git/objects/...: Permission denied", the live `.git/objects` transient. Live lane: 4 collected, 4 passed. Record: `research/data/R-CL1223/focused_build.txt`.

**The gate:** `scripts/mc_cl1223_settling_residual.py`, run after its commit, on the build. Seeds 1223 and 20261218 (fixed) and 20261219 (fresh: the run day is itself a fixed seed, so the fresh one is the day after). **GREEN.**
- **Plants and twins:** on every seed, all 6 plants were refused naming their row, and all 6 twins drew no line of the check.
- **Replay** of 811 transitions in 525 commits:
  - R-a: 811 of 811 refused, 0 missed, 0 extra. 0 already carried a valid declaration.
  - R-b: 0 refused with `Residual: none` appended.
  - R-c: 0 of 50 non-settling commits refused.
  - R-d: on all 575 pairs, the other checks' lines are identical to the pre-build module's.
- Record: `artifacts/cl1223_settling_residual/gate_20261218_seeds_1223_20261218_fresh_20261219.json`.

**The trial** of section 46 starts at the first vault commit after this build reaches the route a session commits through. 0 days so far.

**Routing.** The backlog of section 47 is logged as CL-1459, a new cluster F345-SETTLED-RESIDUAL-BACKLOG (vault c6ca610, door lines 3b73a923). Its Today cell names the 10 instances: the 5 of the census and the 5 sampled RU. Each is checked and carried there, not here. That narrows section 45 item 5 from per-row routing in this build to one carrier row, because each instance needs its own code or record check, which is CL-1459's work. CL-301's question goes to amos-assistant with the hand-off report.

RULINGS: R-CL1223-1 (O3, the settling declaration on the vault route) is PROVISIONAL, self-resolved under addendum 718, with the break test of section 45. Its kept-kind flag ("live orders or money", from words only) was cleared by amos-assistant on 2026-12-18 (cells b7736e964035).

FILES. `research/R-CL946-close-queue-backlog.md` (this section), `adaptive_apex/governance/register_schema.py`, `tests/test_cl1223_settling_residual.py`, `artifacts/cl1223_settling_residual/gate_20261218_seeds_1223_20261218_fresh_20261219.json`, `research/data/R-CL1223/focused_build.txt`.

### Break test F257-CLOSE-QUEUE-BACKLOG#1
- attack the check's own claim :: the gate's replay of all 811 real settlings, refused as written and passed with `Residual: none` (`artifacts/cl1223_settling_residual/gate_20261218_seeds_1223_20261218_fresh_20261219.json`). The guard also refused its own first CL-1223 cell for quoting the grammar, and accepted the reworded one (vault 23fbe81; the dated note under addendum 1782, b412b635).
- include files I did not write :: the replay reads 575 vault commits written by other sessions since 2026-11-01 (`research/cl946/cl1223_settlings.txt`, ddd0f110).
- vary the world size :: a 3-row synthetic register (`tests/test_cl1223_settling_residual.py`) and the full register at vault 626689f2 on seeds 1223, 20261218 and 20261219 (`scripts/mc_cl1223_settling_residual.py`).
- try the obvious fix and show it is wrong :: the word reader O1, wrong about 15 times in 16 on the census (`research/measure_cl1223_residual_census.py`, section 44; dropped in section 45).
- run it where I did not write the tests :: the live vault commit route, on a real settling: CL-1223 refused, then landed with `Residual: CL-1463` (vault 23fbe81).
- reproduce on the unchanged code first :: 9 plants failed on HEAD's `register_schema.py` bytes (section 48). The gate read RED on HEAD before the build (61d9f4f4).
- walk it on the AST, not on a string :: the rows are read through the register's own table parser (`adaptive_apex/governance/register_schema.py` `_fault_rows` calls `id_registry._parse_table_site`), never a regex over the line. The declaration itself is a one-token grammar by design (section 45: prose is not parsed), and a quoted grammar refuses (a stated limit).

## Sources

| Grade | Source | Used for |
|---|---|---|
| D | `data/governance/close_queue.jsonl` read by `research/measure_cl946_close_backlog.py`, 2026-11-20 | every figure in sections 0 and 1 |
| D | `tools/close_phases.py --since 2026-11-10 --json` (F237 / CL-891) | the verify and red-cause split of the stamped runs |
| D | `research/R-CL878-close-localisation-cost.md`, Results (F233, addendum 1353) | localisation 25 to 45% of long closes, before stamps |
| D | `scripts/mc_cl946_verdict_first.py`, runs of 2026-11-20 (seeds 946, 20261120, 2026112015) | section 7 |
| A | the eight sources graded in section 3 (Step 2) | sections 3 and 7 |
| A | the nine sources graded in section 9 (cycle 2, Step 2) | sections 9, 11 and 12 |
| D | `scripts/mc_cl946_slot_trial.py --plants`, 2026-11-20 (seeds 946, 20261120) | section 13 |
| D | trial E, `research/measure_cl946_trial.py` 2026-11-24, the queue record and `data/governance/promotion_runs/` | section 15 |
| D | `data/governance/promotion_runs/2026-11-21..28.log`, `promotion_acts.jsonl` seq 15-22, `close_queue.jsonl` `concurrent` tags, read 2026-11-29 | section 16 |
| D | `research/measure_cl946_close_backlog.py --since 2026-11-21`, `tools/close_phases.py --since 2026-11-21 --json`, `data/governance/gate_verdicts.jsonl` (rows on 11-21..29, by source), read 2026-11-29 | section 17 |
| D | `data/governance/close_runs/*-run*.txt` (24 runs from 11-21: G lines and RED CAUSE rows), read 2026-11-29 | section 18 |
| D | `data/governance/gate_verdicts.jsonl` TIMEOUT rows by closure digest; WAIT-versus-TIMEOUT over 32 run and promotion logs; `release_gates.py` `GATE_BUDGETS_S` and its CL-423 (C) comment; register row CL-423 | section 19 |
| A | the five peer-reviewed sources graded in section 20 (cycle 3, Step 2); B the Bazel specifications; E one preprint | section 20 |
| D | `scripts/mc_cl946_attribution_reuse.py` (gate 17ee3851), one scored run 2026-11-29 over `gate_verdicts.jsonl` sha256 706314de71016ad4 | section 24 |
| D | `research/measure_cl946_weekly_close.py`, run 2026-11-30 ~14:52Z over `close_queue.jsonl`, `gate_verdicts.jsonl`, `promotion_acts.jsonl` and `git log --first-parent` of the live line; same-commit night flips read with its `gate_side` | section 25 |
| A | the three peer-reviewed sources graded in section 26 (cycle 4, Step 2); B the Zuul documentation; C one encyclopedia entry | section 26 |
| D | `scripts/mc_cl946_batch_close.py` (gate 5d30b8a8), one scored run 2026-11-30 15:11:57Z over `close_queue.jsonl` sha256 cbbe5e9576523149 and `gate_verdicts.jsonl` sha256 608511a8f4add44b; one labelled diagnostic run of its own `load`/`replay` | section 29 |

**Simulation leg:** scripts/mc_cl946_verdict_first.py; scripts/mc_cl946_slot_trial.py; scripts/mc_cl946_attribution_reuse.py; scripts/mc_cl946_batch_close.py

**Agreement:** see section 7 (cycle 1), section 13 (cycle 2), and section 24 (cycle 3), the results. In cycle 3 the
legs agree that the gate pool is the bottleneck. They disagree on timeouts: the research reads them as mostly
flakes, and our record reads them as mostly persistent at today's budgets (section 21). On same-day reuse, the code's
rule and the record disagree for two load- or live-state-dependent gates (section 24).
