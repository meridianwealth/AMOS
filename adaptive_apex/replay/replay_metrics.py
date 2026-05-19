from __future__ import annotations

from collections import Counter


class ReplayMetrics:
    def __init__(self):
        self.events = 0
        self.actions = Counter()

        self.costs = []
        self.expected_edges = []
        self.realistic_edges = []
        self.pass_trades = 0

        self.alpha_diag_counts = Counter()
        self.regime_reasons = Counter()
        self.trigger_reasons = Counter()
        self.regime_alignments = []
        self.confidences = []
        self.gross_edges = []
        self.breakout_distances = []

    def update(self, result: dict) -> None:
        self.events += 1

        decision = result.get("decision") or {}

        action = decision.get("action", "UNKNOWN")
        self.actions[action] += 1

        cost = decision.get("cost", {})
        if cost:
            self.costs.append(cost.get("round_trip_cost_bps", 0.0))

        econ = decision.get("economics") or {}
        if econ:
            self.expected_edges.append(econ.get("expected_net_edge_bps", 0.0))
            self.realistic_edges.append(econ.get("realistic_net_edge_bps", 0.0))

            if econ.get("pass_trade"):
                self.pass_trades += 1

        diag = decision.get("alpha_diagnostics") or {}
        if diag:
            for key in (
                "trend_up",
                "adx_pass",
                "adx_nonzero",
                "regime_valid",
                "breakout_up",
                "prev_high_available",
                "range_expansion",
                "volume_confirmed",
                "trigger_valid",
                "direction_long",
                "gross_edge_generated",
            ):
                if diag.get(key):
                    self.alpha_diag_counts[key] += 1

            regime_reason = diag.get("regime_reason")
            if regime_reason:
                self.regime_reasons[regime_reason] += 1

            trigger_reason = diag.get("trigger_reason")
            if trigger_reason:
                self.trigger_reasons[trigger_reason] += 1

            self.regime_alignments.append(float(diag.get("regime_alignment", 0.0)))
            self.confidences.append(float(diag.get("confidence", 0.0)))
            self.gross_edges.append(float(diag.get("gross_edge_bps", 0.0)))
            self.breakout_distances.append(float(diag.get("breakout_distance_bps", 0.0)))

    def summary(self) -> dict:
        def avg(values):
            return sum(values) / len(values) if values else 0.0

        return {
            "events": self.events,
            "decision_counts": dict(self.actions),
            "avg_cost_bps": avg(self.costs),
            "avg_expected_edge_bps": avg(self.expected_edges),
            "avg_realistic_edge_bps": avg(self.realistic_edges),
            "pass_trade_count": self.pass_trades,
            "alpha_diagnostics": {
                "trend_pass_count": self.alpha_diag_counts.get("trend_up", 0),
                "adx_nonzero_count": self.alpha_diag_counts.get("adx_nonzero", 0),
                "adx_pass_count": self.alpha_diag_counts.get("adx_pass", 0),
                "regime_pass_count": self.alpha_diag_counts.get("regime_valid", 0),
                "prev_high_available_count": self.alpha_diag_counts.get("prev_high_available", 0),
                "breakout_pass_count": self.alpha_diag_counts.get("breakout_up", 0),
                "range_expansion_pass_count": self.alpha_diag_counts.get("range_expansion", 0),
                "volume_pass_count": self.alpha_diag_counts.get("volume_confirmed", 0),
                "trigger_pass_count": self.alpha_diag_counts.get("trigger_valid", 0),
                "direction_long_count": self.alpha_diag_counts.get("direction_long", 0),
                "gross_edge_generated_count": self.alpha_diag_counts.get("gross_edge_generated", 0),
                "avg_regime_alignment": avg(self.regime_alignments),
                "avg_confidence": avg(self.confidences),
                "avg_gross_edge_bps": avg(self.gross_edges),
                "avg_breakout_distance_bps": avg(self.breakout_distances),
                "max_breakout_distance_bps": max(self.breakout_distances) if self.breakout_distances else 0.0,
                "regime_reason_counts": dict(self.regime_reasons),
                "trigger_reason_counts": dict(self.trigger_reasons),
            },
        }
