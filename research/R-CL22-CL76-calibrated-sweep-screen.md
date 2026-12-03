# R-CL22-CL76: the sweep's registered screen moves from the coin to the per-shape calibrated screen (F08 / CL-22, CL-76, session A8, 2026-12-03)

*Session A8, worktree wt-A8, base c62bb50b. CL-22 and CL-76 were ratified by Hussain in ledger addendum 1095
("accepting all the provisionals as built") and recorded on their cells by addendum 1581 (vault 71eaa168, abbb1a71).
The station 1-3 research is `research/R-F08-screen-wiring-2026-11-20.md` (A12); the first F08 research is
`research/R-F08-hunt-by-shape.md`. Both are read, not repeated.*

## Route (R4)

**The claim, with its file and quote.** CL-22's status cell: *"the creation loop still screens on `m_on > m_off`
(`research/fold_refit.py` `screen`); the ratified `screen_core` is not called on the sweep path"*. At c62bb50b,
`scripts/loop_background.py` resolves every registered screen trial with `_fr.screen(...)`, and
`adaptive_apex/research/fold_refit.py` `screen` ends `return ScreenReading(m_on > m_off, m_on, m_off)`.

* Step 1, our cached data: R-F08 (2026-11-20) measured the coin passing 12,878 of 17,165 decided looks (0.750) on
  `data/trials/kc4_pool.jsonl`, with no look carrying a p-value.
* Step 4, who consumes the value: `present` gates the spawn, the pilot and the judge. Everything downstream reads
  the coin.
* Step 6, the ledger: 1095 ratifies CL-76's five rulings (the level, the fabric's thresholds, the seasonality grid,
  vol_target, the cross-sectional conjunction), as built in `screen_core`. **That answered it**: the module is
  ruled and built, and the sweep does not call it.

## Differential

1. **The wiring is missing (the claim).** `grep "run_screen" scripts/loop_background.py` at c62bb50b finds no call.
2. **The core is unfit to wire** (too slow, or refusing most looks). Separated by measurement:
   * `run_screen` takes 24-172 ms per look at dev spans of 300-5,000 bars (999 draws, scratchpad measure, D).
     At about 230 looks a day that is under a minute a day.
   * The refusals that need no data read are `threshold` (SpecSilent, 4.2% of the last 30 days' looks) and the
     oscillator without volume (addendum 492's HARD fail).
   * Neither makes the core unfit. Ruled out.
3. **The fold refit's re-ask is the same defect.** It is a different consumer. `_fold_select` re-asks `screen`
   on UNREGISTERED training spans, and `run_screen` refuses a look with no trial id by design. That is not this
   gap. It is raised below.

## Gap

**What is missing:** the call from the sweep's registered screen to the ratified per-shape, calibrated screen.
**What the system does today in its absence:** every family is screened by the coin. It passes about 75% of looks
(52% on the sealed nulls of addendum 464), records no p-value, and so leaves CL-77's phase-end BHY with no input.

## Classification

Not money, a venue order, the universe or compliance ("screen" here is the edge screen). Not a §51 or §46.3
amendment. **No new number in a decision path**: the level (0.05), the draws (999), the null model and the
per-shape statistics are `screen_core`'s ratified constants (1095). The one choice made here, refusing
`threshold` and a missing volume mark before the trial is opened, is the core's own rule (`statistic_for`
*"never a nearest neighbour"*; `require_data` *"a HARD fail ... never a waiver"*). Built as RULED, not provisional.

## Pre-mortem

*Assume it failed in a month. Why?*
1. **The pass rate collapses and the judge starves.** That is intended: a coin passing 75% was the defect. The
   rate should fall toward 5% plus the true-edge share. The register's re-measure (owed, below) reads it.
2. **A shape's frame is too short and every look refuses.** A refusal is recorded on the trial as "screen
   refused: ..." and never passes. Its count is visible in the pool.
3. **`fields_held` misreads volume.** It reads the cached files themselves, so a zero column is not held. A
   wrong reading costs oscillator looks (refused) and never passes one falsely.
4. **The probe path re-reads an old coin verdict.** A trial id already in the pool keeps its recorded verdict
   ("edge present" in its line). New looks are calibrated, and old trials are not re-judged, as the trial
   registry's rule requires.

## Research (graded)

| Grade | Source | What it settles here | How read |
|---|---|---|---|
| A | Phipson & Smyth 2010, *SAGMB* 9 | the exact Monte-Carlo p (b+1)/(m+1) that `calibrated_p` computes | quoted in `research/R-F08-hunt-by-shape.md` §2 |
| A | Benjamini & Yekutieli 2001, *Ann. Statist.* 29(4) | why every look's p must be logged: the ruled phase-end control (CL-77) needs the vector | quoted there |
| B | the estate's sealed-plant harnesses (`scripts/mc_edge_screen.py`, `scripts/mc_edge_screen_shapes.py`), self-published inside the estate, selling nothing | the coin's 52% false pass on sealed nulls | the register rows' quoted figures |

**The source that argues the other way:** Benjamini & Yekutieli's Theorem 1.2: plain BH suffices under PRDS. It
bears on the phase-end control (CL-77), not on this wiring, and BHY is the ruling.

## Reconciliation

The **code** runs the coin. The **vault** ruled the calibrated core (1095, recorded 1581). The **research** gives
the calibrated p. Code and vault disagreed because of an **unbuilt intent**: the module was built and ratified,
and the wiring was never made. The wiring is this build.

## Measured on our stores

Derived from data, `research/R-F08-screen-wiring-2026-11-20.md` §3 (live `data/trials/kc4_pool.jsonl`):
- the coin's pass rate is 0.61-0.87 by shape;
- `threshold` is 291 of the last 30 days' 6,983 looks;
- no look carries a p.

Own simulation for this build, `tests/test_cl22_cl76_calibrated_sweep_screen.py` (D):

| World | Coin | Calibrated screen |
|---|---|---|
| null (positions independent of returns), 120 worlds | 0.475 pass | 0.058 pass |
| planted +40 bps a bar while on | 1.00 pass (60 worlds) | 0.967 pass (60 worlds) |

**Simulation leg:** scripts/mc_screen_core.py

No figure moves: the level and the draws are the core's ratified constants, already gated by
`scripts/mc_screen_core.py` and `scripts/mc_edge_screen_shapes.py`. The test above checks the shipped path's frame
against the coin's own reading (`test_the_frame_reads_what_the_coin_reads`).

**Agreement:** the ledger, the code reading and the simulation agree that the sweep's screen was the coin, and that
the wired core passes nulls at about the ruled level while keeping power on a planted edge. They **disagree** on
the fold refit. CL-697's ruled refit re-asks "the one copy" of the screen, and that copy is now two: the
registered sweep look is calibrated, while the unregistered training-span re-ask stays the coin, because
`run_screen` refuses a look with no trial id. Raised below, not resolved here.

## Built, and what is owed

* `adaptive_apex/research/fold_refit.py`:
  * `screen_frame` builds the dev span as a `DevFrame`, exactly as `screen` reads it (the lagged position,
    dev dates only).
  * `calibrated_screen` runs `run_screen` with the seed from the trial id. A refusal is `present=False` with
    the refusal as its line, never a pass. `screen` is unchanged.
* `scripts/loop_background.py`:
  * before a trial is opened, a shape with no statistic or a missing required mark is marked "screen refused
    before the look" and spends no trial;
  * the registered screen calls `_fr.calibrated_screen`, and the trial's result line now begins with its p-value.
* **Owed:**
  * (1) re-measure R-F08's table after a release carries this: the pass rate by shape and the share of looks
    with a p. The stage re-score, R3.
  * (2) the fold refit's training-span re-ask (CL-697) is still the coin, raised to the assistant as a question
    for the row that owns it.
  * (3) CL-189's spec answer for `threshold`. It is refused by name meanwhile.

*Dated note, 2026-12-03 (session A8, same day): owed item (2) is BUILT PROVISIONAL as R-CL22-1 O1, from the
READY four steps in `research/R-CL22-1-fold-refit-screen-four-steps.md` (step 1 b4b49b0e, step 2 bcc410e4,
step 3 44b86bc4, prereg a9eb9043, gate 5fb5e240, results 84d23835).*
* `fold_refit.screen` takes `calibrate=Calibration(...)`, and both sites in `run_cell_pipeline` call
  `_fr.screen(`. The sweep's look calls it with the trial's own calibration. The fold's refit calls it with
  the same calibration, seeded `#fold<k>`, and opens no trial; `_fold_select` is bound with
  `functools.partial` before the judge is handed it.
* The ruled `test_the_pipeline_keeps_one_copy_of_each_statistic` is green unedited.
* Gate GREEN on both seeds.
* **Owed:**
  * the gate's peek-fold plant did not breach at n = 180, so a re-run with more nulls is owed;
  * the power finding: O1 passes 24 and 21 edge cells to O2's 32 and 32, a loss that is not significant at 1%.
