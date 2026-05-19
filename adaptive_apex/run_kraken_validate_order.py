from __future__ import annotations

from config.config_loader import load_config
from adaptive_apex.execution.live_factory import build_live_adapter
from adaptive_apex.execution.live_order_router import LiveOrderRouter


def main() -> None:
    cfg = load_config()

    broker_name = cfg["broker"]["name"]
    if broker_name.lower() != "kraken":
        raise RuntimeError("Phase 6K requires broker.name=kraken")

    broker_cfg = cfg["kraken"]
    live_cfg = cfg["live"]
    risk_cfg = cfg["risk"]

    quantity = float(live_cfg["quantity"])
    max_position_size = float(risk_cfg["max_position_size"])

    # ===== FAIL-CLOSED RISK CHECK =====
    if quantity <= 0:
        raise RuntimeError("BLOCKED: quantity must be positive")

    if quantity > max_position_size:
        raise RuntimeError(
            f"BLOCKED: quantity {quantity} exceeds max_position_size {max_position_size}"
        )

    adapter = build_live_adapter("kraken", config=broker_cfg)
    router = LiveOrderRouter()

    print("=== PHASE 6K: KRAKEN VALIDATE-ONLY ORDER TEST ===")

    # ===== CONNECT =====
    print("\nCONNECTING...")
    adapter.connect()
    print({"status": "CONNECTED"})

    # ===== BUILD ORDER (NO STRATEGY INVOLVED) =====
    order_request = router.build_entry_order(
        symbol="BTC-USD",
        venue="kraken",
        quantity=quantity,
        intent={
            "source": "phase_6k_validate_only",
            "note": "payload validation only",
        },
    )

    # ===== FORCE VALIDATE MODE =====
    order_request["validate"] = True

    if order_request.get("validate") is not True:
        raise RuntimeError("FAIL-CLOSED: validate flag missing")

    # ===== SEND =====
    print("\nVALIDATING ORDER PAYLOAD...")
    response = adapter.submit_order(order_request)

    print(response)

    # ===== STRICT CHECK =====
    if response.get("status") != "VALIDATED_NOT_SUBMITTED":
        raise RuntimeError(
            f"FAIL-CLOSED: unexpected validation status: {response}"
        )

    print("\nRESULT: VALIDATE_ONLY_ACCEPTED_NO_ORDER_SUBMITTED")
    print("=== PHASE 6K COMPLETE ===")


if __name__ == "__main__":
    main()