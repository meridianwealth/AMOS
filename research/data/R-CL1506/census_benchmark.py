"""F03 / CL-1506 live census (session A8, read-only on the live main tree): for every T1 strategy, the benchmark as
F284's reader reads it (held series daily cache, the path's bar dates), by HEAD's benchmark_over_bars (from
`git show HEAD:`, passed as --head FILE) and by this tree's, with the sizing record each gives. Paths are T1's bar
paths (research/cl1135/measure_built.py's reading). Also: every cached daily of every held leg, whole-span seams.
Usage: py -3.14 research/data/R-CL1506/census_benchmark.py --head HEAD_COPY.py [--live ROOT]"""
from __future__ import annotations
import argparse, csv, importlib.util, pathlib, sys
REPO = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO)); sys.path.insert(0, str(REPO / "research" / "cl1135"))
from measure_live import rows  # noqa: E402
from adaptive_apex.research.data_defects import seam_indices  # noqa: E402
from adaptive_apex.testing import evidence_sizing as NEW  # noqa: E402
from adaptive_apex.testing.asset_access import legs_of  # noqa: E402
from adaptive_apex.testing.forward_exposure import bar_path  # noqa: E402
from adaptive_apex.testing.t0_parity import held_series  # noqa: E402
from adaptive_apex.testing.window_restart import windowed  # noqa: E402


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--head", required=True)
    ap.add_argument("--live", default=r"C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod"); a = ap.parse_args()
    spec = importlib.util.spec_from_file_location("es_head", a.head); OLD = importlib.util.module_from_spec(spec); sys.modules["es_head"] = OLD
    spec.loader.exec_module(OLD)
    live = pathlib.Path(a.live); t = live / "data" / "tester"
    state = windowed(live, rows(t / "t1_state.jsonl")); reg = {r["strategy_id"]: r for r in rows(t / "registry.jsonl")}
    n = moved = 0; seamed = {}
    for sid in sorted({r.get("strategy_id") for r in state if r.get("strategy_id")}):
        s = reg.get(sid)
        if not s:
            continue
        timing = str(s.get("family") or "") != "buy_and_hold"
        path = bar_path(state, sid); eq = [e for _, e in path]
        rets = [b / x - 1 for x, b in zip(eq, eq[1:]) if x > 0]
        closes = {}
        for leg in legs_of(s):
            sym, _ = held_series(leg)
            f = live / "data" / "cache" / f"{sym.replace('/', '-').replace('.', '_')}_daily.csv"
            cl = {}
            if f.exists():
                for r in csv.DictReader(open(f, encoding="utf-8")):
                    try: cl[r["date"][:10]] = float(r.get("value") or r.get("close"))
                    except (TypeError, ValueError): pass
            closes[leg] = cl
            px = [cl[d] for d in sorted(cl)]
            si = seam_indices(px)
            if si:
                ds = sorted(cl); seamed[sym] = [(ds[i], px[i - 1], px[i]) for i in si]
        res = []
        for M in (OLD, NEW):
            allb = M.benchmark_over_bars([d for d, _ in path], closes)
            bench = None if allb is None else [bv for (x, _b), bv in zip(zip(eq, eq[1:]), allb) if x > 0]
            e = NEW.evidence_sizing(rets, benchmark_returns=bench, timing_route=timing)
            res.append((bench is None, e.status, round(e.sized_fraction, 8)))
        n += 1
        if res[0] != res[1]:
            moved += 1; print(f"MOVED {sid} {'timing' if timing else 'HOLD'} {res[0]} -> {res[1]}")
    print(f"strategies read {n}; moved {moved}")
    print(f"held legs whose cached daily carries a seam (whole span): {len(seamed)}")
    for k, v in sorted(seamed.items()):
        print(f"  {k}: {v[:3]}")


if __name__ == "__main__":
    main()
