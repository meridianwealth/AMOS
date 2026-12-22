# R-CL1474 — the readers of the vendor's adjusted close that the CL-1442 break reading does not reach

F47-HELD-BOOK-SERIES-KEY / CL-1474, session A15, worktree wt-A15, 2026-12-21. Engineering row
(its own cell: "eng | no"), built as RULED; no new number in a decision path.

## Route (R4)

**The claim, with its file and quote.** Vault `05-build/open-items.md`, row CL-1474: *"37 modules
and scripts read a cached `_ohlcv.csv` `adjusted_close` column DIRECTLY, beside the shared adjusted
reader, so the CL-1442 split-break reading (`series/adjusted_breaks`) never reaches them"*, measured
as *"grep of adaptive_apex/ and scripts/ for both `adjusted_close` and `_ohlcv`"*.

- Step 1 (our own data): re-ran the grep at 1c5c10c1: 37 files, as the row says.
- Step 4 (who CONSUMES the value) answered it. The grep counts files naming two words, not reads. Run
  against each standing loop's reach (`store_write_census.loop_reach`, the F98 census's own reach):
  **9 of the 37 are in a loop's reach; 28 are research gates and one-off fetchers no loop runs.** Of
  the 9, `base.py` declares the field, `eodhd_adapter.py` parses it from the vendor, `benchmark.py`
  names it in comments, `vendor_non_trading.py` reads only volume. An AST pass over the loops' reach
  (the census below) found 11 read sites in 6 files, two the grep missed
  (`runtime/regime_estimator.py` `_closes`, `scripts/loop_background.py` `_session_plan`, which name
  no `_ohlcv`).
- The defect claim SURVIVES in a narrower form (clause (b): the steps did not explain it away):
  readers outside the door exist, and nothing lists them.

## Differential

1. **Gap A — readers serve the adjusted close as a price and are not cut.** Separating evidence: read
   each site's use. Only `scripts/measure_proxy_fidelity.py` `_route_series` (a full cached series, a
   health measure in the alerts/executor/tester reach), `breadth_pit_feed._ask`/`_ask_code` and
   `aux_feeds.produce_breadth` (vendor windows) use it as a price.
2. **Gap B — there is no list, so no-one can say which readers `CUT_SERVED` will leave out, or keep
   a new one out.** Separating evidence: `cache_reader_census` exists for plain opens (CL-351), and no
   census of adjusted-close reads exists (`capability_inventory --check "adjusted reader census"`: no
   module).
Both hold; A alone would be fixed by editing today's readers and would regress silently on the next.

## Gap (R3)

Missing: a census of every standing-loop read of the vendor's adjusted close, each one through the
CL-1442 door or declared with its reason, and the one full-series price reader wired through the
door. Today: the break reading reaches three readers; the rest are unknown, and a new direct reader
would join them unremarked.

## Classification

Engineering. No money, venue order, universe, compliance, §51/§46.3 amendment or new number: the door
is CL-1442's own (`split_records.cut_adjusted`), unchanged, and whole while `CUT_SERVED` is off.

## Pre-mortem

(a) A read through a positional index of non-`get_daily_ohlcv` rows, or a field name in a variable,
is invisible (static; stated limit). (b) A declaration's reason goes stale while its key still
matches (a reason is read, not computed). (c) `breadth_pit_feed` and `produce_breadth` stay NOT
REACHED: an incremental vendor window cannot be read for breaks (needs SIGMA_BARS of its own history
and cached split records); declared as LIMIT and listed by `not_reached`.

## Research (graded)

| Grade | Source | Used for |
|---|---|---|
| — | No external source is relied on: a census by static analysis over the loops' reach is the estate's own method (`cache_reader_census`, `store_write_census`) | the method |
| B | (self-published by Coverity's founders, selling Coverity's static checker) Bessey et al. 2010, "A few billion lines of code later **NOT USED (2026-12-22, addendum 1833: full text not read)**: using static analysis to find bugs in the real world", Communications of the ACM 53(2) 66-75, https://cacm.acm.org/research/a-few-billion-lines-of-code-later/ | shapes, not decides: a static checker is kept only while its false positives stay low, which is why a read is a FINDING only outside the door and every exemption is a DECLARED site with its reason, and a declaration that matches nothing is refused as STALE |
| A | (against; carried from R-CL1442-1) Kothari, Sabino & Zach 2005, J. Accounting & Economics 39(1) 129-161 | argues against cutting on large returns; not re-opened, since this build adds no cut |
| D | Own measurement, this note (loop reach x AST, f4e6f46f) | the 9 of 37, the 11 sites |

Source arguing the other way: Kothari, Sabino & Zach 2005 (already graded A in
`research/R-CL1442-1-adjusted-split-break.md`): cutting on large returns removes genuine ones. Not
re-opened: the door keys on a vendor record's date, never on a return alone, and this build adds no
cut.

## Reconciliation

Code: three covered readers (c02ff031). Vault: the row says 37. Research: the R-CL1442-1 note owed a
census (pre-mortem (d)). They disagree on the count because the vault counted files by grep over
everything, the code runs only the loops' reach. Reconciled: 11 sites in reach, 1 wired, 10 declared.

## Measured on our stores

`adjusted_reader_census.census()` on this tree (f4e6f46f + build): 11 sites, 0 findings, 0 stale;
DOOR 2 (`measure_proxy_fidelity._route_series`), DECLARED 9, NOT REACHED 3 functions
(`breadth_pit_feed._ask`, `_ask_code`, `aux_feeds.produce_breadth`).

## Simulation

No figure, threshold or policy moves (drill step 13 applies where one does).

**Simulation leg (planted run):** tests/test_cl1474_adjusted_reader_census.py

**Agreement:** code, record and note agree that readers outside the door exist; they DISAGREE on how
many (37 by grep, 11 reads in reach), and the census is now the count.

## Dated note, 2026-12-22 — sources read in full (Hussain's rule, addendum 1833)

Bessey et al. 2010, "A few billion lines of code later: using static analysis to find bugs in the
real world", Communications of the ACM 53(2) 66-75, doi 10.1145/1646353.1646374 (Crossref,
2026-12-22): its full text was not on record as read, so it is marked **NOT USED** and asked of
amos-assistant. No claim of this note rests on it. The census's shape (findings only outside the
door; each exemption declared with its reason; a stale declaration refused) is the estate's own
method (`cache_reader_census`, `store_write_census`), and it stands on that. Kothari, Sabino & Zach
2005 was carried from R-CL1442-1, and its full text is in Hussain's reading list
(`C:/Users/info/OneDrive/READING LIST FOR EDGE/PRICE HISTORY/Implications-of-survival-and-data-trimming-for-t_2005_Journal-of-Accounting-.pdf`).
It is used here only as already graded there, and that note owns its reading.
