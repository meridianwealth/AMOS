# R-I58 (CL-109) — what a FORGOTTEN re-ask is, and why the detector counted the wrong thing

*Research, break tests, simulation and build, 2026-10-06, under Hussain's
standing instruction for health-checker upgrades. Found by the I54 blind read
of `FX-F-MECH-DOUBLE_LOOP-H32.creation.forgets_correctly` (addendum 598,
consumer perspective).*

## 1. Route — the claim, with its file and quote (R4)

`H32.creation.forgets_correctly` read RED: *"1417 redundant exact-spec
re-registrations in the last 7 recorded days (12%) … Since 2026-09-07 the
ruled floor (hunt_config.reask_min_new_bars=21) makes sub-floor re-asks a
defect"*. R4 step 2, the detector's own code
(`adaptive_apex/health/learning_health.py` `analyze_creation_learning`): it
keyed on `(family, instrument_bar_size, basis[:200])` and **never applied the
floor it cites**. Step 4, the consumer: the creation loop's own rule,
`needs_reask` in `scripts/loop_background.py` — *"a cell whose data advanced
is a new question ONLY when it advanced by at least `floor` bars of its own
interval since the last asked date"* — which the loop enforces before it
re-runs a cell. Step 3, the provenance's scope: R-CL-22 makes *"any change to
window, bar size or parameter … a NEW spawn under a NEW id and a new counted
trial"*. Two owners disagree on what a re-ask is; the loop's is the ruled one.

## 2. Gap

**Missing:** a detector of the defect the floor defines — the same question
asked again before enough new data could exist. **What runs today:** a RED
that counts respawns, sibling effects of one shape (which share one screen and
one basis on the same day) and pilots past the floor; about 5 of 1,050 flagged
rows were plausibly sub-floor (the blind read), and the learner card shows a
forgetting learner that is not.

## 3. Differential

(a) The loop really re-asks below the floor; (b) the detector's key merges
distinct questions; (c) both. Measured on the live pool: under the whole
question (type, family, cell, full basis), a later day and an upper bound on
new bars, **0 of 7,590** registrations in the window are sub-floor re-asks —
consistent with the loop's own `needs_reask` guard. (b) holds; (a) is not
seen.

## 4. Pre-mortem

The fix failed in a month — why? (1) The new key can NEVER repeat, so it reads
GREEN for ever (a dead door, K01). (2) It hides a real re-ask by being too
strict about the basis. (3) The bar bound depends on a venue calendar the
analyzer cannot see.

## 5. Sources, graded

| Grade | Source | Contributes |
|---|---|---|
| A | Harvey & Liu, *Backtesting*, Journal of Portfolio Management 42(1), 2015; Bailey, Borwein, López de Prado & Zhu, *The Probability of Backtest Overfitting*, J. Computational Finance 20(4), 2017 | every distinct question is a counted trial; re-asking the SAME question on the same data adds a trial with no information — the reason the floor exists |
| A | Ioannidis, *Why Most Published Research Findings Are False*, PLoS Medicine 2(8), 2005 | the cost of repeated looks at one hypothesis is a false-positive rate that grows with the looks — what a forgotten re-ask is |
| A (contrary) | Wald, *Sequential Analysis*, Wiley 1947; Lan & DeMets, *Discrete sequential boundaries for clinical trials*, Biometrika 70(3), 1983 | re-looking AS DATA ACCUMULATES is legitimate when it is planned and spent from a budget — not every re-ask is forgetting. Applied: a re-ask past the floor is a new look on new data and is not counted; the floor is the estate's spending rule |
| D | the live pool, 2026-10-06 | 7,590 registrations in the window: the first key 1,127, the whole-question key 0; 1,461 carry their own date in the basis |
| D | `scripts/mc_forgets_correctly.py` | the two keys on generated pools |

## 6. Reconciliation

Code: the detector cites the floor and does not apply it. Vault: the floor
was ruled 2026-09-07 and R-CL-22 counts a respawn as a new trial. Research:
repeated looks at the same question on the same data inflate false positives,
and — contrary — looks on accumulating data within a spending rule are
legitimate. They agree once the key is the QUESTION and the floor is the
spending rule; the first key confused both.

## 7. Classification

Inside the delegation interval: a health receipt's reading. The 5% threshold
and the floor are unchanged (the floor is read from its owner,
`config/hunt_config.yaml`).

## 8. Break tests

1. **Dead door?** The whole-question key repeats 8,283 times across history
   (same-day siblings and past-floor re-asks), so it CAN fire; the planted
   later-day re-ask on an 8h cell reads RED (5 of 6, pinned).
2. **Too strict?** A basis that carries its own date can never repeat — 19% of
   the window. Counted and named as UNMEASURED in the receipt, never as zero
   (R4 clause c), pinned.
3. **The venue calendar.** The bound is the MOST bars the interval could
   produce in a round-the-clock market, so "fewer than the floor" holds for
   every venue: a flag is a re-ask that cannot have been a new question. The
   cost is recall on session markets at the margin; stated.
4. **The first plant was the defect's shape.** The existing test planted ten
   identical specs on ONE day and expected RED — sibling effects. Replaced by
   function identity with the true defect, and the siblings made its twin.

**Checked before adopting:** no holdout; no hindsight label; N stated; no
uncounted trial (the detector counts nothing new); no cost change; settled
rulings — the floor (2026-09-07) and R-CL-22 served, the 5% threshold
unchanged; no duplicate module — it reads the loop's own rule.

## 9. Simulation — `scripts/mc_forgets_correctly.py` (R24; both plants RED)

200 pools × 60 questions, seed 20261006, kinds shaped on the live pool:

| key | precision of a forgotten-re-ask flag | recall | flagged |
|---|---|---|---|
| **NEW (whole question, later day, under the floor)** | **1.00** | **1.00** | 461 |
| OLD (family, cell, basis[:200]) | 0.075 | 1.00 | 6,118 |

Without siblings, respawns and past-floor re-asks the old key is as precise
(plant RED); with every re-ask past the floor the new key flags nothing
(plant RED).

## 10. Result

`H32.creation.forgets_correctly` reads GREEN on the live pool: 0 forgotten
re-asks, 1,461 registrations named as unreadable.

**Agreement:** the three legs agree. The literature (A) counts a repeated look at one question on the
same data as a wasted, inflating trial and — contrary — allows looks on new
data within a spending rule; the live pool shows the loop's own floor holding
(0 sub-floor re-asks) while the old key counted 1,127; the simulation shows
the whole-question key at precision 1.00 where the old one reached 0.075.
**Where they disagree, the finding:** the old RED was not a learner
forgetting but a detector that could not tell a sibling or a respawn from a
re-ask — and its own test planted exactly that confusion.
