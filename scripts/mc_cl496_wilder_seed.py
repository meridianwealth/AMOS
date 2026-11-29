r"""THE PRE-REGISTERED GATE for CL-496 (F124): Wilder's seed is counted in bars
that MOVE the averages, so a run of unchanged closes can no longer start the
seed inside it. Research and the adoption rule, fixed before this first ran:
`research/R-CL496-wilder-seed.md` §0.

The oracle is full-history Wilder written HERE from its definition (seed on
the first n changes of the series, recurse every bar), never imported from the
module under test. W1 compares the SHIPPED `_wilder_rsi` with it at every bar
of planted series carrying runs of unchanged closes, and on the live daily
caches the CL-485 research measured (every bar at n = 2, sampled at the larger
n, every bar on the two crosses that carried the defect). W3 compares every
`rsi2_trend` grid point's position path through the shipped rule before and
after the fix. Indicator values and positions only: no return is read.

    py -3.14 scripts/mc_cl496_wilder_seed.py [--run-on 2026-11-03]
        [--planted 200] [--out PATH]
"""
from __future__ import annotations

import argparse
import contextlib
import json
import os
import random
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.dont_write_bytecode = True

import scripts.run_specifications as rs     # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

R24 = {
    "red": [
        "V1 STATUS-QUO: the seed counted in every bar, 50n back (W1 on the "
        "crosses and on planted runs longer than the seed)",
        "V2 DOUBLED: the seed counted in every bar, 100n back (W1 on planted "
        "runs longer than 100n)",
    ],
    "green": [
        "the shipped _wilder_rsi, the seed counted in nonzero changes: W1-W5 "
        "on both fixed seeds and the fresh one, and on the live caches",
    ],
    "same_path": (
        "plant and twin are called on the same series at the same bars and "
        "compared with the same oracle; a plant replaces ONE run_specifications "
        "attribute (_wilder_rsi) for its run, and the oracle never reads it"),
    "seeds": {"fixed": [9, 496], "fresh": "the run day"},
}

TOL = 1e-9
NS = (2, 7, 14, 21)
CROSSES = ("AUDZAR.FOREX", "CADZAR.FOREX")


def oracle(s, n):
    """Full-history Wilder: the definition, from the series start."""
    out = [None] * len(s)
    if len(s) <= n:
        return out
    ag = sum(max(s[j][1] - s[j - 1][1], 0.0) for j in range(1, n + 1)) / n
    al = sum(max(s[j - 1][1] - s[j][1], 0.0) for j in range(1, n + 1)) / n
    out[n] = 100.0 if al == 0 else 100.0 - 100.0 / (1.0 + ag / al)
    for j in range(n + 1, len(s)):
        d = s[j][1] - s[j - 1][1]
        ag = (ag * (n - 1) + max(d, 0.0)) / n
        al = (al * (n - 1) + max(-d, 0.0)) / n
        out[j] = 100.0 if al == 0 else 100.0 - 100.0 / (1.0 + ag / al)
    return out


def _counted_all(mult):
    """The status quo's seed rule, with the seed `mult` x n bars back."""
    def f(s, i, n):
        start = max(1, i - mult * n)
        if i - start + 1 < n:
            return None
        ag = sum(max(s[j][1] - s[j - 1][1], 0.0) for j in range(start, start + n)) / n
        al = sum(max(s[j - 1][1] - s[j][1], 0.0) for j in range(start, start + n)) / n
        for j in range(start + n, i + 1):
            d = s[j][1] - s[j - 1][1]
            ag = (ag * (n - 1) + max(d, 0.0)) / n
            al = (al * (n - 1) + max(-d, 0.0)) / n
        if al == 0:
            return 100.0
        return 100.0 - 100.0 / (1.0 + ag / al)
    return f


def _skip_zero(s, i, n):
    """W6, the proof check: zero-change bars SKIPPED entirely."""
    ch = [s[j][1] - s[j - 1][1] for j in range(1, i + 1)]
    ch = [d for d in ch if d != 0.0]
    if len(ch) < n:
        return None
    ag = sum(max(d, 0.0) for d in ch[:n]) / n
    al = sum(max(-d, 0.0) for d in ch[:n]) / n
    for d in ch[n:]:
        ag = (ag * (n - 1) + max(d, 0.0)) / n
        al = (al * (n - 1) + max(-d, 0.0)) / n
    return 100.0 if al == 0 else 100.0 - 100.0 / (1.0 + ag / al)


def planted(rnd: random.Random, n: int):
    """A random walk printed at 4 decimals with 0-3 runs of unchanged closes,
    each 0 to 5x the seed long, at random positions."""
    m = rnd.randint(600, 1400)
    px, s, i = 50.0 + rnd.random() * 100, [], 0
    runs = sorted(rnd.sample(range(50, m - 50), rnd.randint(0, 3)))
    lens = {r: rnd.randint(0, 5 * rs.WILDER_SEED_BARS * n) for r in runs}
    while len(s) < m:
        if i in lens:
            for _ in range(lens[i]):
                s.append((f"d{len(s):05d}", round(px, 4)))
        px *= 1 + rnd.gauss(0, 0.01)
        s.append((f"d{len(s):05d}", round(px, 4)))
        i += 1
    return s


def max_err(fn, s, n, bars):
    o = oracle(s, n)
    worst = 0.0
    for i in bars:
        a, b = fn(s, i, n), o[i]
        if a is None or b is None:
            if (a is None) != (b is None) and i > n:
                worst = max(worst, float("inf"))
            continue
        worst = max(worst, abs(a - b))
    return worst


def run_planted(seed: int, k: int, fn) -> dict:
    rnd = random.Random(seed)
    worst, bad, worlds = 0.0, 0, 0
    for _ in range(k):
        n = rnd.choice(NS)
        s = planted(rnd, n)
        e = max_err(fn, s, n, range(n + 1, len(s), 3))
        worlds += 1
        worst = max(worst, e)
        bad += e > TOL
    return {"worlds": worlds, "worst": worst, "worlds_off": bad}


def live_series():
    from adaptive_apex.research.family_scope import read_closes
    insts = set()
    for p in ("data/loop_state/bg_failures.jsonl", "data/loop_state/bg_passes.jsonl"):
        path = os.path.join(ROOT, p)
        if not os.path.exists(path):
            continue
        for ln in open(path, encoding="utf-8"):
            if '"rsi_reversion"' not in ln and '"rsi2_trend"' not in ln:
                continue
            r = json.loads(ln)
            if r.get("interval") == "1d" and r.get("instrument"):
                insts.add(r["instrument"])
    root = ROOT
    out = {}
    for sym in sorted(insts | set(CROSSES)):
        f = os.path.join(root, "data", "cache", f"{sym.replace('.', '_')}_daily.csv")
        if os.path.exists(f):
            s = read_closes(f)
            if len(s) > 300:
                out[sym] = s
    return out


def run_live(series: dict, fn) -> dict:
    res = {"instruments": len(series), "worst": 0.0, "off": {}}
    for sym, s in series.items():
        for n in NS:
            step = 1 if (n == 2 or sym in CROSSES) else 13
            e = max_err(fn, s, n, range(n + 1, len(s), step))
            if e > TOL:
                res["off"][f"{sym}@{n}"] = e
            res["worst"] = max(res["worst"], e)
    return res


def w3_positions(series: dict, before, after) -> dict:
    """Every rsi2_trend grid point's position path, through the shipped rule,
    with `_wilder_rsi` as `before` and as `after`. Positions only."""
    moved = {}
    for sym, s in series.items():
        for p in rs.GRIDS["rsi2_trend"][0]:
            paths = []
            for fn in (before, after):
                with _patched(fn):
                    pos, path = 0, []
                    for i in range(rs.WARMUP, len(s)):
                        pos = rs.r_rsi2_trend(s, i, p, pos)
                        path.append(pos)
                paths.append(path)
            diff = sum(a != b for a, b in zip(*paths))
            if diff:
                moved[f"{sym}@{json.dumps(p, sort_keys=True)}"] = diff
    return moved


@contextlib.contextmanager
def _patched(fn):
    saved = rs._wilder_rsi
    rs._wilder_rsi = fn
    try:
        yield
    finally:
        rs._wilder_rsi = saved


PLANTS = {"V1": _counted_all(50), "V2": _counted_all(100)}


def main(argv=None) -> int:
    for _stream in (sys.stdout, sys.stderr):   # UTF-8 on a pipe (CL-981); stdlib-only script
        if hasattr(_stream, "reconfigure"):
            _stream.reconfigure(encoding='utf-8', errors='backslashreplace')
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--run-on", default=None)
    ap.add_argument("--planted", type=int, default=200)
    ap.add_argument("--skip-live", action="store_true")
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    seeds = list(R24["seeds"]["fixed"])
    if a.run_on:
        seeds.append(int(a.run_on.replace("-", "")))
    tmp_root = os.path.normcase(os.path.realpath(tempfile.gettempdir()))
    outside: list = []

    def _hook(event, args):
        if event == "open" and args and isinstance(args[0], (str, bytes, os.PathLike)):
            mode = args[1] if len(args) > 1 else "r"
            flags = args[2] if len(args) > 2 else 0
            writing = (isinstance(mode, str) and any(ch in mode for ch in "wax+")) or (
                isinstance(flags, int) and flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT))
            if writing:
                pth = os.path.normcase(os.path.realpath(os.fsdecode(args[0])))
                if not pth.startswith(tmp_root):
                    outside.append(pth)
    sys.addaudithook(_hook)
    shipped = rs._wilder_rsi
    out = {"gate": "mc_cl496_wilder_seed", "seeds": seeds, "planted": {}, "plants": {}}
    green = True
    for sd in seeds:
        r = run_planted(sd, a.planted, shipped)
        again = run_planted(sd, 10, shipped) == run_planted(sd, 10, shipped)
        w6 = run_planted(sd, max(10, a.planted // 4), _skip_zero)
        out["planted"][str(sd)] = {"shipped": r, "W4_deterministic": again, "W6_skip_zero": w6}
        ok = r["worlds_off"] == 0 and again
        green = green and ok
        print(f"seed {sd}: shipped {r}  W6 {w6}  W4 {again}")
    for name, fn in PLANTS.items():
        r = run_planted(seeds[0], a.planted, fn)
        red = r["worlds_off"] > 0
        out["plants"][name] = {"red": red, **r}
        green = green and red
        print(f"plant {name}: {'RED' if red else 'NOT RED'} {r}")
    if not a.skip_live:
        series = live_series()
        live = run_live(series, shipped)
        sq = run_live({k: v for k, v in series.items() if k in CROSSES}, PLANTS["V1"])
        # rsi2_trend's ruled scope is equities (R-CL473-3): neither fx nor crypto
        moved = w3_positions({k: v for k, v in series.items()
                              if not k.endswith((".FOREX", ".CC"))},
                             PLANTS["V1"], shipped)
        out["live"] = {"W1_shipped": live, "W2_status_quo_on_crosses": sq, "W3_moved": moved}
        w1 = not live["off"]
        w2 = all(any(k.startswith(c) and v > 1.0 for k, v in sq["off"].items()) for c in CROSSES
                 if c in series)
        out["live"]["W1"], out["live"]["W2"], out["live"]["W3"] = w1, w2, not moved
        print(f"live: {live['instruments']} instruments, W1 {w1} (worst {live['worst']:.3g}), "
              f"W2 {w2} {sq['off']}, W3 moved {len(moved)} {dict(list(moved.items())[:4])}")
        green = green and w1 and w2 and not moved
    out["W5_hermetic"] = not outside
    print(f"W5 hermetic: {out['W5_hermetic']}" + (f" {sorted(set(outside))[:5]}" if outside else ""))
    green = green and out["W5_hermetic"]
    out["verdict"] = (("GREEN" if green else "RED")
                      + f" — {len(seeds)} seed(s), {len(out['plants'])} plant(s) run")
    print(out["verdict"])
    if a.out:
        from adaptive_apex.governance.gate_report import write_record
        write_record(json.dumps(out, indent=2, sort_keys=True, default=str), a.out)
    return 0 if green else 1


if __name__ == "__main__":
    sys.exit(main())
