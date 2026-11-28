"""F199 / CL-851 step 1: break each option alone, measured on this tree.

    py -3.14 research/measure_f199_cl851_options.py --out artifacts/f199_cl851/step1.json

Three legs, one per option family, over EVERY family in `rs.SINGLE`, on the
first point of each family's grid (`rs.GRIDS[fam][0]`):

  O1 (census)  `rule_bench.causal` with `max_cuts` cuts on (a) a REAL series
               (the first ticker of `--ticker` found by `rs.load_prices`) and
               (b) a seeded log-normal walk. Reports moved / checked / decision
               bars and seconds.
  O2 (prefix)  the engine handing the rule `s[:i+1]`: positions compared bar for
               bar with the whole-series loop, and the time ratio.
  O3 (view)    a read-only view that RAISES on any index past i (and on len()
               or a negative index, which reach the end): which families it
               refuses, with the first refusal named.

The record says what each leg CANNOT see: aux inputs are read through
`_aux_at` / `_aux_before` by date, which none of the three legs changes.
Writes no store; the artifact goes where `--out` says.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "scripts"))

import numpy as np  # noqa: E402

import run_specifications as rs  # noqa: E402
from adaptive_apex.research import rule_bench as rb  # noqa: E402


class FutureRead(Exception):
    pass


class PrefixView:
    """`s` seen at bar i: an index past i, a negative index or len() raises."""

    def __init__(self, s, i):
        self._s, self._i = s, i

    def __getitem__(self, k):
        if isinstance(k, slice):
            start, stop, step = k.start, k.stop, k.step
            if stop is None or (stop is not None and (stop < 0 or stop > self._i + 1)) \
                    or (start is not None and start < 0):
                raise FutureRead(f"slice {k} at bar {self._i}")
            return self._s[k]
        if k < 0 or k > self._i:
            raise FutureRead(f"index {k} at bar {self._i}")
        return self._s[k]

    def __len__(self):
        raise FutureRead(f"len() at bar {self._i}")

    def __iter__(self):
        raise FutureRead(f"iteration at bar {self._i}")


class StepView:
    """O7 (step 3's refinement): `s` as it stood at bar i, WITHOUT a copy. len() is i+1,
    a negative index counts from bar i, an index past i raises, and a slice is clipped to bar i.
    `_base` is the whole series, read ONLY by the two cached causal paths (the hybrid the B
    sources describe: compute the whole path once, reveal it bar by bar)."""

    def __init__(self, s, i):
        self._base, self._i = s, i

    def __len__(self):
        return self._i + 1

    def __getitem__(self, k):
        if isinstance(k, slice):
            return [self._base[j] for j in range(*k.indices(self._i + 1))]
        if k < 0:
            k += self._i + 1
            if k < 0:
                raise IndexError("before the first bar")
        if k > self._i:
            raise FutureRead(f"index {k} at bar {self._i}")
        return self._base[k]

    def __iter__(self):
        return (self._base[j] for j in range(self._i + 1))


def _base(s):
    return getattr(s, "_base", s)


def leg_stepview(fn, s, p):
    """O7 on the shipped rules: the two cached paths (`_ema`, `_vrp_path`) are served from the
    underlying series, every other read goes through the view. Positions compared with the
    whole-series loop, and the time ratio."""
    orig_ema, orig_vrp = rs._ema, rs._vrp_path
    rs._ema = lambda ss, i, n, cache=None: (orig_ema(_base(ss), i, n) if cache is None
                                             else orig_ema(_base(ss), i, n, cache))
    rs._vrp_path = lambda ss, pp: orig_vrp(_base(ss), pp)
    try:
        t0 = time.perf_counter()
        whole, pos = [], 0
        for i in range(rs.WARMUP, len(s)):
            pos = fn(s, i, p, pos)
            whole.append(pos)
        tw = time.perf_counter() - t0
        t1 = time.perf_counter()
        got, pos, err = [], 0, None
        try:
            for i in range(rs.WARMUP, len(s)):
                pos = fn(StepView(s, i), i, p, pos)
                got.append(pos)
        except Exception as exc:  # noqa: BLE001
            err = f"{type(exc).__name__}: {exc}"
        tv = time.perf_counter() - t1
    finally:
        rs._ema, rs._vrp_path = orig_ema, orig_vrp
    return {"bars": len(whole), "differ": (sum(1 for a, b in zip(whole, got) if a != b)
                                           if err is None else None),
            "error": err, "whole_s": round(tw, 4), "view_s": round(tv, 4),
            "ratio": round(tv / tw, 1) if tw > 0 else None}


def walk(n, seed):
    rng = np.random.default_rng(seed)
    px = 100.0 * np.exp(np.cumsum(rng.normal(0.0003, 0.012, n)))
    import datetime as dt
    d0 = dt.date(2000, 1, 3)
    out, d = [], d0
    for v in px:
        while d.weekday() >= 5:
            d += dt.timedelta(days=1)
        out.append((d.isoformat(), float(v)))
        d += dt.timedelta(days=1)
    return out


def leg_census(fn, s, p, cuts):
    t = time.perf_counter()
    try:
        r = rb.causal(fn, s, p, warmup=rs.WARMUP, max_cuts=cuts)
        r["error"] = None
    except Exception as exc:  # noqa: BLE001
        r = {"error": f"{type(exc).__name__}: {exc}"}
    r["seconds"] = round(time.perf_counter() - t, 3)
    return r


def leg_prefix(fn, s, p):
    t0 = time.perf_counter()
    whole, pos = [], 0
    for i in range(rs.WARMUP, len(s)):
        pos = fn(s, i, p, pos)
        whole.append(pos)
    tw = time.perf_counter() - t0
    t1 = time.perf_counter()
    pref, pos, err = [], 0, None
    try:
        for i in range(rs.WARMUP, len(s)):
            pos = fn(s[:i + 1], i, p, pos)
            pref.append(pos)
    except Exception as exc:  # noqa: BLE001
        err = f"{type(exc).__name__}: {exc}"
    tp = time.perf_counter() - t1
    diff = sum(1 for a, b in zip(whole, pref) if a != b)
    return {"bars": len(whole), "differ": diff if err is None else None, "error": err,
            "whole_s": round(tw, 4), "prefix_s": round(tp, 4),
            "ratio": round(tp / tw, 1) if tw > 0 else None,
            "decision_changes": sum(1 for k in range(1, len(whole)) if whole[k] != whole[k - 1])}


def leg_view(fn, s, p):
    pos = 0
    for i in range(rs.WARMUP, len(s)):
        try:
            pos = fn(PrefixView(s, i), i, p, pos)
        except FutureRead as fr:
            return {"refused": True, "first": str(fr)}
        except Exception as exc:  # noqa: BLE001
            return {"refused": True, "first": f"{type(exc).__name__}: {exc}"}
    return {"refused": False, "first": None}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--ticker", default="SPY")
    ap.add_argument("--cuts", type=int, default=20)
    ap.add_argument("--bars", type=int, default=2500)
    ap.add_argument("--prefix-bars", type=int, default=1200)
    ap.add_argument("--seed", type=int, default=851)
    ap.add_argument("--leg", choices=("all", "stepview"), default="all",
                    help="stepview: step 3's O7 leg alone, on the walk and the real series")
    a = ap.parse_args(argv)
    prices = rs.load_prices()
    real = sorted(prices.get(a.ticker, {}).items())[-a.bars:]
    syn = walk(a.bars, a.seed)
    out = {"script": "research/measure_f199_cl851_options.py", "seed": a.seed,
           "ticker": a.ticker, "real_bars": len(real),
           "real_span": [real[0][0], real[-1][0]] if real else None,
           "cuts": a.cuts, "prefix_bars": a.prefix_bars, "warmup": rs.WARMUP,
           "families": {}}
    if a.leg == "stepview":
        out["leg"] = "stepview"
        for fam in sorted(rs.SINGLE):
            fn, g = rs.SINGLE[fam], rs.GRIDS.get(fam)
            p = dict(g[1]) if g else {}
            row = {"params": p, "stepview_syn": leg_stepview(fn, syn[:a.prefix_bars], p),
                   "stepview_real": leg_stepview(fn, real[:a.prefix_bars], p)}
            out["families"][fam] = row
            print(fam, json.dumps(row, default=str)[:300], flush=True)
        from adaptive_apex.governance.gate_report import write_record
        write_record(json.dumps(out, indent=1, default=str), a.out)
        print("WROTE", a.out)
        return
    for fam in sorted(rs.SINGLE):
        fn = rs.SINGLE[fam]
        # rs.GRIDS[fam] is (grid, candidate): the candidate is the point judged
        g = rs.GRIDS.get(fam)
        p = dict(g[1]) if g else {}
        row = {"params": p}
        row["census_real"] = leg_census(fn, real, p, a.cuts) if len(real) > rs.WARMUP + 10 else None
        row["census_syn"] = leg_census(fn, syn, p, a.cuts)
        row["prefix"] = leg_prefix(fn, syn[:a.prefix_bars], p)
        row["view"] = leg_view(fn, syn[:a.prefix_bars], p)
        out["families"][fam] = row
        print(fam, json.dumps({k: row[k] for k in ("census_real", "census_syn", "prefix", "view")},
                              default=str)[:400], flush=True)
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    from adaptive_apex.governance.gate_report import write_record
    write_record(json.dumps(out, indent=1, default=str), a.out)
    print("WROTE", a.out)


if __name__ == "__main__":
    main()
