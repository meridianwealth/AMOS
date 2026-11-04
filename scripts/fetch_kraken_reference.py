"""EDGE fetch: Kraken's current USD prices as the identity-check
reference snapshot (ledger addendum 226).

One public Ticker call; writes data/cache/kraken_reference_prices.json.
This is the EDGE of the determinism rule: the fetch reads the venue once
here; every consumer (sentinel identity check, creation's gate) reads
the SNAPSHOT — no decision path calls a venue. Absence of the snapshot
means the identity check reports a NAMED gap, never a silent verdict.

The creation loop refreshes it at each sweep's start since CL-552; this is the by-hand route.
Run: python scripts/fetch_kraken_reference.py
"""

from __future__ import annotations

import datetime as _dt
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)


def main() -> int:
    from adaptive_apex.data_vendors import kraken_reference as KR
    prices = KR.fetch_prices()
    out = KR.write_snapshot(REPO, prices, _dt.date.today().isoformat())
    print(f"wrote {len(prices)} reference prices to {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
