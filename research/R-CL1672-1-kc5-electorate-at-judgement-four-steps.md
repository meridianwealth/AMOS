# R-CL1672-1 — which electorate is KC5 handed at judgement? Four steps

**Four-step: step 1 of 4**

F01-JUDGE-VALIDATION-SET / CL-1672 (K03), session A12, worktree wt-A12, 2026-12-24. Residual of CL-1294
(addendum 2006): `judge_survivor`'s validation block records KC5 as a stated absence
(`research/validation_shadow.kc5_reading`), so a crypto cell is judged without the question KC5 asks.

## The question

* **What is ruled:**
  * KC5's METHOD is ruled: `research/cross_asset_validation.evaluate`, a majority of the effective electorate
    (R-KILL-6, ratified 2026-08-27).
  * Its UNIVERSE is not. R-KILL-6's own text: *"It does NOT repair SS8's universe qualifier, which stays open
    as a SS46.3/SS51 act."*
  * The module carries the qualifier's defect in its own words: *"§8 qualifies assets as 'top-10 coins by
    HISTORY LENGTH', and maximum drawdown is monotonically non-decreasing in history length — so the qualifier
    systematically penalises the longest-history assets on the very metric KC1 measures."*
* **A contradiction between two owners (R4 (a)), and it is a finding:** `validation_shadow.kc5_reading` calls
  the electorate *"KC5's ruled electorate (R-KILL-6; §8 Phase 2, top-10 coins by history length)"*. The ruling
  says the qualifier is NOT ruled.
* **Ruling R-CL1672-1:** which set of other series is a judged crypto cell's KC5 electorate in the loop, and
  over which span is each member's KC1 vote taken?
* **What does not change:** the block stays recorded only (`gates` False). No door reads it.

## 1. Step 1 — each option broken alone on the stores

### The options

* **O1 — the literal qualifier:** the ten cached crypto daily series with the longest history.
* **O2 — the qualifier inside the screen:** the ten longest-history series among the section 8 spot-route
  assets (`crypto_screening.group_of` = A, the ten of the Approval Pack plus the forty of addendum 134).
* **O3 — the Approval Pack's own ten:** `GROUP_A_SPOT_ROUTE` (BTC ETH XRP SOL ADA LINK AVAX DOT ATOM XLM), a
  list cited to a primary source and fixed before any KC5 result.
* **O4 — leave it absent:** keep the stated absence until a §46.3 act settles the qualifier (today's state).
* **Span, for O1-O3 (S1 and S2):**
  * **S1:** each member's KC1 vote on its own full history, as `run_specifications` does offline.
  * **S2:** each member's vote over the CANDIDATE's development window, the same dates the cell was fitted on.
    A member that does not cover that window is excluded and named.

### The measurement

Derived from data. The stores are `data/loop_state/bg_failures.jsonl`, `bg_passes.jsonl` and
`data/cache/*-USD_CC_daily.csv` under `C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod`. Script
`research/cl1672/measure_cl1672.py` (read-only), output `research/cl1672/measure_2026-12-24.json`:

* **Judged crypto rows by month:** 2026-09 1,937; 10 86; 11 67; 12 13. Four carry an inputs manifest. KC5's
  cost in the loop is therefore small at today's rate (about 13 cells a month), and the question matters for
  volume only if creation turns back to crypto.
* **355 crypto daily caches. The ten longest:**

  | Asset | Bars | §8 group |
  |---|---|---|
  | BTC | 6,008 | A |
  | LTC | 5,550 | A |
  | XRP | 4,888 | A |
  | DOGE | 4,741 | **B** |
  | DASH | 4,694 | A |
  | XMR | 4,582 | **unscreened** |
  | OMNI | 4,575 | **unscreened** |
  | XLM | 4,522 | A |
  | USDT | 4,313 | **unscreened, a stablecoin** |
  | ETH | 4,157 | A |

  Next come ARB 4,147 (A), TX, SC and DCR, the last three unscreened.
* **ARB's cache begins 2015-05-21.** Arbitrum's token dates from 2023, so the cached `ARB-USD` is either
  another asset under the same ticker or a vendor error. A history-length rank would admit it on the wrong
  series. This is noted as a data finding, not this row's.
* **The Approval Pack's ten, by history:**

  | Asset | Bars | First bar |
  |---|---|---|
  | BTC | 6,008 | 2010 |
  | XRP | 4,888 | 2013 |
  | XLM | 4,522 | 2014 |
  | ETH | 4,157 | 2015 |
  | LINK | 3,381 | 2017 |
  | ADA | 3,369 | 2017 |
  | ATOM | 2,825 | 2019 |
  | SOL | 2,447 | 2020 |
  | DOT | 2,315 | 2020 |
  | AVAX | 2,314 | 2020 |

### Each option broken

* **O1 breaks.**
  * Five of its ten are not spot-route assets: DOGE is research-only, and XMR, OMNI, USDT and the next three
    are unscreened.
  * A stablecoin has no buy-and-hold return to beat. KC1's ratio needs `r_b > 0`, so USDT casts a structural
    FALSE, and the electorate is padded with a guaranteed no.
  * It inherits the length defect in full.
  * And a rank on cache length admits a ticker collision (ARB above).
* **O2 breaks on two counts.**
  * The rank still runs on cache length, so it admits ARB's 2015 series.
  * It still carries the length defect under S1.
* **O3 holds on the stores.**
  * Every member is screened, cited and fixed in advance, and all ten caches are present and current.
  * It is not "by history length", so it departs from §8's qualifier. Adopting it IS the §46.3 act the ruling
    left open, which is why this is an ask.
* **O4 holds and is the default.** It costs the question itself: every crypto cell stays unasked.
* **S1 breaks:** this is the defect the module names, with members' spans running from 2,314 to 6,008 bars.
* **S2 holds:**
  * every member's vote is on the same dates as the candidate's fit, so the length bias does not arise;
  * the holdout is not read (R-CL1294 pre-mortem 3);
  * the members not covering the window are excluded and named.
* **S2's cost:** a cell whose development window starts before 2020 votes on fewer than ten members. Under
  O3 a window from 2017 leaves seven and one from 2015 leaves four. `MIN_ASSETS = 3` refuses fewer than
  three.

### Classification

* The electorate is the universe of a kill criterion: R-KILL-6 leaves it as a §46.3/§51 act. **STOP: an ask.**
  Nothing is built on it until it is ruled.
* The block stays recorded only, so no decision path moves either way.

### Left open for the sources

* Does the cross-asset replication literature choose its universe by history, by a fixed list, or by
  liquidity?
* Does it take votes over a common window or over each asset's own span?
