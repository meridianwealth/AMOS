# R-F68-2: the forward stage's cost basis, second pass (CL-1185, CL-1192, CL-1197, CL-1272; CL-1102 recorded; CL-1484 open)

Cluster F68-FORWARD-COST-BASIS #2. Session A2, worktree wt-A2, 2026-12-21 to 2026-12-22. Dispatched from batch
B-2026-12-18 (Hussain, 2026-12-18: "approved"). A5's station-1 leads are in
`research/R-F68-2026-12-21-station1-leads.md` (21036ebf). This note carries them on and replaces them as the
cluster's drill note. The one ruling the build stands on is R-CL1192-1, W20 x C1, RULED by Hussain on 2026-12-21
(*"1,2,3 recommendation taken"*, addendum 1809). Its four steps are `research/R-CL1192-1-adv-window-and-currency.md`.
F68 #1, CL-208 to CL-210, is `research/R-F68-forward-cost-basis.md`. Nothing in that note is re-opened here.

**What this build does, row by row:**
* **CL-1192:** BUILT, on the ruling.
* **CL-1185:** BUILT.
* **CL-1197:** BUILT.
* **CL-1272:** BUILT.
* **CL-1102:** RECORD ONLY. Its limit is ruled spec text, so the question goes by section 51 (see section 4).
* **CL-1484:** NOT BUILT. It needs its own four steps.

## Route (R4)

**The claims, each with its file and quote** (each one is read on this tree at 910772a0):

* **CL-1192.** In `scripts/t2_live_run.py`, `_median_dollar_volume` read:
  `dvs = sorted(float(r["close"]) * float(r["volume"]) * to_account for r in ...)` over the whole file, and
  `return dvs[len(dvs) // 2]`. Then `budget_estimator.estimate_budget` used it as
  `caps.append(CAPACITY_PARTICIPATION * median_dollar_volume)` against `capital_gbp`, with no conversion. Its owner
  `impact_estimate.daily_notional` says crypto rows carry quote-currency volume. The reader above multiplies by
  price anyway.
* **CL-1185.** In `scripts/t2_live_run.py`, `GBP_USD_A_PRIORI = 1.0` is passed as `gbp_usd=` and as
  `notional_usd=float(envelope["pilot_notional_gbp"]) * GBP_USD_A_PRIORI`. The cache's last row is
  `2026-12-08,1.2983`.
* **CL-1197.** In `adaptive_apex/testing/t2_live_gate.py`, `shortfall_vs_twin` computes
  `delay = sgn * (twin_fill - decision_price) / decision_price * 1e4` with no fill weight, beside
  `opportunity = ... * (unfilled / ordered_qty)`.
* **CL-1272.** In `adaptive_apex/research/forward_edge_check.py`, `edge_state` writes
  `"no break-even: the registry cannot price this instrument, so no edge can be called too small"` whenever
  `breakeven is None`, while `edge_check_from_stores` passes None when `dial_at_deployed` is absent.

**How each step of R4 answered:**
* **Step 1, our cached data.** The answers are in section "Measured on this tree's stores" below. Every claim
  reproduces on the live stores.
* **Step 2, the failing thing's own docstring.**
  * `_median_dollar_volume` says "in the ACCOUNT's unit". For a non-GBP listing the code returns the QUOTE
    currency, so it is untrue there.
  * `daily_notional` (impact_estimate.py) says crypto volume is already notional. That contradicts the
    T2 reader, which is clause (a): two owners disagree.
  * `shortfall_vs_twin` says "four Perold parts". Perold's parts are on one paper portfolio (section
    "Research"), and here they are not.
  * `edge_state` names a cause it never checks.
* **Step 3, provenance and its scope.**
  * `GBP_USD_A_PRIORI` calls itself "a priori, conservative". Clause (c) applies: a declared a-priori figure
    explains why no measurement was taken, never whether the VALUE is right. A measured cross exists in the
    cache.
  * The 1:1 overstates every flat fee, so the "conservative" claim holds only for the cost. For the floor it
    is not conservative either: a higher fee raises the floor, so viability is understated.
* **Step 4, who consumes the value.**
  * The ceiling feeds T2's VIABLE verdict and its recommended range.
  * The dial feeds T-R14's break-even, the sizer's flat-fee netting and R-ECON-1's book.
  * `shortfall_vs_twin` has one caller, `scripts/mc_cl276_venue_fill_cost.py:99`, and no live path.
  * The edge basis is read from telemetry `evidence.edge_check`.

Every claim survives the routing. No step explained any of them away.

## Differential

* **CL-1192.**
  1. The reader reads the wrong window, in the wrong currency, with crypto units doubled.
  2. The whole history is the intended window, and the stores are wrong.

  Ruled out by step 1 of R-CL1192-1: the binding ceilings equal 0.01 x the whole-history median exactly (597,
  7,106, 9,249). No docstring or ruling names a window, and the 20-bar median on the same caches is 8x to
  731x larger. The stores are right and the reader is old.
* **CL-1185.**
  1. The rate is a stand-in that was never replaced.
  2. The dial is meant to be in GBP, so 1:1 is correct.

  Ruled out by `resolve_cost_dial`'s argument name `notional_usd`, and by the registry's USD schedules
  (USD 0.35 minimum).
* **CL-1197.**
  1. The parts are on mixed denominators.
  2. The per-filled-unit parts are intended for an execution-quality reader, and only the sum is wrong to
     form.

  Both are partly true. The docstring calls them "the four Perold parts", which invites the sum, and nothing
  names the per-unit reading. The build keeps both readings, each named.
* **CL-1272.**
  1. The basis text names the wrong cause.
  2. The registry really cannot price these instruments.

  Ruled out on today's telemetry: all 66 registry-naming readings carry `cost_basis` "no deployed-size cost
  for this strategy (no deployment row)". They are S-BG-10385 (45) and S-BG-12567 (21), and both are priced
  by the registry in their T2 rows when they are deployed (CL-1272's row: S-BG-12567 all-in 224.91 bps).

## Gap

* **CL-1192.**
  * Missing: a reader that measures the CURRENT daily traded notional, in GBP, without reading bars after
    the as-of day.
  * Today: the ceiling is set by decades-old volume in AUD, USD or pence. On 2026-12-21 that put PME.AU NOT
    VIABLE, and HEAD's code over today's cache puts the live ISUS pilot at a ceiling of GBP 179.81, under its
    floor of 487. A replay for an earlier day reads later volume.
* **CL-1185.**
  * Missing: the account's own rate at the cycle day.
  * Today: every deployed GBP notional is priced as the same number of USD. Flat fees then read about 30%
    high, and all-in dials 15.5% high at the median (the row's measurement).
* **CL-1197.**
  * Missing: one denominator for the four parts.
  * Today: on a partial fill the parts sum to 460 bps against a shortfall of 355.1.
* **CL-1272.**
  * Missing: the caller's cause carried into the basis.
  * Today: the record sends its reader to the cost-registry owner, the CL-504 class of fault, when the cause
    is that no T2 deployment exists.

**What the mechanism does that the check does not require (R3):**
* The ADV reader is cut at the as-of day, which removes a hindsight leak no row asked about.
* The rate is returned as an `FxRate` WITH its date, and every record built on it says which rate it stands on.
* Where no cross is cached the ceiling reads UNMEASURED with the reason, and no stand-in is used.
* The status file records the cycle's GBPUSD.
* `shortfall_vs_twin` keeps the per-filled-unit reading, named, so an execution-quality reader loses nothing.
* `check()` gives a cause even where the cost is known but the dev history has no trades.

## Classification

* **CL-1192:** a decision-path figure, the capacity ceiling. It is a stop class, and it was STOPPED. It went to
  Hussain as R-CL1192-1, and he ruled W20 x C1 (addendum 1809). The build implements the ruling and nothing
  beyond it.
* **CL-1185:** replaces an a-priori stand-in with the measured, dated cross, read from the same cache by the
  same reader the ruled C1 uses.
  * No number is chosen.
  * The live order path's own 1:1 (`qty = notional_gbp / price`, a venue-order line) is NOT touched. It is a
    money and venue-order line, and it is named as a leftover.
  * Orders stay bounded at the GBP 25 pilot (CL-1165).
  * Read as not a stop class. **That reading is surfaced in the hand-off as a provisional for Hussain's
    confirm (S10)**, because the dial feeds sizing.
* **CL-1197:** an arithmetic identity in a function with no live caller. Not a stop class.
* **CL-1272:** record text. Not a stop class.
* **CL-1102:** the limit is RULED spec text (`amos_testing_loop_v3.yaml` T1_exit_up). Changing it is section
  51's route, a stop class, so the build only RECORDS both units beside the unchanged decision.
* **CL-1484:** re-opens R-CL1111-1's stated limit (T1 net, creation and T0 gross). That is a settled ruling's
  scope, so it is not built here.

## Pre-mortem

Assume this fix failed within a month. Why?

1. **The GBPUSD cache goes stale.** It has been dated 2026-12-08 since then. The rate is still read, from two
   weeks back. Answer: the record carries `as_of`, so the staleness is visible on every status file. Freshness
   of the fx cache is its writer's job (`origin_time`), and it is NOT papered over here. LEFTOVER: no freshness
   bound on the cross.
2. **A listing whose cross is not cached (KRW, HKD, DKK; 17 caches today) loses its ceiling.** It falls back to
   capital alone, which the measurement shows is what those rows already read in effect: HEAD's KRW and HKD
   figures were non-binding, and today's status rows for 005930.KO and 1308.HK already say "capacity
   unmeasured". Nothing moves. LEFTOVER: the missing crosses.
3. **A 20-bar window is noisy.** R-CL1192-1's gate tested this (GREEN on three seeds, the median against a
   one-day spike) and the ruling accepted it.
4. **A consumer sums the old four parts and now reads a smaller opportunity-free shortfall.** The only caller
   is a research gate (`mc_cl276_venue_fill_cost.py`), and at a full fill every part is unchanged. The plants
   pin both cases.
5. **Peers write the same lines.** The claim is taken before commit, and the build commits through
   safe_commit.

## Research

Graded sources. The ADV window and currency are cited from R-CL1192-1 section 3, and not re-read here.

| grade | source | what it says | how it shaped the build |
|---|---|---|---|
| A | SEC Rule 10b-18(a)(1); Rule 144(e)(1)(ii); SEC 2022 Rule 22e-4 proposal section II.A.1. Read at source in R-CL1192-1 section 3 | "the four calendar weeks preceding"; "as measured over the preceding 20 business days" | the 20-bar window (RULED, addendum 1809) |
| A | Toth et al. 2011, PRX 1 021006 (R-CL1192-1 section 3) | the V that governs impact is "measured the day the metaorder is executed" | a recent window, cut at the as-of day |
| A | Hasbrouck 2009; Chen & Velikov 2023 (F68 #1 section 2) | a per-fill cost is one-way | CL-1102's units record |
| A, NOT READ | Perold 1988, JPM 14(3); Kissell 2006 J. Trading; Wagner & Edwards 1993 | paywalled; no open copy found (research leg, 2026-12-22; ProQuest preview only). CITED AND NOT QUOTED, as in R-CL276 | shapes nothing directly |
| NOT USED (C, read through a summariser only; addendum 1833) | AnalystPrep, CFA Level III notes (sells exam prep), worked example, https://analystprep.com/study-notes/cfa-level-iii/measurement-and-determination-of-cost-of-trade/ | 100,000 ordered, 75,000 filled: delay, trading and fees on FILLED shares in currency, opportunity on UNFILLED; "To convert to basis points, the decision price will again be used", total / (100,000 x 50) = 85 bps | agrees with the build: every part on the order's paper notional, so the parts sum. Not leaned on (C) |
| NOT USED (C, read through a summariser only; addendum 1833) | CFA Institute refresher, Trade Strategy and Execution (summary page only) | "IS compares a portfolio's actual return with its paper return"; opportunity is "not being able to execute all shares of the order" | the paper portfolio is the denominator; no formula |
| NOT USED (C, read through a summariser only; addendum 1833) | Kashyap, arXiv 1603.00984v8 (Physica A 2020) | "Implementation Shortfall = (Σ SₜPₜ) − S̄P₀" over the full order; assumes "there will be no unexecuted shares" and defers partial fills to Kissell 2006 | silent on our case |
| NOT USED (B, read through a summariser only; addendum 1833) | MathWorks Datafeed docs, Kissell Research Group metrics (MathWorks sells the toolbox, KRG sells TCA) | components defined in words; no normalisation stated | none |
| NOT USED (C — AGAINST, read through a summariser only; addendum 1833) | de Witt & Pakkanen, arXiv 2601.22113v2 (unrefereed; sells nothing) | arrival cost per EXECUTED share, the unfilled remainder a separate penalty never summed; the same paper's headline IS divides by the parent size, so it is internally inconsistent | the per-filled-unit reading is legitimate for an execution-quality reader: the build KEEPS it, named `per_filled_unit`, and never sums it with opportunity |

**What CL-1197 stands on.** No A source was readable, so the build decides on no source. It stands on an arithmetic
identity. Parts that a docstring offers as summing to the shortfall must share one denominator: executed cost in bps of
the paper notional equals f x (bps of the filled notional). The C-grade worked example agrees, and the per-unit
convention, the counter-source's, is kept rather than discarded.

## Reconciliation

* **Code against vault.**
  * The vault rows describe today's code exactly. Every quote above reproduces at 910772a0.
  * The vault's ruling R-CL1192-1 (addendum 1809) names W20 x C1, which is what the code now does.
  * CL-1102's row says the effect is "conservative". Its own note (R-F68 #1 section 0) records the
    consistent-units reading as 50% of the per-fill dial, so reading the words per fill would TIGHTEN (d),
    not loosen it. Read again for the record: limit = 0.25 x round trip = 0.5 x per-fill dial. A per-fill
    reading of "25% of the dial" is 0.125 x round trip, which is stricter. The row is right that today's
    limit is looser than a per-fill reading. It is wrong on what the effect means: the per-fill reading
    would hold MORE strategies, not fewer. That is a disagreement between the row and the arithmetic. It
    is RECORDED, and settling it is the section 51 question, not this build's.
* **Code against research.** The code's four parts were not on one paper portfolio, and Perold's are. The
  code's ADV window was decades long, and every primary text uses four weeks.
* **Why they disagreed.** Unbuilt intent in both cases.
  * `_median_dollar_volume` was lifted unchanged from `main` (CL-1343) and was never given a window.
  * `shortfall_vs_twin` was written before any partial fill existed, and has no caller to expose it.
  * The 1:1 was an a-priori stand-in that no later build replaced.

**Agreement:** the three legs agree on every built row:
* The stores show the old readings are wrong in the named direction: ISUS 179.81 against 4,432, and 66 of 66
  registry-naming readings having no deployment as their cause.
* The sources give the window and the one-portfolio identity.
* The simulation (R-CL1192-1's gate, GREEN on three seeds) shows W20 has the fewest over-statements after a
  liquidity collapse.

They DISAGREE on two things, and both are left open with their owners named:
* **CL-1102's sign.** The row says "conservative"; the arithmetic says the per-fill reading is stricter. The
  question goes by section 51.
* **CL-1484.** T1 net against creation and T0 gross re-opens R-CL1111-1's limit. It gets its own four steps.

## Measured on this tree's stores

Read-only, on the live stores at `C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod/data`, 2026-12-22. The worktree
carries no link onto them, by S16/S17.

* **CL-1192 and CL-1185.** Derived from data with `research/measure_f68_2_ceiling.py <cache> 2026-12-22`, over
  451 `*_ohlcv.csv` caches. GBP per USD is 0.770238 (GBPUSD 1.2983, dated 2026-12-08).
  * 429 caches have both readings. The new/old ratio of 0.01 x ADV has a median of 2.43, a minimum of
    0.000285 and a maximum of 3,740.
  * The smallest ratios are all crypto (EOS, BCH, BTC, ETH, TAO): the double multiplication removed. BTC
    falls from 4.15e11 to 2.20e8 GBP.
  * The named rows:

    | row | HEAD (quote currency) | build (GBP) |
    |---|---|---|
    | ISUS.LSE | 179.81 | 4,432.45 (floor 487) |
    | PME.AU | 604.50 (AUD) | 252,218 |
    | ATEYY.US | 7,111 | 271,164 |
    | AIQUY.US | 9,259 | 54,954 |
    | AMD.US | 1.44e6 | 1.06e8 |

  * 17 caches read UNMEASURED under the build, because no KRW, HKD or DKK cross is cached. Their HEAD figures
    were in KRW, HKD and DKK and did not bind.
  * FX pairs carry volume 0, so the ceiling stays "unmeasured", as at HEAD.
* **CL-1272.** `data/tester/telemetry.jsonl`, read 2026-12-22: 209 `edge_check` readings. 143 are
  below-the-floor, and 66 name the registry. All 66 carry `cost_basis` "no deployed-size cost for this
  strategy (no deployment row)": S-BG-10385 45 and S-BG-12567 21. The row counted 55 of 165 on 2026-12-09.
* **CL-1185.** The row's own measurement stands: 41 SIZED rows re-resolved, a median of -10.95 bps all-in
  (15.5%) at 1.2983 (role R05, 2026-12-09). Today's cache carries the same rate.
* **CL-1197.** The row's own example gives 460 at HEAD. The plant reproduces it, and the build reads 355.0
  (355.1 with the fee on the decision price; section "Build").

## Simulation

**Simulation leg:** scripts/mc_cl1192_adv_window_r3.py

**Simulation leg (planted run):** tests/test_f68_2_forward_cost_basis.py

* **CL-1192.** The window and currency moved a figure, so this row has the drill's simulation leg:
  `scripts/mc_cl1192_adv_window.py`, then `_r2`, then the own gate `_r3`. The final pre-registration is
  71b5b09d, the gate 6ff5d678, the results b903f97a. It ran GREEN on seeds 71192, 81192 and fresh 5512093, with
  every plant RED and the twin GREEN.
* **CL-1185, CL-1197, CL-1272 and CL-1102** move no threshold or policy. Each replaces a stand-in with a
  measurement, or corrects an identity or a text, so no Monte Carlo is owed for them. The research's scenarios
  are covered by the plants listed below.

## Build

| row | file | change |
|---|---|---|
| CL-1192 | `adaptive_apex/testing/budget_estimator.py` | `ADV_WINDOW_BARS = 20`; `median_daily_notional` (as-of cut, window, zero bars kept, crypto through `daily_notional`); `cached_gbp_rate` (an `FxRate` on or before the day, through `seam_repair.cache_usd_leg`) |
| CL-1192 | `scripts/t2_live_run.py` | `_adv_gbp` feeds `_budget_for`, and its basis is written as `adv_basis` |
| CL-1185 | `scripts/t2_live_run.py` | `_gbp_usd(as_of)` is read once per cycle and passed to `resolve_book`, `deploy` and the registry floor; the status file carries `gbp_usd` with its date and basis; the 1:1 stands in only where no cross exists, and the record says UNMEASURED |
| CL-1197 | `adaptive_apex/testing/t2_live_gate.py` | the executed parts are weighted by the filled fraction; adds `total`, `filled_fraction`, `per_filled_unit` and `basis`; edits `tests/test_t2_live_gate.py::TestShortfall::test_the_four_parts_with_opportunity_at_the_close` by function identity |
| CL-1272 | `adaptive_apex/research/forward_edge_check.py` | `edge_state(breakeven_why=)`, `check(cost_why=)`, and the store caller passes "no T2 deployment ..." |
| CL-1102 | `adaptive_apex/testing/promotion_judge.py` | `PrecisionResult.units` and a reason tag; the decision and the limit are unchanged |

**Plants and twins:** `tests/test_f68_2_forward_cost_basis.py`, 14 nodes. The plants fail on HEAD.

* CL-1192: `test_plant_cl1192_ceiling_adv_reads_the_last_20_bars_in_gbp`,
  `test_plant_cl1192_no_cross_cached_is_unmeasured_never_a_wrong_currency`,
  `test_plant_cl1192_crypto_quote_volume_is_not_multiplied_by_price` and
  `test_plant_cl1192_a_bar_after_the_as_of_day_is_not_read`. Twin:
  `test_twin_cl1192_whole_history_reader_of_a_share_count_is_unchanged`.
* CL-1185: `test_plant_cl1185_the_cycle_rate_is_the_cached_gbpusd_dated`. Twin:
  `test_twin_cl1185_no_cross_cached_names_the_a_priori_stand_in`.
* CL-1272: two plants, and the twin `test_twin_cl1272_a_priced_break_even_reads_as_before`.
* CL-1197: `test_plant_cl1197_perold_parts_sum_to_the_shortfall_on_a_partial_fill`. Twin:
  `test_twin_cl1197_a_full_fill_is_unchanged`.
* CL-1102: `test_plant_cl1102_condition_d_record_names_both_units`. Twin:
  `test_twin_cl1102_the_decision_and_limit_do_not_move`.

**Break-test before adopting (drill step 14):**
* **Reused holdout:** none.
* **Hindsight labels:** the as-of cut REMOVES one.
* **Small N per cell:** 20 bars. This was ruled, and the gate tested it.
* **Uncounted trials:** none; no strategy is judged.
* **Cost differences:** the dial falls to the measured rate. That is the fix, and it is measured above.
* **A settled ruling it re-opens:** none built. CL-1102's (d) limit and CL-1484's R-CL1111-1 limit were
  both left alone for that reason.
* **An existing module it duplicates:** none. The build reuses `FxRate`, `cache_usd_leg` and `daily_notional`;
  the capability inventory was checked for "GBPUSD", "dollar volume", "shortfall_vs_twin" and "breakeven".

## Leftovers named (not this build's)

* The live order path's own 1:1 (`qty = notional_gbp / price`): a venue-order line.
* The prospecting readers of close x volume (`emission.cache_only_dollar_volume_provider`, `amihud_illiquidity`):
  they decide the UNIVERSE, a stop class (R-CL1192-1 section 4 item 5).
* KRW, HKD and DKK crosses are not cached (17 OHLCV caches read UNMEASURED).
* There is no freshness bound on the GBPUSD cross (dated 2026-12-08 on 2026-12-22).
* CL-1102: the section 51 question R-CL1102-1 (four steps owed).
* CL-1484: its own four steps (it re-opens R-CL1111-1's scope).

## Dated note, 2026-12-22 (A2): the ADV's price is put in post-split units (found by Hussain's vendor text, relayed by amos-assistant)

**The defect, with its file and quote.** In `budget_estimator.median_daily_notional` as first built, the line was
`daily_notional(c, v, ...)` with `c = float(r["close"])`. That is the RAW close. EODHD's methodology says
*"Open, high, low, close are raw prices"*, *"volume is adjusted for splits only"*, and
*"Multiply volume, which is split-adjusted, by a split-adjusted price ... Do not multiply it by raw close or by
adjusted_close"*. The source is the vendor's own page (grade B: EODHD sells the data), saved at
`C:\Users\info\OneDrive\READING LIST FOR EDGE\PRICE HISTORY\Vendor\eodhd_methodology_2026-12-22.txt`. The companion
page `...\Vendor\eodhd_adjusted_close_vs_close_2026-12-22.txt` says to use adjusted close for returns and signals, and
the raw close for what must match what was traded. For a notional, that means the raw close times the split factors
only, with no dividend factor. As first built, every bar before a split was overstated by the split ratio. The
HEAD reader had the same defect, over its whole history.

**Which owner answered (R4).** Step 7, external research, supplied by Hussain. Steps 1 to 6 did not catch it: the
cache's columns carry no units. This is the step-23 lesson: a vendor's column semantics are a source to read before
multiplying two of its columns.

**The fix, inside the ruled build.** R-CL1192-1 rules the window and the currency, not this mistake.
* Each bar's close is multiplied by the CRSP-form `factor` of every split record dated AFTER the bar. The records
  come from `split_records.records_for`, the vendor's own records, already cached, so no new reader is written.
* A symbol that carries no splits (fx, crypto) reads none.
* An equity whose records are not cached reads the raw close, and the basis says *"split records NOT READ"*.
* The status row's `adv_basis` names the split records read.

**Plant and twin:**
* `test_plant_cl1192_volume_is_split_adjusted_so_the_close_must_be_too`: a 4-for-1 split inside the window, where
  the true notional is 40,000 and the raw-close reading is 160,000.
* `test_twin_cl1192_no_split_record_reads_raw_and_says_so`.

The test file now has 16 nodes (it had 14). With `tests/test_t2_live_gate.py` and `tests/test_cl1343_held_series.py`,
42 collected and 42 passed.

**Measured on the stores** (`research/measure_f68_2_ceiling.py`, re-run 2026-12-22 with the split records from the
live cache's `splits/`, 2,478 files): **0 of 451 caches have a split inside their 20-bar window today**, so no
figure in section "Measured on this tree's stores" moves. The fix guards the next split and every replay.

figure in section "Measured on this tree's stores" moves. The fix guards the next split and every replay.

*Dated note, 2026-12-22 (A2): the two EODHD pages cited in the note above moved, by amos-assistant's word. They now sit at
`C:\Users\info\OneDrive\READING LIST FOR EDGE\Vendor\eodhd_methodology_2026-12-22.txt` and
`C:\Users\info\OneDrive\READING LIST FOR EDGE\Vendor\eodhd_adjusted_close_vs_close_2026-12-22.txt`, out of `PRICE HISTORY`.
The old path above is struck here: ~~`...\PRICE HISTORY\Vendor\`~~. Checked with a directory listing on 2026-12-22.*

*Dated note, 2026-12-22 (A2), under Hussain's standing rule of addendum 1833 (a0c0dc31): "can we make sure if you need
access to literature you ask instead of reading abstracts". The five CL-1197 source rows above came only through a fetch
summariser, so they are marked NOT USED in place. Perold 1988 and Kissell 2006 were already unread. All seven citations
were sent to amos-assistant to ask Hussain for the full texts. CL-1197's build never rested on them: it rests on the sum
identity (executed cost in bps of the paper notional = f x bps of the filled notional), which needs no source.*

*Dated note, 2026-12-22 (A2): CL-1185's classification is engineering, not a provisional for Hussain. Section "Classification" above
marked CL-1185 as "surfaced in the hand-off as a provisional for Hussain's confirm". That was over-cautious, and is withdrawn here.
* The register row (vault `05-build/open-items.md`, CL-1185) reads Owner `eng` and Needs a ruling `no`, the record's own
  classification.
* The build moves no threshold and no policy. It replaces an a-priori stand-in (`GBP_USD_A_PRIORI = 1.0`) with the
  measured, dated cached cross, through the reader the ruled C1 of R-CL1192-1 already uses.
* It chooses no number, and the live order path's own 1:1 (CL-1118, a venue-order line) is untouched.

So CL-1185 is FIXED as engineering, and nothing about it waits on him.*


## Dated note, 2026-12-22 (A2): CL-1102 BUILT as ruled, D1 (R-CL1102-1, ledger addendum 1845)

**The ruling.** Hussain, 2026-12-22, at the amos-assistant terminal, ledger addendum 1845 (081c0b3f), item (14), verbatim:
*"yes"*, to D1 of `research/R-CL1102-1-d-limit-units.md`: condition (d) reads "25% of the dial" in the per-fill unit,
so the limit is 0.125 x the round-trip `cost_dial_bps`, and the ruled 4x ruler-to-line ratio holds. The spec's words are
unchanged. The stated cost is about 1.6 to 2.6 times the fills to stop. Section "Build" above recorded CL-1102 as a
units field only, deciding nothing. That was correct until this ruling, and it is superseded here.

**The gap (R3).** (d) checked a per-fill sample against a round-trip limit. Its ruler was only 2x finer than condition
(c)'s per-fill line, not the 4x that T-R3's basis states (`amos_testing_loop_v3.yaml:94`). What the mechanism does that
no check requires: the `units` record now states the unit that DECIDES, and T-R8's `exchange_rate_from_measurement`
reads the same gate, so the paper/live rate is replaced only at the same per-fill precision. Nothing else changes.

**The change** (`adaptive_apex/testing/promotion_judge.py`, `shortfall_ci_gate`): ~~`limit = 0.25 * cost_dial_bps`~~ is
struck in place, and the limit is now `0.25 * (cost_dial_bps / 2.0)`. The `units` text and the reason tag name D1 and
addendum 1845. `PrecisionResult.units`'s comment and the docstring carry dated notes.

**Plant and twin** (`tests/test_f68_2_forward_cost_basis.py`, edited by function identity; the two CL-1102 nodes of the
first build are replaced):
* `test_plant_cl1102_condition_d_limit_is_25pct_of_the_per_fill_dial`. The sample `[2.0, 18.0] x 100` at dial 10 has a
  stopping width of 1.723 bps, which lies between 1.25 and 2.5. On HEAD 79915398c the gate reads met at limit 2.5, so
  the plant is RED. With the fix it reads not met at 1.25. Both were run on 2026-12-22.
* `test_twin_cl1102_a_sample_inside_the_per_fill_limit_is_still_met`. A tight sample is still met, and n = 10 is still
  refused by the 30 floor. It is GREEN on both HEAD and the fix.

**Four tests encoded the old unit through their dial arithmetic** (dial = 4 x the limit they meant). Each was edited by
function identity. The dial was doubled so that each test checks the same limit and the same property as before, and
each carries a struck old value and a dated reason:
* `tests/test_cl1086_d_regime.py::test_plant_a_dispersion_the_floor_cannot_absorb_reads_width`: dial 8.0 to 16.0
  (limit 2.0).
* `tests/test_cl1086_eb_width.py::test_plant_regime_reads_the_eb_width_that_stops`: dials 71.524 and 404.904 to
  143.048 and 809.808 (limits 17.881 and 101.226).
* `tests/test_r_f23_1_switch.py::test_the_stopping_half_width_is_containments_uniform_half_width`: 4 x to 8 x the
  bound.
* `tests/test_f68_forward_cost_basis.py::test_condition_d_is_unchanged_as_ruled`: this test pinned the round-trip reading
  as "unchanged as ruled". The ruling changed it, so it now asserts 1.25, and its docstring is struck with a dated note.

None of the four is a scenario or a threshold check that is being moved to fit a build (R3). Each restates, in the
ruled unit, the limit its own docstring names.

**Counts.** On the 18 test files that import the gate, measured on this tree: 257 collected and 257 passed at
79915398c before the edit, and 257 collected and 257 passed after it.

**Measured effect** (step 1 of the four-step note, from the live stores, not re-measured here). The 30 floor still
decides 7 of the 9 strategies. S-BG-7669 stops at 39 fills instead of 30, and S-BG-7685 at 43 instead of 30.

**Break-test (drill step 14).** This build re-opens no settled ruling: it carries one out. It duplicates no module,
because the limit is still computed in one place. Its cost difference is the fills-to-stop cost that was stated and
ruled. Reused holdout, hindsight labels, small N per cell and uncounted trials do not apply, because no figure was
chosen from data. 0.125 is the ruled reading of the spec's own 25%.
