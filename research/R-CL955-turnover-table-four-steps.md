# R-CL955 — the families' turnover table: whether and how to re-measure and date it (CL-955, F260-TURNOVER-TABLE-STALE), four steps

Session A5, worktree wt-A5, 2026-11-20 (`date -u`). Cluster F260-TURNOVER-TABLE-STALE, row CL-955 (logged by A14 from R-CL895-1 F5), handed for the FOUR STEPS ONLY: the row reads *"needs_ruling YES - whether to re-measure `TURNOVER` on F198's series and date each figure (a new number in a decision path); four steps owed before it is asked"*.

**Nothing is changed by this note.** `scripts/loop_background.py`, `scripts/loop_kk_queue.py`, `scripts/loop_first_pass.py` and `adaptive_apex/research/pilot_test.py` stay as they are until Hussain rules.

**Four-step: step 1 of 4**

## 1. Step 1 — the claim routed, then every option broken alone on our stores

### 1.0 The claim and its route (R4)

The row's claim, with its file and quote: `scripts/loop_background.py` `TURNOVER` records *"`rsi_reversion` 0.0125, `stretch_reversion` 0.0207, `breakout` 0.0271 and `seasonality` 0.0483 flips per bar, and the same rules re-measured on F198's longer series make 0.0214, 0.0357, 0.0442 and 0.0892, 1.6x to 1.8x the recorded figure; nothing re-measures the table or dates its figures"*.

The route stopped at **step 3, the provenance and its scope**, and the provenance contradicts itself, which under R4 (a) is the finding:

- the table's own basis comment says every figure was *"measured 2026-09-01 as position flips per bar of each family's GRID candidate over six cached series (AMD, AAPL, MSFT, XOM, BTC, ETH), the same definition as addendum 99's Phase-1 measurement"*;
- addendum 99 §1.4 says its figures were *"Measured on EFA/GSG/IEF/SPY/VNQ, 4,800 bars per asset after warm-up"*, and `scripts/phase1_measurements.py` says how: *"A ROUND TRIP IS COUNTED AS AN IN-MARKET RUN BOUNDED BY FLAT BARS"*, an in-market run being a run of bars with a nonzero strategy return.

Two owners, two units, two baskets. Step 4 of R4 (who consumes the value) and step 5 (the store of what happened) then decided how much of it matters (§1.2).

### 1.1 What the measurement found before any option is weighed

**Method.** `research/measure_cl955_turnover_staleness.py`, read-only, positions only (no return, no holdout boundary, no cost is read). Record `artifacts/cl955_turnover/step1_run1.json`, measured 2026-11-20 against the live cache `C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod\data\cache`. Two legs:

- **The 2x2.** For every family in both today's `run_specifications` and the copy at d8837d81 (the last `run_specifications` commit before the table landed at 8529976b on 2026-09-01; 16 families), flips per bar of the GRID candidate on the six names, with the rule as it was then and as it is now, on the series cut at 2026-09-01 and on the whole series. The old rules are exec'd from the old copy's own source, never imported.
- **Leg P.** Addendum 99's own method, `phase1_measurements.turnover_table`, re-run today on the frozen ETF prices (`artifacts/gtaa5_basket_prices_raw.csv`, `artifacts/asset_class_proxies.csv`; 5,052 aligned bars, 2006-07-21 to 2026-08-20), next to the same positions counted in flips.

**F1. Neither the rule nor the period moved the four figures.** Across all 16 families, the rule as it was at d8837d81 and the rule today give the same flips per bar to every digit (largest difference 0.0000). The series cut at 2026-09-01 and the whole series differ by at most 0.78% in any family. The old rule on the cut series already reads `rsi_reversion` 0.0214, `stretch_reversion` 0.0356, `breakout` 0.0440, `seasonality` 0.0892: the "re-measured" figures were true on the day the table was written.

**F2. The six odd figures are addendum 99's, in addendum 99's unit, on addendum 99's basket.** Leg P reproduces them to four decimals as Phase 1 run starts on the ETFs:

| family | `TURNOVER` | Phase 1 run starts, ETFs, today | flips, ETFs | flips, six names (2026-09-01 basket) |
|---|---|---|---|---|
| `breakout` | 0.0271 | 0.0271 | 0.0478 | 0.0442 |
| `ma_cross` | 0.0221 | 0.0221 | 0.0339 | 0.0260 |
| `rsi_reversion` | 0.0125 | 0.0125 | 0.0205 | 0.0214 |
| `seasonality` | 0.0483 | 0.0483 | 0.0954 | 0.0891 |
| `stretch_reversion` | 0.0207 | 0.0207 | 0.0383 | 0.0357 |
| `ts_momentum` | 0.0176 | 0.0176 | 0.0250 | 0.0203 |

The other ten families measured on 2026-09-01 reproduce as flips on the six names (`log_corridor` 0.0024 / 0.0024, `hull_ma` 0.1079 / 0.1086, `macd` 0.0827 / 0.0835, `martingale_dca` 0.6464 / 0.6278). The eight later families each name their own basket and bar size in their own comment (15m, FX daily, FX 8h). **So `TURNOVER` is not one measurement gone stale: it holds at least three bases, and the row's four are the four of addendum 99's six whose two units differ most.** `ma_cross` and `ts_momentum` are in the same state at 1.18x and 1.15x; the validation the comment cites (*"ma_cross re-measures 0.0246 on this basket vs the 0.0221 recorded then"*) compared flips on the six names with run starts on the ETFs.

**F3. Phase 1's run starts are not exact round trips either.** On the ETFs, run starts over flips/2 is 1.01 (`seasonality`) to 1.41 (`ts_momentum`). The cause, measured: a held bar whose next-bar price change is exactly zero ends a "run" under a nonzero-return test, and 0.8% of held bars are such bars (`ts_momentum` 129 of 15,979; about 122 extra run starts against 300 completed trips). `phase1_measurements.py` names the under-count of a reversing rule, not this over-count.

**F4. F254's halving converts the run-start figures a second time (logged CL-965).** `loop_kk_queue` hands the gate `completed_trips_prior(TURNOVER[family])` for four of the six, and `loop_first_pass` hands `completed_trips_prior(0.0176)` under the label *"ts_momentum's position FLIPS per bar (Phase 1)"*, added by 363ca9e4 to a figure landed 2d8b054d. Their priors today: `breakout` 0.0135, `rsi_reversion` 0.0063, `seasonality` 0.0242, `stretch_reversion` 0.0103, `ts_momentum` 0.0088, against completed trips of 0.0221, 0.0107, 0.0446, 0.0178, 0.0102 on the six names. The loop's own gate prior is `min(TURNOVER.values())` halved, `log_corridor`'s 0.0024 flips, a true flips figure, so `GATE_TRIPS_PER_BAR` (F254) is right.

**F5. Who consumes the four figures today: nobody that runs.** R4 step 4, every reader at this tree's head:

- the pilot window no longer reads any table: F198 and F240 size it off the cell's own development positions (`loop_background` `dev_unit.trips_per_bar`, `loop_kk_queue` `cell_dev_unit`, `counterfactual_cost_rejudge` `dev_trade_unit`). The row's *"every pilot-window size read the recorded figure"* is stale since F240;
- `loop_kk_queue`, `loop_first_pass`, `loop_open_universe`, `loop_extended_pilots`, `loop_ku_pass` and `loop_ku_continue` last wrote their outputs on 2026-08-28 (`data/forward/*.json` mtimes) and no standing loop invokes them;
- the standing loop reads only the table's MINIMUM, `log_corridor`, which re-measures unchanged (F1);
- `rule_programme` reads only whether a family is in the table;
- four research scripts (`mc_f12_station_rejudge`, `replay_judged_row`, `mc_cost_wiring_proposal`, `mc_judge_fill_cost_configs`) fall back to `TURNOVER.get(family, 0.02)` when a rule makes zero flips.

And R-CL895-1 F3 stands: no verdict reads a data-gate cell. **So no decision anyone makes today rests on the four figures.**

### 1.2 The options, each broken alone

| | What is done to the table |
|---|---|
| SQ | nothing |
| O1 | the row's ask: re-measure the four families on F198's series (flips, six names) and date each figure |
| O2 | re-measure EVERY entry in one unit, on one basket per bar size, each entry carrying its unit, basket, bar size and date |
| O3 | no table: measure the candidate's turnover where it is used, on the reference basket |
| O4 | no new number: state each entry's unit and basis beside it, and have every converter read the stated unit (the run-start entries are not halved) |
| O5 | a re-measure check: a test or health check that recomputes each entry from its stated basis and fails when it differs, or when the rule's source changes |
| O6 | retire the per-family readers that no loop runs, so only the minimum remains in a decision path |

**SQ.**
1. The table claims one unit and holds two (F2); its validation sentence is false (F2).
2. F254's halving is wrong for six entries (F4, CL-965), and any new caller that trusts the comment repeats it.
3. Nothing re-measures it. But measured: nothing it describes has moved. In 2.5 months the period effect is under 0.8% and the rule effect is zero (F1).
4. **What survives:** no running decision reads the four figures (F5), so the cost of SQ today is the next reader, not a present wrong decision.

**O1, the row's ask.**
1. It is built on a misidentified gap: the figures are not stale, they are in another unit (F1, F2). Re-measuring "the four" leaves `ma_cross` and `ts_momentum` in run starts, so the table would still hold two units and F254's halving would still be wrong for two entries.
2. It silently moves those four from the ETF basket to the six names, a change of basis nobody asked for.
3. Dating each figure answers a drift that F1 measured at under 0.8%. What actually changes these figures is a change of rule or candidate, which a date does not catch.
4. It is a NEW NUMBER in a decision path (the delegation interval) for a path no loop runs (F5).
5. **What survives:** the four would at last be in flips on the six names, so F254's halving would become right for them.

**O2, the whole table re-measured in one unit.**
1. It fixes F2 and F4 at the root: one unit, so one conversion.
2. It is a new number for every family at once, 24 entries, in a gate path and in four research fallbacks.
3. It must choose a basket per bar size, and the eight later families were each measured on the names they are hunted on (FX, 15m). Forcing one basket moves them off those names: a scope rule, not a measurement.
4. Dated entries still go stale only when a rule changes (F1), and a date does not show that.
5. The 2026-09-01 measurement was itself one run with no script committed (the comment names none), so its own reproducibility is the open item O2 would also have to close.

**O3, measure at the point of use.**
1. No table, so nothing goes stale and there is no unit to misread.
2. Cost, measured: the 2x2 leg took 4 m 41 s for 16 families x 6 names x 4 cells, about 3 s per family per pass on the six names. That is affordable once a night but not inside a per-cell loop.
3. R-CL-22 asks for *"bars x family a-priori turnover"*. A figure measured on a fixed reference basket is still a-priori to the instrument under test, so it does not bind the rule at the gate. But it moves the number every night, so every gate record would rest on a figure nobody pinned. That needs its own ruling.
4. It does not by itself say which basket, which is O2's scope rule again.

**O4, state the unit; no new number.**
1. It fixes F4 (CL-965) without a new figure: a converter halves a flips entry and leaves a run-start entry as it is.
2. But F3: Phase 1's run starts over-count completed trips by up to 1.41x, so passing them through as round trips is not exact either. It overstates the gate prior for `ts_momentum` by 41%, on the side that calls a cell testable too readily.
3. It does not re-measure anything, so the row's "never re-measured" half stays open, and the figures keep resting on two baskets.
4. **What survives:** it is the only option that moves no number and still makes the table's unit true of every entry.

**O5, a re-measure check.**
1. Of everything F1 measured, a check keyed on the rule's source and candidate is what would catch the actual way these figures go wrong: a change of rule, not a change of market.
2. Addendum 99's basket is a frozen artifact in the tree, so its six figures can be reproduced exactly inside a test (leg P did, to four decimals). The six names' cache is a live store, so a check on the 2026-09-01 entries cannot run in the sealed suite. It must be a health check, with a tolerance that is itself a new number.
3. Alone it changes no figure. It turns F2 from silent into loud.

**O6, retire the dormant readers.**
1. It removes the decision paths in which the four figures sit (F5), so the question of their value stops being load-bearing.
2. Those scripts are one-shot passes of 2026-08-28, kept as the record of what was run, and removing their reads would change the record's own code. That is an append-only-adjacent rewrite, not a measurement.
3. It leaves the table's unit claim false for any future reader.

### 1.3 What step 1 leaves for steps 2 and 3

- The gap the row names is misidentified. The table is not stale; it is unlabelled, holding three bases under one comment (F1, F2). Per R3, the finding is recorded rather than built on the row's reading.
- What is wrong today is CL-965 (F254's double conversion), at no running decision (F5).
- The over-count in Phase 1's own method (F3) means no entry of the six is in completed trips. Only a re-measure (O1 or O2 for those six) puts them there.
- Step 2 owes sources on two questions: whether a planning value should be re-estimated on a schedule or on a change of its inputs, and how a measured constant should carry its unit and basis.
