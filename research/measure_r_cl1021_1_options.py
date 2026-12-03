"""R-CL1021-1 step 1 (session A7, 2026-12-03): each option for f12's S1 broken on the real cells.

Per real cell of scripts/mc_f12_station.py (live cache, run-on 2026-12-03), the station is built twice: as shipped
(CL-362's constant mix) and under the gate's --plant-linear-mix (the station earns p * r again). On each build:
  a_bad  - option (a), S1 as restated (mc_f12_station.s1_bad_bars), bars failing;
  b_bad  - option (b), the old identity (gross == weighted sum of member gross, 1e-12), bars failing;
  s2_bad - S2 (net never below the members' average net), the invariant left if S1 is dropped (option c);
  cheaper - S2b's per-cell flag (station net strictly cheaper than the average);
  s0_bad - S0 (a one-member station equals single_returns), the other invariant that reads the station's returns.
Read-only; prints JSON lines. Results: research/R-CL1021-1-f12-s1-four-steps.md."""
import json
import sys
import time

REPO = r"C:\dev\AdaptiveApex\wt-A7"
sys.path.insert(0, REPO)
import scripts.mc_f12_station as G  # noqa: E402

rs, sd, se = G.rs, G.sd, G.se
CACHE = sys.argv[1] if len(sys.argv) > 1 else r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod\data\cache"
REAL_MIX = se.constant_mix


def score(label, rule, series, labels, cost, grid, candidate, plant):
    se.constant_mix = G._plant_linear_mix if plant else REAL_MIX
    try:
        b = sd.build(series, rs.SINGLE[rule], grid, cost=cost, labels=labels, warmup=rs.WARMUP,
                     registered=rs.GRIDS[rule][0])
        ckey = sd.member_key(candidate)
        one = se.ensemble({ckey: list(b.positions[ckey])}, dates=list(b.station.dates),
                          logret=list(b.logret), cost=cost, omitted={"_": "S0 twin"})
    finally:
        se.constant_mix = REAL_MIX
    st, lr = b.station, list(b.logret)
    mg, n_avg = {}, [0.0] * len(st.dates)
    for k in st.members:
        mg[k] = rs.single_returns({label: series}, rule, G._params(grid, k), 0.0)
        nk = rs.single_returns({label: series}, rule, G._params(grid, k), cost)
        for i in range(len(st.dates)):
            n_avg[i] += st.weights[k] * nk[i]
    avg = [sum(st.weights[k] * mg[k][i] for k in st.members) for i in range(len(st.dates))]
    ref = rs.single_returns({label: series}, rule, candidate, cost)
    return {"a_bad": G.s1_bad_bars(st, lr, mg),
            "b_bad": sum(1 for x, y in zip(st.gross, avg) if abs(x - y) > 1e-12),
            "s2_bad": sum(1 for x, y in zip(st.net, n_avg) if x < y - 1e-12),
            "cheaper": sum(st.net) > sum(n_avg) + 1e-12,
            "s0_bad": len(ref) != len(one.net) or max(abs(x - y) for x, y in zip(ref, one.net)) > 1e-12}


t0 = time.time()
cells, skipped = G.real_cells("2026-12-03", CACHE)
print(json.dumps({"cells": len(cells), "skipped": skipped}), flush=True)
for c in cells:
    t = time.time()
    row = {"cell": [c[0], c[1]], "members": len(c[5]),
           "shipped": score(*c, plant=False), "planted": score(*c, plant=True)}
    row["s"] = round(time.time() - t, 1)
    print(json.dumps(row), flush=True)
print(json.dumps({"total_s": round(time.time() - t0, 1)}))
