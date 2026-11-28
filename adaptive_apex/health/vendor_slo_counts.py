r"""The vendor SLO COUNTING: a dated count per (vendor, endpoint), and nothing else.

F14 / CL-787, carrying register row G36 `HC-DQ-SLO-WIRE`. Ratified by Hussain
in ledger addendum 570 (2026-10-05): *"the counting now; the alarm itself only
once the threshold is derived from those counts"*.

THE GAP, NAMED BEFORE BUILDING (R3)
====================================
**What is missing:** a caller of `data_vendors/vendor_slo.aggregate` on real
records, and a store for what it counts. **What the system does in its
absence:** `G04 HC-DQ-5b` waits for *"a fortnight of COUNTED buckets"* that
nothing counts, so its threshold can never be derived (addendum 570 section 3).

WHAT A REQUEST IS HERE, AND WHERE EACH HALF COMES FROM
=======================================================
No store records a request. Two stores record its two outcomes, and this
module joins them by UTC day (`research/R-CL787-vendor-slo-counting.md`):

* a fetch that SUCCEEDED published a cache file, and every publish appends one
  row to that file's vintage ledger with `observed_at` and the vendor
  (`market_data._record_vintage`). Read only through
  `market_data.read_vintages`, the one reader that leaves out the rows listed
  as CL-483 residue;
* a fetch that FAILED is one `fail` row of `fetch_memory`'s store, carrying the
  bucket the estate ACTED on (`fetch_memory.bucket_for`).

So the unit is a FETCH (one ask of a vendor for one series), never an HTTP
request: a paginated fetch is one, and a retry inside `http_client` is unseen.

WHAT THIS DOES THAT THE ROW'S CHECK DOES NOT REQUIRE
=====================================================
* Three states per SLI and day, never two. COUNTED; ZERO_REQUESTS (a source
  covers this endpoint and saw nothing); UNCOUNTED (no store records this
  endpoint's fetches at all: seven of the ten declared SLIs today). An
  uncounted SLI is never printed as zero requests, and zero requests is never
  printed as zero faults.
* Only COMPLETE UTC days are written, and every missed day is caught up, so a
  night the nightly did not run leaves no hole and a day is never written
  while its rows are still arriving.
* A fetch at an endpoint outside the declared set is tallied under its own
  name as UNDECLARED. `vendor_slo.sli_for` refuses to invent an SLI, and this
  module does not swallow the refusal.
* The count starts the day AFTER the failure store's first row: on and before
  that day failures are unknown, which is not zero.

NO THRESHOLD, NO ALARM, NO RECEIPT. The ruling ratified the counting only.
`record` writes rows and returns a line; nothing here grades anything.

DETERMINISM: no clock is read. `as_of` (a UTC day) is threaded by the caller.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Dict, Iterable, List, Mapping, Optional, Tuple

from adaptive_apex.data_vendors import fetch_memory as _fm
from adaptive_apex.data_vendors import response_taxonomy as _T
from adaptive_apex.data_vendors import vendor_slo as _slo

STORE_REL = os.path.join("data", "health", "vendor_slo_counts.jsonl")
VINTAGE_DIR_REL = os.path.join("data", "cache", "vintages")
SCHEMA = 1

#: The window the line sums. Not a new number: `vendor_slo.aggregate`'s own
#: default, which is G04's "four weeks" (addendum 406).
WINDOW_DAYS = 28

OK = "OK"
COUNTED, ZERO_REQUESTS, UNCOUNTED = "COUNTED", "ZERO_REQUESTS", "UNCOUNTED"

#: The declared SLIs a source can see. Derived from the two mappings below and
#: asserted against them by the tests; every other declared SLI is UNCOUNTED.
COVERED = (("binance", "klines"), ("eodhd", "eod"), ("eodhd", "intraday"))


@dataclass(frozen=True)
class Fetch:
    """One fetch, as `vendor_slo.aggregate` reads a record."""
    vendor: str
    endpoint: str
    bucket: str


def success_endpoint(row: Mapping) -> Tuple[str, str]:
    """(vendor, endpoint) of a vintage row, from the publisher's own sidecar
    vendor name and file name. An unknown publisher keeps its own name, so it
    is tallied as undeclared and never filed under a declared SLI by guess."""
    v = str(row.get("vendor") or "")
    name = str(row.get("file") or "")
    if v.startswith("binance-public-klines"):
        return "binance", "klines"
    if v.startswith("eodhd-intraday"):
        return "eodhd", "intraday"
    if v == "EODHD":
        stem = name.rsplit(".", 1)[0]
        if stem.endswith(("_daily", "_ohlcv")):
            return "eodhd", "eod"
        return "eodhd", stem.rsplit("_", 1)[-1] or "unnamed"
    return (v.lower() or "unknown"), "unnamed"


def failure_endpoint(row: Mapping) -> Tuple[str, str]:
    """(vendor, endpoint) of a fetch-memory `fail` row. Its key is
    `SYMBOL@INTERVAL@vendor`; a 4h or 8h ask is resampled from the vendor's
    hourly bars, so every intraday interval is the one intraday endpoint."""
    vendor = str(row.get("vendor") or "").lower()
    parts = str(row.get("key") or "").split("@")
    interval = parts[1] if len(parts) >= 2 else ""
    if vendor == "binance":
        return "binance", "klines"
    if vendor == "eodhd":
        return "eodhd", ("eod" if interval.startswith("1d") else "intraday")
    return (vendor or "unknown"), (interval or "unnamed")


def _day(text) -> Optional[str]:
    s = str(text or "")[:10]
    try:
        date.fromisoformat(s)
    except ValueError:
        return None
    return s


def read_failures(root: str) -> Tuple[Optional[str], Dict[str, List[Fetch]]]:
    """(the store's first row's day, {day: [Fetch]}) from fetch memory."""
    path = os.path.join(root, _fm.STORE)
    first, out = None, {}
    if not os.path.exists(path):
        return None, out
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                row = json.loads(line)
            except ValueError:
                continue
            d = _day(row.get("t"))
            if d is None:
                continue
            first = d if first is None or d < first else first
            if row.get("event") != "fail":
                continue
            vendor, endpoint = failure_endpoint(row)
            bucket = row.get("bucket")
            if bucket not in _T.BUCKETS:
                bucket = _T.FAULT        # the taxonomy's own loud default
            out.setdefault(d, []).append(Fetch(vendor, endpoint, bucket))
    return first, out


def read_successes(root: str, start: str, end: str) -> Dict[str, List[Fetch]]:
    """{day: [Fetch]} for start <= day <= end, one per vintage row."""
    from adaptive_apex.data_vendors import market_data as _md
    folder = os.path.join(root, VINTAGE_DIR_REL)
    out: Dict[str, List[Fetch]] = {}
    if not os.path.isdir(folder):
        return out
    cache = os.path.dirname(folder)
    for name in sorted(os.listdir(folder)):
        if not name.endswith(".jsonl"):
            continue
        # `read_vintages` takes the cache FILE and finds the ledger beside it.
        # A ledger with NO cache file beside it is an orphan: no publish made
        # it. CL-686's census held the live tree's 16 of them as untellable
        # from plants (one, X_FOREX_daily, is 249 harness rows dated
        # 2026-12-01), so they are not fetches and are not counted.
        cache_file = os.path.join(cache, name[:-6] + ".csv")
        if not os.path.exists(cache_file):
            continue
        for row in _md.read_vintages(cache_file):
            d = _day(row.get("observed_at"))
            if d is None or d < start or d > end:
                continue
            vendor, endpoint = success_endpoint(row)
            out.setdefault(d, []).append(Fetch(vendor, endpoint, OK))
    return out


def count_day(day: str, fetches: Iterable[Fetch], *, as_of: str) -> dict:
    """One day's row. Declared SLIs go through `vendor_slo.aggregate`; a fetch
    at an undeclared endpoint is tallied by name beside them."""
    declared, undeclared, buckets = [], {}, {}
    for f in fetches:
        if (f.vendor, f.endpoint) in _slo.SLIS:
            declared.append(f)
            b = buckets.setdefault(f"{f.vendor}/{f.endpoint}", {})
            b[f.bucket] = b.get(f.bucket, 0) + 1
        else:
            b = undeclared.setdefault(f"{f.vendor}/{f.endpoint}", {})
            b[f.bucket] = b.get(f.bucket, 0) + 1
    obs = _slo.aggregate(declared, lambda f: f.endpoint, window_days=1,
                         bucket_of=lambda f: f.bucket)
    slis = {}
    for vendor, endpoint in _slo.SLIS:
        name = f"{vendor}/{endpoint}"
        if (vendor, endpoint) not in COVERED:
            slis[name] = {"state": UNCOUNTED}
        elif name not in obs:
            slis[name] = {"state": ZERO_REQUESTS, "requests": 0}
        else:
            o = obs[name]
            slis[name] = {"state": COUNTED, "requests": o.requests,
                          "faults": o.faults,
                          "buckets": dict(sorted(buckets[name].items()))}
    return {"schema": SCHEMA, "day": day, "recorded_as_of": as_of, "slis": slis,
            "undeclared": {k: dict(sorted(v.items()))
                           for k, v in sorted(undeclared.items())}}


def read_store(root: str) -> Dict[str, dict]:
    """{day: row}, the LAST row of a day standing (append-only store)."""
    path = os.path.join(root, STORE_REL)
    out: Dict[str, dict] = {}
    if not os.path.exists(path):
        return out
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                row = json.loads(line)
            except ValueError:
                continue
            if _day(row.get("day")):
                out[row["day"]] = row
    return out


def owed_days(root: str, as_of: str, first_failure_day: Optional[str]) -> List[str]:
    """The complete UTC days not yet in the store: after the failure store's
    first day, after the newest recorded day, strictly before `as_of`."""
    if first_failure_day is None:
        return []
    start = date.fromisoformat(first_failure_day) + timedelta(days=1)
    have = read_store(root)
    if have:
        start = max(start, date.fromisoformat(max(have)) + timedelta(days=1))
    end = date.fromisoformat(as_of) - timedelta(days=1)
    out = []
    while start <= end:
        out.append(start.isoformat())
        start += timedelta(days=1)
    return out


def window(rows: Mapping[str, dict], as_of: str,
           days: int = WINDOW_DAYS) -> Tuple[Dict[str, "_slo.Observation"], dict]:
    """The trailing window's counts as `vendor_slo.Observation`s, and what the
    window could NOT count. `window_days` on each observation is the number of
    days actually counted, so a short record is never read as a full window."""
    end = date.fromisoformat(as_of) - timedelta(days=1)
    start = end - timedelta(days=days - 1)
    inside = sorted(d for d in rows if start.isoformat() <= d <= end.isoformat())
    sums: Dict[str, List[int]] = {}
    undeclared: Dict[str, int] = {}
    for d in inside:
        for name, cell in (rows[d].get("slis") or {}).items():
            if cell.get("state") == UNCOUNTED:
                continue
            s = sums.setdefault(name, [0, 0])
            s[0] += int(cell.get("requests") or 0)
            s[1] += int(cell.get("faults") or 0)
        for name, b in (rows[d].get("undeclared") or {}).items():
            undeclared[name] = undeclared.get(name, 0) + sum(b.values())
    obs = {name: _slo.Observation(_slo.SLIKey(*name.split("/", 1)), requests=r,
                                  faults=f, window_days=len(inside))
           for name, (r, f) in sums.items()}
    return obs, {
        "days_counted": len(inside), "window_days": days,
        "first": inside[0] if inside else None,
        "last": inside[-1] if inside else None,
        "uncounted": [f"{v}/{e}" for v, e in _slo.SLIS if (v, e) not in COVERED],
        "undeclared": dict(sorted(undeclared.items()))}


def line(rows: Mapping[str, dict], as_of: str) -> str:
    """The report's line. Counts only; it grades nothing."""
    obs, meta = window(rows, as_of)
    if not meta["days_counted"]:
        return ("VENDOR SLO COUNT (G36): no complete day is counted yet. No "
                "request count is not zero faults.")
    bits = []
    for name in sorted(obs):
        o = obs[name]
        bits.append(f"{name} ZERO REQUESTS" if not o.requests
                    else f"{name} {o.faults} fault(s) of {o.requests} fetch(es)")
    und = ("; undeclared endpoints, tallied and in no SLI: "
           + ", ".join(f"{k} {v}" for k, v in meta["undeclared"].items())
           if meta["undeclared"] else "")
    return (f"VENDOR SLO COUNT (G36): {meta['days_counted']} of "
            f"{meta['window_days']} day(s) counted, {meta['first']} to "
            f"{meta['last']}: " + "; ".join(bits)
            + f". NOT COUNTED, no store records their fetches: "
            + ", ".join(meta["uncounted"]) + und
            + ". A count only: no threshold and no alarm (addendum 570).")


def record(root: str, as_of: str) -> dict:
    """Count every owed complete day, append one row each, return what was
    done and the line. `as_of` is the caller's UTC day (no clock here)."""
    from adaptive_apex.governance.locked_append import append_line
    if _day(as_of) is None:
        raise ValueError(f"as_of must be an ISO day, got {as_of!r}")
    first, failures = read_failures(root)
    days = owed_days(root, as_of, first)
    written: List[str] = []
    if days:
        successes = read_successes(root, days[0], days[-1])
        path = os.path.join(root, STORE_REL)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        for d in days:
            row = count_day(d, list(successes.get(d, ())) + list(failures.get(d, ())),
                            as_of=as_of)
            append_line(path, json.dumps(row, ensure_ascii=False, sort_keys=True))
            written.append(d)
    reason = None
    if first is None:
        reason = ("fetch memory holds no row, so no failure record exists and "
                  "no day can be counted")
    return {"as_of": as_of, "written": written, "reason": reason,
            "first_failure_day": first, "line": line(read_store(root), as_of)}
