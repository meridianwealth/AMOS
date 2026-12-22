"""F284 / CL-1135 build check, read-only on the live main tree: today's sizing record against the built E3X-K
record for every T1 strategy, with the benchmark read exactly as scripts/t2_live_run.py `_budget_for` now reads it
(held series, data/cache/{sym}_daily.csv, the path's bar dates, the a > 0 steps). Paths are T1's bar paths, not the
restated paths (costs move by bps a step; the benchmark question does not).
Usage: py -3.14 research/cl1135/measure_built.py [--live ROOT]"""
from __future__ import annotations
import argparse, csv, pathlib, sys
REPO = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO)); sys.path.insert(0, str(REPO / "research" / "cl1135"))
from measure_live import rows  # noqa: E402
from adaptive_apex.testing.asset_access import legs_of  # noqa: E402
from adaptive_apex.testing.evidence_sizing import benchmark_over_bars, evidence_sizing  # noqa: E402
from adaptive_apex.testing.forward_exposure import bar_path  # noqa: E402
from adaptive_apex.testing.t0_parity import held_series  # noqa: E402
from adaptive_apex.testing.window_restart import windowed  # noqa: E402

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--live", default=r"C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod")
    live = pathlib.Path(ap.parse_args().live); t = live / "data" / "tester"
    state = windowed(live, rows(t / "t1_state.jsonl")); reg = {r["strategy_id"]: r for r in rows(t / "registry.jsonl")}
    for sid in sorted({r.get("strategy_id") for r in state if r.get("strategy_id")}):
        s = reg.get(sid) or {}
        timing = str(s.get("family") or "") != "buy_and_hold"
        path = bar_path(state, sid); eq = [e for _, e in path]
        rets = [b / a - 1 for a, b in zip(eq, eq[1:]) if a > 0]
        bench = None
        if timing and s:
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
            allb = benchmark_over_bars([d for d, _ in path], closes)
            if allb is not None:
                bench = [bv for (a, _b), bv in zip(zip(eq, eq[1:]), allb) if a > 0]
        e0 = evidence_sizing(rets); e1 = evidence_sizing(rets, benchmark_returns=bench, timing_route=timing)
        if e0.status != e1.status or e0.sized_fraction != e1.sized_fraction or timing:
            print(f"{sid:20} {'timing' if timing else 'HOLD':6} {e0.status:20} {e0.sized_fraction:.4f} -> "
                  f"{e1.status:20} {e1.sized_fraction:.4f}  bench {'ok' if bench is not None else 'UNMEASURED'}")

if __name__ == "__main__":
    main()
