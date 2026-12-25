r"""Measure kappa on Kraken from PUBLIC data: book snapshots joined to taker runs.

F10 `LOOP-COST-INPUT`, fault CL-223. The arithmetic and every bias live in
`adaptive_apex/execution/kappa_estimate.py`; this is the collector, the one
place a clock is read, and it writes what it read.

    python scripts/measure_kraken_kappa.py --on 2026-10-15 --minutes 30 \
        --pairs BTC-USD=XXBTZUSD ETH-USD=XETHZUSD SOL-USD=SOLUSD
    python scripts/measure_kraken_kappa.py --on 2026-10-17 --continuous \
        --interval-seconds 86400 --minutes 30 --pairs ...        # the standing loop

CL-311 (2026-10-17, F10's close): this is the standing loop `kappa_collector`
under `scripts/daemon_manager.py` - one 30-minute collection on the majors a
day. Until then it ran on demand (two run days, 2026-10-15 and 2026-10-16)
and the clean-subset bound R-CL223-1 stands on was a dated figure nothing
refreshed. Under `--continuous` the run day is read from the clock ONCE per
cycle at the I/O boundary (the manager's own pattern, `capture_venue_telemetry`),
never inside the estimator; a cycle that fails is logged and the loop sleeps
to the next, never a retry storm. The cadence is A PRIORI: one 30-minute run
a day keeps the public counter at about one call a second for half an hour,
yields about 45-60 clean runs per collection (the two first runs: 63 and 47),
so every day clears `MIN_INFORMATIVE` on its own; the wall-clock hour drifts
with the manager's launch time and is RECORDED per row (`collector_started`),
so an hour-of-day read is one query away. Registration IS the alarm (CL-123).

Touches Kraken's PUBLIC `Time`, `Depth` and `Trades` only: no key, no order,
no account. One row per taker run is APPENDED to the kappa store with the
pair, the run day and the venue clock offset; the summary is printed and
APPENDED as one line to the summaries ledger beside the store.

Rate: the public counter allows roughly one call a second, so the collector
spaces its calls and the snapshot age it achieves is RECORDED per row rather
than assumed — a reader tightens `MAX_SNAPSHOT_AGE_S` from the record.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from adaptive_apex.execution import kappa_estimate as ke          # noqa: E402
from adaptive_apex.governance.locked_append import open_append

API = "https://api.kraken.com/0/public/"


def api(q: str) -> dict:
    req = urllib.request.Request(API + q, headers={"User-Agent": "AdaptiveApex/1.0"})
    with urllib.request.urlopen(req, timeout=20) as r:
        d = json.loads(r.read().decode())
    if d.get("error"):
        raise RuntimeError(f"{q}: {d['error']}")
    return d["result"]


def venue_offset_s() -> float:
    """Venue unixtime minus local wall time, from the public Time endpoint."""
    t0 = time.time()
    res = api("Time")
    t1 = time.time()
    return float(res["unixtime"]) - (t0 + t1) / 2.0


def book(pair: str, count: int) -> dict:
    res = api(f"Depth?pair={pair}&count={count}")
    k = next(iter(res))
    return {"bids": [(float(p), float(v)) for p, v, *_ in res[k]["bids"]],
            "asks": [(float(p), float(v)) for p, v, *_ in res[k]["asks"]]}


def tape(pair: str, since=None):
    res = api(f"Trades?pair={pair}" + (f"&since={since}" if since else ""))
    k = next(x for x in res if x != "last")
    return res[k], res.get("last")


def collect(*, pairs: dict, minutes: float, call_gap_s: float, count: int,
            run_on: str, out: str, log=print) -> dict:
    offset = venue_offset_s()
    log(f"venue clock offset {offset:+.3f}s")
    deadline = time.time() + minutes * 60.0
    snaps = {sym: [] for sym in pairs}
    cursors = {}
    seen = {sym: set() for sym in pairs}
    written = {sym: 0 for sym in pairs}
    for sym, pair in pairs.items():
        try:
            _, cursors[sym] = tape(pair)           # start from NOW, not history
        except Exception as exc:                   # noqa: BLE001
            log(f"{sym}: tape start failed: {exc}")
            cursors[sym] = None
        time.sleep(call_gap_s)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    started = time.time()
    while time.time() < deadline:
        for sym, pair in pairs.items():
            try:
                b = book(pair, count)
                b["ts_venue"] = time.time() + offset
                snaps[sym].append(b)
                snaps[sym] = snaps[sym][-40:]
            except Exception as exc:               # noqa: BLE001
                log(f"{sym}: book failed: {exc}")
            time.sleep(call_gap_s)
            try:
                rows, cursors[sym] = tape(pair, cursors[sym])
            except Exception as exc:               # noqa: BLE001
                log(f"{sym}: tape failed: {exc}")
                rows = []
            time.sleep(call_gap_s)
            fills = [f for f in ke.parse_tape(rows) if f.trade_id not in seen[sym]]
            for f in fills:
                seen[sym].add(f.trade_id)
            if not fills:
                continue
            with open_append(out, "a", encoding="utf-8") as fh:
                for run in ke.group_runs(fills):
                    snap = ke.snapshot_before(snaps[sym], run.ts)
                    if snap is None:
                        continue
                    rec = ke.kappa_for_run(run, snap)
                    rec.update({"pair": sym, "venue_pair": pair, "run_on": run_on,
                                "release": _release_id_here(),  # CL-244, addendum 717 ruling 1: every record row carries the release id
                                "venue_offset_s": round(offset, 3),
                                "collector_started": round(started, 3),
                                "first_trade_id": run.fills[0].trade_id})
                    fh.write(json.dumps(rec, sort_keys=True) + "\n")
                    fh.flush()  # F98 / CL-336: one write call per record
                    written[sym] += 1
    log(f"runs written: {written}")
    rows = [r for r in ke.read_store(out)
            if r.get("collector_started") == round(started, 3)]
    summary = ke.summarise(rows, seed=20261015)
    summary["run_on"] = run_on
    summary["release"] = _release_id_here()
    summary["pairs"] = pairs
    summary["minutes"] = minutes
    summary["venue_offset_s"] = round(offset, 3)
    summary["collector_started"] = round(started, 3)
    # APPENDED, one line per collector run: a summary is never overwritten.
    spath = os.path.join(os.path.dirname(out), "kraken_kappa_summaries.jsonl")
    with open_append(spath, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(summary, sort_keys=True) + chr(10))
    log(f"summary appended -> {spath}")
    return summary


def _print_summary(s: dict) -> None:
    for k, v in s.items():
        if isinstance(v, dict) and "runs" in v:
            print(f"  {k:12} runs {v['runs']:5} informative {v['informative']:4} "
                  f"median {v['kappa_median']} lower95 {v['kappa_lower95']} "
                  f"limit-censored {v['limit_censored_share']}")


def today_utc() -> str:
    """The run day, read from the clock at the I/O boundary only."""
    import datetime as _dt
    return _dt.datetime.now(_dt.timezone.utc).date().isoformat()



def _release_id_here():
    """CL-244 (addendum 717, ruling 1): the release id of the code this run is."""
    from adaptive_apex.governance.live_root import release_id_here
    return release_id_here()


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("--on", default=None,
                   help="run day, YYYY-MM-DD (no clock in the record); required "
                        "for a one-off, the launch day under --continuous")
    p.add_argument("--minutes", type=float, default=30.0)
    p.add_argument("--call-gap-s", type=float, default=0.6)
    p.add_argument("--count", type=int, default=100, help="book levels per side")
    p.add_argument("--pairs", nargs="+", required=True,
                   help="SYMBOL=VENUEPAIR, e.g. BTC-USD=XXBTZUSD")
    p.add_argument("--out", default=ke.KAPPA_STORE)
    p.add_argument("--continuous", action="store_true",
                   help="the standing loop: one collection per interval, the run "
                        "day read from the clock once per cycle (CL-311)")
    p.add_argument("--interval-seconds", type=int, default=86400)
    p.add_argument("--max-cycles", type=int, default=None,
                   help="stop after this many cycles (tests); default forever")
    a = p.parse_args(argv)
    pairs = dict(x.split("=", 1) for x in a.pairs)
    if not a.continuous:
        if not a.on:
            p.error("--on is required for a one-off collection")
        s = collect(pairs=pairs, minutes=a.minutes, call_gap_s=a.call_gap_s,
                    count=a.count, run_on=a.on, out=a.out)
        _print_summary(s)
        return 0
    cycles = 0
    while True:
        run_on = today_utc()                      # the I/O boundary, once per cycle
        started = time.time()
        try:
            s = collect(pairs=pairs, minutes=a.minutes, call_gap_s=a.call_gap_s,
                        count=a.count, run_on=run_on, out=a.out)
            _print_summary(s)
        except Exception as exc:                  # noqa: BLE001 - logged, next cycle
            print(f"kappa_collector: cycle on {run_on} failed: {exc!r}; sleeping to the next")
        sys.stdout.flush()
        cycles += 1
        if a.max_cycles is not None and cycles >= a.max_cycles:
            return 0
        time.sleep(max(0.0, a.interval_seconds - (time.time() - started)))


if __name__ == "__main__":
    # F107 / CL-1238: one process per loop per store, held by the OS for this process's life;
    # a second process of this loop exits 75 and writes nothing (adaptive_apex/runtime/loop_lock.py)
    from adaptive_apex.runtime.loop_lock import hold_for
    hold_for("kappa_collector", __file__)
    # F20 / CL-1339: record what this process runs, for the nightly's runtime reach check. Armed
    # here and never in main(), so a test driving main() never claims this root; fail-open.
    try:
        from adaptive_apex.health.runtime_reach import arm_process
        arm_process("kappa_collector")
    except Exception:
        pass
    raise SystemExit(main())
