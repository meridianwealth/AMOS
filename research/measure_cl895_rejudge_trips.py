"""F240 / CL-895 own measurement: what the re-judges hand `judge_survivor` as
`trips`, against the development span's COMPLETED round trips per bar.

READ-ONLY. Reads the live failures/passes stores and the presample cache under
`--root` (default: the live tree), writes one JSON artifact under this tree's
`artifacts/f240_rejudge_trips/`. No pool, no ledger, no store is written.

For each recorded pre-sample re-judgement row (`row["presample"]`):
  * `handed`  = `presample_rejudge.fixed_rule_trips` on the block (position
    FLIPS per bar over the whole block, the TURNOVER table when zero): what
    the script handed;
  * `dev_rt`  = `pilot_test.trade_unit` of the development span's positions
    (completed round trips per bar), the unit the live loop hands since F198;
  * the cost door re-read: `cost_sr` is linear in `trips`
    (`loop_background.judge_survivor`: `cost_sr = trips * bars_per_year *
    cost / vol_ann`), so the corrected value is `value * dev_rt / handed`
    against the row's own recorded ceiling.

Run: py -3.14 research/measure_cl895_rejudge_trips.py [--root PATH]
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "scripts"))

LIVE = pathlib.Path(r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod")


def _rows(path: pathlib.Path):
    with open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            line = line.strip().strip("\x00")
            if '"presample"' not in line:
                continue
            try:
                yield json.loads(line)
            except ValueError:
                continue


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=str(LIVE))
    a = ap.parse_args(argv)
    root = pathlib.Path(a.root)

    import loop_background as lb                                  # noqa: E402
    from adaptive_apex.research.holdout import boundary_for_dated
    from adaptive_apex.research.pilot_test import trade_unit
    from adaptive_apex.research.stepping_view import StepView
    from adaptive_apex.series import presample as ps

    rs = lb.rs
    cache = root / "data" / "cache"
    out = []
    for f in ("bg_failures.jsonl", "bg_passes.jsonl"):
        for r in _rows(root / "data" / "loop_state" / f):
            sym, fam = r["instrument"], r["family"]
            blk = ps.read_block(sym, cache=cache)
            rec = {"strategy_id": r["strategy_id"], "instrument": sym,
                   "family": fam, "store": f, "final_pass": r.get("final_pass")}
            if blk is None:
                rec["error"] = "no presample block in the cache"
                out.append(rec)
                continue
            series = list(blk.series)
            labels = lb.filtered_labels([{"ts": d, "close": p} for d, p in series])
            cand = rs.GRIDS[fam][1]
            fn = rs.SINGLE[fam]
            # `handed` is the PRE-F240 `fixed_rule_trips`, reproduced here
            # verbatim because the library function now measures the dev
            # round-trip rate: flips per bar over the whole block, the
            # TURNOVER table when the rule never moved
            pos, posmap, flips = 0, {}, 0
            for i in range(rs.WARMUP, len(series)):
                nxt = fn(StepView(series, i), i, cand, pos)
                if nxt != pos:
                    flips += 1
                pos = nxt
                posmap[i] = pos
            n = len(posmap)
            handed = (flips / n) if n and flips else lb.TURNOVER.get(fam, 0.02)
            dated = [(series[i][0], 0.0) for i in range(rs.WARMUP, len(series))
                     if series[i][0] in labels]
            dev_n = boundary_for_dated(dated).index
            idx = {d: i for i, (d, _) in enumerate(series)}
            dev_idx = [idx[d] for d, _ in dated[:dev_n]]
            tu = trade_unit([posmap.get(i, 0) for i in dev_idx],
                            prior=posmap.get(dev_idx[0] - 1, 0) if dev_idx else 0)
            door = (r.get("g1_door_values") or {}).get("cost_speed_limit") or {}
            val, thr = door.get("value"), door.get("threshold")
            new_val = (val * tu.trips_per_bar / handed
                       if val is not None and handed else None)
            rec.update({
                "handed_trips_per_bar": handed,
                "dev_unit": tu.record(), "dev_n": dev_n,
                "ratio_handed_over_dev_rt": (handed / tu.trips_per_bar
                                             if tu.trips_per_bar else None),
                "cost_door_recorded": door.get("state"),
                "cost_sr_recorded": val, "ceiling": thr,
                "cost_sr_corrected": new_val,
                "cost_door_corrected": (None if new_val is None or thr is None
                                        else ("PASSED" if new_val <= thr
                                              else "FAILED")),
                "other_failed_doors": sorted(
                    k for k, v in (r.get("g1_doors") or {}).items()
                    if v == "FAILED" and k != "cost_speed_limit"),
            })
            out.append(rec)
    from adaptive_apex.governance.gate_report import write_record
    dest = HERE / "artifacts" / "f240_rejudge_trips"
    dest.mkdir(parents=True, exist_ok=True)
    # the record is written once and never over a record that says otherwise
    write_record(json.dumps({"root": str(root), "rows": out}, indent=1),
                 dest / "run1.json")
    for rec in out:
        print(json.dumps({k: rec.get(k) for k in (
            "strategy_id", "family", "handed_trips_per_bar",
            "ratio_handed_over_dev_rt", "cost_door_recorded",
            "cost_door_corrected", "other_failed_doors", "error")}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
