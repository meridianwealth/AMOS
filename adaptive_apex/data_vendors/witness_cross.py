r"""The vendor's daily close against the EXECUTING BROKER's own, recorded only: R-CL1217-1 V2c, PROVISIONAL.

F14 / CL-1217. Four steps: `research/R-CL1217-V2-broker-witness.md`. The planted run was pre-registered at
22a8a6e8 before this file existed.

THE GAP, NAMED BEFORE THE BUILD (R3)
======================================
**What is missing.** A second witness on any price the paper book stands on. `witnesses.py` lists EODHD
alone for equity and fx, and V0 (5bfcb4d1) only DECLARED that a vendor fault and a strategy result cannot
be told apart. **What the system did in its absence:** no cross-check ever ran. The live bar loop's store
(`data/loop_state/bar_ticks.jsonl`, 612 heartbeats, 0 holders on 2026-12-14) has never held a broker close.

WHAT IT DOES
============
* `cross` takes one leg's vendor closes and the broker's SETTLED daily closes, and returns one row per
  day both hold. A settled day excludes the broker's last, uncommitted candle (Kraken documents it as the
  current timeframe) and any day not yet over by the caller's `now`. Each row carries both closes, the
  difference in bp and the sources.
* `step` is the tester's daily call. For each Kraken-routed `.CC` leg it reads Kraken's public daily OHLC
  (read-only, no key, no account) and appends to `data/tester/witness_cross.jsonl`. First write wins per
  (leg, day). A later vendor close that differs is appended as `VENDOR_RESTATED`, never overwritten. A
  failed read is `FAILED` with its reason, never a zero. A leg on another venue is `SKIPPED`, named: the
  IBKR settled-daily reader is not built.
* `summary` gives the count and spread that `witnesses.book_declaration` reads.

WHAT IT DOES NOT DO (stated)
=============================
**It flags nothing.** No source found a validated daily tolerance between a composite close and a venue
close (step 2: Makarov and Schoar 2020; Schwenkler, Shah and Yang; NYSE on official against last close).
A threshold acted on would be a new number in a decision path. A per-leg bound fitted on this store is
grade E, to be pre-registered later.

**It does not cover IBKR** (the `.US` legs, ISUS/`.LSE`, IBKR FX). `broker_bars` refuses delayed IBKR data
for live use, and a settled-daily reading rule through the gateway is the next engineering step.

**Two witnesses that share an upstream error cannot see it.** No source measures this; it is stated.

DETERMINISM: no clock is read here (the caller passes `now`), the fetch is injected, and nothing is random.
"""
from __future__ import annotations

import datetime as _dt
import json
import os
import statistics
from typing import Any, Callable, Dict, List, Mapping, Optional

UTC = _dt.timezone.utc
STORE_REL = ("data", "tester", "witness_cross.jsonl")
VERSION = "witness-cross-1"
KRAKEN = "kraken"
DAILY_MIN = 1440

Fetch = Callable[[str, Mapping[str, str]], Any]


def _store(root: str) -> str:
    return os.path.join(root, *STORE_REL)


def kraken_settled(symbol: str, now: _dt.datetime, fetch: Fetch) -> Dict[str, float]:
    """{UTC day: close} of Kraken's daily candles that are SETTLED: never the last entry, and never a day
    whose end is after `now`. Raises on any read that cannot be honest (the caller records FAILED)."""
    from adaptive_apex.runtime import broker_bars as bb
    pair = bb.kraken_pair(symbol)
    body = fetch(bb.KRAKEN_OHLC_URL, {"pair": pair, "interval": str(DAILY_MIN)})
    if not isinstance(body, Mapping) or body.get("error"):
        raise bb.BrokerBarsUnavailable(f"kraken OHLC {pair}: {body.get('error') if isinstance(body, Mapping) else 'not an object'}")
    result = body.get("result")
    series = [v for k, v in (result or {}).items() if k != "last"] if isinstance(result, Mapping) else []
    if len(series) != 1 or not isinstance(series[0], list):
        raise bb.BrokerBarsUnavailable(f"kraken OHLC {pair}: expected one series")
    rows = sorted(series[0], key=lambda r: int(float(r[0])))[:-1]        # the uncommitted candle, dropped
    out = {}
    for r in rows:
        start = _dt.datetime.fromtimestamp(int(float(r[0])), UTC)
        if start + _dt.timedelta(days=1) <= now:
            out[start.date().isoformat()] = float(r[4])
    return out


def cross(symbol: str, vendor: Mapping[str, float], broker: Mapping[str, float], broker_name: str) -> List[dict]:
    """One CROSSED row per day both witnesses hold, oldest first."""
    out = []
    for day in sorted(set(vendor) & set(broker)):
        v, b = float(vendor[day]), float(broker[day])
        if v <= 0 or b <= 0:
            continue
        out.append({"symbol": symbol, "day": day, "state": "CROSSED", "vendor": "EODHD", "broker": broker_name,
                    "vendor_close": v, "broker_close": b, "diff_bp": (v / b - 1.0) * 1e4, "version": VERSION})
    return out


def _read(root: str) -> List[dict]:
    p = _store(root)
    if not os.path.exists(p):
        return []
    from adaptive_apex.governance import jsonl_rows as _jr      # CL-544: a crash's torn tail is not a row
    return list(_jr.read_rows(p).rows)


def _append(root: str, rows: List[dict]) -> None:
    if not rows:
        return
    p = _store(root)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    from adaptive_apex.governance.locked_append import open_append
    with open_append(p, "a", encoding="utf-8") as fh:
        fh.write("".join(json.dumps(r, sort_keys=True) + "\n" for r in rows))


def step(root: str, now: _dt.datetime, fetch: Fetch, legs: Mapping[str, Mapping[str, float]]) -> dict:
    """The tester's daily call: `legs` maps each paper-book symbol to its vendor {day: close}. Appends what
    is new and returns counts. Never raises: a leg that cannot be read is recorded FAILED."""
    seen: Dict[tuple, dict] = {}
    for r in _read(root):
        if r.get("state") in ("CROSSED", "VENDOR_RESTATED"):
            seen[(r["symbol"], r["day"])] = r              # the newest fact per (leg, day)
    on = now.astimezone(UTC).date().isoformat()
    new, counts = [], {"CROSSED": 0, "VENDOR_RESTATED": 0, "FAILED": 0, "SKIPPED": 0}
    for sym in sorted(legs):
        if not sym.upper().endswith(".CC"):
            new.append({"symbol": sym, "day": on, "state": "SKIPPED", "version": VERSION,
                        "why": "not Kraken-routed: the IBKR settled-daily reader not built (R-CL1217-1 V2)"})
            counts["SKIPPED"] += 1
            continue
        try:
            broker = kraken_settled(sym, now, fetch)
        except Exception as exc:                            # noqa: BLE001
            new.append({"symbol": sym, "day": on, "state": "FAILED", "version": VERSION,
                        "why": f"{type(exc).__name__}: {str(exc)[:160]}"})
            counts["FAILED"] += 1
            continue
        for r in cross(sym, legs[sym], broker, KRAKEN):
            prior = seen.get((sym, r["day"]))
            if prior is None:
                new.append(r)
                counts["CROSSED"] += 1
            elif float(prior["vendor_close"]) != r["vendor_close"]:
                new.append(dict(r, state="VENDOR_RESTATED", first_vendor_close=prior["vendor_close"]))
                counts["VENDOR_RESTATED"] += 1
            else:
                continue
            seen[(sym, r["day"])] = new[-1]
    _append(root, new)
    return counts


def summary(root: str) -> dict:
    """The count of leg-days cross-checked and the spread, per broker, from the store's first sightings."""
    first: Dict[tuple, dict] = {}
    for r in _read(root):
        if r.get("state") == "CROSSED":
            first.setdefault((r["symbol"], r["day"]), r)
    by: Dict[str, List[float]] = {}
    for r in first.values():
        by.setdefault(r["broker"], []).append(abs(float(r["diff_bp"])))
    return {"leg_days": len(first),
            "brokers": {b: {"n": len(v), "median_bp": statistics.median(v), "max_bp": max(v)} for b, v in by.items()}}


def book_legs(root: str) -> Dict[str, Dict[str, float]]:
    """{symbol: {day: close}} for every DAILY leg of the T1 paper book (the refresher's own list,
    `bar_refresh.targets`, so the two cannot disagree), each read from the cache file T1 steps on through the
    cache door. A leg whose file cannot be read is left out here; `step` never sees it."""
    from adaptive_apex.testing import bar_refresh as br
    from adaptive_apex.data_vendors import market_data as md
    import pathlib
    out: Dict[str, Dict[str, float]] = {}
    for t in br.targets(br._registry_rows(root)):
        if getattr(t, "interval", "1d") not in ("1d", "daily") or t.symbol in out:
            continue
        path = pathlib.Path(root) / "data" / "cache" / md.cache_path(t.symbol, "1d").name
        try:
            out[t.symbol] = dict(md._read_cached(path, lambda rows: [(r["date"], float(r["value"])) for r in rows]))
        except Exception:                                   # noqa: BLE001
            continue
    return out


def _http_fetch(url: str, params: Mapping[str, str]) -> Any:
    """Kraken's PUBLIC endpoint: no key, no account, read-only."""
    import urllib.parse
    import urllib.request
    req = urllib.request.Request(f"{url}?{urllib.parse.urlencode(params)}",
                                 headers={"User-Agent": "apex-witness-cross"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read())


def run(root: str, now: _dt.datetime, fetch: Optional[Fetch] = None) -> dict:
    """The tester cycle's call (`scripts/loop_tester.py` `one_cycle`, beside the bar refresher)."""
    return step(root, now, fetch or _http_fetch, book_legs(root))
