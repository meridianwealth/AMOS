# Data-vendor adapter interface — design doc

Status: **ratified 2026-07-30** (chat approval, standing practice — see session
history). First implementation: EODHD. Second candidate in view: Norgate
(not yet built against).

This is new architecture, not a restatement of anything already in ARCH-06 —
no data-vendor-adapter pattern existed anywhere in the repo or vault before
this doc. It is scoped to **read-only historical market data vendors only**.

## Relationship to ARCH-06

`ARCH-06-COMP-009` ("Provider Adapter and Reconciler") bundles data and
broker adapters as one conceptual component: *"Own data/broker adapters,
execution verification, order/position/balance/risk reconciliation,
compensation and provider health."* This package (`adaptive_apex/data_vendors/`)
is the data-side implementation of that same component. It does **not**
share a code shape with `adaptive_apex/execution/live_adapter_base.py`
(the broker-side ABC: `connect`, `submit_order`, `get_order_status`, ...) —
a historical-OHLCV fetch and an order-routing call have nothing in common to
abstract over. The two live under the same architectural component by name,
different interfaces by necessity. Flagged explicitly rather than silently
unified or silently kept apart.

## Why this needed a design pass rather than just code

Before writing anything, the codebase's own registry pattern was checked
(`execution/cost_registry.py::CostRegistry`, `compliance/eligibility_registry.py::EligibilityRegistry`)
and matched deliberately: dataclass value objects, `register()`/`resolve()`,
a dedicated `<Domain>Absent` exception on missing records (never a default),
every time-varying lookup takes an explicit `as_of`, a `lookup_trail` for
provenance, and a module-level `build_default_*()` factory.

## Interface

### Value objects (`adaptive_apex/data_vendors/base.py`)

```
CanonicalBar(symbol, date, open, high, low, close, adjusted_close, volume, source_vendor)
CorporateAction(symbol, ex_date, action_type: "split"|"dividend", split_factor: float|None, dividend_amount: float|None, source_vendor)
DelistedSecurity(symbol, name, delisted_date, last_price_date, source_vendor)
SymbolResolution(query, resolved_symbol, exchange, is_delisted)
VendorCapabilities(full_backfill: bool, incremental_refresh: bool, delisted_lookup: bool, point_in_time_constituents: bool, fundamentals: bool)
```

`source_vendor` is metadata only. Downstream consumers (`RuntimePipeline`,
`CostModel`, the backtester) never branch on it — only the adapter's own
translation code is vendor-aware.

### `MarketDataAdapter(ABC)`

```
fetch_ohlcv(symbol, start: date, end: date) -> list[CanonicalBar]
fetch_corporate_actions(symbol, start: date, end: date) -> list[CorporateAction]
fetch_delisted_universe(as_of: date) -> list[DelistedSecurity]
resolve_symbol(query: str) -> SymbolResolution
smoke_test() -> None                    # raises on failure; no return value carries meaning
capabilities: VendorCapabilities        # instance attribute, declared not inferred
```

**Why `fetch_ohlcv` has no `as_of` and `fetch_delisted_universe` does —
resolved explicitly, not left inconsistent.** A vendor API answers "give me
the history for this fixed range" — the range's own start/end dates already
pin it; there's no different answer depending on "when you ask" because
retrieval doesn't change with computation date. `fetch_delisted_universe`
*is* a lookup whose answer depends on when you ask ("which names count as
delisted as of X"), same as the cost/eligibility registries. That is a
real distinction, not an inconsistency — but it means the interface was
originally missing the one place `as_of` genuinely does matter for OHLCV
data: **adjusted-close reconstruction**. See below.

### Point-in-time reconstruction (`adaptive_apex/data_vendors/pit_reconstructor.py`)

EODHD's (and every vendor's) `adjusted_close` is computed retroactively
across the *entire* history using every split/dividend known **today** —
there is no vendor endpoint that answers "what would the adjusted series
have shown as of a past date." That has to be computed from raw components,
which means the adapter must expose the raw inputs separately:

- `fetch_ohlcv` returns raw `close` **and** the vendor's current
  (fully-retroactive) `adjusted_close` — the latter is stored only for the
  vendor's own sanity checks (e.g. the AAPL 2020 split), never fed to a
  backtest directly.
- `fetch_corporate_actions` returns the raw split/dividend events with their
  own dates — the actual point-in-time-relevant input.

`PointInTimeReconstructor.reconstruct(symbol, as_of, bars, actions) ->
list[CanonicalBar]` filters `actions` to `ex_date <= as_of`, recomputes the
adjustment factor from only those, and returns the series as it was
actually knowable at `as_of`. **This is where `as_of` lives for OHLCV data —
one layer above the raw adapter fetch, not on the fetch itself** — because
no vendor call can answer the point-in-time question directly; it has to be
derived from stored raw data at query time.

### Exceptions (`adaptive_apex/data_vendors/exceptions.py`)

Mirrors the `<Domain>Absent` / `<Domain>Misuse` convention already used by
`CostScheduleAbsent`/`CostRegistryMisuse` and `EligibilityAbsent`/`RegistryMisuse`:

```
DataVendorError                        # base
VendorAuthenticationError              # invalid/expired key — never confused with empty data
VendorRateLimitError(retry_after_seconds)
VendorTimeoutError                     # no response within the configured window
VendorConnectionDroppedError           # connection reset/dropped mid-request — distinct from timeout
MalformedVendorResponseError           # invalid JSON or unexpected schema
TruncatedVendorDataError               # fewer rows than the requested range implies
InvalidSymbolError                     # clearly-invalid ticker — distinct from a valid delisted security with no data
VendorCapabilityAbsent                 # registry lookup for an unregistered vendor
VendorVerificationAbsent               # gate: no logged sample-pull verification for this vendor
```

`VendorTimeoutError` vs `VendorConnectionDroppedError` were originally going
to collapse into one "connection failure" type. They're kept distinct
because they're mechanically different failure modes (`requests.Timeout` vs
`requests.ConnectionError`/reset) with different diagnostic value, and the
robustness checklist tests them as separate named cases.

### Shared plumbing (`adaptive_apex/data_vendors/http_client.py`)

One client used by every adapter: bounded retry/backoff (429 and 5xx only,
never unbounded), a timeout on every call, and key redaction applied to any
exception or log line before it leaves this module. Retry policy and
redaction are implemented once here, not per-adapter.

### Registry (`adaptive_apex/data_vendors/registry.py`)

```
VendorLicense(redistribution_allowed, internal_use_only, export_restrictions, source_ref, notes)
VendorRegistry.register(name, adapter_class, capabilities, license)
VendorRegistry.resolve(name) -> adapter instance      # raises VendorCapabilityAbsent if unregistered
```

### Verification gate (`adaptive_apex/data_vendors/verification_gate.py`)

Coded equivalent of the `STRATEGY_HISTORY.md` §18 checklist item, following
`EligibilityRegistry`'s "absence is not permission" shape exactly:

```
VendorVerificationRegistry.register_verified(vendor, verified_date, log_ref)   # called manually, once the real log entry exists
VendorVerificationRegistry.resolve(vendor) -> VerificationRecord              # raises VendorVerificationAbsent if nothing registered
```

Any adapter fetch beyond the three sample-pull calls made directly against
the raw HTTP client (which *are* the verification, and therefore cannot be
gated behind their own not-yet-existing result) must check this registry
first. Nothing calls `register_verified` automatically — it is a deliberate,
logged, human act, same as `EligibilityRegistry.register()` never
auto-approves.

## Capability declaration — EODHD, stated not assumed

```
VendorCapabilities(
    full_backfill=True,
    incremental_refresh=True,
    delisted_lookup=True,
    point_in_time_constituents=False,   # EODHD DOES offer point-in-time S&P 500
                                         # constituents (Jan 2000+, 200+ tracked
                                         # changes) — not wired up in this pass
                                         # because wave-1's 11 rows are individual-
                                         # security backtests needing delisted-
                                         # ticker coverage only, not index-
                                         # membership reconstruction. Revisit if a
                                         # future wave-1 candidate is index-dependent.
    fundamentals=False,                 # fundamentals tier was not purchased
                                         # (Module-3-market-data-spec.md Part C) —
                                         # vendor limitation is Apex's own tier
                                         # choice, not EODHD's product limit.
)
```

## Storage (`adaptive_apex/data_vendors/storage.py`)

CSV, not parquet — data volume doesn't justify parquet's advantages here,
and CSV keeps write-then-read-back verification simple during build/debug.

```
data/market_data/<vendor>/<symbol>_bars.csv
    columns: date,open,high,low,close,adjusted_close,volume
data/market_data/<vendor>/<symbol>_actions.csv
    columns: ex_date,action_type,split_factor,dividend_amount
data/market_data/<vendor>/delisted_universe.json
    point-in-time delisted-ticker snapshot, dated
```

**Refined during implementation, noted here rather than left silently
different from what was ratified:** bars and corporate actions are two
files, not one row shape with `split_factor`/`dividend` columns mostly
empty. `CanonicalBar` (a daily record) and `CorporateAction` (a dated event)
are genuinely distinct things — forcing them into one CSV row means every
non-action day carries two meaningless empty columns. Same ratified
decision (CSV, this directory), one file-layout detail corrected before it
shipped.

Deliberately separate from the existing `data/*.csv` convention
(`BTCUSDT_1d_full.csv` etc., read by `CSVReplayAdapter`) — that convention
has no `adjusted_close`/delisted concept and is wired specifically to the
single-symbol Kraken live-trading replay path. Overloading it would mean two
unrelated things sharing one schema; a new, separate location keeps them apart.

Every ingest run: write, then read back and compare field-by-field against
what the API actually returned before the run is considered successful.
Writes go to a temp file and atomically rename on success — a crash mid-write
leaves the previous good file in place, never a half-written one masquerading
as complete. Re-running a fetch/store cycle is safe by default: idempotent,
never duplicating rows or silently overwriting verified-good data with a
partial re-fetch.

## What is explicitly out of scope for this pass

- Norgate or any other vendor's adapter — this doc is EODHD's design,
  written so a second vendor conforms to the same interface, not built now.
- Point-in-time index constituents (see capability declaration above).
- Fundamentals data (tier not purchased).
- S049/CSI Data.
- Anything touching G1/Sharia eligibility gating.
