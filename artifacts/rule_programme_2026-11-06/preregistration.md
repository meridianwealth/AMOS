# F142 / CL-577, wave 1: pre-registration, written before any candidate was measured

Session adaptive-apex-oneclick-prod-53, 2026-11-06. Hash recorded beside this file. An amendment is a new dated file; this file is not edited.

No candidate has been run on any series when this is written. The bench computes no mean return and no Sharpe of a rule. It reads a return only for R2's correlation and for a volatility.

## The candidates, in the order they are benched

The rules, grids and candidates are `adaptive_apex/research/rule_library.py` `CANDIDATES` as committed beside this file. Order within a cell is the order below, and a rule admitted on a cell joins the book that later rules on that cell are measured against.

donchian_ratchet, ratchet_vote, weekly_impulse, abnormal_drop, clock_window, filter_rule, opex_week, halloween, ibs, keltner_break, nr7_close, chandelier.

Each is benched on each (market, interval) it names.

## The series

Reference instruments per market (the first four long enough where they exist; chosen before measuring, on the estate's largest and the CL-18 names):
- crypto: BTC-USD.CC, ETH-USD.CC, XRP-USD.CC, LTC-USD.CC
- fx: EURUSD.FOREX, USDJPY.FOREX, GBPUSD.FOREX, CHFZAR.FOREX
- equity: SPY.US, AMD.US, AAPL.US, XOM.US (opex_week and halloween as US names; a range rule through `range_input`)

Newest 6,000 bars of the cached file, the newest bar dropped as possibly forming. Files as they stand on 2026-11-06, read only.

## The doors, in this order, first failure names the refusal

Thresholds are `adaptive_apex/research/rule_bench.py` as committed beside this file.

1. REFUSE_CAUSAL: any decision bar moves when the future changes, on two instruments, 100 decision bars each.
2. REFUSE_THIN: median trades a year under 3.0.
3. REFUSE_DUPLICATE: excess phi over the null, against any book family, at or above 0.40. On a sub-day cell of a family also benched at 1d, the end-of-day position against the daily position with plain phi at or above 0.70 (addendum 533's simulated within-theme rho) also refuses: that is another look at the daily bet, F89's reasoning, with this rule's own measurement.
4. REFUSE_COST: median of trades a year x registered round trip / (annual vol x sqrt(exposure)) above 1.0 (R-CL577-2). Round trip from `cell_cost.registry_cost` at USD 5,000 as of 2026-11-06. An instrument with no schedule takes its market's registered reference: crypto BTC-USD, stated on the row.
5. REFUSE_BREADTH: `breadth_admission.assess`'s median delta under the ruled 0.5, at the ruled 3,300 bars. Book: the plan's allowed families in scope at that interval, at their candidates, gross. Fewer than the ruled bars on every instrument reads UNMEASURED and refuses.
6. REFUSE_DOOR: after 1 to 5, per cell, the family false pass at the admitted count must have a one-sided 95% upper bound at or below CL-254's 0.05. World: mc_cl473's I6 (six re-asks, judged share 0.30, shift 2.5, 4,000 reps), rho_old 0.45, rho_new_new 0.37, rho_other 0.20, rho_new_old the larger of 0.25 and the cell's median real phi against its theme's variants; k_old the theme's looked variants on the cell, others the rest of the book. Seeds 20261106 and 577, both must clear.

R2's screen conjunct reads UNMEASURED for a family with no look, as it did at CL-473 and CL-517, and that is reported beside each admission and not treated as a pass.

## What an admission then owes

A range rule admitted on the bench also owes the venue comparison on its own names (addenda 1083, 1085): entry days differing against the venue's own bars, read against the precedent's bar, worst admitted family 14.2%, refused range rule 35.4%. A rule above 35.4% is refused; between them is stated and admitted only if at or under 14.2%.

## What would make this wrong, written first

- A cost door that reads no mean return can pass a rule with no edge. Every admission still faces the judge. That is intended: admission is not a verdict.
- R2 admits noise. The bench's excess-phi and breadth doors are about distinctness only, as addendum 533 said.
- The crypto sources' samples are bull-heavy and none is tested near 180 bps.
