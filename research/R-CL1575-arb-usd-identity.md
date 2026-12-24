# R-CL1575 — ARB-USD.CC: which asset is the daily file? (research in progress)

**Four-step: step 1 of 4**

Session A13, 2026-12-24, F345 / CL-1575 (eng). Started while CL-1562's blast ran; not yet built.

## Evidence relayed (amos-assistant, from A12, 2026-12-24), each checked on the live tree

- `data/cache/ARB-USD_CC_daily.csv` + `.provenance.json`: EODHD, fetched 2026-12-08, 4,147 bars,
  first 2015-05-21, first close 0.006707 (read: `date,value` / `2015-05-21,0.006707`, 4,147 lines + header
  per `wc -l` 4147 including header). CONFIRMED.
- `prospecting/sentinel.py` names ARB in the ticker-collision class since the first live tick
  2026-09-01 (lines 51-57: "the EODHD .CC composite carries a pre-2023 series under the same ticker as
  Arbitrum (ticker collision)"; line 117 "15 live collisions ... (JUP, ARB, CYBER, LAYER...)"). CONFIRMED.
- `compliance/crypto_screening.group_of('ARB')` returns `A` (spot-route, screened). CONFIRMED.

## Own measurement (live cache, 2026-12-24)

`series/sibling_identity.reading_for('ARB-USD.CC')` (CL-415's reader: daily vs 1h, per quarter):
32 quarters UNMEASURED (no 1h before 2023), **13 CONTRADICTED** (2023Q2, 2024Q1..2026Q4, level 4.8-8.2
in log units, i.e. ~120x-3,800x), 2 CONSISTENT (2023Q3, 2023Q4). Witness: none — "venue 0.1039 on
2026-12-23: daily 0.000629029 on 2026-12-22; intraday no bar near the snapshot".

**So A12's "a different asset before 2023" understates it: the DAILY file reads ~165x below the venue
TODAY.** The daily file looks like the other token for its whole span (2023Q3-Q4 consistent is
unexplained: a coincidental price crossing is the leading candidate).

## Answered 2026-12-24 (live store `data/loop_state/bg_data_gate.json`)

The creation loop's data gate already REFUSES `ARB-USD.CC@1d@eodhd`: `splice_seam` breach True, state
GATING, "largest single-bar |log return| 8.00; 2 seam(s) above 3.0; repair REFUSED:unexplained: 2
seam(s) no dated record explains". The creation loop judges ARB only on Binance files (`@15m`, `@1h`,
`@4h`, `@8h@binance`, splice 0.25-0.40, no breach), which are Arbitrum, and parks those on DEPTH
(`bg_parked.jsonl`: "door power 0.424 at Sharpe 1.5 over 0.94 holdout years"). So creation does not
judge the other token. The question that stays is (2): readers that read the EODHD daily file WITHOUT
the data gate.

## Open (next steps)

1. ~~Does the data gate already refuse ARB-USD.CC daily?~~ (answered above: yes, on splice_seam)
2. Which readers read the daily file whole without the gate (history-length electorate, full-span
   backtests, `research/held_book`, regime loops)? A12's point.
3. The 9 zero-volume 2015-16 bars (CL-1026 LIMIT) are bars of the other token: answered by (1)/(2), not
   by a volume rule.
4. The gap, once (1)-(2) are read: what the system does with a symbol whose daily file is a different
   asset than its venue's.

## Step 1 continued, 2026-12-24 (A13): the file's shape and its readers

**Shape (derived from data, `data/cache/ARB-USD_CC_daily.csv`).** Two seams above |log return| 3:
2023-07-19 (0.000434 -> 1.293) and 2023-12-07 (1.070 -> 0.000433). So the file is ARBITRUM only between
them (2023-07-19..2023-12-06, which is exactly CL-415's two CONSISTENT quarters 2023Q3-Q4) and the OTHER
token everywhere else, 2015-05-21..2023-07-18 and 2023-12-07..2026-12-07. The other token is dead: the
file is FROZEN at 0.00062902878022 from 2026-07-31 through 2026-12-07 (130 bars).

**Readers checked (positive search, S4).**
- Creation loop data gate: REFUSES `@1d@eodhd` (splice_seam GATING). Judges ARB on Binance only.
- Prospecting sentinel: identity ratio 3x vs venue (`IDENTITY_MAX_RATIO`) fails quality; ARB named in
  the collision class since 2026-09-01.
- KC5 electorate (A12, F01 / R-CL1672-1): A12's own note drops the cache-length ranking BECAUSE it admits
  ARB (`research/R-CL1672-1-kc5-electorate-at-judgement-four-steps.md` lines 96, 194). Covered there.
- Opportunity list (`data/health/opportunity_list.json`, OPP-2026-09-05-2, ARB-USD +3,434 bps): NOT from
  the daily file (flat at 0.000629 on 2026-09-03..06); the 1h file reads 0.131-0.145 those days.
- Direct `{sym}_daily.csv` readers `alerts/activity.py`, `health/watcher.py`,
  `health/forward_separation.py`, `prospecting/emission.py`: freshness / last-bar readers; none ranks or
  backtests a crypto daily series whole.
- BUT the opportunity trace's data stage reads "catalogue: ARB-USD.CC bars=['1d', '1h', '15m']" as
  PASSED: a 1d series is counted present for ARB that is not ARB's.

## Differential (draft)

- **G-a (leading): nothing re-sources a refused collision series.** Both gates refuse the EODHD daily
  file, so ARB, a Group A screened coin, has NO valid daily series, while catalogue-level readers still
  count `1d` present. Separates from G-b by: the refusal is on record, the cure is not.
- **G-b: a dead frozen series is not detected.** Rejected as the cause here: the creation gate already
  refuses on splice before `frozen_feed` is reached; a frozen-feed reading exists (`dd.frozen`).
- **G-c: readers outside the gates read the whole file.** Positive search above found none that ranks or
  backtests a crypto daily series whole except the KC5 draft, which A12 already excludes. Not supported.

## Candidate builds (to break-test next)

- O1 re-source ARB's daily from Arbitrum's own EODHD code (EODHD gives colliding coins distinct codes;
  no crypto catalogue is cached here, so this needs `scripts/fetch_catalogues.py` or one catalogue call).
- O2 derive ARB's daily from the Binance 1h file at the ruled close (`series_clock.anchor_close_utc`), as
  CL-415's pair reading already aligns them.
- O3 record the collision per (symbol, vendor, interval) so the catalogue stage stops counting `1d`
  present; pairs with O1/O2, never instead of them.
Classification to check before choosing: O1/O2 change which data series represents an instrument in the
universe; read FIX_DRILL step 6 ("the universe") against that before building.

## Scope found, 2026-12-24 (A13)

No vendor-code alias exists anywhere (`grep` for an alias map over adaptive_apex, scripts and config:
none; `capability_inventory --check alias`: 20 modules, none maps a symbol to a vendor code;
`contracts/resolution.py`'s one alias is the `_d` field suffix). CL-415 found 22 crypto symbols whose
daily file is another token and left them without a cure. So G-a is not ARB's alone: the build is a
general re-sourcing of a refused collision series (O1 alias to the vendor's own code, or O2 a daily
derived from the venue intraday at the ruled close), with ARB as its first instance. Next: four parts —
(1) list the 22 from `series/sibling_identity` on the live cache; (2) for O1, one EODHD crypto catalogue
read to find each coin's own code; (3) break-test O1 vs O2 (O2 inherits Binance's listing date as
history depth; O1 inherits the vendor's composite); (4) plant RED/GREEN on the catalogue stage.
