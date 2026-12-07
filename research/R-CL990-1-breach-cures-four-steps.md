# R-CL990-1 — the cure for the budgeted gates whose 984 budget no longer holds (four steps)

F118 / CL-990, session A7, worktree wt-A7. The reader is `adaptive_apex/health/gate_budgets.py` (ac1a667a, ledger
addendum 1474). It reads 10 of 26 budgeted gates BREACHED on the live verdict store at run_on 2026-11-30. This ask
is what to do about each. Coordinated with A6 (R-CL958-2): no gate is in both. A6 is not re-measuring mc_f91 or
mc_f12_station.

~~Four-step: step 3 of 4~~ (struck 2026-12-02 at step 4c; see the dated note at the end of section 5)

## 1. Step 1 — the claim routed, then every option broken alone on our stores

### 1.1 The claim, with its file and its quote (R4)

`adaptive_apex/governance/release_gates.py`, the CL-423 (C) block: *"the first TIMEOUT under a three-times budget
re-opens CL-423. A budget is never widened to pass one run."* Addendum 984's rule: each budget is *"THREE times
its recorded measurement, rounded up"*. The trigger has fired for ten entries. The rule names the re-open and
not the cure. Any new budget is a ruled number (984), so it is an ask.

### 1.2 Measured (derived from data, live `data/governance/gate_verdicts.jsonl`, run_on 2026-11-30; `research/measure_rcl990_1_options.py`)

Finished runs (GREEN or RED) on or after each gate's first breach:

| Gate | Budget | Measured | First breach | Timeouts | Finished after | Fastest / median / slowest (s) | Slowest / budget |
|---|---|---|---|---|---|---|---|
| mc_f102_averaged_trading | 13,005 | 4,334.8 | 11-19 | 27 | 9 | 9,314 / 10,607 / 12,554 | 0.97 |
| mc_f100_vault_readers | 7,230 | 2,409.8 | 11-20 | 46 | 22 | 4,468 / 5,939 / 7,115 | 0.98 |
| mc_f12_station | 9,427 | 3,142.1 | 11-19 | 27 | 15 | 6,278 / 8,129 / 9,416 | 1.00 |
| mc_f91_session_accountability | 2,809 | 936.2 | 11-22 | 60 | 40 | 558 / 2,373 / 2,809 | 1.00 |
| mc_hunt_by_shape | 5,170 | 1,723.3 | 11-19 | 21 | 2 | 4,474 / 4,591 / 4,709 | 0.91 |
| mc_f21_commit_route | 2,601 | 867.0 | 11-09 | 27 | 84 | 302 / 742 / 2,586 | 0.99 |
| mc_f56, mc_f36, mc_f109, mc_f46 | — | — | 11-30 | 1 each | 0 | none since | — |

The fastest finished run per gate file (gate digest), in order of first appearance since the entry's date:
- **mc_f102:** cda91e94 997 s, then f63d9bed (11-10) 4,570 s, then e54080b7 (11-17) 4,960 s. Since 11-19 the
  fastest run on e54080b7 is 9,314 s.
- **mc_f12_station:** ec5a21c6 710 s, then 1af15c2b (11-10) 3,416 s. Since 11-19 the fastest run on 1af15c2b is
  6,278 s.
- **mc_hunt_by_shape:** one file, c48d0c56, all along: 2,002 s, and 4,474 s since 11-19.
- **mc_f100:** one file, 4da98bd8: 2,846 s on 11-17, then 4,468 s.
- **mc_f91:** one file, 94c77801: fastest 558 s, median 2,373 s. Its CL-832 limit says it grows with the
  assignments ledger.
- **mc_f21:** three files, fastest 302 to 575 s, median 742 s, slowest 2,586 s: a spread of 8.6x.
- **The four with one timeout each:** every earlier finish was well under budget (mc_f46 slowest 1,521 s against
  3,218 s), and the timeouts all fell on 2026-11-30.

**So the ten are three groups, not one:**
- **G-GROWN** (f102, f12, hunt, f100): the fastest run itself doubled. For f102 and f12 that came partly with
  edits to the gate's own file (4.6x and 4.8x), then a further doubling on an unchanged file. For hunt and f100
  it came on an unchanged file.
- **G-SPREAD** (f21, f91): the fastest run is far below the budget, but the spread reaches it.
- **G-ONCE** (f56, f36, f109, f46): one timeout on one loaded day.

**LIMITS.**
- A row carries no machine load.
- Finished runs are CENSORED by the budget: no gate can finish above it, so the slowest/budget figures of 0.91 to
  1.00 are a ceiling, not the distribution's tail.
- 3x the fastest finished run is a LOWER bound on a solo 984 re-measure, not one.

### 1.3 Every option, broken alone on those stores

**O1. Keep every budget as it stands.**
- Breaks on: the record. 212 timeouts and 363.2 gate-hours in 22 days, and each one re-runs in every close and
  promotion that selects it.
- The rule itself says a timeout re-opens the budget, so this option overrules 984's own trigger.
- **Holds only for G-ONCE**, where one loaded day is all there is.

**O2. 984 as written: re-measure each gate solo, budget 3x.**
- G-GROWN: the lower bounds are f102 ≥ 27,942 s (7.8 h a selection), f12 ≥ 18,833 s, hunt ≥ 13,422 s and
  f100 ≥ 13,405 s. With `BUDGETED_CONCURRENCY` 4, f102 alone would hold a slot for up to 7.8 h on both sides of
  every close that selects it. CL-946 measured the slots as already oversubscribed (1,041 gate-hours demanded
  against about 840).
- **Breaks on G-SPREAD:** 3x the fastest run would have cut off 33 of f21's 84 finished runs and 27 of f91's 40.
  A solo figure does not transfer to the lane. R-CL958-2 found the same for its four (*"The solo figure measured
  in a worktree does not transfer to the release lane for them"*).
- Breaks on the rule's own sentence: *"A budget is never widened to pass one run"*. A re-measure after growth
  widens the budget by design, and for G-GROWN that rewards the growth.

**O3. A budget from the record (for example the slowest finished run, times a margin).**
- Breaks on censoring: the record cannot show a run longer than the budget it had. Every slowest/budget figure is
  0.91 to 1.00, so a budget from the record only moves to where the old one already was.
- It also needs a new margin, which is a new number in a decision path.

**O4. Fix the growth: make each G-GROWN gate fast again.**
- The store names where to look. For f102 and f12 the jumps line up with edits to their own files on 11-10
  (f63d9bed, 1af15c2b). For hunt and f100 the files are unchanged since before the slowdown, so their inputs (the
  estate copy, the vault, `data/`) grew.
- R-CL958-2 §5 found the unbudgeted pool slowed too from 2026-11-20 (median 1.82x).
- Breaks on cost and ownership: each fix is a build in another cluster's gate. No owner is named for f102 (F102),
  f12 (F12), hunt or f100 (F100) in this hand.
- It is also unmeasured: no source in step 2 is read yet on how often a gate can be cut back.

**O5. Take a breached gate out of the release selection until it is cured (an accepted red, CL-474's form).**
- Breaks on S1 and §28.B: a gate taken out tests nothing. An accepted red needs Hussain's ruling for each gate.

**O6. Split by group (the composite):**
- G-ONCE: keep the budget, and re-measure once on a quiet slot. The breach clears if that run finishes inside
  the budget.
- G-SPREAD: keep the budget and route to the gate's owner. f91's growth is CL-832's stated limit. f21's spread is
  contention, which is CL-946's.
- G-GROWN: a cause per gate (O4), with a re-budget (O2) only where the work grew for a reason the owner keeps.
- To break in step 3: it needs owners that do not exist yet. And for G-GROWN, O2 and O4 are still a choice per
  gate.

### 1.4 What step 1 leaves for the later steps

- Step 2 reads the sources on raising a timeout against making the run faster (Eck 2019, Lam 2020, Berndt 2024),
  in full text.
- Step 3 refines O6 and breaks it again.
- One measurement is owed: a solo run of each G-GROWN gate. It tells growth in the gate from load in the lane,
  and turns O2's lower bounds into figures.

**Agreement:** the store and the 984 rule agree that ten budgets no longer hold. They disagree on the cure: the
rule's only instrument is a fresh measurement x3, and the store shows that it breaks on two of the three groups.

## 2. Step 2 — the sources, fetched and quoted in full text

**How each was read.** A research leg found and graded these. I then fetched each paper's whole HTML body
(arxiv.org/html or ar5iv), stripped the markup, and found every quote below verbatim in that text myself
(2026-12-01). A quote I could not find there is dropped, and said so.

### 2.1 Sources used

| Grade | Source (full HTML body) | Finding, verbatim | Scope | Bears on |
|---|---|---|---|---|
| A | Eck, Palomba, Castelluccio, Bacchelli, ESEC/FSE 2019, ar5iv 1907.01466 | *"the size of a single test grew over time without adjusting the max runtime value"*; *"finding the right timeout is unexpectedly hard. The increase of the timeout time is, obviously, the most frequent solution to this type of flakiness (85%), however other fixing strategies such as (i) the addition of code that make the test faster"*; for suite timeouts *"developers frequently decide to take actions able to fasten the execution of the test suite (75% of the cases)"*, and that cause *"appears very rarely (only 4 cases in our dataset)"* | What developers did, not whether it worked. **The 75% rests on 4 cases**, which R-CL932 and R-CL958-2 did not say. | O2 against O4 |
| B | Berndt, Baltes, Bach, ICSE-SEIP 2024, arxiv 2402.05223 (SAP; sells HANA, whose tests these are) | *"Normally, the distribution of a test's execution time is bounded by the respective timeout value. By executing tests with a timeout value of ten hours, we extend this bound"*; *"the new max duration cannot be larger than twice the value of the highest previous execution time"*; *"increasing timeout values to tackle test flakiness results in cost increases with respect to two different aspects. First, if a test execution is stuck, it is interrupted later"* | They removed censoring by re-running each of 709 tests 100 times under a ten-hour cap. They did not model it. The "33% to 100%" figure R-CL958-2 quotes was not found in this paper's text, so it is not used. | O3 (censoring), O2's cost |
| A | Hutter, Xu, Hoos, Leyton-Brown, *Artificial Intelligence* (journal), ar5iv 1211.0906 | *"Capped runs only yield a lower bound on algorithm runtime, but are typically treated as having succeeded at the captime"*; *"simply dropping censored data yielded consistent underestimates ..., while treating censored data as uncensored at [the captime] yielded good predictions up to [it] (but not above)"*; Kaplan–Meier estimators *"are undefined beyond the largest uncensored data point"* | Solver runtimes, not CI gates. It tells which direction each treatment errs. | O3 breaks (step 1) |
| A (direction; one study) | Xu, Papka, Lan, "SafeWall", arxiv 2610.26577v1 (states JSSPP 2026, not verified) | *"Jobs whose recorded runtime reaches or exceeds the requested walltime are effectively right-censored: the true runtime may be longer, but the log provides only the walltime limit"*; *"we therefore cap the runtime label at the requested walltime"*; *"more conservative buffers reduce the underestimation rate at the cost of increased prediction slack"*; *"a small walltime may cause premature job termination, wasting all previously performed computation"* | HPC walltime requests, the nearest analogue to a gate budget. Even this paper caps censored runs and does not model them. | O2 against O3; the cost of a timeout |
| B | Daly, Brown, Ingo, O'Leary, Bradford, ICPE 2020, ar5iv 2003.00584 (MongoDB Inc.; sells the database) | the old system was built for *"Multiple small changes over time causing a drift down in performance"*; a static threshold *"led to a lot of alerts for changes on noisy tests. At the same time it would either miss real changes that were less than the threshold"*; *"The algorithm is very good at accounting for IID noise, but not for correlated noise"* | Run time is tracked apart from pass/fail, over 100 to 500 results. | O4 (find the growth), the G-SPREAD reading |
| B (form; a preprint, not confirmed peer reviewed, sells nothing) | Pei, Sohn, Habchi, Papadakis, arxiv 2305.08592 | *"although the time-based fix strategy of increasing or adding a timeout cannot completely remove flakiness, it is one of the most adopted by developers"*; *"in approximately 63% of them (31 out of 49), developers addressed Asynchronous Wait flaky tests by adapting the wait time"* | 49 web-UI waits of seconds, not whole-run budgets | against O2 alone |

### 2.2 Against, as the step requires

- **Against raising (O2):** Pei, *"cannot completely remove flakiness"*; Berndt, the cost of a stuck run; SafeWall,
  the slack.
- **Against reading the record as the distribution (O3):** Hutter and SafeWall.
- **Against chasing the growth (O4):** Eck's "made faster" share rests on 4 cases.
- **Against isolation:** R-CL958-2 holds Berndt et al. 2024b (*"the load on the testing infrastructure was not
  correlated with test flakiness"*), not re-read here.
- **No source studies a k × one-run budget rule** (also R-CL958-2 §2.2).

### 2.3 NOT USED (not read in full text here)

- **Lam et al., ICSE 2020:** abstract only this time, NOT USED. Its two quotes in R-CL932 are not re-confirmed and are not
  relied on.
- Two sources the research leg read only by machine extraction, never confirmed in full text here:
  - **MongoDB's EC2 variability blog**, on isolation;
  - **Shahedi et al. 2025 and Besbes et al. 2025**, on slowdowns arriving with intended changes and on regression
    alerts.
- Krüger et al. 2022; Rothermel et al. 2002.

### 2.4 What step 2 changes in step 1

- **O3 is dropped.** Two A-direction sources say capped runs bound the runtime only from below, and that reading
  them as finished is good only up to the cap. Our slowest/budget figures of 0.91 to 1.00 are exactly that cap.
- **O2 is a cost, not a cure.** Berndt and SafeWall both price a larger limit. Eck shows raising is what
  developers do most, with no evidence it lasts.
- **O4 is the direction the sources favour for growth** (Eck's growth cause, Daly's drift), but on thin counts.
  On our store it is per gate: f102 and f12 slowed with their own edits, hunt and f100 on unchanged files.
- **The only way to see past the cap is a run without it** (Berndt's ten hours). The solo runs of the G-GROWN
  gates owed in 1.4 are that measurement, so they move from "owed" to the step-3 hinge.

**Agreement:** the sources and the store agree that the record is censored and cannot set a budget. They disagree
on the cure: the sources' most common practice is to raise, their best evidence is to find the growth, and our
store says which applies per gate.

## 3. Step 3 — the options refined from the sources, broken again on our stores, and the recommendation

### 3.1 The run past the cap, measured (derived from data)

**How it was measured:**
- The four G-GROWN gates, each ALONE and serially, through `adaptive_apex/governance/gate_copy.run`. That is a
  close's own harness: a fresh estate copy, the export of 41f5a49a, history carried, and `run_gates`.
- Each cap was raised, in the measuring process only, to TWICE its budget. That is Berndt's way of seeing past the
  cap (§2.1); nothing in the tree changed.
- The script and its output were kept in the session scratchpad; every figure is quoted here.
- The run lasted from 2026-12-01 13:46Z to 2026-12-02 04:30Z.
- **Not a quiet machine.** Peers' sessions ran throughout. The nightly's gates held all four slots from about
  22:25Z, beside the end of f12's run and all of f102's.

| Gate | Budget | Solo verdict | Solo seconds | Over budget | 984's 3x of it | Its own last words |
|---|---|---|---|---|---|---|
| mc_hunt_by_shape | 5,170 | GREEN | 5,780.1 | 1.12x | 17,341 | — |
| mc_f12_station | 9,427 | **RED** rc 1 | 12,166.6 | 1.29x | 36,500 | *"RED: S1"* |
| mc_f102_averaged_trading | 13,005 | GREEN | 18,001.3 | 1.38x | 54,004 (15.0 h) | *"GREEN: I1-I7 OK"* |
| mc_f100_vault_readers | 7,230 | TIMEOUT at the 2x cap | > 14,548.2 | > 2.0x | > 43,645 | the tail ends at S3's result; killed in the next stage (S9) |

**What it settles:**
- **G-GROWN is growth, not load.** Each gate outruns its budget alone. Every recorded solo base (2026-10-28 to
  11-16) is now 1.1x to more than 2x too small.
- **O2 is not feasible for this group.** 984's rule would give f102 a 15-hour budget and f12 10 hours, each
  holding one of 4 slots on both sides of every close that selects it. CL-946 measured those slots already
  oversubscribed.
- **f12's problem is not only time.** It reads RED (S1) when it does finish, so a bigger budget would only turn
  its TIMEOUT into its own red.
- **f100 has no finite figure yet.** Its record shows S3 done and the run ended in S9. Whether S9 has grown or
  hangs is not yet separated: one run, under the cap. (I first called this an "S3 hang" to amos-assistant and
  corrected it the same turn: R4 step 2, the gate's own code, answered it.)

### 3.2 The options, refined and broken again

**O6, refined per group:**

- **G-ONCE (f56, f36, f109, f46): keep the budgets and re-measure once on a quiet slot.**
  - Every earlier finish was under budget: mc_f46's slowest 1,521 s against 3,218 s; f56 2,658 s against 5,694 s;
    f109 2,604 s against 4,112 s; f36 4,013 s against 4,725 s.
  - A finish inside the budget clears the breach when its recorded date moves. That is 984 applied as written to
    a fresh measurement, as every entry since 2026-10-28 was added.
  - **Breaks on:** f36's 4,013 s against 4,725 s leaves 15% headroom. A quiet-slot figure under 1,575 s would
    give a 3x budget smaller than its recorded slowest run. Answer: 984 is "never widened to pass one run", and
    narrowing is not forbidden. But a narrower budget that its lane runs exceed would breach at once. So a
    re-measure that narrows is reported and NOT applied without asking.

- **G-SPREAD (f21, f91): no budget change.**
  - f21's fastest 302 s against a 2,601 s budget means the budget is 8.6x its fastest run. Its timeouts are the
    contention CL-946 owns, and that row's cycle-4 ruling (addendum 1459) put the lever on the standing reds.
  - f91 grows with the assignments ledger, CL-832's stated limit (F74).
  - **Breaks on:** neither owner is held to it. Answer: each gets its owner named in CL-990's Where cell, and
    the reader keeps them AMBER, so the breach stays visible.

- **G-GROWN (hunt, f12, f102, f100): no 984 re-budget, since O2 breaks on cost (3.1). Find the growth instead
  (O4), one fault row per gate, logged through the door to its own cluster, each with its solo figure and its
  digest history (§1.2).**
  - f12 and f102 slowed with their own gate edits of 11-10, then again on unchanged files. hunt and f100 slowed
    on unchanged files.
  - **The interim is the open question:** while those rows are open, each of the four still burns its whole
    budget, on both sides, in every close and promotion that selects it. That was ~~210~~ 291.9 of the 363.2
    gate-hours in 22 days (corrected below).
  - **Two interims, broken:**
    - **(i) carry each as a known red with its fault id, CL-474's accepted-red form.** It stops the burn and
      keeps the gate selected and named. Breaks on: an accepted red needs Hussain's ruling per gate (CL-474),
      and a carried gate stops testing its code while it is carried. Answer: the carry lasts only while the
      growth row is OPEN, and the nightly reader (HC.gates.budget_breach) keeps the gate's timeouts counted.
    - **(ii) leave them as they are until each growth is fixed.** Breaks on: the record, about 9.5 gate-hours
      a day.

### 3.3 The recommendation

1. **G-ONCE:** re-measure each of the four once on a quiet slot. Apply 984 as written where the result keeps
   or widens the budget, and report any narrowing without applying it. No ruling is needed: 984 is the rule,
   applied to a measurement.
2. **G-SPREAD:** no budget change. f21 goes to CL-946's lever and f91 to CL-832 (F74), each named in CL-990's
   Where cell.
3. **G-GROWN:** no re-budget. One door row per gate for its growth (f12's carries its S1 RED too), and time S9
   of f100 alone. **The ask (R-CL990-1): carry each of the four as a known red, with its own fault id, only while
   its growth row is open (interim (i)), so it stops costing ~~about 9.5~~ about 13.3 gate-hours a day.** The alternative is to
   leave them until fixed (interim (ii)).

**Agreement:**
- The store, the sources and the solo runs agree that G-GROWN outgrew its budgets, and that 984's instrument
  (3x a fresh measurement) is the wrong cure there.
- They disagree only on the interim. The sources' most common practice is to raise (Eck's 85%). Our cost
  measure rules that out, and the one alternative left is a carry, which is a ruling.

*Dated correction, 2026-12-02 (session A7):* step 3 first said the four G-GROWN gates cost "210 of the 363.2
gate-hours" and "about 9.5 gate-hours a day". Re-adding the table in section 1.2 / the reader's output gives
97.6 + 93.4 + 70.7 + 30.2 = **291.9 gate-hours, about 13.3 a day over 22 days**. Found while drafting the door rows
CL-1021..CL-1024, which carry the corrected figure. The recommendation does not change. Those four rows were
logged through the door on 2026-12-02 (vault f2fd5e44, code f1785d77), each joined to F118.

*Dated correction, 2026-12-02 (session A7), found while drafting step 4a; R4 step 2 (the mechanism's own
docstring) answered it, and step 3 skipped that step:* interim (i) above says a carry *"in CL-474's
accepted-red form ... stops the burn"*. **It does not.** `adaptive_apex/governance/accepted_reds.py` says of
itself: *"A selected gate reads ACCEPTED only when: its verdict is RED (a ruling that accepts a criterion says
nothing of a TIMEOUT or an ERROR)"*. An accepted gate is still RUN: `release_gates.reading` reads its output
after the run. So CL-474's form saves no gate-hour, and it accepts none of the four's TIMEOUTs. All four time
out inside their budgets in the lane, and f12 does so even solo (12,167 s against 9,427 s).

Searched before saying no other mechanism exists: `release_gates.py`, `promotion.py`, `gate_copy.py`,
`accepted_reds.py` and `tools/suite_time.py`, grepped for quarantine / exempt / withheld / deselect / NOT_RUN.
The only hits are `suite_time.py`'s deselection of live-state TESTS, which is not a gate. No release-gate
mechanism leaves a selected gate unrun.

**So the interim that stops the burn is a mechanism that does not exist yet:**
- **(i') WITHHOLD:** a selected gate whose growth row is OPEN is not run. The reading names it WITHHELD with
  its row, and it never reads GREEN.
- It is a new mechanism in the release gate, and the ask changes with it. The ask is now: may a gate be
  withheld while its growth row is open (i'), or does it run until fixed (ii)? CL-474's form (i) is dropped
  as an interim: it cannot be made honest for a TIMEOUT.
- **What (i') loses:** every verdict the gate would have given while withheld. A GREEN hidden is a check lost.
  A RED hidden is a real defect on the code, unseen. Step 4 measures both on the record.

## 4. Step 4a — pre-registration (committed before the gate script exists)

**The question.** For each G-GROWN gate, what would WITHHOLDING it (i') have saved on the record, and what
verdicts would it have hidden? Is the answer the same for all four, or does it split?

**The gate:** `scripts/mc_rcl990_1_withhold_replay.py`. It is committed alone, after this section. It is a
replay of `data/governance/gate_verdicts.jsonl` in the LIVE tree (`governance/live_root`), read only. It has no
randomness and runs no gate.

**Snapshot:** only rows dated through 2026-11-30 are read, the same `run_on` as the reader's and step 1's
figures.

**The window, per gate:**
- Rows of that gate, every source and both sides, dated from the entry's recorded date (read by
  `adaptive_apex/health/gate_budgets.entries`, the reader's own parse) through 2026-11-30.
- **The withhold window** starts on the gate's FIRST breach day: the first day of a TIMEOUT whose seconds
  reached its budget. A growth row could exist no earlier, so a withhold could start no earlier. Nothing
  before that day is counted as saved or hidden.

**The figures, per gate, over its withhold window:**
- `runs`: the rows.
- `saved_h`: the sum of their seconds over 3,600. This is what withholding saves, every verdict included.
- `hidden_green`, `hidden_red`: the GREEN and RED rows. These are the verdicts withholding would have hidden.
- `finished_share` = (hidden_green + hidden_red) / runs.
- The distinct `gate_digest`s of the hidden REDs are printed, so a RED is tied to the code it read.

**The decision, read once per gate:**
- **WITHHOLD-CANDIDATE:** `finished_share` ≤ 0.10 AND `hidden_red` = 0. The gate gave a verdict in at most
  1 run in 10, and none of them was a red on the code. Withholding loses almost nothing the record shows it
  gave.
- **RUN-ON:** anything else. Withholding would have hidden verdicts the closes used.
  - If `hidden_red` > 0, it is printed as **RUN-ON (HIDES RED)**: a withhold would have hidden a defect.

**The basis of 0.10 (chosen a priori):**
- A close that selects a gate runs it on up to two sides (head and base), so 1 in 10 runs is about one
  verdict per five selecting closes. Below that, the lane is not using the gate as a check.
- No verdict counts were read before choosing it; step 1's table counted TIMEOUTs and their hours only.
- The bar is deliberately strict: a hidden verdict costs a check, a saved hour costs nothing but time.
- Zero hidden REDs is not a threshold. It is the rule that a withhold must not hide a defect that the record
  shows the gate found.

**The plants.** Each must read as stated, or no verdict is read:
- **P-ALLOUT (RED, must alarm as WITHHOLD-CANDIDATE):** a synthetic gate, budget 1,000 s, recorded
  2026-11-01. It has one TIMEOUT at 1,000.5 s on 11-05, then 19 more TIMEOUTs. It must read
  WITHHOLD-CANDIDATE, with saved_h = 20 × 1,000.5 / 3,600 (±0.01) and hidden 0/0.
- **P-ANSWERS (the green twin, must stay RUN-ON):** the same gate and the same first breach. The 19 later
  rows are GREEN at 400 s instead. It must read RUN-ON with hidden_green 19. That twin differs from the plant
  only in whether the gate answers.
- **P-HIDESRED:** the same as P-ALLOUT, with one of the 19 rows RED. It must read RUN-ON (HIDES RED), though
  its finished_share is 1/20 ≤ 0.10.
- **P-WINDOW:** P-ALLOUT, plus 5 GREEN rows dated BEFORE the first breach and 5 rows dated 2026-12-01. The
  reading must equal P-ALLOUT's exactly. That proves the window bounds.
- **P-RECONCILE:** the four gates' TIMEOUT-under-budget gate-hours, summed over each entry's window, equal the
  reader's 291.9 (±0.2), recomputed by calling `gate_budgets.read` on the same snapshot. If they disagree, the
  replay does not read the store as the reader does, and no verdict is read.

**R24 literal:** red = P-ALLOUT and P-HIDESRED; green = P-ANSWERS. The same path: every plant and every live
gate goes through one function, `withhold_reading(rows, budget, recorded)`. Seeds: *"none: a deterministic
replay of a snapshot (rows dated through 2026-11-30)"*.

**What each outcome does (stated before the run):**
- **All four WITHHOLD-CANDIDATE:** the ask is (i') for all four, with the saved gate-hours and the hidden
  counts.
- **A split:** the ask is (i') only for the WITHHOLD-CANDIDATEs. The RUN-ON gates stay on (ii) and are named
  with their hidden counts.
- **None:** the ask is dropped. (ii) stands, and the door rows CL-1021..CL-1024 are the whole cure.
- **f12:** its solo run is RED (S1). Any lane RED of f12 in its window makes it RUN-ON (HIDES RED). The
  recommendation does not overrule that.

**The limits, stated before the run:**
- The record is the verdict a contended lane gave, not the gate's solo verdict. A TIMEOUT hides whatever the
  gate would have said.
- So a WITHHOLD-CANDIDATE is "the lane got almost nothing from it". It is not "the gate has nothing to say":
  f12's solo RED shows the difference.
- That is why the decision is (i') only while a growth row is OPEN. The row's owner runs the gate solo, and
  the withhold hides nothing the owner does not see.
- `saved_h` counts the past. It is no forecast: closes select a gate by what changed, and that mix moves.

## 4b. Step 4a (round 2) — pre-registration, re-registered for the gate's R24 literal form only (committed before the round-2 gate exists)

*Dated 2026-12-02, session A7.*

**Why there is a round 2.**
- The round-1 gate, `scripts/mc_rcl990_1_withhold_replay.py` (c3d7e1b3), declared `"seeds"` as a plain string:
  *"none: a deterministic replay of a snapshot (rows dated through 2026-11-30)"*.
- The commit route refused the results commit: *"its gate scripts/mc_rcl990_1_withhold_replay.py carries no
  conforming R24 literal (seeds is not a dict (str))"*.
- A6 hit the same refusal on R-CL958-2 (section 4b of that note) and took this route. A gate may not be edited
  between its commit and its results (`ask_readiness` G1), so the fix is a NEW gate file.

**The round-1 run is declared, not hidden.**
- It was run once, rc 0, with all five plants True and the reader's gate-h at 291.92.
- It printed *"VERDICT SPLIT: WITHHOLD-CANDIDATE ['mc_hunt_by_shape']; their saved gate-h 32.7"*.
- The per-gate readings were: hunt WITHHOLD-CANDIDATE, f12 RUN-ON (HIDES RED), f102 RUN-ON (HIDES RED), f100
  RUN-ON.
- Its results were never committed. The replay is deterministic on a fixed snapshot, so round 2 cannot differ
  unless the code differs, and the gate checks that.

**Re-registered, unchanged except as stated:**
- Every clause of section 4 stands: the window, the figures, the decision, the 0.10 bar, the plants, the
  consequences and the limits.
- **The gate is** `scripts/mc_rcl990_1_withhold_replay_r2.py`. It is round 1's file with three changes only:
  - its R24 `"seeds"` becomes `{"fixed": "none: a deterministic replay of gate_verdicts.jsonl rows through
    2026-11-30", "fresh": "not applicable: a later snapshot is the fresh leg"}`;
  - its docstring cites this section;
  - **one added check, which reads nothing new:** it prints round 1's printed readings and saved gate-h. It
    then states whether round 2 equals them, so a difference between the rounds would be visible.

## 5. Step 4c — results, against the pre-registration at 7cfa1b41 as re-registered at ddec74fd, gate 47b0c4b5

**Simulation leg:** scripts/mc_rcl990_1_withhold_replay_r2.py

Round 2 was run once, 2026-12-02, in wt-A7 against the live store (rows through 2026-11-30), rc 0. It printed
*"round 1 (c3d7e1b3, declared in section 4b): EQUAL"*. Every plant read True:
P-ALLOUT, P-ANSWERS, P-HIDESRED, P-WINDOW, and P-RECONCILE. For P-RECONCILE the reader's TIMEOUT-under-budget
gate-hours for the four were **291.92**, against 291.9 pre-registered.

| Gate | First breach | Runs in the withhold window | GREEN | RED | TIMEOUT | Saved gate-h | Finished share | Reading |
|---|---|---|---|---|---|---|---|---|
| mc_hunt_by_shape | 2026-11-19 | 23 | 2 | 0 | 21 | 32.7 | 0.087 | **WITHHOLD-CANDIDATE** |
| mc_f12_station | 2026-11-19 | 42 | 11 | 4 | 27 | 103.8 | 0.357 | RUN-ON (HIDES RED) |
| mc_f102_averaged_trading | 2026-11-19 | 36 | 8 | 1 | 27 | 125.1 | 0.250 | RUN-ON (HIDES RED) |
| mc_f100_vault_readers | 2026-11-20 | 68 | 22 | 0 | 46 | 129.0 | 0.324 | RUN-ON |

**VERDICT: SPLIT.** One gate, mc_hunt_by_shape, is a WITHHOLD-CANDIDATE, with 32.7 gate-hours saved over
12 days (about 2.7 a day). The other three answered in a quarter to a third of their runs.

**What the record shows beyond the reading.** Each point below was read from the same rows. None changes a
reading.
- **f12's 4 REDs** all ran one gate digest, `1af15c2b8e6c`, on head sides 11-19 to 11-29. A fifth, on
  2026-12-01 (`2a4289bd12d5`), is outside the snapshot. That is the S1 red CL-1021 carries. A withhold would
  have hidden it from every close.
- **f102's one RED** is on a SUPERSEDED digest, `f63d9bedd4df`. It ran on the base side of a close on 11-23, at
  base 9f41c6de. Every finished run on the current digest, `e54080b7e39d`, is GREEN: 8 runs, 11-19 to 11-29.
  - The pre-registered rule reads it as HIDES RED, and that reading stands as registered.
  - It would not have moved the reading anyway: f102's share of 0.25 is above 0.10.
- **f100 is not hung in the lane.** It finished GREEN 22 times after its first breach. So the S9 question
  (step 3) is slowness on some runs, not a hang. CL-1024 is reworded to say so when it is next touched.

**Against the pre-registered consequences:**
- The outcome is "a split". The ask is (i') for mc_hunt_by_shape only. f12, f102 and f100 stay on (ii), run
  until their growth rows are fixed. Each is named here with its hidden counts.
- f12 reads RUN-ON (HIDES RED), as pre-registered.

**The size of the ask, stated plainly:**
- (i') is a NEW release-gate mechanism, and on the record it would save about 2.7 gate-hours a day, on one
  gate.
- The step-3 burn of about 13.3 gate-hours a day falls only by that much. The other ~10.6 a day is the
  price of three gates that still answer.
- The cheaper cure for hunt may be its growth row, CL-1023: it is only 1.12x over budget solo (5,780 s
  against 5,170 s).

**Recommendation (replaces step 3's item 3; items 1 and 2 stand):**
- G-GROWN: no re-budget. One door row per gate, already logged: CL-1021..CL-1024.
- **No withhold mechanism now.** For one gate at about 2.7 gate-hours a day, a new release-gate path is the
  larger risk: a gate that reads neither GREEN nor FAIL is a new state in every close's reading. And the
  remedy that frees the hours is CL-1023's growth fix.
- **The ask (R-CL990-1), recast:** confirm interim (ii) for all four: they run, and fail, until their growth
  rows are fixed. Or rule (i') for mc_hunt_by_shape alone, which would be built PROVISIONAL on that word.
- This recommendation re-opens no ruling. (ii) is the status quo under addendum 984.

**Agreement:**
- The store, the sources and the solo runs agree that G-GROWN outgrew its budgets, and that a 984 re-budget
  is the wrong cure (3.1).
- The replay now settles the interim the legs disagreed on. The lane still gets verdicts from three of the
  four, and from f12 a real red. So a carry or a withhold would cost checks that the record shows were used.
  The sources' "raise it" (Eck's 85%) and the record's cost both lose to that for those three.
- They still disagree on hunt alone, where the saving is small and the lost check is 2 GREENs in 23 runs.

*Dated note, 2026-12-02 (session A7):* with step 4 done, the step-line near the top of this note is struck, because the note now carries its simulation leg and its Agreement line.

*Dated note, 2026-12-02 (session A7): R-CL990-1 is taken PROVISIONALLY as recommendation (a), on amos-assistant's word
under the kickoff's rule (a self-resolved provisional, addendum 718). It goes on Hussain's list, and (b) stays his option.*
- **What (a) is:** interim (ii). The four G-GROWN gates keep running, and keep failing, until their growth rows
  CL-1021..CL-1024 are fixed. No withhold mechanism is built.
- **Nothing is built for it.** It is the status quo under addendum 984.
- **The break-test:** section 5's replay. f12's 4 lane REDs (digest 1af15c2b, CL-1021) and f100's 22 GREENs
  are verdicts a carry or a withhold would have hidden.
- **What (a) costs:** about 13.3 gate-h a day (291.9 over 22 days), less what the growth fixes recover.
- **What would overturn it:**
  - Hussain ruling (b): withhold mc_hunt_by_shape alone, 32.7 gate-h saved and 2 GREENs hidden over 12 days.
  - A growth row that stays open long enough that the burn outweighs the lost checks.

## 6. G-ONCE re-measured (recommendation item 1, carried out 2026-12-02, session A7)

**How it was measured (derived from data):**
- Each gate was run ALONE and serially through `adaptive_apex/governance/gate_copy.run`: a fresh estate copy,
  history carried, and `run_gates`.
- Each cap was raised to 2x its budget, in the measuring process only.
- Round A ran at caebc587 from 10:21Z. It was cut at a session restart after two gates. Every gate slot was
  held by closes running these same gates.
- Round B ran at 065d11ec from 16:45Z to 18:25Z. It printed ZERO gate-slot waits.

| Gate | Budget (measured, recorded) | Round | Verdict | Seconds | ceil(3x) | Act |
|---|---|---|---|---|---|---|
| mc_f46_register_shape | 3,218 (1,072.5 s, 10-28) | A, contended | GREEN | 4,042.7 | 12,129 | **not applied**: a contended run |
| mc_f109_adopt_authority | 4,112 (1,370.5 s, 11-04) | A, contended | **RED** rc 1 | 2,747.8 | — | unreproduced (below) |
| mc_f109_adopt_authority | 4,112 | B, no waits | GREEN | 1,690.2 | 5,071 | **apply** (widens) |
| mc_f36_stage_report_notes | 4,725 (1,574.7 s, 11-04) | B, no waits | GREEN | 2,590.8 | 7,773 | **apply** (widens) |
| mc_f56_done_credit | 5,694 (1,898.0 s, 10-28) | B, no waits | GREEN | 496.9 | 1,491 | **not applied**: it narrows |

**The acts:**
- **f109 and f36:** 984 is applied as written to a fresh measurement. The two budget lines are sent to A6, who
  holds `release_gates.py` under F74 (2026-12-02). They land through that claim, or through mine once it is
  released.
- **f56:** the run narrows the budget below its recorded slowest finish, 2,658 s, so the new budget would breach
  at once. As section 3.3 said, it is reported and NOT applied without asking. Its old budget stands, and the
  entry's breach stays on CL-990.
- **f46:** a run under full slot contention measures the pool, not the gate. Nothing is applied, and f46's
  breach stays on CL-990.
  - Its contended 4,042.7 s is 3.8x its recorded measurement, which would put it in G-GROWN.
  - Whether that is growth is not settled by this run. An uncontended re-measure is owed.

**f109's round-A RED is held as unreproduced, NOT a defect claim.**
- R4's form requires a file and a quote, and there is none: the output was lost with the estate copy at the
  restart.
- Round B at 065d11ec ran GREEN.
- Three files in f109's import closure changed between the two heads: `adaptive_apex/alerts/rules.py`,
  `adaptive_apex/health/benchmark.py` and `adaptive_apex/series/provenance.py`. So a red fixed by a peer's
  commit and a red caused by contention cannot be told apart from one run.
- The verdict store holds no RED for f109 before this one (its digest is e625f960).
- If a lane RED of f109 appears on the store, it is routed then, with its output.

*Dated addition, 2026-12-02 20:05Z (session A7): f46 re-measured uncontended, as owed above (derived from data).*
- **The run:** `gate_copy.run` at b7a5bf7e, alone, with ZERO gate-slot waits (19:46Z to 20:02Z). GREEN in
  **835.9 s**.
- **984 would narrow it:** ceil(3x) = 2,508, against the 3,218 budget. That is below lane finishes on record,
  e.g. 2,825.4 s at base 865bfb67 on 12-01. So, by section 3.3's rule, it is reported and NOT applied. The
  budget stands.
- **f46 is NOT G-GROWN.** Solo, it now runs at 0.78x its recorded 1,072.5 s. Its contended 4,042.7 s in
  round A, and its 12-01 TIMEOUTs, are the pool's load (CL-946's lever), not the gate's growth.

## 7. CL-1024 (mc_f100_vault_readers) routed: where its time goes (2026-12-02, session A7; derived from data)

**R4 step 2, the gate's own docstring and `run()`.** In each state, f100 runs its 24 vault-reading test files
plus 2 probes:
- the states are S0, S1, S2, S3 and S9, each in two modes (live and gate);
- every raw flip is then CONFIRMED by two serial pytest subprocesses per flipped node;
- S9 deletes the register, so every register reader flips there.
So S9 costs about two pytest start-ups per flipped node, on top of the raw runs.

**The test count is not the growth.**
- The 8 register-reader files define 144 test functions on 11-16 (2e900207) and 144 at HEAD.
- All 24 files collect 580 nodes at HEAD and 544 on 11-16 (that export had 3 collection errors): about 7%.

**Where the time is, measured.** The 24 files were run serially at HEAD (c43f4339 to 95f2f123, wt-A7, against
the live vault):
- 641.5 s in total: 577 passed, 2 skipped;
- **298.2 s of that is ONE fixture's setup:** `tests/test_register_row_shape.py`'s module fixture
  `done_verdicts`, which calls `done_index.build_done_index()`;
- the next slowest node is 63.6 s.

**Inside `build_done_index` (cProfile, 313.7 s, 1,398 verdicts):**
- **234.4 s is `_blamed_commits`.** That is one `git blame -w -M --porcelain HEAD -- <file>` per (rev, file)
  the rows cite.
- 40.5 s is `_subject_ties`, and 19.1 s is `_addendum_files`.
- The blame cache `_BLAME_CACHE` lives in process memory, so every pytest process that builds the index pays
  the whole cost again.
- **Under f100 the cost multiplies:** the file runs in every state × mode, and again in each per-node serial
  confirmation in S9.

**What grows:**
- the rows graded, one per issuance with a cell (1,398 today);
- the history `git blame` walks, which grows with every commit.
Both grow daily, without any gate edit. That matches the record: f100's budget was set on 11-16, and it now
runs past twice that.

**Differential, stated, not yet closed:**
- **H-BLAME:** the index's blame cost grew.
- **H-FLIPS:** S9's confirmation count grew.
- **What separates them:** the S9 raw flip count at 11-16 against today. f100's own record would give it (the
  S9/live raw flips), but the 11-16 run's record is not in the store.
- **Next measure:** S9's raw flips today, and the confirmation's share of S9.

**Candidate cures (none built; the owner is to be named):**
- (a) Cache blame by the RESOLVED commit id, on disk, outside the tree. The same head in every state of one
  f100 run, and in every suite process, would pay once. That is `done_index`'s own module (F21 / F56 owners).
- (b) Have f100 confirm flips by FILE in one serial process, not one process per node. But that changes the
  gate's "alone" (note §9 of its research), which makes it a check change: §46.3's route, not this build's.
- (c) Make the done-index fixture lighter in `test_register_row_shape.py`. But that changes what the test
  reads (also a check change).
- **(a) is the only cure that leaves every check as it is.**

## 8. CL-1024 BUILT: done_index's blame cached on disk by commit and file (2026-12-02, session A7)

Taken under CL-1024 on amos-assistant's word: "take it ... key the on-disk blame cache by the resolved commit and
file, never by a clock".

**The change, in `adaptive_apex/governance/done_index.py`:**
- `_blamed_commits` reads, and writes, one JSON entry per (resolved commit, path, blame args, format).
- An unreadable or mismatched entry is a MISS.
- A failed blame (a non-zero exit or a timeout, read through the new `_git_rc`) is never stored.
- The revision is resolved ONCE per index, by `build_done_index` (`_pin_rev`), keyed by (repository,
  revision).
- A direct `verify_item` or `_survives` call blames as before: no extra git call, and no disk.

**PROVISIONAL, the store's location:**
- The assistant asked for the governance data dir. The suite's store guard (`suite_store_guard.py`) refuses
  every test write under `data/` and `artifacts/`, so a cache there could never be filled by the processes
  that pay the cost.
- So the default is `%LOCALAPPDATA%\amos\blame_cache`, outside the tree and every guarded root.
  `AMOS_BLAME_CACHE` names another location, and `off` disables the cache.
- The location is not part of correctness: a key is a commit id, and its content never changes.

**Plant, `tests/test_cl1024_blame_disk_cache.py`:**
- 7 ERRORS on HEAD f8731031, before the change;
- 9 passed after: a second process reads the disk; a changed blob gets a fresh blame; corrupt, other-commit
  and other-path entries are misses; cold equals warm; a failed blame is not stored; off writes nothing; an
  unpinned call runs no rev-parse; a pin is per repository.

**On the shipped path (derived from data):** `build_done_index` on the live register, 1,398 verdicts, every
verdict digest identical (57b1053ddf3c891c):

| Round | off | cold | warm |
|---|---|---|---|
| 1 (per-file rev-parse, since fixed) | 278.3 s | 434.3 s | 150.8 s |
| 2 (resolved once per index) | 376.6 s | 366.6 s | **92.6 s** |

**Suite-wide, measured:** the focused set of the 9 files through `pytest -n 4`:
- HEAD's code took 623 s and 863 s;
- this build took 312 s and 405 s, warm.

**The failure found on the way (logged CL-1040, F22, vault f0663ff3):**
- `test_done_index`'s misdated-claim test fails under load on HEAD's OWN code: through `suite_time focused`,
  1 failed and 171 passed.
- The cause: `done_index` reads a failed git call as an empty answer ("never held").
- Through the same runner, this build passed 181 of 181.

**Tests:**
- focused 181 collected, 181 passed (`tools/suite_time.py focused`, both paths);
- `test_cl698_done_index_cost` and the plant were rerun after the sync to c4c6143d.

**Not done:** CL-1024's f100 still re-runs `test_register_row_shape` per state and per node. The cache makes
each re-run cheap after the first. f100's own solo time is to be re-measured.

*Dated addition, 2026-12-03 00:00Z (session A7): f100 re-measured after CL-1024 (derived from data).*
- **The run:** `gate_copy.run` at 8753a30b, alone, with ZERO gate-slot waits (22:56Z to 23:59Z). GREEN in
  **3,587.3 s**: 7 of 7 invariants, 3 of 3 plants red as required.
- **Against the budget:** the budget is 7,230 s. Before CL-1024 the solo run went past 14,548 s (section
  3.1).
- **The build moved the verdict:** f100 fits its 984 budget again with no re-budget. Per R3, the re-score
  that gates the stage is done for this mechanism.
- **Limit:** the blame cache was warm (content-addressed, shared). A first run on a new commit pays the blame
  once.

## 9. CL-1021 (mc_f12_station) routed and its S1 RED built: the gate asserted an identity a ruling superseded (2026-12-03, session A7)

**Route (R4).** The claim: `scripts/mc_f12_station.py` reads RED on S1 when it finishes. Its own last words in the
solo run (section 3.1) were *"RED: S1"*. The gate's line, as it stood: *"if max(abs(x - y) for x, y in
zip(st.gross, g_avg)) > 1e-12: s1_bad += 1"*. Its pre-registration (`research/R-F12-station-build.md` 0.2):
*"S1 gross, the station equals `average_streams` of the members' gross streams exactly (the identity 803 relied
on)."*
- Step 5, the store that records what happened, answered: `data/governance/gate_verdicts.jsonl`, every finished f12
  verdict since 2026-11-06 (34 GREEN, 13 RED). For each commit with a finished verdict from 2026-11-17 on, I asked
  `git merge-base --is-ancestor 2a3f3a9c <commit>`. **All 7 RED commits contain 2a3f3a9c, and none of the 12
  GREEN commits do (19 of 19).** The 6 earlier REDs (11-06 to 11-10, 700 to 1,150 s each, on the gate's
  previous digest ec5a21c6) fit the `EnsembleMisuse` raise that F147 / CL-584 fixed on 2026-11-10.
- Step 6, the ledger: 2a3f3a9c is A8's F12 build (addendum 1291), CL-362 RATIFIED (ledger 8e7c4dc9). The station
  now earns the constant mix *"ln(1 + p̄ · (e^r − 1)) on the bar, not p̄ · r"* (`spec_ensemble.py`, the re-ruled
  section). That build restated S1 in `tests/test_f12_station.py` and struck the old assert: *"S1 becomes an
  inequality plus the form"*. It did not restate S1 in the gate.
- Clause (a): two owners contradict. The ruled code and its unit test say one thing, and the gate's S1 says
  another. That contradiction is the finding.

**Differential.**
- (G1) the gate asserts a superseded identity (a stale check).
- (G2) the station is wrong: the constant mix is mis-built.
- (G3) the data moved: a series change breaks the identity on some days.
- What separates them: G3 predicts REDs that do not follow 2a3f3a9c and do follow cache dates. The 19-of-19
  separation by ancestry refutes it. G2 predicts that the ruled form, checked directly, fails. On all 150 real
  cells it holds exactly (below). G1 predicts that the old identity fails on exactly the cells whose p̄ leaves
  {0, 1}, and never on one-member cells. Measured: **124 of the 145 multi-member cells, and 0 of the 5
  one-member cells.** G1 stands.

**Gap (R3).** No mechanism carried a ruled change of the station's return form into the gate that checks the
station. Without one, the gate kept the old identity. So every close, promotion and attribution that
selected it and let it finish read RED on S1, and a red caused by the check alone counted against code that was
right.

**What the build does that the check does not require.** S1 now reads the form from the gate's OWN formula
(`_mix_reference`), never through `spec_ensemble.constant_mix`. So a station that reverts to the old form is caught,
by a new plant, `--plant-linear-mix`. Before this build S1 had no plant, and the old S1 would have read that
reverted station GREEN.

**Classification.** A check repair under a ratified ruling. It moves no number in a decision path, no money, no
venue order, no universe and no compliance. The restatement is A8's from 2a3f3a9c, carried word for word in
meaning ("an inequality plus the form"). The 1e-12 tolerance is 0.2's own, carried; A8's toy test used 1e-15.
**PROVISIONAL R-CL1021-1** (self-resolved, routed to amos-assistant): R3 sends a wrong-looking check to its own
repair route. The ground is that the check was already repaired by the ruled build's own restatement, and this
carries that repair to the gate it missed.

**Pre-mortem.** This fix failed in a month because:
- (i) the next ruled change to the station's form misses the gate again. The plant is pinned to this form only,
  so a structural guard is a LEFTOVER;
- (ii) the 1e-12 form tolerance is too tight on some cell. Measured: 0 bad bars on 150 cells;
- (iii) f12 still times out under its budget (the other half of CL-1021, open below), so S1 is right but seldom
  read.

**Reconciliation.** Code: the constant mix runs (2a3f3a9c). Vault: CL-362 ratified the form. The gate's
pre-registration stated the old identity. The two disagree because a ruling overturned the assumption the
pre-registration was written on, and the gate was never re-read. That is the "overturned assumption" cause.
Research: Booth & Fama 1992 and Merton 1969 (cited by A8 at 2a3f3a9c) give the concavity bound S1 now checks.

**Measured on this tree (derived from data).** `research/measure_cl1021_f12_s1.py`: `real_cells` at run-on 2026-12-03,
on the live cache, 150 cells (110 on 2026-10-20). Per cell, the old identity and the new `s1_bad_bars` were each
scored:

| | cells | old identity broken | new S1 bad cells |
|---|---|---|---|
| multi-member | 145 | 124 | 0 |
| one-member | 5 | 0 | 0 |

The old break is about 1e-2 per bar at its largest (AMD ts_momentum 0.0282). That is the size of the form
difference, not rounding.

**Plant.** `tests/test_cl1021_f12_s1_constant_mix.py`:
- on HEAD 076131f6: 9 failed, 1 passed (the passing node is the fact that the old identity does not hold on the
  shipped station);
- after the change: 10 passed.

`tests/test_f12_station.py` stays green (33 passed with the plant). The gate-shape and census sets passed:
299 passed, and `test_artifact_records` + `test_cl255_census_reach` 63 passed.

**Agreement:** all three legs agree on G1: the store's ancestry split, the ruled code with its own test, and the
150-cell re-score. Where they disagree is on WHEN f12 last read S1 correctly. The gate never did after 11-17,
and the closes read its TIMEOUTs as ENV, so the stale S1 hid behind the timeouts for 16 days.

**Still open on CL-1021: the growth.** Per-cell cost of build plus S1 alone is 4,396 s on 150 cells. One family,
`bollinger_squeeze`, takes **2,432 s (55%)**: about 110 to 194 s to build each cell, and 335 to 604 s per cell.
Its rule (`run_specifications.r_bollinger_squeeze`) recomputes a 252-bar trailing percentile of N-bar sd on
every bar, so its cost scales with series length. The rule has not changed since b0bfc7fa (2026-08-27). The
cached series now run back to 1990 (AMD_US_ohlcv: 9,297 bars). Whether they were shorter on 2026-10-28 is not
yet established: the gate's first record kept no bar counts. That is the next leg, after the solo re-measure
(f12 and f102 at e4d853e8) reports.

## 10. CL-1021's growth: the code, or where the code now runs? (2026-12-03, session A7; derived from data)

The question left open by section 9 was why f12 went from 3,142.1 s (2026-10-28) to 12,166.6 s run alone
(section 3.1).

**Differential.**
- (D1) the gate's own code grew: more cells, or a slower shared path;
- (D2) the series grew longer;
- (D3) the conditions the gate runs under changed: machine load from concurrent sessions and gates.

**Measured, in order. Every run used `gate_copy.run`, alone, with the cap raised in the measuring process only.**

| Run | Code | When | Cells | Result |
|---|---|---|---|---|
| f12 solo | e4d853e8 (HEAD before 6fcc8534) | 12-03 00:40Z | 150 | RED (S1 124) in **12,717.9 s** |
| f102 solo | e4d853e8 | right after the f12 solo, same process | — | GREEN in **19,124.6 s** (budget 13,005; 4,334.8 s on 10-28) |
| f12 solo | **8a6c5729** (the 11-10 code, 4,408.9 s in the lane that day) | 12-03 11:37Z | 135 | GREEN in **10,752.2 s** |
| per-cell build, same 135 cells, same cache | 8a6c5729 vs HEAD | 12-03, idle from my side | 135 | build 1,207.4 s vs 1,582.3 s (**1.31x**) |

- The f12 solo's 124 S1 cells are exactly section 9's 124. Two independent measurements agree.
- The f102 and f12 solos at e4d853e8 ran serially, with nothing else of mine running.
- The old-commit solo waited 180 s for a gate slot. Its own log names a concurrent `mc_f12_station.py` held by
  another pid, and other gates in the remaining slots.

**Reading.**
- D2 is refuted: the 11-10 code reads the same series today at 9,045 bars for AMD, and AMD started in 1990 by
  2026-10-26 (`research/R-CL308-held-book-data-verdict.md`).
- **The code explains about 1.18x** (12,717.9 / 10,752.2: 15 more cells plus the CL-362 constant mix and charge,
  matching the build's 1.31x).
- **The same 11-10 code took 2.44x longer today than on 11-10** (10,752.2 / 4,408.9). Same gate file and same
  series length: that is D3, the machine the gate now shares.
- **Limit:** D3 is not measured directly. No per-run load record exists, and the 11-10 cache bytes are not kept,
  so a vendor restatement could only change values, never bar counts.

**What this means for the cure.**
- R-CL990-1 is ruled: interim (ii), *"no withhold mechanism; no re-budget"*, and the growth rows CL-1021..CL-1024
  are the cure (ledger, the R-CL990-1 ruling at line 117445). A budget raised to 3x a loaded-machine
  measurement would re-open that ruling. It is not proposed.
- So the cure must make the gate cheaper under today's load. To fit 9,427 s from 12,717.9 s it needs at least
  **1.35x**.
- The largest single cost is `bollinger_squeeze`: 55% of cell time (section 9). Its rule
  (`run_specifications.r_bollinger_squeeze`) recomputes `_sd` and the moving mean for each of the 252 trailing
  bars on every bar, so it repeats about 252x the same arithmetic.
- **Recommendation (for the next build, under CL-1021):** compute each bar's band width once per series and
  window, and read the trailing year from it. Use the IDENTICAL expression, so every value is bit-for-bit the
  value the rule computes today: no new rounding.
  - A plant: the memoized rule's positions equal today's rule on every real cell, bit for bit.
  - The re-score: f12 solo under its budget.
  - The same rule runs in the creation loop and in f102, so CL-1022 is re-measured after it before f102 is
    routed on its own.
- **f102 by inference only:** 4.41x since 10-28 is in line with f12's environment factor. It is NOT measured
  at an old commit, and it is not claimed as measured.

## 11. CL-1021's growth BUILT: bollinger_squeeze reads its year once (2026-12-03, session A7; derived from data)

**Built.** 67bacae0, as section 10 recommended and amos-assistant cleared ("go ahead with the bollinger_squeeze
speed-up").
- `run_specifications.r_bollinger_squeeze` takes ONE slice of the stepping view per decision.
- `_bollinger_window_stats` computes each window's (sample sd, sum) once per distinct window, with the identical
  expressions, memoised by the window's own values (`_BOLLINGER_WINDOW_STATS`, cleared whole at 65,536).
- `base_of` is not used: the stepping view's two declared caches stay two. The old loop is kept struck.

**Equal, on the shipped path.** `research/measure_cl1021_bollinger_memo.py`, CL-18's five cached series, every
grid member, against a frozen copy of the rule at 355be14d:
- **40 of 40 position paths are bit-for-bit equal.**
- **744.3 s became 84.8 s (8.78x)** for the family.

**Plant.** `tests/test_cl1021_bollinger_window_memo.py`:
- 2 failed and 4 passed on HEAD a7890c50: the reads-per-decision plant and the bounded memo;
- 6 passed after.
- Focused: 876 collected, 876 passed. Live lane: 2 collected, 2 passed.

**The re-score (R3; this gates the stage, not the build).** f12 run alone through `gate_copy.run` at
67bacae0, cap raised in the measuring process only:

| Run | Code | Result | Budget |
|---|---|---|---|
| f12 solo | e4d853e8 (before) | RED (S1 124) in 12,717.9 s | 9,427 |
| f12 solo | **67bacae0** (S1 restated + bollinger memo) | **GREEN in 9,388.2 s** (S0-S5, D0, G1 OK; 150 cells) | 9,427 |

- **The build moved the verdict.** f12 finishes GREEN inside its 984 budget with no re-budget, as R-CL990-1's
  ruling requires.
- **The margin is thin: 38.8 s (0.4%).** The run waited 1,864 s for a gate slot. It overlapped about 3.3 hours of
  my own R-CL1021-1 break-test runs (up to six concurrent `mc_f12_station` processes) and other sessions' gates.
- So 9,388 s is a LOADED measurement, and the next lane run may read either side of the budget. Stated, not
  claimed as settled.
- If lane runs keep timing out, the next costs by size are `aux_extreme`, `lead_lag` and `volume_spike`
  (about 300 to 530 s each per 5 cells, section 10's table). Their rules are not read yet.

**CL-1022 (f102)** uses the same rule. It is re-measured next, before it is routed on its own.

## 12. CL-1021's growth re-scored with nothing else of mine running: CURED (2026-12-03, session A7; derived from data)

amos-assistant held section 11's 9,388.2 s as too thin to call while it overlapped my own runs, and asked for a
solo re-score with nothing else of mine running. Done:

| Run | Code | When | Result | Budget |
|---|---|---|---|---|
| f12 solo, `gate_copy.run`, cap raised in the measuring process only | 0c7b0981 (S1 restated + bollinger memo) | 19:47Z to 22:06Z | **GREEN in 7,822.8 s** (S0-S5, D0, G1 OK; 150 cells) | 9,427 |

- No other process of mine ran during it.
- It waited 240 s for a gate slot, which other sessions held. Their load is the environment f12 shares in
  every lane (section 10), and it is not removed.
- **Margin: 1,604 s (17%).**
- From 12,717.9 s RED to 7,822.8 s GREEN: **1.63x**, against the 1.35x section 10 said was needed. CL-1021's
  growth is cured by the build, with no re-budget.

**CL-1059 found on the way and FIXED (65678327).**
- `--plant-overcharged` had crashed since 2a3f3a9c, and `--all-plants` counted the crash as caught.
- It now takes CL-361's `charge`, and on the real cells it reads **RED on S2b** (0 of 150 cells strictly
  cheaper).
- `--all-plants` now counts a plant as caught only on its RED verdict.

## 13. CL-1022 (mc_f102_averaged_trading) re-measured after the bollinger memo: CURED by it (2026-12-04, session A7; derived from data)

Section 11 said f102 uses the same rule, so it is re-measured after the memo before it is routed on its own:

| Run | Code | Result | Budget |
|---|---|---|---|
| f102 solo | e4d853e8 (before) | GREEN in 19,124.6 s | 13,005 |
| f102 solo, `gate_copy.run`, nothing else of mine running | **f8c6f5ea** (with 67bacae0) | **GREEN in 10,733.2 s** (I1-I7 OK) | 13,005 |

- f102 is within its 984 budget again: **margin 2,272 s (17%)**, **1.78x**. No re-budget, and no build of its own.
- **Limit:** the e4d853e8 run partly overlapped my own S1 diagnostic (section 9), so the 1.78x overstates the
  memo's share by an unmeasured amount. The verdict that matters, under budget alone, does not depend on it.
- R-CL990-1's interim (ii) named four G-GROWN rows. With CL-1021 (section 12), CL-1022 (here) and CL-1024
  (section 8) each back under budget alone, **CL-1023 (mc_hunt_by_shape)** is the one left.

## 14. CL-1023 (mc_hunt_by_shape) re-scored after its own build: CURED; all four G-GROWN rows back under budget (2026-12-04, session A7; derived from data)

CL-1023's build (29eb0f39, addendum 1532) computes I1 once and derives both readings. It was measured at
0.53x on 12 series, and never re-scored on the whole gate alone. Done now:

| Run | Code | Result | Budget |
|---|---|---|---|
| hunt_by_shape solo, `gate_copy.run`, nothing else of mine running | c5526f95 | **GREEN in 3,176.3 s** | 5,170 |

**Margin: 1,994 s (39%).**

**R-CL990-1's interim (ii), as ruled: "they run, and fail, until their growth rows are fixed".** Each of the four
growth rows now runs alone inside its addendum-984 budget, with no re-budget and no withhold:

| Row | Gate | Solo, after its cure | Budget | Cured by |
|---|---|---|---|---|
| CL-1021 | mc_f12_station | 7,822.8 s GREEN | 9,427 | S1 restated (6fcc8534) + bollinger memo (67bacae0) |
| CL-1022 | mc_f102_averaged_trading | 10,733.2 s GREEN | 13,005 | the bollinger memo (67bacae0) |
| CL-1023 | mc_hunt_by_shape | 3,176.3 s GREEN | 5,170 | I1 once (29eb0f39) |
| CL-1024 | mc_f100_vault_readers | 3,587.3 s GREEN | 7,230 | done_index blame cache (37c87ca4) |

**Limits, stated:**
- Every figure is a solo run on a shared machine. A lane run under heavier load may still time out, and the
  nightly record is where that shows.
- CL-1023's sample still grows with the cache (section 2 of R-CL1023). A bound would change what the check
  measures, which is §46.3's route, not taken.

## 15. CL-990 residue: mc_cl404_receipt_chain_anchor re-measured alone: GREEN under budget, no cure owed; and mc_cl242's MemoryError (CL-1084) (2026-12-04, session A7; derived from data)

A9 (F257) measured cl404 through `gate_copy.run` at 46d3b25 with its budget doubled: TIMEOUT after
6,067.9 s, slot 2. Three other gates held slots during the run. Its budget is 3,032 s (three times
1,010.5 s, recorded 2026-10-29).

**Code against environment.** The same few worlds, timed in one process per arm on this machine today,
at four code points (`research/measure_cl404_world_profile.py`):

| Code | T s/world | U | R | H |
|---|---|---|---|---|
| 7615048e (the budget's day, 2026-10-29) | 10.3 | 13.8 | 1.5 | 12.1 |
| afb6ac14~1 (before every append went through the estate lock) | 12.5 | 14.7 | 1.2 | 11.6 |
| afb6ac14 | 10.2 | 11.4 | 1.2 | 12.4 |
| HEAD ad2a5ab2 | 11.1 | 9.8 | 1.0 | 11.2 |

They are equal within noise, so **the code has not grown**. The profile (HEAD, 16 worlds) is file I/O:
`receipts.append_once` takes 158 of 181 s, called about 2,900 times per world by the per-step backfill.
Inside that, `pair_lock`'s opens take 57 s, `makedirs` 30 s, the chain re-read and verify about 90 s, and
fsync 12 s.

**Pool scaling** (`research/measure_cl404_pool_scaling.py`, 28 H worlds):

| Pool | Wall | Mean world | Throughput |
|---|---|---|---|
| 1 | 319.9 s | 11.42 s | 0.088 /s |
| 4 | 89.0 s | 11.9 s | 0.314 /s |
| 14 | 37.6 s | 16.43 s | 0.744 /s |

At the gate's 14 workers, a world costs 1.4x what it costs alone (I/O contention).

**The whole gate, alone, at ad2a5ab2:** run directly, 23:00:42-23:35:38Z, with two of the four gate slots
held by other gates (mc_f56_done_credit, mc_f21_commit_route). **GREEN in 2,095.4 s** against 3,032 (69%):
H1-H5 ok, D1 adopt H.

**Reading.** 2,095 s against 1,010.5 s on 2026-10-29 is 2.07x on unchanged code. That is the same
environment factor section 10 found for f12 (2.44x on unchanged code). A9's 6,068 s TIMEOUT was the run
under load: three other budgeted gates held slots. The gate fits its budget alone. **No cure is owed, and
no re-budget** (R-CL990-1 ruled). Its exposure is the lane's load, which is CL-946's question.

**Limits, stated:**
- One solo run, directly in the worktree, not through `gate_copy` (whose estate copy adds about
  200 s): about 2,300 s, still inside 3,032.
- The machine's per-world cost today is about 2x what the 10-29 record implies. That is the machine, not
  this gate, and it is not explained here.

**mc_cl242 (CL-1084, CLOSED as measured; `research/R-CL1084-cl242-memory.md`):**
- Alone, the gate peaks at 233 MB and runs 2,433.1 s against its 3,065 s budget (79%).
- Its MemoryError was a machine-wide commit exhaustion, cause unread.
- It stays RED on its own check, which is CL-1007's (F35).

## 16. CL-990's remainder read: mc_cl460_label_drift and mc_executor are load, not growth; all four breaching gates read (2026-12-07, A9's runs, recorded by session A7; derived from data)

A9 (F257) ran both gates through `gate_copy.run` at twice their budget, one after the other, starting only once
`promotion.running_attempt` read None on the live tree (after the 12-07 attempt ended at 17:29Z). Run commit:
wt-A9 HEAD 38691254. Record: `C:/Users/info/a9_f257_handover/solo_990_b.out`. An earlier run that started
inside the 12-07 attempt was stopped and discarded.

| Gate | Verdict | Seconds | Budget (x1) | Ratio | Slot wait |
|---|---|---|---|---|---|
| mc_cl460_label_drift | GREEN | 3,388.2 | 5,676 | 0.60x | 232 s |
| mc_executor | GREEN | 1,213.0 | 3,349 | 0.36x | 3,224 s |

Both are well inside their budgets alone, so their breaches are pool load. Under R-CL990-1 (section 6 of
its four steps) there is no re-budget and no cure. mc_executor's 3,224 s slot wait is itself load: closes
held the other slots outside any attempt.

**All four of CL-990's breaching gates are now read, and none is growth:**

| Gate | Reading | Where |
|---|---|---|
| mc_cl242_sitting_reach | machine (MemoryError; CL-1084 closed as measured); stands RED on CL-1007's L3 check | `research/R-CL1084-cl242-memory.md` |
| mc_cl404_receipt_chain_anchor | GREEN alone in 2,095.4 s against 3,032; code unchanged since 2026-10-29 | section 15 |
| mc_cl460_label_drift | GREEN alone, 0.60x budget | this section |
| mc_executor | GREEN alone, 0.36x budget | this section |

The machine slowdown under them is CL-1087, and the memory deaths are CL-1099 (built PROVISIONAL at
f4a72d63).
