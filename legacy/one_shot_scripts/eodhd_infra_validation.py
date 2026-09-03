"""
Module 3 / EODHD infrastructure validation — Lehman/JCP/AAPL as a
PLACEHOLDER dataset, explicitly NOT production wave-1 data.

Real wave-1 backfill is on hold (open item #35, vault open-items.md):
the strategy scorecard screens candidates at asset-class level only and
names no actual tickers for any of the 20 wave-1 candidates. This script
validates the pipeline itself — fetch, storage, write-then-read-back,
reconciliation, point-in-time reconstruction — against three names already
verified in Step 2 (STRATEGY_HISTORY.md #19), so that proving the
infrastructure works doesn't wait on the instrument-specification gap
being closed.

Unlike the sample-pull verification script, this one runs the adapter in
its normal GATED mode (bypass_verification_gate=False) with EODHD
registered as verified — proving the production gate-check path itself
works, not just the bypass path used to produce the verification in the
first place.

Data is written to data/infra_validation/eodhd/ — a directory whose own
README states plainly this is not wave-1 production data.

Usage:
    python scripts/eodhd_infra_validation.py
"""

from __future__ import annotations

import os
import sys
from datetime import date
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from adaptive_apex.data_vendors.eodhd_adapter import EodhdAdapter  # noqa: E402
from adaptive_apex.data_vendors.exceptions import DataVendorError  # noqa: E402
from adaptive_apex.data_vendors.pit_reconstructor import reconstruct  # noqa: E402
from adaptive_apex.data_vendors.quality_checks import (  # noqa: E402
    flag_return_outliers,
    reconcile_coverage,
)
from adaptive_apex.data_vendors.storage import (  # noqa: E402
    load_actions,
    load_bars,
    store_actions,
    store_bars,
)
from adaptive_apex.data_vendors.verification_gate import (  # noqa: E402
    VendorVerificationRegistry,
)

DATA_ROOT = REPO_ROOT / "data" / "infra_validation"
VENDOR = "eodhd"


def _load_env_key() -> str:
    key = os.environ.get("EODHD_API_KEY")
    if key:
        return key
    env_path = REPO_ROOT / ".env"
    if env_path.exists():
        for line in env_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            name, _, value = line.partition("=")
            if name.strip() == "EODHD_API_KEY":
                return value.strip()
    print(
        "EODHD_API_KEY not found in the environment or in .env at the repo "
        "root.",
        file=sys.stderr,
    )
    sys.exit(1)

CANDIDATES = [
    ("LEH", date(2007, 1, 1), date(2008, 12, 31)),
    ("JCP", date(2019, 1, 1), date(2020, 12, 31)),
    ("AAPL", date(2020, 6, 1), date(2020, 10, 31)),
]


def validate_symbol(adapter, symbol, start, end):
    print(f"\n=== {symbol}: {start} .. {end} ===")

    bars = adapter.fetch_ohlcv(symbol, start, end)
    actions = adapter.fetch_corporate_actions(symbol, start, end)
    print(f"  fetched {len(bars)} bars, {len(actions)} corporate action(s)")

    n_bars = store_bars(DATA_ROOT, VENDOR, symbol, bars)
    n_actions = store_actions(DATA_ROOT, VENDOR, symbol, actions)
    print(f"  stored + write-then-read-back verified: {n_bars} bars, {n_actions} actions")

    reloaded_bars = load_bars(DATA_ROOT, VENDOR, symbol)
    reloaded_actions = load_actions(DATA_ROOT, VENDOR, symbol)
    assert reloaded_bars == sorted(bars, key=lambda b: b.date)
    assert reloaded_actions == sorted(actions, key=lambda a: a.ex_date)
    print("  reload-from-disk equality check: OK")

    findings = reconcile_coverage(
        symbol, reloaded_bars,
        vendor_first_available=min(b.date for b in bars),
        vendor_last_available=max(b.date for b in bars),
    )
    print(f"  reconciliation findings against the fetched range: {findings or 'none'}")

    outliers = flag_return_outliers(reloaded_bars)
    print(f"  return-outlier scan: {len(outliers)} flagged "
          f"{'(expected for a bankruptcy collapse)' if outliers else ''}")
    for o in outliers[:5]:
        print(f"    {o.date}: {o.prior_close} -> {o.close} ({o.pct_change:.1%})")

    return reloaded_bars, reloaded_actions


def validate_pit_reconstruction(aapl_bars, aapl_actions):
    """Confirm the real 2020-08-31 split (factor 4.0, ~75% price-scale jump)
    does not leak into a reconstruction as of a date before it. AAPL also
    had a real dividend (ex-date 2020-08-07, $0.205) in this window, which
    correctly DOES apply at this as_of (it's before it) — a small ~0.06%
    adjustment. So the right check is "no split-sized jump", not "no
    adjustment at all"; asserting the latter was this script's own bug on
    first run, not a pipeline defect - left as a comment so it isn't
    silently repeated."""
    print("\n=== AAPL point-in-time reconstruction check (real fetched data) ===")
    as_of_before_split = date(2020, 8, 20)
    result = reconstruct("AAPL", as_of_before_split, aapl_bars, aapl_actions)
    max_abs_pct_diff = max(
        (abs(b.adjusted_close - b.close) / b.close for b in result if b.close), default=0.0
    )
    print(f"  reconstructed {len(result)} bars as of {as_of_before_split} "
          f"(before the real 2020-08-31 split, after the real 2020-08-07 dividend)")
    print(f"  max |adjusted_close - close| / close across the reconstruction: "
          f"{max_abs_pct_diff:.4%} (expect small/dividend-scale, e.g. well under 5% - "
          f"a split-sized leak would show ~75%)")
    return max_abs_pct_diff < 0.05


def main():
    api_key = _load_env_key()

    verification_registry = VendorVerificationRegistry()
    verification_registry.register_verified(
        VENDOR, date(2026, 7, 31), log_ref="STRATEGY_HISTORY.md#19"
    )
    adapter = EodhdAdapter(
        api_key=api_key, verification_registry=verification_registry
    )

    results = {}
    aapl_bars = aapl_actions = None
    for symbol, start, end in CANDIDATES:
        try:
            bars, actions = validate_symbol(adapter, symbol, start, end)
            results[symbol] = "OK"
            if symbol == "AAPL":
                aapl_bars, aapl_actions = bars, actions
        except DataVendorError as exc:
            print(f"  FAILED: {type(exc).__name__}: {exc}")
            results[symbol] = "FAILED"

    if aapl_bars is not None:
        results["AAPL PIT reconstruction"] = (
            "OK" if validate_pit_reconstruction(aapl_bars, aapl_actions) else "FAILED"
        )

    print("\n" + "=" * 60)
    print("INFRASTRUCTURE VALIDATION SUMMARY (placeholder data, not wave-1)")
    for name, status in results.items():
        print(f"  {name}: {status}")
    print("=" * 60)
    print(f"\nData written to {DATA_ROOT} — see its README.md before reusing "
          "this directory for anything else.")


if __name__ == "__main__":
    main()
