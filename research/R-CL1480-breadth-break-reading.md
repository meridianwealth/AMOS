# R-CL1480 — the breadth stores: one adjustment basis (CL-1499), then the break reading at their readers (CL-1480)

F47-HELD-BOOK-SERIES-KEY / CL-1480 and CL-1499, session A15, worktree wt-A15, 2026-12-21.
Engineering rows (cells: "eng | no"), built as RULED; no new number in a decision path.

## Route (R4)

**The claim, with its file and quote.** Vault `05-build/open-items.md`, row CL-1480: *"the breadth
feeds read the vendor's adjusted close over INCREMENTAL windows that the CL-1442 split-break reading
cannot read (it needs SIGMA_BARS of the series' own history and the name's cached split records)"*,
locus `breadth_pit_feed._ask`, `_ask_code`, `aux_feeds.produce_breadth`.

- Step 1 (our own data) answered part of it, and contradicted its premise. Both breadth STORES hold
  each name's WHOLE history, not a window: `data/aux/breadth_pit/<name>.json` (seeded from 2010,
  extended, re-fetched whole on restatement) and `data/aux/constituent_volume.csv` (seed from 2010
  plus appended rows). The CL-1442 reading run over the held files
  (`research/data/R-CL1480/measure_breaks.out`): point-in-time store 807 names, 385 with cached
  split records, **6 read CUT** (APH 2014-10-10, DD 2019-06-03, EXPE 2011-12-21, VTR 2015-08-18 and
  TMUS 2013-05-01 UNREFERENCED; LDOS 2013-09-30 CONFIRMED by vintage); volume store 5 CUT. So the
  reading CAN be made, at the stores' readers; "the window carries no history" is true of the
  writer's call, not of what the loops read.
- Step 2 (the failing thing's own docstring): `breadth_pit_feed`: *"An incremental ask never mixes
  two adjustment bases ... Appending a post-split bar to a pre-split history would read as a real
  halving of the price."* `aux_feeds.produce_breadth` carries no such clause.
- Step 5 (the store that records what happened) found a SECOND, live defect, clause (a): the two
  sibling producers disagree. `research/data/R-CL1480/measure_basis_mix.out`: 766 symbols compared
  between the stores, 7 basis steps (> 0.05 log) in rows appended since the seed's end: APH
  2026-08-25 (155.55 -> 79.2671 in the volume store, 77.6546 -> 79.2671 in the point-in-time file: its
  2:1 split), CTVA 2026-08-25, SNDK 2026-11-18, OGN 2026-12-07/09/10/11. Logged as **CL-1499**
  through the door (vault 068d975f).

## Differential

1. **Gap A (the row's) — a split the VENDOR left inside a served series is not read.** Separating
   evidence: the CL-1442 reading of the held files. Present (6 and 5 names), all historical; the
   stores' readers (`pit_companion.CacheProvider.all_series`, `scripts/build_breadth_series.main`)
   read them as served.
2. **Gap B (found, CL-1499) — OUR append mixes two bases the vendor keeps apart.** Separating
   evidence: the volume store against the point-in-time store, which holds one basis per name. Seven
   steps, all in appended rows, none explained by the vendor (its own current history is smooth
   there). The CL-1442 reading cannot see these: APH's record is dated 2026-09-03 and the seam is at
   2026-08-25 (its stated "misdated record" limit), CTVA's and SNDK's are spin-off/consolidation
   seams with no split record.
3. Rejected: the step is a genuine one-day move. The point-in-time file reads the same sessions
   smooth (APH +2.1% that day).
Both A and B hold. B is the larger and the live one: `research/data/R-CL1480/measure_trin_effect.out`
rebuilds the daily advancing/declining counts on one basis: **22 of 82 days since 2026-08-25 move**,
2026-08-25 by 41 votes (231/397 held, 272/355 on one basis: the producer's first appended rows were
fetched on a later dividend basis than the August seed), the rest by 1 to 9 (ex-dividend days, where
the held previous close predates the vendor's back-adjustment).

## Gap (R3)

Missing: (B) the overlap re-read in the constituent-volume producer, and a repair of seams already
held; (A) the CL-1442 door at the two stores' readers. Today: every vendor restatement after a
window is fetched becomes a basis step in the volume store, read by the TRIN builder as that name's
move; and with `CUT_SERVED` on, both breadth readers would still serve a vendor-left split whole.

## Classification

Engineering. No money, venue order, universe, compliance, §51/§46.3 amendment or new number:
`OVERLAP_DAYS` and the whole-re-fetch policy are `breadth_pit_feed`'s (imported), the re-fetch start
is the seed fetcher's own START (2010-01-01, `scripts/fetch_constituent_volume.py`), and the door is
CL-1442's `split_records.cut_adjusted`, unchanged and whole while `CUT_SERVED` is off. A data act:
up to one whole-history call per alive constituent on the first pass (the point-in-time producer did
459 on 2026-12-08), then one per restatement (~15 a day, measured from its vintages); flat-rate
vendor, no spend.

## Pre-mortem

Assume it failed in a month. (a) The vendor's history drifts by a rounding digit on many names
daily, so most names re-fetch whole every pass: bounded by the alive count (~610 calls), the same
order as today's ~807, against 100,000 a day; the restated rows say how many. (b) A whole re-fetch
returns a SHORTER history (vendor outage mid-series): the store would lose rows. Not guarded beyond
"empty is refused" — the point-in-time producer has the same exposure; the replaced rows are kept
under `data/aux/_replaced/`, so the loss is recoverable and recorded. (c) Restating history changes
past TRIN values: by construction, and measured (22 of 82 days); every restatement is a row of
`constituent_volume.restated.jsonl`. (d) The TRIN builder's door read is positional, invisible to
`adjusted_reader_census`; pinned by `tests/test_cl1480_breadth_break_reading.py` instead.
(e) 421 of 807 names have no cached split record, so the door reads nothing for them: CL-1442's
reach, unchanged, stated.

## Research (graded)

| Grade | Source | Used for |
|---|---|---|
| A | Ince, O. S. & Porter, R. B. 2006, "Individual Equity Return Data from Thomson Datastream: Handle with Care!", Journal of Financial Research 29(4) 463-479 | decides: a vendor's adjusted price series carries adjustment errors that produce spurious returns, so a return series must be built from one consistent adjustment of the history, never spliced |
| A | (against) Croushore, D. & Stark, T. 2001, "A real-time data set for macroeconomists", Journal of Econometrics 105(1) 111-130 | argues the other way: overwriting a series with its revised vintage destroys what a decision actually saw. Reconciled, not overruled: the replaced rows are KEPT per symbol and dated, and each restatement is a row, as the point-in-time producer already does |
| D | Own measurement, this note (`research/data/R-CL1480/*.out`, live tree 2026-12-21) | the 7 seams, the 22 of 82 days, the 6 and 5 CUT names |

## Reconciliation

Code: the point-in-time producer guards bases; the volume producer does not; neither store's reader
reaches the CL-1442 door. Vault: CL-1480 says the writers cannot be read (true of a window, not of a
store); CL-1474's pre-mortem (c) carried the same reading. Research: a spliced adjusted series is the
documented source of spurious returns (Ince & Porter). They disagree because CL-1474 censused READ
SITES of the vendor field, and the breadth stores are read through files that never name it; the
reconciled picture is: guard the writer, read the break at the readers.

## Measured on our stores

`research/data/R-CL1480/measure_breaks.out`, `measure_basis_mix.out`, `measure_trin_effect.out`
(live tree, 2026-12-21). Plants on HEAD 392e9afe: `research/data/R-CL1480/plants_on_head_392e9afe.out`
(6 RED for their intended assertions, 2 twins GREEN; the census plant RED on the full run).

## Simulation

No figure, threshold or policy moves (the overlap, the policy and the door are existing ones).

**Simulation leg (planted run):** tests/test_cl1480_breadth_break_reading.py

**Agreement:** the three legs agree a spliced basis is a false return and that the stores hold
enough history to read; they DISAGREE on where the reading belongs (the row: at the writers; the
code: nowhere for breadth), and on the size (the row: a window around a split; the store: 22 of 82
days, mostly dividend seams the row did not name).

## Dated addition, 2026-12-22 — the vendor's own methodology, and the volume half of the guard

amos-assistant relayed EODHD's methodology FAQ, which Hussain supplied. It is kept at
`C:\Users\info\OneDrive\READING LIST FOR EDGE\Vendor\eodhd_methodology_2026-12-22.txt` (sha256
prefix f00775687d934053; source page https://eodhd.com/help/methodology).

| Grade | Source | Used for |
|---|---|---|
| B | (self-published by the vendor, which sells the data this store holds) EODHD, "How our end-of-day data is built", methodology FAQ, read 2026-12-22 | decides nothing alone, and confirms the mechanism measured above: *"adjusted_close is recalculated across the whole history every time a new split or dividend is added"*; *"volume is adjusted for splits only ... Historical volume is expressed in post-split share units"*; *"A correction overwrites the existing record, and change timestamps are not stored"* |

What it changed in the build: the guard compared closes only, so it leaned on a split also moving
the overlap's closes. At the assistant's request it now compares **volume as well as close** on the
overlap, so a re-base of past volume, or a volume-only correction, is a restatement in its own
right. Plant `test_plant_a_volume_only_rebase_is_a_restatement`: RED on HEAD 392e9afe and on the
first build 19d83335, GREEN after
(`research/data/R-CL1480/volume_plant_on_392e9afe_and_19d83335.out`).

What it says that this build does not use: OHLC are raw and never rewritten for corporate actions,
so an as-of adjusted series could be rebuilt from raw closes and the split and dividend records.
That would give point-in-time breadth without keeping copies. Not built here: it is a different
store, and the split records cover 385 of 807 names.
