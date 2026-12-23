# R-CL1633 — what budget does each health-nightly step carry? (F275-NIGHTLY-STEP-BUDGET)

Session A9, worktree wt-A9, 2026-12-23.


Register row CL-1633 (vault
`05-build/open-items.md`), cluster F275-NIGHTLY-STEP-BUDGET, handed to A9 by
amos-assistant on 2026-12-23. The ruling this note prepares is **R-CL1633-1**:
a budget is a new number in a decision path (FIX_DRILL step 6), so it is
Hussain's, and this note is its four steps. It continues R-CL1029-1 (research
`research/R-CL1029-nightly-step-times.md`, "RULINGS" and the dated section of
2026-12-23), whose precondition, at least 7 stamped nights, is met: 17 exist.

**The question.** The nightly's steps are stamped (CL-1029) and the night is
held only by the whole-run PT3H bound (CL-434 (A), Hussain's act; CL-726 ends
the run at it). Should any step carry a budget of its own, and if so which,
derived from what, and does it ALARM or STOP?

**The data.** Derived from data: the live `data/health/runner.log`, its
`phase: nightly` lines snapshotted at
`research/data/R-CL1633/runner_log_phase_lines_2026-12-23.txt` (1,854 lines,
2026-12-23 ~21:05Z), and the reader's output already committed at
`research/data/R-CL1029/nightly_phases_2026-12-23.txt`. 17 stamped nights,
2026-12-04 to 2026-12-23, all FINISHED, none cut. Scripts:
`research/data/R-CL1633/step1_break.py` and `step1_margin.py`, deterministic
(no clock, no randomness).

## 1. Step 1 — break EVERY option alone, on our stores

**What the record says first** (`step1_margin.py`):

- 6za (`assignment_health.assignments_receipts`) is step 40 of 56. After it run
  16 steps: 6zg to 6zm2, then 7, 8, 9, **9-page** (the page) and 10. A cut
  inside 6za, as on 2026-12-01, loses all of them.
- Night length 3797 to 7516 s (median 4992); the tightest night (12-23) left
  3284 s of PT3H's 10800.
- Before 6za: median 734 s, max 1263. 6za: median 3885, max 5049. After 6za:
  median 401, max 1204.
- **New against the 2026-12-23 dated section:** Spearman rank correlation with
  night order is 0.37 for the whole night, **0.23 for 6za, and 0.76 for the
  rest of the night**. The part that is trending is NOT 6za; it is the other 55
  steps together (before 6za: 516 to 734 s in the first week, 1222 to 1263 s on
  the last two nights; after: 307 to 1204 s). OLS slope of night length: 72.1
  s/day, at which the median night reaches PT3H in about 81 days. Chosen as a
  reading, not a forecast: n = 17.

**The options**, each broken alone. Leave-one-out over the 17 nights (each
night tested against limits built from the other 16); "false alarm" means a
fire on a finished, uncut night. Plants: one step grown by a factor on one
night, and contention planted as every step x1.4 (H2 of R-CL1029).

**A. No per-step budget (today).** PT3H is the only stop; the receipt reads
growth after the fact.
- Never fires falsely (0/17). Catches nothing before a cut.
- **Breaks:** the cut lands wherever the run is. 6za holds 78% of the night, so
  the likeliest cut is inside 6za, losing the 16 steps after it, among them
  9-page. That is the 2026-12-01 night, measured (R-CL1029 Route step 1). With
  the rest of the night rising (rho 0.76), the margin is shrinking with nothing
  that notices before the bound.

**B. A per-step alarm from each step's own spread** (median + 3 x 1.4826 x
MAD, floor 60 s; the control-chart shape).
- False alarms on **4 of 17** healthy nights (10 step-fires: 7, 6g, 6n, 6r,
  6v, 8, 6j, 6zj).
- Planted contention: fires on **8 of 17** nights where no step grew.
- Detects 6za x1.3 on 4/17, x1.6 on 8/17; a small step x3 to x10 on 16-17/17.
- **Breaks:** it is most sensitive where it does not matter (step 8 x3 is +600
  s against a 3284 s margin) and least where it does (6za). Its spread follows
  the night (H2), so it fires on contention. With 55 steps at once the
  per-night false-alarm rate compounds.

**B'. A per-step alarm at 1.5 x the step's own maximum.**
- False alarms on 4/17 (5 fires). Detects 6za x1.6 on 3/17 and step 8 x3 on
  2/17. Contention 4/17.
- **Breaks:** fewer fires than B but blind to the one step that holds the
  night, and still fires on small steps.

**B as a STOP** (skip a step at its budget). **Breaks outright:** each of B's
10 healthy fires would have dropped a receipt to save seconds that never
threatened the night (largest: step 8, 858 s on 12-23, against 3284 s left).

**C. A 6za-only alarm from its own spread.**
- 0/17 false alarms. Detects 6za x1.6 on 8/17, x1.3 on 4/17.
- **Breaks:** it watches the step that is NOT trending. The rise is in the rest
  of the night (rho 0.76), which C never reads. A night lost to the rest
  growing is invisible to it.

**D. A share-normalised alarm** (each step's share of its own night against
its spread, steps with median >= 60 s), meant to cancel contention.
- False alarms on **5/17** (8 fires). Contention 5/17. **Detects 6za x1.6 on
  0/17**: a step that is most of the night cannot move its own share far.
- **Breaks:** the normalisation removes exactly the signal that matters.

**E. A cap on 6za derived from the MARGIN, not its spread** (cut-and-continue):
6za may run until `LIMIT - elapsed - reserve_for_the_tail`, then stops
checking further clusters, says which it did not reach, and the night runs on
to 9-page and 10. The same shape as B7's `forward_separation.nightly_budget`
(capped by what the run has left less `LIMIT_RESERVE_S`), which is reused, not
duplicated.
- On the record: room for 6za at the tightest night is 10800 - 1263 - 1204 =
  8333 s against its max 5049. **0/17 fires.** It changes no healthy night.
- **Breaks:** (i) 6za's loop must stop at a cluster boundary: `assess` in
  `adaptive_apex/health/assignment_health.py` calls `verify_f` per cluster, so
  a boundary exists, but one cluster's pytest run is not interruptible, so the
  cap is soft by up to one cluster (9.8 to 18.4 s per cluster on the record).
  (ii) If 6za is persistently capped, the same clusters go unchecked every
  night unless the walk rotates (B7 walks stalest-first for this reason).
  (iii) The reserve for the tail is itself a new number; the tail's max is
  1204 s and rising. (iv) E alone says nothing to a human until it fires.

**F. A night-margin warning** (an alarm, no stop): the receipt goes AMBER when
the last stamped night used more than a fraction of PT3H, or its trend projects
the bound inside a horizon.
- At 75% of PT3H (8100 s): **0/17** on the record (max 7516 s = 70%).
- **Breaks:** (i) it names the night, not the step; the reader's existing
  "longest steps" and "grew most" lines must carry the why. (ii) A contention
  night trips it as readily as growth, but here that is not a false alarm: the
  margin is the thing at risk either way. (iii) The fraction is a new number.
  (iv) A trend on n = 17 is noise-led; a projection fires on one slow night.

**What step 1 leaves standing:** A breaks on the cut's landing place, B, B', C
and D each break on our own nights (false alarms or blindness to the trending
part). E and F each survive the record with 0/17 fires, and each has a
weakness the other covers: E protects the tail without telling anyone, F tells
without protecting.

## 2. Step 2 — the sources, fetched, quoted from FULL TEXT, and graded

Fetched 2026-12-23 ~21:15Z, each read in full (HTTP 200) by a fetch leg of
this session. Quotes are verbatim. Sources #5 and #6 were fetched for
R-CL1029 on 2026-12-02 and are carried from that note's table, not re-read.

| # | Source | Grade | Quoted, verbatim | Bears on |
|---|---|---|---|---|
| 1 | Ewaschuk (ed. Beyer), "Monitoring Distributed Systems", *Site Reliability Engineering*, O'Reilly, 2017, https://sre.google/sre-book/monitoring-distributed-systems/ | B (Google, selling cloud services and its SRE practice) | "it's better to spend much more effort on catching symptoms than causes; when it comes to causes, only worry about very definite, very imminent causes." · "Every page should be actionable." · "When pages occur too frequently, employees second-guess, skim, or even ignore incoming alerts" · "The rules that catch real incidents most often should be as simple, predictable, and reliable as possible." · on saturation: "It looks like your database will fill its hard drive in 4 hours." | the night's margin is the symptom, a step's time a cause: F over B; one simple rule over 55 |
| 2 | Thurgood et al., "Alerting on SLOs", *The Site Reliability Workbook*, O'Reilly, 2018, https://sre.google/workbook/alerting-on-slos/ | B (Google, as #1) | precision: "The proportion of events detected that were significant." · of a raw short-window threshold: "Precision is low: The alert fires on many events that do not threaten the SLO." · "Burn rate is how fast, relative to the SLO, the service consumes the error budget." · "Your goal is to be notified for a significant event: an event that consumes a large fraction of the error budget." · "In most cases, we believe that the multiwindow, multi-burn-rate alerting technique is the most appropriate approach to defending your application's SLOs." | alarm on consumption of the PT3H budget (F), not on each step's raw time (B) |
| 3 | NIST/SEMATECH e-Handbook of Statistical Methods, 6.3.1 "What are Control Charts?" and 6.3.2 "What are Variables Control Charts?", https://www.itl.nist.gov/div898/handbook/pmc/section3/pmc31.htm and pmc32.htm | A for the method (Shewhart charts, replicated over decades; the handbook is a secondary statement of it, by a body that sells nothing) | "When k is set to 3, we speak of 3-sigma control charts." · "We know that, for a normal distribution, the probability of encountering a point outside ±3σ is 0.3%." · "you will have 'false alarms' every 371 points on the average" · limits from "a sequence of not less than twenty five samples of size four that are in control" · "Adding the WECO rules increases the frequency of false alarms to about once in every 91.75 points, on the average" (citing Champ and Woodall 1987) | **ARGUES THE OTHER WAY**: per-step limits from each step's own in-control spread (option B) are the textbook method. It also states its own conditions, which our record does not meet: 17 nights, not 25 samples of four; a skewed step-time distribution; and more rules raise the false-alarm rate |
| 4 | Brooker, "Timeouts, retries, and backoff with jitter", AWS Builders' Library, 2019, https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/ (carried from R-CL1029 #1) | B (AWS, selling cloud services) | "start with the latency metrics of the downstream service" · pick "an acceptable rate of false timeouts" | a stop is derived from measured history, with its false-stop rate stated |
| 5 | Pei, Sohn, Habchi, Papadakis, arXiv 2305.08592, 2023 (carried from R-CL1029 #8) | C (preprint, peer review not checked) | "it is challenging to choose a proper timeout" | **AGAINST** any stop set from little data: false failures are then widened by hand |
| 6 | Our own 17 stamped nights (step 1) | D (our own measurement; worth pre-registering, done in step 4) | — | worth pre-registering: what each option would have done on resampled and planted nights |

**By grade** (the form `tools/r24_conformance.py` reads):

| Scale | Rows | Seller named |
|---|---|---|
| A | #3 | none (NIST, a standards body) |
| B | #1, #2, #4 | Google (#1, #2) and AWS (#4), each selling cloud services |
| C | #5 | a preprint |
| D | #6 | none: our own record, pre-registered in step 4 |

No source was read from an abstract only.

**What the sources decide and what they do not.** The A source (#3) backs
option B's SHAPE and, in the same text, the conditions that make it unsafe
here: it presumes a stable in-control process estimated from at least 25
subgroups, and it warns that adding rules multiplies false alarms; a chart per
step is 55 rules a night. On its own figure (0.27% per point for normal data),
55 independent charts give 1 - 0.9973^55 = 13.8% of nights with a false alarm,
and step 1 measured worse (4 of 17) because the step times are skewed and move
together. The B sources (#1, #2) shape the alternative: alarm on the symptom
(the margin of the PT3H budget being consumed) and keep page rules simple. #4
and #5 bear on E's reserve: a stop derived from measured history with its
false-stop rate stated, never a figure picked from little data.

## 3. Step 3 — refine, and the recommendation with its reason (BEFORE any pre-registration)

**Refined.** Step 1 left E and F standing, each covering the other's gap;
step 2's A source backs B's shape only under conditions our record fails, and
the B sources back alarming on the budget being consumed. The options are
refined as follows, each figure with its basis (R1):

- **E, refined: a 6za cap from the margin, rotated.** 6za stops taking new
  clusters once `elapsed >= LIMIT - tail_reserve`, records each cluster it did
  not reach as UNCHECKED (never as passed), and the night runs on to 9-page and
  10. Next night it walks the unreached clusters first (the B7 stalest-first
  answer to step 1's break (ii)). The stop reuses
  `forward_separation.nightly_budget`'s shape (break (iv) of an existing
  module: reused, not duplicated).
  - `tail_reserve` = **2 x the largest after-6za stretch over the stamped
    nights read that night, floor 600 s.** Derived from data (the tail's own
    stamps, re-read each night so the reserve rises with the trend step 1
    found); the factor 2 is chosen a priori: the tail went from 307 s to 1204 s
    inside 19 days on the record, and 2 covers one such doubling between reads.
    The 600 s floor is `LIMIT_RESERVE_S` (B7, chosen a priori there, ten
    minutes), reused. On the record that is 2408 s, so 6za could run to 8392 s
    of elapsed time on the tightest night, against 6312 s (1263 + 5049)
    reached: no healthy night is touched.
- **F, refined: a night-margin AMBER on the nightly's own receipt, no stop.**
  AMBER when the last stamped night used more than **75% of the task's limit**
  (8100 s of PT3H). Derived from data: the largest night-to-night rise on the
  record is 2244 s (12-11 to 12-12), and 25% of PT3H is 2700 s, so a night
  just under the line plus the worst rise observed still finishes; the line
  trips one night ahead of the record's worst jump. Max on the record: 7516 s
  (70%), so 0 of 17 nights trip it. The trend projection is DROPPED: on 17
  nights a projection is led by one slow night (step 1, F break (iv)), and
  source #2's multiwindow machinery answers a paging problem this one-run-a-
  night estate does not have. The AMBER names the night's longest steps and
  the step that grew most (the CL-1029 reader, already built), so it carries
  the "why" source #1 asks for.
- **Rejected:** A (no protection of the tail), B and B' (false alarms on 4 of
  17 healthy nights, 4 to 8 of 17 on contention; the A source's own
  conditions unmet), B as a stop (drops receipts that never threatened the
  night), C (watches the one part not trending), D (blind to 6za by
  construction).

**RECOMMENDATION (R-CL1633-1): E and F together.** A per-step budget on one
step only, 6za, derived from the night's MARGIN and not from 6za's spread, as a
cut-and-continue that protects the 16 steps after it (9-page among them); and
one AMBER on the night's share of PT3H. No budget on any other step. **The
reason:** the record shows the night is set by one step (6za, 78%) but the
trend is in the other 55 (rho 0.76 against 0.23), so a guard on 6za's own
spread watches the wrong thing, and per-step spread alarms fire on 4 of 17
healthy nights. Guarding the margin answers both: whatever grows, the tail
survives a long night, and a human is told while a night's worth of room is
left. CL-434 (A) is untouched: PT3H stays the bound and CL-726 its exit.

**Pre-adoption break test (FIX_DRILL step 14), on the recommendation:**
- reused holdout / hindsight labels: the figures are read from the same 17
  nights the options were broken on. The gate (step 4) therefore resamples
  and plants rather than replays, and states that limit.
- small N per cell: n = 17, no Sunday-heavy tier distinguished; stated.
- uncounted trials: six options and one dropped sub-option (F's projection)
  are all named above.
- cost differences: none (no venue, no money).
- a settled ruling it re-opens: none. CL-434 (A) PT3H and CL-726's exit stand;
  B7's `LIMIT_RESERVE_S` is reused as a floor, not moved.
- an existing module it duplicates: none; `nightly_budget`'s shape and the
  CL-1029 reader are reused.

## 4. Step 4a — pre-registration (committed before the gate script and before any code)

**Simulation leg:** scripts/mc_cl1633_step_budget.py

**Gate:** `scripts/mc_cl1633_step_budget.py`, committed ALONE after this section and before any
code, with an `R24` literal. It has not been run. Seeds: fixed 1633 and 20261223, and one fresh
seed passed as `--seed`, distinct from both; `--n 2000` paths per scenario per seed.

**Model, fixed now.** A night is three stretches, (before 6za, 6za, after 6za), resampled WHOLE
from the 17 stamped nights of `research/data/R-CL1633/runner_log_phase_lines_2026-12-23.txt`, so a
slow night stays slow everywhere (H2 is kept). A path is 60 nights. Scenarios: **S0** healthy (no
plant); **S1** contention, each night x U(1.0, 1.6) on all three stretches; **S2** the rest of the
night (before and after) grows linearly to x3 over the path; **S3** 6za grows linearly to x2 over
the path; **S4** one night per path at random has 6za x2.2 (the 2026-12-01 shape). Policies on the
same night: **A** PT3H alone (the tail is kept only if the whole night fits); **E** 6za stops once
`before + 6za` reaches `10800 - reserve`, reserve = max(600, 2 x the largest after-6za stretch of
the last 14 nights read), then the tail runs, and PT3H still bounds the night; **F** AMBER on a
night when the previous night's total passed 75% of 10800 s. The tail counts as kept only when the
WHOLE after-6za stretch fits (conservative for 9-page, which sits near its end).

**Criteria. Each is PASS or FAIL, on EVERY seed, and each says what a FAIL does to R-CL1633-1:**

- **C1, healthy (S0).** E caps on at most 1% of nights, F is AMBER on at most 2%, and no tail is
  lost under E. *FAIL: the pair disturbs healthy nights; not recommended as set.*
- **C2, spike (S4).** On the spike nights A cuts, E keeps the tail on at least 99%. *FAIL: E does
  not protect the tail it exists for; E is dropped.*
- **C3, rest-of-night trend (S2).** In at least 90% of the paths where A is ever cut, F's first
  AMBER comes on an earlier night than A's first cut. *FAIL: F does not warn in time; F is not
  recommended at 75%.*
- **C4, 6za trend (S3).** As C3 for S3, AND E loses no tail on any night whose before + after +
  reserve fits within 10800 s. *FAIL: as C2 and C3.*
- **C5, contention (S1).** E loses no tail on any night whose before + after fits within 10800 s.
  *FAIL: as C2.*
- **RED check.** A loses the tail on at least one S4 spike night. *FAIL: the plant does not plant,
  and the gate says nothing.*

**Materiality.** C1's 1% and 2% are chosen a priori: under one night a quarter (90 nights) of
healthy running, at most one cap and two AMBERs. C2's 99% and C3/C4's 90% are chosen a priori:
E is a mechanical stop and should almost never fail on its own design case; F is a warning one
night ahead on a 60-night trend, where a miss is a cut the bound already handles cleanly.

**What is NOT tested, stays a stated limit:** the soft overshoot of up to one cluster's pytest run
(9.8 to 18.4 s on the record, step 1); the rotation's staleness (reported, not scored); whether
75% and the factor 2 are right (Hussain's, R-CL1633-1); per-step timing below the three-stretch
grain.

## 5. Step 4c — results, against the pre-registration 1466847c

Gate `scripts/mc_cl1633_step_budget.py`, committed alone at bc22c154 and not edited since. Run on
2026-12-23 with seeds 1633, 20261223 and fresh 7741, `--n 2000` (120,000 nights per scenario per
seed). Output: `research/data/R-CL1633/gate.out.txt`; record
`artifacts/gates/mc_cl1633_step_budget_2026-12-23.json`. **VERDICT: E+F is NOT recommended as
pre-registered.** The figures are the same on every seed to within a few nights:

| Criterion | 1633 | 20261223 | 7741 | Result |
|---|---|---|---|---|
| C1 healthy: E caps 0.0%, F AMBER 0.0%, tail lost 0 | PASS | PASS | PASS | **PASS** |
| C2 spike: E keeps the tail on >= 99% of A's cuts | 717/728 (98.5%) | 717/731 (98.1%) | 709/720 (98.5%) | **FAIL** |
| C3 rest trend: F warns before A's first cut, >= 90% | 99.5% | 99.9% | 99.7% | **PASS** |
| C4 6za trend: F >= 90% AND E loses no fitting tail | F 100%, E lost 226 | F 99.9%, E lost 237 | F 99.9%, E lost 241 | **FAIL (E's half)** |
| C5 contention: E loses no fitting tail | lost 152 | lost 159 | lost 143 | **FAIL** |
| RED: A loses the tail on a spike night | 728 | 731 | 720 | **PASS** |

**Why E fails (diagnosed after the verdict, nothing re-scored).** Nights E lost under S1 read,
for example, before 1973 s, 6za 7886 s, after 1881 s, against a **reserve of 1852 s**, and
another against 1288 s. The reserve is read from PAST nights' tails, and a slow night stretches
its own tail on the SAME night. The 14-night window also lets the record's two long tails (1154
and 1204 s) drop out, so the reserve falls to about 2 x 650 s. This is H2 (contention) again: a
guard set from history cannot cover a same-night surge. It is the finding step 1 and step 3
recorded for the spread-based alarms, and it holds for E's reserve too. The gate is not wrong:
E did what was pre-registered, and that is not enough.

**What stands, criterion by criterion:**
- **F stands on its own criteria.** It is quiet on healthy nights (C1: 0 AMBERs in 360,000
  nights). It warns at least one night before the first cut in 99.5 to 100% of the paths where
  either part of the night trends (C3, and the F half of C4). Its rate under contention (S1,
  about 17% of nights) is not a false alarm: those are nights the margin really is being used,
  and A cut 1,974 to 2,007 tails in the same draws.
- **E does better than A but misses the bar.** It cuts tail losses by a factor of about 15
  (S1: 152 against 2,007; S3: 226 against 4,659; S4: 11 against 728) and changes no healthy night,
  but it fails C2, C4 and C5 as pre-registered. **It is dropped as set** (C2's stated
  consequence).
- **Not tried here, and a candidate for its own four steps:** a reserve scaled by TONIGHT's
  pace (this night's before-6za stretch against its median), which reads contention on the
  night it happens. That would be a new option, so it is not adopted on this evidence
  (FIX_DRILL step 14: "drop the fix if it cannot be made honest").

**Agreement:** the code (stamps on every step; one PT3H bound), the record (17 nights; 6za
holds the night, the rest of it trends, and contention moves everything together) and the
research (#1 and #2: alarm on the budget being consumed; #3: per-step limits only under
conditions we fail) agree on F: one alarm on the night's share of PT3H. They also agree against
every spread-based per-step budget. **They DISAGREE on E:** the research (#4: derive a stop from
measured history) and step 3 expected a history-derived reserve to protect the tail, and the
gate shows contention defeats it. That disagreement is the reason E is dropped.

**R-CL1633-1, for Hussain (via amos-assistant).** Recommendation: **F alone.** The nightly's own
receipt goes AMBER when the last stamped night used more than 75% of its task's limit (8100 s
of PT3H). Basis: derived from data, since the worst night-to-night rise on the record is 2244 s,
under the 2700 s that 25% leaves. The AMBER names the longest steps and the step that grew
most. **No per-step budget on any step**, 6za included, until a same-night-pace reserve passes
its own gate. CL-434 (A) PT3H and CL-726's exit are unchanged. The alternative he may prefer:
**E as tested.** It loses about a fifteenth of the tails A loses, and it fails the 99% bar he
would be waiving.

*Dated note, 2026-12-23 (session A9, worktree wt-A9; asked by amos-assistant after Hussain RULED the nightly's limit up from PT3H to PT5H, ledger addendum 1986, "set th time limit to 5 hours"). Appended; nothing above changed, no criterion re-scored.*

**R-CL1633-1, restated for PT5H.** The recommendation stays F alone, worded against the task's OWN limit: the nightly's receipt goes AMBER when the last stamped night used more than **75% of its task's limit, read from the task** (13500 s under PT5H). It moves with any later change of the limit. No budget on any single step.

**Why 75% still holds.** Derived from data, as before: the worst night-to-night rise on the record, 2244 s (2026-12-11 to 12-12), must fit inside the 25% the line leaves. Under PT5H that is 4500 s, about twice the worst rise. The basis is looser, not broken. On the record the longest night, 7516 s, is 42% of PT5H, so F fires on none of the 17 nights. At the measured OLS slope of 72.1 s a day (step 1), the median night (4992 s) reaches 13500 s in about 118 days: a reading on n = 17, not a forecast.

**What the gate no longer shows.** The gate (bc22c154, pre-registered at 1466847c) was scored at PT3H, and its results stand as recorded. The gate's model was re-run ONCE with only the limit changed to 18000 s, INDICATIVE and not scored: `research/data/R-CL1633/pt5h_indicative.py` (seed 1633, n 500), output `research/data/R-CL1633/pt5h_indicative.out.txt`. **No planted scenario reaches PT5H**: S0 to S4 give 0 paths with a cut. Rest-of-night x3, 6za x2, the 6za x2.2 spike and contention x1.6 all finish inside 5 h. F's AMBER rate is 0 on S0 to S3 and 0.12% on S4, the night after a spike night longer than 13500 s. So C3's "warns before the first cut" cannot be measured at PT5H. That is no evidence against F and no fresh evidence for it: at PT5H the case rests on the margin basis plus the PT3H gate. Gate evidence at PT5H would be a new pre-registered round with plants sized to reach 5 h, run only if Hussain asks.

**The alternative, E as tested,** has even less to do under PT5H: the tightest night on record leaves 10484 s.
