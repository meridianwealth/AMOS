from __future__ import annotations

import argparse
from pprint import pprint

from config.config_loader import load_config
from adaptive_apex.execution.live_factory import build_live_adapter
from adaptive_apex.runtime.live_order_state import LiveOrderBook


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Phase 6L.2: Manually sync a Kraken order by txid."
    )
    parser.add_argument(
        "--order-id",
        required=True,
        help="Existing Kraken order txid. Do not create a new order for this test.",
    )

    args = parser.parse_args()

    cfg = load_config()

    broker_name = cfg["broker"]["name"]
    if broker_name.lower() != "kraken":
        raise RuntimeError("Phase 6L.2 requires broker.name=kraken")

    adapter = build_live_adapter("kraken", config=cfg["kraken"])

    print("=== PHASE 6L.2: KRAKEN MANUAL ORDER SYNC ===")

    print("\nCONNECTING...")
    adapter.connect()
    print({"status": "CONNECTED"})

    print("\nSYNCING ORDER...")
    synced_order = adapter.sync_order(args.order_id)

    print("\nNORMALIZED BROKER RESPONSE:")
    pprint(synced_order)

    print("\nAPPLYING TO LIVE ORDER BOOK...")
    book = LiveOrderBook()
    book.apply_order_status(synced_order)

    print("\nLOCAL LIVE ORDER BOOK:")
    pprint(book.orders[args.order_id])

    print("\nRESULT: ORDER_SYNC_COMPLETE")
    print("=== PHASE 6L.2 COMPLETE ===")


if __name__ == "__main__":
    main()