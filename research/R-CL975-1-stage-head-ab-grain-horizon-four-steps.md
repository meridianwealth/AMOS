# R-CL975-1: the stage-head A/B, at what grain it orders and how long it must run

F08-HUNT-BY-SHAPE, row CL-975. Session A12, worktree wt-A12, 2026-11-29. Four
steps, one commit each. amos-assistant, 2026-11-29: *"Go: run the four steps
for both choices, (i) grain and (ii) horizon, as one note."* The station-3
research is `research/R-CL975-stage-head-ab.md` (24a4d10e).

**Four-step: step 1 of 4**

## The question

Run-5 decision 7 is RULED (ledger note 905f4bc5, Hussain *"yes for items 12"*,
taken as recommended): *"LF20: an A/B of stage-head ordering against FIFO, or
retire LF20's conviction questions. Recommend the A/B."* The proposal it was
written from scores it *"on passes per look"*
(`governance/question_register/proposals/r20261111-b88fad4-run5.md` line 30).

The station-3 note found two things the ruling's words do not settle:

- **(i) Grain.** The stage head (`adaptive_apex/research/cell_prediction.py`) is keyed
  `(effect, class, interval)`. In 1,415 of 1,415 fit×arm groups each family
  carries one P(judged), so the head ranks families, not instruments. **At what
  grain does the A/B order the queue?**
- **(ii) Horizon.** The ruled endpoint is rare. **How long does the A/B run, and
  what is read when it ends?**

What is not in question: that an A/B runs (ruled), the stage head's fit (the
`scripts/mc_cell_prediction.py` V-gate), and the claim on the cluster (it waits
on CL-971, Hussain's).


## 1. Step 1 — each option broken alone on the stores

### The options

| | Option |
|---|---|
| **(i) grain** | |
| F | Family order inside each instrument, through the existing seam `spawn_priors.order_effects` (`_EFFECT_ORDER` in `run_cell_pipeline`), with the stage head's P(judged) as the arm prior; the A/B is a seeded switchback over pairs of sweeps (the `tier_budget.switchback_baseline` pattern). |
| I | A new instrument-aware head (keyed by instrument) orders instruments in the present instrument-major walk. |
| CM-S | Cell-major: the arm's cap goes to the highest-P(judged) eligible cells across instruments; the A/B is a switchback over sweeps on the one shared cell pool. |
| CM-B | Cell-major in a treatment half: instruments split by seeded hash, each arm's cap halved; treatment greedy by P(judged), control in the present composed order (the station-3 proposal). |
| **(ii) horizon** | |
| H1 | A fixed horizon on passes per look, as ruled, with the exact conditional rate test; nothing is read before it. |
| H2 | An always-valid sequential test (mSPRT) on passes per look, read every sweep. |
| H3 | Judged per look as the primary endpoint, with passes recorded beside it. |
| H4 | The decision's other limb: retire LF20's conviction questions, no A/B. |

### The measurement

Measured on the live stores, read-only, 2026-11-29, wt-A12 at 24a4d10e, by
`research/measure_cl975_four_steps.py` (derived from data). The window is the
sweeps since 2026-10-30 unless stated.

* **S1, leverage of family order inside an instrument.** Over 1,415 arm-passes,
  a pass registers a mean of 19.5 cells. Its LAST instrument, the only one a
  cap can cut mid-way, holds a mean **56%** (median 50%) of them. That is an
  upper bound on the cells whose running can depend on family order: a cut
  happens only when the last instrument's eligible families exceed what the
  cap has left.
* **S2, greedy cell-major.** In **11 of 15** hunt arms, the instruments seen in
  30 days exceed the arm's half cap. So the top family's cells alone fill a
  greedy half-arm. Examples: crypto@1d, 163 instruments against a half cap of
  28, top family lead_lag at P(judged) 0.352, bottom bollinger_squeeze at
  0.00074; equity@1d, 481 against 362, two families only. The four arms where
  they do not exceed it are crypto@15m (17), equity@15m (28), forex@15m (24)
  and forex@1h (28).
* **S3, an instrument-aware head.** bg_progress holds 39,604 (instrument, effect,
  interval) keys. The median key has **2** looks; 28.8% have 1; only **9.5%** have
  8 or more, which is K, the shrinkage constant at which a key holds half
  weight.
* **S4, the endpoint.** There are **23** FINAL PASS rows on bg_progress, all
  time, over 143,083 charged cells: a rate of **1.61e-4** per look. Charged
  cells run **840 per day** (31 days). A two-proportion test (alpha 0.05
  two-sided, power 0.80, a priori, conventional) needs **146,448** looks per
  arm to read a doubling, which is **349 days** at a half split. A 1.5x lift
  needs 488,180, which is **1,163 days**.
* **S5, the ruled guards a cell-major walk would meet.** Addendum 764's tier
  split binds on one tier only: 115,564 known_unknown cells deferred by their
  share, against 98 known_known. The P-R37 coverage quota spent **0** cells in
  97 sweeps (`quota_spent` empty in every sweep_end row).
* **The D7 §3.2 family prior** (`spawn_priors.family_prior_reading`, the newest
  plan row): **SHADOW, acts false, 0 of 30** later passes accrued since
  registration row 461,465. Its adoption gate waits on the same rare event
  this A/B would score.

**A correction to the station-3 note**, carried here and to be appended there
as a dated note. `R-CL975-stage-head-ab.md` §11 called F *"near-zero
leverage"*. S1 does not support that: the upper bound is about half a pass. The
true share needs the eligible families per instrument, which the stores do not
record. That figure was an assertion, not a measurement (R1).

### Each option broken

| Option | What breaks it, measured |
|---|---|
| F | It puts a second prior on a seam a ruled mechanism owns. `_EFFECT_ORDER` is set only when D7 §3.2's criterion reads ADOPTED, and the stage head would order the same families on a different basis (P(judged), not pass rate). Who wins is a §3.2 question. Its leverage is bounded by S1 at about half of a pass's cells, and is unmeasured below that. It reorders only inside the ~2 instruments a pass reaches per arm, so it cannot spend the cap on a better instrument. Its switchback shares one cell pool, the interference `tier_budget` declares of itself. |
| I | Not the ruled head: a new model keyed by instrument re-opens the ruling's *"stage-head"*. S3: 90.5% of instrument keys hold fewer than K=8 looks, so the shrinkage form the estate uses (one form, `attention_index.SHRINKAGE_K`) puts most of each instrument's weight on its family. In 90% of keys it would order much as F does. |
| CM-S | The interference is measured. A treatment sweep spends crypto@1d's 57 slots on lead_lag and marks those cells done. Its 163 instruments are spent in about 3 treatment sweeps, and are not re-askable for 21 bars (`reask_min_new_bars`, 21 days at 1d). Control sweeps in that window cannot reach lead_lag at all. The control is depleted by the treatment, and the lift reads inflated. |
| CM-B | **Monoculture, measured:** in 11 of 15 arms, greedy selection spends the treatment half on one family until the re-ask floor exhausts it. **Against addendum 764's tier split by name:** selection inside each tier's share keeps the split intact. The known_unknown share is the binding one (115,564 deferrals), so greedy spends the KU slots on the single top KU family, and the KU tier's survival figure, which 764's re-rule reads, becomes a one-family figure in the treatment half. **Against P-R37's quota by name:** the quota spent 0 cells in 97 sweeps, so it gives the starved families no floor today. Where it does fire, its member is the *"first queued member"* (`_QUOTA_MEMBER.get(_qkey, sym) == sym`), so a cell-major order changes which instrument serves it. A half cap also halves each arm's looks, so S4's horizon applies. |
| H1 | S4: 349 days to read a doubling, 1,163 to read 1.5x, on a rate of 23 passes all time. Read at its horizon, a true lift below 2x reads INCONCLUSIVE more often than not (power 0.8 is for exactly 2x). |
| H2 | Its validity needs i.i.d. observations with a fixed effect (Johari, Pekelis & Walsh §3). The head is refitted every sweep (`fit_from_repo` at each pass's start), on cells the treatment chose, so the treatment's effect drifts by construction. At 1.61e-4, the first rejection needs a lift far above 2x. A sequential test does not shorten S4's horizon for a modest lift. |
| H3 | It replaces the ruled scoring words, which is a ruling re-opened. Judged per look reads fast (256 looks per arm for a doubling, station-3 M3), but the head is FITTED to P(judged): ordering by it raises the judged rate by construction, whatever it does to passes (the bypass case). 3,883 judged against 9 joined passes: the surrogate's link to the endpoint rests on n=9. |
| H4 | Hussain chose the A/B over this limb, as recommended. Taking it now reverses his choice without a measurement that he has not already seen. What it saves is real: no build, and no 349 days. |

### Questions left open by the breaks

* (i) When two arms share a capped pool, what removes the interference, and
  what does a budget split cost (CM-S against CM-B)?
* (i) Is greedy ordering by a learned predictor known to starve what it does not
  rank, and what is the known remedy (CM-B's monoculture: a random slice,
  probability-proportional sampling, a per-family floor)?
* (i) Should two priors share one decision seam, or should one be chosen (F
  against D7 §3.2)?
* (ii) When the primary outcome is rare, what makes a surrogate valid, and who
  argues it is not (H3)?
* (ii) What do sequential tests require, and does peeking at a fixed-horizon
  test bias it (H1 against H2)?
* (ii) What exact test fits two rare rates (H1)?
