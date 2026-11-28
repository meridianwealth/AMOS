r"""F243 / CL-910, fresh step 1 again: the count options step 2 added, each broken alone on the
stores (research/R-CL910-fresh-step4.md, section 3).

    py -3.14 research/measure_cl910_count_options_b.py --live <live root> --count-record <step-1 count record> --json <new record path>

Reads only. Refuses to overwrite an existing record (S6). No wall clock is read: every date is
an argument or a literal below.

  c5  the count of configurations the run will compare, fixed when the run is set up: is any
      such count recorded, and which test did the judge actually apply on each recorded pass
      (`kc4_spa` on the pass row)?
  c6  the programme's clustered count at registration: the SHIPPED
      `pool_deflation.read_pool(...).effective_trials`, the count the creation score deflates
      against (R-CL-23), read point in time at several days, for the daily bar size; and how
      many (SESOI, holdout) cells of the step-1 grid read CONFIRMATORY at it.
"""
from __future__ import annotations

import argparse
import collections
import json
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from adaptive_apex.research import pool_deflation as pd          # noqa: E402
from adaptive_apex.research import sesoi                          # noqa: E402
from adaptive_apex.research import trial_registry as tr           # noqa: E402

from measure_cl910_options import _rows                           # noqa: E402

#: chosen a priori: the clock's first day (2026-10-13), the CL-07 fix's month, and the day of
#: this measurement, so the drift of the count across the period the passes were judged is read.
AS_OF = ("2026-10-13", "2026-11-01", "2026-11-20")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", required=True)
    ap.add_argument("--count-record", required=True,
                    help="artifacts/cl910_fresh/step1_count_run1.json")
    ap.add_argument("--json", required=True)
    a = ap.parse_args(argv)
    live, out = Path(a.live), Path(a.json)
    if out.exists():
        print(f"REFUSED: {out} exists; name a new run", file=sys.stderr)
        return 1
    base = json.loads(Path(a.count_record).read_text(encoding="utf-8"))
    years, sesois = base["daily_reservation_holdout_years"], base["t2_sesois"]

    passes = list(_rows(live / "data" / "loop_state" / "bg_passes.jsonl"))
    spa = collections.Counter(str(r.get("kc4_spa")) for r in passes)
    pool_path = live / "data" / "trials" / "kc4_pool.jsonl"
    pool_fields = collections.Counter()
    for row in _rows(pool_path):
        pool_fields.update(row.keys())
    config_like = sorted(k for k in pool_fields
                         if any(s in k for s in ("config", "grid", "compar", "n_", "k_")))

    trials = tr.read(str(pool_path))
    readings = {}
    for day in AS_OF:
        r = pd.read_pool(trials, as_of=day, interval="1d")
        readings[day] = {"effective_trials": r.effective_trials, "sweep_cells": r.sweep_cells,
                         "cells_measured": r.cells_measured, "hold_screens": r.hold_screens,
                         "screens_beyond_sweep": r.screens_beyond_sweep}
    k6 = readings[AS_OF[-1]]["effective_trials"]
    per_sesoi = {}
    for s in sesois:
        per_sesoi[str(s)] = sum(sesoi.label(True, sesoi.power_at(s, y, k6)) == sesoi.CONFIRMATORY
                                for y in years)

    doc = {"what": "F243 / CL-910 fresh step 1 again: count options c5 and c6 on the stores",
           "count_record": a.count_record,
           "c5": {"passes": len(passes), "kc4_spa_on_passes": dict(spa),
                  "pool_fields_naming_a_configuration_count": config_like,
                  "pool_fields": sorted(pool_fields)},
           "c6": {"interval": "1d", "readings": readings, "k_at_last_day": k6,
                  "confirmatory_instruments_at_each_sesoi": per_sesoi,
                  "confirmatory_cells": sum(per_sesoi.values()),
                  "cells": len(sesois) * len(years)}}
    payload = json.dumps(doc, indent=1, sort_keys=True, ensure_ascii=False).encode("utf-8")
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "xb") as fh:
        fh.write(payload)
    print(payload.decode("utf-8"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
