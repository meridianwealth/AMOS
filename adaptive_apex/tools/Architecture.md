# Adaptive Apex OneClick — Architecture & Go-Live Troubleshooting Notes

This document is a living guide to the codebase.  
We add files as we encounter them during troubleshooting and go-live preparation.

## How to use this doc
For each file/module we capture:
- Purpose (what it’s responsible for)
- Inputs (configs/env/files it needs)
- Outputs (artifacts/logs/files it produces)
- Failure modes (common errors + fixes)
- Go-live relevance (does it block paper/live?)

---

# 1 Entry Points

## 1.1 `adaptive_apex/run_oneclick_program.py`

### Purpose
Main program entry point for the “One-Click” execution pipeline.  
It loads system configuration, runs the testing program sequence (doctor → synthetic generation → validations → proof bundle), and writes artifacts that summarize the run.

### Inputs
- `config/system.yaml` (core settings and gates)
- Any additional YAMLs referenced by the config layer (e.g. allowlists, catalogs)
- Project directories defined in `system.yaml.paths`:
  - `artifacts/`, `logs/`, `data/`, `secrets/`
- Environment / secrets (depending on connections used):
  - IBKR is required for go-live in multi-asset mode (`connections.ibkr.mode: required_for_go_live`)
  - Crypto connections may be optional (`kraken`, `coinbase`)

### Outputs (observed)
- `artifacts/system_doctor.json`
  - Confirms system readiness and config integrity checks.
- `artifacts/synthetic_summary.json`
  - Summary of synthetic market generation and synthetic execution stress.
- `artifacts/proof_bundle.json`
  - Evidence pack proving replay correctness, OOS split structure, labeling completeness, etc.
- Console summary example:
  - `status: INSUFFICIENT_DATA` means system refuses to proceed without enough paper samples.

### Key runtime behaviors
- “Fail-closed” philosophy:
  - The system should default to NO_TRADE until healthy.
- Uses gates and constraints from `config/system.yaml` to decide GO/NO-GO.

### Common failure modes & fixes
1) `FileNotFoundError: config/system.yaml`
- Cause: relative paths resolved from the working directory.
- Fix: run from project root or resolve config paths using `Path(__file__)` in `config.py`.

2) `ModuleNotFoundError: No module named 'adaptive_apex'`
- Cause: running file directly without project root on `PYTHONPATH`.
- Fix: run as module from project root:
  - `python -m adaptive_apex.run_oneclick_program`
  - Ensure `adaptive_apex/__init__.py` exists.

3) `INSUFFICIENT_DATA`
- Cause: paper calibration requires minimum paper days & paper sample metrics.
- Fix: run paper mode long enough to populate expected samples (e.g. `data/paper_samples.json`) and generate calibration artifact.

### Go-live relevance
High. This file orchestrates the full run sequence and produces the evidence artifacts used to justify safety decisions.  
It’s the primary “run the system” entry point for paper readiness and final go-live gating.

---

## Simulation / Synthetic Data

### `synth.market.py`

**Purpose**
Generates synthetic market data (5-minute OHLCV bars) across multiple asset classes using regime-driven drift/volatility. Output is written as JSONL files per symbol plus a manifest file.

**Reads from config**
- `system.yaml -> synthetic_market_model`
  - `symbols` (CRYPTO/EQUITY/FX/COMMODITY lists)
  - `days_generate`
  - `regimes`
  - `volatility`, `drift`, `entropy_by_regime`
  - `spread_bps_base`

**Key behavior**
- Generates a day-by-day regime schedule using `_block_schedule()` (deterministic seeds).
- Generates 288 bars/day (5m interval) for each symbol.
- Produces simplified OHLCV, price, volume, spread_bps, regime, entropy.
- Writes one `.jsonl` file per symbol into `data/markets/`.
- Writes `data/markets/MANIFEST.json` listing files and row counts.

**Outputs**
- `data/markets/<ASSETCLASS>_<SYMBOL>.jsonl`
- `data/markets/MANIFEST.json`

**Go-live relevance**
Used for simulation/testing only. Helps validate gates, labeling logic, walk-forward splits, and shadow variants when real paper/live data is unavailable.

## `adaptive_apex/tools/labeling.py`

**Purpose**
Adds synthetic execution labels to market bars / simulated trades, including fill probability and net-after-costs performance. This supports validation steps like `fill_labeling_validation` and `net_after_costs_validation`, and feeds downstream OOS + shadow evaluation.

**Key outputs (conceptual)**
- `would_fill` (0/1)
- `fill_ratio` (partial vs full fill)
- `spread_bps`, `fees_bps`, `slippage_bps`, `total_cost_bps`
- `net_after_costs_*` (bps / pct / gbp / R)

**Config dependencies**
- `system.yaml -> synthetic_execution_model.*`
- `system.yaml -> gates.label_integrity.*`
- Stress controls: `synthetic_execution_model.stress.*`

**Go-live relevance**
Simulation-only, but it strongly influences synthetic metrics (fill-fail rate, cost assumptions, net results). If synthetic gates are close to failing, this file is a likely tuning point.



<!-- # 2) Configuration Layer

## 2.1 `adaptive_apex/config.py`

### Purpose
Config loading + config integrity locking.
Provides helpers like:
- `load_yaml(path)` — load YAML files
- `config_hash(config_dir)` — fingerprint config files
- `write_lock(cfg, config_dir)` — writes lock indicating config state

### Inputs
- YAML files in `config/` (e.g. `system.yaml`)
- Config directory path used for hashing/locking

### Outputs
- A config lock file (created during run) to prevent drift during execution.
- A config hash recorded in doctor artifacts (e.g. `system_doctor.json: config_hash`)

### Common failure modes & fixes
1) `FileNotFoundError: config\\system.yaml` during hashing
- Cause: hashing/locking still uses relative paths.
- Fix: resolve config directory relative to project root using:
  - `BASE_DIR = Path(__file__).resolve().parent.parent`
  - then `BASE_DIR / "config"`

### Go-live relevance
High. If config hashing/locking breaks, runs are not reproducible and safety auditing is weakened.

---

# 3) Core System Configuration

## 3.1 `config/system.yaml`

### Purpose
Single source of truth for:
- Constraints (spot-only, no leverage, allowlist-only, etc.)
- Testing program sequence (doctor → synthetic → replay → OOS → shadow tournament → proof bundle)
- Gates (data integrity, execution quality, replay integrity, overfit risk, OOS integrity)
- Risk controls (drawdown soft/hard, per-trade risk caps, notional caps)
- Self-healing and fail-closed behaviors
- Paper calibration requirements + go-live gate thresholds

### Go-live gate (key section)
`paper_calibration.go_live_gate`:
- `min_paper_days: 3`
- `max_fill_fail_rate: 0.08`
- `max_p99_slippage_bps: 30.0`
- `max_p99_latency_ms: 2000`

If these metrics can’t be computed from paper samples, the system returns:
- `INSUFFICIENT_DATA` (safe outcome)

### Go-live relevance
Critical. Changing this file changes system behavior, risk tolerance, and gating rules.

---

# 4) Evidence Artifacts (Generated Outputs)

## 4.1 `artifacts/system_doctor.json`
### Purpose
Pre-flight checklist: verifies directories, config lock, constraints, gates, models, and program load.

### What “ok: true” means
System is structurally ready to run (not necessarily safe to trade live).

---

## 4.2 `artifacts/proof_bundle.json`
### Purpose
Evidence pack for correctness and robustness checks:
- Replay integrity (`mismatches: 0`)
- Label availability (`would_fill`, `net_after_costs`)
- Stress assumptions (`active_multiplier`)
- OOS walk-forward structure (`purged_walkforward`, splits)
- Shadow variants leaderboard (eligible or not)

### Interpreting `go_no_go`
Example:
- `GO_TO_API_CONNECT_ONLY_IF_REPLAY_OK_AND_OOS_SPLITS_EXIST`
Meaning: it only proceeds further if core structural checks pass.

---

## 4.3 `artifacts/paper_calibration.json` (expected)
### Purpose
Summarizes paper execution quality metrics and can update gating targets.

### Expected metrics windows
- Slippage bps percentiles (p50/p90/p99)
- Fill fail rate
- Partial fill rate
- Latency percentiles

If missing/empty, you won’t pass go-live gating.

--- -->
