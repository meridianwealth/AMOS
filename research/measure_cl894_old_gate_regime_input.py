"""CL-894 break-test: what the regime stage read under the OLD gate when the
series file EXISTS outside the world (the live tree's case).

The old drive left `market_data.CACHE` on the live folder and armed the write
fence on the world alone. This reproduces that shape without the live tree: a
stand-in "live" cache folder outside the fenced root holds one published pair,
the fence is armed strictly on another folder, and the stage's own loader is
asked for the series. Reads only its own temporary folders. No network: the
file exists, so the layer takes its read path.

    py -3.14 research/measure_cl894_old_gate_regime_input.py
"""
from __future__ import annotations

import json
import pathlib
import sys
import tempfile

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "scripts"))


def main() -> int:
    import mc_loop_stage_noop as G
    from adaptive_apex.data_vendors import market_data as md
    from adaptive_apex.research import regime_proposals as rpx
    from adaptive_apex.research import write_fence

    tmp = pathlib.Path(tempfile.mkdtemp(prefix="cl894_old_"))
    live, world = tmp / "live", tmp / "world"
    world.mkdir()
    G.plant_data_cache(live, 894)                 # the pair, in the layer's shape
    saved = md.CACHE
    md.CACHE = live / "data" / "cache"            # the old drive: cache OUTSIDE the world
    write_fence.arm([world])
    try:
        got = rpx.load_series(["BTC-USD"], fetched_on=G.RUN_ON)
    finally:
        fence = write_fence.disarm()
        md.CACHE = saved
    out = {"missing": got["missing"], "reading": got["readings"].get("BTC-USD"),
           "refused": [[e, pathlib.Path(p).name] for e, p in fence["refused"]]}
    print(json.dumps(out, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
