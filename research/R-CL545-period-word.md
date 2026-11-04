# R-CL545 — which cycle's word names a forward period

*Session adaptive-apex-oneclick-prod-49, 2026-11-04, F16-PAPER-AND-FORWARD-EVIDENCE#4. CL-545 was logged into F16 from `research/R-F129-activity-feed.md` §8. Grades: A peer-reviewed, B practitioner, D our own measurement, E a priori. Every figure names its basis (R1).*

## 1. Route (R4)

1. **Our own data.** Measured 2026-11-04 on the tester's telemetry store, 22,834 period rows, 667 strategy-periods. The word sets per period: 286 QUIET with WAITING, 44 ACTIVE with WAITING, 34 QUIET with STALE and WAITING, 50 STALE alone, 14 WAITING alone, 239 unrecorded. The last-row reduction reads WAITING 378, STALE 50, unrecorded 239, and nothing exposed.
2. **The docstring.** `one_per_period`: *"The LAST period row per (strategy_id, period_end)"*, *"the reduction `g3_resolution.step` already applies to its tick"*. Written for a score, and true of a score.
3. **The provenance.** L12 (CL-08, CL-63) reduced cycles to periods so a trend window would not be a few hours. The exposure word was added to the same rows and read through the same reduction, and nobody asked whether "last" suits a word.
4. **Who consumes it.** `family_fade.member_trends` (the fault drop and the latest-fault exclusion) and `accrual`. `latest_exposure` reads raw rows and answers "now", and T2 prints it. `alerts/activity.py` already orders the words itself (F129).
5. **The ledger.** No ruling names which word governs a period. `period_exposure`'s worst-leg rule is across legs in one cycle, a different question.

## 2. Check what exists

`tools/capability_inventory.py` with `--check` on "period word". `alerts/activity.py` `EXPOSURE_ORDER` is the same rule, built today for one display line. This fold puts the rule in the word's owner and pins the two equal with a test, rather than editing a peer's fresh build.

## 3. Sources, graded

| Grade | Source | What it says, and what it is used for |
|---|---|---|
| A | Lo, A. W. (2002), "The Statistics of Sharpe Ratios", *Financial Analysts Journal* 58(4), the footing of L12's scorer | A statistic's observation is one return per period, so a cycle that saw no bar is not an observation. Used for: the bar is what makes a period evidence, so seeing one is what names it |
| A | Perold (1988), as graded in `research/R-CL523-CL525-twin-delay.md` | Reused only for the idea that the record must say what happened. Shapes keeping `cycle_words` and `last_status` rather than overwriting |
| E | The order among words that saw no bar (worst fault, then WAITING) | CHOSEN A PRIORI: `_SEVERITY`'s existing order, and F129's. No source bears on it |

**The other side.** "Last row wins" is the right reduction for any cumulative field, which is why `g3_resolution` uses it, and it is the correct answer to "what is the state now". Both are kept: the score stays the last row's, and `latest_exposure` stays the newest word.

## 4. Differential

- (a) The reduction is right and T1 should write fewer rows. That is scheduler work (F132), and it would not repair the 22,834 rows on record.
- (b) Change only the display. F129 already did, and the reader stays wrong for every other consumer. Refused.
- (c) Read the word on the reduced row from all its cycles. Chosen: nothing recorded changes.

## 5. The gap, named (R3), and the pre-registration

**Missing:** a period word read across its cycles. **Today in its absence:** every exposed period reads WAITING, and a later WAITING hides an earlier fault. **What the build does that the check does not require:** it keeps each word's count and the word it replaced on the reduced row, so a period that saw a bar AND a fault still shows the fault. Pre-registered in `scripts/mc_cl545_period_word.py`'s docstring before its first run: I1 to I5, 3 fixed seeds × 400 worlds, the decision rule.

## 6. Classification

No HALT class. No new number. **Decision paths:** `member_trends` reads the word, and it was measured on the real store with the old and the new reduction: **0 of 49 members changed**. Provisional R-CL545-1: a period that saw a bar and also a fault reads exposed, with the fault kept in `cycle_words`, so `family_fade` keeps its score. The alternative drops such a period from the trend. 34 periods on the store hold QUIET and STALE, and their last word is WAITING, so they were already kept.

## 7. Measured on this tree

As §1. After the change the reduced record reads QUIET 320, ACTIVE 44, STALE 50, WAITING 14, unrecorded 239: **364 exposed periods, equal to the 364 periods whose cycles read ACTIVE or QUIET.**

## 8. The simulation leg

`scripts/mc_cl545_period_word.py`, the shipped reader over drawn rows, record `artifacts/mc_cl545_period_word/gate_seeds_545_546_104_31104.json`: GREEN on 3 fixed seeds and the fresh seed 31104, 1,600 worlds, 189,063 periods. The plant, the pre-fold last-row reduction, reads RED on I1.

## 9. Break test

Reused holdout, hindsight labels, small N, uncounted trials, cost differences: none apply, because no strategy is judged. **A settled ruling re-opened:** none. L12's reduction stands for the score. **A duplicate:** `activity.EXPOSURE_ORDER`, pinned equal by test and left as it is. **What it misses:** the gate's truth is drawn so a bar's cycle reads ACTIVE or QUIET, the engine's own vocabulary; it does not test `classify_leg_step` itself, which has its own tests.

## 10. Pre-mortem

A month on, this has failed because (a) a reader took `exposure.status` from a reduced row as "now"; `latest_exposure` is the documented answer, and `last_status` is on the row. (b) A fault on a day that also saw a bar is missed by a reader of the word alone; `cycle_words` carries it, but a reader has to look.

## 11. Reconciliation

The code reads the last row. Nothing in the vault ruled that for a word; it was inherited from the score. The research says a bar makes the observation.

**Agreement:** the three legs agree that a period's exposure is whether it saw a bar. Lo's unit of observation, the store's 364 exposed periods against 0 reported, and the gate's exact count on every world all say so. The limit: the order among no-bar words is a priori, and no source decides it.
