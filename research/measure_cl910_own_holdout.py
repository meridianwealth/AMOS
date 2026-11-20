r"""F243 / CL-910, after the gate's I1 failed: each measured strategy's power at its OWN
SESOI over its OWN creation holdout, read from the stores.

    py -3.14 research/measure_cl910_own_holdout.py --live <live root> --step1 <the step-1 record> --json <new record path>

Reads only. Refuses to overwrite an existing record (S6). No wall clock is read.

Why. Step 1 read power for T2's strategies over T2's planned FORWARD years, and for
the recorded passes at class medians. The pre-registered gate paired T2's own SESOIs
with the creation holdout windows and found that refusing every non-confirmatory
batch does not close the book (I1). This measures that pairing on the stores:

  A  the eleven strategies T2 measures, each at its instrument's reserved holdout
     (`data/trials/holdout_reservations.jsonl`: total bars minus the boundary index),
     at one hypothesis, at the judge's own count, at the 7,188 held-out batches and
     at the pool's rows;
  B  every daily reservation: the SESOI its holdout would need for 0.80 power, and
     how many instruments reach it at each SESOI on record.

Bars a year: 252 for a listed or FX daily series, 365 for a crypto one (chosen a
priori, the loop's own defaults).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from statistics import median

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from adaptive_apex.research import registration_record as rr  # noqa: E402
from adaptive_apex.research import sesoi                      # noqa: E402

from measure_cl910_options import SESOI_MEDIAN_665, _klass, _rows   # noqa: E402

BARS = {"equity": 252, "fx": 252, "crypto": 365}


def _klass_of(instrument: str) -> str:
    s = str(instrument).upper()
    if s in ("BTC", "ETH", "XRP", "SOL", "ADA", "DOGE", "LTC") or s.endswith(".CC"):
        return "crypto"
    if s.endswith(".FOREX") or (len(s) == 6 and s.isalpha() and s[3:] in (
            "USD", "EUR", "GBP", "JPY", "CHF", "ZAR", "SGD", "MXN", "CAD", "AUD", "NZD")):
        return "fx"
    return _klass(instrument)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", required=True)
    ap.add_argument("--step1", required=True)
    ap.add_argument("--json", required=True)
    a = ap.parse_args(argv)
    live, out = Path(a.live), Path(a.json)
    if out.exists():
        print(f"REFUSED: {out} exists; name a new run", file=sys.stderr)
        return 1
    s1 = json.loads(Path(a.step1).read_text(encoding="utf-8"))
    pool_rows = s1["A_dating"]["pool_rows"]
    batches = s1["B_effect_size_inputs"]["held_out_batches_registered"]
    resv = {}
    for row in _rows(live / "data" / "trials" / "holdout_reservations.jsonl"):
        if row.get("bar_size") == "1d":
            resv[str(row["instrument"])] = row            # the newest reservation wins
    k_judge = {}
    for row in _rows(live / "data" / "loop_state" / "bg_passes.jsonl"):
        k_judge.setdefault(row.get("strategy_id"), row.get("effective_trials"))

    def years_of(instrument):
        r = resv.get(str(instrument)) or resv.get(str(instrument).split(".")[0])
        if r is None:
            return None
        return (int(r["total_bars"]) - int(r["boundary_index"])) / BARS[_klass_of(instrument)]

    part_a = []
    for m in s1["B_effect_size_inputs"]["t2_measured"]:
        y = years_of(m["instrument"])
        rec = {"strategy": m["strategy"], "family": m["family"], "instrument": m["instrument"],
               "sesoi": m["sesoi"], "t2_planned_forward_years": m["planned_years"],
               "t2_power_at_planned_years": m["power"],
               "creation_holdout_years": None if y is None else round(y, 2),
               "k_judge": k_judge.get(m["strategy"])}
        if y is not None:
            for name, k in (("k1", 1), ("k_judge", int(k_judge.get(m["strategy"]) or 1)),
                            ("k_batches", batches), ("k_pool", pool_rows)):
                pw = sesoi.power_at(m["sesoi"], y, k)
                rec[f"power_{name}"] = round(pw, 3)
                rec[f"label_{name}"] = sesoi.label(True, pw)
        part_a.append(rec)
    with_y = [r for r in part_a if r["creation_holdout_years"] is not None]

    need = []
    for inst in resv:
        y = years_of(inst)
        if y and y > 0:
            need.append({"instrument": inst, "class": _klass_of(inst), "years": round(y, 2),
                         "sesoi_needed_k1": round(rr.detectable_effect(y, 1), 3),
                         "sesoi_needed_k_batches": round(rr.detectable_effect(y, batches), 3)})
    k1 = sorted(n["sesoi_needed_k1"] for n in need)
    kb = sorted(n["sesoi_needed_k_batches"] for n in need)
    marks = sorted({m["sesoi"] for m in s1["B_effect_size_inputs"]["t2_measured"]}
                   | set(SESOI_MEDIAN_665.values()))
    part_b = {
        "daily_reservations": len(need),
        "holdout_years_min_median_max": [min(n["years"] for n in need),
                                         median(n["years"] for n in need),
                                         max(n["years"] for n in need)],
        "sesoi_needed_k1_min_median_max": [k1[0], median(k1), k1[-1]],
        "sesoi_needed_k_batches_min_median_max": [kb[0], median(kb), kb[-1]],
        "instruments_confirmatory_at_each_sesoi_on_record": {
            str(s): {"k1": sum(1 for x in k1 if x <= s),
                     "k_batches": sum(1 for x in kb if x <= s)} for s in marks},
    }
    doc = {"what": "F243 / CL-910: power at each strategy's own SESOI over its own creation holdout",
           "step1_record": a.step1, "counts": {"held_out_batches": batches, "pool_rows": pool_rows},
           "A_t2_measured_at_own_holdout": part_a,
           "A_summary": {
               "measured": len(part_a), "with_a_reservation": len(with_y),
               "confirmatory": {name: sum(1 for r in with_y
                                          if r.get(f"label_{name}") == sesoi.CONFIRMATORY)
                                for name in ("k1", "k_judge", "k_batches", "k_pool")}},
           "B_every_daily_reservation": part_b}
    payload = json.dumps(doc, indent=1, sort_keys=True, ensure_ascii=False).encode("utf-8")
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "xb") as fh:
        fh.write(payload)
    print(payload.decode("utf-8"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
