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

**Four-step: step 2 of 4**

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
