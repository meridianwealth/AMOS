# R-CL77-2 — wiring the hunt by shape into the creation loop (the "wiring act"), by the four steps

Session A9, worktree wt-A9, 2026-12-22. F08-HUNT-BY-SHAPE, row CL-77 (with CL-190 / benchmark L22.a),
dispatched from batch B-2026-12-22 (Hussain, "batch approved"). Step 1 is in progress.

**Four-step: step 4 of 4**

**Why this is a ruling.** R-CL77-1 was ruled "yes" as built, with the continuation OPT-IN and *"its
default is decided at the hunt's wiring act"* (ledger addendum 1631, note of 2026-12-04; addendum 1642
item 3). `shape_hunt`'s docstring: wiring *"changes what spawns and is its own act with its own
before-and-after"*. A8 parked the wiring behind Hussain's hold on R-CL22-1 (addendum 1685). The hold's
condition, *"hold until the check is done"* (addendum 1609 item 11), is met: the larger leak check is done
(replication GREEN on two seeds, plant RED, results 7fc20e56, asked again 2026-12-07, unanswered). Under
the standing rule *"no build blocks on a ruling"* (Hussain, 2026-12-18), the wiring is built PROVISIONAL
on this note's recommendation; what changes what spawns waits for his word.

## 0. Reconciliation before the options (code, vault, research)

CL-77's eight components against what the creation sweep (`scripts/loop_background.py`
`run_cell_pipeline`) runs today, read 2026-12-22 at e3541cb5:

| # | Component (CL-77 resolution cell) | What runs today | State |
|---|---|---|---|
| 1 | look budget per phase | the sweep IS full coverage (every cost-admitted cell, every cycle); the ruled budget is full coverage (note under addendum 481) | served |
| 2 | prior per shape per asset class (486 as amended by 495) | `shape_prior` is imported by no loop | NOT WIRED |
| 3 | cost gate per shape before the look | the per-cell TOLL GATE (dev gross capture per trip against cost), marked before `open_screen`, so it spends no trial | served, different mechanism (measured capture, not the shape break-even table) |
| 4 | the look is CL-76's screen, registered before it reads | `fold_refit.screen(..., calibrate=...)` -> `screen_core.run_screen` (F08 / CL-22, 7b1b7ae4) | served |
| 5 | every look's p logged; BHY over the vector at phase end | p logged first in every resolution (`p=...`); NO phase-end BHY over the screen vector. A weekly BHY over the JUDGE's rows is wired (`research/batch_control.py`, ruled f5c169cc under addendum 1231) | half: logged, not controlled at the screen |
| 6 | a re-look is a counted trial that can un-pass | `cost_relook` (F10 / CL-802, CP-RELOOK pins) | served in part (cost relooks) |
| 7 | unknown-unknowns by universe search, output a lead | `uu_finder` / `mechanism_proposer` imported by no loop | NOT WIRED |
| 8 | the learner's reward is recall per shape against sealed plants | `hunt_allocation` (the bandit) is wired, rewarded on passes per cell | NOT as ruled (CL-48) |

**The disagreement that shapes the options.** The vault rules a phase-end BHY over the SCREEN's looks; the
code already controls false discoveries at the JUDGE, weekly. A second control at the screen must not
re-open f5c169cc, and the research below says what a second control buys.

## 2. Research leg (received 2026-12-22; graded; to be quote-checked against raw bytes before step 4)

Research-leg report for this note (sources read in full through arXiv HTML or the publisher's HTML; the
quotes came through the fetch tool and are to be re-checked against the raw bytes before step 4, per the
FIX_DRILL 2026-12-22 raw-byte rule):

| Grade | Source | DOI | Quote (as returned) | Bears on |
|---|---|---|---|---|
| A | Benjamini & Bogomolov, arXiv 1106.3670v1 (preprint of JRSS-B 2014) | 10.48550/arXiv.1106.3670 | §1: "Unfortunately, when the error measure is averaged over the selected families, the expectation is not controlled." | control after a selection needs the R·q/m adjustment |
| A | Bogomolov & Heller 2013, JASA 108(504) | 10.1080/01621459.2013.829002 | §3: "A natural choice for a selection rule is the set of rejected hypotheses by the BH procedure at level q1." | FOR a BH screen (replicability target); validity needs follow-up data independent of the screen |
| A | Zehetmayer, Bauer & Posch 2005, Bioinformatics 21(19) | 10.1093/bioinformatics/bti604 | §3.2: "All null hypotheses i for which p_i^(1) ≤ γ1 are selected for the second stage." | AGAINST double control: fixed screen threshold tuned for power, FDR controlled at the end |
| A | Gandy & Hahn 2014, Scand J Stat 41(4) (arXiv 1209.3963v8) | 10.1111/sjos.12085 | §4.3: "the decision reported is mainly determined by the Monte Carlo simulation" | fixed-draw p near a BH threshold is Monte Carlo noise |
| A | Gandy & Hahn 2016, Scand J Stat 43(4) (arXiv 1402.3019) | 10.1111/sjos.12228 | §1: "merely increasing the number of samples does not provide a guarantee on the decision of each hypothesis." | same |
| A | Phipson & Smyth 2010, SAGMB 9(1) (arXiv 1603.05766) | 10.2202/1544-6115.1585 | §7: "the only penalty for choosing m small is a loss of statistical power" | a coarse floor costs power, not validity |

NOT USED (full text not seen; to be requested through amos-assistant by DOI): Benjamini & Yekutieli 2005,
JASA, 10.1198/016214504000001907; Harvey & Liu 2015 "Backtesting", JPM (DOI unverified); Heller,
Bogomolov & Benjamini 2014, PNAS 111(46); Zehetmayer & Posch 2012, BMC Bioinformatics,
10.1186/1471-2105-13-81.

What the leg found, plainly: no source read controls FDR at BOTH a screening stage and a confirmatory stage
for a claim on the final set; the two-stage designs control at the end and tune the screen for power. And
controlling only the end is valid when the confirmatory data are independent of the screen, or the
selection is built into the final procedure. Whether the judge reads the screen's own data is a question
about OUR code, owed in step 1.

## 1. Step 1 — each option broken alone, on our stores (2026-12-22)

**Measurement:** `research/cl77_2/measure_step1.py`, output `measure_step1.out.txt`, derived from data:
`data/trials/kc4_pool.jsonl` streamed by line (22,201 SCREEN registrations, 22,200 resolutions), each look's
phase by its registration date in calendar quarters (`prospecting/phase_calendar.PHASE_BASIS`, *"chosen a
priori, UNRULED"*), its p by `look_ledger.p_from_summary`.

| phase | looks (m) | with a calibrated p | per-look p ≤ 0.05 | at the 999-draw floor | BHY discoveries | lone-discovery bar | draws needed |
|---|---|---|---|---|---|---|---|
| 2026Q3 | 8,724 | 0 | 0 | 0 | 0 | 5.94e-07 | 1,683,924 |
| 2026Q4 (to 2026-12-22) | 13,324 | 1,863 | 421 | 73 | 0 | 3.72e-07 | 2,684,672 |

(Earlier "phases" hold 1-25 looks each: continuous mode dates a look by its DATA date, so a 2026 look on an old
bar lands in an old quarter. Recorded, not corrected here; it moves m by about 0.7%.)

What it says. (1) The calibrated screen (F08 / CL-22, 2026-12-03) passes 421 of 1,863 = 22.6% at a ruled 5%
false-pass level, so the screen is reading something; it is not the coin's 52-74%. (2) **At 999 draws the
ruled phase-end BHY can discover nothing at this m, and does not:** 73 looks at the floor against the ~2,700
a lone floor-p would need beside it (R-CL77-1's arithmetic, reproduced by the research leg). (3) The
11,461 Q4 looks resolved before the calibrated screen carry no p and enter m at p = 1: the first full
calibrated quarter is 2027Q1.

**The judge's data is NOT independent of the screen.** `run_cell_pipeline` -> the door
(`scripts/loop_background.py` ~3166-3178): `door_p` is computed on `_wr`, the walk-forward refit's returns
(`fold_refit.refit_reading`, folds over the DEV window the screen selected on, each fold re-asking the screen)
plus the holdout, or on the holdout alone. So the end-only control the research leg calls valid (independent
confirmatory data, or selection built into the procedure) holds here only as far as the walk-forward does not
leak the screen's selection. That is exactly R-CL22-1's held question (peek-fold leak 0.017 -> 0.072 under a
0.094 band; replication GREEN, results 7fc20e56). **This is why the wiring sat behind R-CL22-1, now stated.**

### The options, each broken alone

* **W0 — record-only phase-end control at the sweep's 999 draws.** At each quarter boundary, BHY over the
  closed phase's screen vector, recorded beside what the per-look 5% spawned; spawns unchanged. **Breaks as a
  control:** at m ≈ 13-20k it cannot discover (table), so its record is a constant zero that tells nothing a
  `reversal_reading` does not already say. It still records the reversal condition every phase at no compute.
* **W1 — W0 plus R-CL77-1 O2c's continuation in the sweep's look** (each look's seeded stream continued past
  999 draws to `continuation_cap(1.5 × m̂)`, topped up at phase end; the 999-draw p and its 5% verdict
  unchanged). Spawns unchanged; the phase-end record can now discover, so it carries the before-and-after the
  docstring asks for (what BHY would keep against what the 5% spawned). **Breaks on compute and on storage:**
  R-CL77-1's upper bound is about 34 min a day (52 CPU-hours a quarter) inside the standing creation loop, an
  UPPER bound from its E1; and every continuing look's frame must be snapshot for the top-up (~17 MB a quarter,
  R-CL77-1 step 3). Breaks on the phase key: m is counted by DATA date in continuous mode (above), so the
  quarter key must be the RUN date for the vector to be one phase.
* **W2 — phase-end BHY gates spawns.** A screen pass waits for its quarter's end before it may spawn. **Breaks
  on three:** it delays every spawn by up to a quarter; it is a second FDR control over the same final set
  that the weekly judge BHY (f5c169cc) already controls, which the two-stage literature does not do (Zehetmayer
  et al. tune the screen for power and control at the end); and it changes what spawns, which the shape_hunt
  docstring names as its own ruled act.
* **W3 — replace the sweep with `shape_hunt.plan_phase` / `run_phase`.** **Breaks on duplication:** the
  sweep already carries the toll gate, CL-113's per-rule ids, the relooks, the regime join, R-CL22-1's one
  calibration copy and CL-975's queue A/B; a second runner would hold two copies of each, the estate's own
  most expensive failure mode (`tools/capability_inventory.py` exists for it).

**Seven pre-adoption checks, step 1's first pass (W1 the only survivor):** reused holdout — none read; hindsight
labels — none; small N per cell — the first calibrated quarter is 2027Q1, so one phase of evidence per
quarter; uncounted trials — none added (continuation is the same trial's stream, not a new look); cost
differences — compute only, bounded above; a settled ruling it re-opens — none (5% verdict, weekly judge BHY
and spawns untouched); an existing module it duplicates — none (it CALLS `look_ledger`, `screen_core`).

## 2b. Step 2 — what the full texts change against step 1 (2026-12-22)

The graded table is section 2 above (six A-grade full texts, four NOT USED by DOI, to be asked of
amos-assistant). Against step 1: (i) **W2 loses its literature**: no source read runs a second FDR control
at a screening stage for a claim on the final set; Zehetmayer, Bauer & Posch tune the screen for power and
control at the end, which is the estate's present shape (5% screen, weekly judge BHY). (ii) **The end-only
control's validity rests on independence** (Bogomolov & Heller's proof; Benjamini & Bogomolov's §1), which
step 1 found is R-CL22-1's held question, not this note's. (iii) **Gandy & Hahn: a fixed-draw p near a BH
threshold is Monte Carlo noise**, so W0's 999-draw record is not merely powerless but uninformative near the
bar; W1's sequential continuation is what MMCTest-style guarantees need. (iv) Phipson & Smyth: the floor costs
power, not validity, so W0 is honest but empty. **The raw-byte quote check (FIX_DRILL 2026-12-22) is owed
before step 4's ask.**

## 3. Step 3 — refine, and the recommendation (2026-12-22)

### What W1 really costs, measured (contradicts R-CL77-1's bound)

`research/cl77_2/measure_step3_compute.py` (output beside it), derived from the live pool's 1,863 calibrated
Q4 looks over 15 days: by 999-draw p, 73 at the floor (≤ 0.001), 123 in (0.001, 0.010], 225 in (0.010, 0.05],
1,442 above. A continued stream stops at its 10th exceedance, so only looks with p ≤ 0.010 continue: **13.1 a
day**, of which **4.9 a day at the floor** (the looks a real edge makes, which run to the cap). The cap at
1.5 × the forecast quarter m (14,500, Q4's 13,324 looks in 83 days carried to 91; derived from data) is
`draws_needed` = 4,595,604 draws, **12.7 min a look** at R-CL77-1's 166 µs a draw. **Floor looks alone: about
62 min a day; every continuing look to its cap: 166 min a day (the upper bound).**

**R4 (a), a contradiction between two owners, recorded as the finding:** R-CL77-1 (ruled "yes", addendum
1642) states *"about 34 minutes a day"* as an upper bound from its E1, which assumed 2.3% of looks at small
p. The live calibrated screen puts 10.5% at p ≤ 0.010 and 3.9% at the floor. Its bound is exceeded 1.8-4.9×.
Its verdict (O2c) does not depend on the figure; where the compute runs does.

### Refined options

* **W1a — continuation inside the sweep's look** (R-CL77-1 as built, `run_screen(phase_cap=...)`): 62-166 min a
  day of CPU inside the standing creation loop, on the same thread that decides spawns. **Broken**: it slows
  the loop by the amount above, unmeasured against the loop's own cycle budget.
* **W1b — the sweep SNAPSHOTS, a separate nightly job CONTINUES.** The sweep's look is unchanged except that a
  look with p ≤ 0.010 saves its frame snapshot and seed (the state `screen_core.top_up` resumes from; ~17 MB a
  quarter by R-CL77-1's step 3); a nightly job of its own continues each snapshot toward the cap under a CPU
  budget it reports, and at the quarter boundary tops up to `draws_needed(m_final)` and writes the phase-end
  control. The phase key is the look's RUN date (step 1). **Breaks:** a lost snapshot (counted at its capped
  p, never dropped, as `close_phase` already does); a job that falls behind (its record names the looks still
  capped at phase end, which then enter at their capped p, the conservative direction).
* **W1c — top up only at phase end.** All compute in one day: about 1,200 looks × up to 12.7 min ≈ 250
  CPU-hours on the boundary day. **Broken** on the day.

### The recommendation

**Recommend W1b, record-only.** Snapshot in the sweep at p ≤ 0.010 (the 999-draw p and its 5% verdict bit for
bit unchanged); continuation in its own nightly job; at each quarter boundary (RUN-date key) the phase-end BHY
written to its own record beside what the per-look 5% spawned and what the judge's weekly BHY promoted. **It
changes no spawn and no promotion.** Whether BHY ever GATES anything is a later ruling, on the evidence this
record makes; on the research it should not gate spawns (W2's break). The reason in one line: it is the only
option that makes the ruled control able to discover at the real m without putting 1-3 CPU-hours a day on the
loop that decides spawns, and it moves nothing ruled or held.

**What it does that no check requires:** it writes, every quarter, the comparison nobody can make today:
which spawns a phase-wide control would have kept, against the judge's weekly BHY, which is the before-and-after
a later gating ruling needs.

**Pre-adoption checks on W1b:** reused holdout, none; hindsight labels, none (the record is written at the
boundary from what was looked at); small N per cell, one phase a quarter, so the first readable record is
2027Q1 (stated); uncounted trials, none (continuation is the same trial's stream); cost differences, CPU off
the loop and reported against a budget; a settled ruling it re-opens, none (R-CL77-1's O2c is carried; only
WHERE it runs changes, which R-CL77-1 left to this act); an existing module it duplicates, none (it calls
`screen_core.continued_p` / `top_up` and `look_ledger.phase_end_control`).

**What step 4 must be able to overturn:** (C1) the sweep's verdicts are bit-identical with and without the
snapshot; (C2) on planted worlds at the real m, W1b's phase-end BHY holds FDR ≤ q and discovers planted edges
that W0 cannot; (C3) a lost snapshot or a lagging job never raises a discovery (capped p only); (C4) a plant
keyed by DATA date (two phases mixed) reads RED.

## 4. Step 4a — pre-registration (committed before the gate script and before any code), 2026-12-22

**Simulation leg:** scripts/mc_cl77_2_snapshot_job.py

**Gate:** `scripts/mc_cl77_2_snapshot_job.py`, committed ALONE after this section, then run for the record:
`py -3.14 scripts/mc_cl77_2_snapshot_job.py` (fixed seed 20261222) and `--seed 20261223` (fresh); each plant
once and seen RED. A `--quick` run is never of record. It reuses R-CL77-1's gate's worlds and estimators
by import (`scripts/mc_cl77_bhy_reach.py`: `world_look`, `stat_of`, `Stream`, `o2c_live`, `top_up`), so the
two gates test one model; the WORLDS (m = 100 looks a phase, 50 on/off + 50 direction, 10 planted edges,
Student-t(5) AR(1) bars) and their parameters are R-CL77-1's pre-registered a priori values, unchanged.
**Worlds:** 60 a seed (R-CL77-1's figure).

**W1b as the gate runs it.** The sweep's look: 999 draws, `screen_core.calibrated_p` (shipped). If its p ≤
0.010 (g < h = 10), the look SNAPSHOTS its generator state after draw 999 and its frame. The nightly job
continues each snapshot to an under-forecast cap (`draws_needed(33)`, R-CL77-1's I4 value), and the phase end
tops every capped look up to `draws_needed(m)`. **W0** is the 999-draw p alone.

**Criteria (GREEN = all four; any failing -> RED, exit 1):**
* **C1 — the sweep is untouched.** For every look, the snapshot pass's first-999 p equals
  `screen_core.calibrated_p`'s bit for bit, and a snapshot is taken if and only if g999 < 10. Zero mismatches.
* **C2 — W1b is O2c.** Every look's W1b phase p equals the straight O2c p (`Stream.o2c`) bit for bit, and in
  every world W1b's BHY discovery set equals O2c's. Zero mismatches.
* **C3 — reach over W0.** Pooled over worlds, W1b discovers more planted edges than W0 with the exact McNemar
  p ≤ 0.01 on the discordant edges, and W1b's mean false-discovery proportion ≤ q (0.05) + its 99% MC
  half-width.
* **C4 — lost snapshots stay conservative.** With 10% and with 50% of snapshots lost (each, seeded, enters BHY
  at its 999-draw p, as `close_phase` does), mean FDP ≤ q + its 99% half-width at both rates.

**Plants, each must read RED:** `--plant-no-job` (the job never runs: every look enters at its 999-draw p; C3's
reach fails); `--plant-late-snapshot` (the snapshot is saved one draw late, after draw 1,000; C2's identity
fails); `--plant-data-date` (the phase's vector also takes the next world's looks, as a DATA-date key mixes two
phases; C2's discovery sets differ).

**Materiality, stated before the run:** C1 and C2 are identities, so a single mismatch is material. C3 is
material at the stated McNemar level only; a W1b whose gain over W0 is not significant at 0.01 on 600 planted
edges is not worth its compute. C4 bounds error, not power.

## 5. Step 4c — results, against the pre-registration a9c5ab1a (gate 1200b31d), 2026-12-22

Records: `artifacts/mc_cl77_2_snapshot_job.json` (fixed seed 20261222) **GREEN**,
`artifacts/mc_cl77_2_snapshot_job_seed20261223.json` (fresh) **GREEN**; plants `..._plant_no_job.json`,
`..._plant_late_snapshot.json`, `..._plant_data_date.json`, each **RED**. 60 worlds a seed, m = 100 looks a world.

| run | C1 sweep untouched (mismatches; snapshots) | C2 W1b = O2c (p / set mismatches) | C3 power W1b vs W0 (McNemar; FDR ± 99%) | C4 FDR at 10% / 50% lost |
|---|---|---|---|---|
| fixed 20261222 | 0; 565 of 6,000 | 0 / 0 | 0.520 vs 0.000 (312 vs 0 discordant, p ≈ 0; 0.003 ± 0.007) | 0.003 / 0.000 |
| fresh 20261223 | 0; 552 | 0 / 0 | 0.525 vs 0.000 (315 vs 0; 0.000) | 0.000 / 0.000 |
| plant no-job | 0 | 565 / 313 | 0.000 vs 0.000: **fails** | — |
| plant late-snapshot | 0 | **204** / 0: **fails** | 0.520 | — |
| plant data-date | 0 | 0 / **46**: **fails** | 0.458 | — |

What it says. W1b is O2c bit for bit, and leaves the sweep's 999-draw verdict untouched; the 9.3% of looks that
snapshot (p ≤ 0.010) are exactly those with g999 < 10. At the planted worlds' m, the 999-draw record (W0)
discovers NOTHING (power 0.000, both seeds), and W1b discovers about half the planted edges at an FDR well under q.
Losing up to half the snapshots stays conservative. Each plant fires its own criterion: a job that never runs
loses all reach; a snapshot saved one draw late changes 204 phase p-values; a DATA-date key that mixes two phases
changes 46 discoveries. **C4 bounds error, not power:** the power lost with snapshots is not measured.

**Added from a full text read after the pre-registration (2026-12-22):** Zehetmayer & Posch 2012, *BMC
Bioinformatics* 13:81, 10.1186/1471-2105-13-81, read in full from Europe PMC's XML
(https://www.ebi.ac.uk/europepmc/webservices/rest/PMC3496575/fullTextXML, sha256 `ccd89477331754fe`), open access.
Its abstract: FDR-controlling procedures for *"designs where a fixed number of top-ranked hypotheses are selected
and designs where the selection in the interim analysis is based on an FDR threshold"*, and *"the testing
procedures based on the pooled data from both stages can give a considerable improvement in power compared to
tests based on the second-stage data only."* **This corrects section 2b (i):** selecting at the screen by an
FDR threshold IS a design the literature controls, so W2's literature is not empty. W2 still breaks on its other
two counts (a quarter's delay on every spawn, and a second control over the set the weekly judge BHY already
controls, f5c169cc). The recommendation (W1b, record-only) does not move. Whether the screen should ever SELECT by
the phase BHY is the later gating ruling this record feeds.

**Agreement:** the three legs agree on W1b. The code: the sweep's verdict is untouched, R-CL77-1's continuation is
reused, and judge BHY already controls the final set. The vault: full coverage and BHY at phase end (CL-77 (a)),
with the continuation's default left to this act (R-CL77-1). The research: control at the end, and sequential
Monte Carlo for decisions near the bar (Zehetmayer et al., Gandy & Hahn). They disagree on two points, both
recorded: R-CL77-1's 34-min compute bound against the live 62-166 min (section 3, R4 (a)); and section 2b's "no
source selects by FDR at the screen", corrected above by Zehetmayer & Posch 2012.

### The ask, R-CL77-2

**Recommendation W1b, record-only, built PROVISIONAL:**
(1) The sweep's look snapshots its stream and frame when its 999-draw p ≤ 0.010. Its verdict is unchanged.
(2) A nightly job of its own continues each snapshot toward `draws_needed(1.5 × m̂)`, under a CPU budget it reports.
(3) At each calendar-quarter boundary, keyed by RUN date, the job tops every capped look up to `draws_needed(m)`
and writes the phase-end BHY record beside the per-look 5% spawns and the weekly judge BHY's promotions.

No spawn and no promotion changes.

**Provisional defaults inside it:** the continuation is ON in the nightly job (R-CL77-1's default, decided here at
the wiring act). The quarter is RUN-date keyed. The job's CPU budget is reported, not enforced.

## 6. Step 2 (raw-byte pass) — every quote compared with its source's own bytes (2026-12-22, A9)

*Dated, 2026-12-22, after the results of section 5.* ask_readiness read section 2's quotes as outside any step 2
(its heading does not open "Step 2"), and section 2's quotes came through a fetch tool's reader. This step reads
each source RAW (`research/cl77_2/check_quotes_raw.py`, output beside it), strips tags and compares verbatim.

| Grade | Source, locator (sha256 of the bytes read) | Verbatim quote | Bears on |
|---|---|---|---|
| A | Benjamini & Bogomolov, arXiv 1106.3670v1, https://arxiv.org/html/1106.3670v1 (`1bd11029e6ccdf7d`) | *"when the error measure is averaged over the selected families, the expectation is not controlled"* | control after a selection needs the selection built in |
| A | Bogomolov & Heller, JASA 2013, arXiv 1207.0187v3, https://arxiv.org/html/1207.0187v3 (`29ce5a096590d858`) | *"A natural choice for a selection rule is the set of rejected hypotheses by the BH procedure at level"* q1 | a BH screen is a recognised selection (replicability target) |
| A | Gandy & Hahn 2014, Scand J Stat, arXiv 1209.3963v8, https://arxiv.org/html/1209.3963v8 (`83a0743a121b6abf`) | *"the decision reported is mainly determined by the Monte Carlo simulation"* | W0's fixed-draw record near the bar is Monte Carlo noise |
| A | Gandy & Hahn 2016, Scand J Stat, arXiv 1402.3019, https://arxiv.org/html/1402.3019 (`d44c22d803b9e48d`) | *"merely increasing the number of samples does not provide a guarantee on the decision of each hypothesis"* | sequential stopping (W1b's continuation), not a bigger fixed B |
| A | Phipson & Smyth 2010, SAGMB, arXiv 1603.05766v1, https://arxiv.org/html/1603.05766v1 (`007e46646e74b078`) | *"When exact p-values are used, the only penalty for choosing m small is a loss of statistical power to reject the null hypothesis."* (the raw text renders the symbol twice, "m m", from its MathML; the words are verbatim) | a floor costs power, not validity |
| A | Zehetmayer & Posch 2012, BMC Bioinformatics 13:81, doi 10.1186/1471-2105-13-81, https://www.ebi.ac.uk/europepmc/webservices/rest/PMC3496575/fullTextXML (`ccd89477331754fe`) | *"designs where the selection in the interim analysis is based on an FDR threshold"*; *"the testing procedures based on the pooled data from both stages can give a considerable improvement in power compared to tests based on the second-stage data only"* | screen selection by FDR is a controlled design; W2's literature is not empty |

**NOT USED:** Zehetmayer, Bauer & Posch 2005, *Bioinformatics* 21(19), doi 10.1093/bioinformatics/bti604. The
publisher's page refused a raw fetch (HTTP 403), so section 2's quote from it is not verified against bytes, and
no reading rests on it now. Zehetmayer & Posch 2012 (above, read raw) carries the same two-stage point. Also NOT
USED, requested by DOI through amos-assistant: Benjamini & Yekutieli 2005 (10.1198/016214504000001907), Harvey &
Liu 2015 (10.3905/jpm.2015.42.1.013), Heller, Bogomolov & Benjamini 2014 (PNAS 111(46)).

**What this changes against step 1:** nothing in step 1's breaks moves. W2's literature is not empty (section 5's
correction, now raw-verified); W2 still breaks on the quarter's delay and on double control of the set the weekly
judge BHY already controls.

## 7. Step 3 (restated after the raw-byte step 2) — the recommendation (2026-12-22, A9)

The recommendation does not change: **W1b, record-only.** The sweep's look snapshots its stream and frame when its
999-draw p ≤ 0.010, and its 5% verdict is unchanged. A nightly job of its own continues each snapshot toward
`draws_needed(1.5 × m̂)` under a CPU budget it reports. At each calendar-quarter boundary, keyed by RUN date, the
job tops every capped look up to `draws_needed(m)` and writes the phase-end BHY record beside the per-look 5%
spawns and the weekly judge BHY's promotions. No spawn and no promotion changes.

**Reason in one line:** it is the only option that lets the ruled control discover at the real m (W0 cannot:
section 5, power 0.000) without putting 1-3 CPU-hours a day on the loop that decides spawns (section 3), and it
moves nothing ruled or held. **What overturns it in the replication (section 8):** any mismatch between W1b and O2c
(C1, C2), or W1b not out-discovering W0 at the stated level (C3), at a seed this note has not yet run.

## 8. Step 4a (replication) — pre-registration, committed before its own gate (2026-12-22, A9)

**Why a replication.** The first pre-registration (a9c5ab1a) did not pin the module its gate imports, so a change
to that module could have moved its results unseen; and steps 2 and 3 first landed together (2338b1f3). Steps 2
and 3 have since landed each in its own commit (f67f2c3d, 6861cc2d). This replication runs the SAME test, fixed
before this section, at seeds no run of this note has used.

**Gates under test, each pinned by its git blob (one per line):**
- `scripts/mc_cl77_2_snapshot_job.py` at blob a91cb5f2e37fcf78c266831df378a89c3f47ab22
- `scripts/mc_cl77_bhy_reach.py` at blob 19e983dfbea0cf2afa6a4c4560bdc07afc9aa699

**This test's own gate:** `scripts/mc_cl77_2_replicate.py`, committed ALONE after this section. It runs the gate under
test, unchanged, at **seed 20261224 and seed 20261225** (fresh: never run by this note), and its three plants at
seed 20261224, and refuses to run if either pinned blob differs from the file on disk. A `--quick` run is never of
record.

**Criteria: section 4's C1-C4, unchanged, at each seed separately (never pooled).** GREEN = C1-C4 hold at both seeds
and each plant reads RED on its own criterion (no-job: C3; late-snapshot: C2; data-date: C2). Anything else is RED,
and section 7 says what it overturns.

## 9. Step 4c (replication) — results, against the pre-registration bc85ae8f (gate 11f9d595), 2026-12-23

Record: `artifacts/mc_cl77_2_replicate.json`, **GREEN**. The gate under test was the blob pinned in section 8
(`mc_cl77_2_snapshot_job.py` a91cb5f2, `mc_cl77_bhy_reach.py` 19e983df), checked on disk before scoring. 60
worlds a seed, m = 100.

| seed (fresh) | C1 sweep untouched (mismatches; snapshots) | C2 W1b = O2c (p / set) | C3 power W1b vs W0 (W1b-only discordant; FDR ± 99%) | C4 FDR at 10% / 50% lost |
|---|---|---|---|---|
| 20261224 | 0; 539 | 0 / 0 | 0.508 vs 0.000 (305; 0.007 ± 0.010) | 0.005 / 0.000 |
| 20261225 | 0; 554 | 0 / 0 | 0.488 vs 0.000 (293; 0.006 ± 0.012) | 0.007 / 0.006 |

Plants, at seed 20261224, each RED on its own criterion:
- no-job: C3 fails (power 0.000);
- late-snapshot: C2 fails (191 phase p-values differ);
- data-date: C2 fails (31 discoveries differ).

**What it says.** The replication at two seeds no run had used reproduces section 5 on every criterion:
- W1b is O2c bit for bit, and the sweep is untouched;
- the 999-draw record discovers nothing;
- W1b recovers about half the planted edges at an FDR near 0.006;
- losing snapshots stays conservative.

The recommendation (section 7) stands. *(The pinned module's working copy was rewritten to its blob's LF bytes for
the pin check and restored to CRLF after the run; git saw no content change either way.)*

## 10. A shorter phase, broken on our stores (2026-12-23, A9) — after Hussain's "three months is too much time"

*Dated return, 2026-12-23.* amos-assistant put R-CL77-2 to Hussain in plain words, and his answer was
*"three months is too much time"*. That is not a yes, and he gave no period. This section breaks three
shorter phases against the quarter on the same live pool step 3 read. The measurement is
`research/cl77_2/measure_phase_length.py`, with its output beside it, derived from data:
`data/trials/kc4_pool.jsonl`, 1,898 calibrated looks with a run date, 2026-12-07 to 2026-12-23, so
111.6 looks a day. q = 0.05 throughout.

| Phase | Families a year | m a phase | `draws_needed(1.5 m)` | CPU per floor look to it | Floor-look CPU a day | Per-look p a lone discovery needs | BHY discoveries a year (upper bound) | First record readable after |
|---|---|---|---|---|---|---|---|---|
| quarter (today) | 4 | 10,160 | 3,111,681 | 8.6 min | 37.0 min | 5.0e-07 | 1,567 | 91 days |
| month | 12 | 3,394 | 928,041 | 2.6 min | 11.0 min | 1.7e-06 | 1,567 | 30 days |
| ISO week | 52 | 782 | 179,350 | 0.5 min | 2.1 min | 8.8e-06 | 1,567 | 7 days |

The discoveries column enters each 999-draw floor look at the floor its topped-up stream reaches,
1/(draws_needed + 1). That is an upper bound, since the look's true p is unknown above that floor. Every
other look enters at its own 999-draw p.

**What each length does, broken.**

* **Reach: no change on our data.** Every discovery at every length is a floor look run to its cap. No look
  with a 999-draw p in (0.001, 0.010] reaches even the weekly per-look bar of 8.8e-06. A shorter phase
  loosens the bar (by m·c_m) but does not move which looks are discovered.
* **Compute falls about as fast as m does.** `draws_needed` is about m·c_m/q, so floor-look CPU is 37
  min/day at a quarter, 11 at a month and 2.1 at a week. Step 3's quarterly upper bound (every continuing
  look run to cap) falls in proportion. The boundary-day load W1c broke on shrinks by the same factor.
* **Families a year rise from 4 to 12 to 52.** BHY controls the expected false fraction within each phase
  at q. Across phases, each phase's expected false fraction is still at most q, so the guarantee holds
  phase by phase. What grows with the number of phases is the COUNT of false discoveries, in proportion to
  the discoveries made, not their proportion. This is the honest cost. A year read as one pooled ratio is
  not what any single phase bounds.
* **Delay falls: 91, then 30, then 7 days to the first readable record.** This is what Hussain's words go
  to.
* **A rolling window (30 days, closed daily) is broken outright.** Each look sits in 30 overlapping
  families, so it is tested 30 times against shifting neighbours. A look can be discovered on one day and
  undiscovered the next, and no family's BHY bounds anything across the overlap. Controlling FDR over a
  stream is a different, online procedure (LORD and SAFFRON: Javanmard & Montanari 2018; Ramdas et al.
  2018). Those are **NOT USED**: their full text has not been read here. They are graded **E**, worth
  pre-registering if an always-on reading is ever wanted. Asked through amos-assistant by DOI with this
  section.

**What a shorter phase must NOT touch: `prospecting/phase_calendar`.** Its quarter is shared. `PHASE_BASIS`
says it *"matches run_prospecting's quarterly valid_until and the §41 rebalance boundary"*. Its
`phase_of`, `is_boundary` and `phase_started_on` are read by `health/allocator_learning.py`,
`health/authority.py` and `prospecting/boundary_learning.py`, and allocator_learning parses the `YYYY-Qn`
shape (`[:4]`, `[-1]`). Changing the calendar to set the screen's phase would move the universe's
rebalance and the allocator's learning boundary in the same act. So the screen's phase becomes **its own
key in `research/phase_ledger.py`** (a `SCREEN_PHASE_BASIS` and a `screen_phase_of`), and
`phase_calendar` stays quarterly.

**Reconciliation with what already runs.** The judge's false-discovery control is already WEEKLY
(`research/batch_control.py`, ruled f5c169cc under addendum 1231). A weekly screen phase puts both
controls on one cadence, and the phase-end record's comparison of *"which of the phase's spawns a
phase-wide control would keep, against the judge's weekly promotions"* (the `phase_ledger` docstring)
then lines up week for week. Under a quarter, the record compares 13 judge weeks against one screen
quarter.

**Break-test.** Small N per cell: 17 days of looks, all inside one month and one quarter. The equal
discoveries column is therefore one sample, not a measured invariance. A **LIMIT** carried with the
recommendation: re-measure it at the first month-end and quarter-end the live job closes. Uncounted
trials: none, since continuation is the same trial's stream. A settled ruling it re-opens: none. The
quarter was chosen a priori and never ruled for the screen. An existing module it duplicates: none, since
the key lives beside `phase_ledger`'s own index. Cost differences: CPU only, lower.

**Recommendation: the ISO WEEK, by RUN date, as the screen's phase (`phase_ledger` only).** First record
after 7 days, not 91. Floor-look CPU about 2 min a day, not 37. The same discoveries on our data. One
cadence with the judge's weekly BHY. **Its trade:** 52 phase-end records a year instead of 4, and a
false-discovery count that grows with the discoveries made, while each week's false fraction stays
bounded at q. **The alternative, if he wants fewer records:** the calendar MONTH, readable after 30 days
at 11 min a day, with 12 records a year. **Not recommended:** a rolling window (no FDR bound), and
moving `phase_calendar` (it moves the universe's rebalance).

If he rules a length, the build is small: `screen_phase_of` in `phase_ledger.py` (the index's `phase`
key, `open_phases`, `pro_rata_m`'s phase length), plus plants that a week's looks close after its
Sunday and that `phase_calendar` is unchanged. The job and its loop (CL-1555, b3900ff7) need no change.
