from __future__ import annotations


class LiveReconciler:
    """
    MVP reconciler.

    For now, it only reports high-level mismatches.
    That is enough for live-readiness scaffolding.
    """

    def reconcile(
        self,
        venue_positions: list[dict],
        venue_orders: list[dict],
        local_open_positions: list[dict],
        local_orders: list[dict],
    ) -> dict:
        return {
            "venue_position_count": len(venue_positions),
            "venue_order_count": len(venue_orders),
            "local_position_count": len(local_open_positions),
            "local_order_count": len(local_orders),
            "position_mismatch": len(venue_positions) != len(local_open_positions),
            "order_mismatch": len(venue_orders) != len(local_orders),
        }