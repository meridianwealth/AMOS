# R-CL891 — a close's time is not split between its tests (T) and its gates (G) (F237 / CL-891)

Session A10, worktree wt-A10, 2026-11-20. Drill: FIX_DRILL.md. Claim taken at 26b29b59 and extended at a7a32eca
(`handoff_check.py` `verify`, `_check_tests`, `check_gates`, `run_fold_gates`; `tools/handoff_check.py`; the three
new files). `scripts/fix_loop.py take CL-891` REFUSED ("not a live row in the queue (state absent); only the checker
opens rows"): a door-logged row is taken by its hand (F237#2, handed 2026-11-20 by amos-assistant), as A13 took
CL-878. For the same reason `diagnose`, `contract` and `prove` have no row to write to; what each would have
recorded is in this note.

## Route (R4)

**The claim, with its file and quote.** Vault `05-build/open-items.md`, CL-891: *"A close's time is not split between
check T (the tests) and check G (the gates): `handoff_check.verify` runs T (`checks["T"] = _check_tests(...)`) and
then G (`check_gates(...)`, "G runs at --close only") inside one call, and the close's only stamps (CL-878,
`tools/handoff_check.py` `phase`) bracket that whole call as "verify""*. The code at a7a32eca,
`tools/handoff_check.py`: *"phase("verify started")"*, then *"v = HC.verify(a.cluster, ...)"*, then
*"phase("verify finished")"*.

1. Own cached data: the close queue's record answers part of it, and the part it answers is the finding below.
   Every gate RUN prints *"gate scripts/mc_x.py: GREEN rc 0 in 452.1 s"* (`release_gates.run_gates`), so I first
   read G's time as already on the record. It is not: see Measured. The claim SURVIVES step 1.
2. The docstring: `tools/handoff_check.py` `phase` says *"one UTC stamp per phase of a close (verify, red cause)"*.
   It names two phases and T and G are inside one of them. No explanation; the claim survives.
3. Provenance and its scope: `research/R-F140-close-cost.md` section 2 priced the gates at about 7.7 slot-hours a
   side FROM BUDGETS. A budget is a ceiling a gate is given, and the note says so; it is not a close's own time
   (R4 (c): a declared gap explains the absence of a measurement, never its value).
4. Consumer: the next row that shortens a close. It has to choose between T's selection and G's runs inside
   R-CL607-1 (addendum 1116: every selected gate runs), and cannot on this record.
5. Store: `data/governance/close_queue.jsonl` and `close_runs/*.txt`, read below.
6. Ledger: no disposition for CL-891 (logged 2026-11-19 by A13; `tools/id_namespace.py --check CL-891`: "REGISTER
   ROW: none yet").

## Measured (own stores; `research/measure_cl891_close_phases.py`, read-only, re-runnable)

Measured on this tree against the live record, 2026-11-20 about 13:00Z (derived from data:
`data/governance/close_queue.jsonl` and `data/governance/close_runs/`):

| What | Figure |
|---|---|
| finished runs / with an output file | 129 / 116 |
| G ran / G not run (another check had failed) / no G line | 56 / 55 / 5 |
| runs carrying CL-878's `verify` stamps | 10 (11 output files) |
| **of those, runs where G ran** | **0** |
| G ran: wall time, all 56 | 224.11 h |
| **G ran: sum of the per-gate "in N s" lines** | **263.97 h** |
| that sum as a share of the close's own wall time, min / median / max | 0.01 / 1.55 / 2.34 |
| stamped runs, `verify` (T plus the cheap checks, G not run), min / median / max | 0.13 / 0.56 / 1.29 h |
| stamped runs that ended INSIDE red cause | 2 (F162-213 run 1, F120-214 run 1: at least 6.7 h each) |

Three readings:

- **The per-gate seconds cannot be added up into G's time.** They sum to more than the close's whole wall time at
  the median (1.55 times), because a side's gates run several at once. F04-7 (CLOSED): wall 9.37 h, gate lines
  18.40 h. So the one figure the record does carry for G over-reads it, by an amount that depends on how many
  slots were free.
- **G's time outside its gate runs has no line at all:** two hermetic exports (about 2 GB each, CL-537's
  measurement), the history carry, the record read, and the attribution re-runs (CL-441).
- **No stamped close has run G.** Every close since CL-878 failed T first, and R-CL592-3 then skips G. So today's
  record can say T took 8 to 77 minutes on those closes and can say NOTHING about G against T. The row's question
  is unanswered on the record until a close passes T under the new stamps.

## Differential

- **G1 (the row): T and G are inside one stamp, so neither is timed.** Confirmed by the code quote above and by
  all 11 stamped outputs: two `verify` lines, nothing between them.
- **G2: G is already timed, by its gate lines; only T is missing, and T = verify minus the gate lines.** This was
  my first reading. Refuted by measurement: the gate lines sum to 1.55 times the wall time at the median, so
  "verify minus gate lines" is negative for most closes that ran G.
- **G3: the split exists but nothing reads it back.** Partly true and it widens the build: CL-878's stamps are read
  only by a research script that bounds, by eye, from probe counts. No reader keeps a finished phase apart from
  one the close died inside, and two of the 10 stamped runs died inside a phase.
- **G4: the hours are in neither T nor G but in the cheap checks or the selection.** Cannot be ruled out today:
  `verify` minus T minus G is exactly the term nobody has read. The build reports it as its own figure
  (`other["verify"]`) so it cannot hide in T.

What separates them: the code (G1), the gate-line sum against wall time (G2 refuted), the two died-inside runs
(G3), and nothing yet (G4, which is why the build measures it).

## Gap (R3)

**What is missing:** a record of when check T and check G each started and finished, and inside them the parts
that each run long (T's re-run of its reds at HEAD; G's head side, base side and attribution), and a reader that
turns a close's output into time per phase without inventing a figure.

**What the system does today in its absence:** prints `verify started` and `verify finished` around T and G
together. A reader who wants G's time adds up gate lines and over-reads it; a reader who wants T's time has
nothing; a close killed inside a phase leaves a start with no finish, which no reader distinguishes.

**What the mechanism does that the check does not require.** The row asks for T and G timed apart. The build
also: (1) stamps the parts inside each, because "G took 9 h" does not say whether to shorten gate runs, exports
or attribution; (2) ships the READER (`adaptive_apex/governance/close_phases.py`, `tools/close_phases.py`), since
stamps nobody reads are CL-878's state again; (3) keeps three readings apart (finished, ended inside, not
stamped) so an old close reads "not read" and never 0; (4) reads one entry per RUN, where `close_queue.fold`
keeps a job's last run only; (5) makes the writer and the reader share one line-maker (`stamp_line`), so they
cannot drift.

## Classification

Governance tooling. No money, venue order, universe, compliance, append-only rewrite or external send. **No new
number in a decision path:** a stamp reports and no verdict reads it (pinned by
`test_twin_a_close_asked_for_no_phases_reads_the_same_verdict`). No time budget is built; one would be a new
number deciding a close and is not proposed here. No ruling is needed. R-CL607-1 (every selected gate runs) and
R-CL592-3 (G is skipped once another check failed) are untouched, the second pinned again by
`test_fail_fast_runs_no_g_and_stamps_none`.

## Pre-mortem: "this failed in a month: why?"

1. *Nobody ran the reader.* Likely, and it is what happened to CL-878's stamps. Mitigation built: one command with
   no arguments. Not built: a nightly receipt. That is a new health question with its own checklist, and it is
   named in LEFTOVERS rather than slipped in here.
2. *Every close keeps failing T, so G is never stamped.* Then the reader says so in words ("no run on this record
   has FINISHED a G phase") instead of printing T as the answer. Pinned by the tool test.
3. *The stamps are read as work, not elapsed time.* A close waiting for a gate slot a peer holds has a long G that
   is the queue's, not the gates'. The module docstring says the seconds are elapsed time, which is what a slot is
   held for; it does not separate waiting from running. Stated as a limit.
4. *A new phase is added and the reader drops it.* It carries unknown names through
   (`test_an_unknown_phase_name_is_carried_through`).
5. *A stamp inside a loop floods the record.* Each stamp here is outside every loop: at most 12 lines a close.
6. *A phase raises and its "finished" is printed anyway by a finally.* Not built that way, on purpose, and pinned
   (`test_a_gate_side_that_raises_is_left_started_and_unfinished`).

## Research (graded)

One research leg (the `research-leg` agent, 2026-11-20) on one question: is a nested start/finish record right for
attributing elapsed time, and how does it mislead? Every source below was read in full text through the fetch
tool, whose extraction caps a quote at about 125 characters, so several quotes are exact fragments. **Nothing is
graded A:** no source was independently replicated in what was fetched.

| Grade | Source | What it says, quoted | Scope limit for us |
|---|---|---|---|
| B | Sigelman et al., "Dapper, a Large-Scale Distributed Systems Tracing Infrastructure", Google Technical Report dapper-2010-1, 2010 (a technical report on Google's own system, not peer-reviewed; Google sells cloud tracing) | section 2.1: *"the tree nodes are basic units of work which we refer to as spans"*; section 7: *"a traced request can be blamed for a deceptively large unit of work"* and *"a request may be slow not because of its own behavior, but because other requests were queued ahead of it"* | RPC trees across hosts, sampled; section 7: *"Dapper's design was targeted at on-line serving systems"*. Not a batch job, not a killed process |
| B | Kaldor et al., "Canopy: An End-to-End Performance Tracing and Analysis System", SOSP 2017 (peer-reviewed, but Facebook describing its own system, not replicated) | section 4.2: a model builder must *"handle incomplete model elements, e.g. blocks or edges missing end events"*; section 5.1: *"The median wallclock time for web requests increases by 2.14% with tracing enabled"* | its own section 6 excludes us: *"The main scenarios we've encountered where Canopy's assumptions don't apply are long running dataflow pipelines"*. The repair for a missing end is not specified |
| B | OpenTelemetry Specification, Trace API and SDK (a vendor consortium specifying its own tool; normative, no measurement; graded B as `research/R-F09-loop-record.md` graded it) | API: *"The `Span`'s start and end timestamps reflect the elapsed real time of the operation"*; *"`End` MUST NOT have any effects on child spans"*; *"Any span that is created MUST also be ended"* | says nothing on accuracy, and nothing found on a span still open at a kill |
| B | Brendan Gregg, "Off-CPU Analysis" and "Off-CPU Flame Graphs", author's site (practitioner-measured, self-published; he sells books, training and consulting) | *"We are missing 38.2 seconds!"* (elapsed against user plus system time); of concurrent threads: *"their total wait time sums to be higher than the elapsed tracing time"* | Linux threads; his overhead figure is for scheduler-event tracing, not a dozen stamps a close |
| B | **CONTRARY.** Curtsinger and Berger, "Coz: Finding Code that Counts with Causal Profiling", SOSP 2015 (peer-reviewed; the authors evaluating their own tool; no replication fetched; the interest is authorship, not a product) | section 1: *"Code that runs for a long time is not necessarily a good choice for optimization"*; *"Optimizing fa away entirely will only speed up the program by 4.5% because fb becomes the new critical path"* | in-process threads, throughput; not an hours-long multi-process batch |
| B | PEP 418 (Stinner), Python's clock functions (a language specification with the author's own measurements; no commercial interest) | *"Monotonic clock, i.e. cannot go backward. It is not affected by system clock updates"*; the system clock *"is changed manually or adjusted automatically by NTP"* | clocks only; a monotonic value does not compare across processes or reboots |
| E | Whether Coz's claim holds for our gates (run several at once inside a side): does shortening the longest gate shorten G? | unmeasured here | worth pre-registering before any row shortens G |

NOT USED: Eaton et al., "Distributed Latency Profiling through Critical Path Tracing" (ACM Queue 2022), four fetch
routes refused, no text read. Fonseca et al., X-Trace (NSDI 2007), fetched, nothing relied on. One-second stamp
resolution: no source found (searched: the six above). Overhead of a handful of stamps on a multi-hour job:
unsourced, no source measured it.

**Decide on A: there is none.** So nothing here is decided on the literature. B shapes four things:

1. *Elapsed time is what a start/finish pair records* (OpenTelemetry). The module says "elapsed", and says it is
   what a slot is held for.
2. *Concurrent children sum past the parent* (Gregg), which is our own measurement (1.55 times). So a side is
   stamped whole and gate lines are never added.
3. *A missing end event is a case the reader must handle* (Canopy). Ours keeps it apart as `open` and `at_least`.
4. *The contrary source stands and is not answered by this build* (Coz): the larger phase is not thereby the
   one worth shortening. The reader prints which is larger and claims no more. The E row is the next row's.

Stamps use the wall clock in UTC, not a monotonic clock, because a stamp must be comparable with the queue's
`started` and `finished` rows, which are another process's (PEP 418: monotonic values do not compare across
processes). The cost is that an NTP step inside a close moves a figure. Chosen a priori; phases here run minutes
to hours and the step is seconds.

## Reconciliation

- **Code (what runs):** T then G inside one call, one stamp around both; G skipped once another check failed.
- **Vault (what was ruled):** R-CL607-1 (addendum 1116), every selected gate runs; R-CL592-3, G is not run once
  another check failed (self-resolved, provisional, in force). CL-891's row: *"the evidence decides whether to
  shorten T's selection or G's runs within that ruling"*. Nothing ruled says how the time is to be recorded.
- **Research (what is known):** a start/finish pair records elapsed time; it over-reads when children are added
  and it does not say what shortening would save.

Where they disagree and why. (1) `research/R-F140-close-cost.md` prices gates from budgets and CL-891's row quotes
that as the gates' cost: an estimate standing where no measurement exists (unbuilt intent, not a stale document).
(2) The row expects "the evidence" to decide between T and G; Coz says a time share alone does not. The row is not
wrong, it is incomplete: the split is necessary for that decision and not sufficient. Recorded as a LEFTOVER.
(3) R-CL592-3 means a failing close never stamps G. That is the ruling working, and it is why the first G reading
has to wait for a close that passes T.

## Simulation

No figure, threshold or policy moves, so no `scripts/mc_` gate is owed and none is written: nothing is chosen
between arms, no number enters a decision path, and no verdict changes (pinned). The scenario check the drill asks
for after a simulation is done against the research instead: concurrent children (stamped whole, never summed),
missing end (kept apart), work against waiting (stated limit, not solved), clock (stated), overhead (at most 12
lines a close, unsourced as a cost and not measured).

## Break-test (seven items)

- *Reused holdout / hindsight labels / uncounted trials:* not applicable, nothing is fitted or selected.
- *Small N per cell:* applies to the READING, not the build. Zero closes have stamped G. The tool prints how many
  runs each total stands on, and says "not read yet" at zero.
- *Cost differences:* a dozen printed lines a close. No new subprocess, export or git call.
- *A settled ruling it re-opens:* none. R-CL592-3 and R-CL607-1 are untouched and the first is pinned again.
- *An existing module it duplicates:* `tools/capability_inventory.py --check close_runs` names one module
  (`governance/pytest_launch.py`, unrelated); `--check phase` names 99, none reading a close's output.
  `research/measure_cl878_close_localisation.py` reads the same record for probes and windows, not phases, and is a
  research script. `close_queue.fold` is NOT duplicated: it keeps a job's last run by design, and `runs` is the
  per-run view it does not give.
- *What broke and was fixed during the build:* (1) my first reading (G2 above) was wrong, by measurement. (2) The
  first reader left a RUNNING close's open phase out of its line entirely; `open` was added and is pinned. (3) The
  test file's first docstring said each twin passed on HEAD; none could, the reader did not exist. Corrected.

## Proof

- Plants on HEAD's bytes (a7a32eca: `handoff_check.py` and `tools/handoff_check.py` restored from HEAD, the reader
  absent): 13 collected, 13 failed. After the build: 15 collected, 15 passed (two nodes were added after the HEAD
  run, for the per-run record and the tool).
- What must not move: the existing close tests, in the focused set below.
- Contract (what `fix_loop.py contract` would have held): quiet, nothing, since no health question fires on this
  today; unmoved, every check's verdict; by, the first close that passes T under the new stamps, at which point
  `py -3.14 tools/close_phases.py` must print a T against G line.

- Focused (`py -3.14 tools/suite_time.py focused --paths <the six changed paths> --run`, selector test-select-4
  direct, 36 test files): 686 collected, 685 passed, 1 failed. The failure is
  `tests/test_cl573_close_gate_cost.py::test_a_narrowing_that_would_leave_nothing_reads_the_whole_range`: git in its
  own temp repository, *"error: unable to write file .git/objects/27/6b10...: Permission denied"* then *"fatal:
  failed to write commit object"*, under 12 workers. Run alone on the same tree it passes (1 passed). ENV, not this
  change: the test builds a temp repository and never reaches a line this build touches before it fails.

## Results on the live record after the build (2026-11-20, `py -3.14 tools/close_phases.py`)

*"CLOSE PHASES: 132 run(s) on the record; 13 with no output file to read; 0 stamp T apart from G (CL-891); 119 do
not"* and *"no run on this record stamps T apart from G: which of them the hours went to is NOT READ"*. That is
the honest reading today: the stamps exist from the first close run on a commit that carries this build, and the
T against G line needs one close that passes T. With `--since 2026-11-20` the reader names the two runs that
ended inside red cause (at least 6.74 h and 6.73 h) and the two closes then running.

**Agreement:** the three legs agree on the mechanism and disagree on what it is good for. Code, vault and research
agree that T and G were inside one stamp, that a start/finish pair is the record of elapsed time, and that
children run at once must not be added (our 1.55 times; Gregg). They disagree on the row's expectation that the
split "decides" what to shorten: the contrary source (Coz, B) says a time share does not predict a saving, and no
A-grade source settles it. So the build delivers the reading and claims no more, and the question "does
shortening the larger phase shorten the close" is an E row for whoever takes the next close-time fault. One thing
no leg could supply: a single close's G measured apart from T. None exists yet.
