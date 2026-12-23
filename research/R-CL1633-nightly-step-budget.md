# R-CL1633 — what budget does each health-nightly step carry? (F275-NIGHTLY-STEP-BUDGET)

Session A9, worktree wt-A9, 2026-12-23.

**Four-step: step 2 of 4**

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
| 4 | Brooker, "Timeouts, retries, and backoff with jitter", AWS Builders' Library, 2019 (carried from R-CL1029 #1) | B (AWS, selling cloud services) | "start with the latency metrics of the downstream service" · pick "an acceptable rate of false timeouts" | a stop is derived from measured history, with its false-stop rate stated |
| 5 | Pei, Sohn, Habchi, Papadakis, arXiv 2305.08592, 2023 (carried from R-CL1029 #8) | C (preprint, peer review not checked) | "it is challenging to choose a proper timeout" | **AGAINST** any stop set from little data: false failures are then widened by hand |
| 6 | Our own 17 stamped nights (step 1) | E | — | worth pre-registering: what each option would have done on resampled and planted nights |

**By grade** (the form `tools/r24_conformance.py` reads):

| Grade | Rows | Seller named |
|---|---|---|
| A | #3 | none (NIST, a standards body) |
| B | #1, #2, #4 | Google (#1, #2) and AWS (#4), each selling cloud services |
| C | #5 | a preprint |
| E | #6 | none: our record, to pre-register |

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
