# CL-1247, second reading: a liveness deadline that learns nothing from outages AND keeps a business-day store green over its weekends

Cluster F20-HEALTH-ESTATE, engineering row. Session A10, worktree wt-A10, 2026-12-11. The first reading
(`research/R-CL1247-alive-deadline-outages.md`, A1, built 66a92c57 on Hussain's "adopt", addendum 1687) was
REVERTED at 0945615a on his "yes to a" (addendum 1730): it ambered the cross-asset panel every weekend. This
note is the redo amos-assistant routed (2026-12-11): four steps, calendar stores in the gate, the CL-780
tests kept green, built PROVISIONAL and returned through amos-assistant.

**Four-step: step 4 of 4**

(An engineering row returned PROVISIONAL, not a ruling ask; the marker moves to step 4 with the results,
the simulation leg and the Agreement line.)

## Route (R4, with file and quote)

The claim: A1 ambers a business-day store on healthy weekends. Step 1, our own data: the CL-780 suite went
red on the tip after 66a92c57, `tests/test_cl780_panel_alarm_adopted.py`
`test_the_panels_own_history_raises_no_false_amber` (q4 ambers at looks 21, 25, 30, 33, 34) and
`test_a_four_day_holiday_look_reads_green` (q5 AMBER). Step 2, the failing thing's docstring, A1's
`ExclusionReplay` in `scripts/mc_cl1247_alive_deadline.py`: *"a spacing above the limit in force when it
closed is held out; ADMIT_RUN held out in a row are admitted together (a change of cadence)."* A weekend
spacing (3 d) is above a limit built mostly on 1-day spacings and weekends never come three in a row, so
every weekend after the first six spacings is held out for good and the limit collapses to about 1.5 d.
Step 4, who consumes it: `store_liveness.ADOPTED_STORES` (the panel at component 19), judged by
`run_health_checker.alive_step`. Clause (a): two owners contradicted (CL-1247's test wanted the presence
deadline under 2.0 d; CL-780's wanted the panel green at 4.0 d); the contradiction was the finding, and the
step skipped first time was drill step 13's "misses no scenario the research covered": run 1 and run 2's
worlds carried no calendar store.

## Differential

- **K1, the exclusion cannot tell a recurring calendar gap from an outage.** Predicts: on the panel history
  every held-out spacing is a 3 or 4 d weekend or holiday, none an outage. Measured (scratchpad replay of
  `PINNED`): yes, all held-out spacings are 2.99 to 4.00 d.
- **K2, the panel's history itself contains outages A1 rightly removed.** Predicts: some held-out spacings
  fall on weekdays. Measured on the live store: the panel's 43 spacings, reconstructed backward from its
  last write (2026-12-10 15:10Z), put all 44 writes on Monday to Friday UTC (8, 9, 9, 10, 8); every long
  spacing straddles a weekend. K2 is refuted.

## Gap

What is missing: a rule that keeps an OUTAGE out of a store's limit without treating the store's own
recurring calendar (weekends, holidays) as one. What the system does today (A0 since the revert): every
closed spacing, outage or weekend, enters the limit; the presence store's 21-day outage still leaves it a
roughly 4-day deadline, so CL-1247 is open exactly as first logged.

## Classification

Health checker. No money, venue order, universe, compliance, s51 or s46.3 amendment, append-only rewrite or
external send. A policy moves in a health check's decision (which spacings set the limit, and in which
clock). No new number: the escalation margin is the estate's three ambers to RED
(`amos_health_checker_v10.yaml`:164, *"three consecutive ambers on one metric = red"*), the dark-day floor
is BASELINE_FLOOR (20), the holidays are `runtime/session_calendar.us_market_holidays`. Returned
PROVISIONAL because the rule Hussain ruled (A1, addendum 1687) is not the rule this builds.

## Pre-mortem

Assume this failed in a month. (1) The calendar arm read a store's dark weekdays from too few writes and
paused the age of a 7-day store on a weekday it happened not to write: the gate's daily and hourly worlds
are 7-day writers and count detection. (2) The escalation arm let short outages (under limit + 3 d) widen
the limit a little each time, a slow ratchet: the gate's k=2 cells carry outages from 5 d. (3) A store
written on a venue calendar other than the US one (UK, crypto 24/7 with maintenance windows) gets the US
holidays wrong: the calendar arm applies them only to a store dark on exactly Saturday and Sunday, and the
UK case is stated as a limit. (4) The PINNED panel world in the CL-780 tests is calendar-shifted (its
writes fall Wednesday to Sunday, T0 a Friday): an arm that hard-codes Saturday and Sunday would pass live
and fail there, so the calendar arm reads dark weekdays from the store, not from a fixed list.

## Own measurement (derived from data, live tree, 2026-12-11)

Replay of `data/health/alive_baselines.json` with `alive_last_write.json` (scratchpad `f20b/wd.py`): of
156 stages with six or more spacings, 6 have no reconstructed weekend write; two are the panel stores
(`cross_asset_panel.json` 43 spacings, `cross_asset_panel_i2.json` 42), both Monday to Friday only, A0
limits 4.12 and 4.18 d. 16 stages carry three or more spacings between 2.5 and 4.5 d. The PINNED list in
`scripts/mc_cl780_2_panel_alarm.py` is the first 37 of the live panel's 43 spacings (checked equal to six
places).

Feasibility, disclosed (drill step 23's lesson from run 1: check each bar against the healthy rule first;
no arm is scored by this): on PINNED, A0 q4 no amber, q5 limit 4.287 d; A1 q4 ambers [21, 25, 30, 33, 34],
q5 limit 1.531 d; the escalation arm q4 no amber, q5 limit 4.287 d. On a synthetic daily store with one
21.09 d outage: A0 3.313 d, A1 1.094 d, escalation 1.094 d.

## Sources (graded)

Fetched 2026-12-11 by a research-leg agent. V = verbatim from a fetched page; S = search summary only;
abstract-only where marked. The earlier note's table (Atalay et al. 2020, A; Wheeler 2014, B against
removal; JMP, C) stands and is not repeated.

| Grade | Source | Quote | Bears on |
|---|---|---|---|
| A | Buckingham-Jeffery, Morbey, House, Elliot, Harcourt and Smith (2017), BMC Public Health 17:477, doi 10.1186/s12889-017-4372-y (abstract only) | V: "These regular effects are further complicated by the impact of public holidays." 7-day and working-day moving averages "were unable to account for all these effects," "which led to misleading smoothing curves." | FOR modelling the calendar, holidays included (daily surveillance counts, not write spacings): arm C |
| A | Jones-Farmer, Woodall, Steiner and Champ (2014), JQT 46(3):265-280 (abstract only) | V: Phase I covers "assessing the stability of the process" and "selecting an appropriate in-control model" | Choosing the in-control model (here: the clock) is Phase I work; silent on removal as read |
| A | Montgomery and Mastrangelo (1991), JQT 23(3):179-193 (publisher 403) | S: unmodelled structure causes "a dramatic increase in the frequency of false alarms"; model it and chart the residuals | FOR modelling structure (serial dependence, not calendar) |
| B | SAS/QC User's Guide, SHEWHART, "Strategies for Handling Autocorrelation" (SAS sells SAS/QC) | V: "There is considerable disagreement on how to handle autocorrelation in process data." | The literature is split on modelling vs. tolerating structure |
| B | Wheeler, "Individual Charts Done Right and Wrong", Quality Digest 2010 (SPC Press sells books and training) | V: "We do not have to prequalify our data prior to placing them on a chart." | AGAINST excluding points at all: the source arguing the other way, against both C and E's removal |
| B | Wheeler, "Rational Subgrouping", Quality Digest 2015 (same seller) | V: "the way the data are organized into subgroups must be matched with the structure present in the data." | FOR organising the data on the known calendar: arm C |
| B | McNeese, "When to Calculate, Lock, and Recalculate Control Limits", SPC for Excel 2011 (sells SPC for Excel) | V: "if you know the reason for the out of control point, then delete it from the calculations." | Exclude only with a KNOWN cause: arm E's escalation is the checker's own recorded cause |
| C | Dudley and Michelson, JMP blog 2026-09-08 (JMP sells SPC software) | V: "if you can't find a cause, leave the data in. That unexplained variation is part of your process, and removing it would give you artificially narrow limits" | Same rule as McNeese, and the panel's failure exactly: A1 removed weekends with no cause |

Scope (what the sources do not settle): none charts the spacing between events on a deterministic calendar;
no source quantifies the moving-range effect of a 1-1-1-1-3 day cycle; the peer-reviewed bodies (Jones-Farmer,
Montgomery and Mastrangelo) were not read past their abstracts. Decided on A: model the structure where it
is known (C). Shaped by B: exclude only on a known cause (E). Not leaned on: C.

## Pre-registration (committed BEFORE the gate `scripts/mc_cl1247_2_calendar.py` exists)

This is the THIRD trial on CL-1247 and is counted as one: runs 1 and 2 (ADOPT NEITHER) and the A1 build
that a ruling took and a ruling reverted. It asks a new question, calendar stores, which runs 1 and 2 did
not carry.

**The world.** Run 1's (`scripts/mc_cl1247_alive_deadline.py` at cdbfabd9, imported, unchanged): a nightly
look at 03:00 UTC skipped with probability 0.03, each look through the SHIPPED `AliveBaselines.observe`;
60 days of history with k = 0, 1, 2 outages of 5 to 21 days; day 0 is anchored at 2026-01-05 00:00 UTC (a
Monday) so weekdays are real. Cadences: run 1's hourly, daily, weekly, and NEW **bizday**: one write each
Monday to Friday at a uniform hour 14:00 to 22:00 UTC, none on a US market holiday
(`session_calendar.us_market_holidays`). Scenarios P-OUTAGE, T-HEALTHY and C-SLOWER as in run 2 (change at
day 60, run to day 150, ambers counted days 120 to 150; for bizday, "slower" is every other business day).

**The arms.** A0 as built. A1 the reverted exclusion replay (reported). **C, calendar-aware:** spacings and
the look's age are measured in the store's ACTIVE days, time on its dark weekdays not counted; a weekday is
dark when the store's reconstructed writes number at least BASELINE_FLOOR (20) and none fell on it (UTC);
where the dark set is exactly Saturday and Sunday, US market holidays are dark too; below the floor the
clock is calendar days. The limit is A1's exclusion replay over active-day spacings. **E, escalation
exclusion:** calendar days; a closed spacing x is held out when x > d + 3, d the XmR limit in force when it
closed (it was past its limit for more than three nightly looks: the three ambers that make a RED); ADMIT_RUN
(3) held out in a row are admitted as a change of cadence; otherwise as A0.

**The bars, on every one of the three seeds.**
(i) Detection: for hourly, daily and bizday, P-OUTAGE detection by look 3 at k = 1 and 2 at least 0.90 x the
same arm's k = 0 detection (run 2's bar, kept).
(ii) Healthy: T-HEALTHY false-amber looks <= 1%, every cadence including bizday (run 1's bar, kept).
(iii) Change: C-SLOWER ambers in days 120 to 150 <= the larger of 0.05 and A0's own share on the same cell
and seed. Changed from run 2's flat 0.05 because run 2 measured that no XmR arm, the shipped one included,
meets 0.05 on a weekly store whose cadence halves (A0 0.22): this row is about outages, and the bar becomes
"no worse than shipped" there. Stated here, before the run.
(iv) The CL-780 panel, hard: every look of q4 (PINNED[i] as the age against PINNED[:i], i = 20..36) below
the arm's limit, and q5 (age 4.0 d against all of PINNED) below it, in the CL-780 world (T0 =
1,800,000,000, writes reconstructed backward from T0, look at T0 + age).

**Seeds.** Fixed 1247 and 20261210; one fresh seed distinct from both and from 58123 and 66407, chosen when
run. 200 timelines per cell per seed.

**Decision rule (fixed now).** ADOPT C if it meets (i) to (iv) on all three seeds (preferred: on a
business-day store it gives the tighter deadline); else E if it does; else neither, CL-1247 stays OPEN and
there is no fourth run on this question. A0 and A1 are reported, deciding nothing.

**What is NOT claimed.** The world is synthetic and the holiday list is the one the calendar arm also uses,
so bizday measures the arm with a correct calendar, not a wrong one. No store's real write times are
replayed beyond the PINNED panel.

## Results, run 3, against the pre-registration at cd14a403 (gate committed alone at 75842ec4)

Run 2026-12-11 by `py -3.14 scripts/mc_cl1247_2_calendar.py --seed 91247 --out
artifacts/mc_cl1247_alive_deadline/run3.json` (fresh seed 91247, distinct from 1247, 20261210, 58123 and
66407; 200 timelines per cell per seed). Before the run, one crash-only smoke of 12 timelines; no arm scored.

| Arm | Panel (iv) | What fails, by seed 1247 / 20261210 / 91247 |
|---|---|---|
| A0 (as built) | PASS (q5 limit 4.287) | detection after outages, every seed (hourly k=1 0.15 to 0.20, daily 0.00 to 0.03) |
| A1 (reverted) | FAIL q4 [21, 25, 30, 33, 34] | bizday false ambers 0.08 to 0.12 of looks, bizday change 0.13 to 0.22, every seed |
| C (calendar-aware) | FAIL q4 [25, 33], q5 age 2.67 active d > limit 1.08 | panel, every seed; daily k=2 0.525 / 0.490 (seeds 1 and 2); weekly change 0.228 > A0 0.222 |
| E (escalation) | PASS (q5 limit 4.287) | weekly change 0.2255 / 0.2267 / 0.2287 against A0 0.2217 / 0.2221 / 0.2244; daily k=2 0.510 / 0.470 against 0.513 / 0.500 (seeds 1 and 2); bizday detection against a k=0 base of 0.005 to 0.010 |

E, seed 91247: hourly detection 1.000 / 0.995 / 0.965 at k = 0 / 1 / 2 (A0 1.000 / 0.160 / 0.000); daily
0.600 / 0.565 / 0.570 (A0 0.600 / 0.010 / 0.000); no false amber in any cell; passes every bar but the
weekly change one.

**VERDICT by the rule fixed at cd14a403: ADOPT NEITHER.** No fourth run on this question. CL-1247 stays OPEN;
nothing is built.

### What it means, deciding nothing

- **C fails where the calendar is not the one it knows.** In the CL-780 world the panel's writes fall
  Wednesday to Sunday, so its dark days are Monday and Tuesday and no holiday list applies; the 4.0 d holiday
  spacing reads as 2 active days, A1's replay holds it out, and the limit falls to 1.08 active days. A
  calendar arm needs a store's real holiday calendar, which a store does not declare. The A-graded source
  (Buckingham-Jeffery et al.) says the same thing from the other side: day-of-week correction alone misleads
  without the holidays.
- **E passes the panel and restores detection after outages**, and fails on three things: the weekly change
  bar by 0.004 to 0.006 of looks (about one extra amber in 250; "no worse than shipped" was set strict); daily
  k=2 by 0.003 and 0.03 on two seeds; and bizday detection held to a k=0 base of 1 or 2 timelines in 200.
- **The bizday detection bar was infeasible for every arm, and that is mine again (drill step 23, the same
  step as run 1).** The planted outage starts on day 60, a Friday; a business-day store's first three looks
  after it are Saturday, Sunday and Monday, when nothing is due, so no honest arm can detect by look 3 (A0
  0.000 to 0.010). The bar measured the weekend, not the rule. I checked q4 and q5 for feasibility before
  pre-registering and did not check the new cadence's detection cell. The bar is not moved.
- For Hussain, through amos-assistant: take E on this evidence (it is the one arm that keeps the panel green
  and restores detection after outages, failing only near-ties against the shipped rule and an infeasible
  cell), or leave CL-1247 open. A1 was taken on evidence once and reverted; that history is the reason this
  goes to him and is not built.

**Simulation leg:** scripts/mc_cl1247_2_calendar.py (record artifacts/mc_cl1247_alive_deadline/run3.json; NOT ADOPTED)

## Reconciliation

Code (A0, after the revert): every spacing sets the limit. Vault: CL-1247 is open, A1 ruled then reverted
(1687, 1730). Research: the A-graded sources say model a known calendar, holidays included; the B-graded ones
say exclude only on a known cause; Wheeler says exclude nothing. They disagree because each assumes something
this estate does not have: the modelling sources assume the calendar is known, and here it is read from the
store and is wrong in a shifted world; Wheeler assumes enough data that an outlier barely moves the limit,
and a 21-day outage among 57 daily spacings moves it from about 1.1 to 3.3 d.

**Agreement:** the simulation and the live replay agree that outages inflate the deadline and that E undoes
it while keeping the business-day panel green; the sources split (model the calendar, exclude on a known
cause, exclude nothing), and the simulation sides against modelling a calendar read from the store (C failed
the panel). The verdict is ADOPT NEITHER under bars two of which were near-ties or infeasible; that
disagreement between the evidence and the verdict is recorded, not resolved, and goes to Hussain.

## PROVISIONAL build of arm E (R-CL1247-2), dated 2026-12-11 ~19:45Z, session A10

*Routing.* amos-assistant, 2026-12-11, relaying Hussain's standing instruction that an open ruling never
stops a build: "R-CL1247-2: build arm E (hold a spacing out only if it reached RED) provisional, as your
recommendation, and close." The pre-registered verdict above (ADOPT NEITHER) is NOT changed and is not
re-scored. This build goes OVER it as a recommendation, and Hussain confirms or reverts it. The revert is
`alive.AliveBaselines.deadline` reading the plain XmR limit again: one function body.

**Recommendation and its reason.** E. It is the one arm that keeps the CL-780 panel green and restores
detection after outages: hourly k=1/k=2 0.995/0.965 against the shipped 0.160/0.000, and daily
0.565/0.570 against 0.010/0.000 (seed 91247). Where it fails the bars, it fails by near-ties: weekly
change +0.004 to +0.006 of looks, daily k=2 −0.003 and −0.03 on two seeds. Its one other failure is a cell
that every arm fails because no arm could pass it (bizday detection by look 3).

**Break-test, the seven items, against E:**
- *Reused holdout.* Run 3's seeds were 1247 and 20261210 (reused from runs 1 and 2) plus fresh 91247; E
  passes on the fresh seed exactly as on the reused ones (table above). Holds.
- *Hindsight labels.* E's outage label (x > d + 3) is computed from the limit in force when the spacing
  closed, replayed in recorded order. It uses no later spacing. Holds.
- *Small N per cell.* 200 timelines per cell per seed. The bizday k=0 detection base is 1 or 2 timelines
  in 200, and that cell is declared infeasible, not passed. Holds, with that cell excluded.
- *Uncounted trials.* This is trial 3 on CL-1247, counted in the pre-registration. Choosing E after an
  ADOPT NEITHER verdict is a fourth decision on the same evidence, and it is declared here as such. No
  fourth simulation run.
- *Cost differences.* None: a health check, no fill or fee.
- *A settled ruling it re-opens.* Addendum 1687 ("adopt" A1) was superseded by 1730 ("yes to a", revert
  and redo). E is the redo 1730 asked for. It returns PROVISIONAL to Hussain and does not re-open 1687.
- *An existing module it duplicates.* `xmr_limit` and the replay live in `alive.py` alone. The gate's
  copies stay in `scripts/` as the simulation's record. Holds.

**Live replay (derived from data: `data/health/alive_baselines.json` and `alive_last_write.json`, live
tree, read-only, 2026-12-11 ~19:40Z).** Of 156 stages with a limit, 21 change and every one tightens.
None loosens. At the wall-clock moment of the replay (not a nightly look):
- `c11`/`c13` `presence_records.json` move from 4.00 to 1.58 d at age 3.11 d. The store is a daily writer
  (its last 24 spacings are 0.96 to 1.03 d, apart from one 4.01 d spacing kept inside the margin), so 3.11 d
  is a stall the shipped rule reads GREEN. That is CL-1247's own case.
- `harness_runs_sources.jsonl` moves from 10.70 to 4.69 d at age 9.62 d. Its last spacing was a 21.06 d
  outage.
- Fourteen nightly-written `data/health/*` stores move from about 1.7 to about 1.3 d. At a nightly look
  their age is about one day, so they read GREEN unless a nightly is missed, and a missed nightly is now
  caught one look sooner. Stated as a margin that narrowed, not as a measured false-amber rate.

**Note readiness, stated.** `tools/ask_readiness.py` reads this note NOT READY. Steps 1 to 3 have no
'Step k' heading, and the sections that carry them landed in the same commit as the pre-registration
(cd14a403), so they fail O1 and O3. Renaming the headings cannot cure that, because O3 is a fact of the
commit history. The skipped step is the four-step order (strict, one commit each, memory of 2026-11-18).
It goes to amos-assistant with the build.

**Simulation leg:** scripts/mc_cl1247_2_calendar.py (record artifacts/mc_cl1247_alive_deadline/run3.json),
unchanged. No new run.

**Agreement (this build):** the simulation and the live replay agree that E tightens only outage-inflated
deadlines (21 of 156 live stages, none loosened) and keeps the panel green. They disagree with the
pre-registered verdict, which the near-ties decided. The build follows the evidence over the verdict, as
a provisional that Hussain confirms or reverts.
