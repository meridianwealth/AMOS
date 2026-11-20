"""CL-918 (F25), step 1 measurement: what EVT-013's criterion does on the
estate's own store of regime DISTRIBUTIONS.

    py -3.14 research/measure_cl918_tv.py

READ-ONLY. Reads `data/loop_state/cross_asset_regime_calls.jsonl` under the
live root (the only live store that holds distributions: the per-asset
`regime_loop_calls.jsonl` holds labels only). Applies
`adaptive_apex.runtime.regime_events.total_variation` and the criterion's two
limbs to every pair of successive calls, ordered by `as_of_bar`, one call per
bar (the LAST recorded for that bar), within one estimator version at a time.
Prints one JSON object. Writes no file. No random draw.
"""
from __future__ import annotations

import collections
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))

from adaptive_apex.governance import jsonl_rows                     # noqa: E402
from adaptive_apex.governance.live_root import live_root            # noqa: E402
from adaptive_apex.runtime.regime_events import (                   # noqa: E402
    TOTAL_VARIATION_THRESHOLD, total_variation)

STORE = "data/loop_state/cross_asset_regime_calls.jsonl"
THRESHOLDS = (0.01, 0.02, 0.05, 0.10, 0.15, 0.20, 0.30, 0.50)


def q(xs, p):
    if not xs:
        return None
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(p * len(xs)))]


def pairs_of(calls):
    out = []
    for a, b in zip(calls, calls[1:]):
        pa, pb = a["distribution"], b["distribution"]
        out.append({"bar": b["as_of_bar"], "tv": total_variation(pa, pb),
                    "support": set(pa) != set(pb),
                    "label": a.get("declared_regime") != b.get("declared_regime"),
                    "entering_mass": max([pb[s] for s in set(pb) - set(pa)]
                                         + [pa[s] for s in set(pa) - set(pb)] or [0.0])})
    return out


def summarise(pr):
    tvs = [p["tv"] for p in pr]
    n = len(pr)
    fires = [p for p in pr if p["support"] or p["tv"] >= TOTAL_VARIATION_THRESHOLD]
    out = {"pairs": n,
           "tv_quantiles": {k: q(tvs, v) for k, v in
                            (("p50", .5), ("p75", .75), ("p90", .9), ("p95", .95),
                             ("p99", .99), ("max", 1.0))},
           "fires_criterion": len(fires),
           "fires_tv_limb": sum(p["tv"] >= TOTAL_VARIATION_THRESHOLD for p in pr),
           "fires_support_limb": sum(p["support"] for p in pr),
           "fires_support_only_tv_below": sum(
               p["support"] and p["tv"] < TOTAL_VARIATION_THRESHOLD for p in pr),
           "support_only_entering_mass_max": max(
               [p["entering_mass"] for p in pr
                if p["support"] and p["tv"] < TOTAL_VARIATION_THRESHOLD] or [None],
               key=lambda v: -1 if v is None else v),
           "label_changes": sum(p["label"] for p in pr),
           "label_change_not_fired": sum(p["label"] and p not in fires for p in pr),
           "label_change_tv_below_threshold": sum(
               p["label"] and p["tv"] < TOTAL_VARIATION_THRESHOLD for p in pr),
           "fired_without_label_change": sum(not p["label"] for p in fires),
           "tv_limb_fires_at": {str(t): sum(p["tv"] >= t for p in pr)
                                for t in THRESHOLDS}}
    below = sorted(p["tv"] for p in pr if p["label"]
                   and p["tv"] < TOTAL_VARIATION_THRESHOLD)
    out["label_change_tv_below_threshold_values"] = [round(v, 4) for v in below[:12]]
    return out


def main() -> int:
    path = pathlib.Path(live_root(HERE)) / STORE
    rows = jsonl_rows.rows(path, strict=False)
    dist = [r for r in rows if isinstance(r.get("distribution"), dict)
            and r.get("as_of_bar")]
    by_ver = collections.defaultdict(dict)
    rewrites = collections.defaultdict(list)
    for r in dist:
        ver = (r.get("estimator_version") or "unversioned",
               r.get("panel_definition") or "unversioned")
        prev = by_ver[ver].get(r["as_of_bar"])
        if prev is not None:
            rewrites[ver].append(total_variation(prev["distribution"],
                                                 r["distribution"]))
        by_ver[ver][r["as_of_bar"]] = r
    out = {"store": STORE, "rows": len(rows), "rows_with_distribution": len(dist),
           "threshold": TOTAL_VARIATION_THRESHOLD, "versions": {}}
    for ver, bybar in sorted(by_ver.items()):
        calls = [bybar[b] for b in sorted(bybar)]
        rw = rewrites[ver]
        sizes = collections.Counter(len(c["distribution"]) for c in calls)
        out["versions"]["|".join(ver)] = {
            "calls": len(calls), "first_bar": calls[0]["as_of_bar"],
            "last_bar": calls[-1]["as_of_bar"],
            "support_sizes": dict(sorted(sizes.items())),
            "same_bar_recalls": {"n": len(rw), "tv_p50": q(rw, .5),
                                 "tv_p95": q(rw, .95), "tv_max": q(rw, 1.0),
                                 "at_or_over_threshold": sum(
                                     v >= TOTAL_VARIATION_THRESHOLD for v in rw)},
            **summarise(pairs_of(calls))}
    print(json.dumps(out, indent=1, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
