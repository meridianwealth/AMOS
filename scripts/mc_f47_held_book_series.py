"""F47 `HELD-BOOK-SERIES-KEY` (fault CL-147) — the held book's series lookup,
planted and twinned, plus the asynchrony question the research raised.

WHAT IS SIMULATED. Seeded synthetic estates: a registry of instruments, a
random subset DECLARED onto another research symbol, a cache holding each
instrument under the key the declaration says it is replayed on. Every arm
builds the held book (or the g4 input) through the SHIPPED
`research/held_book.py` functions with one component swapped for the defect,
and a detector reads the result against the world's own truth.

ARMS
  KEYED-ON-REGISTRY   the pre-fix loader (`load_adjusted_series(instrument)`):
                      a declared, cached member is excluded as absent.
  SILENT-ABSENCE      an exclusion that does not name the declared key, so a
                      declared series that is genuinely missing reads as the
                      registry instrument's own absence.
  OVER-SUBSTITUTE     a resolver that substitutes for UNDECLARED instruments
                      too: an undeclared member is replayed on another series.
  ASYNC-MEMBER        the research leg (Epps 1979; Lo & MacKinlay 1990;
                      Burns, Engle & Mezrich 1998): one common factor, the
                      candidate observed at the US close, the member observed
                      at a close ~5 hours EARLIER with 20% stale prints. The
                      plant reads g4's own lower-tail correlation on the
                      asynchronous member; the twin on a synchronous series
                      of the same exposure. Detector: the reading falls more
                      than 0.10 below the synchronous truth. It measures WHY
                      the declared US-close proxy, not the LSE series, is the
                      member's g4 input: the asynchronous series would
                      UNDERSTATE co-movement with every US-close candidate.

R1 — BASES. Tolerance 0.10 on the MEAN gap over `REPS` worlds: chosen a
priori. Measured by this gate on 2026-10-08 (seeds 7, 11 and five run days):
the twin's mean gap stays inside +/-0.03 and the plant's sits at 0.23-0.27,
so 0.10 separates them with margin both ways. **This gate's FIRST version was
FALSE**: it read ONE draw per seed, its twin was a hard-coded `False` that
could not alarm, and its basis said 0.10 was twice the twin's spread. Given a
real twin, one draw's twin gap reached 0.20 and a twin alarmed on a fresh
seed — the single-draw tail correlation is as noisy as the effect.
Async lag 5/6.5 of a session and 20% stale: chosen a priori to resemble a
London 16:30 close against a New York 16:00 close and a thin ETF; the cached
ISUS.LSE vs SPY.US reads daily corr 0.51 and lag-1 cross corr 0.22, measured
2026-10-08 on this tree.

DETERMINISM: every world from `random.Random(seed)`; the fresh seed is the
`--run-on` day, threaded, never a clock inside a decision.
"""

from __future__ import annotations

import argparse
import json
import math
import pathlib
import random
import sys
import tempfile

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.research import held_book as hb                  # noqa: E402
from adaptive_apex.research.tail_correlation import tail_correlations  # noqa: E402
from adaptive_apex.testing import t0_parity                         # noqa: E402

R24 = {
    "red": [
        "KEYED-ON-REGISTRY: the pre-fix loader keys the cache on the registry "
        "instrument, so a declared and cached member is excluded as absent",
        "SILENT-ABSENCE: an exclusion that omits the declared key, so a "
        "missing declared series reads as the instrument's own absence",
        "OVER-SUBSTITUTE: a resolver that substitutes for undeclared "
        "instruments too, replaying a member on a series nobody declared",
        "ASYNC-MEMBER: g4's tail correlation read on an asynchronous, "
        "stale-priced member series instead of the synchronous one",
    ],
    "green": [
        "the shipped `held_book.load_research_series` / `research_symbol` "
        "path, and the synchronous series, on each of the same worlds - "
        "0 alarms",
    ],
    "same_path": (
        "plant and twin build the held book through the SAME "
        "`held_book_members` over the SAME synthetic cache and registry, or "
        "read the SAME `tail_correlations` over the SAME common factor; they "
        "differ only in the one swapped component"),
    "seeds": {"fixed": [7, 11], "fresh": "the --run-on day"},
}

TOL = 0.10


def _dates(n):
    out, y, m, d = [], 2000, 1, 1
    for _ in range(n):
        out.append(f"{y:04d}-{m:02d}-{d:02d}")
        d += 1
        if d > 28:
            d, m = 1, m + 1
        if m > 12:
            m, y = 1, y + 1
    return out


def _world(seed, root):
    """A registry of 8 instruments, 3 declared onto another symbol."""
    rng = random.Random(seed)
    ds = _dates(300)
    insts = [f"I{k}.XX" for k in range(8)]
    declared = set(rng.sample(insts, 3))
    spec = {i: {"symbol": f"P{i[1]}.US", "field": "adjusted_close"} for i in declared}
    for i in insts:
        sym = spec[i]["symbol"] if i in spec else i
        px, rows = 100.0, []
        for d in ds:
            px *= math.exp(rng.gauss(0.0003, 0.01))
            rows.append(f"{d},{px:.6f}")
        stem = sym.replace("/", "-").replace(".", "_")
        (root / f"{stem}_daily.csv").write_text("date,value\n" + "\n".join(rows) + "\n",
                                               encoding="utf-8")
    reg = [{"strategy_id": f"S{k}", "family": "buy_and_hold", "instrument": i}
           for k, i in enumerate(insts)]
    frozen = [{"strategy_id": r["strategy_id"], "family": "buy_and_hold", "params": {}}
              for r in reg]
    scores = {r["strategy_id"]: (1.0, "") for r in reg}
    return reg, frozen, scores, spec


def _book(reg, frozen, scores, series_of, symbol_of=None):
    return hb.held_book_members(reg, frozen, scores, series_of=series_of,
                                cost_of=lambda i: 0.0005, symbol_of=symbol_of)


def _with_spec(spec, fn):
    saved = dict(t0_parity.SERIES_SPEC)
    t0_parity.SERIES_SPEC.clear()
    t0_parity.SERIES_SPEC.update(spec)
    try:
        return fn()
    finally:
        t0_parity.SERIES_SPEC.clear()
        t0_parity.SERIES_SPEC.update(saved)


def arm_keyed(seed, root):
    reg, frozen, scores, spec = _world(seed, root)

    def detect(series_of):
        book, ex = _with_spec(spec, lambda: _book(reg, frozen, scores, series_of))
        return any(r["instrument"] in spec and "no cached series" in ex.get(r["strategy_id"], "")
                   for r in reg)
    return (detect(lambda i: hb.load_adjusted_series(i, root)),
            _with_spec(spec, lambda: detect(lambda i: hb.load_research_series(i, root).rows)))


def arm_silent(seed, root):
    reg, frozen, scores, spec = _world(seed, root)
    gone = sorted(spec)[0]                       # its declared file removed
    sym = spec[gone]["symbol"]
    (root / f"{sym.replace('.', '_')}_daily.csv").unlink()
    sid = next(r["strategy_id"] for r in reg if r["instrument"] == gone)

    def detect(symbol_of):
        _b, ex = _with_spec(spec, lambda: _book(
            reg, frozen, scores, lambda i: hb.load_research_series(i, root).rows,
            symbol_of=symbol_of))
        return repr(sym) not in ex.get(sid, "")
    return detect(None), detect(t0_parity.research_symbol)


def arm_over(seed, root):
    reg, frozen, scores, spec = _world(seed, root)
    proxy = spec[sorted(spec)[0]]["symbol"]

    def over(i):                                 # substitutes EVERYTHING
        s, d = t0_parity.research_symbol(i)
        return hb.load_adjusted_series(s if d else proxy, root)

    def detect(series_of):
        book, _ = _with_spec(spec, lambda: _book(reg, frozen, scores, series_of))
        got = {sid: r for sid, r, _w in book}
        for row in reg:
            if row["instrument"] in spec:
                continue
            own, _ = hb.replay_daily_returns(
                "buy_and_hold", {}, hb.load_adjusted_series(row["instrument"], root), 0.0005)
            if got.get(row["strategy_id"]) != own:
                return True
        return False
    return (detect(over),
            detect(lambda i: _with_spec(spec, lambda: hb.load_research_series(i, root).rows)))


#: Replications per seed for the ASYNC arm. A lower-tail correlation at
#: q=0.10 over 2,000 days rests on ~40-90 joint observations, and ONE draw's
#: twin-to-truth gap was measured by this gate's first version at up to 0.20 —
#: as large as the effect. The research claim is about BIAS, so the detector
#: reads the MEAN gap over REPS independent worlds. 40: chosen a priori so the
#: twin's mean gap has a standard error near 0.015, a seventh of TOL.
REPS = 40


def arm_async(seed, reps=REPS):
    gaps_p, gaps_t, s = [], [], {"sync": 0.0, "async": 0.0, "sync_twin": 0.0}
    for r in range(reps):
        truth, plant, twin = _async_world(seed * 1000 + r)
        gaps_p.append(truth - plant)
        gaps_t.append(truth - twin)
        s["sync"] += truth / reps
        s["async"] += plant / reps
        s["sync_twin"] += twin / reps
    mp, mt = sum(gaps_p) / reps, sum(gaps_t) / reps
    sd_t = math.sqrt(sum((g - mt) ** 2 for g in gaps_t) / (reps - 1))
    fig = {k: round(v, 3) for k, v in s.items()}
    fig.update({"mean_gap_plant": round(mp, 3), "mean_gap_twin": round(mt, 3),
                "twin_gap_sd_one_draw": round(sd_t, 3), "reps": reps})
    return mp > TOL, mt > TOL, fig


def _async_world(seed, n=2000, lag=5 / 6.5, stale=0.20):
    """Candidate at the US close; member's exposure observed asynchronously."""
    rng = random.Random(seed)
    ds = _dates(n + 1)
    # intraday factor in two pieces: before the member's close (a) and after (b)
    a = [rng.gauss(0, 0.01 * math.sqrt(lag)) for _ in range(n + 1)]
    b = [rng.gauss(0, 0.01 * math.sqrt(1 - lag)) for _ in range(n + 1)]
    cand = {ds[t]: a[t] + b[t] + rng.gauss(0, 0.006) for t in range(1, n + 1)}
    sync = {ds[t]: a[t] + b[t] + rng.gauss(0, 0.004) for t in range(1, n + 1)}
    # the twin's series: the SAME exposure, synchronous, its own noise draw
    sync2 = {ds[t]: a[t] + b[t] + rng.gauss(0, 0.004) for t in range(1, n + 1)}
    asyn, carry = {}, 0.0
    for t in range(1, n + 1):
        move = b[t - 1] + a[t] + rng.gauss(0, 0.004) + carry
        if rng.random() < stale:             # a stale print: the move waits
            asyn[ds[t]], carry = 0.0, move
        else:
            asyn[ds[t]], carry = move, 0.0

    def tail(member):
        (p,) = tail_correlations({"candidate": cand, "member": member})
        return p.correlation if p.correlation is not None else p.tail_correlation

    # ONE detector for both worlds: does the member's reading fall more than
    # TOL below the synchronous truth? The twin is read by it too — a twin
    # that cannot alarm is a control under another name (R-24).
    return tail(sync), tail(asyn), tail(sync2)


ARMS = ("KEYED-ON-REGISTRY", "SILENT-ABSENCE", "OVER-SUBSTITUTE", "ASYNC-MEMBER")


def run(seed):
    rows = []
    for name, fn in (("KEYED-ON-REGISTRY", arm_keyed), ("SILENT-ABSENCE", arm_silent),
                     ("OVER-SUBSTITUTE", arm_over)):
        with tempfile.TemporaryDirectory() as td:
            p, t = fn(seed, pathlib.Path(td))
        rows.append({"seed": seed, "arm": name, "world": "plant", "alarmed": bool(p)})
        rows.append({"seed": seed, "arm": name, "world": "twin", "alarmed": bool(t)})
    p, t, fig = arm_async(seed)
    rows.append({"seed": seed, "arm": "ASYNC-MEMBER", "world": "plant", "alarmed": bool(p), **fig})
    rows.append({"seed": seed, "arm": "ASYNC-MEMBER", "world": "twin", "alarmed": bool(t), **fig})
    return rows


def main(argv=None):
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--run-on", default=None,
                    help="the fresh seed's day; threaded, never read from a "
                         "clock inside a decision path")
    args = ap.parse_args(argv)
    seeds = list(R24["seeds"]["fixed"])
    if args.run_on:
        seeds.append(int(args.run_on.replace("-", "")))
    rows = []
    for seed in seeds:
        rows.extend(run(seed))
    plants = [r for r in rows if r["world"] == "plant"]
    twins = [r for r in rows if r["world"] == "twin"]
    red = [r for r in plants if r["alarmed"]]
    noisy = [r for r in twins if r["alarmed"]]
    ok = len(red) == len(plants) and not noisy and len(plants) > 0
    verdict = (f"{'GREEN' if ok else 'RED'}: {len(red)} of {len(plants)} plants "
               f"alarmed across {len(seeds)} seed(s) ({len(ARMS)} arms x "
               f"{len(seeds)} seeds), {len(noisy)} of {len(twins)} healthy "
               "twins alarmed")
    if args.json:
        print(json.dumps({"verdict": verdict, "ok": ok, "seeds": seeds, "rows": rows},
                         indent=1))
    else:
        for r in rows:
            want = "ALARM" if r["world"] == "plant" else "quiet"
            got = "ALARM" if r["alarmed"] else "quiet"
            extra = (f"  mean over {r['reps']}: sync={r['sync']} async={r['async']} "
                     f"twin={r['sync_twin']} | gap plant={r['mean_gap_plant']} "
                     f"twin={r['mean_gap_twin']} (one-draw sd {r['twin_gap_sd_one_draw']})"
                     if "sync" in r else "")
            print(f"  seed {r['seed']:>9} {r['arm']:<18} {r['world']:<6} {got:<6}"
                  f"{'' if got == want else '  <-- WRONG'}{extra}")
        print(verdict)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
