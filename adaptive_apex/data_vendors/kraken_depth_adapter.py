"""Kraken's public order book, mapped into the canonical shape.

**WHY THIS VENDOR, AND WHY IT IS NOT A PURCHASE.** The order-book gap was
recorded as a data-source condition needing a vendor contract. For the crypto
side that is not true: Kraken publishes full book depth on
`/0/public/Depth`, unauthenticated and free. EODHD — the estate's existing
vendor — sells no order-book product at ANY tier: its live endpoint returns
`open/high/low/close/volume/previousClose/change/change_p` and no bid, ask,
size or depth at all. Checked against the pricing page and the live-API field
list on 2026-08-21 rather than assumed.

So this sits BESIDE `eodhd_adapter.py`, not in place of it. EODHD owns
historical bars, corporate actions and universes; this owns one thing EODHD
does not sell.

**NO CREDENTIAL REACHES THIS MODULE.** The endpoint is public, so there is no
key to pass and none is accepted. That is a property worth stating: a reader
looking for where the secret is handled should find, here, that there is not
one.

WHAT THIS DOES THAT NO CHECK REQUIRES
======================================
**IT KEEPS KRAKEN'S PER-LEVEL TIMESTAMPS.** Kraken returns each level as
`[price, volume, timestamp]`, and the natural mapping — take the first two —
discards the third. That third value is the whole basis of fake-liquidity
detection: size that appears and vanishes unfilled is spoofing, size that has
rested is real. No scenario in the register reads it, and dropping it would
make the question unanswerable downstream with nothing to catch the loss.

**IT REFUSES A CROSSED BOOK.** A best bid at or above the best ask is not a
tight market, it is a bad parse or a venue mid-update. Accepting it would
produce a negative spread and a depth figure measured from a mid that never
existed.

**IT DISTINGUISHES "THE VENUE SAID NO" FROM "THE BOOK IS EMPTY."** Kraken
reports errors in a body with HTTP 200. An adapter reading `result` without
checking `error` turns a rejected request into an empty book — which reads
downstream as a market with no liquidity, the exact condition this feed exists
to detect.

DETERMINISM
===========
`as_of` is supplied by the caller and never read off a clock, on the standing
rule. The network call is I/O at the boundary; nothing here makes a decision.
"""

from __future__ import annotations

from typing import Optional

from adaptive_apex.data_vendors.exceptions import (
    InvalidSymbolError,
    MalformedVendorResponseError,
)
from adaptive_apex.data_vendors.order_book import (
    BookLevel,
    OrderBookMisuse,
    OrderBookSnapshot,
)

#: Kraken's public REST root. No key, no account, no contract.
KRAKEN_PUBLIC_BASE = "https://api.kraken.com/0/public"

#: The book endpoint. R1 — BASIS: primary source, Kraken's public REST API.
DEPTH_ENDPOINT = f"{KRAKEN_PUBLIC_BASE}/Depth"

#: Levels per side to request. **Chosen a priori**, and stated: 100 is
#: Kraken's documented maximum for this endpoint, and the whole point of the
#: feed is the size BEHIND the quote, so requesting fewer would reintroduce
#: the top-of-book limitation this module exists to remove. No measurement of
#: how deep is deep enough informed it, because none exists yet.
DEFAULT_COUNT = 100

#: Apex's symbols to Kraken's pair codes. Explicit rather than derived:
#: Kraken's legacy `XXBTZUSD` form is not reconstructible from `BTC-USD` by
#: any rule that would also survive the next pair added.
PAIR_CODES = {
    "BTC-USD": "XXBTZUSD",
    "ETH-USD": "XETHZUSD",
    "XRP-USD": "XXRPZUSD",
}


class KrakenDepthAdapter:
    """Fetches one instrument's book and returns a canonical snapshot."""

    def __init__(self, http_client, *, count: int = DEFAULT_COUNT,
                 pair_codes: Optional[dict] = None) -> None:
        self._http = http_client
        self._count = int(count)
        self._pairs = dict(pair_codes or PAIR_CODES)

    def pair_code(self, symbol: str) -> str:
        try:
            return self._pairs[symbol]
        except KeyError:
            raise InvalidSymbolError(
                f"{symbol} has no registered Kraken pair code. Guessing one "
                "would send a request for an instrument nobody chose; add it "
                "to PAIR_CODES deliberately.") from None

    def fetch_book(self, symbol: str, *, as_of: str) -> OrderBookSnapshot:
        """One snapshot. `as_of` is the observation's time, threaded in."""
        pair = self.pair_code(symbol)
        payload = self._http.get(DEPTH_ENDPOINT,
                                 params={"pair": pair, "count": self._count})
        return self.parse(payload, symbol=symbol, pair=pair, as_of=as_of)

    # ------------------------------------------------------------- parsing

    def parse(self, payload: dict, *, symbol: str, pair: str,
              as_of: str) -> OrderBookSnapshot:
        """Map Kraken's body into the canonical shape.

        Separate from `fetch_book` so the mapping is testable without a
        network, which is the only way the crossed-book and error-body
        behaviours below can be exercised deterministically.
        """
        if not isinstance(payload, dict):
            raise MalformedVendorResponseError(
                f"{symbol}: Kraken returned {type(payload).__name__}, not an "
                "object")

        # HTTP 200 with errors in the body — see the module note.
        errors = payload.get("error") or []
        if errors:
            raise MalformedVendorResponseError(
                f"{symbol}: Kraken refused the request: {'; '.join(errors)}. "
                "This is NOT an empty book and must not be read as one.")

        result = payload.get("result")
        if not isinstance(result, dict) or not result:
            raise MalformedVendorResponseError(
                f"{symbol}: Kraken returned no result body")

        # Kraken sometimes answers under a normalised pair name rather than
        # the one requested, so the single entry is taken when the requested
        # key is absent — and a body with several is refused rather than
        # guessed at.
        if pair in result:
            book = result[pair]
        elif len(result) == 1:
            book = next(iter(result.values()))
        else:
            raise MalformedVendorResponseError(
                f"{symbol}: Kraken returned {len(result)} pairs and none "
                f"named {pair}; choosing one would be a guess")

        bids = self._levels(book.get("bids"), symbol, "bids")
        asks = self._levels(book.get("asks"), symbol, "asks")

        if bids and asks and bids[0].price >= asks[0].price:
            raise MalformedVendorResponseError(
                f"{symbol}: crossed book — best bid {bids[0].price} is not "
                f"below best ask {asks[0].price}. A crossed book yields a "
                "negative spread and a mid that never existed.")

        try:
            return OrderBookSnapshot(
                symbol=symbol, venue="kraken", as_of=as_of,
                bids=tuple(bids), asks=tuple(asks))
        except OrderBookMisuse as exc:
            raise MalformedVendorResponseError(
                f"{symbol}: Kraken's book did not satisfy the canonical "
                f"shape: {exc}") from exc

    @staticmethod
    def _levels(raw, symbol: str, side: str) -> list:
        if raw is None:
            raise MalformedVendorResponseError(
                f"{symbol}: Kraken's book carries no {side}")
        levels = []
        for entry in raw:
            if len(entry) < 2:
                raise MalformedVendorResponseError(
                    f"{symbol}: {side} level {entry!r} has no price and size")
            price, size = entry[0], entry[1]
            # The third element is Kraken's arrival stamp. Kept, not dropped —
            # see the module note; this is the fake-liquidity basis.
            arrived = entry[2] if len(entry) > 2 else None
            try:
                levels.append(BookLevel(
                    price=float(price), size=float(size),
                    arrived_at=float(arrived) if arrived is not None else None))
            except (TypeError, ValueError) as exc:
                raise MalformedVendorResponseError(
                    f"{symbol}: {side} level {entry!r} is not numeric") from exc
        return levels
