"""Measure every declared research proxy against its trade route — shadow.

`F57 ISUS-RESEARCH-PROXY` (fault CL-164, 2026-10-09). For each admitted
strategy with a leg whose research series `t0_parity.SERIES_SPEC` substitutes
for the instrument the account would hold, write ONE row per cycle day to
`data/tester/proxy_fidelity.jsonl` (append-only; a repeated identical
measurement inside a day is not re-appended): the same paper engine replayed
on the research object, on it in the account currency, and on the trade
route, plus the weekly fit. See `adaptive_apex/testing/proxy_fidelity.py`.

**Nothing reads the store to decide anything.** Which series T1 scores on is
ruling R-F57-1 (HALT class 7).

The trade route's daily OHLCV cache is refreshed at most once per
`--fetched-on` day through `market_data.get_daily_ohlcv` (an additive cache
no other loop reads for ISUS.LSE, measured 2026-10-09); a failed fetch falls
back to the cache and the row reads UNMEASURED if that is stale.

Usage:
    python scripts/measure_proxy_fidelity.py --fetched-on 2026-10-09
    python scripts/measure_proxy_fidelity.py --fetched-on 2026-10-09 --no-fetch
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys
from typing import List, Optional

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

STORE = REPO / "data" / "tester" / "proxy_fidelity.jsonl"
REG = REPO / "data" / "tester" / "registry.jsonl"
TELEMETRY = REPO / "data" / "tester" / "telemetry.jsonl"
STATE = REPO / "data" / "tester" / "t1_state.jsonl"
CACHE = REPO / "data" / "cache"


def _jsonl(path) -> list:
    from adaptive_apex.governance import jsonl_rows as _jr  # CL-544: a crash's NUL tail is not a row
    return _jr.rows(pathlib.Path(path))


def live_score(telemetry_rows, strategy_id: str) -> Optional[float]:
    """The newest T1 period row's published score, or None (refused or
    absent). Read for the reader; the comparison stands on the shadows."""
    out = None
    for r in telemetry_rows:
        if r.get("shape") == "period" and r.get("strategy_id") == strategy_id:
            v = r.get("running_score")
            out = v if isinstance(v, (int, float)) else None
    return out


def _route_series(route, *, fetched_on: str, fetch: bool, cache=CACHE):
    """The trade route's adjusted closes, refreshed once per day."""
    from adaptive_apex.data_vendors.market_data import get_daily_ohlcv
    spec = {"symbol": route["symbol"], "source": "eodhd"}
    stem = route["symbol"].replace("/", "-").replace(".", "_")
    side = pathlib.Path(cache) / f"{stem}_ohlcv.provenance.json"
    fresh = False
    if side.exists():
        try:
            from adaptive_apex.runtime.durable_replace import read_shared_text  # CL-351: shares delete
            fresh = json.loads(read_shared_text(side, encoding="utf-8")).get(
                "fetched_on", "") >= fetched_on
        except (OSError, ValueError):
            fresh = False
    note = None
    rows = None
    if fetch and not fresh:
        try:
            rows = get_daily_ohlcv(spec, fetched_on=fetched_on, refresh=True)
        except Exception as exc:                               # noqa: BLE001
            note = f"fetch failed ({type(exc).__name__}); cache used"
    if rows is None:
        try:
            rows = get_daily_ohlcv(spec, fetched_on=fetched_on)
        except Exception as exc:                               # noqa: BLE001
            return [], f"trade route unreadable ({type(exc).__name__})"
    col = 5 if route.get("field") == "adjusted_close" else 4
    series = [(r[0], float(r[col])) for r in rows if r[col]]
    if col == 5:
        # F47 / CL-1474: the vendor's adjusted close is read at its own split
        # records through the CL-1442 door (`split_records.cut_adjusted`), as
        # every covered reader is; whole while `CUT_SERVED` is off, and never
        # raises (`governance/adjusted_reader_census`).
        from adaptive_apex.data_vendors.split_records import cut_adjusted
        series = cut_adjusted(route["symbol"], series, kind="ohlcv", cache=cache)
    return series, note


def measure_registry(fetched_on: str, *, fetch: bool = True,
                     store=STORE, registry=REG, telemetry=TELEMETRY,
                     state=STATE) -> dict:
    """One pass over the registry. Returns a summary for the cycle row."""
    import scripts.run_specifications as rs
    from adaptive_apex.data_vendors.market_data import get_daily
    from adaptive_apex.testing.asset_access import (
        SIDE_COST_BY_CLASS, asset_class_of, legs_of)
    from adaptive_apex.testing.proxy_fidelity import (
        append_once, fidelity_row)
    from adaptive_apex.testing.t0_parity import trade_route
    from adaptive_apex.testing.t1_paper import running_score_record

    tele = None
    summary: dict = {"measured": [], "unmeasured": [], "written": 0}
    # CL-395: through the registry's one reader; a ruled-void id is not
    # evidence (addendum 665 section 1) and is not replayed. The void list
    # is the one beside the registry (<root>/data/tester/registry.jsonl).
    from adaptive_apex.testing.forward_registry import read as _read_registry
    _view = _read_registry(pathlib.Path(registry).resolve().parents[2],
                           path=str(registry))
    summary["void"] = _view.void_record()
    for s in _view.live:
        sid, family = s["strategy_id"], s["family"]
        legs = legs_of(s)
        routed = [i for i in legs if trade_route(i)]
        if not routed:
            continue
        if len(legs) != 1 or (s.get("interval") or "1d") != "1d":
            summary["unmeasured"].append(
                f"{sid}: multi-leg or intraday shadow not built")
            continue
        inst = routed[0]
        route = trade_route(inst)
        cls = asset_class_of(inst)
        cost = SIDE_COST_BY_CLASS.get(cls or "")
        if cost is None:
            summary["unmeasured"].append(f"{sid}: cost unresolved")
            continue
        params = {} if family == "buy_and_hold" else rs.GRIDS[family][1]
        research = get_daily({"symbol": route["research_symbol"],
                              "field": route["research_field"],
                              "source": "eodhd"}, fetched_on=fetched_on)
        own, note = _route_series(route, fetched_on=fetched_on, fetch=fetch)
        fx = get_daily({"symbol": "GBPUSD.FOREX", "source": "eodhd"},
                       fetched_on=fetched_on)
        if tele is None:
            tele = _jsonl(telemetry)
        # CL-244, addendum 717 ruling 3: the window starts at its newest restart
        from adaptive_apex.testing.window_restart import windowed as _windowed
        live_rows = [r for r in _windowed(REPO, _jsonl(state))
                     if str(r.get("strategy_id", "")).startswith(sid)]
        live_rec = (running_score_record(live_rows, sid) if live_rows
                    else None)
        row = fidelity_row(
            strategy_id=sid, family=family, instrument=inst, params=params,
            cost_side=cost, admitted_on=s["verified_on"], route=route,
            research=research, own=own, fx=fx,
            live_score=live_score(tele, sid), as_of=fetched_on,
            live_record=live_rec)
        if note:
            row["fetch_note"] = note
        if append_once(store, row):
            summary["written"] += 1
        bucket = "measured" if row["status"] == "MEASURED" else "unmeasured"
        summary[bucket].append(sid)
    return summary


def main(argv: Optional[List[str]] = None) -> int:
    for _stream in (sys.stdout, sys.stderr):   # UTF-8 on a pipe (CL-981); stdlib-only script
        if hasattr(_stream, "reconfigure"):
            _stream.reconfigure(encoding='utf-8', errors='backslashreplace')
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--fetched-on", required=True)
    ap.add_argument("--no-fetch", action="store_true",
                    help="read the cache only; never call the vendor")
    args = ap.parse_args(argv)
    out = measure_registry(args.fetched_on, fetch=not args.no_fetch)
    print(json.dumps(out))
    for r in _jsonl(STORE)[-len(out["measured"] + out["unmeasured"]) or 0:]:
        if r.get("as_of") != args.fetched_on:
            continue
        if r["status"] != "MEASURED":
            print(f"{r['strategy_id']}: UNMEASURED - {r['reason']}")
            continue
        sh = r["shadows"]
        f = r["fit_research_object_account_ccy"]
        print(f"{r['strategy_id']} to {r['compared_to']}: score on "
              f"{r['research_symbol']} {sh['research_object']['score']}, in "
              f"{r['account_currency']} "
              f"{sh['research_object_account_ccy']['score']}, on "
              f"{r['trade_route_symbol']} {sh['trade_route']['score']}; "
              f"sign agrees {r['sign_agrees']}; weekly fit in "
              f"{r['account_currency']} corr {f.get('corr')} TE "
              f"{f.get('tracking_error')} over {f.get('n_weeks')} weeks")
    return 0


if __name__ == "__main__":
    sys.exit(main())
