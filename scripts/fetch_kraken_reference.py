"""EDGE fetch: Kraken's current USD prices as the identity-check
reference snapshot (ledger addendum 226).

One public Ticker call; writes data/cache/kraken_reference_prices.json.
This is the EDGE of the determinism rule: the fetch reads the venue once
here; every consumer (sentinel identity check, creation's gate) reads
the SNAPSHOT — no decision path calls a venue. Absence of the snapshot
means the identity check reports a NAMED gap, never a silent verdict.

Run: python scripts/fetch_kraken_reference.py   (cron-able beside the
nightly; staleness of the snapshot itself is stamped in fetched_on).
"""

from __future__ import annotations

import datetime as _dt
import json
import os
import sys
import urllib.request

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(REPO, "data", "cache", "kraken_reference_prices.json")


def get(url: str) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": "amos-edge"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode())


def main() -> int:
    pairs = get("https://api.kraken.com/0/public/AssetPairs")["result"]
    tick = get("https://api.kraken.com/0/public/Ticker")["result"]
    prices = {}
    for key, p in pairs.items():
        ws = p.get("wsname", "")
        if not ws.endswith("/USD") or key not in tick:
            continue
        base = ws.split("/")[0]
        base = {"XBT": "BTC", "XDG": "DOGE"}.get(base, base)
        try:
            prices[f"{base}-USD"] = float(tick[key]["c"][0])
        except (KeyError, ValueError, IndexError):
            continue
    payload = {
        "fetched_on": _dt.date.today().isoformat(),
        "venue": "kraken",
        "source": "public Ticker (last trade close)",
        "prices": prices,
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, sort_keys=True, indent=1)
    print(f"wrote {len(prices)} reference prices to {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
