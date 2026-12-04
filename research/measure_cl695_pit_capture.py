"""F174 / CL-695 (R-CL695-1, RULED addendum 1609 item 5) -- the up-share against
the down-share, measured on the POINT-IN-TIME REPLAYS the creation judge
already ran (CL-721 / R-L02-1), not on the 45-67 day paper record.

READ-ONLY over the live stores. Inputs, named (R4 step 1):

* <root>/data/trials/pit_replays.jsonl -- one row per judged holdout replay:
  strategy, family, the replayed candidate, window start and end, the
  admissibility label (`ADMISSIBLE` / `WINDOW-CONTAMINATED`), replay_on.
* <root>/data/trials/kc4_pool.jsonl -- `instrument_bar_size` per strategy.
* <root>/data/cache/ -- read ONLY through the door, `market_data.get_bars`
  (POINTERS.md, 2026-10-22: the cache is read through the door or the shared
  readers, never a plain read). Every vendor fetch is patched to raise, so a
  series the cache cannot serve is reported NOT-SERVED, never fetched.

The rows hold no positions, so they are REBUILT with the judge's own
`pit_replay.judged_positions` (the station's p-bar, or the point's 0/1 walk).

Per replay, over its window only (held out: the development span is never read
for the statistic):

* U = sum(p r | r > 0) / sum(r | r > 0)   (share of the rises caught)
* D = sum(p r | r < 0) / sum(r | r < 0)   (share of the falls taken)
* S = U - D. An exposure cut with no timing has E[U] = E[D] = mean exposure.
* lag: `--lag 2` (default) is the paper engine's convention (decide at t-1,
  fill at t's close, so the position built on bar i earns bar i+2's return);
  `--lag 1` is the judge's same-bar convention, reported as a sensitivity.
* null: circular shifts of the window's position path (exposure and the
  path's own autocorrelation kept, its alignment with returns broken), N shifts
  from a threaded seed; one-sided p = (1 + #{S_k >= S}) / (1 + N).
* Henriksson-Merton: y = a + b r + g max(r, 0), g with a Newey-West t (lag
  floor(4 (n/100)^(2/9))).

No wall clock is read: dates come from the rows and the series.

Usage:
    py -3.14 research/measure_cl695_pit_capture.py --root LIVE_TREE --out OUT.jsonl \
 [--lag 2] [--shifts 999] [--seed 695]
"""
from __future__ import annotations

import argparse
import json
import math
import pathlib
import zlib
import sys

HERE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))

import numpy as np  # noqa: E402

from adaptive_apex.data_vendors import market_data as md  # noqa: E402
from adaptive_apex.research.pit_replay import judged_positions  # noqa: E402
import scripts.run_specifications as rs  # noqa: E402


def _no_fetch(*a, **k):
    raise RuntimeError("vendor fetch refused: this measurement reads the cache only")


def _rows(path):
    out = []
    with open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            line = line.strip("\x00").strip()
            if not line:
                continue
            try:
                out.append(json.loads(line))
            except ValueError:
                continue
    return out


def bar_sizes(pool_path, ids):
    got = {}
    for r in _rows(pool_path):
        sid = r.get("strategy_id")
        if sid in ids and r.get("instrument_bar_size"):
            got[sid] = r["instrument_bar_size"]
    return got


def capture(p, r):
    p = np.asarray(p, float)
    r = np.asarray(r, float)
    up, dn = r > 0, r < 0
    su, sd = r[up].sum(), r[dn].sum()
    if su <= 0 or sd >= 0:
        return None, None
    return float((p[up] * r[up]).sum() / su), float((p[dn] * r[dn]).sum() / sd)


def shift_null(p, r, shifts, rng):
    p = np.asarray(p, float)
    r = np.asarray(r, float)
    n = len(p)
    up, dn = r > 0, r < 0
    su, sd = r[up].sum(), r[dn].sum()
    ks = rng.integers(1, n, size=shifts)
    out = np.empty(shifts)
    for j, k in enumerate(ks):
        q = np.roll(p, int(k))
        out[j] = (q[up] * r[up]).sum() / su - (q[dn] * r[dn]).sum() / sd
    return out


def hm_gamma(p, r):
    p = np.asarray(p, float)
    r = np.asarray(r, float)
    y = p * r
    X = np.column_stack([np.ones_like(r), r, np.maximum(r, 0.0)])
    n = len(y)
    try:
        XtX_inv = np.linalg.inv(X.T @ X)
    except np.linalg.LinAlgError:
        return None, None
    beta = XtX_inv @ X.T @ y
    e = y - X @ beta
    L = int(math.floor(4 * (n / 100.0) ** (2.0 / 9.0)))
    Xe = X * e[:, None]
    S = Xe.T @ Xe
    for l in range(1, L + 1):
        w = 1 - l / (L + 1)
        G = Xe[l:].T @ Xe[:-l]
        S += w * (G + G.T)
    V = XtX_inv @ S @ XtX_inv
    se = math.sqrt(V[2, 2]) if V[2, 2] > 0 else None
    return float(beta[2]), (float(beta[2] / se) if se else None)


def measure(row, bar_size, *, lag, shifts, seed, span="window", paths=None):
    sym, iv = bar_size.rsplit(" ", 1)
    base = {"strategy_id": row["strategy_id"], "family": row["family"], "instrument": sym,
            "interval": iv, "admissibility": (row.get("admissibility") or {}).get("state"),
            "window_start": row["window_start"], "window_end": row["window_end"],
            "window_bars_recorded": row.get("window_bars"), "replay_on": row["replay_on"],
            "paper_sharpe": row.get("paper_sharpe"), "lag": lag, "span": span}
    try:
        series = md.get_bars({"symbol": sym}, interval=iv, fetched_on=str(row["replay_on"])[:10])
    except Exception as exc:  # noqa: BLE001
        return dict(base, state="NOT-SERVED", why=f"{type(exc).__name__}: {str(exc)[:160]}")
    we = str(row["window_end"])
    series = [b for b in series if str(b[0]) <= we]
    if len(series) <= rs.WARMUP + 2:
        return dict(base, state="SHORT")
    try:
        pos = judged_positions(row["family"], row["candidate"], series)
    except Exception as exc:  # noqa: BLE001
        return dict(base, state="POSITIONS-FAILED", why=f"{type(exc).__name__}: {str(exc)[:160]}")
    closes = [float(b[1]) for b in series]
    ws = str(row["window_start"])
    P, R, T = [], [], []
    for k in range(len(pos)):
        i = rs.WARMUP + k
        j = i + lag
        if j >= len(series):
            continue
        in_window = str(series[j][0]) >= ws
        if in_window != (span == "window"):
            continue
        if closes[j - 1] <= 0:
            continue
        P.append(float(pos[k]))
        R.append(closes[j] / closes[j - 1] - 1.0)
        T.append(str(series[j][0]))
    if len(P) < 30:
        return dict(base, state="SHORT", n=len(P))
    U, D = capture(P, R)
    if U is None:
        return dict(base, state="NO-SIGN", n=len(P))
    S = U - D
    rng = np.random.default_rng([seed, zlib.crc32(row["strategy_id"].encode())])
    null = shift_null(P, R, shifts, rng)
    g, gt = hm_gamma(P, R)
    if paths is not None:
        paths[row["strategy_id"]] = {"dates": T, "p": P, "r": R}
    return dict(base, state="MEASURED", n=len(P), exposure=float(np.mean(P)),
                pos_min=float(min(P)), pos_max=float(max(P)), U=U, D=D, S=S,
                flips=int(sum(1 for a, b in zip(P, P[1:]) if a != b)),
                p_shift=float((1 + np.sum(null >= S)) / (1 + shifts)),
                null_mean=float(null.mean()), null_sd=float(null.std()),
                hm_gamma=g, hm_t=gt,
                instrument_return=float(np.prod(1 + np.asarray(R)) - 1))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--lag", type=int, default=2)
    ap.add_argument("--shifts", type=int, default=999)
    ap.add_argument("--seed", type=int, default=695)
    ap.add_argument("--paths", default=None,
                    help="also write each measured rule's dated (p, r) path as one JSON object, "
                         "for the joint calendar-time null")
    ap.add_argument("--span", choices=("window", "dev"), default="window",
                    help="window: the held-out replay window (the statistic); dev: the development "
                         "span before it, IN-SAMPLE, measured only to show the selection break")
    a = ap.parse_args(argv)
    root = pathlib.Path(a.root)
    md.CACHE = root / "data" / "cache"
    for name in ("eod_rows", "eodhd_minutes", "binance_minutes", "_api_key"):
        setattr(md, name, _no_fetch)
    replays = _rows(root / "data" / "trials" / "pit_replays.jsonl")
    sizes = bar_sizes(root / "data" / "trials" / "kc4_pool.jsonl", {r["strategy_id"] for r in replays})
    out, paths = [], ({} if a.paths else None)
    for row in replays:
        bs = sizes.get(row["strategy_id"])
        if not bs:
            out.append({"strategy_id": row["strategy_id"], "state": "NO-BAR-SIZE"})
            continue
        out.append(measure(row, bs, lag=a.lag, shifts=a.shifts, seed=a.seed, span=a.span,
                           paths=paths))
        print(out[-1]["strategy_id"], out[-1]["state"], out[-1].get("S"), flush=True)
    from adaptive_apex.governance.gate_report import write_record
    write_record("".join(json.dumps(o, sort_keys=True) + "\n" for o in out), a.out)
    if a.paths:
        write_record(json.dumps(paths, sort_keys=True), a.paths)


if __name__ == "__main__":
    main()
