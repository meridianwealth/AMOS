# S023 (Breadth Advance/Decline — Zweig Breadth Thrust) backtest inputs

Real backtest input data, not a placeholder (contrast with
`data/infra_validation/`, which is deliberately fake data proving the
pipeline plumbing works).

- `isus_daily.csv` — ISUS (iShares MSCI USA Islamic UCITS ETF, LSE, ISIN
  IE00B296QM64) daily OHLCV, 2015-01-02 to 2026-08-04, pulled live from
  EODHD (`/api/eod/ISUS.LSE`). Currency is GBX (pence), not GBP — divide
  by 100 for GBP-per-share (see STRATEGY_HISTORY.md §23/24 for the
  EODHD-currency finding). Use `adjusted_close` for returns, not `close`.

- `sp500_breadth_daily.csv` — daily advance/decline counts, the raw
  ratio, and its 10-day EMA, 2015-01-05 to 2026-08-03, computed from all
  503 tickers in the CURRENT (2026) S&P 500 constituent list (Wikipedia),
  each pulled live from EODHD. **DISCLOSED LIMITATION, carried from this
  session's repeated finding on point-in-time constituents**: this is the
  CURRENT constituent list applied retroactively across the whole window,
  not true point-in-time membership — `point_in_time_constituents` is not
  built anywhere in this codebase (confirmed unavailable from both EODHD
  and IBKR). A survivorship-bias-style approximation, not a measurement
  of what breadth would have looked like against the S&P 500's actual
  historical membership on each date.

- `breadth_build_summary.json` — provenance: 503/503 tickers succeeded,
  zero failures, date range, row count.

Generated 2026-07-31/08-04 for the S023 build (M13). Consumed by
`adaptive_apex/replay/breadth_replay_adapter.py` and
`scripts/s023_backtest.py`.
