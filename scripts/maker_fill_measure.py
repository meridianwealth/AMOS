r"""Collect a book+tape window and replay resting orders over it.

`Y07 CP-POSTONLY` without placing an order. Two modes, deliberately separate so
collection and inference cannot be confused:

    --collect   record book snapshots and the public trade tape to a file
    --replay    fold resting-order counterfactuals over a recorded file

Collection touches only Kraken's PUBLIC endpoints — `Depth` and `Trades`. No
key, no authentication, no order. The replay is pure and offline
(`execution/maker_fill_replay`), so the same file always yields the same answer.

WHY THE TWO MODES. One attempt per horizon would mean one data point per minute.
Recording once and replaying many overlapping start points turns a single window
into many attempts, and lets the horizon be chosen AFTER the data exists rather
than baked into the collection.

WHAT THE NUMBER MEANS, carried to the output so it cannot be read as more:
a LOWER bound on fill probability at the touch, over the horizon stated, grade D
(our own simulation, not a measured fill). A longer horizon can only raise it.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from adaptive_apex.execution.maker_fill_replay import (  # noqa: E402
    FillRate, Trade, replay_resting_order,
)
from adaptive_apex.governance.locked_append import open_append

PAIR = "XXBTZUSD"
OUT = os.path.join("data", "health", "maker_fill_windows.jsonl")


def api(path: str) -> dict:
    with urllib.request.urlopen(f"https://api.kraken.com/0/public/{path}",
                               timeout=15) as r:
        d = json.loads(r.read().decode())
    if d.get("error"):
        raise RuntimeError(f"{path}: {d['error']}")
    return d["result"]


def book(pair: str, depth: int = 10) -> dict:
    res = api(f"Depth?pair={pair}&count={depth}")
    k = next(iter(res))
    return {"bids": [(float(p), float(v)) for p, v, *_ in res[k]["bids"]],
            "asks": [(float(p), float(v)) for p, v, *_ in res[k]["asks"]]}


def tape(pair: str, since=None):
    #: NOT since=0 — that starts ~9 minutes in the past and walks forward 1000
    #: trades a call, so a live book gets compared against replayed history.
    q = f"Trades?pair={pair}" + (f"&since={since}" if since else "")
    res = api(q)
    k = next(x for x in res if x != "last")
    return res[k], res.get("last")


def collect(*, pair: str, minutes: float, book_every_s: float, out: str) -> dict:
    """Record the window. Book snapshots and every trade, with wall times."""
    t0 = time.time()
    deadline = t0 + minutes * 60.0
    books, trades, seen = [], [], set()
    _, cursor = tape(pair)
    while time.time() < deadline:
        try:
            b = book(pair)
            ts_book = time.time()
            books.append({"ts": ts_book, "bids": b["bids"], "asks": b["asks"]})
            rows, cursor = tape(pair, cursor)
            for r in rows:
                key = (r[0], r[1], r[2], r[3])
                if key in seen:
                    continue
                seen.add(key)
                trades.append({"price": float(r[0]), "volume": float(r[1]),
                               "ts": float(r[2]), "side": str(r[3])})
        except Exception as e:                        # noqa: BLE001
            print(f"  fetch failed, continuing: {type(e).__name__}: "
                  f"{str(e)[:70]}")
        time.sleep(book_every_s)
    rec = {"pair": pair, "collected_from": t0, "collected_to": time.time(),
           "book_snapshots": books, "trades": trades,
           "basis": ("Kraken PUBLIC Depth and Trades only; no key, no "
                     "authentication, no order placed")}
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open_append(out, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec) + "\n")
    print(f"collected {len(books)} book snapshots and {len(trades)} trades "
          f"over {(rec['collected_to'] - t0) / 60:.1f} min -> {out}")
    return rec


def replay(*, record: dict, horizon_s: float, side: str) -> dict:
    """One attempt per book snapshot that leaves a full horizon of tape."""
    trades = [Trade(price=t["price"], volume=t["volume"], ts=t["ts"],
                    side=t["side"]) for t in record["trades"]]
    end = record["collected_to"]
    fr = FillRate()
    attempts = []
    for snap in record["book_snapshots"]:
        if snap["ts"] + horizon_s > end:
            continue                      # not enough tape left to be fair
        levels = snap["bids"] if side.upper() == "BUY" else snap["asks"]
        if not levels:
            continue
        price, resting = levels[0]
        r = replay_resting_order(side=side, price=price, queue_ahead=resting,
                                 trades=trades, placed_at=snap["ts"],
                                 horizon_s=horizon_s)
        fr.add(r)
        attempts.append({"ts": snap["ts"], "price": price,
                         "queue_ahead": resting, **r.as_record()})
    out = fr.as_record()
    out.update({"side": side.upper(), "horizon_s": horizon_s,
                "attempts_detail": attempts[:50]})
    return out


def main(argv=None) -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--collect", action="store_true")
    p.add_argument("--replay", action="store_true")
    p.add_argument("--pair", default=PAIR)
    p.add_argument("--minutes", type=float, default=10.0)
    p.add_argument("--book-every-s", type=float, default=3.0)
    p.add_argument("--horizon-s", type=float, default=60.0)
    p.add_argument("--side", default="BUY")
    p.add_argument("--file", default=OUT)
    a = p.parse_args(argv)
    if not (a.collect or a.replay):
        p.error("choose --collect, --replay, or both")

    rec = None
    if a.collect:
        rec = collect(pair=a.pair, minutes=a.minutes,
                      book_every_s=a.book_every_s, out=a.file)
    if a.replay:
        if rec is None:
            with open(a.file, encoding="utf-8") as fh:
                lines = [ln for ln in fh if ln.strip()]
            if not lines:
                print(f"no windows recorded in {a.file}")
                return 1
            rec = json.loads(lines[-1])
        for horizon in sorted({a.horizon_s, 30.0, 120.0, 300.0}):
            r = replay(record=rec, horizon_s=horizon, side=a.side)
            rate = ("n/a" if r["rate"] is None else f"{r['rate']:.1%}")
            med = r["median_time_to_fill_s"]
            print(f"  horizon {horizon:>6.0f}s  attempts {r['attempts']:>4}  "
                  f"fills {r['fills']:>4}  rate {rate:>7}  "
                  f"median time-to-fill "
                  f"{('n/a' if med is None else f'{med:.1f}s'):>7}  "
                  f"traded-through {r['traded_through']}")
            if r["rate_absent"]:
                print(f"            {r['rate_absent']}")
        print()
        print("  LOWER bound at the touch, grade D (own simulation). A longer "
              "horizon can only raise it.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
