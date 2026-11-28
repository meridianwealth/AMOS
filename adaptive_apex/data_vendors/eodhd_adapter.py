"""
EODHD adapter — first concrete implementation of `MarketDataAdapter`.

**Field-mapping status, stated plainly rather than left implicit:** the
JSON shapes parsed below (`/eod`, `/splits`, `/div`, `/exchange-symbol-list`,
`/user`) are EODHD's publicly documented API response shapes as of this
build. No live call has been made against them yet — that happens in Step 2
of the master prompt, once `EODHD_API_KEY` is introduced for the first time.
Parsing is deliberately strict: a missing or wrong-typed field raises
`MalformedVendorResponseError` rather than silently defaulting, so if the
live response shape differs from what's assumed here, Step 2's first real
call surfaces that immediately and loudly, which is the correct outcome —
not a bug in this adapter, the designed one.

HTTPS only — `EODHD_BASE_URL` is hardcoded to `https://`, no fallback.
"""

from __future__ import annotations

import os
from datetime import date, datetime
from typing import Optional

from .base import (
    CanonicalBar,
    CorporateAction,
    DelistedSecurity,
    ListedInstrument,
    MarketDataAdapter,
    SymbolResolution,
    VendorCapabilities,
)
from .exceptions import (
    InvalidSymbolError,
    MalformedVendorResponseError,
    TruncatedVendorDataError,
    VendorAuthenticationError,
    VendorVerificationAbsent,
)
from .http_client import RetryPolicy, VendorHttpClient
from .verification_gate import VendorVerificationRegistry

EODHD_BASE_URL = "https://eodhd.com/api"
VENDOR_NAME = "eodhd"

# Declared capabilities — see docs/data-vendor-adapter-design.md for the
# reasoning behind each, in particular point_in_time_constituents.
EODHD_CAPABILITIES = VendorCapabilities(
    full_backfill=True,
    incremental_refresh=True,
    delisted_lookup=True,
    # EODHD DOES offer point-in-time S&P 500 constituents (Jan 2000+, 200+
    # tracked changes). Not wired up in this pass: wave-1's 11 rows are
    # individual-security backtests needing delisted-ticker coverage only,
    # not index-membership reconstruction. Revisit if a future wave-1
    # candidate is index-membership-dependent.
    point_in_time_constituents=False,
    # 2026-09-17: the ALL-IN-ONE plan was purchased (Hussain, in session);
    # /fundamentals measured HTTP 200 on VOD.LSE and ABBN.SW the same day
    # (ledger addendum 292). Until then the tier was EOD-only by Apex's
    # own choice (Module-3-market-data-spec.md Part C), not a vendor
    # limitation.
    fundamentals=True,
)


def _require(row: dict, key: str, expected_type: type, context: str):
    if key not in row:
        raise MalformedVendorResponseError(
            f"{context}: missing required field {key!r} in row {row!r}"
        )
    value = row[key]
    if expected_type is float:
        try:
            return float(value)
        except (TypeError, ValueError):
            raise MalformedVendorResponseError(
                f"{context}: field {key!r} is not numeric in row {row!r}"
            ) from None
    if not isinstance(value, expected_type):
        raise MalformedVendorResponseError(
            f"{context}: field {key!r} has wrong type in row {row!r}"
        )
    return value


def _parse_date(value: str, context: str) -> date:
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except (TypeError, ValueError):
        raise MalformedVendorResponseError(
            f"{context}: unparseable date {value!r}"
        ) from None


def _parse_split_ratio(raw: str, context: str) -> float:
    """EODHD splits format: 'new/old', e.g. '4.000000/1.000000' for a
    4-for-1 split."""
    try:
        new_str, old_str = raw.split("/")
        return float(new_str) / float(old_str)
    except (ValueError, ZeroDivisionError, AttributeError):
        raise MalformedVendorResponseError(
            f"{context}: unparseable split ratio {raw!r}"
        ) from None


class EodhdAdapter(MarketDataAdapter):
    capabilities = EODHD_CAPABILITIES

    def __init__(
        self,
        api_key: Optional[str] = None,
        http_client: Optional[VendorHttpClient] = None,
        exchange_suffix: str = "US",
        verification_registry: Optional[VendorVerificationRegistry] = None,
        bypass_verification_gate: bool = False,
    ):
        api_key = api_key or os.environ.get("EODHD_API_KEY")
        if not api_key:
            raise VendorAuthenticationError(
                "no EODHD_API_KEY provided or set in the environment"
            )
        if verification_registry is None and not bypass_verification_gate:
            raise VendorVerificationAbsent(
                "EodhdAdapter requires a VendorVerificationRegistry (so live "
                "fetches are gated on logged sample-pull verification) or an "
                "explicit bypass_verification_gate=True. The bypass exists "
                "only for the sample-pull verification script itself, which "
                "IS the verification and cannot be gated behind its own "
                "not-yet-existing result — it must be passed deliberately, "
                "never as a silent default."
            )
        self._exchange_suffix = exchange_suffix
        self._client = http_client or VendorHttpClient(
            api_key=api_key, retry_policy=RetryPolicy()
        )
        self._api_key = api_key
        self._verification_registry = verification_registry
        self._bypass_verification_gate = bypass_verification_gate

    def _check_verification_gate(self) -> None:
        if self._bypass_verification_gate:
            return
        self._verification_registry.require_verified(VENDOR_NAME)

    def _symbol_code(self, symbol: str) -> str:
        return symbol if "." in symbol else f"{symbol}.{self._exchange_suffix}"

    def fetch_ohlcv(self, symbol: str, start: date, end: date,
                    interval: str = "d",
                    expect_delisting: bool = False) -> list[CanonicalBar]:
        """Daily bars. `expect_delisting` relaxes the truncation guard.

        **DECLARED BY THE CALLER, NEVER INFERRED.** A security that left its
        index mid-window legitimately has a short series, and the guard below
        cannot tell that from a vendor page cap. Found 2026-08-22 while
        assembling a survivorship-free universe: ACE, AGN, BHI, CBS and AET
        all raised `TruncatedVendorDataError` for the correct reason — they
        were acquired years before the window ended.

        **The irony is the point.** A guard built to catch MISSING data was
        refusing exactly the delisted names a survivorship-free build needs,
        so the path of least resistance led back to a survivors-only
        universe. Relaxing it silently would have removed the guard; making
        the caller assert the delisting keeps it.
        """
        self._check_verification_gate()
        code = self._symbol_code(symbol)
        payload = self._client.get(
            f"{EODHD_BASE_URL}/eod/{code}",
            params={
                "api_token": self._api_key,
                "period": interval,
                "fmt": "json",
                "from": start.isoformat(),
                "to": end.isoformat(),
            },
        )
        if not isinstance(payload, list):
            raise MalformedVendorResponseError(
                f"fetch_ohlcv({symbol}): expected a JSON array, got {type(payload)}"
            )

        bars = []
        for row in payload:
            context = f"fetch_ohlcv({symbol})"
            bar_date = _parse_date(_require(row, "date", str, context), context)
            bars.append(
                CanonicalBar(
                    symbol=symbol,
                    date=bar_date,
                    open=_require(row, "open", float, context),
                    high=_require(row, "high", float, context),
                    low=_require(row, "low", float, context),
                    close=_require(row, "close", float, context),
                    adjusted_close=_require(row, "adjusted_close", float, context),
                    volume=_require(row, "volume", float, context),
                    source_vendor=VENDOR_NAME,
                    # INTERVAL THREAD (2026-08-13). `interval` was the literal
                    # "d" in the request above and was dropped here, so the bar
                    # could not state the resolution it had just been fetched
                    # at. Threaded rather than re-asserted: this is the value
                    # the request actually carried.
                    interval=interval,
                )
            )

        if not expect_delisting:
            self._check_truncation(symbol, start, end, bars)
        return bars

    def _check_truncation(
        self, symbol: str, start: date, end: date, bars: list[CanonicalBar]
    ) -> None:
        """Heuristic silent-truncation guard: for a long-enough requested
        range, fewer rows than half the weekday count in that range is
        treated as suspicious and raised rather than accepted quietly.
        Deliberately conservative (holidays/pre-listing/post-delisting all
        legitimately reduce the count) — this catches gross truncation
        (e.g. a vendor-side page cap silently returning only the first
        chunk), not every legitimate gap.
        """
        span_days = (end - start).days
        if span_days < 30:
            return
        weekdays = sum(
            1
            for i in range(span_days + 1)
            if (start.toordinal() + i) % 7 not in (5, 6)  # Sat/Sun, roughly
        )
        if len(bars) < weekdays * 0.5:
            raise TruncatedVendorDataError(
                f"fetch_ohlcv({symbol}): requested {start}..{end} "
                f"(~{weekdays} weekdays) but got only {len(bars)} bars — "
                "possible silent truncation or vendor-side page cap"
            )

    def fetch_corporate_actions(
        self, symbol: str, start: date, end: date
    ) -> list[CorporateAction]:
        self._check_verification_gate()
        code = self._symbol_code(symbol)
        context = f"fetch_corporate_actions({symbol})"

        actions: list[CorporateAction] = []

        splits_payload = self._client.get(
            f"{EODHD_BASE_URL}/splits/{code}",
            params={"api_token": self._api_key, "fmt": "json"},
        )
        if not isinstance(splits_payload, list):
            raise MalformedVendorResponseError(f"{context}: splits response not a list")
        for row in splits_payload:
            ex_date = _parse_date(_require(row, "date", str, context), context)
            if not (start <= ex_date <= end):
                continue
            factor = _parse_split_ratio(_require(row, "split", str, context), context)
            actions.append(
                CorporateAction(
                    symbol=symbol,
                    ex_date=ex_date,
                    action_type="split",
                    split_factor=factor,
                    dividend_amount=None,
                    source_vendor=VENDOR_NAME,
                )
            )

        div_payload = self._client.get(
            f"{EODHD_BASE_URL}/div/{code}",
            params={"api_token": self._api_key, "fmt": "json"},
        )
        if not isinstance(div_payload, list):
            raise MalformedVendorResponseError(f"{context}: dividends response not a list")
        for row in div_payload:
            ex_date = _parse_date(_require(row, "date", str, context), context)
            if not (start <= ex_date <= end):
                continue
            actions.append(
                CorporateAction(
                    symbol=symbol,
                    ex_date=ex_date,
                    action_type="dividend",
                    split_factor=None,
                    dividend_amount=_require(row, "value", float, context),
                    source_vendor=VENDOR_NAME,
                )
            )

        return actions

    def fetch_delisted_universe(self, as_of: date) -> list[DelistedSecurity]:
        self._check_verification_gate()
        context = "fetch_delisted_universe"
        payload = self._client.get(
            f"{EODHD_BASE_URL}/exchange-symbol-list/{self._exchange_suffix}",
            params={"api_token": self._api_key, "fmt": "json", "delisted": "1"},
        )
        if not isinstance(payload, list):
            raise MalformedVendorResponseError(f"{context}: response not a list")

        out = []
        for row in payload:
            # EODHD's delisted-symbol rows do not always carry an explicit
            # delisting date field distinct from the row's own metadata —
            # this mapping is a documented assumption pending Step 2's live
            # verification, not a confirmed field name.
            code = _require(row, "Code", str, context)
            name = row.get("Name", code)
            delisted_date_raw = row.get("DelistingDate") or row.get("delisted_date")
            last_price_date_raw = row.get("LastTradingDate") or delisted_date_raw
            if delisted_date_raw is None:
                raise MalformedVendorResponseError(
                    f"{context}: no delisting date field found for {code!r} — "
                    "vendor schema assumption needs correcting against a live response"
                )
            out.append(
                DelistedSecurity(
                    symbol=code,
                    name=name,
                    delisted_date=_parse_date(delisted_date_raw, context),
                    last_price_date=_parse_date(last_price_date_raw, context),
                    source_vendor=VENDOR_NAME,
                )
            )
        return out

    def fetch_listed_universe(self, exchange: Optional[str] = None
                              ) -> list[ListedInstrument]:
        """Every instrument the exchange currently lists — the whole list.

        **No filtering happens here, and that is the point.** The catalogue
        this feeds exists so that instrument selection is derived from stated
        criteria rather than chosen, and a fetch that quietly dropped types or
        applied a name filter would reintroduce the selection it exists to
        remove. Filtering is the shortlist layer's job, where the criteria are
        written down and checkable.

        Same endpoint as `fetch_delisted_universe` without `delisted=1`, so
        the two are complements over one vendor surface rather than two
        independent mappings.
        """
        self._check_verification_gate()
        context = "fetch_listed_universe"
        payload = self._client.get(
            f"{EODHD_BASE_URL}/exchange-symbol-list/{exchange or self._exchange_suffix}",
            params={"api_token": self._api_key, "fmt": "json"},
        )
        if not isinstance(payload, list):
            raise MalformedVendorResponseError(f"{context}: response not a list")

        out = []
        for row in payload:
            code = _require(row, "Code", str, context)
            # `Type` decides which screening route an instrument takes (§4's
            # issuer ratios versus an inherited index methodology), so a row
            # without one cannot be routed and must not be guessed at.
            instrument_type = row.get("Type")
            if not instrument_type:
                raise MalformedVendorResponseError(
                    f"{context}: {code!r} carries no Type — an instrument "
                    "whose type is unknown cannot be routed to a screening "
                    "method, and defaulting it would pick one silently"
                )
            isin = row.get("Isin") or None
            out.append(
                ListedInstrument(
                    symbol=code,
                    name=row.get("Name") or code,
                    country=row.get("Country") or "",
                    exchange=row.get("Exchange") or "",
                    currency=row.get("Currency") or "",
                    instrument_type=instrument_type,
                    isin=isin,
                    source_vendor=VENDOR_NAME,
                )
            )
        return out

    def resolve_symbol(self, query: str) -> SymbolResolution:
        context = f"resolve_symbol({query})"
        payload = self._client.get(
            f"{EODHD_BASE_URL}/search/{query}",
            params={"api_token": self._api_key, "fmt": "json"},
        )
        if not isinstance(payload, list):
            raise MalformedVendorResponseError(f"{context}: response not a list")
        if not payload:
            raise InvalidSymbolError(
                f"{query!r} did not resolve to any known symbol — distinct "
                "from a valid delisted security legitimately returning no "
                "price data for some other reason"
            )
        first = payload[0]
        code = _require(first, "Code", str, context)
        exchange = first.get("Exchange")
        return SymbolResolution(
            query=query,
            resolved_symbol=code,
            exchange=exchange,
            is_delisted=bool(first.get("isDelisted", False)),
        )

    def smoke_test(self) -> None:
        """Cheap, fast connectivity+auth check — the `/user` endpoint
        returns account/quota info and costs no data-request quota."""
        payload = self._client.get(
            f"{EODHD_BASE_URL}/user", params={"api_token": self._api_key, "fmt": "json"}
        )
        if not isinstance(payload, dict):
            raise MalformedVendorResponseError(
                "smoke_test: /user did not return the expected object"
            )
