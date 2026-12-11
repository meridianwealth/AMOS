"""R-CL1293-1 step 1, the plant that separates O2 from O3: vendor_non_trading.drop
itself drops a TRADED bar (volume > 0). resolve and O2's recomputation both use
the bugged rule; O3 re-derives each drop from the bytes. Stems: the two DROPPED
today plus the first 10 kept stems (a sample; the plant is per-stem).

    py -3.14 research/cl1293/measure_rule_bug.py > research/cl1293/rule_bug_run1.json
"""
from __future__ import annotations

import json
import pathlib
import sys

REPO = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "research" / "cl1293"))

import measure_options as mo                                        # noqa: E402
from adaptive_apex.series import adjusted_source as asrc            # noqa: E402
from adaptive_apex.series import vendor_non_trading as vnt          # noqa: E402

_real = vnt.drop


def bugged(rows, volumes, sibling_dates, *, sibling=""):
    kept, rd = _real(rows, volumes, sibling_dates, sibling=sibling)
    for i, (d, v) in enumerate(kept):
        if (volumes or {}).get(d, 0.0) > 0.0:
            del kept[i]
            rd = {**rd, "state": vnt.DROPPED,
                  "dropped": list(rd.get("dropped", [])) + [{"date": d, "original": v, "volume": 0.0}]}
            break
    return kept, rd


def main():
    kept = mo.ba.census(mo.LIVE)["kept_on_ohlcv"]
    stems = ["LRLCY_US", "SGLN_LSE"] + [k["stem"] for k in kept[:10]]
    snaps = mo.g._StemSnapshots(mo.LIVE)
    out = {"stems": stems, "O2_caught": 0, "O3_caught": 0, "n": 0, "healthy_O3_fails": 0}
    for stem in stems:
        snap, _ = snaps.of(stem)
        sym = asrc.symbol_from_stem(stem)
        old = mo.ba.old_load_adjusted_series(sym, snap)
        out["healthy_O3_fails"] += int(bool(mo.o3_reasons(old, asrc.resolve(stem, snap), snap, stem)))
        vnt.drop = bugged
        try:
            res = asrc.resolve(stem, snap)
            sib = next((c for c in asrc.candidates(stem, snap)
                        if c.suffix != "_ohlcv.csv" and c.bars > 0), None)
            if sib is None:
                continue
            sd = [d for d, _ in asrc._rows(pathlib.Path(sib.path), sib.column)]
            redo, _ = vnt.drop(old, vnt.read_volumes(pathlib.Path(snap) / f"{stem}_ohlcv.csv"), sd)
        finally:
            vnt.drop = _real
        out["n"] += 1
        out["O2_caught"] += int(not mo.g._same(redo, res.rows))
        out["O3_caught"] += int(bool(mo.o3_reasons(old, res, snap, stem)))
    snaps.close(keep=False)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
