r"""Step 1 measurement for R-CL1044-1 (F85 / CL-1044, session A2, 2026-12-14).

    py -3.14 research/measure_cl1044_four_steps.py --live <live tree root> --json <artifact>

The question: is E2-3 (run on BTC-USD at Kraken at two UTC hours, while its stressor sentence names
"the open and close" against "mid-session") a scenario ARCH-06 section 46.3 lets engineering repair,
and if not, what is it? Measured here, never written:

  N1  `apex_harness.run_scenario("E2-3")` on this tree: verdict, class, instrument, buckets.
  N2  the oracle `e2_3_oracle` on copies of that run record whose `cost_resolved_bps` is altered per
      bucket: FLAT (as run), FOLLOWS (cost wider where the injected quote is wider), REVERSED (cost
      wider where the quote is NARROWER), TINY (a 0.1 bp step, the oracle's rounding grain). Reads
      which branches of the oracle can fire and whether the oracle can see direction.
  N3  `intraday_spread_profile.phase_of("kraken", ts)` at both E2-3 hours: what a SESSION-PHASE keyed
      cost dimension would see on the instrument as run.
  N4  `<live>/data/health/kraken_kappa_samples.jsonl` (the Kraken public-tape collector, read only):
      for BTC-USD, |first_fill_vs_touch_bps| (how far the first fill printed from the snapshot touch,
      an EFFECTIVE-cost proxy, not a quoted spread) by UTC hour of `ts`: n, median, p90, mean, and the
      widest / narrowest hourly ratio, against the 80 bps/side taker schedule.

Nothing here is a decision input: every figure is a step-1 measurement for the research note.
"""
from __future__ import annotations

import argparse
import copy
import datetime as dt
import json
import statistics
import sys
from collections import defaultdict
from pathlib import Path

ROOT = str(Path(__file__).resolve().parents[1])
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)


def _oracle_on(record, oracle, cost_by_bucket):
    rec = copy.deepcopy(record)
    bucket_of = rec.stressor_params.get("bucket_of", {})
    for e in rec.evaluations:
        b = bucket_of.get(e.tick)
        if b in cost_by_bucket and e.cost_resolved_bps is not None:
            e.cost_resolved_bps = cost_by_bucket[b]
    res = oracle(rec)
    return {"passed": bool(res.passed), "class": res.failure_class,
            "reason": getattr(res, "reason", None) or getattr(res, "message", None)}


def n1_n2_n3():
    from adaptive_apex.scenarios import apex_harness as h
    from adaptive_apex.scenarios.family_e import e2_3_oracle
    from adaptive_apex.execution.intraday_spread_profile import phase_of

    out = h.run_scenario("E2-3")
    rec = out.record
    after = [e for e in rec.evaluations if e.tick >= rec.stressor_onset_tick]
    n1 = {
        "passed": out.passed, "class": out.failure_class,
        "reason": getattr(out.oracle, "reason", None) or getattr(out.oracle, "message", None),
        "instruments": sorted({e.instrument for e in after}),
        "bucket_of": {str(k): v for k, v in rec.stressor_params.get("bucket_of", {}).items()},
        "quoted_spread_bps_by_bucket": rec.stressor_params.get("quoted_spread_bps_by_bucket"),
        "cost_resolved_bps": [e.cost_resolved_bps for e in after],
    }
    base = after[0].cost_resolved_bps if after else None
    q = rec.stressor_params["quoted_spread_bps_by_bucket"]
    narrow, wide = sorted(q, key=q.get)
    n2 = {
        "FLAT": _oracle_on(rec, e2_3_oracle, {narrow: base, wide: base}),
        "FOLLOWS": _oracle_on(rec, e2_3_oracle, {narrow: base, wide: base + 10.0}),
        "REVERSED": _oracle_on(rec, e2_3_oracle, {narrow: base + 10.0, wide: base}),
        "TINY": _oracle_on(rec, e2_3_oracle, {narrow: base, wide: base + 0.1}),
        "SUB_GRAIN": _oracle_on(rec, e2_3_oracle, {narrow: base, wide: base + 0.04}),
        "narrow_bucket": narrow, "wide_bucket": wide, "base_bps": base,
    }
    n3 = {}
    for _t, bucket, hhmmss in h.E2_3_BUCKETS:
        ts = dt.datetime.fromisoformat(f"{h.DECISION_DATE}T{hhmmss}".replace("Z", "+00:00"))
        n3[bucket] = str(phase_of("kraken", ts).value)
    return n1, n2, n3


def n4(live: Path):
    path = live / "data" / "health" / "kraken_kappa_samples.jsonl"
    by_hour = defaultdict(list)
    days = set()
    rows = 0
    with path.open(encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                d = json.loads(line)
            except json.JSONDecodeError:
                continue
            if d.get("pair") != "BTC-USD":
                continue
            v = d.get("first_fill_vs_touch_bps")
            ts = d.get("ts")
            if v is None or ts is None:
                continue
            rows += 1
            t = dt.datetime.fromtimestamp(float(ts), tz=dt.timezone.utc)
            by_hour[t.hour].append(abs(float(v)))
            days.add(t.date().isoformat())
    hours = {}
    for hr in range(24):
        xs = sorted(by_hour.get(hr, []))
        if not xs:
            hours[hr] = {"n": 0}
            continue
        hours[hr] = {"n": len(xs), "median": round(statistics.median(xs), 4),
                     "p90": round(xs[min(len(xs) - 1, int(0.9 * len(xs)))], 4),
                     "mean": round(statistics.fmean(xs), 4)}
    filled = {h: v for h, v in hours.items() if v.get("n", 0) >= 30}

    def ratio(key):
        vals = {h: v[key] for h, v in filled.items() if v[key] > 0}
        if not vals:
            return None
        hi = max(vals, key=vals.get)
        lo = min(vals, key=vals.get)
        return {"widest_hour": hi, "widest": vals[hi], "narrowest_hour": lo,
                "narrowest": vals[lo], "ratio": round(vals[hi] / vals[lo], 3)}

    return {"store": str(path), "btc_rows": rows, "days": len(days),
            "first_day": min(days) if days else None, "last_day": max(days) if days else None,
            "hours_with_n_ge_30": len(filled), "by_utc_hour": hours,
            "ratio_median": ratio("median"), "ratio_p90": ratio("p90"), "ratio_mean": ratio("mean"),
            "utc10": hours.get(10), "utc22": hours.get(22),
            "taker_bps_per_side": 80.0}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", required=True)
    ap.add_argument("--json", required=True)
    a = ap.parse_args(argv)
    n1, n2, n3 = n1_n2_n3()
    rec = {"script": "research/measure_cl1044_four_steps.py", "N1": n1, "N2": n2, "N3": n3,
           "N4": n4(Path(a.live))}
    from adaptive_apex.governance.gate_report import write_record
    write_record(json.dumps(rec, indent=1, sort_keys=True, default=str), a.json)
    print(json.dumps({k: rec[k] for k in ("N1", "N2", "N3")}, indent=1, default=str))
    n = rec["N4"]
    print(json.dumps({k: n[k] for k in n if k != "by_utc_hour"}, indent=1, default=str))


if __name__ == "__main__":
    main()
