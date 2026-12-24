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

1. ~~Does the data gate already refuse ARB-USD.CC daily?~~ (answered above: yes, on splice_seam) `data_gate.decide` records `identity` (cached
   last vs venue, `IDENTITY_MAX_RATIO` 3x) and `sibling_identity`; which are GATING at `1d`?
2. Which readers read the daily file whole without the gate (history-length electorate, full-span
   backtests, `research/held_book`, regime loops)? A12's point.
3. The 9 zero-volume 2015-16 bars (CL-1026 LIMIT) are bars of the other token: answered by (1)/(2), not
   by a volume rule.
4. The gap, once (1)-(2) are read: what the system does with a symbol whose daily file is a different
   asset than its venue's.
