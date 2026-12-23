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
    """Build the named broker adapter and REFUSE one that is not a full venue
    contract (F23, CL-71, 2026-10-07).

    The venue surface was not a contract: `LiveKrakenAdapter` did not inherit
    `LiveAdapterBase`, so the broker the config names had no
    `get_open_positions`, `list_open_orders`, `cancel_order` or
    `get_account_snapshot`, and the gap surfaced only at its first reconcile
    (as RECONCILE_FAILED, every time). Inheritance makes an omitted method a
    TypeError at construction; this check makes a non-inheriting adapter one
    too. Adding a broker is one adapter class and one branch below."""
    from adaptive_apex.execution.live_adapter_base import LiveAdapterBase

    adapter = _build_live_adapter(name, config)
    if not isinstance(adapter, LiveAdapterBase):
        raise TypeError(
            f"{type(adapter).__name__} does not implement LiveAdapterBase; a "
            "broker without the venue contract (positions, open orders, "
            "cancel, account snapshot) cannot be reconciled and is refused")
    return adapter


#: F268 / CL-1117: the system config a sender's adapter is built from, the one
#: `run_live_bot`, `run_live_loop` and `scripts/run_execution_probe.py` read
#: (`config.config_loader.load_config`), anchored to this code's own tree so a
#: release builds from its own copy, whatever the working directory.
CONFIG_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__)))), "config", "system.yaml")


class AdapterUnconfigured(ValueError):
    """The system config has no section for the venue: refused by name, never
    with a value from the config (S11)."""


def build_configured_adapter(name: str, config: dict | None = None, *,
                             config_path=None):
    """F268 / CL-1117: build `name`'s adapter from its section of the system
    config when the caller gives none.

    Every real-order sender (T2's order, lookup and settlement; the bar loop's
    send and reconcile) called `build_live_adapter(venue, {})`, which the
    factory refuses (Kraken: *"requires api_key and api_secret"*; IBKR:
    *"requires gateway_url"*), so nothing could reach a venue and the failure
    read as an ordinary REFUSED. A non-empty `config` is used as given. HELD
    until CL-1187 and CL-1168 were fixed (ledger addendum 1653, Ruling 1);
    `research/R-CL1117-adapter-config.md`."""
    if config:
        return build_live_adapter(name, config)
    from config.config_loader import load_config
    path = os.fspath(config_path or CONFIG_PATH)
    try:
        cfg = load_config(path) or {}
    except Exception as exc:                               # noqa: BLE001
        raise AdapterUnconfigured(
            f"CL-1117: the system config could not be read for {name!r}: "
            f"{type(exc).__name__}") from exc
    section = cfg.get(str(name or "").lower())
    if not isinstance(section, dict) or not section:
        raise AdapterUnconfigured(
            f"CL-1117: the system config has no {str(name).lower()!r} section, "
            "so no adapter is built for it")
    return build_live_adapter(name, section)


def _build_live_adapter(name: str, config: dict | None = None):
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

        cfg = KrakenLiveConfig(
            api_base_url=config.get("api_base_url", "https://api.kraken.com"),
            api_key=api_key,
            api_secret=api_secret,
            timeout_s=config.get("timeout_s", 10),
            verify_tls=config.get("verify_tls", True),
        )
        return LiveKrakenAdapter(config = cfg)

    if name == "ibkr":
        from adaptive_apex.connectors import ibkr_account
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
            # F280 / CL-1129 (R-CL1129-1 O2, addendum 1863): the id is HELD outside the tracked config
            account_id=ibkr_account.account_id(config),
        )
        return LiveIBKRAdapter(
            market_cfg=market_cfg,
            state_cfg=state_cfg,
            symbol_to_conid=config.get("symbol_to_conid", {}),
        )

    raise ValueError(f"Unknown live adapter: {name}")