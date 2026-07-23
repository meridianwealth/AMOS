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


def summarize_decisions(decisions: list[dict]) -> dict:
    action_counts = Counter()
    reason_counts = Counter()

    total_expected_net_edge_bps = 0.0
    total_expected_edge_to_cost = 0.0
    total_realistic_net_edge_bps = 0.0
    total_realistic_edge_to_cost = 0.0
    count_with_econ = 0

    for row in decisions:
        decision = row.get("decision", {})
        action = decision.get("action", "UNKNOWN")
        action_counts[action] += 1

        for reason in decision.get("reasons", []):
            reason_counts[reason] += 1

        expected_net = row.get("expected_net_edge_bps")
        expected_ratio = row.get("expected_edge_to_cost")
        realistic_net = row.get("realistic_net_edge_bps")
        realistic_ratio = row.get("realistic_edge_to_cost")

        if expected_net is not None:
            total_expected_net_edge_bps += _safe_float(expected_net)
            total_expected_edge_to_cost += _safe_float(expected_ratio)
            total_realistic_net_edge_bps += _safe_float(realistic_net)
            total_realistic_edge_to_cost += _safe_float(realistic_ratio)
            count_with_econ += 1

    return {
        "action_counts": dict(action_counts),
        "reason_counts": dict(reason_counts),
        "avg_expected_net_edge_bps": (
            total_expected_net_edge_bps / count_with_econ if count_with_econ > 0 else 0.0
        ),
        "avg_expected_edge_to_cost": (
            total_expected_edge_to_cost / count_with_econ if count_with_econ > 0 else 0.0
        ),
        "avg_realistic_net_edge_bps": (
            total_realistic_net_edge_bps / count_with_econ if count_with_econ > 0 else 0.0
        ),
        "avg_realistic_edge_to_cost": (
            total_realistic_edge_to_cost / count_with_econ if count_with_econ > 0 else 0.0
        ),
    }


def summarize_realized_trades(realized_trades: list[dict]) -> dict:
    if not realized_trades:
        return {
            "trade_count": 0,
            "avg_expected_net_edge_bps": 0.0,
            "avg_expected_edge_to_cost": 0.0,
            "avg_realistic_net_edge_bps": 0.0,
            "avg_realistic_edge_to_cost": 0.0,
            "avg_realized_pnl_bps": 0.0,
            "avg_realization_gap_bps": 0.0,
            "avg_realistic_gap_bps": 0.0,
            "avg_realized_edge_to_cost": 0.0,
            "avg_expected_to_realized_capture_ratio": 0.0,
            "avg_realistic_to_realized_capture_ratio": 0.0,
            "positive_realized_trade_rate": 0.0,
            "exit_reason_counts": {},
        }

    exit_reason_counts = Counter()

    total_expected_net_edge = 0.0
    total_expected_edge_to_cost = 0.0
    total_realistic_net_edge = 0.0
    total_realistic_edge_to_cost = 0.0
    total_realized_pnl_bps = 0.0
    total_realization_gap = 0.0
    total_realistic_gap = 0.0
    total_realized_edge_to_cost = 0.0
    total_expected_capture_ratio = 0.0
    total_realistic_capture_ratio = 0.0
    positive_count = 0

    n = len(realized_trades)

    for row in realized_trades:
        expected_net = _safe_float(row.get("expected_net_edge_bps"))
        expected_ratio = _safe_float(row.get("expected_edge_to_cost"))
        realistic_net = _safe_float(row.get("realistic_net_edge_bps"))
        realistic_ratio = _safe_float(row.get("realistic_edge_to_cost"))
        expected_cost = _safe_float(row.get("expected_cost_bps"))

        exit_reason = row.get("exit_reason", "UNKNOWN")
        realized = row.get("realized", {})
        realized_pnl_bps = _safe_float(realized.get("realized_pnl_bps"))

        exit_reason_counts[exit_reason] += 1

        total_expected_net_edge += expected_net
        total_expected_edge_to_cost += expected_ratio
        total_realistic_net_edge += realistic_net
        total_realistic_edge_to_cost += realistic_ratio
        total_realized_pnl_bps += realized_pnl_bps
        total_realization_gap += (realized_pnl_bps - expected_net)
        total_realistic_gap += (realized_pnl_bps - realistic_net)

        if expected_cost > 0.0:
            total_realized_edge_to_cost += (realized_pnl_bps / expected_cost)

        if expected_net > 0.0:
            total_expected_capture_ratio += (realized_pnl_bps / expected_net)

        if realistic_net > 0.0:
            total_realistic_capture_ratio += (realized_pnl_bps / realistic_net)

        if realized_pnl_bps > 0.0:
            positive_count += 1

    return {
        "trade_count": n,
        "avg_expected_net_edge_bps": total_expected_net_edge / n,
        "avg_expected_edge_to_cost": total_expected_edge_to_cost / n,
        "avg_realistic_net_edge_bps": total_realistic_net_edge / n,
        "avg_realistic_edge_to_cost": total_realistic_edge_to_cost / n,
        "avg_realized_pnl_bps": total_realized_pnl_bps / n,
        "avg_realization_gap_bps": total_realization_gap / n,
        "avg_realistic_gap_bps": total_realistic_gap / n,
        "avg_realized_edge_to_cost": total_realized_edge_to_cost / n,
        "avg_expected_to_realized_capture_ratio": total_expected_capture_ratio / n,
        "avg_realistic_to_realized_capture_ratio": total_realistic_capture_ratio / n,
        "positive_realized_trade_rate": positive_count / n,
        "exit_reason_counts": dict(exit_reason_counts),
    }


def build_edge_monitor_report(output_dir: str = "artifacts/paper") -> dict:
    output_path = Path(output_dir)
    decisions = load_jsonl(output_path / "decisions.jsonl")
    realized_trades = load_jsonl(output_path / "realized_trades.jsonl")

    decision_summary = summarize_decisions(decisions)
    realized_summary = summarize_realized_trades(realized_trades)

    return {
        "decision_summary": decision_summary,
        "realized_summary": realized_summary,
    }


def main() -> None:
    report = build_edge_monitor_report()
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()