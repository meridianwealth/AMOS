# R-CL1508 — a late event dated before the overlap: re-read the head

F47-HELD-BOOK-SERIES-KEY / CL-1508 (logged 2026-12-22 as CL-1499's residual). Session A15,
worktree wt-A15, 2026-12-22. Parent note: `research/R-CL1480-breadth-break-reading.md`
(pre-mortem (f) named this limit; its sources are not re-graded here, only cited).

## Route (R4)

**The claim, with its file and quote.** `adaptive_apex/data_vendors/breadth_pit_feed.py`
`refresh_name`: *"Each ask re-reads the last `OVERLAP_DAYS` already held; only if every re-read
close equals the held one are the new bars appended."* (module docstring), and
`adaptive_apex/data_vendors/aux_feeds.py` `produce_breadth` carries the same policy for close and
volume (CL-1499). Both detect a restatement only inside the overlap.

1. **Our own cached data** answered it: `research/data/R-CL1508/measure_head.py` re-asked the
   vendor for the first `OVERLAP_DAYS` (the HEAD) and the last `OVERLAP_DAYS` of every name in the
   live point-in-time store (807 names, 0 errors, live tree, 2026-12-22): **41 heads differ, 12
   overlaps differ, and 33 names differ at the head with an unchanged overlap**, 25 of them alive
   (last bar 2026-12-21 or 2026-12-01), e.g. BIIB 0.9211, COTY 0.8406, XRX 0.9209, IP 1.0720, FLEX
   1.0525, VMC 1.0100, DXC 2.3651, TECH 18.295 (vendor head / held head, constant across the head
   window to the vendor's 4-decimal rounding). Output `research/data/R-CL1508/measure_head.out`.
2. The failing thing's own docstring states the overlap policy and no head; it does not claim
   to see an earlier event. Step 1 already answered.

Clause (c) not engaged: the limit was DECLARED (CL-1480 note pre-mortem (f), addendum 1822
LEFTOVERS) as unmeasured; the measurement above is its first value, and it is not small.

## Differential

1. **Chosen: the overlap cannot see an event dated before it; the head can.** EODHD re-bases only
   the history BEFORE an event (its own page: *"on a new event all adjusted prices BEFORE it
   change, those after stay the same"*; rebuild = close times the product of every LATER event's
   factor). The head is before every event in the held span, so ANY added, corrected or rescinded
   event inside the span moves it. Evidence: the 33 head-only names, each a near-constant ratio
   (a re-base, not noise).
2. **Alternative: read the vendor's corporate-action records** (splits and dividends endpoints)
   and re-fetch when a record dated before the overlap appears or changes. Separated by: no
   dividend store exists (`split_records` holds splits only, refreshed only by a data act), a
   rescind overwrites at this vendor (methodology FAQ: corrections overwrite, unversioned) so a
   record diff needs its own vintage store, and the adjusted series itself is what the readers
   use, so comparing it is comparing the thing that matters. Rejected: more machinery, a second
   method to reconcile (EODHD's own warning: *"check the method before you combine data from two
   sources"*).
3. **Alternative: a periodic whole re-fetch.** Separated by: it needs a NEW number (the period),
   which step 6 parks, and it still leaves a seam for up to one period.
4. **Alternative: the 25 differences are vendor noise.** Separated by: on the 774 names whose
   head agrees the match is EXACT (0 differences, exact float equality), and each differing name
   differs by one ratio across its head window to the 4th decimal; noise would not be constant.

## Gap (R3)

**What is missing:** a comparison, on each pass, of any held bar dated before the overlap.
**What the system does today:** each pass compares only the overlap; when the vendor publishes or
corrects an event dated before the overlap, both producers append the new bars to rows that are no
longer on the vendor's basis, record nothing, and the breadth readers see a one-day false return at
the event (measured: 25 live names in the point-in-time store today).

## Classification

Engineering. No money, venue order, universe, compliance, §51/§46.3 amendment, append-only
rewrite or external send. **No new number in a decision path:** the head window is
`OVERLAP_DAYS` (the overlap's own, chosen a priori in `breadth_pit_feed`), the whole re-fetch and
its start are the existing policy's. The cost is one more vendor call per asked symbol per pass
(about 1,400 a day against EODHD's 100,000; `aux_feeds` docstring's own budget line).

## Pre-mortem

Assume it failed in a month. Why?
(a) **Thrash:** the head re-reads unequal every pass (vendor float drift) and every name is
re-fetched whole daily. Bounded by measurement: 774 of 807 heads matched exactly today; a name is
re-fetched only when its head moved, and the restated record would show the same names daily.
(b) **An event inside the 4-decimal rounding** at the head (a tiny dividend on a low-priced early
bar) leaves the head unchanged. The seam it leaves is of the same size, below the vendor's own
precision: stated, not fixed.
(c) **Dead names** are not asked again (existing policy), so 8 departed names with a head-only
difference (CBE, FRC, GR, K, LEG, NBL, SIAL, WBD) stay on their held basis. Stated, not fixed:
reopening the dead-name policy is not this row.
(d) **A mid-history correction that is not a re-base** (one bar's close corrected, no event) moves
neither the head nor the overlap. Outside this row: not an adjustment event.
(e) **The head bars disappear from the vendor** (history truncated): nothing compares, the name is
re-fetched whole ("head_uncompared"), after which the held head is the vendor's own head again.

## Research (graded)

| Grade | Source | Used for |
|---|---|---|
| B | (the vendor sells the data these stores hold) EODHD, "Adjusted close and close", `C:/Users/info/OneDrive/READING LIST FOR EDGE/Vendor/eodhd_adjusted_close_vs_close_2026-12-22.txt` (sha256 0dbc98a2c4932212), full text | decides the mechanism for THIS vendor: only the history before an event is re-based; adjusted = round(close x product of later factors, 4) |
| B | (same vendor) EODHD methodology FAQ, `C:/Users/info/OneDrive/READING LIST FOR EDGE/Vendor/eodhd_methodology_2026-12-22.txt` (f00775687d934053), full text | shapes: corrections overwrite with no fixed window, so a late event can arrive at any age |
| B- | (against the record-based alternative; Databento sells corporate-action data) Databento, adjustment factors documentation, `C:/Users/info/OneDrive/READING LIST FOR EDGE/Vendor/databento_adjustment_factors_2026-12-22.txt` (c9831dd5843a5e4e), full text | argues a record-keeping route (rescinds carry an inverted factor, *"Rescinded adjustments can happen years after the ex_date"*); used for the age bound (any age), and as the case for alternative 2, rejected above for this vendor |
| D | Own measurement, `research/data/R-CL1508/measure_head.out` (live tree, 2026-12-22) | decides: the gap is real now (25 alive names), the head compare is exact where nothing moved |

No A source decides this. The vendor's own documentation (B, the primary source for how it
re-bases) and our own measurement (D) decide it.

## Reconciliation

Code: both producers compare the overlap only. Vault: CL-1508 says the overlap is blind to a late
event and that no instance was sought. Research: the vendor re-bases only the past before an event
and overwrites corrections at any age. They agree; the vault's "no instance found or sought" was
true of the row's moment and is now answered: 33 instances, 25 live.

## Measured on our stores

`research/data/R-CL1508/measure_head.py` / `.out` (live point-in-time store, 2026-12-22, 807 names).
The constituent-volume store was not measured separately: its CL-1499 guard is not yet adopted live
(no `constituent_volume.basis.json` in the live tree), so its first pass after adoption re-reads
every alive symbol whole anyway. Plants on HEAD f6caee19:
`research/data/R-CL1508/plants_on_head_f6caee19.out` (3 plants and 2 call pins RED, 2 twins GREEN).

## Simulation

No figure, threshold or policy moves: the window is `OVERLAP_DAYS`, the re-fetch is the existing
policy.

**Simulation leg (planted run):** tests/test_cl1508_late_event_head.py

## Break-test before adopting

Reused holdout, hindsight labels, small N per cell: not a model. Uncounted trials: none. Cost
differences: one call per symbol per pass, inside the stated budget. A settled ruling it re-opens:
none (CL-1499's overlap policy stands; this adds to it). An existing module it duplicates: none
(`capability_inventory.py --check` for "restatement head", "late corporate action", "adjusted
restated": no match; `split_records` reads split records, not the adjusted series).

**Agreement:** the three legs agree that only the history before an event is re-based and that the
head sees every such event; they DISAGREE on scale: the vault row expected a rare case ("no instance
found or sought"), the store holds 33 (25 live) today.
