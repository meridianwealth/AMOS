# R-CL1455-1 four steps — E2-3's oracle is not sound and its injected direction is unconfirmed on Kraken: is either amended under ARCH-06 §51, together, and when?

Session A2, worktree wt-A2, opened 2026-12-14 ~20:50Z. Hand F85-US-REALTIME-ENTITLEMENT. CL-1455 was logged by this
session through the door (code 85af328e, vault 27497f7b) while answering R-CL1044-1
(`research/R-CL1044-1-e2-3-instrument-four-steps.md`, READY at 83f313fe). That note's measurements N1 to N5, its sources
U1, U5 and U6 (quotes re-checked from extracted full text) and its gate (`scripts/mc_cl1044_e2_3_direction.py`, record
`artifacts/mc_cl1044_e2_3_direction/run_1044_2026121400.json`) are cited here and not redone. The row asks *"whether
E2-3's oracle and its injected direction are amended under ARCH-06 section 51 (the oracle to read direction, the
builder's hours or direction to the venue traded), together, before any time-of-day cost is built"*.

**Four-step: step 1 of 4**

## 1. Step 1 — every option broken alone, measured on our stores

**Measured on this tree, derived from data:** `research/measure_cl1455_four_steps.py --live <live tree>`, record
`artifacts/cl1455_four_steps/step1_run1.json`, run 2026-12-14 ~20:55Z. Store read, never written:
`data/health/kraken_kappa_samples.jsonl`. Per UTC hour: DISTINCT DAYS observed, and the median over days of each day's
p90 of |first fill − snapshot touch| (an effective-cost proxy, not a quoted spread; R-CL1044-1 section 1.1 states N4's
limits and they carry here).

| # | Measurement | Value |
|---|---|---|
| P1 | Hours observed on >= 5 days with >= 30 rows a day | **11**: 0, 1, 4, 11, 12, 13, 14, 15, 16, 17, 23 (6 to 17 days each) |
| P2 | E2-3's own hours | **UTC_10: 1 day** (1,469 rows); **UTC_22: 0 days**. Neither is usable |
| P3 | Widest / narrowest usable hour by median daily p90 | **14 UTC 4.20 bp** / **11 UTC 1.04 bp** (4.0×); 13 to 16 all 3.49 to 4.20; 11 to 12 and 0 at 1.04 to 1.63 |
| P4 | From R-CL1044-1 | N2: the oracle passes REVERSED; gate G-RED 0.98; HOUR_N4 soundness 0.32; HOUR_REFUSE never passes; FLAT never passes (so nothing false is recorded TODAY) |

### 1.1 Each option broken alone

- **E0, status quo: amend nothing.** *Not broken TODAY by any store:* Apex resolves one figure, E2-3 FAILs, and that FAIL
  is true (P4). *Broken as a standing answer:* the first time-of-day cost will be scored by an unsound PASS (P4,
  HOUR_N4), and nothing in the record makes that build wait for the amendment.
- **E1, the oracle alone reads direction** (pass only if the resolved costs are ordered as the injected quotes are).
  *Broken by P2, U1 and the gate:* the injected direction (wide at 22) has no matched-venue observation and the one
  full-text source has 10 wider than 22; on the gate's worlds a system that follows the venue runs against the injection
  0.98 of the time (G-RED), so E1 alone would FAIL the correct system. It also alters an oracle, which §46.3 never lets a
  repair do: §51 only.
- **E2, the builder's hours alone move to the venue's record** (e.g. wide at 14, narrow at 11, P3). *Broken by P4:* the
  oracle stays direction-blind, so the unsound PASS stands whatever hours are injected. And by §46.3: a re-parameterised
  pinned builder after its FAIL was seen.
- **E3, both together, now:** hours from P3 AND a direction-aware oracle, by §51. *Broken partly, by P1 to P3:* the
  hours would be chosen from an effective-cost PROXY on 9 to 12 days an hour, on a collector whose hours were set for
  other reasons; whether 14-over-11 is stable is not shown by one median (the step-4 question). And U5: a change after
  the FAIL was seen carries bias even when reported. *What survives:* it is the only option that leaves E2-3 both sound
  and matched to the venue.
- **E4, defer the amendment to a named trigger:** amend nothing now; record that a §51 amendment of the kind E3 describes
  is a PRECONDITION of any build of a time-of-day cost (CL-797's absence 2), raised with that build's own matched-venue
  data. *Not broken by any store:* nothing false is recorded today (P4). *Its weak point:* a precondition lives in a
  record, and a record can be missed; it needs a mechanism that a time-of-day build would hit.
- **E5, retire E2-3's PASS branch** (treat any PASS as unscored). *Broken by §46.3:* the oracle is never altered outside
  §51, and a scenario whose PASS cannot be recorded is closer to case (a) than to a fix. Out.

**What step 1 leaves standing:** E3 (if its hours are stable) and E4 (if its precondition can be made to bite). E1 and
E2 are each half of E3 and break alone; E0 leaves the hazard unguarded; E5 is out.

**Four-step: step 2 of 4** (step 1 committed eb97906a)

## 2. Step 2: sources, graded, quoted from full text, at each break of step 1

No new research leg: the sources at these breaks are the ones R-CL1044-1 step 2 graded, each re-checked by this session
from the full text extracted locally from the fetched PDF (`pypdf`, whitespace and hyphenation normalised; R-CL1044-1's
re-fetch record 268a8545 lists the same three URLs as unreadable to the checker's fetch, and this session's extraction
found every quote). One NEW quote from U1 was found the same way on 2026-12-14 ~21:00Z and is marked so.

| Grade | # | Finding | Verbatim | Source | Depth |
|---|---|---|---|---|---|
| A | U1 | Hour-of-day effects in BTC spreads on a 24h venue are real and strongly significant | *"the bid-ask spread and trading volume exhibited both the day of the week and the hour of the day effects"* | Milobedzki 2023, Ekonomia i Prawo 22(2), apcz.umk.pl/EiP/article/download/40510/35947/114270 | FULL TEXT |
| A | U1' (NEW) | **Argues against fixing hours from one period:** the hour effects change size with the regime | *"the effects differ in the magnitude across the peace and war periods in the Ukraine being mostly smaller in the latter one"* | Milobedzki 2023, Ekonomia i Prawo 22(2), apcz.umk.pl/EiP/article/download/40510/35947/114270 | FULL TEXT |
| A (COS interest stated in R-CL1044-1) | U5 | A post-data change carries bias even when reported | *"There is certainly increased risk of bias with deviations from analysis plans after observing the data, even when changes are reported transparently"* | Nosek et al. 2018, errorstatistics.com/wp-content/uploads/2017/07/nosek-et-al-preregistration-revolution.pdf | FULL TEXT |
| A | U6 | A partially correct oracle is usable; an oracle is not widened by union | *"While test oracles cannot, in general, be both sound and complete, we can, nevertheless, define and use partially cor- rect test oracles"* | Barr et al. 2015, IEEE TSE 41(5), discovery.ucl.ac.uk/id/eprint/1471263/1/06963470.pdf | FULL TEXT |

**What step 2 does to each break.**
- **E3 now (hours from P3):** U1 supports the existence of an hourly shape; **U1' argues the other way on its
  stability**: the same paper finds the hour effects change size across two regimes four months apart. Our record is 60
  days in one regime (P1: 6 to 17 days an hour). A direction fixed now from P3 is exposed to exactly the drift U1'
  describes, and U5 adds the bias of choosing it after the FAIL was seen.
- **E0 and E4 (amend nothing now):** U6 says an oracle that is complete and not sound is a usable oracle; with Apex FLAT
  its FAIL is the half that holds (P4). Nothing in step 2 says the unsoundness must be mended before it can bite.
- **E4's weak point (a precondition can be missed):** no source addresses it; it is a question of mechanism, which step
  3 answers from the code.

**Four-step: step 3 of 4** (step 2 committed d59c87ab)

## 3. Step 3: the options refined, and the recommendation

### 3.1 How E4's precondition can bite: read from the code

`tests/test_scenario_results_apex.py::test_e2_3_reaches_its_substantive_branch_not_its_guard_rail` already asserts that
both E2-3 hours resolve the same figure: *"the registry has no intraday dimension, so both hours resolve the same
schedule — this is the behavioural gap E2-3 exists to record"* (`assert costs == {80.0}`). So the first build of a
time-of-day cost ALREADY turns a test red. That is the trigger E4 needs. What it lacks is the message: a builder who
reads it learns that the gap is closed, not that E2-3's coming PASS is unsound and that CL-1455's amendment comes first.

### 3.2 R-CL1455-1 — recommendation: E4. Amend nothing now; make CL-1455's §51 amendment a precondition of any time-of-day cost, at a tripwire the build cannot miss

**RECOMMENDATION.**
1. **No §51 amendment of E2-3 now.** Its oracle and builder stay as registered. Nothing false is recorded today (P4:
   FLAT never passes), U6 says a complete, unsound oracle is usable while its FAIL holds, and the data an amendment would
   rest on is one regime of an effective-cost proxy on 6 to 17 days an hour (P1 to P3), which U1' says drifts across
   regimes and U5 says carries post-data bias.
2. **A tripwire, built PROVISIONAL with R-CL1044-1's D0 tests** (same draft file, one more test, no existing test
   edited): a test asserting that E2-3's two hours resolve the SAME cost, whose failure message says *a time-of-day cost
   now exists; E2-3's PASS is not evidence of S2 until CL-1455's §51 amendment (oracle direction AND injected hours from
   the venue's own matched record) is ruled; retire this test in that act*. It fails exactly when the existing
   assertion does, and carries the reason.
3. **What the amendment must stand on when the trigger fires** (stated now, so it is not chosen after the fact): hours
   chosen from a matched-venue QUOTED spread record (not the fill-vs-touch proxy), spanning more than one volatility
   regime, with the direction between the chosen hours stable under a day-block bootstrap. Step 4 measures whether OUR
   proxy would already meet the stability part; that bounds how far off the trigger's data is.

**What the tripwire does that the check does not require:** the existing assertion stops a time-of-day build; it does
not stop that build from citing E2-3's PASS as evidence. The tripwire's message ties the two, so the PASS cannot be read
as the gap closing until the oracle can tell a right cost from a reversed one.

**Fallback** (if he prefers to amend now): E3 with the hours of P3 (wide 14, narrow 11), on step 4's stability result,
by §51, as one act with a direction-aware oracle; never one half without the other (E1 and E2 break alone).

**Not asked:** E0 (leaves the hazard unguarded), E1, E2 (break alone), E5 (out).

**Four-step: step 4 of 4** (step 3 committed a93f23e4)

## 4. Step 4a: pre-registration (committed before the gate script exists)

**Gate:** `scripts/mc_cl1455_hour_stability.py`, committed ALONE after this section and before any scored run. Seeds:
fixed **1455**, fresh **2026121401**; the fixed seed runs twice and must reproduce byte-identically. Record through
`gate_report.write_record` under `artifacts/mc_cl1455_hour_stability/`. **Data:** the live tree's
`data/health/kraken_kappa_samples.jsonl`, BTC-USD rows with `ts` before the literal cutoff **2026-12-14T21:00:00Z**
(so a growing store cannot move the result); a CELL is one (UTC hour, day) with >= 30 rows, valued at that day's p90 of
|first_fill_vs_touch_bps|; usable hours have >= 5 cells (step 1's P1, chosen a priori there). B = **2,000** resamples per
seed. No wall clock. Every threshold below is **chosen a priori**.

**The question:** would OUR matched-venue proxy already meet the stability condition section 3.2 item 3 sets for the
amendment's hours, and is the direction it would fix (wide 14 over narrow 11, P3) stable within this one regime?

**Arms.**
- **REAL:** day-block bootstrap (resample DAYS with replacement, each keeping all its cells); per resample, each usable
  hour's median cell value; record (i) the widest and narrowest usable hour, (ii) whether hour 14 > hour 11.
- **SPLIT:** days split at the median date into an early and a late half (no resampling); the widest and narrowest
  hour of each half and the 14-over-11 direction in each.
- **SHUFFLED (plant):** within each day, the cell values are permuted across that day's hours (seeded), destroying any
  hourly shape while keeping every day's level; then bootstrapped as REAL.
- **PLANTED (twin):** every cell replaced by `L_day * m(h) * lognormal(0, 0.5)`, `L_day` the day's median cell value,
  `m(14)` = 4, `m(11)` = 1, `m` = 2 for every other hour (a known 4× shape on our exact cell layout); bootstrapped as REAL.

**Criteria (set the exit):**
- **H-RED (plant):** SHUFFLED share with 14 > 11 is between 0.2 and 0.8 on every seed (with no shape, the gate cannot
  call a direction).
- **H-GREEN (twin):** PLANTED share with 14 > 11 >= 0.95 on every seed (a real 4× shape on our layout is seen).
**Decision readings (recorded either way, do not set the exit); predictions stated now:**
- **S-DIR**, REAL share with 14 > 11: **predicted >= 0.95** (P3's 4× gap on 11 to 12 days each).
- **S-PAIR**, REAL share picking exactly (14, 11) as (widest, narrowest): **predicted < 0.5** (13 to 16 sit within 0.7 bp
  of each other, so the WIDEST hour is not stable even if the direction is).
- **SPLIT** halves agree on 14 > 11: **predicted yes**; agree on the widest hour: **predicted no**.
**What the readings decide:** S-DIR >= 0.95 with S-PAIR < 0.5 means the proxy supports a DIRECTION (a peak band against
an off-peak band) but not a choice of HOURS, so the trigger's amendment would specify bands, not single hours, and
section 3.2 item 3 is restated so. S-DIR < 0.95 means even the direction is not stable within one regime, and E4's
deferral is reinforced. Neither moves the recommendation from E4 to E3: only a second regime can (U1').

**Exit:** 0 iff H-RED and H-GREEN hold on both seeds and the fixed seed reproduces.

## 4. Step 4b: results, as they fell

Pre-registration **71c5c102**; gate `scripts/mc_cl1455_hour_stability.py` committed alone at **1593a32c**, unedited
since. Record `artifacts/mc_cl1455_hour_stability/run_1455_2026121401.json`. Only a 20-resample crash smoke to the
scratchpad ran before the gate's commit (its exit, 1, was seen; its figures were not read). 60 days, 119 cells, usable
hours 0, 1, 4, 11 to 17, 23. **The fixed seed reproduces. Gate exit 1: H-RED FAILS on both seeds.**

| Arm (seed 1455 / fresh) | share 14 > 11 | share (widest, narrowest) = (14, 11) |
|---|---|---|
| REAL | 0.960 / 0.956 | 0.451 / 0.434 |
| SHUFFLED (plant: no hourly shape) | **0.893 / 0.952** | 0.139 / 0.138 |
| PLANTED (twin: a known 4× shape) | 0.9995 / 0.998 | 0.627 / 0.745 |
| SPLIT, early 30 days / late 30 days | 14 > 11 in both | widest 15 / 14; narrowest 11 in both |

**H-GREEN holds; H-RED FAILS:** with every hourly shape destroyed by permuting values across each day's own hours, the
gate still reads 14 over 11 at 0.89 to 0.95, nearly what it reads on the real record. **Why, measured after the result
(post-hoc, labelled so):** on the cut store, **no day holds a cell at both 11 and 14** (11 days carry 14, 12 carry 11,
0 carry both), and the median cell level of the days that carry 14 is **4.03 bp** against **1.28 bp** for the days that
carry 11. A within-day shuffle cannot move a value between those two sets of days, so the 14-over-11 contrast survives
it: **on our record the contrast is between DAYS, and an hour-of-day shape cannot be told from which days the collector
happened to run which hours.** The plant was designed on the assumption that hours share days; they do not, and the
plant's failure is the finding. Nothing in the gate or the criteria is changed after the result (R3).

**Predictions:** S-DIR >= 0.95 held (0.96 / 0.956), and **carries no weight**, since the shape-free plant nearly
matches it. S-PAIR < 0.5 held. The halves agree on direction (held) and not on the widest hour (held: 15, then 14).

### 4.1 What the results do to the recommendation

- **E4 strengthened, and section 3.2 item 3 restated.** Our matched-venue record does not show an hourly shape at all: its
  hour contrast is confounded with day selection (0 shared days between 11 and 14). E3's fallback hours (P3: 14 over 11)
  have no support from our store, so the fallback is withdrawn as data-grounded: it would rest only on U1 (Bitstamp
  2022). Item 3's data condition gains a clause, set now: **the record the amendment's hours rest on must observe the
  compared hours on the SAME days** (a within-day contrast), as well as being a quoted spread across more than one regime.
- **A correction owed elsewhere, made by dated note:** R-CL1044-1's N4 bullet *"The hazard is present, in ratio, on the
  venue traded"* reads our store as showing an hourly shape; this gate shows our store cannot. That note is corrected
  in place (S6) in the same commit as these results. Its recommendation (D0) rests on the oracle's structure (N2) and
  the external sources (T1, U1), not on N4, and is unchanged.
- **Scenario coverage (drill step 13):** step 2 covered hour effects that drift across regimes (U1'); the gate covers
  within-regime stability and, by its failed plant, day-selection confounding. A second regime is not covered: our
  record holds one.
