# R-CL1247-2, round 2: the four steps for arm E (the liveness deadline that holds an outage out only once it reached RED), trial 4

Cluster F20-HEALTH-ESTATE, row CL-1247. Session A12, worktree wt-A12, 2026-12-21. Routed by amos-assistant
(2026-12-21): R-CL1247-2 round 2 is A12's, in a NEW note with "Step k" headings, after the F14 close was
refused at pre-check A because addendum 1773 cites R-CL1247-2 and `research/R-CL1247-2-calendar-stores.md`
reads NOT READY on `tools/ask_readiness.py` (O1 three times: no heading opens steps 1 to 3; V1: no verify
record). That note is not edited. Its run 3 (prereg cd14a403, gate 75842ec4, results 2b20089a) stands as
trial 3 with its verdict, ADOPT NEITHER; arm E was built over it PROVISIONAL at 82441c7a (addendum 1750).

**This is trial 4 on CL-1247, counted and disclosed.** Runs 1 and 2 (ADOPT NEITHER), the A1 build a ruling
took (addendum 1687) and a ruling reverted (1730), and run 3 (ADOPT NEITHER, E built over it) came before.
Run 3's note said "no fourth run on this question". This run exists because amos-assistant routed one, and
that history goes to Hussain with it. Three conditions from the routing are carried as constraints: no bar is
loosened for E's near-misses (weekly change +0.004 to +0.006 of looks; daily k=2 detection); the bizday
detection cell, infeasible for every arm because the outage starts on a Friday, is redesigned honestly and the
redesign is recorded (a rename alone is dishonest); and R1/V1 records are owed (standing-approved, addendum
1809).

**Four-step: step 4 of 4**

## Route (R4, with file and quote)

The claim: arm E, as shipped, still lets an outage set a store's deadline. Step 1, our own data:
`data/health/alive_baselines.json` (live tree, read-only), replayed below. Step 2, the failing thing's own
docstring, `adaptive_apex/health/checkers/alive.py` `EscalationReplay`: *"fed one spacing at a time in the
order recorded"*, and its `feed`: `if d is not None and x > d + ESCALATE:`. While fewer than
PROVISIONAL_FLOOR (6) spacings are kept, `xmr_limit` returns None and every spacing is kept unjudged, so an
outage among a store's first six spacings is never held out. Step 3, provenance and scope: run 3's record
`artifacts/mc_cl1247_alive_deadline/run3.json` reports E's daily k=2 detection at 0.510 and 0.470 against
bars of 0.513 and 0.4995 (0.9 x its own k=0), and its weekly C-SLOWER ambers at k = 0 (no outage at all)
above A0's on every seed. Step 4, who consumes it: `AliveBaselines.deadline` -> `check_alive` -> the nightly
`run_health_checker.alive_step`. The steps answered at 1 and 2: the defect claim survives, with a mechanism.

## 1. Step 1 — the options broken alone, measured on our stores

**Measured on this tree (derived from data):** `data/health/alive_baselines.json` and
`alive_last_write.json` in the live tree `C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod\data\health`,
read-only, 2026-12-21 ~23:00Z; the baselines file's mtime (epoch 1797820291) is the moment ages are read at.
194 stages, 162 with a limit. Replays by the scratchpad script `r1247/opts.py` and `live.py`, `live2.py`
(not a gate; nothing scored). The CL-780 panel is `PINNED` in `scripts/mc_cl780_2_panel_alarm.py`, the first
37 of the live panel's spacings.

### The options

- **A0** — the plain XmR limit over every spacing (as before addendum 1750).
- **E** — as shipped at 82441c7a: a spacing is held out when it closed more than ESCALATE (3.0) days past the
  limit in force; ADMIT_RUN (3) held out in a row are admitted as a change of cadence.
- **EW** — E, and the spacings E kept because no limit yet existed (the store's first spacings) are judged
  once the spacings after them that E did judge number PROVISIONAL_FLOOR: one held out when it exceeds that
  judged limit + ESCALATE. No new number: the floor, the margin and the replay are E's own.
- **ES** — E, and after an admitted change of cadence nothing is held out until PROVISIONAL_FLOOR spacings
  have closed since the change. No new number.
- (A1 and C were broken in run 3 on the panel and are not carried: A1 q4 ambers [21, 25, 30, 33, 34]; C q4
  [25, 33] and q5 2.67 active days over a 1.08 limit. `research/R-CL1247-2-calendar-stores.md`, results.)

### Each option broken alone

| Option | Live replay, 162 stages with a limit | CL-780 panel (iv) | Break found |
|---|---|---|---|
| A0 | the reference | q4 no amber; q5 limit 4.287 d, green | B-A0: every outage sets the limit. `presence_records.json` read 4.00 d at age 3.11 d on a daily writer (the run-3 note's own replay); run 3's daily k=1/k=2 detection 0.000 to 0.025 |
| E | 23 limits tighter than A0, 0 looser, 139 equal | q4 none; q5 4.287 d, green | **B-E1 (warm-up):** 11 stages carry a long spacing among their first six, where E judges nothing, so E's limit equals A0's. Below. **B-E2 (after a change):** run 3 weekly C-SLOWER at k=0, where no outage exists, E 0.2255 / 0.2267 / 0.2287 against A0 0.2217 / 0.2221 / 0.2244 |
| EW | 34 tighter than A0, 0 looser, 128 equal: the 23 of E and 11 more | q4 none; q5 4.287 d, green | **B-EW1:** a store whose first spacings were a legitimately slower start (begun weekly, then daily) loses them from its limit; that is the current cadence's limit, so read as correct, and no live stage of the 11 shows a slow start rather than a single gap (below). **B-EW2:** a warm-up outage followed by a later outage judged against the warm-up-inflated limit stays in: `store:data/alerts/updates_offset.json` keeps 12.52 d (EW 14.53 d; a second forward pass gives 11.39 d, tried here and not carried: it differs on this one stage only) |
| ES | 0 stages differ from E: no live stage has an admitted change of cadence | q4 none; q5 4.287 d, green (identical to E) | **B-ES1:** an outage within six spacings of an admitted change is kept. **B-ES2:** no live store exercises it, so its only evidence is the synthetic weekly cell; it changes nothing on this estate today |

**B-E1, the eleven stages, measured** (first spacings, days; E = A0 limit; EW limit; age at the baselines'
mtime):

| Stage | First spacings | E (= A0) | EW | Age |
|---|---|---|---|---|
| `c01`, `c06`, `c12` `universe_u-*.json` | 0.08, 0.2, **29.4**, 1.03 | 3.962 | 1.551 | 0.09 |
| `c34.t0_parity.jsonl` | **6.6**, 0.93, 1.37 | 2.477 | 2.267 | 0.07 |
| `store:data/alerts/updates_offset.json` | 1.44, 0.85, 0.41, 2.23, 6.05, **35.06** | 30.192 | 14.533 | 2.39 |
| `store:data/governance/close_queue.runner.json` | 1.03, **9.08**, 1.22 | 7.475 | 3.903 | 2.39 |
| `store:data/governance/figure_checks.jsonl` | 0.87, 1.02, 0.95, 1.05, 2.07, **6.98** | 5.263 | 3.152 | 9.38 |
| `store:data/health/per_instrument_cost.jsonl` | **25.94**, **13.45**, 1.0, 4.0 | 5.472 | 2.544 | 0.43 |
| `store:data/loop_state/bg_bucket_verdicts.jsonl` | **21.35**, 1.01, 0.79 | 5.259 | 1.415 | 12.12 |
| `store:data/loop_state/bg_regime_proposals.jsonl` | **41.19**, 0.89, 0.96 | 7.520 | 1.499 | 0.57 |
| `store:data/trials/holdout_reservations.jsonl` | **8.65**, 2.79, 1.03, **30.59** | 9.653 | 2.810 | 0.38 |

Every one is a daily-median store (median spacing 0.99 to 2.23 d) whose first spacings hold a single long gap,
not a slower cadence. At the baselines' mtime no verdict changes between E and EW: the two stages past EW's
limit (`figure_checks.jsonl` 9.38 d, `bg_bucket_verdicts.jsonl` 12.12 d) are already past E's. What changes is
the next stall: `bg_regime_proposals.jsonl` would amber after 1.5 days, not 7.5.

**Run 3, read for mechanism (its record, not a new run).** E's weekly C-SLOWER excess is at k = 0, so it is
not an outage effect: it arises only while a run is pending or from spacings held out after the change was
admitted, against a limit still mostly built on the old cadence (14-day spacings against a limit near 11 days
+ 3 sit on the margin). That is B-E2 and the reason ES exists. E's daily k=2 shortfall fits B-E1: run 3's
outages start uniformly from day 5 to day 35, so a daily store's outage lands among its first six spacings in
about 1.5 to 2 of 30 draws per outage, 10 to 13% of k=2 timelines, and 0.87 to 0.90 x 0.57 = 0.50 to 0.51
against a bar of 0.513.
Stated as hypotheses the pre-registered run tests, not as measurements.

**Feasibility of the bars, checked against the healthy rule before any registration (drill step 23's lesson
from runs 1 and 3):** run 3's bizday P-OUTAGE k=0 detection by look 3 is 0.000 to 0.010 for A0 and E alike
(record above): a business-day store's limit (about 3.8 d) must cover a weekend, and an outage that starts on
Friday day 60 is three looks old on Monday. The cell is infeasible for every honest arm and is redesigned in
step 3, recorded there.

## 2. Step 2 — research at each break, graded

Fetched 2026-12-21 by a research-leg agent, full text where marked. Three PDFs were read as text through
r.jina.ai from openly hosted copies; the fetch tool returns verbatim FRAGMENTS of about 125 characters, not
whole paragraphs, and they were not checked byte for byte against the originals (stated, not hidden). Grades
on addendum 411's scale. The earlier notes' rows are not carried over unread; Jones-Farmer et al. (2014),
abstract-only in run 3's note, is now read in full text.

| Grade | Source | Depth | Quote (verbatim fragment) | Bears on |
|---|---|---|---|---|
| A | Jones-Farmer, Woodall, Steiner and Champ (2014), "An Overview of Phase I Analysis for Process Improvement and Monitoring", J. Quality Technology 46(3):265-280, doi 10.1080/00224065.2014.11917969 (copy hosted by U. Waterloo: https://uwaterloo.ca/statistics-and-actuarial-science/sites/default/files/uploads/documents/2014_an-overview-of-phase-i-analysis-for-process-improvement-and-monitoring.pdf) | full text | p.271: "the points are deleted from the data and the control limits recalculated" / "This process is repeated iteratively until one is reasonably sure" / "This is an unwise practice in a Phase I analysis, when little may be known about the process." p.272: "it would be a mistake to com-bine all of the Phase I data together" (when sustained changes occurred). p.273: "the use of robust estimators of in-control parameters along with a carefully designed Phase I method is important" | AGAINST iterating removal to convergence (B-EW2: the second pass is not carried); FOR not pooling across a sustained change (B-E2, ES) |
| A- (peer-reviewed, one simulation, not replicated) | Morales, Panza and Herrera (2025), "Revision of the Screening Robust Estimation Method for the Retrospective Analysis of Normal Processes", Processes 13(5):1381, doi 10.3390/pr13051381, https://www.mdpi.com/2227-9717/13/5/1381 | full text (open HTML) | conventional methods "tend to overestimate the decision threshold" / "As a result, these methods may fail to detect samples that are, in fact, out of control." / "To mitigate an increase in false alarms, it is recommended to inspect the initial set of preliminary samples one by one" | FOR EW: contamination left in the baseline widens the limit and masks later signals, which is B-E1 on 11 live stages. Scope: subgrouped normal data, not XmR spacings |
| A (tutorial, peer-reviewed; not a measurement) | Mohammed, Worthington and Woodall (2008), "Plotting basic control charts: tutorial notes for healthcare practitioners", Qual Saf Health Care 17(2):137-145, doi 10.1136/qshc.2004.012047 (https://elft.nhs.uk/sites/default/files/import-news/Mohammed-et-al-2008-Plotting-basic-control-charts.pdf) | full text | p.139: "'provisional' control limits can be computed and refined (firmed up) with additional data in due course" / "Another important reason for re-computing the control limits is when knowledge about the underlying process..." p.138: "since 3/1.128 = 2.66" | FOR provisional limits refined as data arrive (PROVISIONAL_FLOOR, EW's re-judgement once judged spacings exist); XMR_CONSTANT's basis. Its "20-25 points" is introduced as "It is often stated", unsourced, NOT USED as a figure |
| B (no seller; a government handbook, editorially reviewed) | NIST/SEMATECH e-Handbook of Statistical Methods, 6.3.2, https://www.itl.nist.gov/div898/handbook/pmc/section3/pmc32.htm | full text | "changing the control limits frequently would negate any usefulness." / "So, only change your control limits if you have a valid, compelling reason for doing so." | AGAINST limits that roll forward continuously, the shipped design of every arm here (A0 included); the source arguing the other way |
| B (BPI Consulting sells SPC for Excel software, consulting and training) | McNeese, "When to Calculate, Lock, and Recalculate Control Limits", SPC for Excel, 2011, https://www.spcforexcel.com/knowledge/control-chart-basics/when-calculate-lock-and-recalculate-control-limits | full text | "As a rule of thumb, you can start calculating control limits after you have 5 points." / "Recalculate the control limits after each point until you reach 20." / "if you know the reason for the out of control point, then delete it from the calculations." / "You then recalculate the control limits from the time you introduced the new program" | Shapes: start limits early and revise (PROVISIONAL_FLOOR 6 against his 5), exclude on a known cause (E's cause: the checker's own escalation), recompute from the change on (ES, ER) |
| B (same seller) | McNeese, "The Impact of Out of Control Points on Baseline Control Limits", SPC for Excel, https://www.spcforexcel.com/knowledge/control-chart-basics/impact-of-out-of-control-points-on-baseline-data/ | full text | "Removing the original out of control points causes an additional out of control point." / "It is possible that you end up with tight control limits and a lot more out of control points in the future." | AGAINST EW's cost side: removal tightens and can raise false alarms; one worked example, not a simulation. The healthy bar (ii) and the panel (iv) are where EW pays this, measured in step 4 |
| C (JMP sells SPC software; nothing measured) | Dudley and Michelson, "Your control chart might be hiding a process shift right now", JMP blog, 2026-09-08, https://www.jmp.com/en/blog/quality-and-process-engineering/your-control-chart-might-be-hiding-a-process-shift-right-now | full text | warns against "allowing limits to recalculate with each new observation" / "Collect enough data under the new conditions to confirm stability, then fix the new limits." | Not leaned on |
| C (government guidance; scenarios, nothing measured) | NHS England, "Making Data Count: Strengthening your decisions", Dec 2019, https://www.england.nhs.uk/wp-content/uploads/2019/12/making-data-count-strengthening-your-decisions.pdf | full text | p.19: "Has the change been sustained for an appropriate number of data points?" then "Continue measuring your process." p.16: "Using small amounts of data can create process limits, that through lack of data, don't appreciate the true variance." | Not leaned on; names the interim after a change: keep measuring, do not re-limit yet (ES's settle) |
| B (Wheeler sells books and seminars through SPC Press) | Wheeler, "Individual Charts Done Right and Wrong", Quality Digest, 2010-02-01, https://qualitydigest.com/node/10006 | PARTIAL: the article is paywalled; the quote is Wheeler's own reply in the comments (2010-02-05) | "We do not have to prequalify our data prior to placing them on a chart." | AGAINST removal of any kind (E and EW alike): the source arguing the other way |

**NOT USED (abstract-only, snippet-only or unreachable):** Atalay et al. 2020 (abstract only); Wheeler 1996
"SPC Toolkit" (snippets, URL 404); Wheeler 2012 "When Should We Compute New Limits?" and 2014 "Don't We Need
to Remove the Outliers?" (paywalled past the introduction); Montgomery's text (no full text reachable);
Woodall 2000 (only a third-party copy of unknown authorisation, not fetched).

### At each break

- **B-E1 (warm-up outages kept, 11 live stages).** Morales et al. (A-): contamination left in widens the
  threshold and masks later out-of-control points; inspect the initial samples one by one. Mohammed et al.
  (A): provisional limits are refined as data arrive. Both support judging the first spacings once a limit
  exists. Against: Wheeler (B, partial) would leave them in; McNeese (B) warns removal can tighten limits into
  more alarms.
- **B-EW2 (a second pass).** Jones-Farmer et al. (A) call delete-and-recompute "repeated iteratively" an
  "unwise practice" when little is known. Read here as support for EW's single re-judgement and against the
  two-pass variant, which is not carried.
- **B-E2 (weekly cadence change, k = 0).** Every source that speaks to it (Jones-Farmer A; McNeese B; NHS and
  JMP C) says limits after a sustained change come from post-change data and that pooling across it is a
  mistake. ES does not do that: during its settle it pools, holding nothing out; only ER (re-basing once
  PROVISIONAL_FLOOR post-change spacings exist) follows the sources, and step 1 measured that ER changes
  nothing live and nothing inside run 3's window (a weekly store needs 84 days for six post-change spacings).
  The sources' interim (NHS: "Continue measuring your process") is what ES's settle does.
- **B-ES1, B-ES2.** No source quantifies an outage inside a settle window; none of the counts the sources
  give after a change (20, 25, 30, "an appropriate number") is measured, so none replaces PROVISIONAL_FLOOR.
- **Every arm.** NIST (B) argues against limits that roll forward at all; that is the shipped design of A0
  and every arm, not something any option here changes. Recorded as the limit of this question's scope.

**Gap in the literature, stated:** no fetched source measures any count used here (ESCALATE 3 looks,
ADMIT_RUN 3, PROVISIONAL_FLOOR 6) for an XmR chart of write spacings. They stay as the estate's own
(three ambers to RED, `amos_health_checker_v10.yaml`:164; Wheeler's trial limits from five or six values as
already sourced in `alive.py`), and step 4's simulation is the measurement.

## 3. Step 3 — the recommendation, refined from steps 1 and 2

### Recommend EWS: arm E, plus the warm-up judged once (EW), plus a settle after an admitted change (ES). PROVISIONAL

**The recommendation is EWS**, with **EW alone** as the fallback if ES fails a bar. The reasons, from steps 1
and 2:

1. **EW closes a gap measured on our stores.** On 11 of the 162 live stages that have a limit, E is blind to
   an outage of 6 to 41 days because it fell among the store's first six spacings (step 1, B-E1). EW judges
   those spacings once against the limit of the spacings E did judge, using E's own margin. It tightens 11
   more deadlines than E, loosens none, and changes no verdict at the moment of the replay. The
   peer-reviewed sources say leftover contamination masks later signals (Morales et al., A-) and that
   provisional limits are firmed as data arrive (Mohammed et al., A). EW makes one judgement, not repeated
   passes until clean, which is what Jones-Farmer et al. (A) call unwise. So the second pass (B-EW2) is
   dropped, at the stated cost of one live stage (`updates_offset.json` 14.53 d against 11.39 d).
2. **ES addresses E's one bar failure that has nothing to do with outages:** the weekly cadence change at
   k = 0 (B-E2). It does this without a new number, using PROVISIONAL_FLOOR, the estate's existing floor. It
   is weaker evidence than EW, because no live store exercises it (B-ES2) and the sources prefer re-basing
   on post-change data (ER). ER was measured as inert inside the window, so it is not carried as an arm.
   Hence ES is recommended only alongside EW, and EW stands alone if ES fails.
3. **Neither refinement touches the panel.** All four options keep the CL-780 panel green (q5 limit
   4.287 d).

**What the mechanism does that the check does not require (R3):** EW protects every store's deadline from
an outage in its first week of records, a case no bar in run 3 measured directly. On the live estate that
is 11 stages today, and any store added from now on. Its effect shows only indirectly, through daily k=2.

### Predictions, recorded before the pre-registration (hypotheses from step 1, not measurements)

- **P1:** EW (and EWS) meets bar (i) at daily k=2 on every seed. E's shortfall there is the warm-up outage
  (about 10 to 13% of k=2 timelines).
- **P2:** ES (and EWS) meets bar (iii) at weekly k=0 on every seed, at or below A0's share. Inside the window
  it holds nothing out after the change, so its limit equals A0's at k=0.
- **P3:** no arm changes the panel result or the healthy false-amber share materially (step 1's replay:
  tighter limits only where the first spacings hold an outage).

### Refinements to the test, fixed here (before the pre-registration)

- **The bizday detection cell is redesigned, and the redesign is disclosed.** For a business-day store, bar
  (i) counts detection at ANY look inside the outage window (the looks before day 70, seven to ten of them),
  not only by look 3. The reason, measured against the healthy rule only (A0, seed 7, which is not a
  scoring seed, n = 200): A0's k=0 bizday detection is 0.005 by look 3 and 1.000 inside the window. A
  business-day store's healthy limit (about 3.8 d) must span a weekend, so no rule that keeps weekends
  green can detect by look 3 an outage that starts on a Friday.
  - What this costs: the bizday cell now asks "caught within the outage at all, relative to k = 0", which
    is weaker than look 3. It is recorded as weaker.
  - The look-3 bizday figures are still reported for every arm, and decide nothing.
  - The outage start stays at day 60 (a Friday), as in run 3.
  - Hourly and daily keep look 3, unchanged.
- **No bar is loosened.** Bars (i) to (iv) are run 3's, value for value, including (iii)'s "no worse than
  A0". The near-ties that failed E in run 3 are judged the same way here.
- **Pooling, fixed now: per cell, per seed.** Every bar is met in every cell on every seed, as in run 3.
  Nothing is pooled across seeds or cells.
- **The arms carried into step 4:** A0 (the reference, deciding nothing), E (as shipped), EW, EWS. ES alone
  is reported but decides nothing, because step 3 recommends it only alongside EW.

### Break-test of the recommendation (the seven items)

- **Reused holdout.** Seeds 1247, 20261210 and 91247 were all used before. Step 4 adds a fresh seed,
  distinct from them, from 7 (the feasibility seed), and from 58123 and 66407.
  - ~~The decision is made on the fresh seed together with two fixed seeds.~~ *(Struck 2026-12-21, A12: wrong, found by the V1 verify run; the pre-registration at 789e20a0 decides on all four seeds, the fresh one and three fixed.)*
  - 91247 is reused as a fixed seed, and this is disclosed.
- **Hindsight labels.** EW judges a warm-up spacing only once six later judged spacings exist, and that
  judgement then shapes every later limit. The deadline at any look uses only spacings closed by that look.
  It is causal.
- **Small N per cell.** 200 timelines per cell per seed, as before. The bizday k=0 base inside the window is
  1.000, not 1 or 2 timelines in 200.
- **Uncounted trials.** This is trial 4, counted. The step-1 exploration of EW2 and ER is disclosed and
  scored no simulated cell.
- **Cost differences.** None: this is a health check.
- **A settled ruling it re-opens.** R-CL1247-2 is open, a PROVISIONAL that Hussain confirms or reverts
  (addendum 1750). The A1 ruling (1687) was reverted (1730) and is not re-opened: EWS keeps E's margin,
  which keeps weekends green.
- **An existing module it duplicates.** None. EW and ES would be lines in `alive.EscalationReplay` and
  `admitted`; the gate's copies stay in `scripts/` as the simulation's record.

## 4. Step 4 — pre-registration, trial 4 (committed BEFORE the gate `scripts/mc_cl1247_3_round2.py` exists)

**The gate.** `scripts/mc_cl1247_3_round2.py`, written after this commit and committed ALONE before any
scored run. It imports run 3's gate `scripts/mc_cl1247_2_calendar.py` (blob as at 75842ec4, unchanged) for
the world: `bizday_writes`, the outage draw, the skip rate (0.03), day 0 at 2026-01-05 (a Monday), 60 days of
history with k = 0, 1, 2 outages of 5 to 21 days, scenarios P-OUTAGE, T-HEALTHY and C-SLOWER, cadences
hourly, daily, weekly and bizday. Every arm reads the spacings recorded by the SHIPPED
`AliveBaselines.observe` on the same timeline, in memory, read-only.

**The arms.** A0 (plain XmR, reported, deciding nothing); E (`alive.EscalationReplay` as shipped at
82441c7a); EW (E, and the spacings fed while no limit existed are judged once, against the XmR limit of the
spacings E judged after them once those number PROVISIONAL_FLOOR, one held out when it exceeds that limit +
ESCALATE); ES (E, and after an admitted run nothing is held out until PROVISIONAL_FLOOR spacings have closed
since it; reported, deciding nothing); EWS (both). The step-1 scratch `r1247/opts.py` is the reading the gate
carries; its `Rep` class and `arm_limit` move into the gate.

**The bars, per cell and per seed, on every seed (run 3's, not loosened):**
(i) Detection: hourly and daily, P-OUTAGE detection by look 3 at k = 1 and 2 >= 0.90 x the same arm's k = 0
detection. Bizday, REDESIGNED in step 3: detection at any look inside the outage window (looks before day
70) at k = 1 and 2 >= 0.90 x the same arm's k = 0 detection in that window. Bizday by look 3 reported for
every arm, deciding nothing.
(ii) Healthy: T-HEALTHY false-amber looks <= 0.01, every cadence and k.
(iii) Change: C-SLOWER ambers in days 120 to 150 <= max(0.05, A0's share on the same cell and seed).
(iv) The CL-780 panel, hard: q4 (PINNED[i] against PINNED[:i], i = 20..36) no amber, and q5 (age 4.0 d against
all of PINNED) below the limit.

**Seeds.** Fixed 1247, 20261210 and 91247 (all used before, disclosed); fresh **41221**, distinct from those,
from 7 (feasibility) and from 58123 and 66407, declared now. 200 timelines per cell per seed. Four seeds,
every bar on every one.

**Decision rule (fixed now).** ADOPT EWS if it meets (i) to (iv) on all four seeds; else EW if it does; else
nothing new is built, arm E stays as built PROVISIONAL for Hussain to confirm or revert, with this run's
figures beside it, and CL-1247 is not re-run again by this session. A0, E and ES are reported and decide
nothing. Predictions P1 to P3 (step 3) are scored and reported whichever way they go.

**What is NOT claimed.** The world is synthetic; the holiday list is the one the bizday writer uses; the
bizday cell's redesign makes it weaker than look 3, as stated in step 3. No store's real write times are
replayed beyond the PINNED panel; the live replay in step 1 is the live leg.

## 5. Step 4 — results, trial 4, against the pre-registration at 789e20a0

Run 2026-12-21 by `py -3.14 scripts/mc_cl1247_3_round2.py --out artifacts/mc_cl1247_alive_deadline/run4.json`.
The gate was committed alone at 2e04963a (blob 6cde10b9, read back by the record), after the
pre-registration and before this run. Seeds 1247, 20261210, 91247 and the fresh 41221, 200 timelines per cell
per seed. Before the run there was one crash-only smoke (seed 7, one timeline per cell, output discarded).

**VERDICT by the rule fixed at 789e20a0: ADOPT EWS.** EWS meets bars (i) to (iv) in every cell on all four
seeds. EW fails only the weekly change bar at k = 0, on every seed. ES fails only daily k=2 detection, on
three seeds. E fails both, as in run 3. A0 fails detection after outages on every seed.

| Arm | Fails, by seed 1247 / 20261210 / 91247 / 41221 |
|---|---|
| A0 | hourly k=1 0.150 / 0.195 / 0.160 / 0.185, k=2 0.020 / 0.030 / 0.000 / 0.015; daily k=1, k=2 0.000 to 0.025; bizday k=2 0.565 / 0.560 / 0.545 / 0.585 |
| E | daily k=2 0.510 / 0.470 / (pass 0.570) / 0.480 against 0.9 x k=0; weekly k=0 change 0.2255 / 0.2267 / 0.2287 / 0.2328 against A0 0.2217 / 0.2221 / 0.2244 / 0.2280 |
| EW | weekly k=0 change only: identical to E's figures, every seed |
| ES | daily k=2 only: identical to E's, seeds 1247, 20261210 and 41221 |
| **EWS** | **none** |

**EWS, by seed (1247 / 20261210 / 91247 / 41221):**
- Hourly detection at k=1 is 1.000 on every seed. At k=2 it is 1.000 / 0.995 / 1.000 / 1.000.
- Daily detection at k=0 / k=1 / k=2: 0.570 / 0.610 / 0.590; 0.555 / 0.605 / 0.570; 0.600 / 0.605 / 0.640;
  0.535 / 0.620 / 0.570.
- Bizday detection inside the window is 1.000 at k=0 and k=1. At k=2 it is 1.000 / 1.000 / 0.990 / 0.995.
- The highest false-amber share of any cell is 0.0002.
- Weekly change at k=0 equals A0's on every seed.
- Panel: q4 shows no amber, and the q5 limit is 4.287 d.

**Predictions, scored:**
- **P1 HELD.** EW and EWS meet daily k=2 on every seed (0.570 to 0.640 against bars of 0.48 to 0.54).
  E's shortfall was the warm-up outage.
- **P2 HELD.** ES and EWS equal A0's weekly k=0 change share on every seed.
- **P3 HELD for the panel and the healthy cells.** No arm changes the panel. The false-amber share stays
  ≤ 0.0002 everywhere.

**Disclosed, not a bar failure.** On weekly change at k=1 and k=2, EWS ambers on 0.0191 to 0.0215 and 0.0080
to 0.0125 of looks, against A0's 0.0037 to 0.0071 and 0.0003 to 0.0013. That is under the 0.05 bar, but it
is ~~about three to ten times A0's share~~ *(struck 2026-12-21, A12, wrong by the V1 verify run: 2.8 to 5.55 times A0's share at k=1, 6.75 to 24 times at k=2, from run4.json)*. With outages present, EWS removes them from the limit, so a halved
cadence crosses a tighter limit more often until the change is admitted. This is the cost side McNeese
names (step 2) and is recorded as such. Bizday by look 3, deciding nothing: 0.000 to 0.010 for A0 at k=0,
and 0.000 to 0.020 for EWS.

**Simulation leg:** scripts/mc_cl1247_3_round2.py (record artifacts/mc_cl1247_alive_deadline/run4.json; verdict ADOPT EWS)

## Gap (R3), Differential, Classification, Pre-mortem

- **Gap.** What is missing is a deadline that no closed outage widens, wherever the outage sits in the
  store's record.
  - What the system does today (arm E, 82441c7a): an outage among a store's first six spacings sets the
    deadline for good. That is 11 live stages.
  - After an admitted change of cadence, E keeps holding out new-cadence spacings against a limit built on
    the old cadence.
- **Differential.**
  - K1, the warm-up: predicted E's daily k=2 shortfall and EW's cure. Held (P1).
  - K2, outage inflation as the cause of the weekly excess: refuted by run 3's own k=0 cell, where E
    exceeded A0 with no outage at all.
  - K3, the post-change hold-out: predicted ES's cure. Held (P2).
- **Classification.** This is the health checker. No money, venue order, universe, compliance, §51 or §46.3
  amendment, append-only rewrite or external send. No new number: ESCALATE, ADMIT_RUN and PROVISIONAL_FLOOR
  are E's own. It is PROVISIONAL because R-CL1247-2 is Hussain's to confirm or revert (addendum 1750).
- **Pre-mortem.** Assume this failed in a month. Three likely reasons:
  1. A store whose first spacings were a genuine slower start loses them. This is stated as correct for
     the current cadence (B-EW1), and no live stage of the 11 shows it.
  2. The weekly k=1/k=2 change ambers above prove a real nuisance on a live weekly store whose cadence
     halves after outages. No live stage has admitted a change today. The check is
     `HC.alive` AMBER counts on a store with an admitted run.
  3. An outage inside a six-spacing settle is kept (B-ES1). It is unmeasured here.

## Reconciliation

- **Code.** Arm E, PROVISIONAL (82441c7a, addendum 1750). It never judges a store's first spacings, and it
  holds new-cadence spacings out against the old limit.
- **Vault.** CL-1247 is open. R-CL1247-2 is PROVISIONAL. Run 3's verdict was ADOPT NEITHER.
- **Research.**
  - The A sources say leftover contamination masks signals, and that limits after a change come from
    post-change data.
  - The same A tier calls iterative removal unwise.
  - Wheeler (B) and NIST (B) argue against removal and against rolling limits altogether.

They disagree because each assumes something different. The removal sources assume a known cause, which
here is the checker's own escalation. Wheeler assumes enough data that one outlier barely moves the limit.
On the 11 stages, one outage among the first six spacings moves the limit from about 1.5 d to between 4 d
and 30 d. EWS follows the A sources on contamination with a single judgement, not repeated passes. It
does not re-base on post-change data, which the sources prefer: re-basing was measured inert in the window.

**Agreement:** the simulation and the live replay agree. EWS tightens only outage-inflated deadlines: 34
of 162 live stages, none loosened, the panel green. It restores detection after outages on every cadence
and seed while matching the old rule on a cadence change with no outage. They disagree on one point the
simulation alone shows: with outages present, a halved cadence ambers ~~three to ten times as often as
under A0~~ *(struck 2026-12-21, V1: 2.8 to 5.55 times at k=1, 6.75 to 24 times at k=2)* (still under the bar), a cost no live store exercises today. The A-graded sources support the
warm-up judgement and disagree with the settle's pooling; Wheeler and NIST disagree with both.

*Dated note, 2026-12-21 (session A12): the V1 verify run (`tools/verify_claims.py run`, 53 VERIFIED, 12 LEAD,
4 UNVERIFIABLE, 2 WRONG) found two wrong claims. Both are struck in place above and corrected beside the
strike. The step-3 seed sentence was written before the pre-registration fixed four seeds. The weekly ratio
was read off k=1 alone. Neither changes the verdict: the decision rule is the pre-registration's, and the
weekly k=1/k=2 cells pass the 0.05 bar. The verify run is repeated on the corrected text.*
