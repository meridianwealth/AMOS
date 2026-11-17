# R-CL765: a hold basket's member fee, at the member's own notional (F176 / CL-765)

Session A3, worktree wt-A3, 2026-11-17. CL-765 was ruled into F176 by Hussain on 2026-11-17 ("yes", ledger d4f63f7a; `fold_clusters` 61635bb6). The direction given: "Build it with the basket lane, so a member's fee is priced at its own notional (USD 5,000 / B) before any basket is judged."

## Route (R4)

**The claim:** `adaptive_apex/research/premium_stage.py`, `sweep_end`'s BUCKET_WIDE branch, passes `cost=float(np.mean([self._cost[m] for m in members]))`. Each `self._cost[m]` is the member's own round trip as the loop charged it at `CREATION_NOTIONAL_USD`, and `_cost_block` records the basket at `notional_usd` 5,000.

- **Step 1, our data.** Measured with `cell_cost.registry_cost` on 2026-11-17 (the CL-765 row): at USD 5,000 against 5,000/4, AAPL costs 17.9 against 22.1 bps and EURUSD 12.4 against 36.4.
- **Step 2, its own docstring.** `_cost_block` says "A basket is charged its members' mean". It names the method and states no notional, so it does not answer the claim.
- **Step 4, the consumer.** BUCKET_RECORD only. A basket pass "is RECORDED in BUCKET_RECORD with `final_pass` and never written to the pass ledger" (module docstring, CL-401).
- **Step 5, the store.** `data/loop_state/bg_bucket_verdicts.jsonl` holds no `basket_judged` row, so the live frequency is zero.

The claim **survives** (clause b): nothing on the route explains a fee charged at the wrong notional.

**Found at this route, the same mechanism, recorded here and not logged as a second row:** the basket matrix `R` is built from each member's NET hold returns restricted to the members' COMMON dates. `hold_returns` charges a member's fee half on ITS first bar and half on ITS last. Where a member's first bar precedes the common window, its entry charge falls outside `R`, and the basket pays nothing for entering that member. Example: a member listed in 1990 basketed with one listed in 2009.

## Differential

1. **G-a, the notional.** Members are priced at N, not N/B. Fix the price.
2. **G-b, the window.** The charges sit on each member's own ends, not the basket's. Fix where the fee is charged.

**What separates them:** a basket of members with identical calendars shows only G-a; staggered listing dates show G-b on top. **Both hold**, and one change closes both: charge each member its N/B round trip on the basket's own first and last common dates, from GROSS member returns.

## Gap (R3)

**Missing:** a basket's fee, per member, priced at the member's own notional and charged on the basket's own entry and exit.

**Today, in its absence:**
- each member's fee is priced at USD 5,000, which under-charges a flat fee by about B times;
- a member whose own first bar precedes the common window pays no entry fee at all.

## Classification

The fix moves no ruled number and adds none. The fee comes from the registry at N/B, which condition (b) of c4fe9d04 ruled. The path is record-only (CL-401). Inside the delegation interval.

## Pre-mortem: assume this fix failed in a month; why?

- **An unregistered member had no N/B price and was given one anyway.** The fix REFUSES the basket and records the unpriced members. There is no default and no silent zero (the registry's rule).
- **The share price used for a per-share schedule was the wrong one.** It is the member's last observed close, as T2 prices.
- **CL-758 (A8) changed the same branch.** The fix is built on A8's landed version, after the claim releases.

## Reconciliation

- **Code** (above) against **ruling** (c4fe9d04: members at N/B): they disagree.
- **Why:** the hold basket predates the basket lane. Its cost was a record field, not a decision input. The disagreement is an unbuilt intent, not a stale document.
- **Research:** Novy-Marx & Velikov (2016), A, charge by turnover. That supports charging each member's trade.

## Measured on our stores

- Live `basket_judged` rows: **0**.
- The fee at N/B against N: measured in the CL-765 row (step 1 above).

## Simulation

**None.** No figure, threshold or policy moves: the fee is the registry's, at a ruled notional. Drill step 13 applies where a figure moves.

**Agreement:** code, ruling and research agree on what the fee should be. The code alone charged it at the wrong notional and on the wrong dates.
