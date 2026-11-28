# Adding a new data-vendor adapter

See `docs/data-vendor-adapter-design.md` for the interface rationale. This
is the mechanical runbook for onboarding a vendor after EODHD — Norgate is
the next live candidate, and this doc is written generically enough to fit
it or any other read-only historical-data vendor.

## 1. Implement the interface

Subclass `adaptive_apex.data_vendors.base.MarketDataAdapter`:

- `fetch_ohlcv(symbol, start, end) -> list[CanonicalBar]`
- `fetch_corporate_actions(symbol, start, end) -> list[CorporateAction]`
- `fetch_delisted_universe(as_of) -> list[DelistedSecurity]`
- `resolve_symbol(query) -> SymbolResolution`
- `smoke_test() -> None`
- a `capabilities: VendorCapabilities` attribute, declared honestly — see
  step 2

Use `adaptive_apex.data_vendors.http_client.VendorHttpClient` for the
underlying HTTP calls rather than reimplementing retry/timeout/redaction —
that plumbing is shared, not per-vendor.

Wire the verification gate the same way `EodhdAdapter` does: accept a
`verification_registry: VendorVerificationRegistry` (or an explicit
`bypass_verification_gate=True`, reserved for that vendor's own sample-pull
verification script) and call `require_verified(vendor_name)` at the top of
every method that performs a real vendor-side fetch of data intended for
backtesting — `fetch_ohlcv`, `fetch_corporate_actions`,
`fetch_delisted_universe`.

Parse vendor JSON responses strictly: a missing or wrong-typed field should
raise `MalformedVendorResponseError`, never default to a placeholder value.

## 2. Declare capabilities and add config/secrets

Set `full_backfill`, `incremental_refresh`, `delisted_lookup`,
`point_in_time_constituents`, `fundamentals` on the new
`VendorCapabilities` instance — each one stated from an actual check of
what the vendor's product/API supports, not assumed. If a capability is
genuinely unknown at onboarding time, that is itself a finding to report,
not a flag to guess at.

Load the API key (or, for Norgate specifically, note the NDU background
service dependency instead of a key) from an environment variable or a
git-ignored local secrets file — never hardcoded, never logged. Confirm
`.gitignore` actually excludes wherever the secret lives before the first
commit that touches it.

## 3. Run the shared robustness test suite

`tests/test_vendor_http_client.py` already exercises `VendorHttpClient`
generically (auth failure, rate limit, timeout, dropped connection,
malformed response, retry bound, key redaction) — a vendor built on that
client inherits this coverage without rewriting it. Add adapter-specific
parsing tests the way `tests/test_eodhd_adapter.py` does: canonical-bar
mapping, invalid-symbol vs. verified-empty-delisted-security, and
truncation detection, all against a fake injected HTTP client — no live
key required for any of this.

## 4. Design and run this vendor's own data-correctness checks

The *category* is fixed, chosen the way Lehman/JCP/AAPL were chosen for
EODHD:

- a delisted-security coverage check (a security that stopped trading and
  would be silently invisible under a survivorship-biased feed)
- an adjustment-sanity check (a security with a known, well-documented
  split or dividend, to confirm the vendor's numbers scale as expected)

The specific tickers/dates are chosen per vendor — pick names and events
this vendor can actually attest to, the same way EODHD's three were picked
against its own documented coverage.

Also run, against this vendor, the same point-in-time correctness checks
already built for EODHD (`tests/test_pit_reconstructor.py`'s pattern):
confirm a corporate action dated after a simulated `as_of` does not leak
into that `as_of`'s reconstructed series, using this vendor's own raw
close + corporate-action data through `pit_reconstructor.reconstruct`
(vendor-agnostic — no changes needed there for a new vendor).

## 5. Register with the vendor registry

Add a `<vendor>_LICENSE` (`VendorLicense`: redistribution_allowed,
internal_use_only, export_restrictions, source_ref, notes) and wire it into
`adaptive_apex/data_vendors/default_registry.py::build_default_vendor_registry`
alongside EODHD's entry. This is the one place that changes — no pipeline
internals need touching elsewhere.

Do the licensing research *before* writing the metadata, not after — every
vendor evaluated in this programme so far (AlgoSeek, Alpaca, Tradier,
QuantConnect) needed its own manual pass. Cite the actual terms-of-service
source; don't carry over EODHD's conservative placeholder values as if
they were confirmed for a different vendor.

## 6. Log the result

Once the vendor's sample-pull checks (step 4) pass, log the dated result —
per-sample, with the actual returned data, not a pass/fail summary — at the
location `Module-3-market-data-spec.md` calls out for this. Only then call
`VendorVerificationRegistry.register_verified(vendor, verified_date,
log_ref)` on the registry instance the pipeline actually uses. Nothing
calls this automatically; it is a deliberate human act tied to a real,
already-existing log entry, same as `EligibilityRegistry.register()` never
auto-approves a record.
