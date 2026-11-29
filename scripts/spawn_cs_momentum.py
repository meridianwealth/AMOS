"""The first cross-sectional spawn — cs_momentum over bucket ebkt-001,
membership frozen at spawn, judged by R-CL-28's simplicity gate on the
held-out window with full KC4 accounting.

Ratified chain: R-CL-27 conditions met (mechanism cross_sectional,
mech-v2; pooled conventions ruled 2026-09-04); the gate decides — a
retirement here is a clean verdict, not a failure of the machinery.

Held-out: the shared panel's last 252 bars, 5-bar embargo before it
(the estate's split conventions); the gate runs on held-out only, same
costs all three streams.
"""

from __future__ import annotations

import json
import pathlib
import sys

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

import numpy as np  # noqa: E402

from adaptive_apex.prospecting.emission import (  # noqa: E402
    build_universe_v1, cache_only_series_provider)
from adaptive_apex.research.cs_momentum import bucket_streams  # noqa: E402
from adaptive_apex.research.simplicity_gate import run_simplicity_gate  # noqa: E402

HELD_OUT_BARS = 252
EMBARGO_BARS = 5
SIDE_COST = {"crypto": 80.0 / 1e4, "equity": 5.51 / 1e4}


def main() -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--as-of", required=True)
    args = ap.parse_args()

    cut = json.loads((REPO / "data" / "prospecting" / "bucket_cut_v1.json"
                      ).read_text(encoding="utf-8"))
    bucket_members = [i for i, b in cut["bucket_of"].items()
                     if b == "ebkt-001"]
    snap = build_universe_v1(version=f"u-{args.as_of}", taken_on=args.as_of)
    nodes = {}
    for n in snap.all_nodes:
        nodes[str(n.catalogue.get("research_symbol") or n.instrument)] = n
        nodes[n.instrument] = n
    provider = cache_only_series_provider(REPO / "data" / "cache")

    prices, costs, dropped = {}, {}, []
    for m in bucket_members:
        node = nodes.get(m)
        series = provider(node) if node else None
        if node is None or series is None or len(series) < 600:
            dropped.append(m)
            continue
        prices[m] = series
        costs[m] = SIDE_COST.get(node.asset_class, 80.0 / 1e4)

    streams = bucket_streams(prices, side_cost_by_member=costs)
    T = len(streams["M"])
    ho = slice(T - HELD_OUT_BARS, T)
    dev_end = T - HELD_OUT_BARS - EMBARGO_BARS
    print(f"membership frozen: {len(prices)} of {len(bucket_members)} "
          f"members (data-absent dropped, declared: {len(dropped)}); "
          f"panel {T} bars, dev {dev_end}, held-out {HELD_OUT_BARS}")
    dev_sr = float(np.mean(streams['M'][:dev_end]) /
                   (np.std(streams['M'][:dev_end]) or 1))
    print(f"dev per-bar mean M {np.mean(streams['M'][:dev_end]):+.6f} "
          f"(SR/bar {dev_sr:+.4f}) — recorded, never the gate's input")

    verdict = run_simplicity_gate(
        strategy_id=f"CSMOM-EBKT001-{args.as_of}",
        bucket_id="ebkt-001", membership_version=cut["version"],
        m_returns=streams["M"][ho],
        single_returns_by_member={m: np.asarray(v)[ho]
                                  for m, v in streams["single_legs"].items()},
        bh_returns_by_member={m: np.asarray(v)[ho]
                              for m, v in streams["bh_legs"].items()},
        registry_path=REPO / "data" / "trials" / "kc4_pool.jsonl",
        on=args.as_of, seed=20260904)
    out = {
        "strategy_id": verdict.strategy_id, "admitted": verdict.admitted,
        "retired_reason": verdict.retired_reason,
        "members_frozen": len(prices), "dropped_data_absent": dropped,
        "vs_BH": {"diff": verdict.vs_bh.diff, "p": verdict.vs_bh.p_value},
        "vs_S": {"diff": verdict.vs_singles.diff,
                 "p": verdict.vs_singles.p_value},
        "decomposition": {"passive": verdict.passive,
                          "diversification": verdict.diversification,
                          "selection": verdict.selection},
        "basis": verdict.basis, "streams_basis": streams["basis"],
    }
    (REPO / "data" / "trials" / "cs_momentum_first_spawn.json"
     ).write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(json.dumps(out, indent=2, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
