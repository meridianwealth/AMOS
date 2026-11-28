"""Snapshot WHERE each US ticker is listed (F04 / CL-571, R-CL571-1 clause 4).

    py -3.14 scripts/fetch_us_listing_venues.py

Writes data/cache/catalogue_us_listing.json: one metered EODHD call to the
exchange symbol list of the virtual US exchange, whose rows name each ticker's
own `Exchange` (NYSE, NASDAQ, PINK, OTCQX and so on) and `Type`. A universe row
says `.US` for a NYSE stock and a pink-sheet ADR alike, and no other record the
estate keeps tells them apart, so this is what `series/range_input.py` reads to
exclude an over-the-counter name. A name absent from it is not read as listed.

The list is TODAY's listing and not a history: a name that moved venue reads
under its current one. A key that is missing writes nothing and exits 1.
"""
from __future__ import annotations

import datetime as _dt
import json
import os
import sys
import urllib.parse
import urllib.request

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.runtime.durable_replace import write_text  # noqa: E402

OUT = os.path.join(REPO, "data", "cache", "catalogue_us_listing.json")


def _key() -> str:
    """Environment first, then the repo .env. The value is used, never printed."""
    key = os.environ.get("EODHD_API_KEY")
    if key:
        return key
    env_path = os.path.join(REPO, ".env")
    if os.path.exists(env_path):
        with open(env_path, encoding="utf-8") as fh:
            for line in fh:
                if "=" in line:
                    name, _, value = line.partition("=")
                    if name.strip() == "EODHD_API_KEY":
                        return value.strip()
    return ""


def payload_from(rows, fetched_on: str) -> dict:
    """The snapshot from the vendor's rows; a row without a code or venue is dropped."""
    venues = {}
    for row in rows:
        code = str(row.get("Code") or "").strip()
        venue = str(row.get("Exchange") or "").strip()
        if code and venue:
            venues[code] = {"exchange": venue, "type": str(row.get("Type") or "").strip()}
    return {"fetched_on": fetched_on,
            "source": "eodhd exchange-symbol-list/US (1 metered call)",
            "venues": venues}


def main() -> int:
    key = _key()
    if not key:
        print("no EODHD_API_KEY in the environment or .env: listing snapshot not written")
        return 1
    url = ("https://eodhd.com/api/exchange-symbol-list/US?fmt=json&"
           + urllib.parse.urlencode({"api_token": key}))
    req = urllib.request.Request(url, headers={"User-Agent": "amos-range-input"})
    with urllib.request.urlopen(req, timeout=120) as r:
        rows = json.loads(r.read().decode())
    payload = payload_from(rows, _dt.date.today().isoformat())
    write_text(OUT, json.dumps(payload, indent=0, sort_keys=True))
    print(f"wrote {len(payload['venues'])} tickers to {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
