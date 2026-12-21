# R-CL246-1 — which day the breadth screen leg's weekly mark falls on (four steps)

F76-BREADTH-RULING-WORDS, row CL-246. Session A4, worktree wt-A4, 2026-12-21. The self-resolved PROVISIONAL R-CL246-1
(addendum 1244) had no four-step note, and F76's close F76-20261129T183102Z-359 came back NOT_CLOSED on that (check A:
*"R-CL246-1: self-resolved, and no note the build cites carries it, so its four steps are not shown"*). This note is
those four steps, each in its own commit. The ruling itself, BH at q 0.15 read weekly (dated note under addendum 1232),
is Hussain's and is not re-asked (R2): only the day the week turns is in question.

**Four-step: step 1 of 4**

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
