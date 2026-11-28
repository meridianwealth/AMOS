"""The venue reference snapshot the identity gate compares against, and its age (F14 / CL-552).

THE GAP. `data/cache/kraken_reference_prices.json` was taken by hand on 2026-09-09 and never refreshed
or aged, against a fixed 3x tolerance. A coin that moved 3x in two months reads as a wrong coin, a wrong
coin near a stale price reads as right, and a refusal did not say how old its reference was.

Here: one public Ticker call, from the EDGE only (the creation loop's sweep start, or
`scripts/fetch_kraken_reference.py`), never a decision path. Every consumer still reads the snapshot. A
failed fetch leaves the old snapshot standing, and a refusal against it says how old it is.
"""
from __future__ import annotations

import datetime as _dt
import json
import os
import urllib.request
from typing import Callable, Optional, Tuple

REL = os.path.join("data", "cache", "kraken_reference_prices.json")
#: How old the snapshot may be before the sweep refreshes it. CHOSEN A PRIORI: one day, the same
#: cadence as the aux feeds beside it, and the sweep runs often enough for no finer one to matter.
MAX_AGE_DAYS = 1
PAIRS_URL = "https://api.kraken.com/0/public/AssetPairs"
TICKER_URL = "https://api.kraken.com/0/public/Ticker"


def _get(url: str) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": "amos-edge"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode())


def fetch_prices(get: Callable[[str], dict] = _get) -> dict:
    """Instrument -> last trade close, at the venue, for its USD pairs."""
    pairs = get(PAIRS_URL)["result"]
    tick = get(TICKER_URL)["result"]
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
    return prices


def write_snapshot(root: str, prices: dict, on: str) -> str:
    from adaptive_apex.runtime.durable_replace import write_json
    path = os.path.join(root, REL)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    write_json(path, {"fetched_on": on, "venue": "kraken", "source": "public Ticker (last trade close)",
                      "prices": prices}, indent=1)
    return path


def read_snapshot(root: str) -> Tuple[dict, Optional[str]]:
    """(prices, the day it was fetched); ({}, None) when absent or unreadable."""
    from adaptive_apex.runtime.durable_replace import read_shared_text
    try:
        raw = json.loads(read_shared_text(os.path.join(root, REL), encoding="utf-8"))
    except (OSError, ValueError):
        return {}, None
    return dict(raw.get("prices") or {}), raw.get("fetched_on")


def age_days(fetched_on: Optional[str], on: str) -> Optional[int]:
    try:
        return (_dt.date.fromisoformat(str(on)[:10]) - _dt.date.fromisoformat(str(fetched_on)[:10])).days
    except (TypeError, ValueError):
        return None


def age_note(fetched_on: Optional[str], on: str) -> str:
    """The words a refusal carries, so a drift and a wrong coin can be told apart afterwards."""
    a = age_days(fetched_on, on)
    return f"reference of {fetched_on}, {a}d old" if a is not None else "reference undated"


def refresh_due(root: str, on: str, get: Callable[[str], dict] = _get) -> dict:
    """Refresh the snapshot when it is a day old. A failure is a returned row and never stops a sweep."""
    _prices, fetched_on = read_snapshot(root)
    a = age_days(fetched_on, on)
    if a is not None and a < MAX_AGE_DAYS:
        return {"due": False, "age_days": a}
    try:
        prices = fetch_prices(get)
        if not prices:
            return {"due": True, "ok": False, "age_days": a, "error": "the venue returned no USD price"}
        write_snapshot(root, prices, on)
        return {"due": True, "ok": True, "age_days": a, "prices": len(prices)}
    except Exception as exc:                                # noqa: BLE001
        return {"due": True, "ok": False, "age_days": a, "error": f"{type(exc).__name__}: {str(exc)[:120]}"}
