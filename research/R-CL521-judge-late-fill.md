# R-CL521 — the judge half: a late decision priced where it can fill

*Session adaptive-apex-oneclick-prod-2f, 2026-11-06, on Hussain's word through amos-assistant ("give cl521 to a session", "give it to 2f"), hand F131#4; the assistant confirmed the judge half is inside the hand. It builds R-CL521-2 (addendum 1064) and R-CL521-3 (addendum 1065) in the creation judge. The scheduler of R-CL521-1 (addendum 1063) is not here and the row stays OPEN for it. Cache readings are read-only from the live tree's `data/cache`; nothing fetched.*

## §0 Pre-registration

Written in `scripts/mc_cl521_judge_late_fill.py`'s docstring before its first run: invariants I1 to I8, seeds 521, 1064 and 1065, worlds on the real venue clocks of SPY.US, EURUSD.FOREX and BTC-USD.CC, 15m and 1h bars, a fresh seed at the close, and adoption only if every invariant holds and every plant turns its invariant RED. Three amendments followed the first run, in §6. One of them narrows I7 and is stated as a change of scope.

## Route (R4)

**The claim, with its file and quote.** `adaptive_apex/research/fill_convention.py` `_latency_plan` ends `inner.append(closes[j])` … `why.append(NO_FINE)`, and for a session boundary `why.append(SESSION_BOUNDARY)`. Addendum 1064 clause (v) says *"the rule lives in the NO_FINE clause"*; addendum 1065 clause (i) says *"the shipped fallback to the next close is retired for this case"*.

Step 1, our data: `data/loop_state/bg_failures.jsonl` and `bg_passes.jsonl` carry no `fill_convention` block on any row, because the running release predates CL-476. Step 2, the docstring: `plan_fills` still described the fallback. Step 3, the provenance and its scope: `DELAY_BOUNDS`' comment cites the NO_FINE fallback as the ruling's own clause, and that is the clause 1064 replaced. Step 4, the consumers: `single_returns`, `trades_for`, `station_doors.build`, `timing_tuples`, `judged_record`, `_g4_disaggregate`, `priced_under_bound`. Step 5, the store: no sub-day pass exists; judged failures by interval are 15m 318, 1h 788, 4h 913, 8h 647. Step 6, the ledger: 1064 and 1065 name the build, addressed to prod-c5 as the row's holder then; the twin's half landed in addendum 1067 and the judge's never did. The defect claim survives and is answered at step 6.

## Differential

Three candidate gaps. (a) Only the reason words were wrong and the price was right: refuted, the price is a close 15 minutes after the decision against a declared hour. (b) A plan column alone is missing, so `inner` could carry the later price: refuted by the shape of `earned`, which holds the position decided on j-1 from a fill inside bar j. A fill later than bar j cannot be written in that column, so a position must move too. (c) What a rule DECIDED and what it HOLDS are two paths once a fill can be more than one bar on, and nothing separates them: this is the gap, the evidence being that the twin already separates them with a queue. Separating evidence between (b) and (c): an entry refused at the close has no fill at any price, which no price column can say.

## Gap (R3)

Missing: a way to carry a rule's decided path to where its decisions fill, and the judge's use of it. In its absence a sub-day decision was judged 15 minutes after it was made against a declared hour, on trades a day order could not make, and read `n_executable` 0, so R-CL517-2 (iii)'s promotion wait never applied to it.

**What the mechanism does that the check does not require.** A gate could be turned GREEN by the plan alone. `FillPlan.retimed` also asks a refused entry again while its signal stands, keeps the twin's order of events, charges both legs where two orders meet on one close, and reaches the trade ledger, the station's members and the judged record, so a verdict's trades and its returns stand on one path.

## Classification

No money, venue order, universe or compliance act; no amendment; no append-only rewrite; no external send. No new number in a decision path: the bound is R-CL517-2's, the rule is ruled. It changes what the judge passes, by ruling, for new judgements only. `LATE_FILL_POLICY` is the one word that reverts it.

## Pre-mortem

Assume this failed in a month. (1) A reader of the rule's path was missed, so trades and returns disagree: the census of `fills=`, `fill_path=` and `.inner` readers is in §4, and `averaged_position` stays on the twin's own engine by design. (2) `past_close` was read for a bar the calendar misnames: the closures are the twin's own function, moved and not copied. (3) A session venue's family reads zero trades and the zero is mistaken for no edge: that is measured below and stated. (4) A mixed plan, a fine fill and a late fill on one bar: handled by name (`LATE_SAME_BAR`), and on these series it does not arise at a fixed bound except across a gap. (5) The rule is wrong on 1h: it is, and that is §5.

## Research, graded

| Grade | Source | What it says | What it does here |
|---|---|---|---|
| A | Perold 1988, *J. Portfolio Management* 14(3), cited from memory as in `research/R-CL521-ii-bound-pricing.md`, not re-read | a decision's cost is measured against the price when it was made; delay is a part of it | why accuracy at the bound is the ground of 1064 |
| E | `research/R-CL521-ii-bound-pricing.md`, one week, 15m | the same-series close halves the next close's error at 3,660 s | reproduced here to the digit on SPY: 6.62 against 12.73 |
| B — ARGUES THE OTHER WAY | wickra-backtest's FillTiming and NautilusTrader's bar-execution notes, as read in `research/R-CL521-live-loop-cadence.md` §3 L3, not re-read | a bar-based fill is a convention, and a coarser later bar is not automatically a better estimate | the warning that "later" is not "more accurate", which this note's §5 then measures against the ruled rule itself |

## Measurement on our stores

`scripts/measure_cl521_judge_late_fill.py`, derived from data in `data/cache` and `data/cache/minutes`. Accuracy: every bar close in the minute store's one week against the minute price at the bound, mean |error| in bps.

| series | bound | n | same series | next close | first 15m close | paired t, next minus same |
|---|---|---|---|---|---|---|
| SPY.US 15m | 3,660 s | 105 | **6.62** | 12.73 | — | +5.94 |
| EURUSD.FOREX 15m | 3,660 s | 463 | **3.45** | 5.54 | — | +8.96 |
| BTC-USD.CC 15m | 3,600 s | 480 | **0.00** | 25.37 | — | +19.72 |
| SPY.US 1h | 3,660 s | 25 | 12.45 | **2.24** | 4.32 | **-4.46** |
| EURUSD.FOREX 1h | 3,660 s | 110 | 5.22 | **2.91** | 3.36 | **-4.98** |
| BTC-USD.CC 1h | 3,600 s | — | no late column: the bound equals the bar, the next close is the ruled fill | | | |

Effect on the intraday family over the whole cached 15m series (grid point confirm 0, gross of nothing: a flat 2 bps a side chosen a priori to read the timing only):

| series | decided entries | trades next close → ruled | entries not taken (bars asked) | net sum, bps, next close → ruled |
|---|---|---|---|---|
| SPY.US 15m | 838 | 838 → **0** | 838 | -1,730 → 0 |
| EURUSD.FOREX 15m | 322 | 322 → 210 | 186 | -459 → -270 |
| BTC-USD.CC 15m | 1,694 | 1,694 → 1,694 | 0 | -6,917 → -3,141 |

**At today's bound the family cannot trade SPY at all**: every entry is decided in the session's last half hour and its hour runs past the bell. That is R-CL521-3 working as ruled, and it is a statement about the bound, which the scheduler lowers, and never about the edge. EURUSD's refusals are Friday's only; the count is of bars asked, about three per Friday entry, as the twin's `unfillable` also counts them.

**Existing rows re-priced: none.** No written row is rewritten (R-CL476-1, new judgements only), and no judged row on the live store carries a fill plan, because the creation loop runs release r20261028-c10a975, which predates CL-476. No pass is sub-day. The change reaches new judgements only once a release carrying it is adopted, which is Hussain's act.

## §4 The readers, census

`single_returns` and `trades_for` (`scripts/run_specifications.py`), `station_doors.build` and through it `timing_tuples`, `judged_record` and `executable_returns`: each now reads the retimed path. `_g4_disaggregate` refuses by name wherever `n_executable` is above zero, which a late plan is, so g4 keeps its blocks. `testing/averaged_position.py` builds the twin's averaged position and is not a judge path. A plan with no late column returns the same mapping it was handed, so a daily judgement and a bound that fits are unmoved, float for float (I3).

## §5 The finding: the rule loses on a 1h bar

The table's last two measured rows contradict 1064's stated ground. The bound is 60 s over the bar, so the first close at or after it is about 59 minutes after the bound, while the next close is 60 s before it. Planted worlds agree (about -32 bps at 1h in `I7_read`). `research/R-CL521-ii-bound-pricing.md` measured 15m bars; its 1h candidate was a 1h close for a 15m series, a different question, and it could not have seen this. R4 clause (a): a contradiction between two owners is the finding, so this note does not choose. **Built as ruled**, logged as its own row with a ruling owed, and the three options and their evidence go to Hussain through the assistant. It moves no money, errs late rather than early, and touches IBKR's 1h series only; Kraken's 1h is untouched.

## Simulation

`scripts/mc_cl521_judge_late_fill.py`, results in the record under `artifacts/mc_cl521_judge_late_fill/`. Same path as shipped: `plan_fills`, `retimed`, `single_returns`, `trades_for`, `station_doors.build`, `t1_paper.step_paper`, `_judge_fill_plan`. Plants: next-close, early-fill, entries-past-close, exit-refused, peek, trades-ignore-plan, station-ignores, no-closure, each RED on its invariant.

Causality: I4 moves prices after bar T through the shipped `single_returns` on a real rule, so a leak must reach the DECISIONS to show, and the `peek` plant reads the path's own next decisions and is caught there.

## §6 Found by running it

1. **I6 read RED on BTC 1h and the check was wrong.** Kraken's bound equals a 1h bar, so no late column is the ruled outcome. Amended.
2. **A build defect, found on real series, not planted ones.** Compared with the shipped twin on EURUSD 15m and SPY 1h, the judge matched trade for trade except where two orders met on one close (13 pairs in each). The first form netted them, so it paid no cost where the twin pays a round trip: optimistic, the wrong way. Fixed by moving the later order one close, a bar past the rule's first close, on 13 of 474 fills on SPY 1h; `moved` counts them and they are on the record. BTC matched exactly, 292 of 292.
3. **I7 read RED on 1h.** §5. The first run's code gated 15m while its text said every bar; the text was the pre-registration, so narrowing it is a change of scope, recorded as such, and not a passing check.
4. **The first placement of `session_closures` cost a whole suite.** `research/intraday_session.py` is in the test harness's import closure, so a change there selects all 761 test files. Moved to `fill_convention.py`, its consumer, and that file is byte-identical to HEAD. Not a design reason: the module fits either place, and the closure is the only thing that separated them.

## Reconciliation

Code against vault: the twin had both rulings and the judge had neither, while the row read as ruled whole. Vault against research: 1064 grounds the rule on accuracy, measured at 15m, and states it for any bar; §5 finds the two disagree at 1h. Code against research: the code is built to the ruling, not to the measurement, and the row says so. Two clauses of `scripts/mc_cl517_intraday_family.py`, `fifteen_ok` in I9 and the `SESSION_BOUNDARY` count in I5, pinned the fallbacks 1064 and 1065 retire; each is re-pointed to its ruling by strike, not changed to fit the build, and that gate's plants still read RED. `tests/test_fill_convention.py` and `tests/test_cl517_intraday_family.py` were not edited and still pass: their plans hand no closure.

**Agreement:** on 15m the ruling, the code, the planted worlds and the real week all agree. On 1h the planted worlds and the real week agree with each other and against the ruling's ground; the code follows the ruling.

## Break test before adopting

| check | result |
|---|---|
| reused holdout | none: no strategy is selected; the effect table reads two family grid points and decides nothing |
| hindsight labels | none: the decided paths are drawn apart from the prices; the oracle reads instants only |
| small N per cell | 25 on SPY 1h and 105 on SPY 15m, one week; stated, and the t-statistics are paired within it |
| uncounted trials | one design; every failed gate form is in §6 |
| cost differences | a flat 2 bps a side in the effect table, stated as chosen a priori; no verdict stands on it |
| a settled ruling it re-opens | 1064 at 1h, raised and not re-opened here |
| an existing module it duplicates | none: the closures moved, the twin's queue walk is restated in `retimed` and the two are held equal by I2 |

## Limits, stated

The rule is not yet live: the creation loop runs a release from before CL-476. The bound is a declared one, so the whole table moves when the scheduler lands; that is why the family's SPY zero is not a verdict. One week of minute truth in one volatility state. The `moved` one-close shift departs from the rule's first close by one bar on those fills. `unfillable_in_holdout` lists the holdout's entries with their instants; the development window's are counted and not listed, to keep the row small. R-CL521-3 clause (iv)'s named gap, the time-in-force of a live sub-day order, stands for the order module.

## §7 CL-568's break test (dated 2026-11-06, the same day, after the commit)

`scripts/measure_cl568_late_close_choice.py`, rule fixed in its docstring before the first run, read-only. Records: `artifacts/cl568_late_close_choice_2026-11-06.json` (the first run, kept) and `artifacts/cl568_late_close_choice_2026-11-06_amended.json` (the reading below). The amended run reproduces §5's figures to the digit.

**My earlier recommendation, the first 15m close, does not survive.** Mean |error| in bps against the minute price at the bound, one week, IBKR's 3,660 s on a 1h bar, paired t against the ruled fill:

| | n | A ruled | B next close | C first 15m | B against C |
|---|---|---|---|---|---|
| SPY.US | 25 | 12.45 | 2.24 (t -4.46) | 4.32 (t -3.45) | -2.08 (t -3.31) |
| EURUSD.FOREX | 110 | 5.22 | 2.91 (t -4.98) | 3.36 (t -4.24) | -0.46 |

Both are ELIGIBLE, neither FLATTERS, and the rule's CHOICE is **B**. The signal-signed error is 0.30 (t 0.52) and -0.09 (t -0.29) for B, so a fill 60 s before the bound does not read better than the price at the bound on either series. On whole-cache trades, B minus C and B minus A are under |t| 2 on both series at both grid points, so **the choice moves accuracy and no trade-level result we can distinguish from noise**.

**The bound is an upper bound.** A fill 60 s before it is inside the delay's own range, not faster than the system can trade.

**A reading made after seeing the data, not under the fixed rule.** The sweep suggests the ruling's words, not its bar, are what is at fault: the close NEAREST the bound beat the ruled fill at 17 of 42 measured bound and series pairs, lost at none, tied at 13, and was the same fill at 12. On a 15m bar at today's 3,660 s, where the ruled fill is 840 s late and a close sits 60 s early: SPY 6.62 against 1.85 (t -7.55), EURUSD 3.45 against 2.82 (t -4.56), BTC 13.61 against 4.28 (t -13.93). So 1064's measured win over the next close stands, and it was never tested against this close. The 42 are not independent: one week, the same decisions at each bound.

**What breaks it, and limits.** One week of minutes, n=25 on SPY. The truth is the price AT the bound, and the bound is today's declared one: when the scheduler re-derives it under the bar, neither option applies to a 1h bar at all, so this is a choice for the interim. A SPY 1h file carries one after-hours bar a day (stamped 20:00 under EDT, 21:00 under EST); a decision on it is already past the session and fills at the next session's first close under every candidate, which is why amendment (1) leaves them out. Nothing here touches R-CL521-3: an entry whose delay runs past the close is held under every option, so SPY's 838 unfillable entries stay.

## §8 R-CL568-1 built (dated 2026-11-06, the same day)

Hussain ruled the next close for this case, addendum 1086, verbatim "yes". **The reading:** 3,600 s < bound <= 3,660 s on a 1h bar, as narrow as it was put to him. `fill_convention.pricing_delay_s` answers for the judge and the twin. **The hold reads the bound first and the price moves after**, so nothing held before the ruling is taken after it, and a carried exit still waits for the next open plus the bound. A 15m bar does not move, and neither does Kraken, whose bound equals its bar.

**Found by running it.** The gate at one world read GREEN and at four read RED on I5, on SPY 1h alone. A carried exit, due at the next open plus 3,660 s, and an entry now scored at the next close can land on one close, which the ruled form never reached. R-CL521-J1 already rules that: the later order goes one close on. The plan did so and the twin did the same (I2); I5's oracle had never modelled J1. The oracle was the fault, so the oracle was amended, and the plants that exercise it still read RED. **This is the one place the carve-out costs anything beyond accuracy: on those fills the entry is one close later than the ruling's words alone would say, and `fills_moved_one_close` counts them.**

**What it does not do.** It leaves the bound alone. A 15m rule on IBKR is still scored about 75 minutes after its decision, which is the concern he stated in the sitting, *"thats too much for swing and intraday"*, and only the scheduler and real fills reach it.
