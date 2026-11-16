"""E1 for CL-725 / CL-04: can the decay monitor be fitted for HIGH_VOLATILITY_DISLOCATION?

    py -3.14 scripts/mc_cl725_e1_dislocation_fit.py            # stdout
    py -3.14 scripts/mc_cl725_e1_dislocation_fit.py --record   # plus artifacts/mc_cl725_e1/

PRE-REGISTERED in research/R-CL04-regime-sizing-multipliers.md section 13.2, committed in
caaa1408 before this script existed.
- Data: two worlds, never pooled. Each is the record's historical-sweep calls for one panel
  definition (PANEL-I1, PANEL-I2), joined to that definition's own panel covariates.
- Fit: `regime_exit.fit` on the first 60 % of bars by calendar. Score the last 40 % per state.
- Measure: AUC with a 2,000-resample bootstrap 95 % interval, seed 20261116.
- PASS for DISLOCATION in a world:
  - the fit is not refused;
  - n_test >= 100;
  - the AUC's lower bound is > 0.55.
- Controls:
  - RED plant: test covariates shuffled among rows, which must read near 0.5.
  - The 40/60 split is reported beside the 60/40, and never chosen between.
Reads the live root read-only.
"""
from __future__ import annotations

import argparse
import json
import random
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance.live_root import live_root  # noqa: E402
from adaptive_apex.runtime import regime_exit as RX  # noqa: E402
from adaptive_apex.runtime.parameter_store import ParameterStore  # noqa: E402

LIVE = live_root(REPO)
CALLS = LIVE / "data" / "loop_state" / "cross_asset_regime_calls.jsonl"
PANELS = {"PANEL-I1": LIVE / "data" / "loop_state" / "cross_asset_panel.json",
          "PANEL-I2": LIVE / "data" / "loop_state" / "cross_asset_panel_i2.json"}
OUT = REPO / "artifacts" / "mc_cl725_e1"
SEED, NBOOT = 20261116, 2000
SPLITS = (0.6, 0.4)
DIS = "HIGH_VOLATILITY_DISLOCATION"
R24 = {"red": ["covariates shuffled among the test rows: AUC near 0.5"],
       "green": ["the per-state AUC on the held-out part, with its bootstrap interval"],
       "same_path": "regime_exit.observations, fit, ExitMonitor.assess, auc — the module's own code",
       "seeds": {"fixed": [SEED]}}


def world(defn):
    calls = {}
    for line in open(CALLS, encoding="utf-8"):
        if line.strip():
            r = json.loads(line)
            if (r.get("phase") == "historical-sweep" and r.get("panel_definition") == defn
                    and r.get("as_of_bar") and r.get("declared_regime")):
                calls[r["as_of_bar"]] = r
    rows = json.load(open(PANELS[defn], encoding="utf-8"))["rows"]
    panel = rows if isinstance(rows, dict) else {r["ts"]: r for r in rows}
    series = [(d, calls[d]["declared_regime"]) for d in sorted(calls)]
    margins = {d: float(calls[d].get("margin") or 0.0) for d in calls}
    return series, panel, margins


def boot(scores, labels, rng):
    n, out = len(scores), []
    for _ in range(NBOOT):
        idx = [rng.randrange(n) for _ in range(n)]
        a = RX.auc([scores[i] for i in idx], [labels[i] for i in idx])
        if a is not None:
            out.append(a)
    out.sort()
    return (out[int(0.025 * len(out))], out[int(0.975 * len(out)) - 1]) if out else (None, None)


def run(defn, share):
    series, panel, margins = world(defn)
    obs = RX.observations(series, panel, margins=margins)
    if len(obs) < 50:
        return {"n_obs": len(obs), "error": "too few observations"}
    cut = int(len(obs) * share)
    fit_end, eff = obs[cut - 1]["ts"], obs[cut]["ts"]
    store = ParameterStore()
    store.register(RX.fit(obs[:cut], fit_input_span_end=fit_end, recorded_at=fit_end,
                          effective_from=eff, decided_by="mc_cl725_e1",
                          decision_basis="pre-registered E1 split"))
    mon = RX.ExitMonitor(store)
    params = store.resolve(effective_at=eff, family=RX.FAMILY).parameters
    rng = random.Random(SEED)
    out = {"world": defn, "split": share, "fit_end": fit_end, "n_obs": len(obs),
           "refused": params["refused"],
           "n_fit_by_state": {s: v.get("n") for s, v in params["per_state"].items()}, "states": {}}
    test = obs[cut:]
    for state in sorted({o["state"] for o in obs}):
        rows = [o for o in test if o["state"] == state]
        a = [mon.assess(state=state, features=o, computed_at=o["ts"]) for o in rows]
        res = {"n_test": len(rows), "n_ends": sum(1 for o in rows if o["ends"]),
               "basis": a[0].basis if a else None}
        if a and a[0].basis == "MODEL":
            sc = [x.probability for x in a]
            lab = [o["ends"] for o in rows]
            res["auc"] = RX.auc(sc, lab)
            res["ci95"] = boot(sc, lab, rng)
            shuf = sc[:]
            rng.shuffle(shuf)
            res["auc_shuffled_plant"] = RX.auc(shuf, lab)
        out["states"][state] = res
    d = out["states"].get(DIS, {})
    lo = (d.get("ci95") or (None, None))[0]
    out["dislocation_pass"] = bool(DIS not in params["refused"] and d.get("n_test", 0) >= 100
                                   and lo is not None and lo > 0.55)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--record", action="store_true")
    a = ap.parse_args(argv)
    res = {"runs": [run(w, s) for w in PANELS for s in SPLITS], "R24": R24}
    res["verdict"] = {w: next(r["dislocation_pass"] for r in res["runs"]
                              if r.get("world") == w and r["split"] == 0.6)
                      if any(r.get("world") == w for r in res["runs"]) else None for w in PANELS}
    print(json.dumps({k: v for k, v in res.items() if k != "R24"}, indent=1, default=str))
    if a.record:
        from adaptive_apex.governance.gate_report import write_record
        print("record:", write_record(json.dumps(res, indent=1, sort_keys=True, default=str) + "\n",
                                      OUT / "run_20261116.json"))


if __name__ == "__main__":
    main()
