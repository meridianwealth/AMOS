r"""CL-1003 (F230), drill step 10, second leg: the re-pricer on the live stores. Read-only.

    py -3.14 research/measure_cl1003_reprice.py --root C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod --as-of 2026-12-01

Runs THIS tree's `forward_separation.charge_for` (creation's `loop_background.price_cell` underneath) against
--root's stores, with every relative read bound to --root: the process changes into --root (cell_cost reads
`data/cache` and the quote ledger relatively) and `loop_background.REPO` is set to it (the cost-block loader).
Nothing is written: `price_cell` writes no file, and this script prints its JSON.

  1. FIDELITY, on the verdicts of record that DO carry a row charge: the row's cost removed, re-priced at its
     own run_on, compared with what was recorded; by recorded source; |difference| in bps, and the share
     within 0.01 bps, 1 bps and 10%;
  2. REACH, on the verdicts that carry none: how many the chain prices, by the source it answered with, and
     the reasons it could not;
  3. TIME per pricing.
No clock enters a figure except the timing, which is reported as time, never used to decide.
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import pathlib
import statistics
import sys
import time

HERE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))


def _week(day: str) -> str:
    """The ISO week of a verdict, so drift can be read against when the interim rules changed."""
    import datetime as _d
    y, w, _ = _d.date.fromisoformat(day).isocalendar()
    return f"{y}-W{w:02d}"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    ap.add_argument("--as-of", required=True)
    ap.add_argument("--limit", type=int, default=0, help="0 = every verdict of record")
    a = ap.parse_args()
    root = pathlib.Path(a.root).resolve()
    os.chdir(root)
    import scripts.loop_background as lb
    from adaptive_apex.health import forward_separation as FS
    assert pathlib.Path(lb.__file__).resolve().parents[1] == HERE, "must run this tree's code"
    lb.REPO = root
    specs = FS.universe_specs(root)
    rows = []
    for s in FS.STORES:
        rows.extend(FS._rows(root / s))
    vor = FS.verdicts_of_record(rows)
    if a.limit:
        vor = vor[:a.limit]
    cache, secs = {}, []
    fid = collections.defaultdict(list)
    fid_off = []
    reach = collections.Counter()
    reasons = collections.Counter()
    for r in vor:
        sym = str(r.get("instrument"))
        if sym not in cache:
            cache[sym] = FS.cached_daily(root, sym, a.as_of) or []
        cost = r.get("cost") if isinstance(r.get("cost"), dict) else None
        rec = cost.get("round_trip_bps") if cost else None
        bare = {k: v for k, v in r.items() if k != "cost"}
        t = time.perf_counter()
        side, src, basis = FS.charge_for(bare, cache[sym], specs=specs)
        secs.append(time.perf_counter() - t)
        if rec is not None:
            if side is None:
                fid[str(cost.get("source"))].append(None)
                if len(fid_off) < 12:
                    fid_off.append([sym, str(r.get("run_on"))[:10], rec, basis[:160]])
                continue
            got = side * 2e4
            fid[str(cost.get("source"))].append((float(rec), got))
            fid["by_week " + _week(str(r.get("run_on"))[:10])].append((float(rec), got))
            if abs(got - float(rec)) > 0.01 and len(fid_off) < 12:
                fid_off.append([sym, str(r.get("run_on"))[:10], rec, round(got, 4), basis[:120]])
        else:
            if side is None:
                reach["not priced"] += 1
                reasons[basis[:90]] += 1
            else:
                reach["priced: " + basis.split(":", 1)[0]] += 1

    def summ(pairs):
        ok = [p for p in pairs if p is not None]
        d = [abs(g - w) for w, g in ok]
        return {"n": len(pairs), "unpriced": len(pairs) - len(ok),
                "within_0.01bps": sum(x <= 0.01 for x in d), "within_1bps": sum(x <= 1.0 for x in d),
                "within_10pct": sum(abs(g - w) <= 0.10 * w for w, g in ok),
                "median_abs_bps": round(statistics.median(d), 4) if d else None,
                "max_abs_bps": round(max(d), 4) if d else None,
                "mean_signed_bps": round(statistics.mean(g - w for w, g in ok), 4) if ok else None}

    print(json.dumps({"root": str(root), "as_of": a.as_of, "code": str(HERE), "verdicts_of_record": len(vor),
                      "fidelity_by_recorded_source": {k: summ(v) for k, v in sorted(fid.items())},
                      "fidelity_examples_off": fid_off,
                      "reach_on_costless": dict(reach), "not_priced_reasons": dict(reasons.most_common(12)),
                      "seconds_per_pricing": {"median": round(statistics.median(secs), 4),
                                              "max": round(max(secs), 3), "total": round(sum(secs), 1)}},
                     indent=1, sort_keys=True, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
