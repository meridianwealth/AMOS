# R-F08 (2026-11-20) — the hunt by shape, re-handed: what still stands between CL-22 / CL-76 / CL-77 and a build

*2026-11-20, session A12, worktree wt-A12, HEAD e0d5898e then 0ea48c41. Cluster `F08-HUNT-BY-SHAPE`, handed from
batch B-9 as RESEARCH ONLY to station 3 (ruling-blocked) on CL-22 and CL-76. The research the first F08 build
stood on is `research/R-F08-hunt-by-shape.md` (2026-10-07) and `research/R-F08-cross-rule-and-published.md`; it is
read, not repeated. This note covers stations 1-3: the route, what exists, and our own measurement.*

## 1. Route (R4) — why the cluster reads ruling-blocked

**The claim.** The dispatcher holds F08 as ruling-blocked on CL-22 and CL-76
(`adaptive_apex/governance/dispatcher.py:79`, `RESEARCH_ONLY = "RESEARCH ONLY to station 3 (ruling-blocked)"`).
The block is computed by `tools/fold_clusters.py` `ruling_blocked`, which keeps an open row if
`fold_clusters.ruling_queue_ids()` holds it. That queue (`adaptive_apex/alerts/rulings.py` `queue`) reads the
vault register's Needs-a-ruling cell. Measured 2026-11-20: CL-22 waits on "it is a gate"; CL-76 waits on
"self-resolved under delegation, awaiting his confirm".

**Step 6, the ledger, answers.** Both rows are ruled.

* CL-76: `MILESTONE_LEDGER.md` addendum 1095 (2026-11-06), Hussain verbatim *"accepting all the provisionals as
  built."*; its RULINGS line: *"CL-59, CL-76 and CL-97's built provisionals RATIFIED on the same words"*. Its
  Reading adds: *"CL-59's and CL-76's rows may carry other parts: this accepts what was built and answers nothing
  else they ask."* CL-76's Needs-a-ruling cell asks exactly the five rulings (a)-(e) that were built, so nothing
  else on the row is asked.
* CL-22: its own dated note of 2026-10-01 says *"the ruling this row asked for (the statistic and its bar) is
  CL-76's ruling (a)"*. It is ruled by the same act.
* CL-77: not queued. Its cell reads *"no — BOTH RULED 2026-10-07 (notes under addenda 481 and 495)"*.

**R4 (a), a contradiction between two owners, is the finding.** The ledger says ruled. The cell, which the sitting
reads, says unruled. The tool that should carry the one to the other refuses:
`py -3.14 tools/record_ruling.py --addendum 1095 --rows CL-76 --unassigned` printed
`REFUSED: addendum 1095's RULINGS line does not rule CL-76`. The cause is in `ruling_record.py`'s own docstring,
step (a): a segment must read *"ruled|ratified by Hussain"*. 1095's second segment ratifies "on the same words"
and does not name him, so `ruled_rows` returns None for CL-76 and CL-97.

**Logged through the door, the same turn.** CL-971, class K05, cluster F35-SITTING-RULING-ROUTE (owned by A9).
Vault d782d427, door lines 0ea48c41.

**What this means for F08.** No ruling is owed to Hussain on CL-22, CL-76 or CL-77. The hold is a recording defect.
Recording 1095 onto the two cells is the assistant's act: `record_ruling` refuses until CL-971 is fixed, so the
cells must be written another way. Once that is done, F08 is buildable. **Nothing in this note asks him anything.**

## 2. Check what exists (station 3 of the drill: inventory, then code)

`tools/capability_inventory.py --check` was run for `screen_core`, `shape_hunt`, `run_screen` and `look_ledger`.
"hunt by shape" matches no module by name; `shape_hunt.py` matches by filename.

| Piece | Exists | On the sweep path? |
|---|---|---|
| the per-shape screen, `screen_core.run_screen` (`adaptive_apex/research/screen_core.py:980`) | yes | **no**: no production caller |
| the phase plan and close, `shape_hunt.py` | yes | **no**: only `scripts/mc_hunt_by_shape.py` imports it |
| every look's p and the phase-end BHY, `look_ledger.py` | yes | **no**: reached only through `shape_hunt` |
| the weekly BHY on judged passes, `batch_control.py` | yes | yes: `scripts/loop_background.py:2740` |
| the screen the sweep runs | `fold_refit.screen` (`adaptive_apex/research/fold_refit.py:139`, `return ScreenReading(m_on > m_off, m_on, m_off)`) | yes: `scripts/loop_background.py:4590` |

`screen_core.SHAPE_STATISTIC` (`:893`) declares 7 of the vocabulary's 11 shapes. `statistic_for` refuses the
others with SpecSilent, "never a nearest neighbour". This is CL-189, folded to L09, which is in this cluster.
Its cell asks for a spec answer on three shapes (cross_sectional, dated_event, threshold) and gives `ratio` a
route (addendum 492). CL-189 is not in the rulings queue (measured).

So the gap is the one CL-76 and CL-77 named, now narrower. The module is built. **The wiring is not**, and a
shape the sweep now runs has no statistic.

## 3. Our own data — measured (grade D)

`research/measure_f08_screen_wiring.py`, read-only, on the live store
`C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod\data\trials\kc4_pool.jsonl` (161,477,193 bytes). Record:
`artifacts/f08_screen_wiring/run1.json`. The shape is read from the screen id. Both id forms are on the store:
`SCREEN-{inst}-{SHAPE}-{date}-NN`, and CL-113's `SCREEN-{inst}-{SHAPE}-{RULE}-{date}-NN`. Every one of the
17,166 ids parsed.

*Recorded correction.* My first parse read the rule token as the shape. It reported 62% of looks as off-vocabulary,
which was wrong. That output was never landed (kept in the session scratchpad). The record above is the corrected
run.

| shape | statistic in `screen_core` | looks | looks in the last 30 days | the coin passed | pass rate |
|---|---|---|---|---|---|
| ma_cross | direction | 4,024 | 1,606 | 2,620 | 0.651 |
| stretch | on_off_calibrated | 3,667 | 1,382 | 3,118 | 0.850 |
| oscillator_extreme | on_off_calibrated | 3,020 | 1,518 | 2,441 | 0.808 |
| breakout | direction | 2,738 | 1,029 | 2,065 | 0.754 |
| trend | direction | 2,034 | 622 | 1,238 | 0.609 |
| calendar | direction | 1,390 | 535 | 1,141 | 0.821 |
| **threshold** | **NONE (SpecSilent)** | **292** | **291** | 255 | 0.873 |
| ratio | NONE (SpecSilent) | 1 | 0 | 0 | 0.000 |

Readings:

1. **The coin still runs, and its pass rate is higher than the plants'.** It passed 12,878 of 17,165 decided looks
   (0.750). By shape the rate runs from 0.61 to 0.87. The sealed plants of addendum 464 read 52% false pass /
   50% power. CL-22's drift note (addendum 495) stands: the rate follows the code, not the markets.
2. **Wiring `screen_core` as it stands covers 95.8% of the last 30 days' looks.** The 291 it cannot screen
   (4.2%) are all `threshold`: rules VOLUME_SPIKE and AUX_EXTREME, both new since CL-189 was written. CL-189's
   spec question was once about shapes nobody ran. **It now gates a shape the sweep runs every day.** A wiring
   build must say what a SpecSilent shape does on the sweep. Today the coin passes 87% of them. The choices are
   to refuse them, named and spending no trial (the core's own rule), or to keep them on the coin and mark them
   uncalibrated (CL-77's add-on (a), quarantine). Neither choice re-opens a ruling. The first is the core's ruled
   behaviour, the second the 495 add-on.
3. **No screen look carries a p-value.** The pool's rows carry `result_summary` text and nothing else. This agrees
   with the 2026-11-16 measurement (15,432 looks, 0 with a p, ledger line ~102854). It is now 17,166 looks. The
   ruled accounting (CL-77 (a): every look logged, BHY at phase end) has no input until the sweep calls
   `run_screen`.

## 4. Sources this note leans on, graded (carried from the first F08 note, not re-read here)

| Grade | Source | What it settles here | How read |
|---|---|---|---|
| A | Benjamini & Yekutieli 2001, *Ann. Statist.* 29(4), Theorem 1.3 | the ruled phase-end control over every look's p, which needs the sweep to log a p (reading 3) | quoted in `research/R-F08-hunt-by-shape.md` §2 |
| A | Harvey & Liu 2015, *Backtesting*, JPM | every look counted, under arbitrary dependence | quoted there |
| A | Phipson & Smyth 2010, *SAGMB* 9 | the exact Monte-Carlo p (b+1)/(m+1), and why the calibration draws must be sized to m | quoted there |
| B | the estate's own addendum 464 / 469 plant harnesses (`scripts/mc_edge_screen.py`, `scripts/mc_edge_screen_shapes.py`) | the coin's 52% false pass on sealed nulls, against which reading 1's 0.750 is set; self-published inside the estate, selling nothing | the register rows' quoted figures |

**The source that argues the other way:** Benjamini & Yekutieli's own Theorem 1.2: plain BH suffices under PRDS.
The first note measured that BH held FDR there too. BHY is the ruling and is not re-opened here.

**Simulation leg:** scripts/mc_hunt_by_shape.py

No figure moves in this note, so it runs no new simulation. The leg is the existing gate (its `R24` literal is at
`:73`), whose I2/I3 worlds give the draws-sized-to-m reading carried in the last section. Its m was 330. The sweep's
real m, measured above at 6,983 looks in the last 30 days, is outside what that gate simulated, and that is stated as a limit.

**Agreement:** the code, the ledger and the measurement agree that the screen the sweep runs is the uncalibrated
mean comparison, and that the per-shape core exists unwired. The ledger (addendum 1095) and the register cell
**disagree** on whether CL-76 is ruled. The ledger governs, and the disagreement is CL-971. The measurement agrees
with CL-22's drift note: the coin's rate is unstable by shape, 0.61-0.87. The measurement and the 2026-10-07 note
disagree only in scale: m was simulated at 330, and the store shows 6,983 looks in the last 30 days.

## Where this leaves the cluster

* **Rulings it waits on:** none in substance. The visible hold is CL-971, a recording defect, and the assistant
  can clear it by writing the two cells. CL-189's spec answer is the one open question. It is not in the
  sitting's queue, and the reading in item 2 lets the build go ahead without it: refuse the shape, named.
* **What the build is, when it is handed:** call `screen_core.run_screen` from the sweep in place of
  `fold_refit.screen`, registered before the look (it already is: `open_screen`). Log each look's calibrated p
  to `look_ledger`. Choose the SpecSilent route above. Re-measure this note's table after the build. The calibration
  cost (`CALIBRATION_DRAWS = 999`, `screen_core.py:213`) against the ruled BHY is the 2026-10-07 note's §4
  finding: at m ≈ 330 the draws must be sized to m. At the sweep's real m (6,983 looks in the last 30 days) that cost must be
  measured before the wiring, at the drill's step 10.
* **Not done here (stations 4 onward):** the differential, the classification, the pre-mortem, the simulation,
  and the plants.
