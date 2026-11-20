r"""F243 / CL-910, fresh step 1: the COUNT the exploratory label's power uses, each option
broken alone on the stores (research/R-CL910-fresh-step4.md, section 1).

    py -3.14 research/measure_cl910_count_options.py --live <live root> --own <own-holdout record> --json <new record path>

Reads only. Refuses to overwrite an existing record (S6). No wall clock is read.

The options, each read on the stores:
  c1  one hypothesis;
  c2  the judge's own count (`effective_trials` on the pass row), read at judgement;
  c3  the held-out batches registered (7,188 at step 1);
  c4  the pool's rows, which is what the shipped record writes as `k_eff_at_registration`
      (`adaptive_apex/research/registration_record.py`: "the number of trials the pool held
      before this batch").
For each: how many of the 203 daily reservations are CONFIRMATORY at each of T2's eleven
measured SESOIs, how many distinct labels the (SESOI, instrument) grid shows, and, for c2,
the counts the passes carry and when they are known. Also: how many trials each held-out
batch registers (whether a batch is one hypothesis or many).

It also writes every daily reservation's holdout length in years, so a later gate can pin
the windows by this record's blob instead of reading the live store.

Bars a year as `measure_cl910_own_holdout.py` (252 listed or FX, 365 crypto; chosen a priori).
"""
from __future__ import annotations

import argparse
import collections
import json
import sys
from pathlib import Path
from statistics import median

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from adaptive_apex.research import sesoi                       # noqa: E402

from measure_cl910_options import _rows                        # noqa: E402
from measure_cl910_own_holdout import BARS, _klass_of          # noqa: E402


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", required=True)
    ap.add_argument("--own", required=True, help="artifacts/cl910_options/own_holdout_run1.json")
    ap.add_argument("--json", required=True)
    a = ap.parse_args(argv)
    live, out = Path(a.live), Path(a.json)
    if out.exists():
        print(f"REFUSED: {out} exists; name a new run", file=sys.stderr)
        return 1
    own = json.loads(Path(a.own).read_text(encoding="utf-8"))
    counts = own["counts"]
    sesois = sorted(r["sesoi"] for r in own["A_t2_measured_at_own_holdout"])

    resv = {}
    for row in _rows(live / "data" / "trials" / "holdout_reservations.jsonl"):
        if row.get("bar_size") == "1d":
            resv[str(row["instrument"])] = row                     # the newest reservation wins
    years = []
    for inst, r in sorted(resv.items()):
        y = (int(r["total_bars"]) - int(r["boundary_index"])) / BARS[_klass_of(inst)]
        if y > 0:
            years.append(round(y, 4))

    per_batch = collections.Counter()
    for row in _rows(live / "data" / "trials" / "kc4_pool.jsonl"):
        b = row.get("held_out_batch_id")
        if b and row.get("event") == "REGISTERED":
            per_batch[b] += 1
    sizes = sorted(per_batch.values())

    k_judge = []
    for row in _rows(live / "data" / "loop_state" / "bg_passes.jsonl"):
        k = row.get("effective_trials")
        if k is not None:
            k_judge.append(int(k))
    kj_med = int(median(k_judge)) if k_judge else 1

    options = {"c1_one_hypothesis": 1, "c2_judge_count_median": kj_med,
               "c3_held_out_batches": counts["held_out_batches"], "c4_pool_rows": counts["pool_rows"]}
    grid = {}
    for name, k in options.items():
        per_sesoi, labels = {}, set()
        for s in sesois:
            n_conf = 0
            for y in years:
                lab = sesoi.label(True, sesoi.power_at(s, y, k))
                labels.add(lab)
                n_conf += lab == sesoi.CONFIRMATORY
            per_sesoi[str(s)] = n_conf
        cells = len(sesois) * len(years)
        grid[name] = {"k": k, "confirmatory_instruments_at_each_sesoi": per_sesoi,
                      "confirmatory_cells": sum(per_sesoi.values()), "cells": cells,
                      "distinct_labels": sorted(labels)}

    doc = {"what": "F243 / CL-910 fresh step 1: the count the label's power uses, each option on the stores",
           "own_holdout_record": a.own, "counts": counts, "t2_sesois": sesois,
           "daily_reservation_holdout_years": years,
           "holdout_years_min_median_max": [min(years), median(years), max(years)],
           "trials_registered_per_held_out_batch": {
               "batches": len(sizes), "min": sizes[0], "median": median(sizes), "max": sizes[-1],
               "batches_with_more_than_one": sum(1 for x in sizes if x > 1)},
           "judge_effective_trials_on_passes": {
               "passes_with_a_count": len(k_judge),
               "distribution": dict(sorted(collections.Counter(k_judge).items())),
               "median": kj_med},
           "by_count_option": grid}
    payload = json.dumps(doc, indent=1, sort_keys=True, ensure_ascii=False).encode("utf-8")
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "xb") as fh:
        fh.write(payload)
    summary = {k: v for k, v in doc.items() if k != "daily_reservation_holdout_years"}
    print(json.dumps(summary, indent=1, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
