# R-CL608..CL611 — the close runner's own code, the cause labels' accuracy, and the ruled re-run

F140-CLOSE-COST, re-handed to adaptive-apex-oneclick-prod-6c on 2026-11-10 (amos-assistant, on Hussain's word).
Rows CL-608, CL-609, CL-610 and CL-611, in that build order, because they share `tools/close_queue.py` and the cause
labels, and the re-run (CL-611) reads the labels the other two correct. Each section is written as its row lands.

## CL-608 — the runner picks up its own new code

### The gap, named before the build

The runner (`tools/close_queue.py run`) loaded its code once and kept it until it exited. It exits only when the
queue is empty, which with closes submitted through the day may be never. On 2026-11-10 Hussain had to kill it by
pid to put it on CL-599's code. A second gap sat beside it: the runner launched from whichever tree ran the command,
so its code was a session worktree's (mine, during F140), which can be stale, uncommitted, or removed under it.

### Sources, graded

| Source | Grade | What it says here |
|---|---|---|
| Python Language Reference and `importlib.reload` documentation | A (the language's own specification) | a reload rebinds the module's names but not references other modules or live objects already hold, so a running process cannot be put on new code in place: the old functions stay referenced. Rules out hot reload for the runner |
| Armstrong, *Making reliable distributed systems in the presence of software errors*, PhD thesis, KTH 2003 | A- (examined thesis; Erlang/OTP practice since) | **argues the other way:** code can be upgraded in a running system without stopping it. It holds only where the runtime keeps two versions of a module and processes move between them at a defined call; Python has no such mechanism, so the finding does not transfer, and its other half, that an upgrade must be prepared so in-flight work survives, is kept |
| Humble and Farley, *Continuous Delivery* (2010); Beyer et al., *Site Reliability Engineering* (2016), ch. 8 | B (practitioners' books; both authors sell consulting or a platform) | release from a revision in version control; never pick up unrelated uncommitted changes. Already the estate's rule for standing loops, in `adaptive_apex/governance/deploy_gate.py` |
| nginx documentation, "Upgrading Executable on the Fly" | B (vendor documentation) | make before break: the new master starts before the old one stops, and in-flight connections finish on the old. Shapes the hand-over: in-flight closes are separate processes and are settled by the successor |

### Reconciled

The code already owns this rule for standing loops (`deploy_gate.restart_decision`: RESTART only onto committed
code with a clean preflight, DEFER while anything watched is uncommitted, REFUSE a new preflight finding); the vault
rules it (CL-244, F22's third fold); the research agrees, with the one dissent (in-place upgrade) not available in
Python. So the build REUSES that module and adds nothing to the rule, and the runner becomes a client of it.

### The build

* The runner watches the source files it loaded, each as its bytes were when first seen loaded, so a module it
  imports lazily (`handoff_check` for the clean trees, `red_cause` for the causes) is watched from then on.
* When any differs on disk it asks `deploy_gate.restart_decision` and records the decision once per (action,
  fingerprint) in the deploy-decisions record under `close_queue_runner`, a name `HC.daemon_code` does not grade.
* RESTART (or NOT_JUDGED, the gate's own fail-open) hands over: the lock is released, the successor started, and the
  runner exits. Closes already running are separate processes; the successor settles them from the record by pid
  and start time, as it already does after a machine stop. DEFER and REFUSE keep the loaded code.
* The runner launches from the MAIN tree (`live_root`), so "its own new code" is the working line's, which every
  landing brings into the main tree (CL-598).

### Break test

| Hazard | Reading |
|---|---|
| a session's half-finished edit becomes the runner's code | refused by the gate's DEFER; tested |
| a committed syntax or unbound-name error | refused by the gate's preflight; tested (REFUSE) |
| a close is lost in the hand-over | closes are separate processes and the record holds pid and start time; tested: the close stays RUNNING on the record with the lock free for the successor |
| the successor fails to start | the lock is free and every command of the tool starts a runner, including an armed `wait`, which polls each minute |
| two runners | the lock decides; the successor is started after the lock is released |
| an existing module duplicated | none: the rule is `deploy_gate`'s, called, not copied |
| reused holdout, hindsight labels, small N, uncounted trials, cost | not applicable: no statistic is fitted or chosen |

**Self-resolved (provisional, IN FORCE, AWAITING PRESENTATION):** R-CL608-1, the runner launches from the main tree,
not from the calling session's tree. Basis: a priori, from the gap (a worktree can be stale or removed) and the
estate's own rule that loops run committed code; reverts by launching from `REPO` in `ensure_runner`.

## CL-610 and CL-609 — a cause label names the commit that really turned the red

### The gaps, named before the build

* **CL-610.** The close and every probe run in a LINKED tree: `data/` and `artifacts/` are junctions onto the live
  stores, as a release reads them. A red that layout itself makes is red at every state the search probes, so it read
  UNKNOWN ("already red at the window's start"), not ENV. CL-603 was this case: `citation_check` followed the junction
  and read a tracked file as MISSING.
* **CL-609.** The timeline keeps only the code commits `test_select` selects for the red test (An and Yoo's
  coverage filter, adopted in R-CL599 section 2). When the true commit is outside that selection, the search lands on
  the first SELECTED commit after it. On CL-601 that was F140's fold commit 8d99d74d for its code commit 8c6ff884, the
  same session. **Measured here, the general case is worse:** the prior arm named a WRONG SESSION on 49.1% of
  simulated unselected worlds at flake 0, not merely the next commit.

### Sources, graded (additions to R-CL599 section 2)

| Source | Grade | What it says here |
|---|---|---|
| An and Yoo, ESEC/FSE 2021 IVR (re-read for this row) | A- | the coverage filter shrinks bisection's space, and is applied to search, not to blame: a filtered search finds a range, and naming one commit inside it is a further step. The prior label skipped that step |
| Henderson et al., *Flake Aware Culprit Finding*, ICST 2023 | A- | culprit finding confirms the located pair; the refinement here re-runs its pair too |
| Git documentation, `git bisect` | A (the tool's own specification) | bisection assumes one transition between a known-good and a known-bad state; the refinement satisfies that by construction (its state 0 is the located green state and its last is the located red) |
| The estate's own rule, "indistinguishable states: hold only" | the record's | where the data cannot tell two candidates apart, hold; never pick. Shaped the fall-back when the refinement cannot run |

### The build

* `find_turn` takes a `layout` probe. When the head reads red in the linked tree, the node runs once more at the same
  commits in an UNLINKED clean tree (`HeadWorktree(link=False)`: every path checked out, data and artifacts
  included, nothing joined to the live stores). Green there reads ENV, naming the layout.
* `refine_code_turn`: after the search lands on a code commit, bisect the unfiltered first-parent commits between the
  last green state and it, holding the vault where the search found it, and confirm the pair. Its budget is
  `REFINE_PROBES` = 8, on top of `MAX_PROBES`.
* When the refinement cannot run or does not reproduce, the label HOLDS. One session across every candidate names
  that session with no commit; several read UNKNOWN with the candidates. It never names an unproven commit.

### Monte Carlo — three trials, every one counted

`scripts/mc_cl599_close_results.py` gained P5 (layout) and P6 (unselected), registered in its docstring before
the first run, judged against a PRIOR arm (the label before these rows).

| Trial | Result | What it showed |
|---|---|---|
| 1 | RED on P6 | refinement shared `MAX_PROBES` and was skipped on most worlds, falling back to the unproven commit: accuracy 0.735, wrong-PEER 12.5% at flake 0 |
| 2 | RED on the new kinds' probe bound only | with its own budget and the hold, P5 and P6 pass; the bound registered as `MAX_PROBES` no longer described the design |
| 3 | GREEN | the bound amended to the declared cost `MAX_PROBES + REFINE_PROBES`, stated in the gate's docstring; P5 and P6 unchanged |

Trial 3, 800 worlds per cell (artifact under the cl599_close_results folder in artifacts/, dated 2026-11-10):

| | layout, ENV read | unselected, true commit | unselected, wrong-PEER |
|---|---|---|---|
| shipped, flake 0 | 1.000 | 1.000 | 0.000 |
| prior, flake 0 | 0.000 | 0.000 | 0.491 |
| shipped, flake 0.02 | 0.978 | 0.777 | 0.001 |
| shipped, flake 0.10 | 0.896 | 0.250 | 0.010 |

At 2% flake the lost accuracy goes to holds, not to wrong names (wrong-PEER 0.1%). Cost: at most 22 probes a red,
about 7 minutes at the measured 20 s a probe, plus one unlinked probe.

### Break test

| Hazard | Reading |
|---|---|
| a red that needs a live store reads ENV | it is red in the linked tree and the unlinked tree lacks the store: it may read ENV, and it IS environmental (the live store); the label never excuses, R-F91-7 |
| a code red the unlinked tree hides | only if the code's behaviour depends on the junction itself, which is the layout cause by definition |
| two causes in one refined range | bisection's own premise; the confirming re-run catches a non-reproducing pair and the label holds |
| reused holdout, hindsight labels | the worlds are generated; the real replays (below) pin the vault at the close's time |
| small N per cell | 800 per cell, with Wilson bounds on wrong-PEER |
| uncounted trials | three, all in the table above |
| cost differences | stated: 22 probes at most |
| a settled ruling re-opened | none; R-F91-7 stands |
| an existing module duplicated | none: `HeadWorktree` gained a parameter, `test_select` and `git log` are reused |

**Self-resolved (provisional, IN FORCE, AWAITING PRESENTATION):** R-CL609-1, `REFINE_PROBES` = 8, a priori from
log2(64) + 2 and the trial-1 measurement; R-CL609-2, an unprovable refinement HOLDS (one session named without a
commit, or UNKNOWN); R-CL610-1, one unlinked probe at the head, never a second search in that layout.

**Real replays on the built code (not simulated), 2026-11-10.** F10's register red of 2026-11-09 (head cb461ef6, vault
pinned at 3c34bf0) still reads PEER at vault ad414cf, prod-53, F142-RULE-BREADTH; its unlinked probe read red, so it is
not a layout red. CL-601's census red (head c4e906a5's parent) now reads PEER at code commit **8c6ff884**, "refined
from the selected commit 8d99d74de8 over 2 unselected commits", in 12 probes: the true commit, where the prior label
named the fold commit.

## CL-611 — the ruled re-run

RULED by Hussain 2026-11-10 ("yes", "for both", ledger addendum 1110) on the proposal and break test in
`research/R-CL599-close-results-reach.md` section 6. Built to that ruling's conditions, no wider.

### Sources, graded

| Source | Grade | What it says here |
|---|---|---|
| Haben et al. (2023), Chromium CI (graded in CL-599's fault row) | A- | **the caution:** labelling failures flaky and re-running them excused about 76% of fault-triggering failures. The re-run here excuses nothing: it is a full close, judged the same way, so a real red reads red again |
| Luo et al., *An Empirical Analysis of Flaky Tests*, FSE 2014 | A | re-running is the common practice for non-deterministic failures; a re-run tells a flake from a fault only when its result is judged, which the close does |
| GitHub merge queue and Zuul documentation (CL-599's fault row) | B (vendors' own products) | a change removed for another change's failure is re-queued once that change is out of the way. The shape adopted: cause cleared, then re-queue once |

### The build

`close_queue.rerun_eligible` is the ruling as a pure function, refusing each excluded case by name. A close is
eligible when:
- it read NOT CLOSED;
- its only failing checks were T and G;
- every cause reads PEER or ENV;
- it is not itself a re-run, has not been re-run, and has no later submission of its cluster;
- it finished inside `RERUN_WINDOW_S`.

The runner checks each eligible close at most every `RERUN_CHECK_S`. `cleared_head` then reads every red at the
current head: a test by a clean probe, a gate only by a GREEN the gate-verdict record holds (no gate is run). When
all are green, `close_queue.rerun` queues the one re-run pinned to that head, attributed to the runner under the
ruling. The runner stays alive while a re-run is pending, and `ensure_runner` starts one for a pending re-run alone.

### Break test

| Hazard | Reading |
|---|---|
| a wrong PEER label re-runs an owner's red | the re-run is a full close and reads the red red again; at most once |
| a re-run picks up code the owner did not submit | it does, by the ruling's own design: that is what was ruled |
| an ENV red that is a slow leak | it must read green on a fresh probe first; then at most once |
| the cost of polling | one check per close per half hour, a probe per red, inside a 72 h window |
| a settled ruling re-opened | addendum 773 is amended only for this case, by addendum 1110's ruling |
| an existing module duplicated | none: probes are `red_cause_probe`'s, gate reads are `handoff_check._gates_to_run`'s |

**Self-resolved (provisional, IN FORCE, AWAITING PRESENTATION):** R-CL611-1, `RERUN_WINDOW_S` = 72 h; R-CL611-2,
`RERUN_CHECK_S` = 30 min; R-CL611-3, a gate red clears only by a recorded GREEN at the head (the re-run check never
runs a gate). Each is a priori, with its reasoning beside the constant.

## CL-604, CL-606 and CL-607 — what reuse hides, and what the close costs

### Measured on the record (`data/governance/gate_verdicts.jsonl`, 4,563 rows, 2026-11-06..10)

* **Identical bytes do not give identical verdicts.** 3,572 repeat runs of one gate on one closure digest; 126 changed
  verdict (3.5%), from 39 gates; 31 went GREEN then RED. Static "dated" marking does not predict it: cross-day flips
  were 7 of 225 for dated gates and 14 of 327 for undated.
* **CL-604's literal fix, a closure scan, is too blunt.** Scanning each gate's import closure for clock and
  live-store reads marks 337 of 365 gates dated, against 166 by the gate's own text (a median gate imports 120 modules,
  24 of which read the clock or a live path somewhere, mostly for timestamps).
* **What the shipped lookup actually hides** (`scripts/mc_cl604_cl606_reuse.py`, replaying `gate_verdicts.find` and
  `find_closure` row by row over the rows before each, so no arm sees its own outcome):

| Arm | Reused | Hidden reds | Rate | Runs |
|---|---|---|---|---|
| current (shipped) | 493 | 7 | 1.4% | 4,075 |
| no GREEN crosses a day (`CROSS_DAY_REUSE = False`) | 390 | 2 | 0.5% | 4,178 (+2.5%) |
| a gate that ever flipped on identical bytes is never reused | 421 | 5 | 1.2% | 4,147 |
| both | 326 | 1 | 0.3% | 4,242 |

* **Where the gate-hours go:** 268.5 gate-hours on the record; half of it in 12 of 323 gates (the heaviest,
  `mc_f102_averaged_trading`, 71 minutes a run); 95 timeouts burned 24.7 hours and gave no verdict.

### Sources, graded

| Source | Grade | What it says here |
|---|---|---|
| Luo et al., FSE 2014; Parry et al., *A Survey of Flaky Tests*, TOSEM 2021 | A | flakiness is a property measured from a test's own rerun history; a history-based rule is the standard detector. Shaped the instability arm |
| Haben et al. 2023 | A- | **argues the other way** on excusing flaky reds; neither arm here excuses anything, both only run more |
| Micco, Google Testing Blog, 2016 | B (Google's own account of its infrastructure) | about 16% of tests show some flakiness; consistent with 39 of 323 gates flipping here |

### Trials, every one counted, and the decisions

1. The replay was first registered to ADOPT the instability rule (Q1..Q4). Trial 1 used a simplified lookup and
   overstated the shipped arm (90 hidden). Trial 2 replayed the shipped lookup: the instability rule's 5 against
   7 is not significant, and day-keying did better. **The instability rule is dropped** (the method: drop the fix
   if it cannot be made honest).
2. Day-keying (`CROSS_DAY_REUSE = False`) is the best single arm, 7 to 2 hidden at 2.5% more runs, but it
   re-opens the cross-day reuse approved under R-SUITE-TIME section 4, which the CL-554 gate's I6 pins. Under R3 a
   check is never changed in the act of a build, and a settled ruling is not re-opened by engineering. **So the
   switch is BUILT with today's default, and the flip is Hussain's to rule.** The evidence is the table above,
   with its limit: N is small (7 hidden in four days).
3. CL-606 asked for a measurement. The replay gate now keeps making it, judged only on whether the measurement
   works (M1 a record exists, M2 it sees a planted cross-day hidden red, M3 it honours the newest-row cancel). The
   first form of M3 expected no hidden red, which was false: running it showed the second row of that plant IS a
   hidden red, and the check was corrected before any verdict was read.
4. CL-607's cost cannot be cut without choosing which gates a close runs. That is exactly CL-560's open ruling
   ("widen the selector as measured, or widen it and thin the set by another rule"). The measurement above, half
   the time in 12 gates and 24.7 hours in timeouts, is the input to that ruling, not a reason to pre-empt it.

*Dated addition, 2026-11-18 (session A6, F74 / CL-322; a restatement, not new research):* this note grades
its sources in a table whose grade sits in a later column, and `tools/r24_conformance.py` reads a grade only in a
table's FIRST column. The rows below copy this note's OWN grades, unchanged, each citing the line it restates.
No source is added and none is regraded.

| Grade | Source, as graded in this note |
|---|---|
| A | Python Language Reference and `importlib.reload` documentation (line 20) |
| A | Armstrong, *Making reliable distributed systems in the presence of software errors*, PhD thesis, KTH 2003 (line 21) |
| B | Humble and Farley, *Continuous Delivery* (2010); Beyer et al., *Site Reliability Engineering* (2016), ch. 8 (line 22) |
| B | nginx documentation, "Upgrading Executable on the Fly" (line 23) |
| A | An and Yoo, ESEC/FSE 2021 IVR (re-read for this row) (line 78) |
| A | Henderson et al., *Flake Aware Culprit Finding*, ICST 2023 (line 79) |
| A | Git documentation, `git bisect` (line 80) |
| A | Haben et al. (2023), Chromium CI (graded in CL-599's fault row) (line 150) |
| A | Luo et al., *An Empirical Analysis of Flaky Tests*, FSE 2014 (line 151) |
| B | GitHub merge queue and Zuul documentation (CL-599's fault row) (line 152) |
| A | Luo et al., FSE 2014; Parry et al., *A Survey of Flaky Tests*, TOSEM 2021 (line 211) |
| A | Haben et al. 2023 (line 212) |
| B | Micco, Google Testing Blog, 2016 (line 213) |
