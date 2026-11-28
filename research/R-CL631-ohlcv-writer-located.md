# R-CL631: the `_ohlcv` writer is located; J8's failure is not reproducible from the stores (research, row stays OPEN)

*Session A7, worktree wt-A7, F118-RELEASE-GATE-CLEARING, 2026-11-16. Research only; nothing built.*

## Route

The claim (register row CL-631): `tests/test_cl279_money_path_source.py` J8 failed on 2026-11-11 with
`[('kept_on_ohlcv', 'AMD_US')]`, and the caller that refetched `data/cache/AMD_US_ohlcv.csv` *"is not located"*.
R4 step 5, the stores that record what happened, answered the second half. `data/aux/attempts.jsonl` and
`data/loop_state/bg_events.jsonl` in the live tree show the creation loop's `sweep_start` at 2026-11-16T01:10:56Z,
followed by the aux feeds. `AMD_US_ohlcv.csv` and its sidecar have mtime 01:12:01Z the same night (fetched_on
2026-11-16, last 2026-11-13).

## The writer

`adaptive_apex/data_vendors/aux_feeds.py` `produce_own_volume`, quoted: *"Refresh every stale `{sym}_ohlcv.csv`
companion in the data cache — the own-volume feed volume_spike reads"*. It runs from the sweep-start aux producers
and has existed since 2c2c6f8e (2026-10-19, F14 / addendum 800). So `_ohlcv` files ARE refreshed routinely, by
design. **Finding for the record:** the CL-259 premise that nothing refreshes `_ohlcv` files has not held since
2026-10-19. The money-path source order that CL-279 built on that premise should be re-read by its owner. That is
information only and re-opens no ruling.

## Differential (J8's failure)

(a) A race: the census (`measure_cl279_before_after.census`) and the two readers read the cache at different
instants while `produce_own_volume` rewrites a stem. Plausible, because the writer runs nightly in the live tree a
promotion's live lane reaches through its junctions, but NOT confirmed.
(b) A true divergence between the old loader and `held_book` on the 2026-11-10 bytes: not testable, because those
bytes were overwritten on 2026-11-16.
Measured today: the test PASSES in the live tree (1 passed, 37 s).

## Gap

Unconfirmed. R4 clause (b) applies: the steps returning nothing is a defect claim SURVIVING, not one answered. The
candidate repair, if (a) holds, is for J8 to read one snapshot of the stems it compares, copied at one instant.

## Classification / Pre-mortem / Reconciliation

Eng, no ruling. Pre-mortem: if the race is real, it recurs on any night a promotion overlaps a sweep start. The
code (a routine writer) and the vault (the CL-259 premise) disagree. The cause is a stale document: the premise
predates the writer.

## Graded sources

| Grade | Source | Finding | Bearing |
|---|---|---|---|
| A | Luo, Hariri, Eloussi & Marinov (2014), FSE | Concurrency and shared external state are leading causes of flaky tests | (a) is the shape the literature names |
| A (the other way) | the same paper | Many flaky tests are not reproducible after the fact, and fixes made without reproduction are often wrong | Hence no fix is built here |

**Agreement:** the stores and the code agree on the writer. Nothing agrees on J8's cause. The row stays OPEN and
measured, and the next live-lane failure should keep the cache bytes.
