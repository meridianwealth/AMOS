# R-CL631: J8 compared two readers on bytes taken at two instants; it now compares them on one snapshot

*Session A7, worktree wt-A7, F118-RELEASE-GATE-CLEARING, 2026-11-18. It follows `research/R-CL631-ohlcv-writer-located.md`
(2026-11-16), which located the writer and left the cause open. This note locates the cause and records the build.*

## Route

The claim, register row CL-631 (vault `05-build/open-items.md`): *"J8 reads FAIL with `kept_on_ohlcv` AMD_US, and
the caller that refetched a file the CL-259 pointer says nothing refreshes is not located"*. The measured failure, quoted
in the row: *"AssertionError: [('kept_on_ohlcv', 'AMD_US')] assert 'FAIL' == 'PASS'"*, promote dry-run of 8a6c5729.

R4 step 1, our own cached data, answered it. The vintage logs keep a row for every fetch, with its digest and last bar
(`data/cache/vintages/AMD_US_ohlcv.jsonl` and `AMD_US_daily.jsonl` in the live tree, read 2026-11-18):

| observed_at (UTC) | file | digest | last bar |
|---|---|---|---|
| 2026-11-10T00:04:44Z | `_ohlcv` | 90d07cfe7b2d0c13 (the row's sidecar digest) | 2026-11-09 |
| 2026-11-10T01:07:47Z | `_daily` | 0110268e769442de | 2026-11-09 |
| 2026-11-10T20:16:17Z | `_daily` | e6736a2247f098f4 | 2026-11-09 |
| **2026-11-11T00:20:12Z** | `_daily` | b76a08c977e9b679 | **2026-11-10** |
| 2026-11-11T12:45:25Z | `_ohlcv` | cfd68495756ddc29 | 2026-11-10 |

8a6c5729 was committed at 2026-11-10T23:56:57Z. The dry-run of it ran after that, and its record was cited at
05:50:10Z (a81bf629). Until 00:20:12Z both files ended 2026-11-09, so AMD_US was a TIE and the resolver kept it on
`_ohlcv`. From 00:20:12Z to 12:45Z, `_daily` was a day newer, so the resolver chose `_daily`.

## Differential

(a) **A read straddling the 00:20:12Z daily write.** The census (`measure_cl279_before_after.census`) reads every
stem, about 400 kept, before the leg reads any. If it saw AMD_US before 00:20:12Z, it listed the stem as kept. The
two readers then ran after the write. `old_load_adjusted_series` always reads `_ohlcv` first, so it got bars through
11-09. `held_book.load_adjusted_series` went through the resolver, which now chose `_daily`, so it got bars through
11-10. That is not identical: FAIL, on AMD_US alone. AMD sorts early, so its census-to-read gap is the longest of any
stem.
(b) **A true parse divergence on the 11-10 bytes.** The old and new parsers differ in only two ways: `str(date)[:10]`,
and the old reader drops a literal `"None"` where the resolver falls back to `close`. A scan of every live `_ohlcv`
file finds no non-day date and no `None` or empty adjusted close. The vintage block digests for 1990-2025 are
unchanged across the window. Neither difference can reach AMD's bytes.
(c) **NaN.** Python's `==` reads `(d, nan) == (d, nan)` as False, so a NaN bar reads unequal under `==` even when
both readers produced it from the same byte. No live file carries a NaN today, so (c) did not cause the 11-11
failure. It is a latent false-red of the same kind.

The evidence that separates them is a reproduction. In a scratch cache, AMD's real files were cut to ohlcv
11-09 / daily 11-10. The resolver chose `_daily`, the old loader `_ohlcv`, and the rows differed. On a tie, both read
`_ohlcv`, and the rows were identical. In-process, the plant below reproduces the exact shape
`[('kept_on_ohlcv', <stem>)]` on HEAD. (a) is the cause. (b) is excluded by the scan. (c) is real but separate.

## Gap (R3)

**Missing:** J8's real leg had no single view of the bytes it judged. It found the kept stems on the live cache at
one instant, then had each reader re-open the live files at later instants. Meanwhile the cache's own writers replace
them: the daily refresh, and the aux feeds' `produce_own_volume`. It also kept none of the bytes it judged.
**What the system does today in its absence:** a nightly write that lands between the census and the reads turns J8
red about the clock, not the readers. Nothing is kept for a later reader, which is why CL-631 sat unexplained for a
week (R-CL631-ohlcv-writer-located.md: *"the next live-lane failure should keep the cache bytes"*). The CL-259 premise
the row cites, that nothing refreshes `_ohlcv`, has been stale since 2026-10-19 (the earlier note). It is a stale
document, not a cause of the failure.

## Classification

Eng. No ruling is owed. The change touches a gate's real leg, its census helper and their tests. No number in a
decision path moves, and nothing touches money, a venue, the universe or compliance. J8's pre-registered text
(R-CL279-money-path-source.md §0, line 32: *"the nine stems the resolver keeps on `_ohlcv` read byte-identically to
the old reader"*) is unchanged. The comparison now uses the record's own `ba.digest`, the second conjunct the leg
already carried, which is the byte-identity the text asks for. This is not a §46.3 act: the check's criterion and
threshold stand. What changes is that both sides of the comparison read the same bytes.

## Pre-mortem

Assume this failed in a month. Why?
1. A stem moves between the census and its snapshot on every run, so it is always "moved" and never judged. Answer:
   moves are named in `moved_during_read`, never silently dropped. A stem moved on two consecutive promotions is a
   finding. The registry leg has no such exclusion.
2. The snapshot is per stem, not cache-wide. Answer: every J8 clause is per stem. No clause compares two stems.
3. The copies cost time. Measured: the live real leg went from 40.5 s to 54.8 s, inside CL-562's 7230 s budget.
4. A failing leg leaves its snapshot in the temp folder. That is deliberate: it is the bytes the next reader needs,
   and the path is in `snapshot_kept`.

## Graded sources

| Grade | Source | Finding | Bearing |
|---|---|---|---|
| A | Luo, Hariri, Eloussi & Marinov, "An Empirical Analysis of Flaky Tests", FSE 2014 | Async waits, concurrency and shared external resources are among the leading causes of flaky tests | (a) is that shape: a test reading a store other processes write |
| A (the other way) | the same paper | Many flaky-test fixes are made without reproducing the failure, and some are wrong | Answered by reproducing first: the vintage timeline, the scratch-cache repro and the in-process plant |
| A | Berenson, Bernstein, Gray, Melton, O'Neil & O'Neil, "A Critique of ANSI SQL Isolation Levels", SIGMOD 1995 | Snapshot isolation: every read in a transaction sees one consistent snapshot, so concurrent writers cannot produce read skew | J8 had read skew across its own reads. A per-stem snapshot is the minimal isolation that removes it |
| B | Python language reference, value comparisons (sold: nothing; the language's own spec) | NaN compares unequal to itself, and sequence equality follows element equality after an identity check | (c) |

## Reconciliation

The code (what runs) has a routine `_ohlcv` and `_daily` writer and a two-instant oracle. The vault (what was ruled)
says J8 is a byte-identity check on kept stems, and its CL-259 premise says nothing refreshes `_ohlcv`. The research
(what is known) says a read across concurrent writes needs one snapshot. Where they disagree, the vault's premise is
a stale document, superseded by F14's writer (2c2c6f8e, 2026-10-19). The ruling it grounded, CL-279's option a, is
not re-opened: the resolver's choice per stem is unchanged.

## Measured

Derived from data, the live tree's stores, 2026-11-18. The vintage timeline above is from the two vintage logs. The
scan of every `_ohlcv` file for non-day dates or a `None` or empty adjusted close found none, and none carries a
NaN. The real leg was run on the live cache and registry, read-only, with copies only into a temp folder:

| | verdict | registry rows | kept stems | moved | seconds |
|---|---|---|---|---|---|
| HEAD (c74253b5 era code) | PASS | 49 | 394 | n/a | 40.5 |
| this build, first cut (raw file copies) | PASS | 49 | 394 | 0 | 69.8 |
| this build, as committed (copies through `market_data.read_pair`) | PASS | 49 | 394 | 0 | 54.8 |

The committed build read 869 candidate pairs, all of them ordinary: 864 `AGREE`, where the sidecar's
`content_digest` is the digest of the text read, and 5 `NO_DIGEST`, sidecars written before F29. None was a mismatch,
so `read_pair` wrote no publish event.

The whole gate, run with `tools/worktree.py gate --path C:/dev/AdaptiveApex/wt-A7` on this tree's working state, read
GREEN: rc 0 in 113.7 s, J1-J8 0 fails on seeds 11, 7 and 20261017, and `J8 PASS []`. The nightly promotions read it
GREEN in 74.9 s (2026-11-10) and 69.9 s (2026-11-11, `data/governance/promotion_runs/`), so it costs about 40 s more,
inside CL-562's 7230 s budget.

## Simulation

None owed. No figure, threshold or policy moves. The plants are the proof:
- `test_cl631_plant_a_daily_write_between_census_and_read_is_not_a_j8_fail` is RED on HEAD,
  `[('kept_on_ohlcv', 'BBB_US')]`.
- `test_cl631_plant_a_nan_bar_on_a_tie_reads_identical` is RED on HEAD, `[('kept_on_ohlcv', 'AAA_US')]`.
- `test_cl631_twin_no_write_between_reads_every_tie_identical` is GREEN on HEAD and after.

All three are GREEN after the build.

## Break-test

- **Reused holdout, hindsight labels, small N, uncounted trials:** n/a. Nothing is fitted.
- **Cost differences:** n/a.
- **A settled ruling it re-opens:** none. CL-279 option a and J8's text stand.
- **An existing module it duplicates:** I ran `tools/capability_inventory.py --check snapshot` (97 modules) and
  `--check "cache snapshot"` (none). `governance/evidence_snapshot.py` is a git-side record of live store paths for
  addenda; `governance/gate_copy.py` snapshots a tree's working state as a commit. Neither is a read view of the cache.
  **The break-test found one module the first cut duplicated:** `market_data.read_pair` (CL-359), the cache's own
  joint read of one CSV and its sidecar. The first cut copied the files with plain reads, which could tear a pair
  mid-publish and miss a committed pending publish. The committed build copies through `read_pair` and only composes
  its pairs into one per-stem view, which nothing existing does.
- **Can a real defect hide?** A true reader divergence still fails, because both readers read the same snapshot. The
  NaN plant shows the digest compares bytes, not `==`.

## What the mechanism does that the check does not require (R3)

- Every J8 comparison is made on one per-stem snapshot, so any J8 FAIL is about the readers.
- The leg names each file it judged, in `bytes`, per registry row and kept stem. It uses the digest the vintage log
  records, so a judged file can be matched to its fetch, together with the pair state `read_pair` read.
- It names every stem a writer moved mid-run, in `moved_during_read`.
- On a FAIL it keeps the snapshot it judged (`snapshot_kept`), so the next failure is reproducible from its own
  bytes, which CL-631 never was.
- `measure_cl279_before_after.census` takes the cache it is asked about. Before, it always read its own tree's, which
  is wrong for any caller passing another cache.

**Agreement:** the stores (the vintage timeline), the code (a census then later reads, no shared view) and the
research (read skew under concurrent writers) agree on cause (a) and on the remedy. They disagree only with the
vault's CL-259 premise that nothing refreshes `_ohlcv`, which is stale since 2026-10-19 and grounds no ruling this
build touches. The honest limit: the 11-10 bytes are gone, so (b) is excluded by the scan and the unchanged pre-2026
block digests, not by re-reading the exact failing bytes.

## Learn (drill step 23)

My own 2026-11-16 note skipped part of R4 step 1. It read the loop's event stores and concluded that (b) was
*"not testable, because those bytes were overwritten"*. The cache's vintage logs, `data/cache/vintages/<file>.jsonl`,
were there all along: one row per fetch, with digest, last bar and observation time. They gave the timeline that
locates the cause, without the bytes. A cache-file question routes to the vintage log before it is called
unreproducible.
