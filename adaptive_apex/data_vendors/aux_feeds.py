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
* **F47 / CL-1499 (2026-12-21): an incremental ask never mixes two adjustment
  bases** — `breadth_pit_feed`'s policy, carried to the constituent-volume
  store. Until then each window was appended to the held rows unread, so a
  vendor restatement (a split, a spin-off) left a constituent's rows on two
  bases and the TRIN builder read the seam as a one-day return (measured on
  the live store: APH and CTVA 2026-08-25, SNDK 2026-11-18, OGN 2026-12-07 to
  11; `research/R-CL1480-breadth-break-reading.md`). Now each ask re-reads
  `breadth_pit_feed.OVERLAP_DAYS` already held; only if every re-read close
  equals the held one, VOLUME INCLUDED (the vendor re-bases
  past volume at every split: its methodology FAQ, read 2026-12-22), are the
  new bars appended. Otherwise, and once for any
  symbol this producer has never read whole (a seam written before the guard
  is invisible to an overlap that lies wholly after it), the symbol's whole
  history is fetched again from the seed fetcher's start, its rows replaced,
  the replaced rows KEPT under `data/aux/_replaced/`, and the restatement is a
  row of `constituent_volume.restated.jsonl`. No new number: the overlap and
  the policy are the sibling producer's, the start is the seed's own.
* **F47 / CL-1508 (2026-12-22): and its HEAD is re-read too**
  (`breadth_pit_feed.head_reading`): an event the vendor publishes late, dated
  before the overlap, re-bases only the rows before it, so only the head sees
  it. One more call per asked symbol per pass.
* **F47 / CL-1480: the TRIN builder reads each symbol through the CL-1442
  break door** (`split_records.cut_adjusted`, served only while
  `adjusted_breaks.CUT_SERVED` is on; whole, as before, until then).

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
#: F47 / CL-1499: {symbol: the pass that last read its whole history}. A symbol
#: absent here is read whole once; one present is asked over the overlap.
CONSTITUENT_BASIS = os.path.join(DIR, "constituent_volume.basis.json")
CONSTITUENT_RESTATED = os.path.join(DIR, "constituent_volume.restated.jsonl")
CONSTITUENT_REPLACED = os.path.join(DIR, "_replaced")
#: `scripts/fetch_constituent_volume.py` START, read from the seed fetcher, not re-chosen.
CONSTITUENT_START = date(2010, 1, 1)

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
            "digest": hashlib.sha256(text.encode()).hexdigest()[:16],
            # F355 / CL-1482: said, not left blank: no verification record exists for these vendors
            "verification": {"vendor": "onchain_adapter (not EODHD)", "state": "UNVERIFIED", "scopes": [],
                             "why": "no logged sample pull for these vendors; CL-1201's record is EODHD's"}}


def _eodhd():
    # F14 / CL-1201 (O3, PROVISIONAL): built on the logged record, never the bypass. The aux scope is
    # UNVERIFIED (no sample pull covers it).
    # ~~its sidecars do not yet carry the state (a stated LIMIT)~~ (struck 2026-12-21, F355 / CL-1482:)
    # the handle is scoped `aux`, so each fetch passes `require_scope` (an ENFORCED aux refuses it), and
    # the producer returns `.verification()`, which `refresh_due` writes on the feed's vintage row.
    from adaptive_apex.data_vendors.market_data import _production_adapter
    from adaptive_apex.data_vendors.verification_gate import AUX, ScopedAdapter
    return ScopedAdapter(_production_adapter(), AUX)


def _read_verification(symbols_and_intervals) -> dict:
    """F355 / CL-1482: the record of reads made through `market_data` (which gates each by its own
    scope and writes it on the cache sidecar), summarised for the aux file built from them."""
    from adaptive_apex.data_vendors import verification_gate as vg
    return vg.summarise(vg.scope_reading(vg.scope_of(sym, iv)) for sym, iv in symbols_and_intervals)


def _ask_constituent(adapter, sym: str, start: date, end: date) -> List[tuple]:
    """One constituent's bars with volume, as [(date, volume, adjusted close)].
    The roster's own ticker, exactly as the original fetcher asked
    (`scripts/fetch_constituent_volume.py`), then the vendor's hyphen spelling
    of a share class: measured 2026-10-19, BF_B and BRK_B answer 404 where
    EODHD lists BF-B and BRK-B. Raises the last spelling's error."""
    err = None
    for code in dict.fromkeys((sym, sym.replace("_", "-"))):
        try:
            bars = adapter.fetch_ohlcv(code, start, end, expect_delisting=True)
        except Exception as exc:                        # noqa: BLE001
            err = f"{type(exc).__name__}: {str(exc)[:80]}"
            continue
        # the original fetcher's own filter: a bar without volume is not a row
        return [(b.date.isoformat(), float(b.volume), float(b.adjusted_close))
                for b in bars if b.volume]
    raise RuntimeError(err or "no spelling tried")


def _row(sym: str, d: str, vol: float, px: float) -> str:
    return ",".join(str(x) for x in (sym, d, vol, px))


def _read_json(path: str) -> dict:
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def produce_breadth(root: str, now: datetime) -> dict:
    """Constituent volume, incrementally on ONE basis per symbol (F47 /
    CL-1499), then TRIN by the existing builder, each symbol read through the
    CL-1442 break door (F47 / CL-1480)."""
    from adaptive_apex.data_vendors import breadth_pit_feed as _bp
    live = os.path.join(root, CONSTITUENT_VOLUME)
    if not os.path.exists(live):
        seed = os.path.join(root, CONSTITUENT_SEED)
        with open(seed, encoding="utf-8") as fh:
            _durable_write(live, fh.read())
    with open(live, encoding="utf-8") as fh:
        lines = fh.read().splitlines()
    header, body = (lines[0], lines[1:]) if lines else ("symbol,date,volume,adjusted_close", [])
    last: Dict[str, str] = {}
    #: {symbol: {date: (volume, adjusted close)}}. BOTH are compared on the
    #: overlap: the vendor re-bases every past adjusted close at each split and
    #: dividend, and every past VOLUME at each split ("Historical volume is
    #: expressed in post-split share units"; corrections overwrite, unversioned:
    #: EODHD methodology FAQ, https://eodhd.com/help/methodology, read
    #: 2026-12-22). A re-base of either column is a restatement.
    held: Dict[str, Dict[str, tuple]] = {}
    for line in body:
        row = line.split(",")
        if len(row) < 2:
            continue
        if row[1] > last.get(row[0], ""):
            last[row[0]] = row[1]
        try:
            held.setdefault(row[0], {})[row[1]] = (float(row[2]), float(row[3]))
        except (IndexError, ValueError):
            continue
    roster_newest = max(last.values()) if last else ""
    alive = [s for s, d in last.items() if roster_newest and
             (date.fromisoformat(roster_newest) - date.fromisoformat(d)).days
             <= ALIVE_WITHIN_DAYS]
    basis = _read_json(os.path.join(root, CONSTITUENT_BASIS))
    # F355 / CL-1482: whatever handle `_eodhd` gives is gated by the aux scope (`scoped` keeps a scoped one)
    from adaptive_apex.data_vendors import verification_gate as _vg
    adapter = _vg.scoped(_eodhd(), _vg.AUX)
    end = now.astimezone(timezone.utc).date()
    run_on = end.isoformat()
    added, failed = [], {}
    replaced: Dict[str, List[tuple]] = {}
    why: Dict[str, dict] = {}
    for sym in sorted(alive):
        if sym in basis:
            start = date.fromisoformat(last[sym]) - timedelta(days=_bp.OVERLAP_DAYS)
            if date.fromisoformat(last[sym]) >= end:
                continue
            try:
                served = _ask_constituent(adapter, sym, start, end)
            except Exception as exc:                    # noqa: BLE001
                failed[sym] = str(exc)
                continue
            h = held.get(sym, {})
            both = [d for d, _v, _p in served if d in h]
            differs = [d for d, v, px in served if d in h and (v, px) != h[d]]
            kind = "differs" if differs else "uncompared"
            if both and not differs:
                # F47 / CL-1508: an event the vendor publishes late, dated
                # before the overlap, re-bases only the rows before it, so the
                # overlap cannot see it; the head (the first rows held) can.
                try:
                    both, differs = _bp.head_reading(adapter, h, _ask_constituent, sym)
                except Exception as exc:                # noqa: BLE001
                    failed[sym] = str(exc)
                    continue
                if both and not differs:
                    added += [(sym, d, v, px) for d, v, px in served if d > last[sym]]
                    continue
                kind = "head_differs" if differs else "head_uncompared"
            # A re-read close differs from the held one, or nothing could be
            # compared: the vendor restated (or it cannot be shown it did not).
            why[sym] = {"why": kind,
                        "first_differing": differs[0] if differs else None,
                        "compared": len(both)}
        else:
            why[sym] = {"why": "never_read_whole", "first_differing": None, "compared": 0}
        try:
            whole = _ask_constituent(adapter, sym, CONSTITUENT_START, end)
        except Exception as exc:                        # noqa: BLE001
            failed[sym] = str(exc)
            continue
        if not whole:
            failed[sym] = "asked whole and served no history; the held rows stand"
            continue
        replaced[sym] = whole
    if replaced:
        # Build every byte first; keep what is replaced BEFORE the store moves.
        kept_by = {s: [ln for ln in body if ln.split(",", 1)[0] == s] for s in replaced}
        for s, rows in kept_by.items():
            _durable_write(os.path.join(root, CONSTITUENT_REPLACED,
                                        f"{s}.{run_on}.csv"),
                           "\n".join([header] + rows) + "\n")
        keep = [ln for ln in body if ln.split(",", 1)[0] not in replaced]
        keep += [_row(*r) for r in added]
        for s in sorted(replaced):
            keep += [_row(s, d, v, px) for d, v, px in replaced[s]]
        _durable_write(live, "\n".join([header] + keep) + "\n")
        for s in sorted(replaced):
            before = "\n".join(kept_by[s])
            after = "\n".join(_row(s, d, v, px) for d, v, px in replaced[s])
            _append(root, CONSTITUENT_RESTATED, dict(
                why[s], kind="restated", on=run_on, symbol=s,
                bars_before=len(kept_by[s]), bars_after=len(replaced[s]),
                digest_before=hashlib.sha256(before.encode()).hexdigest()[:16],
                digest_after=hashlib.sha256(after.encode()).hexdigest()[:16]))
        # Written LAST: a pass killed before this reads the same symbols whole
        # again next time, which costs a call and loses nothing.
        basis.update({s: run_on for s in replaced})
        _durable_write(os.path.join(root, CONSTITUENT_BASIS),
                       json.dumps(basis, sort_keys=True))
    elif added:
        from adaptive_apex.governance.locked_append import append_line
        for row in added:
            append_line(live, _row(*row))
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "build_breadth_series",
        os.path.join(root, "scripts", "build_breadth_series.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    out = os.path.join(root, FILES["breadth"][0])
    rc = mod.main(volume=live, out=out, keep=breadth_door)
    return {"alive": len(alive), "rows_added": len(added),
            "restated": len(replaced),
            "restated_why": {w: sum(1 for s in replaced if why[s]["why"] == w)
                             for w in sorted({why[s]["why"] for s in replaced})},
            "restated_sample": sorted(replaced)[:5],
            "failed": len(failed), "failed_sample": dict(list(failed.items())[:5]),
            "builder_rc": rc, "verification": adapter.verification()}


def breadth_door(sym: str, dated: list) -> list:
    """F47 / CL-1480: one constituent's rows [(date, adjusted close, ...)] as
    the CL-1442 door serves them: cut at its newest unrefuted break at a cached
    split record while `adjusted_breaks.CUT_SERVED` is on, whole otherwise.
    Never raises (the door's own contract)."""
    from adaptive_apex.data_vendors import breadth_pit_feed as _bp
    from adaptive_apex.data_vendors import split_records as _sr
    return _sr.cut_adjusted(_bp.vendor_symbol(sym), dated)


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
    return {"failed": failed, "verification": _read_verification(
        [(f"{e}.US", "ohlcv") for e in ETFS] + [(sym, "1d") for sym in LEADERS.values()])}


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
            "failed_sample": dict(list(failed.items())[:5]),
            "verification": "per series, on each cache sidecar (market_data, CL-1201)"}


def _fx_legs() -> tuple:
    """The currencies the estate converts through: the account's GBP and every
    currency `research/cell_cost._FX_PER_USD_SERIES` declares a USD cross for
    (the one declaration of which crosses are read; not re-chosen here)."""
    from adaptive_apex.research.cell_cost import _FX_PER_USD_SERIES
    return tuple(sorted(set(_FX_PER_USD_SERIES) | {"GBP"}))


def produce_fx_legs(root: str, now: datetime) -> dict:
    """F14 / CL-1674 (2026-12-24, session A5): refresh the USD legs every GBP
    conversion stands on.

    THE GAP (R3). Nothing kept them current. `budget_estimator.cached_gbp_rate`
    (the live pilot's size since CL-1118, the deployed-size cost dial since
    CL-1185, the ADV ceiling since CL-1192) reads `data/cache` and never asks
    the vendor; a leg was refreshed only when the creation loop happened to
    test that pair as an instrument. On 2026-12-24 `GBPUSD` and `USDGBP` both
    last read 2026-12-08, so every conversion stood on a 16-day-old cross
    (`research/data/R-CL1674/legs_2026-12-24.txt`).

    Each currency's cached legs (`{CCY}USD` and `USD{CCY}` daily, whichever are
    cached; the declared series of `_FX_PER_USD_SERIES`, or `GBPUSD`, where
    neither is) whose sidecar's newest bar is older than `STALE_AFTER_DAYS` is
    fetched again through `market_data.get_daily` with `refresh=True`, the
    door every daily series is written through. Both orientations are kept
    fresh so the reader's choice (`seam_repair.cache_usd_leg`, the fresher
    leg) is a fallback for a failed fetch, not the usual path. No new number:
    the age rule and the retry are this module's own."""
    from adaptive_apex.data_vendors import market_data as md
    from adaptive_apex.research.cell_cost import _FX_PER_USD_SERIES
    run_on = now.astimezone(timezone.utc).date()
    cache = os.path.join(root, "data", "cache")
    done, fresh, failed, asked = 0, 0, {}, []
    for ccy in _fx_legs():
        names = [f"{ccy}USD", f"USD{ccy}"]
        held = [n for n in names if os.path.exists(os.path.join(cache, f"{n}_FOREX_daily.csv"))]
        if not held:
            held = [(_FX_PER_USD_SERIES.get(ccy) or (f"{ccy}USD.FOREX", True))[0].split(".")[0]]
        for pair in held:
            side = md.read_sidecar(os.path.join(cache, f"{pair}_FOREX_daily.csv"))
            last = (side or {}).get("last") or ""
            if last and (run_on - date.fromisoformat(last[:10])).days <= STALE_AFTER_DAYS:
                fresh += 1
                continue
            asked.append(f"{pair}.FOREX")
            try:
                md.get_daily({"symbol": f"{pair}.FOREX"}, fetched_on=run_on.isoformat(),
                             refresh=True)
                done += 1
            except Exception as exc:                    # noqa: BLE001
                failed[pair] = f"{type(exc).__name__}: {str(exc)[:80]}"
    return {"refreshed": done, "already_fresh": fresh, "failed": len(failed),
            "failed_sample": dict(list(failed.items())[:5]),
            "verification": _read_verification([(s, "1d") for s in asked])}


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
    # F14 / CL-1674: the USD legs every GBP conversion reads; judged per file
    # by its producer, as own_volume is.
    Feed("fx_legs", None, produce_fx_legs),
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
                        "newest_by_series": newest_by_column(p),
                        # F355 / CL-1482: the verification state of what this vintage was built from.
                        "verification": (row.get("result") or {}).get("verification")})
        out.append(row)
    return out


def verification_of(root: str, feed: str):
    """F355 / CL-1482: the verification state of `feed`'s newest vintage, and why. `(None, why)` where no
    vintage exists or the newest was written before the state was recorded: an absent state is never read
    as VERIFIED (R4 (c))."""
    p = os.path.join(root, VINTAGES)
    newest = None
    if os.path.exists(p):
        with open(p, encoding="utf-8") as fh:
            for line in _jsonl_rows.lines(fh):
                try:
                    row = json.loads(line)
                except ValueError:
                    continue
                if row.get("feed") == feed:
                    newest = row
    if newest is None:
        return None, f"no vintage of {feed!r} on record"
    v = newest.get("verification")
    if not isinstance(v, dict):
        return None, (f"the newest vintage of {feed!r} ({newest.get('t')}, digest {newest.get('digest')}) "
                      "carries no verification state: written before F355 / CL-1482")
    return v, f"the newest vintage of {feed!r} ({newest.get('t')}, digest {newest.get('digest')})"
