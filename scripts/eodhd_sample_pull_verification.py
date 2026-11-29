"""
EODHD sample-pull verification — Module 3 Step 2.

Runs the three named sample-pull checks against the LIVE EODHD API using
`EodhdAdapter` directly, with `bypass_verification_gate=True`: this run IS
the verification the gate exists to require, so it cannot be gated behind
its own not-yet-existing result (see verification_gate.py's docstring).

  * Lehman Brothers (LEH.US, 2007-2008) - delisted-security coverage
  * J.C. Penney (JCP.US, 2019-2020)     - delisted-security coverage
  * Apple (AAPL.US, Aug 2020 split)     - adjusted-close scaling sanity check

This script fetches and prints the actual returned data for each check.
It does NOT decide pass/fail on its own beyond a basic sanity heuristic
(non-empty data in range) - per the master prompt, that determination
belongs to a human reviewing the actual returned data. Log the result
(with this script's printed output) at the real document location before
any STRATEGY_HISTORY.md checkbox is ticked.

Does not retry a failed check - each fetch is called exactly once. The
underlying VendorHttpClient still has its own bounded retry for transient
connection failures (timeout/429/5xx); that is connection-level resilience,
a different thing from retrying a correctness verdict.

Usage:
    python scripts/eodhd_sample_pull_verification.py

Key is read from the EODHD_API_KEY environment variable if set, otherwise
parsed directly from the repo-root .env file (git-ignored, never
committed). The key is never printed by this script.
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
        "root. Add it to .env (already .gitignore'd) before running this "
        "script.",
        file=sys.stderr,
    )
    sys.exit(1)


def _print_bars(bars, limit=5):
    print(f"    {len(bars)} bars returned")
    for bar in bars[:limit]:
        print(f"      {bar.date}  close={bar.close:<12} adjusted_close={bar.adjusted_close}")
    if len(bars) > limit * 2:
        print("      ...")
    for bar in bars[-limit:]:
        print(f"      {bar.date}  close={bar.close:<12} adjusted_close={bar.adjusted_close}")


def check_delisted_coverage(adapter, symbol, start, end, label):
    print(f"\n=== {label}: {symbol}, {start} .. {end} (delisted-security coverage) ===")
    try:
        bars = adapter.fetch_ohlcv(symbol, start, end)
    except DataVendorError as exc:
        print(f"  FETCH FAILED: {type(exc).__name__}: {exc}")
        return False
    if not bars:
        print("  NO DATA RETURNED - treat as a failure, not as 'ticker doesn't exist'.")
        return False
    _print_bars(bars)
    print(f"  provisional check: {len(bars)} bars present, latest bar "
          f"{max(b.date for b in bars)} (a delisted security's data is EXPECTED "
          f"to stop near its actual delisting date, not extend to the end of "
          f"the requested window - that is the coverage this check wants, not "
          f"a failure). Whether the trend/date actually matches the known real "
          f"event is for a human to judge from the printed data above.")
    return bool(bars)


def check_aapl_split(adapter, start, end):
    print(f"\n=== AAPL.US, {start} .. {end} (Aug 2020 split - adjusted-close scaling) ===")
    try:
        bars = adapter.fetch_ohlcv("AAPL", start, end)
        actions = adapter.fetch_corporate_actions("AAPL", start, end)
    except DataVendorError as exc:
        print(f"  FETCH FAILED: {type(exc).__name__}: {exc}")
        return False
    if not bars:
        print("  NO DATA RETURNED.")
        return False
    _print_bars(bars, limit=len(bars))
    splits = [a for a in actions if a.action_type == "split"]
    print(f"\n  corporate actions in range: {len(actions)} total, {len(splits)} split(s)")
    for a in actions:
        print(f"    {a.ex_date}  {a.action_type}  split_factor={a.split_factor}  "
              f"dividend_amount={a.dividend_amount}")
    found_2020_split = any(a.ex_date == date(2020, 8, 31) and a.action_type == "split"
                            for a in splits)
    print(f"  provisional check: 2020-08-31 4-for-1 split present in returned actions: "
          f"{found_2020_split}")
    return bool(bars) and found_2020_split


def main():
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    api_key = _load_env_key()
    adapter = EodhdAdapter(api_key=api_key, bypass_verification_gate=True)

    print("Running startup connectivity smoke test...")
    try:
        adapter.smoke_test()
        print("  smoke test OK")
    except DataVendorError as exc:
        print(f"  SMOKE TEST FAILED: {type(exc).__name__}: {exc}")
        sys.exit(1)

    results = {}
    results["Lehman Brothers"] = check_delisted_coverage(
        adapter, "LEH", date(2007, 1, 1), date(2008, 12, 31), "Lehman Brothers"
    )
    results["J.C. Penney"] = check_delisted_coverage(
        adapter, "JCP", date(2019, 1, 1), date(2020, 12, 31), "J.C. Penney"
    )
    results["AAPL split"] = check_aapl_split(adapter, date(2020, 8, 1), date(2020, 9, 15))

    print("\n" + "=" * 60)
    print("SUMMARY (provisional - human review of the data above decides the real verdict)")
    for name, ok in results.items():
        print(f"  {name}: {'looks OK' if ok else 'NEEDS REVIEW / LOOKS LIKE A FAILURE'}")
    print("=" * 60)
    print(
        "\nDo not tick any STRATEGY_HISTORY.md §18 box from this summary alone.\n"
        "Log the actual data printed above at the real document location first,\n"
        "dated, per Module-3-market-data-spec.md's convention - the box gets\n"
        "checked because the log entry exists, not the other way around."
    )


if __name__ == "__main__":
    main()
