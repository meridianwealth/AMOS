# Adaptive Apex — LLM Navigation Guide

> Read this before touching anything. It defines which code is live, which is
> archived, and the rules that protect measurement integrity.
> Last verified against the repo: 2026-07-23 (import-graph + quarantine audit).

## What this system is

A modular, **Sharia-screened** (spot-only, long-only, no leverage, no margin,
no interest) algorithmic crypto trading system. *Screened*, not *compliant*:
instruments are evaluated against a named, versioned, sourced methodology and
recorded in the eligibility registry, which engineering can do. **Compliant**
would mean an appointed Sharia authority had reviewed these specific
instruments and ruled on them, and none has — `ruling_authority` is empty on
every record. See ARCH-06's ratified screened/compliant claim split
(2026-07-30) and `adaptive_apex/compliance/g1_cert.py`. BTC-USD on Kraken is the only
validated venue. The project's success criterion is a **validated edge net of
real costs** — not shipped features. Strategies tested so far: v1, v2, v3 —
**all killed**. Validated edges: **zero**. Treat any code path or document
implying a working strategy as wrong.

## Ground-truth numbers (do not regress these)

| Fact | Value | Provenance |
|---|---|---|
| Round-trip cost (taker) | **~80 bps** (all-in ~85–95) | Measured on real Kraken fills, 2026-05-31 |
| Kraken taker fee | 40 bps per side | Same measurement |
| Viable-strategy gross bar | ~130–160 bps | 80–90 bps cost + safety margin |
| Maker cost (~62 bps) | **UNVALIDATED** | Never measured with a real limit fill — do not assume |
| The old 20–32 bps assumption | **KILLED** | Must never re-enter any code, config, doc, or prompt |

Canonical cost source: `config/system.yaml` (`round_trip_cost_bps: 80.0`).
KNOWN OPEN BUG: the runtime `execution/cost_model.py` venue table still quotes
a stale ~26 bps (coinbase / maker_like) — the economics gate's 3.5× threshold
currently masks it. Do not trust runtime `CostEstimate` output until fixed;
never "fix" a failing trade by lowering cost inputs.

## Repo zones

```
adaptive_apex/   LIVE package. Everything here is current and in use.
tests/           CANONICAL test suite (root-level). 82 tests. Run: python -m pytest tests/ -q
legend/          ARCHIVE. Dead code, old docs, synthetic data. See rule below.
config/          system.yaml is the canonical runtime config.
data/            Market data + runtime state. data/markets/real/ and
                 data/markets/regime/ are CANONICAL research datasets.
artifacts/       Append-only evidence/decision logs. NEVER delete or rewrite.
throwaway_*.py   Root-level disposable exercise scripts. Not part of the system.
STRATEGY_HISTORY.md   The authoritative record of every strategy tested,
                      killed, and why. Read it before proposing any strategy work.
```

### THE LEGEND RULE

Everything under `legend/` is archived: verified dead by import-graph analysis
and by running the full test suite + all runners with the folder removed.

- **Never** import from, modify, extend, or create files under `legend/`.
- **Never** use legend code as a reference for how the live system works —
  it describes an abandoned design era (the Dec-2025 "one-click" scaffold:
  IBKR, Streamlit console, synthetic markets, EQS/PwC machinery).
- If a component seems missing from the live tree, the answer is to raise it —
  not to resurrect it from `legend/`.

## The live import chain

```
run_paper_bot / run_paper_live_loop
  → runtime/paper_bot.py (PaperBot)
    → runtime/pipeline.py (RuntimePipeline)
      → compliance/sharia.py         Sharia gate (hard block)
      → features/engine.py           feature enrichment
      → alpha/registry.py            strategy selection (config-driven)
          alpha/trend_breakout_v1.py   (KILLED — kept as baseline)
                                       MEASURED NULL RESULT annotated
                                       2026-08-13: SOURCED at commit 87724ee
                                       (2026-05-22) — 255 entries, +5.12 bps
                                       net, realization ~0.28. Non-fabricating
                                       calibration path (two real series, no
                                       cross-assignment). Recorded as a commit
                                       message, not a ledger entry.
                                       R-BV-1 per D-1: REPLAY results INVALID;
                                       the 2026-05-22 calibration run is not,
                                       so the v1 kill is well-supported.
          alpha/mean_reversion_v2.py   (KILLED)
          alpha/ema_regime_v3.py       (KILLED — recorded per history)
      → execution/cost_model.py      cost estimate (see open bug above)
      → runtime/economics.py         edge-vs-cost gate (3.5× after 0.25 haircut)
      → runtime/kernel.py            final decision (frozen dataclasses)
    → runtime/trade_lifecycle.py / trade_recorder.py / paper_portfolio.py

live path:   run_live_bot → runtime/live_bot.py → execution/live_factory.py
             → execution/live_kraken_adapter.py (validate_only default,
             BTC-USD allowlist, 0.001 BTC quantity cap)
market data: connectors/kraken_adapter.py (public endpoints, credential-free
             for OHLC; env vars KRAKEN_API_KEY / KRAKEN_API_SECRET for private)
research:    research/run_calibration.py (ROUND_TRIP_COST_BPS = 80),
             strategy_testing/t1_strategy_tester.py, run_strategy_tester.py
paper-live:  runtime/paper_live_runner.py (pins Kraken taker 40 bps/side into
             every event; one evaluation per UTC day)
```

## Entry points

| Command | Purpose |
|---|---|
| `python -m pytest tests/ -q` | Full test suite (canonical) |
| `python -m adaptive_apex.run_paper_bot` | Deterministic 3-event smoke test (expected: 3× NO_TRADE, REALISTIC_EDGE_TO_COST_TOO_LOW) |
| `python -m adaptive_apex.run_paper_live_loop` | Paper trading on live Kraken data (no real orders) |
| `python -m adaptive_apex.run_strategy_tester --csv <paths>` | Backtest a registered strategy on CSV bars |
| `python -m adaptive_apex.run_live_bot` | LIVE trading. Do not run or modify without explicit operator instruction. |

## Rules for agents working in this repo

1. **Pre-registration discipline.** Mechanism, named counterparty, and kill
   thresholds are committed BEFORE any testing. Never revise a hypothesis to
   fit results. Never originate a strategy hypothesis on the operator's behalf.
2. **No fabricated numbers.** Empty scoring columns and empty result logs are
   intentional. Never fill in scores, verdicts, or performance data that were
   not produced by real runs.
3. **Version, don't overwrite.** New strategy = new file (`*_v4.py`), never an
   edit to a killed strategy's file. Killed strategies stay in the tree as
   recorded baselines.
4. **Append-only evidence.** `artifacts/` logs and `STRATEGY_HISTORY.md`
   entries are never deleted or rewritten — only appended and corrected in
   place with the correction noted.
5. **Data protocol.** BTC data is CONTAMINATED (used for eyeballing/generation)
   — generator-only. ETH daily is the CLEAN VALIDATOR reserved for v4 after
   Phase 0 freeze. Do not run anything against ETH data without explicit
   operator instruction; doing so destroys its out-of-sample status.
6. **Evidence quarantine.** Any paper/live decision produced while a known cost
   bug is active is plumbing proof only — it must not enter edge evidence.
7. **Safety defaults fail closed.** Missing config for a safety parameter
   (warmup bars, cost, caps) must default to the strict value or refuse to
   start — never to zero/permissive.
8. **Brain/Muscle separation.** Strategy logic never goes in `execution/`,
   `broker/`/connectors, runtime lifecycle, or `portfolio/`. Analysis/learning
   components belong under the planned `adaptive_apex/brain/`.
9. **Credentials.** Never print, log, echo, or commit any part of an API key —
   not even a prefix. `.env` and `secrets/` are gitignored; keep it that way.

## Known open issues (as of 2026-07-23)

- `execution/cost_model.py`: stale ~26 bps venue row (see Ground-truth table).
- Issue #19: `system.yaml` uses `*_env_var` pointer keys; `live_factory.py`
  expects literal values; no resolver. Live startup crashes (fail-closed).
- Issue #20: `live_factory.py` prints first 4 chars of API key/secret. Remove.
- `paper_live_runner.py`: (a) a failed dispatch consumes the UTC day —
  `_last_bar_date` set before dispatch; (b) day-dedup not persisted across
  restarts; (c) verify the adapter feeds the last COMPLETED daily bar, not the
  forming candle (backtest/live parity).
- `indicators/indicator_engine.py`: imported by nothing; live path computes
  indicators from fetched history instead. Needs an explicit keep/supersede
  decision — do not silently archive or wire it.

## Where truth lives, in priority order

1. `STRATEGY_HISTORY.md` — what was tested, measured, killed, and learned.
2. `config/system.yaml` — runtime configuration and canonical cost.
3. The code in `adaptive_apex/` — actual behavior beats any document.
4. This file — navigation and rules; if it conflicts with the above, the above
   wins and this file should be updated.

`File Architecture.txt` and `ADAPTIVE APEX COMPONENTS LIST.docx` describe
intended/aspirational architecture, not current reality. Do not treat them as
maps of the live system.
