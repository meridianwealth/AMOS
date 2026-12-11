# R-CL1268 / R-CL1290 — the daily fetch's price field: no raw substitute, one declaration per file

Session A9, worktree wt-A9, 2026-12-10. Cluster F14-VENDOR-FETCH-AND-TIME, judge cluster B5
(`audit/handbacks/depth_judge/R10 judge scope 3 of 6.txt`, A13). The judge ruled both rows BUILD,
and Hussain approved them in batch B-2026-12-10 ("yes", relayed by amos-assistant). CL-1201 joins
this cluster when Q6 is answered. It is not built here.

The judge's "fixed means" for B5, verbatim:
(i) *"an adjusted_close of 0.0 is refused or flagged, never replaced by the raw close"*;
(ii) *"one field declaration per cache file, so the CHFZAR vintage ledger shows no field
alternation over 48 h."*

## 1. Route (R4)

**CL-1268.** The claim is in `adaptive_apex/data_vendors/market_data.py`, `get_daily`:
`value = getattr(b, field, None) or b.close`, then `if value:`. Step 2, the function's own
docstring, says "Daily closes for one universe entry" and says nothing of substitution. Step 3,
provenance: the sidecar it writes says `"field": field` for every row. Step 4, the consumers: the
ISUS and SPY.US `SERIES_SPEC` entries and every non-US equity under R-CL984-1 (c1). The judge
narrowed the row: *"only an adjusted_close of 0.0 is replaced by the raw close; absent or
non-numeric values raise in _require, and NaN passes as NaN. 0 of 2.9M rows trigger it."*
Clause (c) applies: zero rows today is the vendor's behaviour, not a bound placed by the code. The
defect claim SURVIVES. Two more holes surface on the same line. A `close` of 0.0 drops its bar with
no trace. A NaN of the asked field is truthy, so it enters the series as NaN.

**CL-1290.** The claim is in the same module: `default_field` (`close` for FX), `_field_changed`
(a caller that names a field gets a miss and refetches), and one cache path per symbol. Step 5,
the store: `data/cache/vintages/CHFZAR_FOREX_daily.jsonl`. Re-read 2026-12-10 by A9 on the live
tree, the last four rows read `close` d98aec10 (fetched_on 2026-12-10, last 12-10), then
`adjusted_close` c4b76063 twice (fetched_on 2026-12-09, last 12-09), then `adjusted_close`
2a7389ed (fetched_on 2026-12-10). The writers: `testing/bar_refresh.py` `refresh_due` calls
`get_bars` with no field, so it gets the default `close`. `prospecting/catalogue_discovery.py`
(lines 462 and 488) and `prospecting/creation_universe_sync.py` (lines 68 and 75) name
`adjusted_close` for every symbol, FX included. Clause (a): two owners disagree on one file's
field. That disagreement IS the finding.

## 2. Measured on our stores (derived from data, the live cache, read only, 2026-12-10)

- `data/cache/*_ohlcv.csv`, the symbols that are neither `.US` nor carry corporate actions
  (`split_records.applies_to` False): 57 files, 53 `CC` and 4 `FOREX`, 178,758 rows. Rows where
  `adjusted_close` differs from `close` by more than 1e-9 relative: **0**. Script:
  `research/cl1268_cl1290/measure_one_series.py`.
- `data/cache/vintages/*_daily.jsonl` for the same classes: 513 ledgers (355 CC, 158 FOREX). Two
  FX ledgers ever alternated their field. **Only CHFZAR.FOREX holds both fields since
  2026-12-08 12:00Z**, 18 flips in all. Script: `research/cl1268_cl1290/measure_alternation.py`.
- In the code, no production caller names `close` (grep over `adaptive_apex/`, `scripts/` and
  `config/`, excluding `mc_` gates and tests). The only remaining disagreement is
  "names `adjusted_close`" against "default `close`", and it can arise only for a symbol whose
  default is `close`: FX and crypto, the one-series classes.
- Earlier measurement, R-CL984 §4 and §13: FX's two fields are identical. On 441 `_ohlcv` files
  the newest bar's `adjusted_close` equals `close` on every one.

## 3. Differential

- **G1, one declaration per file is missing (the row's reading).** Separated by the store: the
  alternation exists only where callers disagree on the field, and its timing matches the
  tester's refresh rows.
- **G2, the writers disagree on history length.** The row first read 309 bars against 6,385. The
  vintage ledger now shows 6,386 against 6,385, with the same first date. The newest-bar flip
  comes from `fetched_on` (yesterday's creation call against today's tester call). It follows
  from G1: under one declaration the creation reader is served the cached file and does not
  refetch.
- **G3, a vendor defect.** Ruled out: the values are equal on every shared date.

For CL-1268: **H1, the `or` is a substitution.** It is, by reading. **H2, the adapter already
guards the field.** Partly: absent and non-numeric values raise in `_require`. 0.0 and NaN do
not.

## 4. Gap (R3)

**What is missing.**
- (a) A refusal at the one place a vendor bar becomes a daily value. Today a 0.0 field takes the
  raw close, a 0.0 close vanishes, and a NaN enters, all with no trace.
- (b) A single declaration of which field a symbol's daily file holds. Today the file holds
  whichever field its last writer named.

**What the system does without it.**
- (a) An adjusted series silently carries an unadjusted price, under a sidecar that says
  `adjusted_close`.
- (b) CHFZAR's file flips field and its newest bar appears and disappears. Any future caller that
  names a field other than the declared one re-opens the alternation for any symbol.

## 5. Classification

No money, no venue order, no universe or compliance change, no amendment, no append-only
rewrite, no external send. No new number in a decision path: the values a reader receives are
unchanged on every measured row. The tolerance 1e-9 is a measurement threshold, not a code
constant. The code adds no figure. Engineering.

## 6. Pre-mortem: assume it failed in a month. Why?

- A one-series symbol class turns out to have a real adjustment (an index or commodity with a
  roll). Guard: the rule keys on `split_records.applies_to` and is measured on FX and crypto
  only. No index, commodity or bond file exists in the daily cache today, so the rule's reach
  outside FX and crypto is declared UNMEASURED.
- A held forward leg's record changes field name. Guard: `field_of` is untouched, so the leg
  record (`t1_paper_run`'s r1 seam) still names what its entry named.
- A refused bar leaves a hole that a reader treats as a halt. That is the intended behaviour: the
  completeness sidecar sees the hole and the sidecar names it.
- A caller naming a genuinely different field (raw `close` for an equity) refetches on every
  read. No production caller does this today, and a test pins that the declared file is not
  overwritten.

## 7. Research, graded

| Grade | Source | Finding | Scope |
|---|---|---|---|
| A | Hartzmark and Solomon, "Reconsidering Returns", RFS 35(1) 2022 (read in R-CL984 §13) | a price-only series is not a performance series | why an adjusted series must not silently carry a raw price (CL-1268) |
| B | Harris, Price Action Lab, 2018 (sells signals and software; R-CL984 §13) | the field choice moves CAGR 60-75 bps on two US rules | **argues the other way**: the field matters little for some rules. It does not cover a single substituted row, whose error is the size of the corporate action (CL-1114: 20-50% for splits) |
| D | our cache, §2 above | FX and crypto: adjusted equals close on 178,758 rows | CL-1290's one-series rule |

No new external question arises. Neither change moves a figure, a threshold or a policy, so no
Monte Carlo is owed (FIX_DRILL step 13 applies "where a figure, threshold or policy moves").

## 8. Reconciliation

The code (what runs) has `adjusted_source.candidates` already treat a no-corporate-action
`close` file as adjusted (`NO_CORPORATE_ACTIONS`), so the estate's own reader holds the two
fields to be one series for these symbols. The vault (what was ruled): R-CL984-1 (c1), addendum
1542, declares `adjusted_close` for non-US equities and leaves FX and crypto on `close`. The
research shows the fields are one series for FX and crypto. All three agree on `close` as the
one declaration for FX and crypto. Only the creation callers' blanket `adjusted_close` disagrees:
an unbuilt intent (they predate (c1) and name the field for equities' sake).

## 9. Break test (step 14)

- **Reused holdout, hindsight labels, small N per cell, uncounted trials:** no trial is judged.
- **Cost differences:** none.
- **A settled ruling it re-opens:** none. (c1) is applied, not changed.
- **An existing module it duplicates:** `adjusted_source` decides adjustedness for readers. This
  build decides what the writer publishes. `default_field` stays the one declaration.

**Agreement:** the code, the ruling and the measurement agree that FX and crypto's daily file
means `close`. They disagree only with the creation callers' spec text, which is left as it is:
it is correct for equities and harmless once the writer canonicalises.

## 10. Cluster and results (dated 2026-12-11, session A9)

*Dated note, 2026-12-11:* the header's "Cluster F14-VENDOR-FETCH-AND-TIME" is superseded, not
wrong when written. Hussain split CL-1268 and CL-1290 out of F14 into
**F337-DAILY-FIELD-READ** (commit 1fbc6563, "yes", 2026-12-11), so this build lands apart from
F14's ruling-held rows. CL-1201 stays in F14 and is not built here.

Results, measured on this tree (wt-A9, base 1fbc6563):
- `tests/test_cl1268_cl1290_daily_field.py`: 10 collected, 10 passed on the build; the 7 plants
  RED on HEAD before the build (2026-12-10), the 3 twins GREEN on both.
- Focused set (2026-12-10, base before the split; the code is byte-identical since): 1,514
  collected, 1,511 passed. The 2 failures are red at HEAD without this build (fault_intake:
  peer gate mc_cl1262_intake; decline_staleness: cash_ledger arrived) and 1 error is a git
  permission in the environment. Live lane: 9 collected, 9 passed.

**Simulation leg (planted run):** tests/test_cl1268_cl1290_daily_field.py (7 plants, 3 twins; no
figure, threshold or policy moves, so no `mc_` gate is owed, section 7).

### Break test F337-DAILY-FIELD-READ#1
- attack the check's own claim :: the judge's check is CHFZAR alone; `tests/test_cl1268_cl1290_daily_field.py` plants two writers on a generic one-series symbol (`test_plant_two_writers_leave_one_field_on_the_file`) and a NaN and a zero close, which the check never named
- include files I did not write :: `tests/test_cl984_field_miss.py`, `tests/test_cl984_c1_adjusted_default.py`, `tests/test_cl984_r2_only_filter.py` (CL-984's own tests, another session's): 49 collected, 49 passed with this build, 2026-12-11
- vary the world size :: `research/cl1268_cl1290/measure_alternation.py` over all 513 FX/crypto vintage ledgers and `research/cl1268_cl1290/measure_one_series.py` over all 57 such `_ohlcv` files (178,758 rows), not CHFZAR alone
- try the obvious fix and show it is wrong :: NOT PERFORMED (the obvious fix, making the creation callers name `close`, is argued insufficient in section 4 (b) because any future caller re-opens the alternation; it was not built and run)
- run it where I did not write the tests :: `tests/test_cl807_cache_pair_and_staleness.py` and `tests/test_market_data_eodhd_intraday.py` (peers' tests over the same module), in the 49 above; live lane 9 collected, 9 passed (2026-12-10)
- reproduce on the unchanged code first :: the 7 plants of `tests/test_cl1268_cl1290_daily_field.py` RED on HEAD 1fbc6563's `adaptive_apex/data_vendors/market_data.py` before the build (2026-12-10), GREEN at fd4d02ba
- walk it on the AST, not on a string :: NOT PERFORMED (the build reads no source text; no string matching to walk)
