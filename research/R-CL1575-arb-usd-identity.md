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

## Answered and settled, 2026-12-24 (A13): no build; the cure is CL-1612's

**Route (R4).** The claim: CL-1026's leftover, add. 1545 LEFTOVERS, "ARB-USD.CC 2015-16 carries 9 zero-volume
bars ... LIMIT - not built, an identity question". Answered at step 5 (the store that records what happened):
`data/loop_state/bg_data_gate.json` refuses `ARB-USD.CC@1d@eodhd` (above). The 9 bars are the other token's;
the whole file is refused, so no bar of it is judged.

**Own measurement, the whole class (derived from data: `research/cl1575/measure_collisions.py` over the live
`bg_data_gate.json` and `data/cache/*_1h.csv`, as of 2026-12-24; output `research/cl1575/measure_collisions.out`).**
21 of 322 crypto daily series read as collisions by CL-415's `sibling_identity`. 20 are REFUSED by a GATING
check (identity, splice_seam or stale_age_days); the 21st, BTT-USD.CC, is not refused and its DAILY file is
the one the venue witnesses (the 1h file is the older token), so nothing judges a wrong token. 0 collision
dailies are unrefused and unwitnessed. STRK-USD.CC's daily is witnessed true yet refused on one seam (its own
splice_seam route, not an identity question).

**Does a cure move a verdict? (R3: where a build does not move the verdict, that is the finding.)** The depth
line is interval-free: a cell parks under a 4.81y span (`adaptive_apex/research/required_depth.py`: "Total span under which the park line parks at kappa 1: 4.81 years."; the live park
store reads "the line parks under 4.81y" on 1d and 15m cells alike). ARB's real history is its venue 1h file,
from 2023-03-23: 3.76y. A re-sourced ARB daily would park on DEPTH exactly as its four Binance cells do
(`bg_parked.jsonl`: "door power 0.424 at Sharpe 1.5 over 0.94 holdout years (span 3.75y; the line parks under
4.81y)"). **So for ARB, CL-1575's own subject, no build moves anything.** Across the class, 9 refused
collision dailies belong to coins whose venue history clears the line (GTC, LIT, LUNA, MASK, ONE, RARE, STX,
SUPER, UNI); of those, LIT's venue 1h ends 2025-02-10 and LUNA's crosses the 2022 Terra re-issue, so about 7
coins lose a judgeable 1d cell that a venue-sourced daily would restore.

**Differential, closed.** G-a (nothing re-sources a refused collision series) is real for those ~7 coins and
is NOT this row's to build: it is CL-213's CLEAN_SERIES "where from" gap, whose venue route is already carried
by OPEN CL-1612 (logged 2026-12-23: "the venue route for parked CLEAN_SERIES series (141 crypto at
Kraken/Binance ...)"). A refetch from EODHD (`remedy_routes.walk(DEFECT_REFETCH)`, "marked for REFETCH")
cannot cure a collision: the vendor serves the same other token. That is the evidence CL-1612's builder
needs, so it goes to CL-1612's evidence cell as a dated note. G-b (frozen feed undetected): rejected, the gate
reads frozen_feed GATING on 12 of the 20. G-c (ungated readers): none found (above).

**LIMIT, not a defect:** the opportunity trace's data stage lists `1d` among ARB's bar sizes. The catalogue
names what the vendor offers, not what passed the gate, and the stage's verdict rests on the 1h and 15m
routes, which are Arbitrum; the listing does not change a verdict.

**Disposition:** CL-1575 DONE, Residual: CL-1612. No plant, no code: nothing was built.
