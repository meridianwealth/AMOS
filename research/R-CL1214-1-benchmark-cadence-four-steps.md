# R-CL1214-1: how often is the fault-class benchmark run, and how old may a planted proof be? The four steps

Cluster F20-HEALTH-ESTATE, rows CL-1214 (the benchmark is run by no schedule and nothing reads its age) and
CL-1273 (the discrimination question counts a planted flip of ANY age as standing proof). Session A12,
worktree wt-A12, 2026-12-21. The previous hand (A10, addendum 1725) left both open as "a number each, his":
its LEFTOVERS read *"the fault-class benchmark's cadence, a number not yet chosen (one class took 8,231 s)"*
and *"how old a planted proof may be before a question reads UNPROVEN again, a number not yet chosen"*.
CL-1273's own ruling cell ties the two: *"the bound's length could be taken from CL-1214's cadence ruling"*.
So this is ONE ask with two linked numbers. Under Hussain's 2026-12-18 word ("it shouldnt be idle waiting for
me") it is taken to READY and built PROVISIONAL.

**Four-step: step 1 of 4**

## Route (R4, with file and quote)

The defect claims, each with its file and quote.

CL-1214, vault `05-build/open-items.md`: *"The fault-class benchmark ... is run by no loop or schedule and
nothing asks how old it is: its last run over every class was 2026-10-03"*. Step 2 of the routing, the
failing thing's own docstring, `scripts/run_health_benchmark.py`, its first usage line:
*"py -3.14 scripts/run_health_benchmark.py (hash) seed 1 + a fresh seed"* - a command run by hand; the docstring names no schedule and claims none. Step 3,
provenance and scope: `adaptive_apex/health/benchmark.py` is register `I31 HC-BENCHMARK`, *"does the checker
catch the NEXT fault of each kind?"*, the ratified substitute for an independent reader (R-F21-1, addendum
775). A substitute for review that is never re-run answers the question as of its last run only; clause (b),
silence is not an explanation, so the claim survives. Step 4, consumers: `question_proof.py`,
`aimed_plants.hunt_list` and `detector_changes.py` read `artifacts/health_benchmark/history.jsonl`; none reads
its age (grep of `adaptive_apex/health` for `run_on` comparisons against tonight: none in those three).

CL-1273, `adaptive_apex/health/question_proof.py`, `read_questions`: *"if planted.get(q): state = PLANTED"*,
where `planted_flips` counts *"for h in history_rows"* with no date test. Its own docstring: *"PLANTED flipped
to RED or AMBER ... under a benchmark plant the benchmark graded CAUGHT, NOTICED or SHADOW. That is a fault
planted and a verdict changed, which is discrimination evidence"*. The docstring says what a flip proves and
says nothing about WHEN it proves it of; the code reads "ever". Clause (c): no declared gap bounds the value.

## Differential

- **G1, no producer:** nothing runs the benchmark, so the record ages. Predicts: no scheduled task, loop or
  nightly step names `run_health_benchmark.py`; history rows only on days a session ran it.
- **G2, no reader of age:** the record may age without anyone being told. Predicts: no receipt in the harness
  ledger names the benchmark's age.
- **G3, the reader treats old evidence as current (CL-1273):** predicts PLANTED questions whose only plants
  are months old, and a question whose class was later MISSED still reading PLANTED from an earlier CAUGHT.
- **G4, the benchmark cannot run unattended at all** (too slow, or fails without a person): predicts long or
  failed live-store runs. If G4 held, a schedule alone would produce only failures.

The measurements (1.1) find G1, G2 and G3, and bound G4 (a live-store run is slow, about two hours a copy, and
has completed every time it was started on the live stores). G1 and G2 are CL-1214; G3 is CL-1273; G4 decides
what a schedule can afford.

## Gap

What is missing: (i) a producer that re-runs the benchmark on a cadence, with its own log; (ii) a nightly
reading of each class's age that says so when it lapses; (iii) a bound on how old a planted flip may be, and
supersession by a later run of the same class, in the question that grades PLANTED. What the system does
today in their absence: the benchmark runs when a session types it (the last run over every class
2026-10-03); its age is printed nowhere; and `HC.discrimination.questions` (SHADOW) grades 19 questions
PLANTED, 17 of them on plants 78-80 days old, which also keeps those 19 out of the UNPROVEN list the aimed-plant
hunt (CL-812) works from.

## Classification

Two NEW NUMBERS in a health decision path (the cadence; the plant-age bound), which the drill's step 6 parks
for the sitting; Hussain's 2026-12-18 word and the standing rule (a ruling never parks a build) take it to
READY and build it PROVISIONAL, the numbers marked provisional. No money, venue order, universe or compliance;
no s51 or s46.3 amendment; no append-only rewrite; no external send. The producer writes only a temporary
directory and one appended row in `artifacts/health_benchmark/history.jsonl` (its existing behaviour), so
launching it from the nightly is not a new store write; the machine load it adds is named in 1.1 and is part
of the ruling.

## Pre-mortem

Assume in a month this failed. Likeliest reasons: (1) the launch was wired but every run died at import or on
the copy, and nothing read the log, so the age question went AMBER and stayed AMBER, read as noise (CL-1175's
exact history: three weeks of 0-byte logs); (2) the cadence was too slow, so a broken detector was graded
PLANTED for weeks (the measured K03 case, 1.1); (3) the age bound was shorter than the cadence plus one failed
run, so every question flickered UNPROVEN on every missed run and the aimed-plant hunt chased its own noise;
(4) the runs overlapped (a weekly run taking longer than its period), stacking copies until the disk filled.

## 1. Step 1: break each option alone, on our stores

### 1.1 What the stores show

All measured 2026-12-21 on the live tree's stores (`C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod`), code
at 26d5ab34, script `research`-only, read-only.

- **The record.** `artifacts/health_benchmark/history.jsonl`: 28 rows. 19 on 2026-10-02, 3 on 2026-10-03, 2
  on 2026-10-04, then one each on 2026-11-29 (a worktree run with no live stores, struck by CL-993), 2026-11-30
  and 2026-12-01 (both K03 only, on the live stores). The newest run over every class taken on the stores:
  2026-10-03 (16 classes; K17 and K18 were added 2026-10-04).
- **Per class, newest planted run (any stores), age at 2026-12-21:** K03 20 d; K09 and K18 22 d (the struck
  worktree run); K17 78 d; the other 14 classes 79 d.
- **Cost of a run on the live stores (G4).** `control_seconds` of the two live-store rows: 6,590.9 s and
  8,231.1 s; worktree and pre-split rows read 56-481 s. One nightly copy on the live stores is therefore about
  1.8-2.3 hours. A full run is `2 + classes x seeds x 2` copies (every class is twinned, `bm.TWINNED` = all 18):
  18 classes, the fixed seed and the fresh seed, is 74 copies; at the script's default `--jobs 3` that is about
  25 waves, roughly 45-57 hours of wall time; at 8 jobs about 10 waves plus the two controls, roughly 23-29
  hours. The machine has 64 logical processors; the live stores are 9.7 GB (`data`) + 4.6 GB (`artifacts`) and
  the disk has 1.3 TB free.
- **The nightly itself.** `data/health/nightly_task/task_results.jsonl`: the nightly starts 02:30 and is seen
  complete 03:46-04:26 local (limit PT3H); one non-zero exit in the last eight nights (2026-12-17).
- **The other planted-truth producer's record of failure.** `data/plants/`: the weekly sealed-plant harness
  (launched by the nightly, I23) wrote no verdicts for 2026-11-15, 11-22, 11-29 and 12-06 (CL-1175: an import
  error and lost output), then verdicts 2026-12-13 and 12-20. Four dark weeks in the last ten: a scheduled
  producer of this kind on this machine has failed for weeks at a time.
- **How fast the detectors change.** `git log --since=2026-10-04` over `adaptive_apex/health`,
  `scripts/run_health_checker.py` and `amos_health_checker_v10.yaml`: 874 commits in 78 days, on 50 of the 78
  days; weekly counts 7 to 215 (median 68).
- **What a detector regression looks like.** K03 (BUILT-NOT-CALLED) was CAUGHT on 2026-10-03 and MISSED on
  the live stores 2026-11-30 ("K03 seed 1: was CAUGHT, now MISSED"), CAUGHT again 2026-12-01 after its fix
  (CL-993). One class regression found in 78 days, found only because someone ran it.
- **CL-1273's census today.** The module's own `planted_flips`, per history row, newest `run_on` per question:
  19 questions PLANTED, ages [20, 22, 78, 78, 78, 78, 79 x 12, 80] days. Still PLANTED under an age bound of 7
  or 14 days: 0; 21 days: 1; 28 or 56 days: 2; 90 days: 19.
- **The aimed record** (`artifacts/aimed_plants/history.jsonl`, CL-812): 10 rows, all 2026-11-19..20, two
  families; ARCH.append_only newest PROVEN 2026-11-20 (31 d). `question_proof.receipt_from` treats a family
  whose newest aimed run is PROVEN as covering its UNPROVEN ids with no age bound: the same defect as CL-1273,
  on the second record (CL-1214's dated note of 2026-12-09).

### 1.2 The options, each broken alone

Cadence of the producer (CL-1214):

- **C-0, no schedule; an age reading only.** Breaks on the record: 78 days unrun with a session per day in the
  estate; an age alarm with no producer is AMBER forever after the first lapse (pre-mortem 1). Detects, never
  cures.
- **C-1, a full run nightly.** 74 copies a night at about 2 hours each cannot finish in 24 hours below about 7
  jobs, and runs would stack. Breaks on G4.
- **C-7, a full run weekly**, launched by the nightly on one weekday, detached, at 8 jobs: about a day of wall
  time in each seven; one copy set of 8 x ~14 GB at a time. Fits. Its break: a broken detector waits up to 7
  days (mean about 3.5) plus the run's own day to be seen, and a failed week (the plant harness's measured
  4-in-10) doubles it.
- **C-7R, a rotation**: a third of the classes each night over three nights a week, or one class a night over
  18 nights. Costs 2 controls per launch (the controls are the noise baseline, `bm.noise_keys`), so a
  per-night slice of k classes costs `2 + 4k` copies against a weekly full run's `2 + 72` for all 18: at k = 1,
  18 launches cost 108 copies against 74, and each class is seen every 18 days, not 7. Breaks on cost per
  class-visit.
- **C-28, monthly full.** Cheap; a broken detector waits up to 28 days. On the record the one regression (K03)
  sat unseen for most of 58 days; monthly would have caught it in at most 28. Breaks against the estate's other
  planted-truth measure, which is weekly (I23 HC-PLANT-WEEKLY).
- **C-chg, on change**: run a class when its detector's code changes. Breaks: the benchmark plants by CLASS,
  not by question (question_proof's docstring: *"the benchmark plants by class, not by question"*), so no
  class-to-file map exists; the coarse proxy (any change under `adaptive_apex/health`) fires on 50 of 78 days,
  i.e. nearly nightly, which is C-1's cost.

Age bound on a planted flip (CL-1273):

- **B-inf, today's rule (any age).** Broken on the census: 17 of 19 PLANTED on plants 78-80 days old, and the
  K03 detector was MISSED on 2026-11-30 while every K03 flip of 2026-10-02..03 kept its questions PLANTED.
- **B-head, same code head only.** 874 health commits in 78 days: every plant would lapse within a day or two;
  the question would read UNPROVEN almost always, and the aimed-plant hunt would aim at everything. Breaks.
- **B = cadence (7 d).** No tolerance for one failed or late run: with a producer that has failed four weeks in
  ten, questions would flicker UNPROVEN about four weeks in ten (pre-mortem 3).
- **B = 2 x cadence (14 d).** Tolerates one failed run; two in a row (the plant harness's measured spell of
  four) still lapses, which is then a true statement: nothing has re-proved the detector in two weeks.
- **B = 4 x cadence (28 d).** Rarely flickers; a broken detector reads PLANTED for up to four weeks after a
  rerun would have shown it MISSED, UNLESS a later run of the same class supersedes the earlier flip (below).
- **Supersession, independent of the bound.** A question flipped by class K's plant on day d and NOT flipped
  by class K's planted run on a later day d' (the class was planted again and the question stayed GREEN, or the
  class was MISSED) has newer evidence against it. Today `planted_flips` counts the older flip regardless. This
  is not a number; it is the reading of "newest evidence first", and the census shows it bites (K03).

### 1.3 Found while measuring, not the ruling's question

- `question_proof.receipt_from`'s aimed-family cover has the same unbounded age (1.1, last item). It belongs
  to the same reading and takes the same bound in the build; it is not a separate number.
- The struck 2026-11-29 worktree row (30 NOT PLANTED, no stores) is still read by `planted_flips` and by
  `hunt_list`. ~~Its stores block says `live: None` like the 2026-10 rows (the field post-dates them), so it
  cannot be dropped by that field alone; `head` d2eb8a15/9343e67e is named in CL-993. Not built here: a reader
  that drops rows by `stores.live is False` is the honest rule and drops nothing today, since the field was not
  written as False on that row. Recorded, not acted on.~~ *(Dated correction, 2026-12-21, same session, checked
  by reading `adaptive_apex/health/benchmark.py`: the rule already exists. `on_live_stores` admits a row with
  no `stores` block only if dated before `LIVE_STORES_UNPROVEN_FROM = "2026-10-28"`, so the 2026-11-29 row is
  OUT and the 2026-10 rows are IN; "live None" above was my script printing a missing block. The build reads
  the history through `on_live_stores`, so the K09 and K18 flips of that row stop counting.)*

## 2. Step 2: sources at the breaks, fetched and quoted

Fetched 2026-12-21 by a research leg of this session (full text unless marked), graded on addendum 411's
scale. The question at the breaks: (a) periodic, on-change or by-hand re-running of a fault-plant check; (b) how
long a past pass may be trusted.

| # | Source | Read | Grade | Bears on |
|---|---|---|---|---|
| S1 | Petrovic, Ivankovic, Fraser, Just, "Practical Mutation Testing at Scale: A view from Google", IEEE TSE 2021, arXiv:2102.11378 (https://arxiv.org/html/2102.11378v2) | full text | B: peer-reviewed but one company, not replicated; Google sells no mutation tool | (a), ARGUES THE OTHER WAY: against fixed-period recomputation |
| S2 | Google SRE Book, ch. 17 "Testing for Reliability", O'Reilly 2016 (https://sre.google/sre-book/testing-reliability/) | full text | B: practitioner text; Google sells cloud services; no measured figure | (a) on-change; (b) a pass is tied to a change |
| S3 | Principles of Chaos Engineering, last update 2019-03 (https://principlesofchaos.org/) | full text | C: a manifesto, no measurement | (a) automated over by hand |
| S4 | NIST, "Recommended Calibration Interval" (https://www.nist.gov/node/433671) | full text | B: NIST sells calibration services; guidance, not measurement | (b) interval set locally, refined from observed results |
| - | OIML D 10 / ILAC-G24 (2007; 2022 copies); Basiri et al. 2016, IEEE Software (arXiv:1702.05843) | fetched, text unreadable (compressed binary) | NOT USED | - |

Quotes, verbatim:

- S1, against a fixed period (the source that argues the other way): *"It would be even more expensive to keep
  re-computing the mutation score in any fixed time period"*; and its answer: *"we implemented diff-based
  mutation testing: Mutants are only generated for lines that are changed."* Scope: mutants judge whether
  TESTS are adequate for code under review; S1 states no rule for re-checking unchanged code, and names its own
  limit: *"only a fraction of all possible mutants are generated and evaluated"*.
- S2, on-change: *"This monitoring doesn't have to happen continuously—you only need to run new combinations
  that are the result of either team cutting a new release."* And on what a pass is worth: *"Each test that
  passes both before and after a change reduces the uncertainty for which the analysis needs to allow."*
- S3, by hand: *"Running experiments manually is labor-intensive and ultimately unsustainable."* followed by
  *"Automate experiments and run them continuously."* No frequency, no cost model.
- S4, expiry: *"NIST does not require or recommend any set recalibration interval for measuring instruments,
  devices"*; and how one is set: *"Recording and analyzing the resulting data in control charts can be used to
  characterize the short and long-term behavior"*.

### 2.1 What the sources do to the step-1 options

- **C-0 (by hand) is refuted by S3 and by our record** (78 days unrun): no source defends a manual cadence.
- **C-chg is what S1 and S2 recommend, and it is broken here on two grounds S1 itself names.** S1's unit is a
  changed LINE with a known test; our benchmark plants by CLASS with no class-to-file map (1.2), and our
  detectors fail on moved DATA as well as moved code (a store-reading class is a function of the live stores,
  which change every night). S1 gives no rule for re-checking what did not change, which is exactly the K03
  case: its regression is not attributed to one commit. So on-change cannot be the backstop; a periodic run can.
  S1's cost argument stands, and it is why the cadence is the weekly tier and not nightly (C-1 breaks on cost
  in 1.2 already).
- **Expiry (b): no source gives a multiple of the cadence.** S4 says the interval is set locally and refined
  from observed results; S2 ties a pass to a change. With health code changing on 50 of 78 days (1.1), S2's
  rule ("a pass is good until the code changes") is the head bound B-head, which 1.2 breaks. The bound is
  therefore grade E: chosen by our own simulation (step 4), and refined from the record as S4 directs (the build
  names each class's age nightly, which is S4's control-chart data for the next revision).
- **Supersession** is S2's rule applied per class: the newer run is the evidence; the older pass "reduces
  uncertainty" only until the newer one replaces it. No source argues against reading the newest evidence.

## 3. Step 3: refined options and the recommendation

### 3.1 What steps 1 and 2 leave standing

Cadence: C-7 alone survives both steps (C-0 by the record and S3, C-1 and C-chg by cost and by S1's own unit,
C-28 against the estate's weekly planted-truth tier, C-7R by cost per class-visit). The weekly-heavy tier
already exists (`adaptive_apex/health/scheduler.py`, `is_weekly_boundary`: Sundays, ruled 2026-09-07), so
"weekly" is that tier's period, not a new number; the new numbers are the parallelism and the bound.

Bound: no source gives one (2.1); B-inf and B-head are broken (1.2). What is left is a choice among 1x, 2x and
4x the cadence, with supersession on or off, for step 4 to measure.

### 3.2 The refined options

- **R-a (RECOMMENDED).** The nightly launches the full benchmark (`scripts/run_health_benchmark.py`, every
  class, seed 1 + the fresh seed, `--jobs 8`) DETACHED on the weekly-heavy boundary, through a stdlib runner
  that opens its own log (`data/health/benchmark_runs/run_<day>.log`, CL-1175's lesson), never twice for one
  day. A new SHADOW question `HC.benchmark.age` names each class's newest planted run on the live stores and the
  launch log's last line, AMBER while any class is older than the bound. `question_proof` counts a flip only
  from each class's NEWEST judged run on the live stores (supersession), and only while that run is within
  ~~**2 x the cadence = 14 days** of tonight~~ *(struck 2026-12-21, session A12: the step-4 gate's D2 did not
  adopt 2x; the bound is 1x the cadence from `run_on`, CADENCE_DAYS + RUN_LANDING_DAYS = 8 days, section 5.1,
  as built in section 6)*; the aimed-family cover takes the same bound.
- **R-b.** As R-a with the bound at 4 x the cadence (28 days): fewer UNPROVEN flickers on a failed week, a
  broken detector hidden up to four weeks if no run lands.
- **R-c.** As R-a with no supersession (any flip within the bound counts): a class MISSED last week keeps its
  questions PLANTED on the week before.
- **R-d.** As R-a with the bound at 1 x the cadence (7 days): no tolerance for a failed or late run.

### 3.3 Break-test before adopting (addendum 411's seven items)

- **Reused holdout.** The gate's catch rates and break hazard come from the same history that motivated the
  row. Stated, not cured: there is no other record. The gate's sensitivity arms (hazard x0.5 and x5.6, the
  Poisson 95% upper factor for one event; producer failure 0 and 0.4) are there so the choice does not rest on
  the one point estimate.
- **Hindsight labels.** The one regression (K03) is known because it was found; the hazard 1/(18 x 78) per
  class-day may understate (regressions never looked for). Covered by the x5.6 arm.
- **Small N per cell.** Two plants per class per run cannot estimate a class's catch rate (the row says so).
  The build does not estimate one: it reads the newest run per class, and the gate models catch rates as given.
  The FP/FU measures are per class-day over 365 days x 200 seeds, not per class.
- **Uncounted trials.** Counted: 3 hazards x 2 failure rates x 4 cadences x 4 bounds x 2 supersession = 192
  arms, every one printed; the decision reads two named arms per sensitivity cell, fixed in 4.5.
- **Cost differences.** R-a adds about 74 nightly copies a week, each 1.8-2.3 h on the live stores (1.1): at 8
  jobs about a day of wall time from Sunday 02:30-ish, overlapping the Sunday plant run (about 03:40-06:15) and
  the Sunday nightly. 8 of 64 logical processors; 8 copies of the stores at a time on a disk with 1.3 TB free.
  The run writes only temporary copies and one appended row in `artifacts/health_benchmark/history.jsonl`, a
  tracked file in the live tree (as every hand run did: the 2026-12-01 row is committed at 12c5d7e4).
- **A settled ruling it re-opens.** None ruled. It touches PROVISIONAL R-CL812-1 (an UNPROVEN id whose family's
  newest aimed run is PROVEN is covered "on arrival"): R-a keeps that rule and bounds its age, which CL-1214's
  dated note of 2026-12-09 asked for. The weekly-heavy tier and CL-993's live-store rule are reused unchanged.
  The new question is born SHADOW under the detector gate (H68), as every new question is.
- **An existing module it duplicates.** `plant_launch.py` is the same runner shape for a different command; it
  is not generalised because it is run BY PATH, stdlib-only, with the plant's three phases hard-wired, and a
  shared runner would put the plant harness's report on the benchmark's code path. The new runner is about 40
  lines and says so. `scheduler.is_weekly_boundary`, `benchmark.on_live_stores` and `question_proof.planted_flips`
  are reused, not copied.

### 3.4 The recommendation

**R-a**, PROVISIONAL R-CL1214-1: launch the full benchmark weekly on the weekly-heavy boundary at 8 jobs, read
its age nightly (SHADOW), and count a planted flip as proof only from each class's newest live-store run and
only within ~~14 days (2 x the cadence)~~ *(struck 2026-12-21, session A12: 8 days from `run_on`, 1x the
cadence plus the landing day, the step-4 gate's winner, section 5.1)*. Reason: it is the only cadence that
survives steps 1 and 2; ~~the bound tolerates one failed or late run, which the estate's other weekly producer
needs about four weeks in ten (1.1);~~ *(struck 2026-12-21, session A12: the built 8-day bound does NOT
tolerate a failed week; section 5.1 states the price, a healthy class reading UNPROVEN on a failed week)*
supersession withdraws a flip the next run did not repeat, the K03 case. Step 4 measures whether 2x with
supersession is in fact the best of the bounds; if it is not, the gate's winner is recommended in its place.

## 4. Step 4: pre-registration (committed BEFORE its gate `scripts/mc_cl1214_benchmark_cadence.py` exists)

### 4.1 The world

18 fault classes K01..K18, one detector each, 365 simulated days, the first 90 a warm-up not scored. A healthy
detector catches one plant of its class with probability c_k, its class's fresh catch rate over the three
2026-10-03 runs (derived from data: K01, K03, K04, K06, K07, K09-K13, K16 1.0; K05 4/6; K17 0.5 (2026-10-04);
K02, K08, K14, K15, K18 0.0). A broken detector catches nothing. Each healthy detector breaks with hazard
LAM0 = 1/(18 x 78) per day (one regression, K03, in 78 days over 18 classes; derived from data). A break is
repaired 1 day after a run first grades it MISSED (K03: MISSED 2026-11-30, CAUGHT 2026-12-01). A launched run
fails whole, recording nothing, with probability P_FAIL. A run plants two instances per class (the fixed and
the fresh seed) and lands 1 day after its launch. Day 0 holds one full run (the 2026-10-03 state). A class
with c_k = 0 is not scored (its questions are never PLANTED by any policy).

### 4.2 The mechanisms under test

A class reads PLANTED on a day if a landed run's plant of it flipped and that run is within the bound; with
supersession only the class's NEWEST landed run is read. This is `benchmark_cadence.current_rows` at class
level (one question per class: a stated simplification; the build reads per question).

### 4.3 The arms

Cadence: C7 (full run every 7 days), C28 (every 28), R18 (one class a day, each every 18 days, two controls a
launch), HAND (a full run every 60 days, the record's pace). Bound: 1x, 2x, 4x the cadence, or none.
Supersession: on, off. Hazard: LAM0 x0.5, x1, x5.6. P_FAIL: 0, 0.4. 192 arms, all printed.
Measures: FP (share of scored broken class-days reading PLANTED), FU (share of scored healthy class-days NOT
reading PLANTED), LAG (mean days from a break to the run that first grades it MISSED), copies a week (C7 74,
C28 18.5, R18 42, HAND 8.6).

### 4.4 Seeds

Fixed: 1..200. Fresh: 20261221..20261420. Both run; the verdict must hold on both.

### 4.5 The decision rule (fixed now)

- **D1, cadence.** The cheapest policy (fewest copies a week) whose LAG, at LAM0, P_FAIL 0, bound 2x with
  supersession, is at most 8 days (the weekly planted-truth tier's period plus the run's landing day; chosen a
  priori from the I23 weekly plant harness). If no policy qualifies, DO NOT ADOPT a cadence.
- **D2, bound.** For D1's policy, in each of the six (hazard, P_FAIL) cells, S = FP + FU for each of the eight
  (bound, supersession) arms (FP and FU weighed equally a priori: each mis-aims one slot of the aimed-plant hunt).
  R-a's bound (2x, supersession on) is ADOPTED if in every cell its S is within 0.01 of that cell's minimum S.
  Otherwise DO NOT ADOPT R-a's bound, and the cells' minimisers are reported for a refined recommendation.
- **ADOPT R-a** if D1 picks C7 and D2 adopts; anything else is reported as found.

### 4.6 What is NOT claimed

The world is a model: one question per class, independent breaks, a constant hazard, no partial run. It does
not measure whether any real detector is broken today; it compares policies against each other under rates
taken from our one record. The cost column is arithmetic from 1.1, not simulated.

## 5. Step 4 results, against the pre-registration at e4b4d975 (gate committed alone at 4ba4fe8a)

Records: `artifacts/mc_cl1214/fixed.json` (seeds 1..200) and `artifacts/mc_cl1214/fresh.json`
(20261221..20261420), every one of the 192 arms printed. The verdict is the same on both.

**D1, cadence: C7.** LAG at LAM0, P_FAIL 0, 2x bound with supersession: C7 3.91 / 4.02 days (fixed / fresh),
R18 9.40 / 9.78, C28 14.50 / 14.58, HAND 32.12 / 30.95. Only C7 is within 8 days, so the cheapest qualifying
policy is C7 (74 copies a week). The weekly full run is ADOPTED.

**D2, bound: R-a's 2x is NOT ADOPTED.** S = FP + FU for C7, fixed seeds (fresh within 0.03 of each):

| hazard | P_FAIL | 1x sup | 2x sup (R-a) | 4x sup | none sup | 2x no-sup | minimum |
|---|---|---|---|---|---|---|---|
| x0.5 | 0 | 0.8025 | 0.8025 | 0.8025 | 0.8025 | 0.9978 | tie, sup on |
| x0.5 | 0.4 | **0.6302** | 0.6795 | 0.8321 | 0.8759 | 0.7388 | 1x sup |
| x1 | 0 | 0.7964 | 0.7964 | 0.7964 | 0.7964 | 0.9961 | tie, sup on |
| x1 | 0.4 | **0.6594** | 0.7068 | 0.8342 | 0.8893 | 0.7640 | 1x sup |
| x5.6 | 0 | 0.8143 | 0.8143 | 0.8143 | 0.8143 | 0.9990 | tie, sup on |
| x5.6 | 0.4 | **0.6572** | 0.7088 | 0.8408 | 0.9083 | 0.7594 | 1x sup |

R-a's S exceeds the cell minimum by 0.049, 0.047 and 0.052 (fresh: 0.054, 0.042, 0.044) in the three P_FAIL 0.4
cells, beyond the 0.01 margin, so by 4.5 R-a's bound is not adopted. The minimiser is the same arm in all six
cells on both seed sets: **1x the cadence, supersession on.** Supersession on is never worse than off in any
cell. ADOPT R-a: NO (D1 adopts, D2 does not).

### 5.1 Why, and what it does to R-CL1214-1

- **Why 1x wins.** With a weekly run that fails 4 times in 10, a broken detector found missing by nothing keeps
  its PLANTED status for as long as the bound lets the last good run stand: FP 0.27 at 1x against 0.53 at 2x.
  The price is FU: a healthy class reads UNPROVEN on every failed week, 0.39 at 1x against 0.17 at 2x. Weighed
  equally (fixed in 4.5) the first gain is larger. At P_FAIL 0 every bound of at least 1x reads alike, because
  a run lands every week.
- **What none of the bounds fixes.** FP is 0.76-0.79 at P_FAIL 0 under every bound: most broken days fall
  between the break and the next run, when the last run was genuinely good. Only the cadence moves that (LAG,
  D1); the bound only stops a stale proof outliving a run that did not land.
- **A scenario the model misses, found reading the results against the code.** The model dates a run by the
  day it LANDS; the history dates it by `run_on`, the day it was LAUNCHED (`run_health_benchmark.py`: *"run_on =
  _dt.date.fromtimestamp(now).isoformat()"*, the one clock read at start), and a full run lands about a day
  later (1.1). So the model's 1x bound is, in `run_on` terms, the cadence plus the landing day: 7 + 1 = 8 days.
  A bound of exactly 7 days from `run_on` would lapse every Monday night before that week's run landed, a weekly
  flicker the model cannot see. The build reads the 1x bound as `CADENCE_DAYS + RUN_LANDING_DAYS` = 8, the
  landing day being the model's own `RUN_DAYS = 1`, not a new figure.
- **The refined recommendation, for Hussain (PROVISIONAL R-CL1214-1, built so):** the weekly full run at 8
  jobs (D1); `HC.benchmark.age` SHADOW; a planted flip counts only from its class's newest live-store run and
  only within 8 days of its `run_on` (1x the cadence, measured from landing). The 14-day bound of R-a is the
  alternative if he weighs a false UNPROVEN above a false PLANTED: it halves the flicker on a failed week and
  doubles how long a broken detector hides. That weighing is his; the gate's equal weights were chosen a priori.

## 6. Built PROVISIONAL on the refined recommendation (session A12, 2026-12-21)

`adaptive_apex/health/benchmark_cadence.py` (producer launch, `HC.benchmark.age`, `current_rows`,
`aimed_current`), `adaptive_apex/health/benchmark_launch.py` (the stdlib runner that writes its own log),
`adaptive_apex/health/question_proof.py` (`question_proof_receipt` reads the history through `current_rows`
and the aimed cover through `aimed_current`), `scripts/run_health_checker.py` step 6v (launch on the
weekly-heavy boundary, from the live tree only; the age read nightly; guarded), `detector_changes.py` and
`shadow_exit.py` (the question registered, born SHADOW). Bound `EVIDENCE_BOUND_DAYS` = 7 + 1 = 8 days from
`run_on`; `JOBS` = 8. Both PROVISIONAL R-CL1214-1.

**Fix-loop.** `scripts/fix_loop.py diagnose CL-1214` REFUSED: *"CL-1214 is not a live row in the queue (state
absent); only the checker opens rows"*. Rows from the audit are not checker rows; the note carries the drill's
sections in their place, as CL-1184 and CL-1367 did.

**Reconciliation.** Code (what runs): nothing launched the benchmark; `question_proof` read every history row;
`benchmark.on_live_stores` (CL-993) already defined which rows are evidence, and the readers did not use it.
Vault (what was ruled): CL-1214 and CL-1273 OPEN, no ruling; the weekly-heavy tier ruled 2026-09-07; R-F21-1
makes planted faults the independence substitute. Research (what is known): S1 and S2 say re-run on change, S3
says automate, S4 says set the interval locally from observed results; none gives an expiry multiple. They
disagree on what makes a result stale (a code change, S1/S2; elapsed time, S4). WHY: our detectors go stale
both ways (code changes on 50 of 78 days; store-reading classes move with the live stores), so neither rule
alone fits, and the reconciled picture is a periodic backstop (S3, S4) at the weekly tier, with supersession
(S2's "the newer run is the evidence") and a bound set from our own record (S4), not from a source.

**Own measurement (measured on this tree's live stores, 1.1).** The history, 28 rows; the live-store copy
cost, 6,590.9 s and 8,231.1 s; 874 health commits in 78 days; 19 PLANTED questions, 17 on plants 78-80 days
old. After the build, on the same stores at 2026-12-21: `HC.benchmark.age` would read AMBER, 18 of 18 classes
beyond the bound; `current_rows` keeps 0 history rows (no class planted within 8 days), so all 19 questions
read UNPROVEN until the first weekly run lands, which is the true statement.

**Simulation leg (planted run):** `tests/test_cl1214_benchmark_cadence.py`, run against the HEAD code
(an export of a82cd641's `adaptive_apex`) and against the build: 10 failed and 3 passed on HEAD (every plant
red, the three `question_proof` twins green), 13 passed on the build. The policy simulation is the step-4 gate,
`scripts/mc_cl1214_benchmark_cadence.py`, records `artifacts/mc_cl1214/`.

**Agreement:** the three legs agree that a by-hand benchmark is no evidence of tonight's detectors (the record:
78 days; S3; the gate's HAND lag 31-32 days) and that the newest run of a class is the evidence (S2; the gate:
supersession never worse in any cell; the K03 case). They DISAGREE on the bound: the step-3 recommendation was
2 x the cadence, the gate's pre-registered rule rejected it for 1 x, and no source gives a number. The build
follows the gate; the 14-day alternative and its price (5.1) go to Hussain. They also disagree on cost: S1
argues fixed-period recomputation is waste, and the build pays about 74 copies a week for it, because S1's
on-change unit does not exist here (2.1).

### Break test F20-HEALTH-ESTATE#1
- attack the check's own claim :: `artifacts/mc_cl1214/fixed.json` (the gate's D2 rejected step 3's own 14-day bound, a82cd641)
- include files I did not write :: `adaptive_apex/health/benchmark.py` `on_live_stores` and the live `artifacts/health_benchmark/history.jsonl` (28 rows) read through `current_rows` (section 6, own measurement)
- vary the world size :: `artifacts/mc_cl1214/fresh.json` (hazard x0.5, x1, x5.6; failure 0 and 0.4; 200 fresh seeds)
- try the obvious fix and show it is wrong :: `research/R-CL1214-1-benchmark-cadence-four-steps.md` sections 1.2 (a head bound lapses on 50 of 78 days) and 5.1 (a flat 7 days from run_on lapses every Monday before the run lands)
- run it where I did not write the tests :: `tools/suite_time.py focused` over 7 paths, 59 files, 878 collected, 875 passed (13578ba0)
- reproduce on the unchanged code first :: `tests/test_cl1214_benchmark_cadence.py` on a82cd641's `adaptive_apex`: 10 failed, 3 passed
- walk it on the AST, not on a string :: NOT PERFORMED (the readers parse JSON rows and receipt text the module already matched by regex; no new string reading of code was introduced)
