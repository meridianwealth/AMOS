"""The PAPER runner's view of a venue: market data, and nothing that can reach
the account — F105 / CL-373.

**THE GAP, NAMED BEFORE THE BUILD (R3).** `run_paper_live_loop.py` built its
feed with `build_live_adapter`, the LIVE factory, which refuses a Kraken
adapter without `api_key` and `api_secret` — so the paper process held the
live account's credentials, and an object whose `submit_order`,
`cancel_order` and `cancel_all_orders_after` reach the venue. Its comment said
*"No order methods are invoked in this path"*: true of the code that day, and
enforced by nothing.

**WHAT THIS DOES.** `MarketDataOnly` exposes the public calls the paper path
makes (`connect`, `get_latest_market_event`, `get_ohlc_bars`) and the two
public health reads; any other attribute raises `AttributeError` naming the
refusal, so an order method does not exist on the object paper holds.
`build_market_data_adapter("kraken", ...)` builds the Kraken adapter with NO
credential: Kraken's own documentation (B, venue) says *"public endpoints
require no key"* and advises *"separate keys per purpose"*, with a read-only
key for market data. The environment is never read for a key here.

**WHAT IT DOES NOT DO.** For a broker whose market data needs a session
(IBKR's gateway login is the credential), the live adapter is still built and
only WRAPPED: the facade removes the order methods from the paper path, not
the session from the process. Stated, not hidden.
"""
from __future__ import annotations

#: The public reads the paper path makes, and the venue's public health.
ALLOWED = ("connect", "get_latest_market_event", "get_ohlc_bars", "system_status",
           "server_time")


class MarketDataOnly:
    """A venue adapter with every method but the public reads removed."""

    __slots__ = ("_inner",)

    def __init__(self, inner):
        object.__setattr__(self, "_inner", inner)

    def __getattr__(self, name):
        if name in ALLOWED:
            return getattr(self._inner, name)
        raise AttributeError(
            f"{name!r} is not a market-data read; the paper path holds no order or "
            "account method (F105 / CL-373)")

    def __setattr__(self, name, value):
        raise AttributeError("MarketDataOnly is read-only")


def build_market_data_adapter(name: str, config: dict | None = None) -> MarketDataOnly:
    config = dict(config or {})
    name = (name or "").lower()
    if name == "kraken":
        from adaptive_apex.execution.live_kraken_adapter import LiveKrakenAdapter
        inner = LiveKrakenAdapter({
            "api_key": "", "api_secret": "",
            "api_base_url": config.get("api_base_url", "https://api.kraken.com"),
            "timeout_s": config.get("timeout_s", 10),
            "verify_tls": config.get("verify_tls", True),
        })
        return MarketDataOnly(inner)
    from adaptive_apex.execution.live_factory import build_live_adapter
    return MarketDataOnly(build_live_adapter(name, config=config))
