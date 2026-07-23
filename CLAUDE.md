# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this project is

Adaptive Apex is a modular, event-driven crypto trading system. The single objective is **profitability after measured transaction cost, on a risk-adjusted basis, versus buy-and-hold of the same asset.** Net-positive-after-cost is necessary but *not* sufficient — a strategy that makes money but loses to simply holding the asset (on return-per-max-drawdown) is a failure. Spot-only, long-only, no leverage, no shorting (Sharia constraint).

`Instructions.md` is the operating brief and the source of truth for strategy/economics judgment. Read it before evaluating, approving, or implementing any trading logic. `STRATEGY_HISTORY.md` is the running ledger of strategies tried and killed (v1, v2, v3 all killed) — it must be updated with measured numbers whenever a strategy is killed.

## Commands

There is no build step. Python package, run as modules from the repo root.

```bash
pip install -r requirements.txt          # pyyaml, streamlit, pandas, numpy, requests, reportlab

# Strategy backtest / measurement (the primary research tool):
python -m adaptive_apex.run_strategy_tester --csv data/April_kraken.csv --mode both
python -m adaptive_apex.run_replay --csv data/btc_1m_march.csv
python -m adaptive_apex.run_parameter_sweep            # T2 sweeper
python -m adaptive_apex.run_oneclick_program --days 30 # synthetic end-to-end proof bundle

# Live / paper bots (live disabled by default in config/system.yaml):
python -m adaptive_apex.run_paper_bot
python -m adaptive_apex.run_live_bot
python -m adaptive_apex.run_live_guard

# Streamlit console:
python apex_up.py    # launches adaptive_apex/console/app.py

# Tests (pytest, no config file — discovery from repo root):
python -m pytest
python -m pytest tests/test_t1_strategy_tester.py            # single file
python -m pytest tests/test_t1_strategy_tester.py::test_name # single test
```

Note: tests live in **two** locations — `tests/` and `adaptive_apex/tests/` (partially overlapping). Run `python -m pytest` from the repo root to pick up both.

## Architecture — Brain vs Muscle

The hard architectural boundary is between **Brain** (decides *what* the edge is) and **Muscle** (the deterministic runtime that *executes*). Keep strategy logic out of Muscle.

- **Muscle owns:** execution, pricing, slippage, spread, fees, risk gates, compliance, lifecycle, evidence recording. Lives in `runtime/`, `execution/`, `connectors/`, `compliance/`.
- **Brain owns:** signal quality, edge calibration, regime analysis, strategy evaluation, attribution. Lives in `alpha/`, `research/`, `strategy_testing/`. (A larger `brain/` tree in `File Architecture.txt` is *planned, not built* — don't assume it exists.)

### The pre-trade pipeline

`runtime/pipeline.py` (`RuntimePipeline`) is the authoritative pre-trade orchestrator. Every market event flows through, in order:

**compliance (Sharia) → features → alpha forecast → cost model → economics gate → kernel approval → intent**

The same pipeline backs replay, the strategy tester, and the live/paper bots — this is what keeps measurement and live trading consistent. The pipeline does *not* own execution, portfolio, lifecycle, or attribution.

### Strategies (alpha models)

A strategy is a `BaseAlphaModel` subclass (`alpha/base.py`) implementing `forecast(features) -> AlphaForecast`. Register it by adding one line to `alpha/registry.py`; select the active one via `strategy.active` in `config/system.yaml`. Existing: `trend_breakout_v1`, `mean_reversion_v2` (both killed as strategies, kept as code).

**A strategy is defined once and consumed by the tester and the live pipeline — never re-implement strategy logic in a throwaway script or inside the tester.** Doing so is the "calibration drift bug" that the registry exists to prevent. (The `throwaway_*.py` files in the repo root are exactly the anti-pattern; treat them as scratch, not as the source of truth.)

### Economics gate — the cost discipline

`runtime/economics.py` + `execution/cost_model.py` enforce that no trade is valid unless it clears the gates in `config/system.yaml` under `gates.economics`:
- `round_trip_cost_bps: 80.0` — **measured** (40 bps/side Kraken taker, 2026-05-31), not assumed. **Do not lower this without a real measured fill.** The earlier 32 bps was a wrong assumption that flattered dead strategies.
- `min_edge_to_cost: 3.5` (after a `0.25` realization haircut), `min_net_edge_bps: 25.0`, `require_long_direction: true`.

## Working rules specific to this repo

- **Measure the right thing.** Entry/exit strategies are judged trade-by-trade (expectancy, win rate, profit factor). Allocation strategies (long/cash regime rules) are judged on the **equity curve** (return-per-max-drawdown) vs buy-and-hold. Use the matching tool.
- **Pre-registration discipline.** Strategy parameters and kill criteria are committed *before* touching clean validation data (see the Phase-0 doc format in `STRATEGY_HISTORY.md`). No in-sample optimisation; any asset used to form a hypothesis is contaminated and is generator-only (e.g. BTC is generator-only for the SMA-50 work — validate on ETH/others).
- **Version strategy files, don't overwrite.** `forecast_v2.py`, not editing `forecast.py` in place.
- **Replay and paper must stay deterministic.**
- **Roles:** judgment work (strategy logic, the tester's measurement definitions, kill criteria) is human-reviewed (owner: Meridian). Specified, verifiable plumbing can be implemented autonomously. Mechanism/counterparty claims for a strategy are *not* Claude's to originate — that was the documented v2 mistake.

## Config & secrets

- `config/system.yaml` — all gates, thresholds, active strategy, broker, risk limits. Loaded via `config/config_loader.py` (`load_config`) or `adaptive_apex/config.py` (`load_yaml`).
- Secrets come from `.env` / env vars (`KRAKEN_API_KEY`, `KRAKEN_API_SECRET`). `.env`, `secrets/`, and `*credentials*` are gitignored.
- Market data: `data/markets/*.jsonl` and CSVs in `data/`. Run artifacts (trades, decisions, evidence, pnl reports) are written under `artifacts/`.
