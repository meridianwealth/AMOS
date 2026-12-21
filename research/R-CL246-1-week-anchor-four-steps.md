# R-CL246-1 — which day the breadth screen leg's weekly mark falls on (four steps)

F76-BREADTH-RULING-WORDS, row CL-246. Session A4, worktree wt-A4, 2026-12-21. The self-resolved PROVISIONAL R-CL246-1
(addendum 1244) had no four-step note, and F76's close F76-20261129T183102Z-359 came back NOT_CLOSED on that (check A:
*"R-CL246-1: self-resolved, and no note the build cites carries it, so its four steps are not shown"*). This note is
those four steps, each in its own commit. The ruling itself, BH at q 0.15 read weekly (dated note under addendum 1232),
is Hussain's and is not re-asked (R2): only the day the week turns is in question.

**Four-step: step 3 of 4**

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

| # | Source | Grade (seller named) | Read | Verbatim | Bears on |
|---|---|---|---|---|---|
| 1 | Johari, Koomen, Pekelis & Walsh, "Always Valid Inference: Continuous Monitoring of A/B Tests", *Operations Research* 70(3):1806-1821 (2022); preprint arXiv 1512.04922, https://ar5iv.labs.arxiv.org/html/1512.04922 | A (peer-reviewed; replication not checked). Interest: Koomen was at Optimizely, and the method "has been implemented in a large-scale commercial A/B testing platform" | full text (first 100k of 155k characters) | *"Even with 10,000 samples (a sample size which is quite common in online A/B testing), Type I error can easily increase fivefold."* and *"Continuous monitoring does not inflate Type I error."* and, §7.3, *"In particular, if we permit only stopping times where I is empty, BH-I controls FDR and so commutes with always validity over all independent processes."* | O4 and O5: daily reads of FIXED-HORIZON p-values inflate error. **Argues the other way:** daily reading is valid, but only with always-valid (mSPRT) p-values on independent processes |
| 2 | Python documentation, `datetime`, https://docs.python.org/3/library/datetime.html | vendor's specification of its own tool (the A-C scale does not fit) | full text of the entries | *"Return the day of the week as an integer, where Monday is 0 and Sunday is 6."* and *"The ISO year consists of 52 or 53 full weeks, and where a week starts on a Monday and ends on a Sunday."* | O1: what `week_mark` computes is ISO's week |
| 3 | RFC 3339, "Date and Time on the Internet: Timestamps", https://www.rfc-editor.org/rfc/rfc3339 | standards track (IETF) | full text | *"1 is Monday, 7 is Sunday"* (Appendix A) and *"This information is based on the 1988 version of ISO 8601."* | O1 against O3: the ISO week begins Monday; the source defers to ISO 8601, whose own page returned 403 |
| 4 | Armitage, McPherson & Rowe 1969, "Repeated significance tests on accumulating data", *JRSS A* 132(2):235-244 | A | **NOT USED**: JSTOR failed and no open copy was found; a secondary's figure came only from a search summary and is not cited | — | — |
| 5 | Benjamini & Hochberg 1995, *JRSS B* 57(1):289-300 | A | **NOT USED**: the only open copy is a scanned image that could not be extracted | — | — |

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
