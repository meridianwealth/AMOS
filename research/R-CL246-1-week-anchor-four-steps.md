# R-CL246-1 — which day the breadth screen leg's weekly mark falls on (four steps)

F76-BREADTH-RULING-WORDS, row CL-246. Session A4, worktree wt-A4, 2026-12-21. The self-resolved PROVISIONAL R-CL246-1
(addendum 1244) had no four-step note, and F76's close F76-20261129T183102Z-359 came back NOT_CLOSED on that (check A:
*"R-CL246-1: self-resolved, and no note the build cites carries it, so its four steps are not shown"*). This note is
those four steps, each in its own commit. The ruling itself, BH at q 0.15 read weekly (dated note under addendum 1232),
is Hussain's and is not re-asked (R2): only the day the week turns is in question.

~~Four-step: step 3 of 4~~ (struck 2026-12-21 at step 4: the note now carries all four steps)

**Simulation leg:** scripts/mc_rcl246_1_week_anchor.py

~~Agreement: pending the step-4 results~~ (struck 2026-12-21: the agreement is stated with the round-2 results, section 6)

## 1. Step 1 — the claim routed, then every option broken alone on our store

### 1.1 The claim, with its file and its quote (R4)

`adaptive_apex/research/breadth_admission.py`, `week_mark`: *"The weekly mark a reading on `as_of` stands on: the
Monday (ISO 8601 week start) of `as_of`'s own week. Looks dated before it are read"* and *"The Monday is chosen a priori
(ISO's week)."* The ruling's words are *"read weekly"*; they name no day. So the claim is that the Monday is a choice the
ruling did not make, and it needs its four steps.

Routed: step 1 (our own data) answers what each option costs, below. Step 2 (the docstring) says the Monday is a priori.
Step 4 (who consumes it): only `tools/breadth.py admit` passes `as_of`; the replays and benches
(`rule_bench.r2_breadth`, `measure_cl517_breadth`, `mc_f13_breadth`) pass none and read every look. A look's date is the
CL-113 screen id's date (`edge_screen.py`: `SCREEN-{instrument}-{shape}-{rule}-{date}-{seq}`), the creation loop's data
day, not a wall clock.

### 1.2 Measured (derived from data: the live KC4 trial pool, `data/trials/kc4_pool.jsonl`, read 2026-12-21)

`research/cl246/step1_breaks.py`, record `research/cl246/step1_breaks_2026-12-21.json`.

- 44,109 screen looks, every one dated (2022-01-16 to 2026-12-21). **0 carry a p-value** (15,432 looks and 0 on
  2026-11-16). The leg still reads every family UNMEASURED, under every option below: **no live admission moves today,
  whichever day the week turns.**
- By weekday: Mon 5,908 · Tue 8,310 · Wed 7,192 · Thu 6,500 · **Fri 11,877** · Sat 1,486 · Sun 2,836. The creation
  loop's schedule puts 27% of looks on a Friday.

### 1.3 The options, each broken alone

Latency is the days from a look's date to the first reading day that counts it, weighted by the store's looks. Changes
a week is how often the counted set changes from one reading day to the next (1.0 is one answer a week).

| Option | Rule: a reading on `as_of` counts looks dated before | Latency mean (median, max) | Read within 2 days | Changes a week | Broken by |
|---|---|---|---|---|---|
| O1 ISO Monday (shipped, ed6aa38e) | the Monday of `as_of`'s week | 4.41 d (4, 7) | 9.8% | 1.00 | The slowest anchored option on this store: a Friday look waits 3 days, a Monday look 7. Nothing else breaks: one answer a week is the measured scheme |
| O2 Saturday (the trading week ends at Friday's close) | the last Saturday on or before `as_of` | 3.10 d (3, 7) | 41.7% | 1.00 | Its advantage is the store's Friday peak, which is the creation loop's schedule, not a property of the test: choosing the anchor from it is fitting to a schedule that can move (a hindsight choice). The ruling names no day, so it is no truer to the words than O1 |
| O3 Sunday (the US calendar week) | the last Sunday on or before `as_of` | 3.86 d (4, 7) | 30.3% | 1.00 | Between O1 and O2 on latency; no convention of the estate uses it (ISO weeks are the estate's: `week_mark`, the ledger's dates) |
| O4 no mark, read daily (the state before ed6aa38e) | `as_of` itself | 1 d (1, 1) | 100% | 7.00 | **Breaks the ruling.** Seven answers a week is more looks at accumulating data than the measured weekly scheme (Armitage, McPherson & Rowe 1969), which the ruled q 0.15 did not measure. Refuted |
| O5 a 7-day lag, read daily | `as_of` minus 6 days | 7 d (7, 7) | 0% | 7.00 | The worst of both: the slowest latency and a new answer every day. Refuted |

**What step 1 leaves.** O4 and O5 fail the ruling's own words. O1, O2 and O3 each give one answer a week, so each
reads the scheme the ruled figures measured; they differ only in latency, by at most 1.3 days on the mean, and that
difference is inert while no look carries a p-value.

## 2. Step 2 — the sources, fetched and quoted in full text

Fetched 2026-12-21 by a research leg of this session. Each source is quoted from the text actually read. Two sources
that step 1 leaned on could not be read in full text and are marked NOT USED.

| Grade (seller named) | # | Source | Read | Verbatim | Bears on |
|---|---|---|---|---|---|
| A | 1 | Johari, Koomen, Pekelis & Walsh, "Always Valid Inference: Continuous Monitoring of A/B Tests", *Operations Research* 70(3):1806-1821 (2022); preprint arXiv 1512.04922, https://ar5iv.labs.arxiv.org/html/1512.04922. Peer-reviewed; replication not checked. Interest: Koomen was at Optimizely, and the method "has been implemented in a large-scale commercial A/B testing platform" | full text (first 100k of 155k characters) | *"Even with 10,000 samples (a sample size which is quite common in online A/B testing), Type I error can easily increase fivefold."* and *"Continuous monitoring does not inflate Type I error."* and, §7.3, *"In particular, if we permit only stopping times where I is empty, BH-I controls FDR and so commutes with always validity over all independent processes."* | O4 and O5: daily reads of FIXED-HORIZON p-values inflate error. **Argues the other way:** daily reading is valid, but only with always-valid (mSPRT) p-values on independent processes |
| vendor's specification of its own tool (the A-C scale does not fit) | 2 | Python documentation, `datetime`, https://docs.python.org/3/library/datetime.html | full text of the entries | *"Return the day of the week as an integer, where Monday is 0 and Sunday is 6."* and *"The ISO year consists of 52 or 53 full weeks, and where a week starts on a Monday and ends on a Sunday."* | O1: what `week_mark` computes is ISO's week |
| standards track (IETF) | 3 | RFC 3339, "Date and Time on the Internet: Timestamps", https://www.rfc-editor.org/rfc/rfc3339 | full text | *"1 is Monday, 7 is Sunday"* (Appendix A) and *"This information is based on the 1988 version of ISO 8601."* | O1 against O3: the ISO week begins Monday; the source defers to ISO 8601, whose own page returned 403 |
| A | 4 | Armitage, McPherson & Rowe 1969, "Repeated significance tests on accumulating data", *JRSS A* 132(2):235-244 | **NOT USED**: JSTOR failed and no open copy was found; a secondary's figure came only from a search summary and is not cited | — | — |
| A | 5 | Benjamini & Hochberg 1995, *JRSS B* 57(1):289-300 | **NOT USED**: the only open copy is a scanned image that could not be extracted | — | — |

### 2.1 What the sources add to step 1

- **Step 1 cited Armitage for O4's break, and Armitage was not read.** The break now rests on Johari et al., read in
  full text: repeated reads of a fixed-horizon test inflate Type I error, fivefold in their A/B setting. That is a
  figure for continuous monitoring, not for daily against weekly, and no full-text source here gives the daily-against-
  weekly inflation. The direction stands; its size on our pool is not sourced.
- **The source that argues the other way, Johari et al., opens an option step 1 did not have**: read daily with
  always-valid p-values. Its conditions are independent processes and mSPRT p-values. The pool's p-values do not exist
  yet (0 of 44,109), and CL-76's calibrated p is a fixed-horizon p. So O6, "always-valid p, read daily", is a change to
  the p-value's definition, which is register row L09's and CL-76's, not this row's. It is carried to step 3 to be
  broken there, and to be named as outside this ruling's reach.
- **ISO's Monday is the documented convention** of both the code's library and the IETF text. O2's Saturday and O3's
  Sunday have no source; their case is the store's weekday shape alone.

## 3. Step 3 — the options refined from the sources, broken again on our store, and the recommendation

### 3.1 The option step 2 added, broken alone

**O6, read daily with always-valid p-values (Johari et al.).** Measured on this tree, 2026-12-21: the p-value the leg
will read is `adaptive_apex/research/screen_core.py`'s *"calibrated p-value per look"*, a fixed-sample statistic (a HAC
test on the look's own bars), not an mSPRT. 0 of 44,109 looks carry one (step 1). Broken:
- it needs a different p-value, which is CL-76's and register row L09's design, not this row's;
- Johari et al.'s FDR result holds *"over all independent processes"*, and the looks of one family share instruments
  and bars, so independence is not given;
- it would replace the ruled weekly reading, which R2 forbids re-asking here.
O6 is out of this ruling's reach. It is carried as a LIMIT for L09, not as a candidate.

### 3.2 The options broken again with the sources

| Option | Step 1 | Step 2 | Standing |
|---|---|---|---|
| O1 ISO Monday | one answer a week; latency 4.41 d | the documented convention of the code's library and of RFC 3339 / ISO 8601 | stands |
| O2 Saturday | one answer a week; latency 3.10 d | no source; its gain is the creation loop's Friday peak | stands, but its one advantage is a fit to a schedule |
| O3 Sunday | one answer a week; latency 3.86 d | no source | stands, dominated by O2 on latency and by O1 on convention |
| O4 daily | 7 answers a week | Johari et al.: repeated reads of a fixed-horizon test inflate Type I error | refuted |
| O5 7-day lag, daily | 7 answers a week; latency 7 d | same | refuted |
| O6 always-valid, daily | no p exists | valid only with mSPRT p on independent processes | out of reach (3.1) |

### 3.3 Break-test (addendum 411's seven), on the three that stand

- **Reused holdout:** none is read; the anchor reads no outcome.
- **Hindsight labels:** O2 is chosen from the store's weekday shape, which is a label read after the fact; O1 and O3 are
  not.
- **Small N per cell:** none; the weekday shape is 44,109 looks.
- **Uncounted trials:** none; every option counts every look, only later or sooner.
- **Cost differences:** latency only, at most 1.3 days on the mean, inert while no p exists.
- **A settled ruling it re-opens:** none of the three; each reads once a week, as ruled.
- **An existing module it duplicates:** none; O1 is the shipped `week_mark`.

### 3.4 Recommendation

**Confirm O1, the ISO Monday, as shipped.** Reason, from steps 1 and 2: O1, O2 and O3 each give one answer a week, so
each reads the scheme the ruled q 0.15 was measured on, and none changes the bar. O1 is the only one with a source: it
is the week of the code's own library and of ISO 8601. O2 is 1.3 days quicker on the mean, but that gain comes from
when the creation loop happens to run (27% of looks on a Friday), and it would move with the schedule. While 0 looks
carry a p-value, no admission moves under any of them. Step 4 pre-registers a simulation to check the part of this
that is a claim about error, not convention: that the three anchored options have the same false-admission rate, and
that daily reading (O4) has a higher one, on the store's own look dates.

## 4. Step 4a — pre-registration (committed before the gate script exists)

Committed alone, before any gate code is written or run. The gate will be `scripts/mc_rcl246_1_week_anchor.py`,
committed alone after this and before its run, writing `artifacts/mc_rcl246_1_week_anchor/run_2026-12-21.json`.

**Question.** Does the day the week turns change the leg's false-admission rate, and does reading daily raise it?

**Worlds.** Built on the store's own look dates (the dated screen looks of `data/trials/kc4_pool.jsonl`, read
read-only through `governance.live_root`). One replicate: a 13-week window (the horizon the ruled loss measured,
addendum 1244's LIMIT) whose first day is drawn uniformly from the store's span less 13 weeks; the store's looks dated in
the window are each assigned to one of 20 families uniformly at random. Every reading day of the window is a day
someone runs `admit` (the worst case for a reader). The leg is BH at q 0.15 (`look_ledger.step_up`, c = 1, the shipped
call) over the family's looks that the option counts on that day.
- **NULL world:** every look's p is Uniform(0, 1), independent.
- **ALT world (latency only):** as NULL, but one family of the 20 is real: its looks' p are Beta(0.2, 1).
2,000 replicates per world per seed.

**Options read.** O1 ISO Monday, O2 Saturday, O3 Sunday, O4 daily (step 1's rules, `research/cl246/step1_breaks.py`
`mark`). O5 is refuted on its own terms in step 1 and is not simulated; O6 has no p to simulate.

**Read per option.** NULL: the share of null families admitted on any reading day of the window (the false-admission
rate). ALT: the median days from the real family's first look to its first admission.

**Seeds.** Fixed 246; fresh 2461. Both are declared here, before the gate exists.

**Materiality.** 0.02 absolute on a false-admission rate, chosen a priori: about three standard errors of a rate near
0.10 over 2,000 replicates x 19-20 null families, so a difference inside it is the simulation's own noise.

**Decision rule, fixed now.**
- **Plant (the gate can see a failure):** at both seeds, O4's NULL rate exceeds O1's by more than 0.02. If not, the
  plant FAILED and the gate gives no verdict.
- **CONFIRM O1:** the plant holds, and at both seeds O2's and O3's NULL rates are each within 0.02 of O1's.
- **DO NOT CONFIRM, report:** the plant holds and an anchored option differs from O1 by more than 0.02 at either seed;
  then the anchor moves the error and the choice goes to Hussain with the table.
- The ALT latency is reported for every option and decides nothing.

**Prediction, written now:** CONFIRM O1; O1-O3 within 0.01 of each other; O4 above them by several times the
materiality.

## 5. Step 4 results, round 1, against the pre-registration at cae9d3bb

Gate `scripts/mc_rcl246_1_week_anchor.py` at d8d92fbd, committed alone after the pre-registration and run once as
committed. Record `artifacts/mc_rcl246_1_week_anchor/run_2026-12-21.json`; console `research/cl246/gate_run_2026-12-21.txt`.

| Seed | World | Window looks (median) | O1 Monday | O2 Saturday | O3 Sunday | O4 daily |
|---|---|---|---|---|---|---|
| 246 | NULL false-admission rate | 14 | 0.0902 | 0.0919 | 0.0917 | 0.1027 |
| 2461 | NULL false-admission rate | 14 | 0.0922 | 0.0943 | 0.0935 | 0.1058 |
| 246 | ALT median latency, days (share admitted) | 14 | 4 (0.392) | 3 (0.394) | 4 (0.394) | 1 (0.403) |
| 2461 | ALT median latency, days (share admitted) | 12 | 5 (0.381) | 3 (0.388) | 4 (0.384) | 1 (0.394) |

**Verdict, by the rule fixed at cae9d3bb: PLANT FAILED, no verdict.** O4 exceeds O1 by 0.0125 and 0.0136, inside the
0.02 materiality at both seeds, so the gate did not show it can see the failure daily reading brings.

**What the round does show, without deciding:** O1, O2 and O3 lie within 0.0021 of each other at both seeds, and daily
reading is higher at both seeds, in the predicted direction but below the bar.

**Why the plant failed, measured after the run (derived from data, the same store):** the window was drawn uniformly
over the store's whole span (2022-01-16 to 2026-12-21), but 43,803 of its 44,109 looks fall in the last 26 weeks and
30,112 in the last 13. Most windows held a handful of looks per family, so a daily reading had little new data to look
at between weeks. The world was not the estate's current one. Nothing is concluded from round 1; a round 2 is
re-registered below before its gate changes.

## 4b. Step 4a (round 2) — pre-registration, re-registered for the window only (committed before the round-2 gate exists)

Committed before the gate changes. Everything in section 4 stands except what is listed here. Round 1 is reported as it
came out (section 5) and is not pooled with round 2 for the verdict.

- **Window:** its first day is drawn uniformly from the 13 weeks that END 13 weeks before the store's last look date,
  so every window lies within the store's last 26 weeks, where 43,803 of 44,109 looks fall: the density at which the leg
  will be read. The reason is round 1's measured sparsity, not its rates.
- **Replicates:** 500 per world per seed (round 1: 2,000), because each window now carries about two thousand looks and
  a daily BH over them is costly. At 500 x 19 null families the standard error of a rate near 0.09 is about 0.003, so
  the 0.02 materiality is still about six standard errors.
- **Seeds:** fixed 2462; fresh 24620. New seeds for a new round, declared here.
- **Unchanged:** the 20 families, the 13-week horizon, q 0.15 and the shipped BH call, the four options and their
  cuts, the NULL and ALT worlds, the 0.02 materiality, the plant and the decision rule.
- **Gate:** `scripts/mc_rcl246_1_week_anchor.py`, edited ALONE in the next commit (window, replicates, seeds, and its
  prereg field naming this re-registration), then run once as committed, writing
  `artifacts/mc_rcl246_1_week_anchor/run_2026-12-21_r2.json`.

**Prediction, written now:** the plant holds (O4 above O1 by more than 0.02 at both seeds), and CONFIRM O1.

## 6. Step 4 results, round 2, against the pre-registration as re-registered at 5b2873b1

Gate `scripts/mc_rcl246_1_week_anchor.py` at 49400c1d, edited alone after the re-registration and run once as
committed. Record `artifacts/mc_rcl246_1_week_anchor/run_2026-12-21_r2.json`; console
`research/cl246/gate_run_2026-12-21_r2.txt`. 500 replicates per world per seed; windows within the store's last 26
weeks, with a median of 23,233 looks a window (about 1,160 a family).

| Seed | World | O1 Monday | O2 Saturday | O3 Sunday | O4 daily |
|---|---|---|---|---|---|
| 2462 | NULL false-admission rate | 0.3736 | 0.3912 | 0.3910 | 0.4901 |
| 24620 | NULL false-admission rate | 0.3786 | 0.3954 | 0.3932 | 0.4975 |
| 2462 | ALT median latency, days (share admitted) | 3 (1.00) | 1 (1.00) | 2 (1.00) | 1 (1.00) |
| 24620 | ALT median latency, days (share admitted) | 3 (1.00) | 1 (1.00) | 2 (1.00) | 1 (1.00) |

**Verdict, by the rule fixed at cae9d3bb as re-registered at 5b2873b1: CONFIRM O1.**
- **The plant holds:** O4 exceeds O1 by 0.1165 and 0.1189, far past 0.02 at both seeds. Reading daily is more looks at
  accumulating data, and the gate sees it.
- **Green:** O2 is within 0.0176 and 0.0168 of O1, and O3 within 0.0174 and 0.0146, inside the 0.02 materiality at both
  seeds.
- The prediction held on the plant and the verdict. It was wrong on the closeness: O2 and O3 are 0.015-0.018 above O1,
  not within 0.01. That is still inside the bar, but near it, and in the same direction at both seeds. A Saturday or
  Sunday mark reads a week's Friday looks a few days sooner, and on this Friday-heavy store that is slightly more looks
  per reading in the window. The ISO Monday is the strictest of the three, not merely equal to them.

**A finding outside this ruling, carried and not acted on.** At today's look density the NULL false-admission rate is
about 0.37-0.38 for each null family over 13 weekly readings: BH at q 0.15 controls each reading, and 13 readings of
accumulating data compound it. The ruled q 0.15 *read weekly* (dated note under addendum 1232) was measured by A6's
loss on a different look density (`research/R-CL246-CL247-breadth-ruling-words.md`). Whether the ruled bar still holds
at today's density is a question about the ruling, not about the day the week turns. It is the §46.3 / R2 route's,
with its own evidence and his ruling, and it is never taken in this act. It is inert today, because 0 of 44,109 looks
carry a p-value. It is routed to amos-assistant as a candidate fault, and this note is its evidence.

**Agreement:**

- **Where the legs agree:** the store (step 1), the sources (step 2: ISO's week is the code's own library's and RFC 3339's
  convention; Johari et al.: repeated reads of a fixed-horizon test inflate error) and the simulation (round 2) agree. A
  weekly mark keeps the reading to the measured scheme, daily reading raises false admission by about 0.12, and the
  three anchors differ by under 0.02, the ISO Monday being the strictest.
- **Where they disagree:** Johari et al. argue continuous monitoring can be valid. That needs always-valid p-values,
  which the screen's calibrated p is not (step 3.1), so it does not apply here.
- **Carried, not hidden:** round 1's plant failed on sparse windows and is reported as it came out (section 5). The
  null rate of about 0.37 at today's density is a question for the ruled bar (above).

### 6.1 R-CL246-1, as it now stands

**R-CL246-1 (self-resolved, PROVISIONAL, addendum 718): the weekly mark falls on the ISO 8601 Monday, as shipped at
ed6aa38e.** Recommendation: confirm. **What reopens it:** a schedule in which the anchor moves the false-admission rate
by more than 0.02, or a p-value that is always-valid, which would make daily reading admissible.

*Dated note, 2026-12-22 (session A4; Hussain's standing rule, addendum 1833: a source counts only on its FULL text).* The
re-fetch record read all three sources SUMMARY-ONLY. Each was re-read IN FULL today (raw into the session scratchpad, never
committed):
- Johari, Pekelis, Walsh, arXiv 1512.04922v3: PDF 1,728,428 bytes, sha256 5c2d29ac4846 (52 pp.), and ar5iv HTML
  19c109ff6b43, whole paper. All three quotes exact; "large-scale" is "large scale" in the abstract. Two corrections:
  (1) ~~Interest: Koomen was at Optimizely~~: the v3 footnotes tie ALL THREE authors to Optimizely, Inc. (RJ technical
  advisor, LP and DJW employed); Koomen is only in the references. The interest stands, stronger, correctly named.
  (2) ~~valid only with mSPRT p-values on independent processes~~: s.7.3 says "Bonferroni and BH-G commute with always
  validity on all p-value processes"; only BH-I is limited to independent processes, and mSPRT is the family recommended,
  not required. So s.3.1's independence break on O6 knocks out BH-I only. O6 stays out on its other two breaks (it needs a
  different p-value, CL-76 / L09; and R2: the ruled weekly reading is not re-asked). **Grade:** the journal version
  (Operations Research 70(3), 2022) was NOT read, so peer review is not shown by any text read, and replication is not
  checked: the row reads **A-pending, NOT USED as A** until the journal text is read (a paywalled source, listed to
  amos-assistant); the quotes it carries are read in full from the preprint.
- RFC 3339: plain text 35,064 bytes, sha256 9ab2b8864a85. Both quotes exact. ~~the documented convention of RFC 3339~~:
  Appendix A is informational ("ISO 8601 remains the authoritative reference") and transcribes ISO's 1 = Monday; RFC 3339
  itself states no week start. Grade unchanged (standards track; the appendix is informational).
- Python datetime docs (3.15.3): 430,217 bytes, sha256 a71cf5c0de3b. Both quotes exact. "`week_mark` computes ISO's
  week" is a CODE claim: checked here against `adaptive_apex/research/breadth_admission.py:370-379`, which returns
  `d - timedelta(days=d.weekday())`, the Monday of `as_of`'s week. Supported by the code, not by the docs alone.
- **What moves:** no recommendation. The ISO Monday anchor stands on the docs and the code, both read; the
  fixed-horizon inflation stands on Johari's s.1, read in full. Only the O6 break narrows, and O6 stays excluded.
