# R-F85 — the cost drift reader compares a median with a p90 (CL-711)

Session A7, worktree wt-A7, 2026-11-13. Research only, stations 1 to 3. No build and no claim.
Cluster F85-US-REALTIME-ENTITLEMENT, row CL-711. The row was logged by A7 under F84 / CL-287
(ledger addendum 1192) and handed to A7 the same day.

## Route (R4)

**The claim, with its file and quote.** `adaptive_apex/execution/venue_fee_measure.py`
`drift_vs_registry` reads *"measured = float(r["median_spread_bps"])"* against
*"registered = sched_obj.spread_bps"*.

**The step that answered: 3, the provenance and its scope.** Each registered spread is a different
statistic, and the row does not record which:

- The US equity quote points (`cost_registry.US_EQUITY_QUOTE_SPREADS_V2`, AMD.US 9.14 and CHRW.US
  16.11) are the **p90** of the account's delayed regular-hours quotes. The registry says so in one
  module constant, `US_EQUITY_QUOTE_STATISTIC = "p90"` (`cost_registry.py:2376`), chosen by the
  pre-registered Monte Carlo `scripts/mc_f81_us_equity_spread_point.py`.
- The fx points are **medians** (`cost_registry.py:2080`: *"USD.CHF median 0.2396 bps"*).
- No `CostSchedule` field states which statistic its `spread_bps` is. The reader therefore always
  reads the sampler's median.

**Step 4, who consumes the verdict:**

- `adaptive_apex/alerts/rules.py:352`, an alert;
- `adaptive_apex/health/full_assurance.py:744`, the assurance run;
- the `scripts/mc_f10_*` gates.

A DRIFT verdict prescribes a new dated schedule version at the measured figure. That would register
a median where the schedule holds a p90.

**Clause (c).** The sampler's median is realtime-only, and this account has no US realtime
entitlement (F85), so today every US row reads UNMEASURED. That explains why no wrong verdict has
been seen. It does not bound the error once realtime quotes arrive.

## Differential

1. **The schedule does not declare its spread's statistic.** This is the general gap: the reader
   cannot know what it compares against. The fix would be a declared statistic per schedule, with
   the reader reading the same statistic from the row, or refusing as NOT COMPARABLE.
2. **The reader alone is wrong, for the US points only.** The fix would be a lookup that reads
   `p90_spread_bps` for the `US_EQUITY_QUOTE_SPREADS_V2` schedules. It is narrower, and it
   remembers one table rather than reading the schedule. The next point registered as a p90 would
   repeat the defect.

**What separates them:** the registry already holds two statistics (the fx medians and the US
p90s), so the defect is in what a schedule records, not only in one reader. Reading 1 is taken,
subject to the classification below.

**Measured on this tree.** `scripts/ibkr_quote_spread.py` writes both `median_spread_bps` and
`p90_spread_bps` for realtime samples (lines 211 to 212), plus delayed equivalents, so the row
already carries the statistic the US schedules need.

## Classification (drill step 6), open

Adding a descriptive field to `CostSchedule` moves no figure. The figures, and the statistic the
US points were registered at, were already ruled under F81 / CL-281. But it is a change to the cost
registry's schema, and any existing schedule whose statistic is not on its own record needs one
declared. Declaring "median" for a schedule whose basis says nothing would itself be a claim.

**Station 4 must decide:** either an UNDECLARED state that the reader refuses to compare (it says
NOT COMPARABLE rather than DRIFT), or a per-schedule declaration read from each schedule's own
basis text, each one cited. **Proposed:** UNDECLARED by default, US points declared p90, and the fx
points declared median from their cited basis. Nothing about a figure moves.

## Next

Plant first: a US-shaped row carrying a median of 7.31 and a p90 of 9.14 against AMD.US's 9.14
reads DRIFT today; the twin is an fx row read against its median. Then build, after the F166 close.
