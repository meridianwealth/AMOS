"""The PRODUCERS of the non-price series the hunt reads — and when each runs.

F14 / CL-10, CL-214 (2026-10-19). THE GAP, NAMED BEFORE BUILDING (R3)
========================================================================
**What is missing:** a producer. Four auxiliary series were written ONCE on
2026-08-24/25 (`artifacts/onchain_series_raw.csv`, `breadth_series_raw.csv`,
`etf_volume_raw.csv`, `leader_prices_raw.csv`, commit b0bfc7f) and nothing in
the tree writes them again: `data_vendors/onchain_adapter.py` fetches hash rate
and writes nothing; `scripts/build_breadth_series.py` builds TRIN from a
constituent-volume file fetched once; the equity and crypto `_ohlcv` volume
companions were a one-off fetch (`market_data.get_daily_ohlcv` reads its cache
and never refreshes it).

**What the system does in its absence** (measured 2026-10-19): every
aux_trend and aux_extreme cell and most volume_spike cells PARK under AUX_FEED
(`research/creation_gate.park_aux`), asked again each sweep, never run. The
library backtest (`scripts/run_specifications.py` `load_aux`) reads the frozen
files, and `_aux_at` never reaches forward, so every aux-conditioned rule holds
an August reading against a live price.

WHAT THIS DOES THAT NO CHECK REQUIRES
======================================
* **It writes UNDER `data/aux/`, never over the `artifacts/` originals.**
  `artifacts/` is append-only (CLAUDE.md); a daily producer rewriting it is
  the defect CL-131 ruled out for the regime loops' stores. The originals stay
  frozen, byte for byte, as the record of what the August runs read; readers
  prefer the `data/aux/` copy where it exists, which is also where the store
  liveness census already looks.
* **It records a VINTAGE per refresh.** Hash rate and TVL are REVISED series
  (`onchain_adapter`: *"No vintages are published"*), so a refresh restates
  the past. Each write appends its digest, span and row count to
  `data/aux/vintages.jsonl`, so a reader can say which vintage a verdict read.
* **Breadth is fetched INCREMENTALLY** from each live constituent's own last
  date, keeping the survivorship-free roster: a ticker that has stopped
  reporting is not asked again (it is dead for the right reason).
* **A failed producer is a recorded row and an hour's wait, never a stopped
  sweep.**

WHEN EACH RUNS (R1)
===================
A feed refreshes when its newest date is older than ``STALE_AFTER_DAYS``
(1 day) at the caller's moment, and no attempt was made in the last
``RETRY_AFTER_S`` (6 hours). Both chosen a priori: the series are daily, the
parking rule (`family_scope.STALE_DAYS`) tolerates 7 days, so a daily refresh
with a few hours' retry keeps every feed far inside it. Call budget per day,
measured from the files: about 807 constituent requests plus ~150 others,
against EODHD's 100,000 a day.
"""

from __future__ import annotations

import csv
import hashlib
import json
import os
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from typing import Callable, Dict, List, Mapping, Optional
from adaptive_apex.governance import jsonl_rows as _jsonl_rows  # CL-672

DIR = os.path.join("data", "aux")
VINTAGES = os.path.join(DIR, "vintages.jsonl")
ATTEMPTS = os.path.join(DIR, "attempts.jsonl")

STALE_AFTER_DAYS = 1
RETRY_AFTER_S = 6 * 3600

#: The aux files the library and the hunt read: the live copy under data/aux
#: and the frozen original it supersedes. One declaration, two readers
#: (`scripts/run_specifications.py` `load_aux`, `research/family_scope.FEEDS`).
FILES = {
    "onchain": (os.path.join(DIR, "onchain_series.csv"),
                os.path.join("artifacts", "onchain_series_raw.csv")),
    "breadth": (os.path.join(DIR, "breadth_series.csv"),
                os.path.join("artifacts", "breadth_series_raw.csv")),
    "etf_volume": (os.path.join(DIR, "etf_volume.csv"),
                   os.path.join("artifacts", "etf_volume_raw.csv")),
    "leader_prices": (os.path.join(DIR, "leader_prices.csv"),
                      os.path.join("artifacts", "leader_prices_raw.csv")),
}
CONSTITUENT_VOLUME = os.path.join(DIR, "constituent_volume.csv")
CONSTITUENT_SEED = os.path.join("artifacts", "constituent_volume_raw.csv")

ETFS = ("DBC", "EFA", "GLD", "GSG", "IEF", "IWM", "QQQ", "SLV", "SPY", "TLT",
        "USO", "VNQ")
#: px.<name> -> the estate symbol it is read from. BTC and ETH are the
#: estate's own maintained crypto caches (CL-214: the leader's price is read
#: there already); the rest are EODHD daily closes.
LEADERS = {"BTC-USD": "BTC-USD.CC", "ETH-USD": "ETH-USD.CC", "SPY": "SPY.US",
           "USO": "USO.US", "CPER": "CPER.US", "DBC": "DBC.US"}
#: A constituent whose newest bar is this far behind the roster's newest is
#: treated as having stopped reporting (delisted, renamed) and not asked.
ALIVE_WITHIN_DAYS = 30


def resolve(root: str, name: str) -> str:
    """The file a reader should open for aux feed `name`: the live copy if
    it exists, else the frozen original. Never raises."""
    live, frozen = FILES[name]
    p = os.path.join(root, live)
    return p if os.path.exists(p) else os.path.join(root, frozen)


# -- small file helpers ---------------------------------------------------------
def _read_wide(path: str) -> (List[str], Dict[str, Dict[str, str]]):
    """A wide CSV (first column the date) as (columns, {date: {col: text}})."""
    if not os.path.exists(path):
        return [], {}
    with open(path, encoding="utf-8") as fh:
        r = csv.reader(fh)
        header = next(r, [])
        cols = header[1:]
        out: Dict[str, Dict[str, str]] = {}
        for row in r:
            if not row or not row[0]:
                continue
            out[row[0][:10]] = dict(zip(cols, row[1:]))
    return cols, out


def _write_wide(path: str, cols: List[str], rows: Mapping[str, Mapping]) -> str:
    lines = ["," + ",".join(cols)]
    for d in sorted(rows):
        lines.append(d + "," + ",".join(
            "" if rows[d].get(c) in (None, "") else str(rows[d][c])
            for c in cols))
    text = "\n".join(lines) + "\n"
    _durable_write(path, text)
    return text


def _durable_write(path: str, text: str) -> None:
    """Build the bytes first, then replace (memory: never truncate before the
    content exists)."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="") as fh:
        fh.write(text)
    from adaptive_apex.runtime import durable_replace as DR
    DR.replace(tmp, path)


def _append(root: str, rel: str, row: dict) -> None:
    try:
        from adaptive_apex.governance.locked_append import append_line
        p = os.path.join(root, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        append_line(p, json.dumps(row, ensure_ascii=False))
    except Exception:                                   # noqa: BLE001
        pass


def newest_date(path: str) -> Optional[str]:
    """The newest date with ANY value in a wide aux CSV."""
    _cols, rows = _read_wide(path)
    filled = [d for d, v in rows.items() if any(x not in (None, "")
                                                 for x in v.values())]
    return max(filled) if filled else None


def newest_by_column(path: str) -> dict:
    """{column: its own newest date with a value} for a wide aux CSV. F14 /
    CL-856 (R-b, provisional): the feed's `newest` is the newest date of ANY
    column, so a lagging series hid behind a fresh one; per column, each
    vintage row is a sighting of every series it wrote
    (`series/aux_availability`), so K stays measurable from the store."""
    _cols, rows = _read_wide(path)
    out = {}
    for d, v in rows.items():
        for c, x in v.items():
            if x not in (None, "") and (c not in out or d > out[c]):
                out[c] = d
    return out


# -- producers -----------------------------------------------------------------
def produce_onchain(root: str, now: datetime) -> dict:
    """Hash rate and the two chain TVLs, into data/aux, merged over the
    frozen original's columns (a column the fetch fails to return keeps its
    last values rather than vanishing)."""
    from adaptive_apex.data_vendors import onchain_adapter as oc
    got = oc.fetch_many(charts=("hash-rate",), chains=("Ethereum", "Solana"))
    cols, rows = _read_wide(resolve(root, "onchain"))
    for name in ("hash-rate", "tvl.Ethereum", "tvl.Solana"):
        if name not in cols:
            cols.append(name)
    for name, series in got.items():
        if name == "_failed":
            continue
        for d, v in series.values.items():
            rows.setdefault(d, {})[name] = v
    text = _write_wide(os.path.join(root, FILES["onchain"][0]), cols, rows)
    return {"rows": len(rows), "failed": got.get("_failed", {}),
            "digest": hashlib.sha256(text.encode()).hexdigest()[:16]}


def _eodhd():
    # F14 / CL-1201 (O3, PROVISIONAL): built on the logged record, never the bypass. The aux scope is
    # UNVERIFIED (no sample pull covers it); its sidecars do not yet carry the state (a stated LIMIT).
    from adaptive_apex.data_vendors.market_data import _production_adapter
    return _production_adapter()


def produce_breadth(root: str, now: datetime) -> dict:
    """Constituent volume, incrementally, then TRIN by the existing builder."""
    live = os.path.join(root, CONSTITUENT_VOLUME)
    if not os.path.exists(live):
        seed = os.path.join(root, CONSTITUENT_SEED)
        with open(seed, encoding="utf-8") as fh:
            _durable_write(live, fh.read())
    last: Dict[str, str] = {}
    with open(live, encoding="utf-8") as fh:
        r = csv.reader(fh)
        next(r, None)
        for row in r:
            if len(row) >= 2 and row[1] > last.get(row[0], ""):
                last[row[0]] = row[1]
    roster_newest = max(last.values()) if last else ""
    alive = [s for s, d in last.items() if roster_newest and
             (date.fromisoformat(roster_newest) - date.fromisoformat(d)).days
             <= ALIVE_WITHIN_DAYS]
    adapter = _eodhd()
    end = now.astimezone(timezone.utc).date()
    added, failed = [], {}
    for sym in sorted(alive):
        start = date.fromisoformat(last[sym]) + timedelta(days=1)
        if start > end:
            continue
        bars, err = None, None
        # the roster's own ticker, exactly as the original fetcher asked
        # (`scripts/fetch_constituent_volume.py`), then the vendor's hyphen
        # spelling of a share class: measured 2026-10-19, BF_B and BRK_B
        # answer 404 where EODHD lists BF-B and BRK-B.
        for code in dict.fromkeys((sym, sym.replace("_", "-"))):
            try:
                bars = adapter.fetch_ohlcv(code, start, end,
                                           expect_delisting=True)
                break
            except Exception as exc:                    # noqa: BLE001
                err = f"{type(exc).__name__}: {str(exc)[:80]}"
        if bars is None:
            failed[sym] = err
            continue
        for b in bars:
            if b.volume:                 # the original fetcher's own filter
                added.append((sym, b.date.isoformat(), float(b.volume),
                              float(b.adjusted_close)))
    if added:
        from adaptive_apex.governance.locked_append import append_line
        for row in added:
            append_line(live, ",".join(str(x) for x in row))
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "build_breadth_series",
        os.path.join(root, "scripts", "build_breadth_series.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    out = os.path.join(root, FILES["breadth"][0])
    rc = mod.main(volume=live, out=out)
    return {"alive": len(alive), "rows_added": len(added),
            "failed": len(failed), "failed_sample": dict(list(failed.items())[:5]),
            "builder_rc": rc}


def produce_etf_and_leaders(root: str, now: datetime) -> dict:
    """ETF volumes and leader closes from the estate's own data layer."""
    from adaptive_apex.data_vendors import market_data as md
    run_on = now.astimezone(timezone.utc).date().isoformat()
    vcols, vrows = _read_wide(resolve(root, "etf_volume"))
    failed = {}
    for etf in ETFS:
        col = f"vol.{etf}"
        if col not in vcols:
            vcols.append(col)
        try:
            for d, _o, _h, _l, _c, _a, vol in md.get_daily_ohlcv(
                    {"symbol": f"{etf}.US"}, fetched_on=run_on, refresh=True):
                vrows.setdefault(d[:10], {})[col] = vol
        except Exception as exc:                        # noqa: BLE001
            failed[col] = f"{type(exc).__name__}: {str(exc)[:80]}"
    _write_wide(os.path.join(root, FILES["etf_volume"][0]), vcols, vrows)
    pcols, prows = _read_wide(resolve(root, "leader_prices"))
    for name, sym in LEADERS.items():
        col = f"px.{name}"
        if col not in pcols:
            pcols.append(col)
        try:
            refresh = not sym.endswith(".CC")     # crypto: the loop's own cache
            for d, v in md.get_daily({"symbol": sym}, fetched_on=run_on,
                                     refresh=refresh):
                prows.setdefault(d[:10], {})[col] = v
        except Exception as exc:                        # noqa: BLE001
            failed[col] = f"{type(exc).__name__}: {str(exc)[:80]}"
    _write_wide(os.path.join(root, FILES["leader_prices"][0]), pcols, prows)
    return {"failed": failed}


def produce_own_volume(root: str, now: datetime) -> dict:
    """Refresh every stale `{sym}_ohlcv.csv` companion in the data cache —
    the own-volume feed volume_spike reads (`family_scope.ScopeContext.volume`)."""
    from adaptive_apex.data_vendors import market_data as md
    run_on = now.astimezone(timezone.utc).date()
    cache = os.path.join(root, "data", "cache")
    done, failed, fresh = 0, {}, 0
    for name in sorted(os.listdir(cache)) if os.path.isdir(cache) else ():
        if not name.endswith("_ohlcv.csv"):
            continue
        side = md.read_sidecar(os.path.join(cache, name))
        sym = (side or {}).get("symbol")
        last = (side or {}).get("last") or ""
        if not sym:
            continue
        if last and (run_on - date.fromisoformat(last[:10])).days <= STALE_AFTER_DAYS:
            fresh += 1
            continue
        try:
            md.get_daily_ohlcv({"symbol": sym}, fetched_on=run_on.isoformat(),
                               refresh=True)
            done += 1
        except Exception as exc:                        # noqa: BLE001
            failed[sym] = f"{type(exc).__name__}: {str(exc)[:80]}"
    return {"refreshed": done, "already_fresh": fresh, "failed": len(failed),
            "failed_sample": dict(list(failed.items())[:5])}


def produce_breadth_pit(root: str, now: datetime) -> dict:
    """The point-in-time breadth cache (F14 / CL-858, CL-811): the roster,
    its change log and every member's adjusted closes. The producer is its
    own module; this is the seam the sweep calls."""
    from adaptive_apex.data_vendors import breadth_pit_feed as _bp
    return _bp.produce(root, now)


@dataclass(frozen=True)
class Feed:
    name: str
    #: The file whose newest date says whether the feed is current; None for
    #: a feed judged by its producer (own volume: one file per instrument).
    marker: Optional[str]
    producer: Callable[[str, datetime], dict]
    #: How old the newest date may be before the feed is produced again. A
    #: seven-day series (hash rate) is a day; a series dated on US trading
    #: days is four, so a Monday after a Friday holiday is not a false due
    #: (R1: chosen a priori from the calendar, the weekend plus one holiday).
    max_age_days: int = STALE_AFTER_DAYS


FEEDS = (
    Feed("onchain", FILES["onchain"][0], produce_onchain),
    Feed("breadth", FILES["breadth"][0], produce_breadth, 4),
    Feed("etf_and_leaders", FILES["leader_prices"][0], produce_etf_and_leaders),
    Feed("own_volume", None, produce_own_volume),
    # F14 / CL-858: due once per UTC day. Its marker is dated by the day a
    # pass COMPLETED (not by the data's newest day), so zero is "not yet
    # today" and a weekend does not make it due again every six hours.
    Feed("breadth_pit", os.path.join(DIR, "breadth_pit", "refreshes.csv"),
         produce_breadth_pit, 0),
)


def _last_attempt(root: str, name: str) -> Optional[datetime]:
    p = os.path.join(root, ATTEMPTS)
    if not os.path.exists(p):
        return None
    newest = None
    with open(p, encoding="utf-8") as fh:
        for line in _jsonl_rows.lines(fh):
            try:
                row = json.loads(line)
            except ValueError:
                continue
            if row.get("feed") == name:
                newest = row.get("t")
    try:
        return datetime.fromisoformat(newest) if newest else None
    except ValueError:
        return None


def due(feed: Feed, root: str, now: datetime) -> (bool, str):
    """Whether `feed` should be produced at `now`, and why."""
    last = _last_attempt(root, feed.name)
    if last is not None and (now - last).total_seconds() < RETRY_AFTER_S:
        return False, f"attempted at {last.isoformat()}, within {RETRY_AFTER_S}s"
    if feed.marker is None:
        return True, "judged by its producer, per instrument"
    newest = newest_date(os.path.join(root, feed.marker))
    if newest is None:
        return True, "no live copy yet"
    age = (now.astimezone(timezone.utc).date()
           - date.fromisoformat(newest)).days
    if age > feed.max_age_days:
        return True, f"newest {newest}, {age} days old"
    return False, f"current to {newest}"


def refresh_due(root: str, now: datetime, *, only=None) -> List[dict]:
    """Run every due producer; one row per feed, recorded. Never raises."""
    out = []
    for feed in FEEDS:
        if only and feed.name not in only:
            continue
        is_due, why = due(feed, root, now)
        row = {"t": now.isoformat(), "feed": feed.name, "due": is_due,
               "why": why}
        if is_due:
            try:
                row["result"] = feed.producer(root, now)
                row["ok"] = True
            except Exception as exc:                    # noqa: BLE001
                row["ok"] = False
                row["error"] = f"{type(exc).__name__}: {str(exc)[:200]}"
            _append(root, ATTEMPTS, row)
            if row.get("ok") and feed.marker:
                p = os.path.join(root, feed.marker)
                if os.path.exists(p):
                    with open(p, "rb") as fh:
                        body = fh.read()
                    _append(root, VINTAGES, {
                        "t": now.isoformat(), "feed": feed.name,
                        "file": feed.marker,
                        "digest": hashlib.sha256(body).hexdigest()[:16],
                        "newest": newest_date(p),
                        "newest_by_series": newest_by_column(p)})
        out.append(row)
    return out
