from __future__ import annotations

import os

# from adaptive_apex.connectors.coinbase_adapter import CoinbaseAdapter
from adaptive_apex.connectors.binance_adapter import BinanceAdapter
from adaptive_apex.connectors.kraken_adapter import KrakenAdapter
from adaptive_apex.connectors.ibkr_adapter import IBKRConfig
from adaptive_apex.connectors.ibkr_state_provider import IBKRStateConfig

# from adaptive_apex.execution.live_coinbase_adapter import LiveCoinbaseAdapter
from adaptive_apex.execution.live_binance_adapter import LiveBinanceAdapter
from adaptive_apex.execution.live_kraken_adapter import LiveKrakenAdapter
from adaptive_apex.execution.live_ibkr_adapter import LiveIBKRAdapter
# from adaptive_apex.execution.live_coinbase_adapter import (
#     LiveCoinbaseAdapter,
#     CoinbaseLiveConfig,
# )
from adaptive_apex.execution.live_kraken_adapter import (
    LiveKrakenAdapter,
    KrakenLiveConfig,
)


def build_live_adapter(name: str, config: dict | None = None):
    config = config or {}
    name = (name or "").lower()

    # if name == "coinbase":
    #     api_base_url = config.get("api_base_url")
    #     api_key = config.get("api_key")
    #     api_secret = config.get("api_secret")

    #     if not api_base_url or not api_key or not api_secret:
    #         raise ValueError(
    #             "Coinbase live adapter requires api_base_url, api_key, and api_secret"
    #         )

    #     cfg = CoinbaseLiveConfig(
    #         api_base_url=api_base_url,
    #         api_key=api_key,
    #         api_secret=api_secret,
    #         api_passphrase=config.get("api_passphrase"),
    #         timeout_s=config.get("timeout_s", 10),
    #         verify_tls=config.get("verify_tls", True),
    #     )
    #     return LiveCoinbaseAdapter(cfg=cfg)

    if name == "binance":
        return LiveBinanceAdapter(
            adapter=BinanceAdapter()
        )

    if name == "kraken":
        # Resolve from env var if the config names one; fall back to direct value.
        api_key_env = config.get("api_key_env_var", "")
        api_key = os.environ.get(api_key_env, "") if api_key_env else ""
        api_key = api_key or str(config.get("api_key", "")).strip()

        api_secret_env = config.get("api_secret_env_var", "")
        api_secret = os.environ.get(api_secret_env, "") if api_secret_env else ""
        api_secret = api_secret or str(config.get("api_secret", "")).strip()

        if not api_key or not api_secret:
            raise ValueError("Kraken live adapter requires api_key and api_secret")
        
        print(
            "KRAKEN CONFIG CHECK",
            {
                "api_key_len": len(str(api_key)),
                "api_secret_len": len(str(api_secret)),
                "api_key_starts": str(api_key)[:4],
                "api_secret_starts": str(api_secret)[:4],
            },
        )

        cfg = KrakenLiveConfig(
            api_base_url=config.get("api_base_url", "https://api.kraken.com"),
            api_key=api_key,
            api_secret=api_secret,
            timeout_s=config.get("timeout_s", 10),
            verify_tls=config.get("verify_tls", True),
        )
        return LiveKrakenAdapter(config = cfg)

    if name == "ibkr":
        gateway_url = config.get("gateway_url")
        if not gateway_url:
            raise ValueError("IBKR live adapter requires gateway_url")

        market_cfg = IBKRConfig(
            gateway_url=gateway_url,
            timeout_s=config.get("timeout_s", 10),
            verify_tls=config.get("verify_tls", False),
        )
        state_cfg = IBKRStateConfig(
            gateway_url=gateway_url,
            timeout_s=config.get("timeout_s", 10),
            verify_tls=config.get("verify_tls", False),
            account_id=config.get("account_id"),
        )
        return LiveIBKRAdapter(
            market_cfg=market_cfg,
            state_cfg=state_cfg,
            symbol_to_conid=config.get("symbol_to_conid", {}),
        )

    raise ValueError(f"Unknown live adapter: {name}")