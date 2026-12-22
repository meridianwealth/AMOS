"""R-CL1085-1 step 4 post-hoc READING (A9, 2026-12-22; not a criterion): the gate's T3 breach test reads a loss of
EXACTLY the 1.0-unit budget (a stop filled at its level) as a breach through floating-point rounding (-1.0000001 <
-1.0). This recomputes T3's breach share with a 1e-9 tolerance, on the gate's own data, entries and fills, unchanged
otherwise. Read-only; imports the committed gate's functions."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "scripts"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
import mc_cl1085_crowd_levels as G
TOL = 1e-9
for cls, (series, H, M, intraday) in G.classes().items():
    out = {"I1": [], "I2": [], "I3": []}
    for sym, (d, o, h, l, c, ratio) in series:
        i = G.SWING_N + G.ATR_N
        while i < len(c) - H - 1:
            if intraday and not d[i].endswith("23:45"):
                i += 1; continue
            if abs(ratio[i + H] / ratio[i] - 1) > 0.02:
                i += H; continue
            P = c[i]
            for name, stop, size in (("I1", G.STOP, 1 / G.STOP), ("I2", G.STOP, 1 / (G.STOP + G.GAP_P95[cls])), ("I3", G.I3_STOP, 1 / G.I3_STOP)):
                L = P * (1 - stop); j = G.first_pierce(l, i, L, H)
                px = min(o[j], L) if j is not None else c[i + H]
                out[name].append(size * (px / P - 1))
            i += H
    r = {k: (float(np.mean(np.array(v) < -1.0 - TOL)), float(np.mean(np.array(v) < -1.0)), float(np.mean(np.array(v) <= -1.0 + TOL))) for k, v in out.items()}
    print(f"{cls:18s} n {len(out['I1'])}: breach share with tolerance (as gated, float) [stopped at or past the budget]: " +
          "; ".join(f"{k} {a:.3f} ({b:.3f}) [{c:.3f}]" for k, (a, b, c) in r.items()))
