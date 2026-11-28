r"""CL-917's second act, READ ONLY: how far do the reused-ticker series move the
survivorship figures F199 measured (step 3b, bc727ede)?

    py -3.14 research/measure_cl917_effect_on_f199.py --out artifacts/cl917_reused_tickers/run1.json

It runs F199's OWN measurement (`research/measure_f199_cl58_survivorship.py`:
its loader, its `measure`, its `analyse`, its seed) twice over the same cache:

  AS_MEASURED   every cached series, as F199 read them. Must reproduce the
                recorded run (checked against artifacts/f199_cl58_survivorship/run1.json).
  REUSED_OUT    the same, with every series that BEGINS after its ticker's last
                removal from the index taken out, so those names read as what
                they are: a departed member the vendor serves no prices for.

Nothing in F199's script or in the companion is changed, and nothing but --out
is written. The reused set is derived here from the cached change log and the
cached bars, by the rule of `research/measure_cl917_reused_tickers.py`.

REUSED_OUT is NOT the corrected figure: the departed companies' own bars are
still missing, so it shows what the wrong series ADD, not what the right ones
would. That bound is stated in the record.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "research"))
sys.path.insert(0, str(HERE))

import measure_f199_cl58_survivorship as F  # noqa: E402


def reused(series_by, m):
    removed, added = {}, {}
    for c in m._changes:
        if c.removed:
            removed.setdefault(c.removed, []).append(c.effective)
        if c.added:
            added.setdefault(c.added, []).append(c.effective)
    out = {}
    for t, days in removed.items():
        last_removed = max(days)
        if t in m._current or any(d > last_removed for d in added.get(t, ())):
            continue
        ser = series_by.get(t)
        if ser and ser[0][0] > last_removed:
            out[t] = {"last_removed": last_removed, "first_bar": ser[0][0],
                      "last_bar": ser[-1][0], "bars": len(ser)}
    return out


def headline(res):
    d = f"S1|{F.DECISION_DELTA}"
    return {f: {k: float(r[k]) for k in ("PIT", "ALIVE", "NOW", "ALIVE_minus_PIT", "NOW_minus_PIT")}
            | {"ci": [float(x) for x in r["ci"]], "ci_now": [float(x) for x in r["ci_now"]],
               "H1": r["H1"]}
            for f, r in res[d]["families"].items()}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    series_by, m = F.load()
    bad = reused(series_by, m)
    print("reused series among the loaded names:", len(bad), sorted(bad), flush=True)

    per_a = F.measure(series_by, m)
    res_a = F.analyse(per_a)
    entered = {t: sorted(s for s in per_a[t]["pit"] if s in bad) for t in F.TS}
    alive_among = {t: sorted(s for s in entered[t] if per_a[t]["rec"][s]["alive"]) for t in F.TS}

    clean = {s: v for s, v in series_by.items() if s not in bad}
    per_b = F.measure(clean, m)
    res_b = F.analyse(per_b)

    ha, hb = headline(res_a), headline(res_b)
    recorded = json.loads((HERE / "artifacts" / "f199_cl58_survivorship" / "run1.json")
                          .read_text(encoding="utf-8"))
    rec_h = {f: float(r["NOW_minus_PIT"])
             for f, r in recorded["results"][f"S1|{F.DECISION_DELTA}"]["families"].items()}
    reproduces = all(abs(rec_h[f] - ha[f]["NOW_minus_PIT"]) < 1e-12 for f in rec_h)
    moves = {f: {"NOW_minus_PIT": hb[f]["NOW_minus_PIT"] - ha[f]["NOW_minus_PIT"],
                 "ALIVE_minus_PIT": hb[f]["ALIVE_minus_PIT"] - ha[f]["ALIVE_minus_PIT"],
                 "PIT": hb[f]["PIT"] - ha[f]["PIT"],
                 "H1_before": ha[f]["H1"], "H1_after": hb[f]["H1"]} for f in ha}
    out = {"what": "CL-917 second act: F199 step 3b re-run with the reused-ticker series taken out",
           "f199_record": "artifacts/f199_cl58_survivorship/run1.json (bc727ede)",
           "as_measured_reproduces_the_record": reproduces,
           "reused": bad, "entered_pit_by_T": entered, "of_which_counted_alive_by_T": alive_among,
           "counts_as_measured": {t: len(per_a[t]["pit"]) for t in F.TS},
           "counts_reused_out": {t: len(per_b[t]["pit"]) for t in F.TS},
           "decision_delta": F.DECISION_DELTA, "seed": F.SEED, "boot": F.BOOT,
           "AS_MEASURED": ha, "REUSED_OUT": hb, "moves_reused_out_minus_as_measured": moves,
           "bound": "REUSED_OUT removes the wrong series; the departed companies' own bars are still "
                    "missing, so this is what the wrong series ADD, not the corrected figure"}
    from adaptive_apex.governance.gate_report import write_record
    write_record(json.dumps(out, indent=1, default=float), a.out)
    print("reproduces the record:", reproduces)
    for t in F.TS:
        print(t, "reused names in PIT:", len(entered[t]), "counted alive:", len(alive_among[t]))
    for f, r in moves.items():
        print(f"{f:18s} NOW-PIT {ha[f]['NOW_minus_PIT']:+.4f} -> {hb[f]['NOW_minus_PIT']:+.4f} "
              f"({r['NOW_minus_PIT']:+.4f})  ALIVE-PIT {ha[f]['ALIVE_minus_PIT']:+.4f} -> "
              f"{hb[f]['ALIVE_minus_PIT']:+.4f} ({r['ALIVE_minus_PIT']:+.4f})  H1 {r['H1_before']} -> {r['H1_after']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
