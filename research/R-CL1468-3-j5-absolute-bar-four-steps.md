# R-CL1468-3 — J5 re-based on the saving speed the estate needs (four steps)

F118 / CL-1468, session A4, worktree wt-A4, 2026-12-23. Four steps because the bar it proposes is Hussain's to rule
(a §46.3 matter: J5's bar). The ruling it carries out: R-CL1468-2, RULED by Hussain 2026-12-23, ledger addendum 1973
(e01aabc9; vault e7c9b951): neither O1 nor O3. His words, via amos-assistant: *"we dont necessarily need to save 10x
more than th plain way we just have to find the right speed of saving which works for our estat and benchmark it to
that"*, then "yes" to: (1) an ABSOLUTE J5 bar from what the estate needs, measured on the busy machine (nothing
deferred; the newest price readable within a bound derived from the loops' own bar and read cadence, plus a margin);
(2) a lighter RELATIVE margin over the plain way, kept only to catch the fix being undone, set from busy-machine
readings; (3) A4 measures, proposes the number, and tests that it catches a broken fix (e.g. the in_place plant) and
stays quiet on a normal busy night. J5 and its gate (`scripts/mc_cl351_cache_pair_journal.py`) are UNCHANGED until he
rules the number (R3).

**Four-step: step 1 of 4**

## 1. Step 1 — what the estate needs, read from the code (each figure with its file and its own provenance)

### 1.1 What J5 measures today

- The bar, `scripts/mc_cl351_cache_pair_journal.py:42`: *"J5 SHARED: at least 10x the build's publishes land, and none
  defers."* Line 200: `inv["J5"] = res["shared"]["deferred"] == 0 and res["shared"]["publishes"] >= 10 * max(1, b["publishes"])`.
- SHARED arm (`arm_shared`, lines 101-137): one writer thread, no sleep, each turn `pair_lock(p)` then
  `D.write_texts(((p, body(k)), (side, "{}")), if_refused="defer")` of a 120,000-row CSV; three reader threads read it
  through `D.open_shared`. A PUBLISH is one finished `write_texts`; a DEFERRED is one that returned `D.DEFERRED` (a
  refused rename left pending). Each arm runs `secs` = 15.0 s (line 178, `--secs` default line 218).
- The plain way ("b"): `kill_trial.arm_contend_journal(d, secs, "defer")` (`adaptive_apex/runtime/kill_trial.py`
  353-441): the same writer with 3 plain `open()` readers outside the lock and 2 door readers inside it.
- The broken fix: the same arm with `mode="in_place"` (`if_refused="in_place"`, the R-F98-2 fallback), counted as
  `fell_back`; it feeds J4 today, not J5.
- The production path exercised: `market_data._publish` (`adaptive_apex/data_vendors/market_data.py:716`),
  `write_texts(..., if_refused="defer")` at 785-788, `recover_pending()` at 798. Its docstring (744-746): the old
  fallback was reached when a reader *"held the CSV past ~311 ms — and one plain read of the largest cache file holds
  it 443 ms, measured."*

### 1.2 How often the estate writes the cache (the need on the write side)

One `_publish` per vendor fetch (`get_daily` 1256, `get_daily_ohlcv` 1322, intraday 1496, `get_bars` 1632, companion
451), one series pair per call. The writers: the creation loop refreshes a cell at most once per hourly sweep and only
once the day has rolled (`scripts/loop_background.py:6072`, sleep 3600 at :6440); cross-asset writes one
`get_daily(..., refresh=True)` per roster name on a new FRED day (`cross_asset_panel.py:604-652`); the tester asks once
per (symbol, interval) per hourly cycle after a bar closes (`bar_refresh.py:54-57`); the regime deflator once per UTC
day. **So the estate's need is about one publish per series per day, hourly at most**, never back-to-back.

### 1.3 How fresh a reader needs the newest price (the need on the read side)

| Reader | Read cadence (file) | Freshness bar (file, its stated provenance) |
|---|---|---|
| Creation loop | hourly sweep (`loop_background.py:6440`) | `STALE_MAX_AGE_DAYS` = 30 (`prospecting/sentinel.py:111`, grade D, measured 2026-09-09) |
| Regime loop | 60 s, but on the venue ticker; the cache once per UTC day (`regime_loop.py:154, 289-296, 345-347`) | `DEFLATOR_MAX_AGE_DAYS` = 5 (`:163`, chosen a priori) |
| Cross-asset loop | 900 s (`cross_asset_loop.py:203`) | none found; stops at FRED's newest day (`cross_asset_panel.py:635`) |
| Paper tester | 3600 s default (`loop_tester.py:522`) | `STALE_AFTER_DAYS` crypto 3, default 5 (`testing/forward_exposure.py:99`, chosen a priori) |
| Watcher | hourly | `FRESHNESS_MAX_AGE_DAYS` crypto 3, fx 5, equity 8 (`health/watcher.py:84`, derived from data plus 2 days a priori) |
| Aux feeds | retry 6 h | `STALE_AFTER_DAYS` = 1 (`data_vendors/aux_feeds.py:89-90`, no provenance at the site) |

**The tightest read cadence on the cache is the cross-asset loop's 900 s**; every freshness bar is in DAYS. So a
publish that lands within one 900 s poll meets every reader; the bound the ruling asks for (newest price readable
within the loops' own bar and cadence, plus a margin) is set by 900 s, not by the 15 s back-to-back rate J5 counts.

### 1.4 What this means for the bar (to be measured in step 1b, not decided here)

J5's current figure (10x the plain way's publishes in 15 s) measures throughput far beyond any need in 1.2-1.3. An
absolute bar built from the need reads LATENCY and LOSS, not throughput: (i) no publish deferred, and (ii) the slowest
publish on a busy machine lands well within 900 s with margin. Step 1b measures, on the busy machine, the SHARED arm's
per-publish latency distribution (max and high quantiles) and publishes per 15 s, the plain way's, and the in_place
plant's, from the gate's existing arms, without changing the gate. Round 2's busy-machine controls of R-CL1468-2
(`research/cl1468/census_window_r2_2026-12-23.jsonl`, 30 pairs) are the first readings of the relative ratio on a busy
night (geomean 10.23, 66.7% of pairs at or above 10x), so a relative margin well under 10x stays quiet on a normal
busy night by that record.

**Owed next (step 1b):** a measuring script under `research/cl1468/` that runs the gate's own SHARED, plain and
in_place arms on the live busy machine for N seeds and records per-publish latency, publishes, deferred and fell_back;
then steps 2 (sources), 3 (options broken, recommendation with the numbers), 4 (pre-registration, gate, run).
