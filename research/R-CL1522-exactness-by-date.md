# R-CL1522 — the F70 gate pairs an applied series with the clean walk by POSITION

*Session A7, F70-DATA-GAP-OPEN-ITEMS, 2026-12-22. Found while scoring R-CL1520-1's pre-registration 2
(`research/R-CL1520-s9-plant-two-defences.md` section 9). CL-1522 (K05, F70; vault ee3b9a6, door lines
b832884a). This note is step 1 of four for R-CL1522-1, a §46.3 repair of the gate's exactness. It
changes no check. The ruled switch (R-CL1114-1, ledger addendum 1845) stays parked at
`research/data/R-CL1520/switch_unlanded.patch`.*

## Route (R4)

Claim: `scripts/mc_f70_data_acts.py` `part_s` reads an application's exactness as
`max(abs(math.log(p / c)) for (_, p), c in zip(a.series, clean)) < 1e-6`, pairing the served series with
the clean walk BY POSITION. Once a bar is deleted from the served series (`RecordReading.dropped`,
`misplaced_prints`), every later bar is compared with the wrong clean bar. With LOCATED_STEP on and
nothing planted, the gate reads *"VERDICT RED (10 of 11 invariants; seed 20270303; plant none"*, S4
False, on one row (world k=377).

Step 2 (the failing thing's own docstring) answers part of it. S1's text is *"every APPLICATION equals
the clean walk (max |log diff| < 1e-6)"*: a statement about the series, which the positional zip
measures only while no bar is missing. S7 already compares BY DATE (`part_s7`, dated 2026-10-15: *"a
print the adjustment deletes is absent, never shifted. Only the stale bar may be absent; every other bar
up to the last served is present"*). `part_s9` pairs positionally too (`zip(served, clean)`). So the
claim stands: a measuring defect in S1/S4/S6 (via `part_s`) and S9. Clause (b): nothing on the record
explains it away.

## The measurement behind step 1

**On the gate's own worlds.** `research/cl1522/measure_step1.py` re-reads every RAW APPLIED row of
`part_s` three ways — positional (today), by date over the bars served, and the bars missing up to the
last served bar against the reading's declared `dropped` — and counts `part_s9` applications that
declared a deletion. Records `research/cl1522/s1_<seed>_<on|off>.json`. Seeds: every seed already seen
by the F70 work (20261013, 71, 739972, 20270301 to 20270306); none is fresh.

| Seed | step | part_s RAW applied | positional inexact | by-date inexact | rows with a deletion | part_s9 applied with a deletion |
|---|---|---|---|---|---|---|
| 20261013 | off / on | 669 / 772 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| 71 | off / on | 653 / 756 | 1 / 1 | 1 / 1 | 0 / 0 | 0 / 0 |
| 739972 | off / on | 625 / 724 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / **12** |
| 20270301 | off / on | 643 / 740 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| 20270302 | off / on | 636 / 740 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| 20270303 | off / on | 655 / 756 | 0 / **1** | 0 / 0 | 0 / **1** | 0 / 0 |
| 20270304 | off / on | 642 / 744 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| 20270305 | off / on | 655 / 756 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| 20270306 | off / on | 635 / 736 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |

- **The CL-1522 row** (20270303, k=377: intraday, ratio 1.1, sigma 0.02, nominal z 1.59, APPLIED by
  `witness_step` at its own bar): by date the application is exact (2.2e-16); two bars are missing
  (2000-03-07 18:30 and 19:30) and both are DECLARED in `dropped`. The world plants NO print from the
  other side: the two bars are real.
- **Seed 71's one inexact row is not a positional artefact**: k=440 (intraday, ratio 1.25, sigma 0.04,
  z 1.86, `by` witness) is inexact both ways (0.223 = log 1.25: applied at the wrong bar), with the step
  off and on. It lies outside S1's and S6's scopes (the gate reads GREEN on 71). Reported; it shows a
  by-date reading does not hide a wrong application.
- **S9 on 739972**: 12 applications (one world read at several n and u) declare two deletions
  (2000-05-15 18:30 and 19:30), again in a world with nothing stale planted. The gate reads S9 True, so
  none of them fell in a judged row; the positional defect there is latent.
- **Missing equals declared on every row of every seed**: no undeclared loss.
- **With the step off, no `part_s` or `part_s9` application deletes anything.** Every deletion above is
  new with the step.

**On our stores.** `research/cl1522/measure_live_drops.py` (record `research/cl1522/live_drops.out.json`)
reads all 738 live intraday series with split records and a witness, step off and on, read-only.

| Series | step | Record | Deleted |
|---|---|---|---|
| VWDRY.US 1h / 15m | off and on | 2021-05-07, `witness` | 1 bar each: the known stale print (S7's variant) |
| 068270.KO 1h | **on only** | 2025-06-09, factor 0.9615, `witness_step` | 3 bars |
| 068270.KO 15m | **on only** | 2025-06-09, `witness_step` | 11 bars |
| CNQ.TO 15m | **on only** | 2022-08-22, factor 0.9794, `witness_step` | 4 bars |

Declared equals missing on all seven. `research/cl1522/peek_live.py` shows what the step-only deletions
are: CNQ.TO's four deleted 2022-08-23 prints (72.389999, 72.400001, 72.419998, 72.68) each EQUAL a raw
print of 2022-08-18 or 2022-08-19, and 068270.KO's (160900, 161300) equal prints of 2025-06-02 and
2025-06-04. These are ordinary prices on a tick grid, not stale prints: with a 2 to 4% factor the
post-split level sits beside the pre-split one, so `misplaced_prints`' stale-repeat identity (*"a bar
whose price IS a pre-split raw price from the MISPLACED_SESSIONS sessions before bj (to 1e-9)"*) fires
by coincidence. HEAD never applied these records, so the rule never ran on them.

**So two things are true, and they must not be confused.**
1. CL-1522 as logged holds: the positional pairing misreads.
2. Its 20270303 RED was not wholly a false alarm. In a world with nothing stale, the step's application
   deleted two real bars, and on our stores the step deletes 18 real bars on three series. S1's own text
   ("every application equals the clean walk") is broken by a lost real bar. That is a code defect of the
   switch (the step newly exposes `misplaced_prints` to small factors), and it is logged as its own row.

## Step 1: every option broken alone

- **E1 — keep the positional pairing.** Break: it reds a correct application wherever a deletion is
  right (a world that plants a stale print), and where a deletion is wrong it reds by the wrong
  measurement (1,031 bars "off" on k=377), so it cannot say which. A check that is right only by accident
  is a measuring defect.
- **E2 — by date over the bars served; a missing bar is not judged.** Break: it reads k=377 GREEN while
  two real bars are gone, and would read GREEN on a silent loss of any size. It loosens S1 to accommodate
  the switch: R3 forbids exactly that.
- **E3 — by date over the bars served, and the missing bars must equal the reading's declared
  `dropped`** (S7's 2026-10-15 shape). Break: k=377 reads GREEN, because the deletion is declared; it
  catches a silent loss but blesses a declared loss of real bars. `part_s` and `part_s9` plant no print
  from the other side, so in them every declared deletion is a real bar lost. Loosens S1 for the same
  reason as E2.
- **E4 — by date over the bars served, and, in worlds that plant no print from the other side, no bar
  up to the last served may be missing** (declared or not). This is S1's text measured correctly, and
  S8(b)'s own standard (*"the twin - nothing stale (c = 0) - loses no bar to a deletion"*). Break:
  20270303 still reads RED with the step on — now for the true reason (two real bars deleted). The
  switch stays blocked until the new row is fixed. That is a cost to the schedule, not to honesty.
  A second break: a later gate world that does plant a stale print in `part_s` would need E3's
  declared-equals-missing rule for that bar alone (S7's form). None does today.

Leaning, not a recommendation until steps 2 to 4: **E4**, applied to every positional exactness in the
gate (`part_s` for S1, S4, S6; `part_s9` for S9; and `part_s9`'s positional `changed`), with the
declared deletions reported. Scope, thresholds and plants do not move.

**Four-step: step 1 of 4**


## 2. Step 2: sources, fetched and quoted

Each source below was read in full by this session (addendum 1833), and every quote was found verbatim
in the text extracted from the bytes named (pypdf; whitespace normalised, because the VOLARE PDF drops
spaces between words). A research-leg agent proposed the sources; one of its quotes (Holý & Tomanová)
was not verbatim and is given here as the text reads. **One caution applies to all of them:** none
studies a rule that deletes a bar because it EQUALS an earlier price, and none checks deletions against
a known truth. The literature reports deletion SHARES; it does not measure genuine prints lost. That
measurement is the one a world with nothing stale planted makes (E4).

| Grade | Source | Read | Says | Bearing |
|---|---|---|---|---|
| A | Harris, L. (1991), "Stock Price Clustering and Discreteness", RFS 4(3): 389-415, doi 10.1093/rfs/4.3.389 | the journal scan from the reading list (`Execution costs/040389.pdf`, sha256 4cfae49638a77a75, 1,281,308 bytes, 27 pp.; image-only, read as page images). Quoted from p. 389, the article's opening body text | *"Stock prices cluster on round fractions. Integers are more common than halves; halves are more common than odd quarters; odd quarters are more common than odd eighths; other fractions are rarely observed. The phenomenon is remarkably persistent through time and across stocks."* | Prices sit on a coarse, clustered grid, so a later print equal to an earlier one is ordinary. An identity with an earlier price is weak evidence of staleness when the post-split level sits near the pre-split one (a small factor). Scope: NYSE trades on eighths, not 15m/1h vendor bars. |
| A | Holý, V. & Tomanová, P. (2022), "Modeling price clustering in high-frequency prices", Quantitative Finance 22(9): 1649-1663, doi 10.1080/14697688.2022.2050285 | full text, arXiv preprint https://arxiv.org/pdf/2102.12112v1, sha256 e8d415d17b01dee1, 649,192 bytes, 23 pp. (the preprint, not the journal layout) | s.1: *"the probability of 0 and 5 is actually higher than 0.1."* s.4.1: *"Price clustering in terms of the excess occurrence of multiples of five cents and ten cents in prices ranges from 1.45 % (KO) to 11.52 % (BA)."* | Clustering persists in decimal-tick prices: an equal-price coincidence is common at high frequency. Measures no cleaning rule. |
| E | Cipollini, Cruciani, Gallo et al. (2026), "VOLatility Archive for Realized Estimates (VOLARE)", arXiv:2602.19732v1, no DOI; an unrefereed preprint | full text, https://arxiv.org/pdf/2602.19732v1, sha256 b736cd1cbb1e35c2, 5,765,413 bytes, 48 pp. | *"excessive filtering may remove small but informative price movements ("over-cleaning")"*; *"The parameter γ is a granularity constant that prevents false detections when prices remain constant for several ticks"*; *"The procedure removes a modest proportion of observations"*. | ARGUES THE OTHER WAY in part: deletion is a tolerated, reported share (E3's stance). Yet the rule adds γ precisely so that equal prices are NOT flagged: false positives from repeated prices are engineered out, not accepted. |
| E | Chen, Peters, Gerlach & Sisson, "Dynamic Quantile Function Models", arXiv:1707.02587; an unrefereed preprint as read, venue not checked | full text, https://arxiv.org/pdf/1707.02587, sha256 61fe1ee1231ce2fe, 4,724,097 bytes, 52 pp. | *"Rules III and IV are responsible for removing static prices at the beginning and the end of a day, which usually indicate events such as late starts and trading halts."* | ARGUES THE OTHER WAY: an identical-price rule deletes data and reports a share. But it acts only on runs at a day's edges and static gaps, never on one interior print that equals an earlier one. |
| B | Databento (2024-03-04), "Working with high-frequency market data: Data integrity and cleaning", blog, no named author. Databento sells market data | full page, https://databento.com/blog/data-cleaning, sha256 7e89268794d853be, 152,937 bytes | *"What these adaptive trading filters often consider to be "outliers" are false positives—examples of actual trading activity"*; *"the cleaning process almost always degrades the data quality."* | Supports E4's premise that deleting genuine prints is an error. No measurement. The seller's interest: "do not clean, buy clean data". |
| NOT USED | Barndorff-Nielsen, Hansen, Lunde & Shephard (2009), "Realized kernels in practice: trades and quotes", Econometrics Journal 12(3): C1-C32, doi 10.1111/j.1368-423X.2008.00275.x | no full text reachable this session (publisher paywalled; open copies refused or not extractable) | none | Its cleaning rules and deletion shares would be the primary A source for the other side. To be requested through amos-assistant. |
| NOT USED | Brownlees, C. T. & Gallo, G. M. (2006), "Financial econometric analysis at ultra-high frequency: data handling concerns", CSDA 51(4): 2232-2245, doi 10.1016/j.csda.2006.09.030 | no full text reachable this session | none (its γ is reached only through VOLARE above) | To be requested through amos-assistant. |
| NOT USED | Bandi, Kolokolov, Pirino & Renò (2020), "Zeros", Management Science, doi 10.1287/mnsc.2019.3527 | not fetched | none | A search snippet suggests zero returns are not mainly due to discreteness, which would argue against the tick-grid reading. Unread, so it carries nothing. To be requested. |

Our stores' measurement for step 2 is step 1's: on 738 live series the step-only deletions are prints
equal to earlier prints on the grid (CNQ.TO, 068270.KO).


## 3. Step 3: the options refined, and the recommendation

**Reconciliation.**
- *The code* (what runs): `part_s` and `part_s9` pair the served series with the clean walk by
  position; `part_s7` already pairs by date and admits only the planted stale bar as missing (dated
  2026-10-15). `split_adjust` declares every deletion in `RecordReading.dropped`, and step 1 found the
  declaration complete on every row of every seed and every live series.
- *The vault and record* (what was ruled): S1's text, *"every APPLICATION equals the clean walk"*;
  S8(b)'s, *"the twin - nothing stale (c = 0) - loses no bar to a deletion"*; R3's *"Nothing about the
  check may be changed to accommodate the build"*; R-CL1114-1's switch, ruled (addendum 1845).
- *The sources* (what is known): prices cluster on a grid (Harris 1991, A; Holý & Tomanová 2022, A),
  so equality with an earlier print is ordinary. The cleaning literature reports deletion as a tolerated
  share (VOLARE, Chen et al., both E), but the one equality-aware rule read (VOLARE's γ) is built so that
  equal prices are NOT flagged. No source measures genuine prints lost against a known truth.

**Where they disagree, and why.**
1. *Our own row against our own measurement.* CL-1522's cell says the two deleted bars are *"S8's known
   cost, reported only"*. Step 1 shows that is wrong: S8 reports real-bar loss only where the adjustment
   landed on the next session after a STALE print, and S8(b) bars loss in a world with nothing stale.
   The cell was written before the measurement (a stale document); it is corrected by dated note when the
   row's cells are next written.
2. *The cleaning literature against E4.* It tolerates a deletion share because it has no truth to check
   against. Our gate worlds have one: the clean walk. Where truth is known, a lost genuine bar is
   measurable, and the literature's own over-cleaning warning (VOLARE) names it a harm. So E4 does not
   contradict the sources; it measures what they could not.

**Recommendation: E4, everywhere the gate judges exactness positionally.**
- *Reading.* An application's exactness is read BY DATE over the bars served: each served bar against
  the clean walk at its own date, max |log diff| < 1e-6 (S1's tolerance, unchanged).
- *Completeness.* In a world that plants no print from the other side (every `part_s` and `part_s9`
  world), no bar up to the last served may be missing, declared or not. A missing bar makes the
  application inexact.
- *Where.* `part_s` (read by S1, S4-B' and S6) and `part_s9` (read by S9). `part_s7` is already by date
  and keeps its stale-bar admission. No scope, threshold, plant or invariant text moves; S1's sentence is
  measured as it reads.
- *Reported, deciding nothing.* Each part's count of applications that declared a deletion, and how
  many of those bars the world planted as stale (zero in these worlds).

**What E4 costs.** With the step on, the gate reads RED wherever CL-1549 deletes real bars (seed
20270303 today). That is the right verdict: the switch would ship CL-1549 on three live series. So the
switch now waits on three acts, in order: R-CL1520-1's re-plant, this repair, and CL-1549's fix.

**Rejected.** E1, because it is right only by accident. E2 and E3, because each reads k=377 GREEN while
two real bars are gone, which loosens S1 to let the switch land (R3).

**Four-step: step 3 of 4**


## 4. Step 3, restated: the recommendation changes to E0

*Why restated:* designing step 4's gate (`scripts/mc_cl1522_exactness.py`, not yet committed) showed
that section 3's E4 moves no verdict. The gate loads the F70 gate three times — as it is (E1), with the
two positional `exact` expressions replaced by E4, and by E3 — over the same worlds. Run on the seen
seeds only (design evidence, never scored):
- seed 20270303, all four arms (off_none, on_none, off_declared, off_silent): E4's exact equals E1's on
  every judged row (1,397 to 1,764 rows per arm), and every invariant reads the same under both;
- the on_none arm on 20261013, 71, 739972 and 20270301 to 20270306: the same, on every row. On 739972,
  11 S9 rows have a bar missing; both readings agree on each.

So in these worlds the positional pairing gives the right VERDICT. It gives the wrong REASON: it reports
k=377 as 1,031 bars off, where by date the truth is two real bars missing. It is right because these
worlds plant no print from the other side, so any missing bar is a real bar lost, and a lost bar
misaligns every bar after it.

**This re-diagnoses CL-1522 (R3: a build that moves no verdict means the gap was misidentified).** The
20270303 RED with the step on is TRUE: it is CL-1549 (real bars deleted), seen through a measurement that
names the wrong cause. CL-1522's claim that the gate reds *"on a measuring defect"* is withdrawn: the
measurement's verdict is right and its stated magnitude is wrong.

**Recommendation: E0 — change no check.**
- S1, S4-B', S6 and S9 keep their exactness reading as it is. No §46.3 act.
- CL-1522 is closed as re-diagnosed: the gate's RED is CL-1549's, and CL-1522's cells are corrected by
  dated note.
- The positional pairing's one weakness is stated as a limit: in a world that plants a true stale print
  inside `part_s` or `part_s9`, it would red a correct deletion (a false alarm, failing safe). No such
  world exists. If one is ever added, E3's form is needed for that bar alone, as `part_s7` already does.
- The switch waits on R-CL1520-1's re-plant and on CL-1549's fix, not on this row.

**Rejected:** E4. It is right, but it changes a check and moves no verdict, so it would buy only a
diagnostic. E2 and E3 for section 3's reasons.

**Four-step: step 3 of 4**


## 5. Step 4a: pre-registration (fixed before the gate runs on its seeds)

**Simulation leg:** scripts/mc_cl1522_exactness.py

**Gate:** scripts/mc_cl1522_exactness.py (committed alone after this section)
**Gate under test:** `scripts/mc_f70_data_acts.py` at blob `e519b48d3641437e1926a034ce700c529d68f70d`
**Gate under test:** `adaptive_apex/series/split_adjust.py` at blob `9fb9621a33ae33849877884a68d16e9a10d30f4f`
(the gate reads both pins from `research/cl1522/pins.json`, committed with this section, and refuses to
run if either file differs)
**Seeds:** 20270307 and 20270308, one run each, records artifacts/mc_cl1522/run1.json and run2.json.
Neither seed was run before.
**Seeds already seen (design only, never scored here):** 20261013, 71, 739972, 20270301 to 20270306.

**Deciding inputs:** C1, C2, C3, C4

**Arms**, each in its own process, over the F70 gate's own `part_s`/`judge_s` and `part_s9`/`judge_s9`:
- `off_none`: step off, nothing planted;
- `on_none`: LOCATED_STEP on in-process (the switch is parked), nothing planted;
- `off_declared`: step off; every APPLIED result loses one real bar 10 bars after its applied bar and
  declares it in `dropped`;
- `off_silent`: the same bar lost, undeclared.

Each arm is read three ways: E1 (the gate as it is), E4 (by date, no bar missing) and E3 (by date,
missing equals declared), which differ only in the two exactness expressions.

**Criteria (the claim under test is E0: the gate as it stands judges its worlds correctly):**
- **C1:** `off_none`: E1 reads S1, S4, S6 and S9 True, and E4's exact equals E1's on every judged row.
- **C2:** `off_declared`: E1 reads S1 False.
- **C3:** `off_silent`: E1 reads S1 False.
- **C4:** `on_none`: E4's exact equals E1's on every judged row, bars missing or not.

**Outcome rule:** GREEN if C1 to C4 hold on both seeds: E0 stands and no check changes. RED otherwise: E0
is not recommended, and E4 is reopened on the measured disagreement.

**Materiality:** every criterion is a boolean or an exact count of zero; one row decides. No tolerance.

**Feasibility, declared before scoring:** each deciding input is counted from its decision times, S1's seen
raw rows that the shipped rule APPLIES with the step off and nothing planted (the gate's own
`raw_seen_applied`), against the floor of 1 (`prereg_feasibility.require_inputs`).

**Reported, deciding nothing, with predictions:**
- E3 reads S1 True under `off_declared` (its blind spot) and False under `off_silent`;
- `on_none` may read S4 (or S1, S6, S9) False wherever CL-1549 deletes a real bar, under E1 and E4 alike;
  the count of its rows with a bar missing is reported;
- the planted loss rarely reaches S9's young rows (they are mostly held and cut short), so S9 may stay True
  under the plants.


## 6. Step 4b: results against the pre-registration at 32cbb0b5

Gate 282956a1 (committed alone). Records: `artifacts/mc_cl1522/run1.json` (seed 20270307) and
`artifacts/mc_cl1522/run2.json` (seed 20270308). Each carries both pinned blobs and a feasibility block
declared before scoring: 553 and 610 decision times per input (S1's applied seen rows), against a floor
of 1. Both are feasible.

| Criterion | Seed 20270307 | Seed 20270308 |
|---|---|---|
| C1 off_none: E1 GREEN on S1, S4, S6, S9; E4 equals E1 on every row | PASS (1,323 rows, 0 differ) | PASS (1,396 rows, 0 differ) |
| C2 off_declared: E1 reads S1 False | PASS (1,273 rows with the planted bar missing) | PASS (1,345) |
| C3 off_silent: E1 reads S1 False | PASS (1,273) | PASS (1,345) |
| C4 on_none: E4 equals E1 on every row | PASS (1,736 rows, 0 differ) | PASS (1,792 rows, 0 differ) |

Outcome, by the pre-registered rule: **GREEN**. E0 stands.

**Reported, deciding nothing.**
- E3 reads S1 True under `off_declared` on both seeds, and False under `off_silent`, as predicted. That
  is E3's blind spot measured: it blesses a declared loss of a real bar.
- `on_none` deleted no bar on either fresh seed, so the gate read GREEN with the step on. CL-1549's
  exposure in the gate's worlds is seed-dependent: 20270303 and 739972 of the seen seeds, none of the
  fresh two. Its live exposure (three series) stands as measured in step 1.
- Under both plants, S6 reads False alongside S1 (both read `part_s`'s exact), and S9 stays True (the
  planted loss falls beyond the young rows' cut), as predicted.

**Recommendation, unchanged from section 4: E0.**
- Change no check. The gate as it stands judges its worlds correctly: it reds a lost real bar, declared
  or not, and E4 would not move one verdict.
- CL-1522 closes as re-diagnosed. The 20270303 RED with the step on is TRUE, and it is CL-1549's. Its
  cells are corrected by dated note.
- The limit is stated: a world that plants a true stale print inside `part_s` or `part_s9` would need
  `part_s7`'s form for that bar.
- No ruling is needed: nothing in a check, a threshold or a decision path moves.

**Agreement:** the store leg (step 1: the step deletes real prints on three live series, and declared
always equals missing), the planted runs (E1 reds every planted loss; E4 equals E1 on every row of eleven
seeds) and the reconciliation agree. The positional reading is right in verdict and wrong only in the
magnitude it reports. The sources disagree in part: the cleaning literature tolerates a deletion share
(VOLARE, Chen et al.). We do not follow it, because our worlds hold the truth it lacks, and its own
over-cleaning warning names the harm.

**Four-step: READY**
