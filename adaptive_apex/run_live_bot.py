from __future__ import annotations

from config.config_loader import load_config
from adaptive_apex.execution.live_factory import build_live_adapter
from adaptive_apex.runtime.live_bot import LiveBot
from adaptive_apex.runtime.live_risk import LiveRiskManager
from adaptive_apex.compliance.universe import InstrumentSpec



def build_instrument() -> InstrumentSpec:
    return InstrumentSpec(
        symbol="BTC-USD",
        asset_class="crypto",
        instrument_type="spot",
        venue="kraken",
        sharia_approved=True,
        spot_only=True,
        uses_leverage=False,
        swap_free=False,
        purification_required=False,
    )


def main() -> None:
    cfg = load_config()

    broker_name = cfg["broker"]["name"]
    broker_cfg = cfg[broker_name]

    adapter = build_live_adapter(broker_name, config=broker_cfg)

    live_cfg = cfg["live"]
    risk_cfg = cfg["risk"]

    live_risk = LiveRiskManager(
        live_enabled=live_cfg["enabled"],
        max_position_size=risk_cfg["max_position_size"],
        max_open_orders=risk_cfg["max_open_orders"],
        max_daily_loss_quote=risk_cfg["max_daily_loss_quote"],
        kill_switch=risk_cfg["kill_switch"],
    )

    bot = LiveBot(
        adapter=adapter,
        live_risk=live_risk,
        quantity=live_cfg["quantity"],
    )

    instrument = build_instrument()

    print("=== LIVE BOT START ===")

    # ✅ CONNECT PHASE
    print("\nCONNECTING...")
    connect_result = bot.connect()
    print(connect_result)

    # ❌ FAIL-CLOSE: STOP if not connected
    if connect_result.get("status") != "CONNECTED":
        print("\nCONNECT FAILED. BLOCKING LIVE EXECUTION.")
        print("\n=== LIVE BOT END ===")
        return

    # ✅ PROCESS PHASE
    print("\nPROCESSING SYMBOL...")
    outcome = bot.process_symbol(instrument)
    print(outcome)

    # ✅ RECONCILIATION PHASE
    print("\nRECONCILIATION")
    recon = bot.reconcile()
    print(recon)

    print("\n=== LIVE BOT END ===")


if __name__ == "__main__":
    main()