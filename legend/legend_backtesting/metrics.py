from __future__ import annotations

import json
from collections import Counter
from pathlib import Path


def load_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []

    rows = []
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            rows.append(json.loads(line))
    return rows


def _safe_float(x, default: float = 0.0) -> float:
    try:
        return float(x)
    except (TypeError, ValueError):
        return default


def summarize_backtest(output_dir: str = "artifacts/paper") -> dict:
    base = Path(output_dir)
    decisions = load_jsonl(base / "decisions.jsonl")
    realized_trades = load_jsonl(base / "realized_trades.jsonl")

    action_counts = Counter()
    block_reason_counts = Counter()
    exit_reason_counts = Counter()

    for row in decisions:
        decision = row.get("decision", {})
        action = decision.get("action", "UNKNOWN")
        action_counts[action] += 1

        for reason in decision.get("reasons", []):
            if reason != "PASS":
                block_reason_counts[reason] += 1

    trade_count = len(realized_trades)
    win_count = 0
    positive_bps_count = 0

    gross_profit = 0.0
    gross_loss = 0.0
    total_realized_pnl_quote = 0.0
    total_realized_pnl_bps = 0.0

    total_expected_net_edge_bps = 0.0
    total_expected_edge_to_cost = 0.0
    total_realistic_net_edge_bps = 0.0
    total_realistic_edge_to_cost = 0.0

    total_realization_gap_bps = 0.0
    total_realistic_gap_bps = 0.0
    total_realized_edge_to_cost = 0.0
    total_expected_capture_ratio = 0.0
    total_realistic_capture_ratio = 0.0

    equity_curve = []
    running_pnl = 0.0
    peak = 0.0
    max_drawdown = 0.0

    for row in realized_trades:
        realized = row.get("realized", {})
        realized_pnl_quote = _safe_float(realized.get("realized_pnl_quote"))
        realized_pnl_bps = _safe_float(realized.get("realized_pnl_bps"))
        expected_net_edge_bps = _safe_float(row.get("expected_net_edge_bps"))
        expected_edge_to_cost = _safe_float(row.get("expected_edge_to_cost"))
        realistic_net_edge_bps = _safe_float(row.get("realistic_net_edge_bps"))
        realistic_edge_to_cost = _safe_float(row.get("realistic_edge_to_cost"))
        expected_cost_bps = _safe_float(row.get("expected_cost_bps"))
        exit_reason = row.get("exit_reason", "UNKNOWN")

        exit_reason_counts[exit_reason] += 1

        total_realized_pnl_quote += realized_pnl_quote
        total_realized_pnl_bps += realized_pnl_bps
        total_expected_net_edge_bps += expected_net_edge_bps
        total_expected_edge_to_cost += expected_edge_to_cost
        total_realistic_net_edge_bps += realistic_net_edge_bps
        total_realistic_edge_to_cost += realistic_edge_to_cost
        total_realization_gap_bps += (realized_pnl_bps - expected_net_edge_bps)
        total_realistic_gap_bps += (realized_pnl_bps - realistic_net_edge_bps)

        if expected_cost_bps > 0.0:
            total_realized_edge_to_cost += (realized_pnl_bps / expected_cost_bps)

        if expected_net_edge_bps > 0.0:
            total_expected_capture_ratio += (realized_pnl_bps / expected_net_edge_bps)

        if realistic_net_edge_bps > 0.0:
            total_realistic_capture_ratio += (realized_pnl_bps / realistic_net_edge_bps)

        if realized_pnl_quote > 0:
            win_count += 1
            gross_profit += realized_pnl_quote
        elif realized_pnl_quote < 0:
            gross_loss += abs(realized_pnl_quote)

        if realized_pnl_bps > 0:
            positive_bps_count += 1

        running_pnl += realized_pnl_quote
        equity_curve.append(running_pnl)

        peak = max(peak, running_pnl)
        drawdown = peak - running_pnl
        max_drawdown = max(max_drawdown, drawdown)

    win_rate = (win_count / trade_count) if trade_count > 0 else 0.0
    positive_bps_rate = (positive_bps_count / trade_count) if trade_count > 0 else 0.0

    avg_realized_pnl_bps = (
        total_realized_pnl_bps / trade_count if trade_count > 0 else 0.0
    )
    avg_expected_net_edge_bps = (
        total_expected_net_edge_bps / trade_count if trade_count > 0 else 0.0
    )
    avg_expected_edge_to_cost = (
        total_expected_edge_to_cost / trade_count if trade_count > 0 else 0.0
    )
    avg_realistic_net_edge_bps = (
        total_realistic_net_edge_bps / trade_count if trade_count > 0 else 0.0
    )
    avg_realistic_edge_to_cost = (
        total_realistic_edge_to_cost / trade_count if trade_count > 0 else 0.0
    )
    avg_realization_gap_bps = (
        total_realization_gap_bps / trade_count if trade_count > 0 else 0.0
    )
    avg_realistic_gap_bps = (
        total_realistic_gap_bps / trade_count if trade_count > 0 else 0.0
    )
    avg_realized_edge_to_cost = (
        total_realized_edge_to_cost / trade_count if trade_count > 0 else 0.0
    )
    avg_expected_capture_ratio = (
        total_expected_capture_ratio / trade_count if trade_count > 0 else 0.0
    )
    avg_realistic_capture_ratio = (
        total_realistic_capture_ratio / trade_count if trade_count > 0 else 0.0
    )
    profit_factor = (gross_profit / gross_loss) if gross_loss > 0 else None

    return {
        "decision_counts": dict(action_counts),
        "block_reason_counts": dict(block_reason_counts),
        "trade_count": trade_count,
        "win_rate_quote": win_rate,
        "positive_realized_bps_rate": positive_bps_rate,
        "total_realized_pnl_quote": total_realized_pnl_quote,
        "avg_realized_pnl_bps": avg_realized_pnl_bps,
        "avg_expected_net_edge_bps": avg_expected_net_edge_bps,
        "avg_expected_edge_to_cost": avg_expected_edge_to_cost,
        "avg_realistic_net_edge_bps": avg_realistic_net_edge_bps,
        "avg_realistic_edge_to_cost": avg_realistic_edge_to_cost,
        "avg_realization_gap_bps": avg_realization_gap_bps,
        "avg_realistic_gap_bps": avg_realistic_gap_bps,
        "avg_realized_edge_to_cost": avg_realized_edge_to_cost,
        "avg_expected_to_realized_capture_ratio": avg_expected_capture_ratio,
        "avg_realistic_to_realized_capture_ratio": avg_realistic_capture_ratio,
        "profit_factor": profit_factor,
        "max_drawdown_quote": max_drawdown,
        "exit_reason_counts": dict(exit_reason_counts),
        "equity_curve": equity_curve,
    }