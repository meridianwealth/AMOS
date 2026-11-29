"""EDGE fetch: vendor catalogue snapshots for discovery (addendum 231).

Writes:
* data/cache/catalogue_forex.json — the EODHD FOREX symbol list (one
  metered call; needs EODHD_API_KEY in the environment, never logged).
* data/cache/catalogue_spus.json is NOT written here in v1 — certified
  holdings pages have no stable machine endpoint on this subscription;
  the snapshot is written by a verification session with its date and
  source stamped (first: 2026-09-09, top-25 by weight, live-verified).
  When a stable CSV endpoint is confirmed, it joins this script.

Edge-of-determinism: consumers read the SNAPSHOTS; no decision path
calls a vendor. Absent snapshot -> discovery reports a NAMED gap.
"""

from __future__ import annotations

import datetime as _dt
import json
import os
import sys
import urllib.parse
import urllib.request

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(REPO, "data", "cache", "catalogue_forex.json")


def _key() -> str:
    """Environment first, then the repo .env (the estate's standing
    pattern). The value is used, never printed or logged."""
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


def main() -> int:
    for _stream in (sys.stdout, sys.stderr):   # UTF-8 on a pipe (CL-981); stdlib-only script
        if hasattr(_stream, "reconfigure"):
            _stream.reconfigure(encoding='utf-8', errors='backslashreplace')
    key = _key()
    if not key:
        print("no EODHD_API_KEY in the environment or .env — forex "
              "catalogue snapshot not refreshed (discovery will name "
              "the gap)")
        return 1
    url = ("https://eodhd.com/api/exchange-symbol-list/FOREX?fmt=json&"
           + urllib.parse.urlencode({"api_token": key}))
    req = urllib.request.Request(url, headers={"User-Agent": "amos-edge"})
    with urllib.request.urlopen(req, timeout=60) as r:
        rows = json.loads(r.read().decode())
    pairs = sorted({str(row.get("Code", "")).strip()
                    for row in rows
                    if len(str(row.get("Code", "")).strip()) == 6})
    payload = {"fetched_on": _dt.date.today().isoformat(),
               "source": "eodhd exchange-symbol-list/FOREX (1 metered call)",
               "pairs": pairs}
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=1)
    print(f"wrote {len(pairs)} pairs to {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
