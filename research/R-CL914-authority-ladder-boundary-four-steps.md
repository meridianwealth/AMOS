# R-CL914-1 — the authority ladder never steps: what a boundary is for a nightly suite (F245-AUTHORITY-LADDER-NEVER-STEPS, CL-914): four steps

**Four-step: step 1 of 4**

Session A8, worktree wt-A8, from 2026-12-02. Handed from batch B-2026-12-02b (Hussain, 2026-12-02:
"all 14 with the four research ones built provisionally"): the four steps, then the recommendation
built PROVISIONAL with its break-test, sent to amos-assistant. Only a live act waits on his word.

Carried, and read in full before this note was written (not re-researched; cited by section):
`research/R-CL114-freeze-board-unread.md` (session A14), its STEP 1 section 1.0, STEP 2, the "STEP 1
AGAIN" section's layer 2 (S0), (S1), (S2), and STEP 4 RESULTS items 2 and 3. That note named CL-914's
three options and broke each; it made no recommendation on them ("It is its own ask with its own four
steps").

## Route (R4, in order; the claim with its FILE and QUOTE)

**The claim.** `adaptive_apex/health/authority.py` `SuiteRecord.step_at_boundary`, docstring:
*"One step per phase, at boundaries only (M-R2/M-R3 pattern). Demotion is immediate via quarantine;
promotion is stepped."*, and in its body *"Repair path: recall re-measured at 1.0 lifts to
AMBER_ONLY"*. It is the only code that sets a rung to RED_TRIGGER and the only code that lifts
QUARANTINED. `grep -rn step_at_boundary --include=*.py .` on 2026-12-02 (wt-A8 at 0a72353a) finds it
in `authority.py`, three test files and `scripts/mc_cl114_1_enrolment.py` (a gate), and in no nightly,
loop or tool. `scripts/run_health_checker.py` builds the ladder (line 308), applies the night's runs
(`apply_to_ladder`, line 352) and persists it (line 948), and never steps it.

1. *Our own cached data:* `data/health/authority_ladder.json` (live, 2026-12-02 04:29): FOUR of six
   suites QUARANTINED, every one with `mutation_recall` 1.0 and `consecutive_false_alarms` 0, which are
   the repair path's own conditions: `correct.mutation_drill` since 2026-10-23, `double_loop.reask`
   since 2026-11-01, `alive.deadlines` since 2026-11-19, `productive.charts` since 2026-11-26. On
   2026-11-20 A14 measured two. The claim survives and has grown.
2. *The function's own docstring* says the rung moves at boundaries. It names no caller and no
   boundary.
3. *Provenance and its scope:* the module docstring: *"The ladder is the same one the testing loop
   rules for channels (M-R2/M-R3): one step per phase, at boundaries, shrunk toward initial."* The
   estate's ONE definition of a phase boundary is `adaptive_apex/prospecting/phase_calendar.py`
   (*"The phase calendar — the ONE place a "phase boundary" is decided."*; `PHASE_BASIS` = *"phase =
   calendar quarter; chosen a priori, UNRULED"*). Its scope is the prospecting fabric and the testing
   loop's composition wire; the health ladder does not import it.
4. *Who consumes the rung:* `SuiteRecord.eligible_for_red` (a QUARANTINED suite is not eligible),
   `effective_outcome` (only RED_TRIGGER lets a RED stand), `authority_gate.effective_outcomes`, and
   from there `freeze_board.build_board` (the only automatic stop the estate has). Report lines:
   `false_alarms.false_alarm_receipt` (*"quarantined: [...]"*) and `reporting/crew_activity.py`.
5. *The store of what happened:* `freeze_board_history.jsonl`: every board empty since the board was
   built (addendum 541; A14 counted 44 rows on 2026-11-20).
6. *The ledger:* addendum 541 carries R-7 (Hussain, "1. yes"): a freeze board *"inert until a suite
   earns RED under H12"*. No addendum names `step_at_boundary` (grep, 2026-12-02).
7. External research: STEP 2 below.

**The step that answered:** none explained it. Steps 2 and 6 returned silence about a caller, which
under clause (b) is the claim SURVIVING. Clause (a) applies too: R-7's *"until"* and the code (no path
to RED_TRIGGER) are two owners that disagree, and that contradiction is the finding.

## Differential

- **G1: the step was never wired** (an unbuilt intent). Evidence for: the function, its tests and the
  docstring's "at boundaries" exist; nothing calls it; the ladder's persist sits after the night's
  runs with no step between.
- **G2: the step was deliberately left unwired** (a ruled inert state). Evidence against: R-7 rules
  the board inert *until* a suite earns RED, which presumes a path; no ledger entry rules the ladder
  frozen (grep); the quarantine note itself says *"repair and re-measure mutation recall before any
  rung above QUARANTINED"*, which presumes an exit.
- **G3: the step is wired somewhere this grep misses** (a dynamic call, a release copy). Evidence
  against: the live ladder is the separator: four suites meet the exit conditions and sit
  QUARANTINED for 6 to 40 days.
- **Separating evidence:** the live ladder (G3 out) and the ledger's silence (G2 out). G1 stands. What
  G1 does not settle is WHEN a step should happen, which is the ruling CL-914 names.

## Gap (R3)

**Missing:** a call that moves a suite's rung, and a stated meaning of "boundary" for a suite drilled
every night. **What the system does today in its absence:** every RED from every checker is AMBER by
`authority_gate`, for a reason that cannot change; a suite quarantined by H10 stays quarantined after
its repair conditions are met; the false-alarm receipt reports four quarantines that nothing can end;
and R-7's freeze board is inert with no "until".

## Classification (drill step 6)

A **NEW NUMBER in a decision path** if the answer carries a cadence or a cool-down that is not
already ruled, and the decision path is the estate's only automatic stop (a freeze of
`spawn_and_judge`, `promotions` or `level_moves`). That class parks a row for the sitting. Under
Hussain's batch word of 2026-12-02 it is built PROVISIONAL instead, and the recommendation goes to
amos-assistant with its break-test. Not money, not a venue order, not the universe, not compliance,
not an append-only rewrite, not an external send.

## Pre-mortem — "this was built and failed within a month: why?"

1. A suite reached RED_TRIGGER on a quiet stretch and froze the creation loop on a false alarm, the
   case A14's gate measured at about 64% of worlds for an unbarred DOUBLE_LOOP under nightly stepping.
2. Quarantine became a one-night penalty (A14 layer 2, (S1)), so H10 stopped meaning anything.
3. The step was wired in the nightly but a second writer (a re-run, a drill scratch ladder) stepped a
   different file, or a same-night rerun stepped twice.
4. A "repair" signal was read from something that is not a repair (a sweep commit touching the file).
5. The step ran BEFORE tonight's false alarms were charged, so a suite was promoted on a night that
   should have demoted it.

## 1. Step 1 — each option broken alone, on the live record (2026-12-02)

**Method.** A read-only replay of the live `data/health/harness_ledger.jsonl` (2026-09-04 to
2026-12-02), `false_alarms.jsonl` and `closure_chain.jsonl`, per checker on its OWN receipt days,
false alarms charged BY CHECKER (as `false_alarms.carried_record` does), through the SHIPPED
`authority.SuiteRecord` with recall 1.0 (every drill scores 1.0 on the live ladder). The two barred
suites are replayed UNBARRED (`NOT_ELIGIBLE_FOR_RED` cleared in the replay only), so each option's
effect on them is visible. The script is at the end of this step, verbatim. All figures are derived
from data, those three stores, read 2026-12-02 ~18:20Z.

**The options.** A14's three, re-measured on twelve more nights, and four new ones:

- **(S0)** never step (shipped).
- **(S1)** step every night (`step_at_boundary` after the night's runs are applied).
- **(S2)** step on a night one of the checker's orders reached REMEDIATION_APPLIED.
- **(S3) NEW:** step at the estate's own phase boundary, `phase_calendar.is_boundary` (calendar
  quarter), both ways. The literal reading of *"one step per phase"*, reusing the one module that
  decides a boundary.
- **(S4) NEW:** quarantine lifts on the first night after a commit to the checker's own module dated
  on or after the quarantine (recall 1.0, consecutive 0); promotion at (S3). A repair read from git,
  which A14 named as the missing fourth ("a repair recorded where the ladder can read it").
- **(S5) NEW:** quarantine lifts after k consecutive clean nights with recall 1.0, evaluated nightly;
  promotion at (S3). k = 20, the estate's matured-N floor (M-R2/M-R3, reused, nothing new chosen),
  and k = 30, NIST 6.3.2's *"at least 30 more data points"* (A14 STEP 2.1, grade A, by analogy).
- **(S6) NEW:** promotion on a statistically valid bound instead of the point rate: RED_TRIGGER only
  when the one-sided 95% upper bound on the false-alarm rate is under `FALSE_ALARM_FLOOR`.

### 1.1 The record, per checker

| checker | run days | raw RED nights | false alarms (nights; most in one night) | rate vs floor 1/370 |
|---|---|---|---|---|
| ALIVE | 88 | 0 | 4 (2; 2) | 0.045, 17x |
| ARCHITECTURE (barred) | 81 | 13 | 2 (2; 1) | 0.025, 9x |
| CORRECT | 88 | 83 | 6 (5; 2) | 0.068, 25x |
| DOUBLE_LOOP (barred) | 73 | 5 | 3 (2; 2) | 0.041, 15x |
| GROUNDED | 83 | 58 | 5 (5; 1) | 0.048, 18x |
| PRODUCTIVE | 83 | 11 | 31 (10; 16) | 0.37, 138x |

Derived from data. Every suite carries at least two false alarms, so under the shipped H12 gate each
needs more than 370 x k runs before its point rate is under the floor: ARCHITECTURE more than 740,
the others more. **No suite on the record can reach RED_TRIGGER under any stepping rule for at least
two years of clean nights.**

### 1.2 Nights QUARANTINED, by option (nights at RED_TRIGGER: 0 for every checker under every option)

| checker | (S0) never | (S1) nightly | (S2) on a change | (S3) quarter | (S4) git repair | (S5) k=20 | (S5) k=30 |
|---|---|---|---|---|---|---|---|
| ALIVE | 60 | 2 | 60 | 60 | 31 (1 lift) | 34 (1 lift) | 44 (1 lift) |
| ARCHITECTURE | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| CORRECT | 41 | 1 | 41 | 41 | 41 | 37 (1 lift) | 41 |
| DOUBLE_LOOP | 27 | 1 | 27 | 27 | 27 | 20 (1 lift) | 27 |
| GROUNDED | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| PRODUCTIVE | 55 | 5 (4 lifts) | 55 | 55 | 55 | 55 | 55 |

(The replay dates a quarantine from the checker's own record; the live ladder, younger than the
harness ledger, dates ALIVE's from 2026-11-19. Derived from data.)

### 1.3 Each option, broken alone

**(S0) never.**
- *Break S0-1:* R-7's ruled words are false as shipped (the Route, clause (a)).
- *Break S0-2:* four of six suites are now in a quarantine with no exit (two on 2026-11-20). The
  false-alarm receipt names them every night as if the state could end.
- *Not a break, checked:* (S0) freezes nothing and promotes nobody, so on the record it is the safest
  option for the loops.

**(S1) nightly.**
- *Break S1-1 (carried, A14 layer 2, re-measured):* quarantine lasts 1 to 5 nights in total. The
  drills re-measure recall at 1.0 every night and one clean night zeroes the consecutive count, so
  H10's *"until repaired"* is checked by nothing. PRODUCTIVE, 31 false alarms in 10 nights, is
  released four times.
- *Break S1-2 (carried, A14 STEP 4 RESULTS 1 and 2):* for a suite with NO false alarms on record,
  nightly stepping promotes on night 60. The shipped H12 gate is passed at some night by about two
  units in three of A14's simulated detectors, whose true rates span 1/1000 to 1/10.
- *Break S1-3:* a same-night re-run of the nightly steps twice. `step_at_boundary` moves one rung a
  call, so two calls carry QUARANTINED -> AMBER_ONLY -> RED_TRIGGER in one night for a suite that is
  eligible. (On the record no suite is.)

**(S2) on a documented change.**
- *Break S2-1 (carried, re-measured):* one order in the whole closure chain reached
  REMEDIATION_APPLIED (a CORRECT order, 2026-09-19), before CORRECT's quarantine. (S2) is (S0) on the
  record.
- *Break S2-2:* REMEDIATION_APPLIED records a remediation of what the order found, which for a false
  alarm is nothing; a false alarm is CLEARED with *"no remediation applied"* (the false-alarm ledger's
  basis, A14 STEP 1.1). The signal (S2) reads is the one a false-alarm order never carries.

**(S3) quarter.**
- *Break S3-1:* on the record it is (S0). Every quarantine began after the 2026-10-01 boundary; the
  next boundary is 2027-01-01. A suite quarantined on 2 January waits 89 nights.
- *Break S3-2:* it ties demotion to the quarter too, which the docstring forbids (*"Demotion is
  immediate"*). Only promotion may wait for a boundary.
- *Break S3-3:* the phase calendar's basis is *"chosen a priori, UNRULED"*. Reusing it adds no new
  number, and it carries an unruled one into the stop path.

**(S4) git repair.**
- *Break S4-1, measured:* the one lift it gives (ALIVE) is commit b2eace58 of 2026-10-20, *"F98 /
  CL-336 DONE ... no standing loop rewrites a store in place any more"*, a sweep of 71 write sites that
  repaired nothing about ALIVE's false alarms. The commit that would lift DOUBLE_LOOP tomorrow is
  8ccc9431 of 2026-12-02, *"F25 GOV-CITED-RULINGS BUILT"*, again unrelated. A touch is not a repair.
- *Break S4-2:* a checker's behaviour lives outside its module too (the questions under
  `adaptive_apex/health/`, its drill in `self_test.py`, the stores it reads), so a real repair can
  land with no commit to the module and lift nothing.
- *Break S4-3:* the nightly runs from a release (CL-244), so "a commit" must mean "a commit in the
  adopted release"; dates in a working tree are not what ran.

**(S5) a cool-down of k clean nights.**
- *Break S5-1:* it measures quiet, not repair. A checker whose false alarms come in bursts passes a
  cool-down between bursts (A14 STEP 4 RESULTS 3: a clustered checker shows a clean 60 nights 93% of
  the time against 55% when independent). On the record PRODUCTIVE (16 in one night) never lifts at
  k = 20 because its gaps are shorter, so here the cool-down holds the suite that most needs holding.
- *Break S5-2:* k is a number in a decision path. k = 20 reuses the matured-N floor, ruled for
  precision at matured N, not for a quiet spell; k = 30 is NIST's chart-limit rule by analogy (grade
  A source, weak transfer). Neither is ruled for this use.
- *Break S5-3:* at k = 30 only ALIVE lifts on the record; at k = 20 three suites lift after 20 to 37
  nights. The choice moves real report lines.
- *Not a break, checked:* a lift returns the suite to AMBER_ONLY, which turns a RED into AMBER exactly
  as QUARANTINED does. On the record a lift changes report lines and nothing a loop reads.

**(S6) promotion on a 95% upper bound.**
- *Break S6-1:* it re-opens a settled design. `authority.py`'s docstring states the small-N honesty
  rule (*"1/370 cannot be CERTIFIED from a short history. Authority therefore requires zero false
  alarms over >= MIN_RUNS_FOR_RED recorded runs (the observable), while the floor governs
  REVOCATION"*). Replacing it amends H12's working; it is not a choice of boundary.
- *Break S6-2:* zero false alarms in n runs puts the 95% upper bound under 1/370 at n of about 1,107
  (A14 STEP 2.4). It is (S0) for three years for a new suite and longer for every suite on record.
- *Not a break, checked:* it is the only option under which a suite enrolled clean cannot reach RED
  on 60 nights of quiet (Break S1-2).

### 1.4 What is left for the research

The options split into two independent decisions, and every option so far fixes both together:
**(a) how quarantine ends** ((S1) one night, (S4) a touch, (S5) a quiet spell, (S0)/(S2)/(S3) never on
the record) and **(b) when promotion is evaluated** ((S1) nightly, (S3) a quarter, (S6) on a bound).
Decision (b) has no effect on any of the six suites for at least two years; decision (a) moves four
of them now. Step 2 researches each separately: what ends a quarantine of a detector, and how often a
criterion for authority may be looked at.

### 1.5 The replay, verbatim (`py -3.14 replay_cl914.py <repo> <live data/health>`)

```python
"""R-CL914-1 step 1: each stepping option replayed on the live record. Read-only; prints JSON.

    py -3.14 replay_cl914.py <repo with the code> <live data/health dir>

Per checker, on its OWN receipt days of harness_ledger.jsonl, charging false_alarms.jsonl BY CHECKER
(as false_alarms.carried_record does), through the SHIPPED authority.SuiteRecord with recall 1.0
(every drill scores 1.0 on the live ladder, 2026-12-02). Barred suites (NOT_ELIGIBLE_FOR_RED) are
replayed UNBARRED as well, so an option's effect is visible on the two checkers it would one day reach.

Rules (when step_at_boundary, or a variant of it, is called):
  S0 never        nothing steps (shipped)
  S1 nightly      step_at_boundary after every night
  S2 on_change    step only on a night one of the checker's orders reached REMEDIATION_APPLIED
  S3 quarter      step only on the first night of a new phase (prospecting.phase_calendar.is_boundary)
  S4 repair_git   quarantine lifts on the first night after a commit to the checker's own module
                  dated on or after the quarantine date (recall 1.0, consecutive 0); promotion at S3
  S5 cooldown_k   quarantine lifts after k consecutive clean nights (k = 20, 30); promotion at S3
Each also reports raw-RED nights and the nights a raw RED would have been EFFECTIVE (rung RED_TRIGGER).
"""
import collections, json, os, subprocess, sys

REPO, HEALTH = sys.argv[1], sys.argv[2]
sys.path.insert(0, REPO)
from adaptive_apex.health import authority as A  # noqa: E402
from adaptive_apex.health.authority import QUARANTINED, RED_TRIGGER, AMBER_ONLY, SuiteRecord  # noqa: E402
from adaptive_apex.health.false_alarms import SUITE_OF_CHECKER  # noqa: E402
from adaptive_apex.prospecting.phase_calendar import is_boundary  # noqa: E402

A.NOT_ELIGIBLE_FOR_RED.clear()   # replay unbarred: the bar is reported, not replayed


def rows(name):
    p = os.path.join(HEALTH, name)
    with open(p, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            line = line.strip().strip("\x00")
            if line:
                try:
                    yield json.loads(line)
                except ValueError:
                    pass


days_of = collections.defaultdict(set)
red_days = collections.defaultdict(set)
q_checker = {}
for r in rows("harness_ledger.jsonl"):
    c = r.get("checker")
    if c in SUITE_OF_CHECKER:
        d = str(r.get("run_on"))[:10]
        days_of[c].add(d)
        q_checker[r.get("question_id")] = c
        if r.get("outcome") == "RED":
            red_days[c].add(d)
fa = collections.defaultdict(lambda: collections.defaultdict(int))
for r in rows("false_alarms.jsonl"):
    fa[r.get("checker")][str(r.get("recorded_on"))[:10]] += 1

order_checker, remediated = {}, collections.defaultdict(set)
for r in rows("closure_chain.jsonl"):
    oid = r.get("order_id") or r.get("id")
    qs = r.get("question_ids") or ([r.get("question_id")] if r.get("question_id") else [])
    for q in qs:
        if q in q_checker:
            order_checker.setdefault(oid, q_checker[q])
    st = r.get("state") or r.get("to") or r.get("status")
    if st == "REMEDIATION_APPLIED" and oid in order_checker:
        remediated[order_checker[oid]].add(str(r.get("on") or r.get("run_on") or r.get("at") or r.get("recorded_on"))[:10])


def commit_days(checker):
    path = f"adaptive_apex/health/checkers/{checker.lower()}.py"
    out = subprocess.run(["git", "-C", REPO, "log", "--format=%cs", "--", path],
                         capture_output=True, text=True).stdout.split()
    return sorted(set(out))


def lift(s):
    s.rung = AMBER_ONLY
    s.quarantine_note = None


def replay(c, rule, k=None):
    s = SuiteRecord(suite=SUITE_OF_CHECKER[c], mutation_recall=1.0)
    commits = commit_days(c) if rule == "repair_git" else []
    q_on = None
    clean = 0
    prev = None
    qn = trig = eff = lifts = 0
    for d in sorted(days_of[c]):
        n = fa[c].get(d, 0)
        was_q = s.rung == QUARANTINED
        s.record_run(false_alarm=n > 0, run_on=d)
        for _ in range(n - 1):
            s.record_false_alarm(d)
        if s.rung == QUARANTINED and not was_q:
            q_on, clean = d, 0
        clean = 0 if n else clean + 1
        boundary = is_boundary(d, prev)
        if rule == "nightly" or (rule == "on_change" and d in remediated[c]) or (rule == "quarter" and boundary):
            before = s.rung
            s.step_at_boundary()
            lifts += before == QUARANTINED and s.rung != QUARANTINED
        elif rule in ("repair_git", "cooldown"):
            if s.rung == QUARANTINED:
                ok = (any(q_on <= cd < d for cd in commits) if rule == "repair_git" else clean >= k)
                if ok and s.consecutive_false_alarms == 0 and s.mutation_recall == 1.0:
                    lift(s)
                    lifts += 1
            elif boundary:
                s.step_at_boundary()
        qn += s.rung == QUARANTINED
        trig += s.rung == RED_TRIGGER
        eff += s.rung == RED_TRIGGER and d in red_days[c]
        prev = d
    ok, why = s.eligible_for_red()
    return {"final_rung": s.rung, "nights_quarantined": qn, "lifts": lifts, "nights_red_trigger": trig,
            "effective_red_nights": eff, "runs": s.runs, "false_alarms": s.false_alarms,
            "eligible_at_end": ok, "why": why}


out = {"checkers": {}}
for c in sorted(SUITE_OF_CHECKER):
    d = sorted(days_of[c])
    out["checkers"][c] = {
        "first": d[0], "last": d[-1], "run_days": len(d), "raw_red_nights": len(red_days[c]),
        "fa_total": sum(fa[c].values()), "fa_nights": len(fa[c]),
        "max_fa_one_night": max(fa[c].values()) if fa[c] else 0,
        "remediation_days": sorted(remediated[c]), "checker_commit_days": commit_days(c),
        "S0_never": replay(c, "never"), "S1_nightly": replay(c, "nightly"),
        "S2_on_change": replay(c, "on_change"), "S3_quarter": replay(c, "quarter"),
        "S4_repair_git": replay(c, "repair_git"), "S5_cooldown20": replay(c, "cooldown", 20),
        "S5_cooldown30": replay(c, "cooldown", 30)}
print(json.dumps(out, indent=1))
```

## 2. Step 2 — the sources, fetched and quoted from full text, graded (2026-12-02)

**How it was read.** Two research legs, one per decision of 1.4, each briefed to read full text, quote
verbatim, grade, and bring a source arguing the other way. Both legs said their fetch tool passes a
page through a summarising extractor. So every quote below was checked a second time, by this
session, against the RAW page bytes fetched with curl (tags stripped, entities unescaped, whitespace
and typographic quotes folded): 25 quotes checked, 22 matched outright, and 3 (Gruber, Ramdas, Argo)
were found word for word on a context read, where MathML or a line break had split them. Nothing is
carried from `R-CL114-freeze-board-unread.md` unread: NIST, Johari and Howard were re-fetched today.

Grades: **A** peer-reviewed and replicated · **B** practitioner text by someone selling something
(named) · **C** marketing, anecdote or a product's own specification · **E** not established, worth
pre-registering.

### 2.1 Decision (a): what ends a quarantine of a check that false-alarmed?

| Grade | Source (read in full) | Verbatim | Scope, and whether it transfers |
|---|---|---|---|
| A (peer-reviewed review; a review, so "replicated" is not strictly applicable) | Rasheed, Tahir, Dietrich, Hashemi, Zhang, "Test Flakiness' Causes, Detection, Impact and Responses: A Multivocal Review", J. Systems and Software (arXiv 2212.00908, ar5iv full text) | "The most common strategy that has been discussed is to quarantine and then fix flaky tests."; listed as open: "how to process quarantined flaky tests and remove them from the designated quarantine area"; relayed from Google: "could easily mask a real race condition or some other bug in the code being tested" | Software tests. Exit is tied to a FIX in practice, and HOW to exit is recorded as an open question: the literature has no agreed rule. Transfers as "no standard to copy" |
| B (Fowler, Thoughtworks, which sells software consultancy) | Fowler, "Eradicating Non-Determinism in Tests" (martinfowler.com/articles/nonDeterminism.html) | "(But fix quarantined tests quickly.)"; "A danger here is that tests keep getting thrown into quarantine and forgotten, which means your bug detection system is eroding."; "Another route is to put a time limit on how long a test may be in quarantine, such as no longer than a week." | CI tests, where quarantine REMOVES the test from gating. The time limit forces a person to fix; it does not re-admit by itself. The danger he names (quarantine forgotten, detection eroding) is the state four of our suites are in. "A week" is illustrative, no basis |
| A (peer-reviewed, ICST 2021; ONE study, not replicated), THE OTHER WAY | Gruber, Lukasczyk, Kroiß, Fraser, "An Empirical Study of Flaky Tests in Python" (arXiv 2101.09077, ar5iv full text) | "A 95% confidence that a passing test case is not flaky on average would require 170 reruns." | Python test reruns. Argues that a clean streak of 20 or 30 is WEAK evidence that a check has stopped false-alarming. The 170 is theirs, averaged over their tests; it does not transfer as a number |
| B (OPC Foundation, a consortium that sells membership and certification) | OPC UA Part 9, 5.8.17.1 ShelvedStateMachineType (reference.opcfoundation.org) | "In TimedShelving, a user specifies that an Alarm be shelved for a fixed time period."; "The OneShotShelving will automatically clear when an Alarm returns to an inactive state." | Operator shelving in process control. Exit by a timer, by the condition clearing, or by a person. No figure |
| B (Inductive Automation, vendor of the Ignition SCADA product, on its own product) | Ignition 7.9 docs, "Alarm Status - Shelving" | "there is no option to set a shelving time indefinitely."; "Shelving times are meant to be temporary, not long term." | Shelving HIDES an alarm from the operator, so a short timer is a safety rule there. Our quarantine hides nothing: a quarantined suite's RED still reads AMBER on the page. The argument for a short timer is weaker for us |
| B (Fowler, as above) | Fowler, "CircuitBreaker" (martinfowler.com/bliki/CircuitBreaker.html) | the trial call "will either reset the breaker if successful or restart the timeout if not" | Remote calls, where the failure is the protected service's, not the detector's. Re-admission on ONE trial. Transfers poorly: a quarantined suite is itself the suspect |
| A (NIST/SEMATECH e-Handbook, a government reference; graded as A14 graded it) | NIST 6.3.2 (itl.nist.gov/div898/handbook/pmc/section3/pmc32.htm) | "So, only change your control limits if you have a valid, compelling reason for doing so."; a valid reason: "When you have at least 30 more data points to add to the chart and there have been no known changes to the process" | Recomputing a chart's limits, not re-admitting a detector. By analogy only: a standing changes on a stated condition, and 30 points is a rule of thumb with no derivation shown |

**In-estate precedent, RULED (not a graded source; the ledger is the record).** Addendum 728,
CL-270, Hussain "yes" (2026-10-15): *"CL-270 — the tier can never re-open once stood down. ... Ruled:
P2. A stand-down caused by plants lifts by itself after a clean 28-day plant window, with no owner
act."* `adaptive_apex/alerts/ask.py` carries it: *"As built, the stand-down was absorbing"*. The ask
tier's stand-down and the ladder's quarantine have the same shape: an automatic demotion earned by the
detector's own record, with an exit that could never arise. The estate has already ruled once that an
absorbing stand-down is a defect, and that the exit is a full clean window evaluated at each sweep.
The 28 was ruled for that tier's window; it is not ruled for this one.

**What it supports.** (1) A quarantine that cannot end is the failure the practice literature names
("forgotten ... eroding"), and the estate ruled the same about the ask tier. (2) Exit by a repair is
the practice in CI, where a person fixes the test; nothing here re-admits on a touch. (3) Exit by a
timer or a clean condition is the practice where the detector is not removed from view. (4) A clean
streak is weak evidence of repair (Gruber). **What it does not:** no source derives a streak length or
a timer for re-admitting a detector. Any k is chosen a priori or reused from a ruled window.

### 2.2 Decision (b): how often may the promotion criterion be looked at?

| Grade | Source (read in full) | Verbatim | Scope, and whether it transfers |
|---|---|---|---|
| A (arXiv 1512.04922; later Operations Research) | Johari, Pekelis, Walsh, "Always Valid Inference" | "Type I error can easily increase fivefold." (the sentence opens "Even with 10,000 samples") | Continuously monitored A/B tests. Checking a fixed-sample criterion at every look and acting the first time it passes inflates false passes. The mechanism transfers to a 60-run gate looked at nightly; the fivefold figure, at n = 10,000, does not |
| A (Annals of Statistics 2021; arXiv 1810.08240) | Howard, Ramdas, McAuliffe, Sekhon, "Time-uniform, nonparametric, nonasymptotic confidence sequences" | "such monitoring inflates Type I error substantially" | The same mechanism; the remedy is a bound valid at every look, at the price of a wider bound (later promotion). A Bernoulli false-alarm rate is in scope |
| A (Statistical Science 2023; arXiv 2210.01948) | Ramdas, Grünwald, Vovk, Shafer, "Game-theoretic statistics and safe anytime-valid inference" | "sampling until a significant result is obtained is an important source of irreproducibility"; "This safety may come with a price, of course; there may (or may not) be tradeoffs between safety and power" | Survey. Supports either a pre-set look schedule or an anytime-valid statistic; no figure |
| B (Microsoft experimentation-platform staff; Microsoft sells the products the platform serves; self-published preprint), THE OTHER WAY | Deng, Lu, Chen, "Continuous Monitoring of A/B Tests without Pain: Optional Stopping in Bayesian Testing" (arXiv 1602.05549) | "formally prove the validity of Bayesian testing with continuous monitoring when proper stopping rules are used"; "the stopping rule is properly defined to be based on only the present and past events" | Looking every night is valid IF the criterion is Bayesian with a genuine prior. Our H12 gate is a frequentist count rule, so it is not that case. It argues the cadence is not the defect; the statistic is |
| C (Google, practitioner guidance with no measurement) | *SRE Workbook*, "Canarying Releases" (sre.google/workbook/canarying-releases) | "Terminating a canary deployment after receiving just a handful of queries doesn't provide a useful signal" | A minimum sample before a verdict; says nothing on repeated looks |
| C (a product's own specification; CNCF open source, nothing sold) | Argo Rollouts, "Analysis" docs | "The failed analysis causes the Rollout to abort, setting the canary weight back to zero" | Canary: a failure demotes at once, success is gated. The shape of immediate demotion and delayed promotion. No calibration |
| C (product specification) | Kubernetes, "Horizontal Pod Autoscaling" | "The stabilization window is used to restrict the flapping of replica count when the metrics used for scaling keep fluctuating."; "For scaling up there is no stabilization window." | Hysteresis against flapping: the action that ADDS safety is immediate, the one that removes it waits. Our asymmetry has the same direction (demotion immediate, promotion delayed), by analogy |

**NOT USED (not read in full, or not readable):** Armitage, McPherson & Rowe 1969; Pocock 1977; the
PMC group-sequential review (blocked); Hanley & Lippman-Hand 1983 (paywalled); the BMJ 1995 rule of
three (HTTP 403); Google Testing Blog 2016 on flaky tests (post body not returned); Lam et al. ICSE
2020; Parry et al. TOSEM 2022 (PDF did not parse); Luo et al. FSE 2014 (not fetched); ISA-18.2 and
EEMUA 191 (no public text). Rockwell's default shelve time was seen only in a search snippet: NOT USED.

**What it supports.** (1) Looking at a fixed-sample criterion every night and acting on the first pass
inflates false promotions; the A sources agree on the mechanism and give no figure for n = 60. (2) Two
valid remedies: a PRE-SET look schedule, or a statistic valid at every look (which (S6) is, and which
re-opens H12's working, Break S6-1). (3) The other way: nightly looks are fine with a Bayesian rule,
which ours is not. (4) Practice (C) demotes at once and promotes after a delay, as the docstring says.
**What it does not:** no look schedule for a Bernoulli false-alarm count, and no inflation figure at
60 runs. Our own arithmetic (A14 STEP 2.4, re-derived by the leg): zero false alarms in 60 runs bounds
the rate at 1 - 0.05^(1/60) = 0.049; a detector at 1/100 shows a clean first 60 with chance
0.99^60 = 0.547 at a SINGLE look, independent nights assumed.

### 2.3 What step 2 hands to step 3

1. Decision (a): an absorbing quarantine is a defect (practice and the estate's CL-270 ruling). Exit
   on a touch has no support; exit on a clean window has the estate's own ruled precedent and weak
   evidential value (Gruber). Because our quarantine hides nothing, the cost of a slower exit is low.
2. Decision (b): look at the promotion criterion on a pre-set schedule, not every night, unless the
   statistic is made anytime-valid, which is a change to H12 and not a choice of boundary. The estate
   has one pre-set schedule already: `phase_calendar`'s phase.
3. Demotion stays immediate (H10's quarantine, and RED_TRIGGER -> AMBER_ONLY on the first night a
   suite is no longer eligible): the docstring, Argo and the autoscaler agree on the direction.

## 3. Step 1 again — the option step 2 points to, broken alone on the live record (2026-12-02)

Step 2 separates the two decisions and points each a different way, so one option is added that none
of step 1's seven was:

- **(S7) NEW:** the nightly steps every suite once a night, after tonight's runs are applied and before
  the authority gate reads the ladder. Within that step: **demotion is immediate** (H10's quarantine,
  unchanged; RED_TRIGGER -> AMBER_ONLY on the first night a suite is no longer eligible); **quarantine
  ends** when recall is 1.0 and the suite has a full clean window of **W = 28 runs** since its last
  false alarm (the window shape CL-270 ruled for the ask tier, addendum 728, reused; the 28 is that
  tier's ruled window, not ruled for this one); **promotion** AMBER_ONLY -> RED_TRIGGER is looked at
  only on the first night of a new phase (`phase_calendar.is_boundary`, the estate's one pre-set
  schedule). `NOT_ELIGIBLE_FOR_RED` is untouched.

**Measured on the live record** (derived from data: `harness_ledger.jsonl` and `false_alarms.jsonl`,
read 2026-12-02 ~19:00Z; the k = 28 cool-down replayed with the 1.5 script's `cooldown` rule).

| checker | rung tonight (live ladder) | last false alarm | clean run days since | (S7) replayed over the record: nights quarantined, lifts | first lift under (S7) if every night stays clean |
|---|---|---|---|---|---|
| ALIVE | QUARANTINED | 2026-11-19 | 13 | 42, 1 (then re-quarantined 2026-11-19) | after 15 more clean runs |
| ARCHITECTURE (barred) | AMBER_ONLY | 2026-10-10 | 48 | 0, 0 | not quarantined |
| CORRECT | QUARANTINED | 2026-11-30 | 2 | 41, 0 | after 26 more |
| DOUBLE_LOOP (barred) | QUARANTINED | 2026-11-01 | 26 | 27, 0 | after 2 more |
| GROUNDED | AMBER_ONLY | 2026-11-13 | 15 | 0, 0 | not quarantined |
| PRODUCTIVE | QUARANTINED | 2026-11-26 | 5 | 55, 0 | after 23 more |

Nights at RED_TRIGGER under (S7): 0 for every checker. The next phase boundary is 2027-01-01, and no
suite on the record is eligible then: every one carries two or more false alarms (1.1).

**Breaks of (S7) alone.**

- *Break S7-1: the window has nothing to count from on the night it ships.* `SuiteRecord` keeps
  `consecutive_false_alarms`, which one clean run zeroes; it keeps no count of clean runs. A new field
  defaulting to 0 restarts every window on the night of the build, so DOUBLE_LOOP's 26 clean days and
  ARCHITECTURE's 48 are not credited, and a lost ladder file restarts them again (A14's K4, the same
  defect for the carry). **Fix:** the count must be derived from the two ledgers the carry already
  reads (`false_alarms.carried_record`'s inputs: the checker's own run days and its false alarms by
  checker), never only from the ladder's state.
- *Break S7-2: a same-night re-run steps twice* (Break S1-3). **Fix:** the step records the night it
  ran (`stepped_on`) and does nothing a second time on the same `run_on`.
- *Break S7-3: a phase boundary can be missed.* `is_boundary(on, previous_on)` is true only when the
  previous TICK was in an earlier phase. If the previous tick is read from the nightly's calendar, a
  nightly that does not run on 1 January still finds the boundary on its next run, because the
  previous recorded step is in Q4. If it were read as "is today the 1st", a missed night would skip
  the quarter. **Fix:** compare to the suite's own last `stepped_on`.
- *Break S7-4: promotion stays reachable for a NEW suite with no false alarms* (Break S1-2, reduced,
  not removed). Such a suite reaches 60 runs and is promoted at the next boundary, so a detector at a
  true rate of 1/100 is promoted with chance about 0.55 at its first look (2.2's arithmetic) instead of
  about two in three over a year of nightly looks (A14 STEP 4 RESULTS 2). The pre-set schedule cuts
  the number of looks from 365 a year to 4; it does not fix the statistic. No such suite exists on the
  record; the two that could freeze a loop soonest are barred.
- *Break S7-5: W is a number in a decision path.* 28 is reused from a ruled window of another tier;
  20 (matured N) and 30 (NIST, by analogy) were measured in 1.2: at 20 three suites lift on the record,
  at 30 one, at 28 one. Gruber (2.1, the other way) says any of them is weak evidence of repair. The
  choice moves report lines only (Break S5 "not a break, checked"), because a lifted suite returns to
  AMBER_ONLY, whose RED is AMBER exactly as QUARANTINED's is, and stays at least 740 runs from
  eligibility on its record.
- *Break S7-6: a suite that re-alarms inside the window is not re-quarantined by the window.* It is
  re-quarantined by H10 only at TWO consecutive false alarms; a single false alarm resets the clean
  count to zero, so it stays quarantined (the window restarts). Checked on the record: ALIVE is lifted
  once and re-quarantined on 2026-11-19 by two in one night.
- *Not a break, checked:* the authority gate, the freeze board and storm mode read the ladder after
  the step and are unchanged. With every suite at least 740 runs from eligibility and two barred,
  tonight's effective outcomes are the same under (S7) as under (S0) on every night of the record.

## 4. Step 3 — the recommendation, stated before any pre-registration (2026-12-02)

**Recommended for R-CL914-1: (S7), with the four fixes its step-1-again breaks named.** A boundary for
a nightly suite is two things, one per decision:

1. **Every night is a boundary for leaving quarantine and for demotion.** The nightly steps every
   drilled suite once, after `apply_to_ladder` and before `authority_gate.effective_outcomes`, and
   never twice on one `run_on`. A QUARANTINED suite returns to AMBER_ONLY when its recall is 1.0 and
   it has **28 clean runs since its last false alarm**, counted from the ledgers (the checker's own
   run days on `harness_ledger.jsonl`, its false alarms by checker on `false_alarms.jsonl`), not from
   the ladder's state. A RED_TRIGGER suite that is no longer eligible falls to AMBER_ONLY that night.
2. **The first night of a new phase is the boundary for promotion.** AMBER_ONLY -> RED_TRIGGER is
   looked at only when `phase_calendar.is_boundary(run_on, the suite's last stepped night)` is true.

**`NOT_ELIGIBLE_FOR_RED` stays as it is.** Ruling (S7) does not by itself empty the bar on
ARCHITECTURE and DOUBLE_LOOP. That is asked separately, as **R-CL914-2**, recommended "keep the bar":
with their records carried, both are at least 740 runs from eligibility, so emptying it gains nothing
for two years, and every one of DOUBLE_LOOP's REDs on record was a false alarm (A14 STEP 1.1).

**Why, from steps 1 and 2.**

- *It ends the state the literature and the estate both call a defect* (2.1: "forgotten ... eroding";
  CL-270: "absorbing"), without making quarantine a one-night penalty as (S1) does (Break S1-1).
- *It reads a signal the record actually has.* (S2) and (S4) read a repair the estate does not record
  where a ladder can see it, or records falsely (Breaks S2-1, S2-2, S4-1). A clean window reads the
  ledgers the ladder already trusts.
- *It reuses a ruled shape and a ruled module:* CL-270's clean-window exit (addendum 728) and the
  phase calendar. It adds no module (the step lives in `authority.py`, beside `step_at_boundary`).
- *It looks at the promotion gate on a pre-set schedule* (2.2, the A sources) instead of 365 times a
  year, without re-opening H12's working ((S6), Break S6-1).
- *It changes nothing a loop reads, on any night of the record* (Step 1 again, "not a break, checked"):
  every suite is at least 740 runs from eligibility and two are barred. What changes tonight is that
  four quarantines have an end, and R-7's *"until"* becomes a path that exists.

**What it costs, stated.** A number in a decision path, W = 28, reused from another tier's ruled
window: PROVISIONAL, and Gruber (2.1, the other way) says a clean window is weak evidence of repair.
The H12 statistic's weakness for a NEW clean suite is reduced, not removed (Break S7-4). Two fields on
`SuiteRecord` (`stepped_on`, and the derived clean count) and one call in the nightly.

**Why not the others.** (S0) leaves R-7 false and four quarantines without end. (S1) empties H10.
(S2), (S4) read a repair that is not recorded, or not a repair. (S3) alone ties demotion and exit to a
quarter. (S5) is (S7)'s exit with nightly promotion, which 2.2 argues against. (S6) is an amendment of
H12, not a boundary, and is (S0) for three years.

**Not decided here, stated.** Whether H12's 60-run point-rate gate should become a bound valid under
repeated looks (S6). It is a change to a settled design and would go by its own row; this note raises
it as a finding (Break S7-4, 2.2), it does not log it as decided.

**Criteria fixed now, before any prediction, with their pooling.** Each step-4 criterion is judged PER
SEED (every seed must pass), and the dependence arms (independent, clustered) are judged SEPARATELY,
never pooled: our record clusters (PRODUCTIVE, 16 in one night) and A14 found clustering moves the
60-night gate from 0.55 to 0.93.

## 5. Step 4a — pre-registration (2026-12-02; committed before the gate script exists)

**What is simulated.** The recommendation (S7) against the options it must beat on each decision:
(S0) never, (S1) nightly as shipped, (S5) the same 28-run exit with promotion looked at nightly, and
(S7). Nothing is built in the estate yet. The gate drives the SHIPPED `authority.SuiteRecord` (its
`record_run`, `record_false_alarm`, `eligible_for_red`) and `phase_calendar.is_boundary`; each rule is
a thin stepping wrapper in the gate script. After the build, a test must show the built step and the
gate's (S7) wrapper give the same rung on the same planted sequence.

**The gate.** `scripts/mc_cl914_ladder_step.py`, with an `R24` literal. It is committed ALONE, after
this section and before any scored run; its blob is pinned in the results. Results are committed
separately.

**Seeds.** Fixed: 914 and 20261202. Fresh: one drawn at run time from the operating system, never run
before, printed with the results; if it equals a fixed seed a second is drawn and that is stated.

**Worlds.** 2,000 a seed. Each is ONE suite over 730 nights (two years; a calendar starting 2027-01-01
so phase boundaries fall where the estate's do), with:

- a true false-alarm rate p drawn log-uniform from 1/1000 to 1/10 (chosen a priori; A14's range, so
  results are comparable; it spans the floor 1/370 and our record's 1/40 to 1/3);
- dependence: half the worlds INDEPENDENT (a night false-alarms with chance p), half CLUSTERED (a
  night bursts with chance p / m, charging m alarms, m uniform 2 to 16, the same expected count; 16
  derived from data: PRODUCTIVE's largest night);
- start: half the worlds a NEW suite at zero runs, half CARRIED (60 to 80 nights of history at the
  same rate before night 1; derived from data: the checkers' 62 to 88 run days);
- repair: on the night a world's suite is first quarantined, with chance 1/2 its rate falls to p/10
  for the rest of the world ("repaired"), else it is unchanged. Chosen a priori: the factor is large
  enough that a rule which reads repair at all must show it;
- recall 1.0 every night (every live drill scores 1.0).

**Definitions, fixed now.** A *false promotion* is a world that is ever at RED_TRIGGER on a night when
its current true rate is above `FALSE_ALARM_FLOOR` (1/370). A *lift* is QUARANTINED -> AMBER_ONLY.
*Lift share* is, among worlds quarantined at least once, the share lifted within 120 nights of the
first quarantine (120 chosen a priori: four 28-run windows plus margin).

**Leg L (the live record, read-only).** (i) The clean-run count derived from the two ledgers before
2026-12-03, run twice. (ii) The whole record replayed through the (S7) wrapper, unbarred.

**Invariants. Every bar is judged PER SEED and per dependence arm, never pooled (fixed in step 3).**

| | Invariant | Bar | If it fails (materiality) |
|---|---|---|---|
| I1 | NEW suites: false-promotion share under (S7) is LOWER than under (S5), in each dependence arm | strictly lower, every seed, both arms | the phase boundary buys nothing over nightly looks: decision 2 of step 3 is withdrawn and promotion is recommended nightly, on cost alone |
| I2 | Lift share under (S7): repaired minus unrepaired | at least 0.10, every seed, both arms | the 28-run window does not tell a repair from a quiet spell (Gruber wins): the exit is restated in the ask as an EXPIRY, not evidence of repair, and W is flagged as unsupported |
| I3 | (S0): lifts and promotions | exactly 0 | the wrapper is wrong; the gate is void |
| I4 | Leg L (i): the derived clean-run counts | ALIVE 13, ARCHITECTURE 48, CORRECT 2, DOUBLE_LOOP 26, GROUNDED 15, PRODUCTIVE 5; identical twice | the count is not derivable from the ledgers (Break S7-1): the build may not ship the window |
| I5 | Leg L (ii): nights at RED_TRIGGER for every checker under (S7) | 0 | (S7) is not "nothing a loop reads changes on the record": step 3's reason 5 is void |
| I6 | A planted suite, eligible and exit-ready, QUARANTINED on a phase-boundary night, stepped TWICE that night | AMBER_ONLY after both calls | one step a night does not hold (Break S7-2) |
| I7 | Reported, NOT a bar: false-promotion shares for (S1), (S5), (S7) by arm and start; lift shares by rule; nights quarantined, median, by rule | none | none: the measurement |

**Plants (each must make the gate FAIL).**

- `--plant-nightly-promotion`: (S7) looks at promotion every night. I1 must fail ((S7) equals (S5)).
- `--plant-no-guard`: (S7) does not keep `stepped_on` and reads the boundary from the calendar day. I6
  must fail.
- `--plant-window-from-state`: the clean-run count starts at zero at deploy instead of from the
  ledgers. I4 must fail.

**Predictions, stated now.** I1 holds (4 looks a year against 365). I2 holds in the independent arm;
in the clustered arm it is the invariant most likely to fail, because a burst checker shows long
quiet spells whether repaired or not. I3 to I6 hold.

**What is not tested.** Whether a lifted quarantine changes what anyone does (report lines only).
Whether H12's statistic should change ((S6), out of scope). A checker whose rate drifts slowly rather
than dropping at a repair.

**Break-test of this pre-registration (drill step 14).**

- *Reused holdout:* the live record shaped the options; it enters the gate only as leg L's exact
  counts and three stated parameters. No bar is fitted to it.
- *Hindsight labels:* a world's rate, arm and repair are drawn before its nights and are never read by
  the stepping rules.
- *Small N per cell:* 2,000 worlds a seed, 500 per arm and start. I1 counts NEW worlds (about 500 per
  arm); I2 counts quarantined worlds, which A14's rates put at a majority. Both are shares of hundreds.
- *Uncounted trials:* one design. A bar changed after a run is a new trial and is recorded as one.
- *Cost differences:* none; no cost figure is touched.
- *A settled ruling it re-opens:* none. H10, H12, R-7, R-CL114-1 (E) and CL-270 are read, not changed.
  W = 28 is CL-270's window reused, PROVISIONAL.
- *An existing module it duplicates:* none. The gate imports the shipped record and phase calendar;
  A14's `mc_cl114_1_enrolment.py` simulates enrolment, not stepping, and is not re-run.

## 6. Step 4c — results, against the pre-registration at e8424bd1, gate af0a8dfb (2026-12-02)

Gate `scripts/mc_cl914_ladder_step.py`, blob `073e612b1d63d2a808bef8924baeba9699866526`, unchanged
since its own commit af0a8dfb, which carried nothing else and landed after the pre-registration
e8424bd1. It was compiled and not run before that commit. Run by A8 on 2026-12-02 with `--root` the
live tree, read-only. Fixed seeds 914 and 20261202; fresh seed 1369192453, drawn at run time from the
operating system and never run before. No bar was changed. Runtime about 12 s a seed.

**Verdict: FAIL, on I2 in the CLUSTERED arm, on all three seeds.** Every other invariant holds on
every seed and arm.

| | Invariant | Bar | 914 | 20261202 | fresh 1369192453 | Holds |
|---|---|---|---|---|---|---|
| I1 independent | NEW suites, false promotions: (S7) vs (S5) | (S7) lower | 0.256 vs 0.344 | 0.244 vs 0.300 | 0.260 vs 0.328 | yes |
| I1 clustered | same | (S7) lower | 0.570 vs 0.640 | 0.588 vs 0.648 | 0.568 vs 0.612 | yes |
| I2 independent | (S7) lift share, repaired minus unrepaired | at least 0.10 | 0.958 - 0.819 = 0.140 | 0.985 - 0.808 = 0.177 | 0.988 - 0.813 = 0.175 | yes |
| I2 clustered | same | at least 0.10 | 0.983 - 0.992 = -0.008 | 1.000 - 0.990 = 0.010 | 0.993 - 0.981 = 0.012 | **NO** |
| I3 | (S0): lifts and promotions | 0 | 0 | 0 | 0 | yes |
| I4 | leg L: clean-run counts from the ledgers, twice | ALIVE 13, ARCH 48, CORRECT 2, DL 26, GROUNDED 15, PRODUCTIVE 5 | exact, identical | exact, identical | exact, identical | yes |
| I5 | leg L: nights at RED_TRIGGER under (S7), every checker | 0 | 0 | 0 | 0 | yes |
| I6 | planted: two calls on one boundary night | AMBER_ONLY | AMBER_ONLY | AMBER_ONLY | AMBER_ONLY | yes |

(n per arm: 500 NEW worlds; quarantined worlds per arm 257 to 651, repaired and unrepaired about
evenly split.)

**The plants, each on both fixed seeds, each FAILS as it must.**

- `--plant-nightly-promotion`: I1 fails in both arms; (S7) equals (S5) exactly (0.344 vs 0.344;
  0.300 vs 0.300).
- `--plant-no-guard`: I6 fails; the second call on the boundary night promotes the lifted suite.
- `--plant-window-from-state`: I4 fails; every derived count reads 0 (DOUBLE_LOOP 0, not 26).

**I7, reported, not a bar.**

- *False promotions, NEW suites* (seeds in order): (S1) and (S5) identical, 0.344 / 0.300 / 0.328
  independent and 0.640 / 0.648 / 0.612 clustered; (S7) 0.256 / 0.244 / 0.260 and 0.570 / 0.588 /
  0.568. *CARRIED suites:* (S1) 0.262 / 0.308 / 0.300 and 0.600 / 0.600 / 0.596; (S7) 0.152 / 0.170 /
  0.152 and 0.474 / 0.484 / 0.476.
- *Median nights quarantined, among quarantined worlds:* (S0) 523 to 608; (S1) 1; (S5) and (S7) 28.
- *Lift share within 120 nights:* (S1) 1.0 repaired and unrepaired, every arm; (S5) equals (S7).

### What the results say

1. **The pre-registered consequence of I2 failing is taken as written:** the 28-run exit is restated
   in the ask as an **EXPIRY, not evidence of repair**, and W = 28 is flagged as unsupported as
   evidence. For a checker whose false alarms come in bursts, a repaired and an unrepaired suite leave
   quarantine at the same rate (differences of -0.008 to 0.012). For an independent checker the window
   does read repair (0.14 to 0.18). Our record clusters (PRODUCTIVE: 16 in one night; four of six
   checkers had two or more alarms on one night, 1.1), so for our checkers the honest description is
   an expiry. Gruber (2.1, the other way) is borne out. What the exit still does is what the
   literature and CL-270 asked of it: a quarantine that ends.
2. **I1 holds, so decision 2 of step 3 stands:** looking at promotion on the phase boundary lowers
   false promotions against nightly looks on every seed and arm, by 0.04 to 0.09 for new suites and
   0.11 to 0.15 for carried suites. It is a reduction, not a cure.
3. **The I7 finding that bears on everything: once ANY rule steps, H12's gate promotes detectors whose
   true rate is above the floor in a quarter to three fifths of new-suite worlds.** This is A14's STEP 4
   RESULTS 2 measured under the stepping rules, and it is the H12 statistic, not the boundary (Break
   S7-4; (S6)). It does not reach our six suites (I5: 0 nights at RED_TRIGGER on the record; each is at
   least 740 runs from eligibility). It would reach a checker enrolled later with a clean start, which
   is the case `NOT_ELIGIBLE_FOR_RED` was built to stop and is why R-CL914-2 recommends keeping it.
4. **I4 and I5 hold on the live record:** the clean-run count is derivable from the two ledgers, exactly
   and repeatably, and (S7) changes nothing a loop reads on any night of the record.

### Scenarios the research covered, checked against the gate

Covered: repeated looks at a fixed criterion (I1, I7: nightly against a pre-set schedule); a clean
streak as weak evidence of repair (I2, both arms); an absorbing stand-down (S0's median 523 to 608
nights against 28); immediate demotion with delayed promotion (the (S7) wrapper; I6). Not covered, as
pre-registered: whether a lifted quarantine changes what anyone does; H12's statistic itself; a
checker whose rate drifts slowly.

### The ask as it now stands (for amos-assistant; built PROVISIONAL, see section 7)

**R-CL914-1.** What is a boundary for a nightly suite?

- **(S7), recommended:** every night, once, for demotion and for leaving quarantine; the first night
  of a new phase (`phase_calendar`) for promotion. Quarantine ends after 28 clean runs since the last
  false alarm with recall 1.0, counted from the ledgers. **The 28-run exit is an EXPIRY, not evidence
  of repair** for a checker whose alarms cluster (I2 failed in that arm); W = 28 is CL-270's window
  reused, PROVISIONAL. Break-test: steps 1 and 1 again on the live record; gate af0a8dfb FAIL on I2
  clustered only, with the pre-registered consequence taken; three plants RED.
- **(S0):** never step. Safest for the loops; leaves R-7's "until" false and four quarantines (median
  523 to 608 simulated nights) without end.
- **(S1):** nightly as shipped. Quarantine becomes a one-night penalty (median 1 night).
- **(S5):** as (S7), promotion looked at nightly: more false promotions on every seed and arm (I1).

**R-CL914-2.** Does ruling R-CL914-1 also empty `NOT_ELIGIBLE_FOR_RED` (ARCHITECTURE, DOUBLE_LOOP)?
Recommended **keep the bar**: under (S7) both are at least 740 runs from eligibility, so lifting it gains
nothing for two years, and result 3 shows what the gate admits on a clean stretch.

**Raised, not decided:** H12's 60-run point-rate gate admits over-floor detectors in 0.24 to 0.65 of
new-suite worlds under any stepping rule (result 3). A bound valid under repeated looks ((S6)) is a
change to H12's settled working and goes by its own row.

## Reconciliation (code, vault, research)

- **Code** (what runs): the step exists (`step_at_boundary`) and nothing calls it; four suites sit in
  a quarantine whose exit conditions they meet.
- **Vault and ledger** (what was ruled): R-7 rules the board inert *until* a suite earns RED; CL-270
  ruled an absorbing stand-down a defect elsewhere in the estate; the CL-914 row asks what a boundary
  is. The disagreement with the code is an UNBUILT INTENT (the step was written and never wired), not a
  stale document.
- **Research** (what is known): no source gives a boundary or a re-admission length; the A sources
  agree that a fixed criterion looked at repeatedly inflates false passes; a clean streak is weak
  evidence of repair. The one place the research overturns an assumption is the shipped repair path's
  *"recall re-measured at 1.0"*: recall is re-measured at 1.0 every night by the drill, so as a repair
  test it is always passed and tests nothing.

**Simulation leg:** scripts/mc_cl914_ladder_step.py

**Agreement:** the three legs agree that the ladder must step (code: unbuilt intent; vault: R-7 and
CL-270; research: an absorbing quarantine erodes detection) and that promotion should be looked at on
a pre-set schedule (research A; gate I1). They DISAGREE on what the exit means: the vault's precedent
(CL-270) treats a clean window as enough to re-open, and the research (Gruber) and our own gate (I2
clustered) say a clean window does not tell repair from quiet for a checker whose alarms cluster. The
build takes the exit as an expiry and says so; it does not claim the window reads repair.

## 7. BUILT PROVISIONAL — (S7), as the results restate it (session A8, 2026-12-02)

*Dated note, 2026-12-02 (session A8, on amos-assistant's word under addendum 1551):* this section
builds on the results of section 6, which answer the pre-registration committed at e8424bd1 ("5. Step
4a — pre-registration"), in the order pre-registration e8424bd1, gate alone af0a8dfb, results
44c45e08. `tools/ask_readiness.py` reads this section's heading as the newest results, and its text
named no pre-registration commit (C1). This note supplies it. No figure, bar, verdict or build is
changed.

**Authority.** No ruling yet: R-CL914-1 and R-CL914-2 go to amos-assistant with this note as their
break-test. Built PROVISIONAL under Hussain's batch word of 2026-12-02 ("all 14 with the four research
ones built provisionally"), claim taken with `--provisional` on this note (READY at 44c45e08).

**What was built.**

- `adaptive_apex/health/authority.py`: `QUARANTINE_EXPIRY_RUNS = 28` with `QUARANTINE_EXPIRY_BASIS`
  (PROVISIONAL, CL-270's window reused, an expiry not evidence of repair); `SuiteRecord.clean_runs`
  (kept by `record_run` and `record_false_alarm` once known; None never lifts) and
  `SuiteRecord.stepped_on`; `SuiteRecord.step_night(run_on)`, the nightly's one step: demotion and the
  quarantine expiry every night, promotion only when `phase_calendar.is_boundary(run_on, stepped_on)`,
  one move a night, nothing on a second call for the same night. `step_at_boundary` is unchanged.
- `adaptive_apex/health/false_alarms.py`: `carried_record` now replays the clean-run count too;
  `seed_clean_runs` derives the count from the two ledgers for a drilled suite that has none (the
  night this ships, a lost ladder file, a new suite); `step_ladder` steps every drilled suite once;
  `apply_to_ladder` (the nightly's step 1) seeds, charges tonight's runs as before, then steps. No
  edit to `scripts/run_health_checker.py`: the authority gate already reads the ladder after
  `apply_to_ladder`.
- `NOT_ELIGIBLE_FOR_RED` untouched (R-CL914-2).

**Plants.** `tests/test_cl914_ladder_step.py`, 16 tests, every one FAILED on HEAD 3c84a2f0 before the
build (the API did not exist) and passes after. RED plants: the quarantine expires at 28; one step a
night on a boundary; promotion waits for the boundary; a missed first night still finds it; demotion
is immediate; the count is derived from the ledgers. GREEN twins on the same paths: one run short
holds; a first-ever step is no boundary; a barred suite is never promoted; an unknown count never
lifts; a recent false alarm keeps it quarantined. And the pre-registered equivalence: the built
`step_night` and the gate's (S7) wrapper give the same rung on 60 random 400-night sequences.

**The shipped path, measured** (derived from data: a COPY of the live `authority_ladder.json`,
`harness_ledger.jsonl` and `false_alarms.jsonl`, 2026-12-02 ~18:40Z; `apply_to_ladder` run for three
nights with every drill at 1.0 and no new false alarm). Seeded counts after night 1: ALIVE 14,
ARCHITECTURE 49, CORRECT 3, DOUBLE_LOOP 27, GROUNDED 16, PRODUCTIVE 6, which is the gate's I4 figures
plus one clean run, so the build and the gate agree on the live record. Nothing moves on 12-03; on
12-04 `double_loop.reask` leaves QUARANTINED for AMBER_ONLY (28 clean runs), and as a barred suite its
RED stays AMBER. No suite is promoted. **Limit:** the standing nightly runs from a release (CL-244),
so this reaches the live ladder only when a release built from a commit carrying it is adopted.

**What the mechanism does that the check does not require (R3).** The row asks for a boundary. The
build also keeps the count across a lost ladder file (re-derived, never restarted), reads the phase
boundary against the suite's own last step so a missed night cannot skip a quarter, and refuses a
second move on a re-run night. None is in the row; each is a break of step 1 again.

**On the raised H12 finding, routed (R4 step 2) before it is called a defect.** `authority.py`'s own
docstring accepts it by design: *"1/370 cannot be CERTIFIED from a short history. Authority therefore
requires zero false alarms over >= MIN_RUNS_FOR_RED recorded runs (the observable), while the floor
governs REVOCATION as history accumulates."* A suite promoted on a clean stretch is demoted the night
its first false alarm puts the rate over the floor, which `step_night` does every night. So the gate's
"false promotions" are the documented price of that design, not a defect this note may log. What the
design does not state is how many freezes a wrongly promoted suite may cause before its first false
alarm revokes it. That is left as a question for the hand-off, with no fault row.

### Grade index of step 2's sources (one row each; the full rows, quotes and scope are in 2.1 and 2.2)

*Dated addition, 2026-12-02 (session A8):* step 2's tables put a note inside the grade cell ("A
(peer-reviewed review ...)"), which `tools/r24_conformance.py` does not read as a grade. This index
restates each grade bare; no grade, quote or finding changes.

| Grade | Source | Section |
|---|---|---|
| A | Rasheed, Tahir, Dietrich, Hashemi, Zhang, multivocal review of test flakiness (arXiv 2212.00908) | 2.1 |
| A | Gruber, Lukasczyk, Kroiß, Fraser, flaky tests in Python, ICST 2021 (single study; the other way) | 2.1 |
| A | NIST/SEMATECH e-Handbook 6.3.2 | 2.1 |
| B | Fowler, "Eradicating Non-Determinism in Tests" (Thoughtworks, consultancy) | 2.1 |
| B | Fowler, "CircuitBreaker" (Thoughtworks, consultancy) | 2.1 |
| B | OPC UA Part 9, 5.8.17.1 (OPC Foundation, membership and certification) | 2.1 |
| B | Ignition 7.9 shelving docs (Inductive Automation, SCADA vendor) | 2.1 |
| A | Johari, Pekelis, Walsh, "Always Valid Inference" | 2.2 |
| A | Howard, Ramdas, McAuliffe, Sekhon, confidence sequences | 2.2 |
| A | Ramdas, Grünwald, Vovk, Shafer, safe anytime-valid inference | 2.2 |
| B | Deng, Lu, Chen, optional stopping in Bayesian testing (Microsoft staff; the other way) | 2.2 |

### Break test F245-AUTHORITY-LADDER-NEVER-STEPS#1
*Registered 2026-12-02 after the build (prescribed late: the seven drill-14 items were run in steps 1, 1 again and 4 before the build, and this section maps them to the lens).*
- attack the check's own claim :: `scripts/mc_cl914_ladder_step.py` I2 (results 44c45e08): the 28-run exit does not tell repair from quiet for a clustered checker, so the exit is restated as an expiry
- include files I did not write :: `tests/test_health_authority_and_cadence.py`, `tests/test_cl114_1_enrolment.py` and the loop census in the focused set, 138 collected, 138 passed (fce3c8e1)
- vary the world size :: NOT PERFORMED (2,000 worlds a seed on three seeds; the size was not varied)
- try the obvious fix and show it is wrong :: (S1), calling `step_at_boundary` nightly: section 1.2 (quarantine 1 to 5 nights on the record) and gate (S1) median 1 night quarantined (44c45e08)
- run it where I did not write the tests :: the shipped path on a copy of the live `data/health` stores, section 7 (fce3c8e1); live lane 1 collected, 1 passed (sealed snapshot 90a98c825cb1)
- reproduce on the unchanged code first :: `tests/test_cl914_ladder_step.py` 16 of 16 FAILED on HEAD 3c84a2f0 before the build
- walk it on the AST, not on a string :: NOT PERFORMED (no string or AST check is part of this build)
