# R-CL743: close CL-693 on its first read, or schedule a second read at a stated power?

Session A4, worktree wt-A4, 2026-11-17. Cluster F173-CUTOVER-MEASUREMENT, row CL-743. Hussain sent
R-CL693-1 back on 2026-11-16 ("send all the thin ones back so they go through the four step
method"). The method, as he set it on 2026-11-14 for CL-718, is:
1. break-test each option on its own;
2. research at the breaks;
3. refine;
4. only then run a pre-registered simulation of the refined set.

Sections 1 to 4 below were committed BEFORE the simulation was run. Section 5 is appended after it.

## Route (R4)

**The claim.** Vault `05-build/open-items.md`, CL-743: *"R-CL693-1 (...) was break-tested on the
read, not on the closure, and the read could detect only changes of 19 to 27 points with M1 resting
on 3 closes"*. Step 2, the source's own text, confirms it: `research/R-F171-before-after-prereg.md`
§11.5 tests the READ (reused holdout, hindsight labels, and so on). No item tests the decision to
close. §11.4's *"Against:"* paragraph names M1's three closes and the behavioural measures' power,
then closes anyway. The claim survives: the closure decision was never break-tested.

## Differential

1. **The closure was right and only its record was thin.** If so, a break-test of "close now" finds
   nothing a second read would repair.
2. **The closure forgoes an answer that a second read could give.** If so, a break-test of "second
   read" shows it reaching material power on the behavioural measures.

The two are separated by what a second read can reach at the sample that will exist (measured
below) under the shipped rule (`scripts/measure_cutover.py` `compare`).

## Gap (R3)

The record lacks a tested basis for closing a measurement whose behavioural half was underpowered.
What happens today without one: CL-693 stands closed. §11.3's own text is careful (*"A change
smaller than about 19 to 27 points (...) is invisible to this sample"*), but a reader of R-CL693-1
alone takes "no detectable change" as "no change". That is R4 clause (c)'s defect in another
setting: an unmeasured value read as a measurement.

## Classification

A governance choice about one measurement. No money, venue, universe or compliance. No §51 or
§46.3 amendment, and no append-only rewrite. One a-priori number is proposed: the harm margin in
§3, R3 below. It is not in any decision path of the trading system, and it goes to Hussain inside
the ask as a ruling, so it is not self-resolved.

## Pre-mortem

Assume the chosen option failed within a month. Why?
- **We close and harm was real.** The split dropped a rule that sessions then skip, a fault follows,
  and the record said "no change".
- **We schedule a second read.** It costs a session, reads the same confounded window again, finds
  nothing that a margin could support, and the question stays open for ever.
- **We read twice and call harm on noise:** two looks at an uncorrected 5%.

## Own measurement (measured on this tree, 2026-11-17)

`scripts/measure_cutover.py --on 2026-11-17` was run into a scratch file and **only the counts were
read**. No verdict was looked at, so the after window is not re-scored.
- **After window:** 78 builder sessions since the landing (2026-11-13T10:17Z), about 19 a day.
- **Before window:** 66 sessions (fixed). Placebo early window: 46 sessions (fixed).
- **M1** (close passed first time): 7 after-window closes so far, against 43 before.

**Projection** (derived from data, the 4-day pace): about 270 after sessions by 2026-11-27, and about
25 M1 closes. The close queue lags the sessions, so M1's projection is the weaker of the two.

**Arithmetic, derived from data:** the smallest detectable change in a skip rate under the reader's
own `MDE_Z = 2.80` at the measured 36% base rate (`never ran handoff_check.py`, §11.1):
- at the first read's 42 after sessions: **26 points**;
- now, at 78 sessions: **22 points**;
- at 270 sessions: **18 points**;
- with infinitely many after sessions: **16 points**.

The before window's 66 sessions cap it. **No second read can get below about 16 points on this
design.**

## 1. Break-test each option ALONE

**O1. Close now on the first read (R-CL693-1 as written).**
- *Breaks on the reading of absence.* "No detectable change" at a 19 to 27 point detection limit is
  read as no change (R4 (c); Altman and Bland 1995, below). A harm of 15 points is a third more
  sessions skipping `handoff_check.py`, and it is invisible.
- *Breaks on M1.* Three closes is not a read of "do sessions close better", which is the measure
  closest to the question F171 asked.
- *Holds on tokens.* First-call prompt -38% is uncensored, and the per-call diagnostic agrees. A
  second read adds nothing there.

**O2. A second read of the same comparison at a later date, with the same rule.**
- *Breaks on multiplicity.* Two looks at an uncorrected 5% per look give about 8% false "MOVED" per
  measure. Across 14 measures, a chance MOVED becomes likely (the peeking problem below).
- *Breaks on the cap.* The before window is fixed, so power on skip rates rises only from 26 to
  about 18 points (measured above). The read buys little.
- *Breaks on drift.* The after window keeps absorbing new governance tools: the dispatcher,
  checklists and role registry landed 11-12 to 17. Any difference grows less attributable to the
  split with each day (§4's confounds compound).
- *Breaks on the placebo.* D2 and D3 show the placebo reads a change in how sessions were used. A
  second read inherits that.

## 2. Research at the breaks (graded)

| Grade | Source | At which break | What it says |
|---|---|---|---|
| A | Altman and Bland, "Absence of evidence is not evidence of absence", BMJ 1995 | O1, reading of absence | a non-significant difference must be reported with its interval and never as "no difference" |
| A | Schuirmann 1987 (two one-sided tests); Lakens, "Equivalence tests", Social Psychological and Personality Science 2017 | O1, reading of absence | to claim "no meaningful change", pre-state a margin and show the interval lies inside it; otherwise the result is inconclusive |
| A | Pocock, Biometrika 1977; O'Brien and Fleming, Biometrics 1979; Lan and DeMets, Biometrika 1983 | O2, multiplicity | repeated looks need a pre-planned error-spending boundary; an unplanned second look at the nominal level inflates the error rate |
| B | Johari, Pekelis and Walsh, "Peeking at A/B tests", KDD 2017 | O2, multiplicity | measured inflation of false positives from continuous monitoring. Sells: Optimizely's experimentation platform |
| A | Wagner et al., "Segmented regression analysis of interrupted time series", J Clin Pharm Ther 2002 | O2, drift | a before/after comparison with no control is confounded by anything that lands at the same time; a time series with its trend separates some of it, and only a control group separates all of it |
| A | Gelman and Loken, "The garden of forking paths", American Scientist 2014 | **argues the other way, against O2** | each extra analysis choice made after seeing data multiplies the ways to find something; the honest act may be to stop reading |

These sources are cited from the published literature as known to this session. **They were not
re-read in this session**, and this is said so that a reader can weigh them.

**Patterns from other fields at the breaks.**
- *Clinical trials (non-inferiority).* When a new treatment is adopted for convenience (here, fewer
  tokens), the question is not "is it different" but "is it not WORSE by more than a margin". The
  margin is fixed before the data (ICH E9; Lakens 2017). That is the question F164 actually needs:
  the split was ruled for cost, so what must be shown is no material harm.
- *Software release engineering.* A canary is judged against a pre-stated guardrail (a margin) and
  then either promoted or rolled back. It is not watched until something moves.

## 3. Refine

- **R1. Close now, honest.** Close the token question, which is ANSWERED. Close the behavioural
  question as UNANSWERED AT THIS POWER, recording each measure's smallest detectable change and
  never "no change". Keep the reopen triggers of §11.4: a fault whose route names a rule carried
  only off-core, or section 6 commissioned. Cost: none.
- **R2. A naive second read** at 2026-11-27, same rule, either look MOVED reads as harm. Kept
  only as the comparator the simulation must beat.
- **R3. One final NON-INFERIORITY read, pre-registered now.**
  - *What is read:* the four M2 skip rates (and M1 if it reaches 20 closes), once, at 2026-11-27,
    with harm margin **delta = 15 points** (chosen a priori: 15 points is the smallest harm the
    design could approach at all, given the 16-point floor measured above, and it is a third more
    sessions skipping a gate step; it is Hussain's to rule).
  - *Verdicts:* "not worse by more than 15" if the one-sided 95% upper bound of after minus before
    is below 15 points; "harm" if the shipped rule reads MOVED in the worse direction with the
    look-2 interval widened to 99% (an O'Brien-Fleming-like spend for a second look);
    "inconclusive" otherwise.
  - *Then:* the row closes whatever the result. An inconclusive read recommends section 6's
    same-build replay rather than a third look.

## 4. The simulation, PRE-REGISTERED (this section was committed before the run)

**Script:** `scripts/mc_cl743_second_read.py`. It uses the shipped `measure_cutover.compare`
(section 3's rule: the bootstrap interval excludes zero AND |diff| > |placebo|) for the first read
and for R2.

**One world:**
- Before: 66 sessions, Bernoulli at p = 0.36 (the measured `handoff_check.py` skip rate).
- Placebo: a 46-session early window drawn at the same p, with the placebo difference computed as
  the reader does.
- After: Bernoulli at p + Delta, read at n1 = 42 (the first read) and n2.
- Delta is in {0, +10, +15, +25} points (positive = worse). n2 is in {78, 150, 270}.
- 300 worlds per cell. Seeds 743 (fixed) and 20261117 (fresh). Bootstrap resamples cut from 2,000 to
  400 for run time; this is stated as a departure from the shipped constant, and it affects only the
  interval's tail precision.

**Scored per policy:**
- (a) false "harm" at Delta = 0;
- (b) "harm" found at Delta = 15 and 25;
- (c) **WRONG REASSURANCE**: reading "no change" (R1, R2) or "not worse by more than 15" (R3) when
  Delta >= 15;
- (d) useful reassurance at Delta = 0 (R3's "not worse").

For R1, the first read alone is scored, as the record would be read: a non-MOVED counts as "no change".

**The decision rule, fixed before the run:**
1. **R3 is recommended over R1** only if, at the projected n2 = 270, all three hold:
   - R3's false harm at Delta = 0 is at most 10%;
   - its wrong reassurance at Delta = 15 is at most 10%;
   - its useful reassurance at Delta = 0 is at least 50%.

   Otherwise **R1 is recommended**, and a second read is not worth its cost.
2. **R2 is recommended only if** it beats R3 on (b) at Delta = 15 with (a) at most 10%.
3. **Whatever is recommended,** the record must not say "no change" for a measure unless R3's
   non-inferiority holds for it. Otherwise it says "unanswered at this power".
4. **If the simulation shows the first read's real false-reassurance rate (R1, (c) at Delta = 15)
   above 50%,** that is reported as the finding that R-CL693-1's wording was wrong, whatever is
   recommended.

**Agreement:** to be written after the run (section 5).

## 5. The simulation's result (appended 2026-11-17, after the run; sections 1 to 4 unchanged)

**Runs** (`scripts/mc_cl743_second_read.py`, record `artifacts/mc_cl743_second_read/run_2026-11-17.json`):
- fixed seed 743: GREEN;
- fresh seed 20261117: GREEN;
- plant `--plant-no-margin`: RED. Without its margin, R3's wrong reassurance at Delta = 15 is 0.57 to 0.77.

**At the projected n2 = 270 (seed 743, with the fresh seed in brackets):**

| Policy | False harm, Delta 0 | Harm found, Delta 15 | Harm found, Delta 25 | Wrong reassurance, Delta 15 | Useful reassurance, Delta 0 |
|---|---|---|---|---|---|
| R1 close now (first read) | 0.027 (0.017) | 0.357 (0.337) | 0.700 (0.757) | **0.643 (0.663)** | 0.943 (0.940) |
| R2 naive second read | 0.033 (0.033) | **0.637 (0.647)** | 0.917 (0.950) | 0.363 (0.353) | 0.933 (0.920) |
| R3 non-inferiority read | 0.027 (0.020) | 0.517 (0.467) | 0.873 (0.900) | **0.030 (0.043)** | 0.717 (0.737) |

**Read against the rule committed in section 4:**
- **Rule 1 holds, so R3 is preferred over R1.** R3's false harm is 0.027 (at most 0.10), its wrong
  reassurance at Delta 15 is 0.030 (at most 0.10), and its useful reassurance is 0.717 (at least 0.50).
- **Rule 2 also holds.** R2 finds a 15-point harm more often than R3 does (0.637 against 0.517) with
  false harm of 0.033. **So, as written, rule 2 recommends R2 for detecting harm.**
- **Rule 3** forbids "no change" without R3's non-inferiority. R2's own reassurance is wrong 36% of
  the time at Delta 15, so R2 cannot supply the "no change".
- **Taken together, the committed rules recommend one final read on 2026-11-27 that is judged two
  ways:**
  - *harm:* the shipped rule at either look (R2's arm);
  - *"not worse by more than 15 points":* R3's one-sided bound (R3's arm);
  - *otherwise:* "unanswered at this power".

  This combination is what rules 2 and 3 jointly require. **It was not itself a pre-registered
  option, and it is labelled so.** Its false harm is R2's 0.033 per measure. Across the four M2
  measures that is about 13% that at least one reads harm by chance (not simulated; derived as
  1 - 0.967^4). The read reports it with the same "not corrected" wording section 3 of R-F171 uses.
- **Rule 4 is triggered.** R1's real wrong-reassurance rate at a 15-point harm is 0.64 to 0.69, above
  0.50. **R-CL693-1's "no detectable change" would have reassured wrongly about two times in three
  had a 15-point harm been real.** That is the finding that its wording was wrong, whatever is ruled.
- **Not covered by the simulation, and named here.** The worlds hold confounds still: no drift, no
  new tools landing. The real after window has drift (section 1, O2), which biases a later read in an
  unknown direction. The simulation scores the statistics only, not attribution. Section 6 of
  R-F171 (the same-build replay) remains the only test of cause.

**Agreement:**
- **Where the legs agree:** the A sources (Altman and Bland; Schuirmann and Lakens), the simulation
  and our own counts agree on four things:
  - the first read's "no detectable change" is not evidence of no harm (R1 is wrong two times in
    three at a 15-point harm);
  - a pre-stated margin is what makes reassurance honest (R3 is wrong 3 to 4% of the time);
  - the fixed 66-session before window floors any read at about 16 points;
  - a 15-point margin is the tightest this design can support.
- **Where they disagree:**
  - Gelman and Loken argue that the honest act may be to stop reading. The simulation says one
    pre-registered final look, with its error stated, finds a 15-point harm about two times in
    three that a closure would miss.
  - Drift, which the A source on interrupted time series raises, is not in the simulation at all.
  - The committed rules chose a combination (R2's harm arm with R3's reassurance arm) that was not
    one of the three options. That is said, not hidden.

## Reconciliation (appended 2026-11-17, same session)

- **Code (what runs):** `scripts/measure_cutover.py` scores "MOVED" or "NO DETECTABLE CHANGE" and
  records `smallest_detectable` beside each verdict. It never says "no change". The reader was honest.
- **Vault and ledger (what was ruled and intended):** R-CL693-1, PROVISIONAL, closes on the first
  read. CL-743 says that closure was tested on the read and not on the decision.
- **Research (what is known):** absence of evidence is not evidence of absence, and a pre-stated
  margin is required to claim no harm.
- **Why they disagree:** an unbuilt intent. The reader's `smallest_detectable` was built to carry
  the power, but the closure text read past it, and no option with a margin was ever on the table. The
  reconciled picture is R-CL693-1's wording corrected, plus one final read with the margin,
  Hussain's to rule.
