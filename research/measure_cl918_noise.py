"""CL-918 (F25), step 2 measurement at break A1: how far does the SAME bar's
distribution move when only the estimator's inputs or version change?

    py -3.14 research/measure_cl918_noise.py

READ-ONLY, no random draw. Store: `data/loop_state/cross_asset_regime_calls.jsonl`
under the live root. For every bar that two versions both called, the total
variation between the two distributions for that one bar. The market did not
move between the two calls (it is one bar), so the distance is what the
estimator's own definition contributes. This is a PROXY for estimator noise,
not a measurement of it: a version change is a deliberate change, not jitter.
Also: how often a day-to-day fire at 0.10 is followed by a move back (a
reversal) on the next bar, within the current version.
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
    TOTAL_VARIATION_THRESHOLD as T, total_variation as tv)

STORE = "data/loop_state/cross_asset_regime_calls.jsonl"


def q(xs, p):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(p * len(xs)))] if xs else None


def main() -> int:
    rows = jsonl_rows.rows(pathlib.Path(live_root(HERE)) / STORE, strict=False)
    by = collections.defaultdict(dict)
    for r in rows:
        if isinstance(r.get("distribution"), dict) and r.get("as_of_bar"):
            by[(r.get("estimator_version") or "unversioned") + "|"
               + (r.get("panel_definition") or "unversioned")][r["as_of_bar"]] = r
    out = {"store": STORE, "threshold": T, "same_bar_across_versions": {}}
    names = sorted(by)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            common = sorted(set(by[a]) & set(by[b]))
            d = [tv(by[a][k]["distribution"], by[b][k]["distribution"])
                 for k in common]
            lab = sum(by[a][k].get("declared_regime") != by[b][k].get("declared_regime")
                      for k in common)
            out["same_bar_across_versions"][f"{a} vs {b}"] = {
                "bars": len(common), "tv_p50": q(d, .5), "tv_p90": q(d, .9),
                "tv_p99": q(d, .99), "tv_max": q(d, 1.0),
                "at_or_over_threshold": sum(v >= T for v in d),
                "label_differs": lab}
    cur = by["CROSS-2|PANEL-I2"]
    bars = sorted(cur)
    dist = [cur[k]["distribution"] for k in bars]
    fires = reverts = 0
    runs = collections.Counter()
    run = 0
    for i in range(1, len(dist)):
        fired = tv(dist[i - 1], dist[i]) >= T
        if fired:
            fires += 1
            run += 1
            if i + 1 < len(dist) and tv(dist[i - 1], dist[i + 1]) < T:
                reverts += 1
        elif run:
            runs[run] += 1
            run = 0
    if run:
        runs[run] += 1
    out["current_version"] = {
        "fires": fires,
        "fires_undone_next_bar": reverts,
        "note": "undone = the bar after the fire is back within the threshold "
                "of the bar before it",
        "consecutive_fire_runs": dict(sorted(runs.items())),
        "fire_episodes": sum(runs.values())}
    print(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
