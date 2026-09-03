# legacy/ — reviewed-stale files, moved not deleted (2026-09-03)

Distinct from `legend/` (archived, verified dead, NEVER touched — the
standing rule): this folder holds files REVIEWED THIS SESSION and moved
out of live paths because they were the stale-named traps that produced
false "not running" reads (ledger addendum 190). Each row records the
review; nothing here is imported, read, or written by any current module
(verified by repo-wide grep at move time, addendum 191).

| file | last write | consumers at review | why stale |
|---|---|---|---|
| data_root/paper_samples.json | 2026-03-21 | 0 | empty `{}`; pre-tester-era paper artifact — THE file that produced the "paper trading not running" misread |
| data_root/state.json | 2026-04-18 | 0 (exact-name) | empty open-positions stub from the April live-bot era |
| data_root/BTCUSDT03.csv | 2026-04-28 | 0 | pre-addendum-132 price file (disk price data retired; data/cache/ is the only cache) |
| data_root/April_kraken.csv | 2026-04-28 | 0 | same ruling |
| data_root/market_events_2026-04-1*.jsonl (3) | April | 0 | one-off April event captures, never consumed |

REVIEWED AND DELIBERATELY KEPT IN PLACE (not moved), with reasons:
live_state.json (the live-state store's CURRENT contract, tested);
kill_switch.json (live, consumed); conviction_register.json (3 consumers);
bars.csv (10 consumers — fixtures); btc_1m_march.csv and
BTCUSDT_1d_full.csv with their provenance sidecars (7 consumers each,
deliberately curated under addendum 132's provenance rule).

## Second sweep, same day — one-shot scripts and superseded runners (28 more)

`apex_root_runners/` (6, all zero-consumer): consolidate_binance_daily,
convert_binance_csv (one-off data conversions, pre-addendum-132);
run_kraken_sync_order / _simulated / _validate_order (April order-path
validators, superseded by the live adapters and the probe);
run_paper_live_report (report one-off, era of the moved paper stubs).

`one_shot_scripts/` (22, all zero-consumer, every job's RESULT already
in the ledger or the data stores): the 2026-08-25 library repair batch
(apply_screening_outcome, audit_instrument_assignment, fix_* x3,
retract_misfamilied, unblock_wrongly_blocked, report_library_state,
specify_sample, backtest_breadth_family); the 2026-08-27 backfills
(backfill_trial_registry — the KC4 pool's retrospective rows exist;
consolidate_post_test); the 2026-08-28 one-off batch drivers superseded
by the continuous daemon (loop_bh_batch, loop_faber200_extended,
loop_judgment_batch, loop_ku_btc50, loop_repilot, loop_second_try);
phase6_pipeline_check and measure_regime_lag_dial (one-off checks,
recorded); eodhd_infra_validation and kraken_cost_measurement_redo (July
measurements — the cost measurement IS registry schedule v2).

KEPT deliberately despite zero static consumers: every standing loop and
current entry point (loop_background/tester/fabric, run_prospecting,
t0/t1/t2 runners, crypto_probe_run, run_execution_probe), all fetchers
and screens (re-runnable capabilities), the recent sims
(probe_intraday_50, sim_envelope_*, regime_estimator_accuracy — recent
evidence generators), calibration_run, capture_venue_telemetry,
run_decay_monitor — an entry point's consumer count is always zero and
says nothing about life.
