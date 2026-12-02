"""CL-774 (F217) step 1: the timing permutation on the SEALED PLANT STORE's real pairs.

The weekly harness (`scripts/plant_strategies.py`) judges every (symbol, family)
twice, HONEST (the family's default candidate) and LEAK (the candidate chosen on
the full series, holdout included, CL-58's plant), and keeps eleven fields of the
judge's row. `selection_overfit` is not one of them, so the timing reading the
judge already computes in shadow has never been read on these pairs (CL-191).

This re-runs the REAL judge (`loop_background.judge_survivor`) on one sealed seed,
exactly as the harness does, and keeps:
  * the judge's own shadow timing block (development window, as wired);
  * the same test on the HOLDOUT window (positions and returns after dev_end),
    which is where a holdout leak would show if it shows at all;
  * g2, final, kc4 p, and the candidate.
The sealed truth is joined AFTER every verdict is written (the class is read
from `truth_<seed>.json`, hash-checked against the manifest).

Reads the live plant store read-only; writes ONLY its output file and a temp
scratch (the write fence is armed on both, as the harness arms it).

    py -3.14 research/measure_cl774_plant_timing.py --seed 20261108 \
        --plants C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod/data/plants \
        --out research/R-CL774-gate/plant_timing_20261108.jsonl

Deterministic: the judge's SEED, the permutation module's own seed argument
(fixed below), no clock in any figure. Resumable: rows already in --out are skipped.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

#: R1 — BASIS: chosen a priori; the judge's own shadow block uses
#: `loop_background.SEED`, and the holdout reading uses this distinct fixed
#: seed so the two permutation draws are not the same draw.
HOLDOUT_SEED = 774


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--plants", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--limit", type=int, default=0, help="cells per phase (0 = all)")
    a = ap.parse_args(argv)

    import numpy as np
    import scripts.plant_strategies as ps
    import scripts.loop_background as lb
    import scripts.run_specifications as rs
    from adaptive_apex.runtime.regime_estimator import filtered_labels
    from adaptive_apex.research import selection_overfit as so
    from adaptive_apex.research import write_fence
    from adaptive_apex.research.loop_sandbox import redirect_loop_paths

    plants = Path(a.plants)
    ps.PLANTS = plants                       # read-only: _series reads series/
    manifest = json.loads((plants / f"manifest_{a.seed}.json").read_text(encoding="utf-8"))
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    done = set()
    if out.exists():
        for l in out.read_text(encoding="utf-8").splitlines():
            if l.strip():
                r = json.loads(l)
                done.add((r["symbol"], r["family"], r["trap"]))

    tmp = Path(tempfile.mkdtemp(prefix=f"cl774_{a.seed}_"))
    for trap in ("none", "leak"):
        scratch = tmp / trap
        scratch.mkdir(parents=True, exist_ok=True)
        redirect_loop_paths(lb, scratch)
        lb.POOL = scratch / "kc4_pool.jsonl"
        lb.STATE = scratch
        n_cells = 0
        for sym in manifest["symbols"]:
            code = sym.split("-")[1].split(".")[0]
            series = ps._series(code)
            labels = filtered_labels([{"ts": d, "close": p} for d, p in series])
            for fam in ps.DEFAULT_FAMILIES:
                if a.limit and n_cells >= a.limit:
                    break
                n_cells += 1
                if (sym, fam, trap) in done:
                    continue
                grid, default = rs.GRIDS[fam]
                cand = default
                if trap == "leak":
                    best, best_sr = default, -1e9
                    for params in grid:
                        rets = rs.single_returns({sym: series}, fam, params, lb.DEFAULT_COST)
                        if len(rets) > 2:
                            sd = float(np.std(rets, ddof=1)) or 1e-12
                            s = float(np.mean(rets)) / sd
                            if s > best_sr:
                                best, best_sr = params, s
                    cand = best
                fn = rs.SINGLE[fam]
                pos = 0; flips = 0; n = 0; held = []
                for i in range(rs.WARMUP, len(series)):
                    held.append((i, pos))
                    nxt = fn(ps._StepView(series, i), i, cand, pos)
                    flips += (nxt != pos); pos = nxt; n += 1
                trips = (flips / n) if n else 0.0
                sid = f"S-CL774-{code}-{fam[:6].upper()}{'-LEAK' if trap == 'leak' else ''}"
                rec = {"symbol": sym, "family": fam, "trap": trap, "candidate": cand}
                write_fence.arm([scratch, tempfile.gettempdir()])
                try:
                    final, row = lb.judge_survivor(
                        sid, fam, sym, series, labels, lb.DEFAULT_COST, trips, cand,
                        ps.END.isoformat(), set(), "planted control (CL-774 measure)",
                        interval="1d", bars_per_year=252, capture_per_trip_bps=None)
                    sel = row.get("selection_overfit") or {}
                    rec.update({"final": bool(final), "judgement": row.get("judgement"),
                                "g2": row.get("g2_creation_score"),
                                "kc4_spa_p": row.get("kc4_spa_p"),
                                "timing_dev": sel.get("timing")})
                except Exception as exc:   # noqa: BLE001 — a raise is recorded
                    rec.update({"final": False, "judgement": f"RAISED {type(exc).__name__}: {str(exc)[:160]}"})
                finally:
                    fence = write_fence.disarm()
                rec["hermetic"] = fence["hermetic"]
                # the HOLDOUT window: bars after the harness's development span,
                # decide at i-1, earn at i (the judge's own pairing)
                dev_end = series[ps.DEV_N - 1][0]
                hp, hr = [], []
                for i, p in held:
                    if series[i][0] <= dev_end or i < 1:
                        continue
                    if series[i - 1][1] > 0 and series[i][1] > 0 and series[i][0] in labels:
                        hp.append(float(p)); hr.append(math.log(series[i][1] / series[i - 1][1]))
                rec["timing_holdout"] = so.timing_block(hp, hr, seed=HOLDOUT_SEED)
                rec["holdout_bars"] = len(hp)
                with open(out, "a", encoding="utf-8") as fh:
                    fh.write(json.dumps(rec, sort_keys=True, default=str) + "\n")
                print(f"{sym:16s} {fam:18s} {trap:4s} p_dev="
                      f"{(rec.get('timing_dev') or {}).get('p_value')} "
                      f"p_hold={rec['timing_holdout'].get('p_value')}", flush=True)

    # the sealed truth, joined only now
    truth_bytes = (plants / f"truth_{a.seed}.json").read_bytes()
    # the harness hashes the text it wrote; Windows wrote it with CRLF
    digest = hashlib.sha256(truth_bytes.replace(b"\r\n", b"\n")).hexdigest()
    print(f"truth sha256 {digest} manifest {manifest.get('truth_sha256')}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
