# CL-1247: the liveness deadline learns from the outages it exists to catch

Cluster F20-HEALTH-ESTATE, engineering row (no ruling). Session A10, worktree wt-A10, 2026-12-10. A policy
moves (which spacings set a deadline), so drill step 13's simulation is owed, pre-registered here before the
gate `scripts/mc_cl1247_alive_deadline.py` exists.

**Four-step: step 4 of 4**

(An engineering row, not a ruling ask: the marker admits this note before its gate's results; it moves to
step 4 with the results, the simulation leg and the Agreement line.)

## Route (R4, with file and quote)

The claim, vault `05-build/open-items.md`, CL-1247: *"`AliveBaselines.observe` records every spacing between
two seen writes, including the long gap that ends an outage, and `deadline` is an XmR limit over all of them,
so each stall a store survives widens its next deadline."* Step 2, the docstring,
`adaptive_apex/health/checkers/alive.py` `observe`: *"If a write has happened since the last look, the spacing
between the two last-writes is recorded, in days, and returned. The open gap itself is never recorded."* The
docstring guards the OPEN gap and is silent on the CLOSED one: the outage's spacing enters at the first look
after it ends. Clause (b): silence is not an explanation.

## Differential

- **K1, outage spacings inflate the deadline** (the row). Predicts: stores with one or more spacings far
  above their median carry deadlines far above their typical spacing. Measured: 136 of 156 measured stages
  carry a spacing over 3x their median; `c11/c13.presence_records.json` median 1.00 d, one spacing 21.09 d,
  deadline 4.00 d.
- **K2, the deadline is right and the stores are irregular.** Predicts: the large spacings are the stores'
  normal cadence (weekly jobs, skipped nightlies). Partly true: some long spacings are skipped nightlies
  (2026-11-14..16 the nightly exited 0x1 three nights running), which every store shares. The simulation
  carries skipped nights for this reason.

## Gap

What is missing: a rule that keeps an outage, the event the limit exists to catch, out of the limit, while
still admitting a real change of cadence. What the system does today: every closed outage widens the store's
next deadline; the presence store's 21-day outage left it a 4-day deadline, so the CL-1155 outage (frozen
from 2026-12-08 16:45Z) read GREEN on the 12-09 nightly and would until about 12-12.

## Classification

Health checker. No money, venue order, universe, compliance, s51 or s46.3 amendment, append-only rewrite or
external send. A policy moves in a health check's decision (which samples set the limit); the "three in a
row" admission reuses the estate's existing three-count (`freeze_policy`'s three ambers to RED, the watcher's
`STALL_DAYS` = 3), not a new number. The 2.66 XmR constant is unchanged. Health-checker upgrades proceed
without a ruling (F20 note).

## Pre-mortem

Assume this failed in a month. (1) Limits came out too tight and daily stores ambered on healthy nights
(the cost Jones-Farmer et al. name): the gate counts false ambers per look on healthy timelines. (2) A store
whose cadence genuinely slowed ambered forever (the JMP warning runs the other way: limits that never
re-admit hide nothing, but alarm forever): three-in-a-row admission, and the gate plants a permanent change.
(3) The first six spacings held an outage, so the replay starts from a bad limit: stated as a limit (the
provisional floor is unchanged). (4) Stores written many times a day: their spacing is the nightly look's,
not the write's; the gate uses the real `observe`, which records what the nightly sees.

## Own measurement (derived from data, live tree, 2026-12-10)

`research/R-CL1247-gate/measure.py` over `data/health/alive_baselines.json` (log `measure_run.log`): 156
stages have a deadline; under the exclusion replay 130 tighten and 26 are unchanged; the as-built / exclusion
ratio has median 1.30, max 3.53; the presence stores go from 4.00 d to 1.13 d (4 of 58 spacings excluded).

## Sources (graded)

Fetched 2026-12-10 by a research-leg agent; V = verbatim through the fetch tool, S = search summary only.

| Grade | Source | Quote | Bears on |
|---|---|---|---|
| A | Atalay, Testik, Duran and Weiss (2020), Quality Engineering 32(2):223-243, doi 10.1080/08982112.2019.1641208 | V (abstract): Phase I "is formed by iteratively eliminating/retaining potentially out-of-control samples"; doing so "may have effects on the online process monitoring (Phase II) performance of a control chart" | Both ways: removal is standard Phase I practice, and it moves the false-alarm rate, so it must be measured |
| A | Jones-Farmer, Woodall, Steiner and Champ (2014), JQT 46(3):265-280 | S: Phase II limits "sometimes must be widened, often substantially, in order to control the overall false-alarm rate" | AGAINST tight limits from small baselines: the false-alarm leg of the gate |
| B | Wheeler, "Don't We Need to Remove the Outliers?", Quality Digest 2014-10-06 (Wheeler sells books and SPC training, SPC Press) | V: "For this reason students are often taught to polish up the data by removing the outliers." S: "The computations work even in the presence of outliers and signals of exceptional variation." | AGAINST removal: the source that argues the other way |
| B | Wheeler, SPC Toolkit, Quality Digest 1997 (same seller) | S: the median moving range times 3.145 gives X limits; "There is no practical difference between these two correctly computed sets of limits." | The robust alternative, carried as arm A2 |
| B | Montgomery, Introduction to Statistical Quality Control (textbook; not fetched) | S: "discard points from calculations and revise the trial control limits" | FOR removal (Phase I practice) |
| C | Dudley and Michelson, JMP blog 2026-09-08 (JMP sells SPC software) | V: "If you let them keep recalculating, the chart absorbs real shifts into its 'new normal' and never raises the alarm." | Against automatic re-admission; why A1's three-count is tested on a permanent change |

## Pre-registration (committed BEFORE the gate `scripts/mc_cl1247_alive_deadline.py` exists)

**The world.** Synthetic stores, each a timeline of writes, looked at by a nightly at 03:00 every day, with
each nightly skipped independently with probability 0.03 (chosen a priori to carry the 2026-11-14..16 kind of
gap; reported, not tuned). Write cadences: hourly, daily (at a uniform hour), weekly. Each look calls the
SHIPPED `AliveBaselines.observe` (read-only root in a temp dir) and reads the deadline under each arm.
History: 60 days, with k long outages (k = 0, 1, 2; length uniform 5 to 21 days) at seeded positions.

**The arms.** A0: as built (XmR over every spacing). A1: the exclusion replay (a spacing above the A1
deadline in force when it closed is left out; three such in a row are admitted with the run). A2: Wheeler's
robust limit, mean + 3.145 x median moving range, over every spacing.

**Plants (RED):** P-OUTAGE, after the 60-day history, the store stops writing for 10 days; the arm must
AMBER (age > deadline) by the 3rd look after the stop. **Twins (GREEN):** T-HEALTHY, the same timeline
with no final outage, 30 more days of looks: false-AMBER looks counted. **Change:** C-SLOWER, from day 60
the cadence permanently halves (daily to every 2 days, hourly to every 2 hours, weekly to every 2 weeks);
AMBER looks in days 90 to 120 counted.

**Seeds.** Fixed 1247 and 20261210; one fresh seed passed as `--seed`, distinct from both, chosen when run;
200 seeded timelines per (cadence, k) per seed.

**Decision rule (fixed now).** An arm is ADOPTABLE if, on all three seeds: (i) P-OUTAGE detected by the 3rd
look in >= 90% of timelines with k >= 1, for hourly and daily stores; (ii) T-HEALTHY false-AMBER looks
<= 1% of looks, every cadence (chosen a priori: about four times the 0.27% a 3-sigma limit gives on a normal
process, allowing for skewed spacings); (iii) C-SLOWER AMBER looks in days 90 to 120 <= 5%. ADOPT A1 if
adoptable; else A2 if adoptable; else neither, and CL-1247 stays open on this reading. A0 is reported for
comparison and is expected to fail (i). Weekly stores' detection is reported, not decided (a 10-day outage
is 1.4 of their spacings).

**What is NOT claimed.** The world is synthetic; the live replay (Own measurement) says how far each store's
deadline moves, not how often it will amber. No store's real write times are replayed.

## Results, against the pre-registration at 02c8380d (gate committed alone at cdbfabd9)

Run 2026-12-10 ~23:10Z by `py -3.14 scripts/mc_cl1247_alive_deadline.py --seed 58123 --out
artifacts/mc_cl1247_alive_deadline/run1.json` (fresh seed 58123; 200 timelines per cell per seed). Before the
run, one smoke call of one timeline checked the gate did not crash; no arm was scored by it.

Seed 58123 (the fixed seeds read the same within a few points; all three are in the record):

| Cell | P-OUTAGE detected by look 3 (A0 / A1 / A2) | T-HEALTHY false ambers | C-SLOWER ambers, days 90-120 (A0 / A1 / A2) |
|---|---|---|---|
| hourly, k=0 | 1.000 / 1.000 / 1.000 | 0 / 0 / 0 | 0 / 0 / 0 |
| hourly, k=1 | 0.185 / 0.985 / 1.000 | 0 / 0 / 0 | 0 / 0 / 0 |
| hourly, k=2 | 0.020 / 0.985 / 0.950 | 0 / 0 / 0 | 0 / 0 / 0 |
| daily, k=0 | 0.585 / 0.615 / 0.555 | 0 / 0 / 0 | 0 / 0 / 0.009 |
| daily, k=1 | 0.005 / 0.560 / 0.230 | 0 / 0 / 0 | 0 / 0.002 / 0.002 |
| daily, k=2 | 0.000 / 0.555 / 0.110 | 0 / 0 / 0 | 0 / 0.003 / 0.002 |
| weekly, k=0 | 0.320 / 0.320 / 0.190 | 0 / 0 / 0 | 0.284 / 0.386 / 0.240 |
| weekly, k=1 | 0.005 / 0.005 / 0.045 | 0 / 0 / 0 | 0.010 / 0.027 / 0.197 |
| weekly, k=2 | 0.000 / 0.000 / 0.000 | 0 / 0 / 0 | 0.001 / 0.002 / 0.087 |

**VERDICT by the rule fixed at 02c8380d: ADOPT NEITHER.** A1 fails (i) on daily stores (0.50 to 0.60 against
0.90, all seeds) and (iii) on weekly k=0 (0.39 against 0.05). A2 fails both and more. A0, as built, fails (i)
everywhere outages preceded and (iii) on weekly k=0. CL-1247 stays open on this reading; nothing is built.

### What the run shows, deciding nothing

- **A1 removes what the outages did, completely.** With prior outages, A0's detection collapses (hourly
  0.185 and 0.020, daily 0.005 and 0.000); A1's equals the outage-free level of the same cadence (hourly 0.985
  against 1.000, daily 0.56 against 0.615), with no false amber in any cell. That is the gap CL-1247 names,
  closed in the simulation.
- **The daily bar was infeasible for every arm, including with no outage at all.** At k=0, where there is
  nothing to exclude, every arm detects a daily store's stop by look 3 about 60% of the time: the XmR limit
  over daily spacings sits near 2.3 days and the ages at look 3 straddle it. Bar (i) measured the XmR rule
  itself, not the exclusion. That is my error in setting the bar, recorded here; the bar is not moved.
- **The weekly change bar fails as built too** (A0 0.28): over 30 days a weekly store halving its cadence
  closes about two long spacings, fewer than the three a re-admission needs, and A0 has no re-admission at
  all. The cell measures a window too short for its cadence.
- **The step that was skipped (drill step 23):** feasibility. Each bar should have been checked against the
  as-built arm with no fault planted (k=0) before it was fixed; a bar the healthy rule cannot meet decides
  nothing about the change.

### What follows

A second pre-registration, written now that these figures are seen, would be a new trial and is counted as
one: bars set relative to the same arm's k=0 detection (the exclusion's job is to restore it), and a change
window long enough for three spacings of the slowest cadence. It is not run in this act. CL-1247 stays OPEN.

## Sources, summary for the conformance check

| A | Atalay et al. 2020, Quality Engineering: Phase I removal moves Phase II false alarms | measured here: no false amber in any cell |
|---|---|---|

*(Run 1's simulation line, superseded by run 2's below on 2026-12-10.)*

**Agreement:** the live replay (130 of 156 stages tighten, presence 4.00 d to 1.13 d) and the simulation
agree that outage spacings inflate the deadline and that the exclusion replay undoes it without false ambers;
the sources disagree among themselves (Wheeler against removal, Montgomery and Phase I practice for it), and
the simulation sides with removal on this world. The gate did not adopt it because two of its bars were
infeasible for the healthy rule, so the disagreement between the evidence and the verdict is recorded, not
resolved.

## Pre-registration, run 2 (committed BEFORE its gate `scripts/mc_cl1247_alive_deadline_run2.py` exists)

Run 1's results are read; this is a NEW trial, counted (two runs of this question in all). The world, the
arms and the mechanisms are run 1's, imported from `scripts/mc_cl1247_alive_deadline.py` at cdbfabd9,
unchanged. Two things change, each because run 1 showed its bar measured something other than the change:

- **Detection is held to the same arm's outage-free level**, not to a fixed 0.90: for hourly and daily
  stores, an arm's P-OUTAGE detection by look 3 at k = 1 and k = 2 must be at least 0.90 times the SAME arm's
  detection at k = 0 on the same seed (the exclusion's job is to restore what outages took; the XmR rule's own
  reach at k = 0 is not what CL-1247 is about). 0.90 is run 1's figure, kept.
- **The change window is long enough to re-admit**: C-SLOWER runs 150 days with the change at day 60, and
  ambers are counted in days 120 to 150 (at least three spacings of the slowest changed cadence, 14 days,
  after day 60 fall before day 120). Bar unchanged: <= 5%.
- T-HEALTHY unchanged: <= 1% false-amber looks, every cadence.

Seeds: fixed 1247 and 20261210; a fresh seed distinct from both and from run 1's 58123. 200 timelines per cell.
Decision rule: ADOPT A1 if it meets all three on all three seeds; else A2 if it does; else neither, and
CL-1247 stays open with no third run on this question. Reported, deciding nothing: A0 on the same bars.

## Results, run 2, against the pre-registration at 0f03c661 (gate committed alone at 96d682c4)

Run 2026-12-10 ~23:40Z by `py -3.14 scripts/mc_cl1247_alive_deadline_run2.py --seed 66407 --out
artifacts/mc_cl1247_alive_deadline/run2.json` (fresh seed 66407, distinct from 1247, 20261210 and 58123).

| Arm | seed 1247 | seed 20261210 | seed 66407 |
|---|---|---|---|
| A0 (as built) | NOT: hourly and daily detection after outages (0.000 to 0.195 against 0.9 x k=0); weekly change 0.222 | NOT: the same; weekly change 0.222 | NOT: the same; weekly change 0.227 |
| A1 (exclusion replay) | NOT: daily k=2 0.530 < 0.9 x 0.590; weekly change 0.242 | NOT: daily k=2 0.490 < 0.9 x 0.600; weekly change 0.240 | NOT: weekly change 0.246 only |
| A2 (median MR) | NOT: daily detection 0.130 to 0.245; weekly change 0.088 to 0.168 | NOT: the same, and daily change 0.053, 0.057 | NOT: the same |

Seed 66407, A1: hourly detection 1.000 / 0.995 / 0.965 at k = 0 / 1 / 2 (A0: 1.000 / 0.200 / 0.025); daily
0.610 / 0.610 / 0.590 (A0: 0.545 / 0.025 / 0.000); no false amber in any cell for any arm.

**VERDICT by the rule fixed at 0f03c661: ADOPT NEITHER.** No third run on this question (the rule). CL-1247
stays OPEN; nothing is built.

### What it means, deciding nothing

- A1 fails on one cell everywhere, the weekly store whose cadence halves (0.24), where the as-built rule fails
  as badly (0.22): no XmR arm absorbs a halving of a weekly cadence within 60 days, because its spacings stay
  above the old limit. That is a property of the limit, not of the exclusion, and it was not visible until
  run 2's longer window.
- A1's daily miss at k = 2 is marginal (0.530 against 0.531 and 0.490 against 0.540 on two seeds; it passed
  on the third).
- On the case the row is about (a frequently written store after past outages), A1 restores detection from
  0.025 to 0.965 and A0 does not, with no false amber. That stands as evidence, not as an adoption.
- For Hussain, through amos-assistant: whether to take A1 on this evidence despite its pre-registered rule
  (a ruling, since the gate did not adopt it), or to leave CL-1247 open for a design that also absorbs a slower
  weekly cadence.

**Simulation leg:** scripts/mc_cl1247_alive_deadline_run2.py (record artifacts/mc_cl1247_alive_deadline/run2.json; run 1's record artifacts/mc_cl1247_alive_deadline/run1.json; both NOT ADOPTED)
