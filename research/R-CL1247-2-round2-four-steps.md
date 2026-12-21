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

**Four-step: step 1 of 4**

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
