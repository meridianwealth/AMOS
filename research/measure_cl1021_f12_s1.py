"""F118 / CL-1021 (session A7, 2026-12-03): f12's S1 alone on every real cell, the superseded identity and the restated S1 (s1_bad_bars) side by side, with each cell's time. Read-only; prints JSON lines. Results: research/R-CL990-1-breach-cures-four-steps.md section 9."""
import json, sys, time
REPO = r"C:\dev\AdaptiveApex\wt-A7"
sys.path.insert(0, REPO)
import scripts.mc_f12_station as G  # noqa: E402
rs, sd = G.rs, G.sd
cache = r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod\data\cache"
t0 = time.time()
cells, skipped = G.real_cells("2026-12-03", cache)
print(json.dumps({"cells": len(cells), "skipped": skipped, "load_s": round(time.time() - t0, 1)}), flush=True)
for label, rule, series, labels, cost, grid, candidate in cells:
    t = time.time()
    b = sd.build(series, rs.SINGLE[rule], grid, cost=cost, labels=labels, warmup=rs.WARMUP, registered=rs.GRIDS[rule][0])
    tb = time.time() - t
    st = b.station
    n = len(st.dates)
    g = [0.0] * n
    for k in st.members:
        gk = rs.single_returns({label: series}, rule, G._params(grid, k), 0.0)
        if len(gk) != n:
            print(json.dumps({"cell": [label, rule], "LEN": [len(gk), n]}), flush=True)
            break
        w = st.weights[k]
        for i in range(n):
            g[i] += w * gk[i]
    new_bad = G.s1_bad_bars(st, list(b.logret), {k: rs.single_returns({label: series}, rule, G._params(grid, k), 0.0) for k in st.members})
    diffs = [abs(x - y) for x, y in zip(st.gross, g)]
    mx = max(diffs) if diffs else 0.0
    first = next((i for i, d in enumerate(diffs) if d > 1e-12), None)
    print(json.dumps({"cell": [label, rule], "members": len(st.members), "grid": len(grid), "bars": n,
                      "s1_max": mx, "old_bad": mx > 1e-12, "new_bad_bars": new_bad, "first_bad_i": first,
                      "first_bad_date": str(st.dates[first]) if first is not None else None,
                      "build_s": round(tb, 1), "cell_s": round(time.time() - t, 1)}), flush=True)
print(json.dumps({"total_s": round(time.time() - t0, 1)}))
