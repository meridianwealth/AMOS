"""F25 / CL-918 step 4: the gate pre-registered in
research/R-CL918-evt013-criterion-proposed-or-ratified.md, STEP 4a (commit
10b00211). Can day-to-day noise in the shipped cross-asset estimator's inputs
produce an EVT-013 fire while the true regime has not changed?

    py -3.14 scripts/mc_cl918_evt013_noise.py --seed 918      --out artifacts/mc_cl918/gate_seed918.json
    py -3.14 scripts/mc_cl918_evt013_noise.py --seed 20261120 --out artifacts/mc_cl918/gate_seed20261120.json

THE SHIPPED PATH. The distribution is `cross_asset_regime._distribute` under
the parameter set `cross_asset_regime.fit` gives on PANEL-I2 exactly as
`scripts/cross_asset_loop.py` fits it. The event is `regime_events.detect` on
`regime_assess.RegimeCall` objects. Nothing of either is re-implemented here.

READ-ONLY on the estate: it reads the live PANEL-I2 document and writes only
`--out`, through `gate_report.write_record`. Every draw comes from
`random.Random(seed)`, so a rerun of a seed writes the same bytes.
"""
from __future__ import annotations

import argparse
import json
import math
import random
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from adaptive_apex.governance import gate_report                    # noqa: E402
from adaptive_apex.governance.live_root import live_root            # noqa: E402
from adaptive_apex.runtime import cross_asset_panel as CP           # noqa: E402
from adaptive_apex.runtime import cross_asset_regime as C           # noqa: E402
from adaptive_apex.runtime import regime_events as EV               # noqa: E402
from adaptive_apex.runtime.regime_assess import (                   # noqa: E402
    RegimeCall, RegimeCallInvalid)

R24 = {
    "red": [
        "P1: a detector with threshold 0 fires on {0.501, 0.499} -> {0.499, 0.501}.",
        "P2: a detector that fires on a label change alone fires below 0.10 in world N4.",
    ],
    "green": [
        "The shipped detect at 0.10 fires on neither P1's pair nor any label change below 0.10.",
    ],
    "same_path": (
        "Every arm and both plants read the same RegimeCall pairs, built by the shipped "
        "_distribute from the same draws; they differ only in the firing rule."),
    "seeds": {
        "fixed": [918, 20261120],
        "fresh": "the run's UTC start time as HHMMSS, passed with --seed, run once after the fixed seeds",
    },
    "hypotheses": {
        "H1": "arm 0.10, window off: fire rate <= 1% of days in all 15 no-change worlds",
        "H2": "no event below its arm's threshold; no changed support set (0 and 0)",
        "H3": "some threshold, window off: <= 1% in the ten no-change worlds at m 0.25 and 0.5 "
              "AND >= 95% detection within 5 days in the change worlds at those m",
        "H4": "arm 0.10, window on against off: fire rate in N4 and N5, and detection (reported)",
    },
    "provenance": {
        "noise unit d": "derived from data: Qn of each input's day-to-day first differences, live PANEL-I2",
        "m": "chosen a priori: 0.25, 0.5, 1.0 of d",
        "1%": "chosen a priori",
        "thresholds": "0.10 is the figure under review; 0.05 and 0.20 chosen a priori (half, double)",
    },
}

DEEP = 2.0 * C.SOFT_BAND_Z
COLS = C.REQUIRED                       # vix, term_ratio, participation, rho_proxy
POSITIONS = {
    "N1": {"vix": -DEEP, "participation": -DEEP, "term_ratio": -DEEP, "rho_proxy": -DEEP},
    "N2": {"vix": +DEEP, "participation": +DEEP, "term_ratio": -DEEP, "rho_proxy": -DEEP},
    "N3": {"vix": +DEEP, "participation": +DEEP, "term_ratio": +DEEP, "rho_proxy": +DEEP},
    "N4": {"vix": 0.0, "participation": 0.0, "term_ratio": 0.0, "rho_proxy": 0.0},
    "N5": {"vix": 0.0, "participation": -DEEP, "term_ratio": -DEEP, "rho_proxy": -DEEP},
}
MULTIPLIERS = (0.25, 0.5, 1.0)
THRESHOLDS = (0.05, 0.10, 0.20)
DAYS = 500
CHANGE_AT = 250                         # the first day of the new level (0-based)
DETECT_WITHIN = 5
WINDOW = 5                              # trailing calls handed to detect when the window is on
RATE_MAX = 0.01
DETECT_MIN = 0.95


def fitted():
    """The loop's own fit, and the noise unit d per input (derived from data)."""
    path = Path(live_root(REPO)) / "data" / "loop_state" / CP.LIVE_I2.name
    panel = CP.load(path, CP.DEFINITION_I2)
    pos_of = {r["ts"]: i for i, r in enumerate(panel)}
    cut = pos_of[CP.EFFECTIVE_FROM]
    ps = C.fit({r["ts"]: r for r in panel[:cut]}, fit_input_span_end=CP.FIT_SPAN_END,
               recorded_at=CP.FIT_SPAN_END, effective_from=CP.EFFECTIVE_FROM,
               decided_by="mc_cl918 (the loop's pinned fit, reproduced)",
               decision_basis="scripts/cross_asset_loop.py's fit call",
               model_version=C.MODEL_VERSION)
    p = dict(ps.parameters)
    d = {c: C.qn_scale([panel[i][c] - panel[i - 1][c] for i in range(1, len(panel))])
         for c in COLS}
    return p, d, {"rows": len(panel), "last": panel[-1]["ts"], "fit_rows": cut}


def level(p, col, z):
    return p[C.THRESHOLD_OF[col]] + z * p[C.scale_key(col)]


def call_of(row, p, day):
    dist, reason = C._distribute(row, p)
    stamp = f"D{day:04d}"
    return RegimeCall(distribution=dist, computed_at=stamp, effective_at=stamp,
                      uncertainty_reason=reason, model_version="mc_cl918")


def arms():
    return [(t, w) for t in THRESHOLDS for w in (False, True)]


def arm_key(t, w):
    return f"{t:.2f}|{'window' if w else 'none'}"


def run_world(rng, p, d, m, zs_before, zs_after=None):
    """One replication: DAYS calls, every arm on the same pairs."""
    calls, refused = [], 0
    for day in range(DAYS):
        zs = zs_after if (zs_after is not None and day >= CHANGE_AT) else zs_before
        row = {c: level(p, c, zs[c]) + rng.gauss(0.0, m * d[c]) for c in COLS}
        try:
            calls.append(call_of(row, p, day))
        except RegimeCallInvalid:
            refused += 1
            calls.append(None)
    out = {arm_key(t, w): {"fires": 0, "below": 0, "detected": 0} for t, w in arms()}
    stats = {"pairs": 0, "support_changed": 0, "refused": refused,
             "label_changes": 0, "label_changes_below_010": 0, "tv_max": 0.0}
    for i in range(1, DAYS):
        prior, new = calls[i - 1], calls[i]
        if prior is None or new is None:
            continue
        stats["pairs"] += 1
        tv = EV.total_variation(prior.distribution, new.distribution)
        stats["tv_max"] = max(stats["tv_max"], tv)
        if set(prior.distribution) != set(new.distribution):
            stats["support_changed"] += 1
        if prior.declared_regime != new.declared_regime:
            stats["label_changes"] += 1
            if tv < EV.TOTAL_VARIATION_THRESHOLD:
                stats["label_changes_below_010"] += 1          # plant P2 would fire here
        trailing = [c for c in calls[max(0, i - WINDOW + 1):i + 1] if c is not None]
        for t, w in arms():
            ev = EV.detect(prior, new, threshold=t,
                           observations=trailing if w else None)
            if ev is None:
                continue
            a = out[arm_key(t, w)]
            a["fires"] += 1
            if ev.total_variation < t and not ev.support_changed:
                a["below"] += 1
            if zs_after is not None and CHANGE_AT <= i < CHANGE_AT + DETECT_WITHIN:
                a["detected"] = 1
    return out, stats


def plants():
    """P1 and its green twin, on the constructed hair-thin flip."""
    a = RegimeCall(distribution={"RISK_ON_TREND": 0.501, "RISK_OFF_TREND": 0.499},
                   computed_at="P0", effective_at="P0", model_version="mc_cl918")
    b = RegimeCall(distribution={"RISK_ON_TREND": 0.499, "RISK_OFF_TREND": 0.501},
                   computed_at="P1", effective_at="P1", model_version="mc_cl918")
    return {"P1_threshold_zero_fires": EV.detect(a, b, threshold=0.0) is not None,
            "P1_twin_shipped_does_not_fire": EV.detect(a, b) is None,
            "P1_label_changed": a.declared_regime != b.declared_regime}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--reps", type=int, default=100)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    t0 = time.time()
    p, d, panel = fitted()
    rng = random.Random(a.seed)
    worlds = {}
    for m in MULTIPLIERS:
        for name, zs in POSITIONS.items():
            worlds[f"{name}|m={m}"] = (m, zs, None)
        worlds[f"CHANGE|m={m}"] = (m, POSITIONS["N1"], POSITIONS["N2"])
    res = {}
    for wname, (m, zb, za) in worlds.items():
        agg = {arm_key(t, w): {"fires": 0, "below": 0, "detected": 0} for t, w in arms()}
        st = {"pairs": 0, "support_changed": 0, "refused": 0, "label_changes": 0,
              "label_changes_below_010": 0, "tv_max": 0.0}
        for _ in range(a.reps):
            out, s = run_world(rng, p, d, m, zb, za)
            for k, v in out.items():
                for f in v:
                    agg[k][f] += v[f]
            for f in st:
                st[f] = max(st[f], s[f]) if f == "tv_max" else st[f] + s[f]
        for k in agg:
            agg[k]["fire_rate"] = agg[k]["fires"] / st["pairs"] if st["pairs"] else None
            if za is not None:
                agg[k]["detection_rate"] = agg[k]["detected"] / a.reps
        res[wname] = {"change": za is not None, "m": m, **st, "arms": agg}

    nochange = {k: v for k, v in res.items() if not v["change"]}
    change = {k: v for k, v in res.items() if v["change"]}
    k010 = arm_key(0.10, False)
    h1_rates = {k: v["arms"][k010]["fire_rate"] for k, v in nochange.items()}
    h1 = all(r is not None and r <= RATE_MAX for r in h1_rates.values())
    h2_below = sum(x["below"] for v in res.values() for x in v["arms"].values())
    h2_support = sum(v["support_changed"] for v in res.values())
    h3 = {}
    for t in THRESHOLDS:
        k = arm_key(t, False)
        low = [v for v in nochange.values() if v["m"] <= 0.5]
        chg = [v for v in change.values() if v["m"] <= 0.5]
        h3[f"{t:.2f}"] = {
            "max_no_change_rate": max(v["arms"][k]["fire_rate"] for v in low),
            "min_detection": min(v["arms"][k]["detection_rate"] for v in chg),
        }
        h3[f"{t:.2f}"]["pass"] = (h3[f"{t:.2f}"]["max_no_change_rate"] <= RATE_MAX
                                  and h3[f"{t:.2f}"]["min_detection"] >= DETECT_MIN)
    kw = arm_key(0.10, True)
    h4 = {k: {"off": v["arms"][k010]["fire_rate"], "on": v["arms"][kw]["fire_rate"],
              **({"detect_off": v["arms"][k010]["detection_rate"],
                  "detect_on": v["arms"][kw]["detection_rate"]} if v["change"] else {})}
          for k, v in res.items() if k.startswith(("N4", "N5", "CHANGE"))}
    pl = plants()
    pl["P2_label_trigger_would_fire_below_010_in_N4"] = sum(
        v["label_changes_below_010"] for k, v in res.items() if k.startswith("N4"))
    out = {"R24": R24, "seed": a.seed, "reps": a.reps, "days": DAYS,
           "panel": panel, "noise_unit_d": d,
           "parameters": {k: p[k] for k in sorted(p) if isinstance(p[k], (int, float))},
           "verdict": {
               "H1_pass": h1, "H1_rates_at_0.10": h1_rates,
               "H2_events_below_threshold": h2_below, "H2_support_changes": h2_support,
               "H2_pass": h2_below == 0 and h2_support == 0,
               "H3": h3, "H3_any_pass": any(v["pass"] for v in h3.values()),
               "H4": h4,
               "plants": pl,
               "plants_ok": (pl["P1_threshold_zero_fires"] and pl["P1_twin_shipped_does_not_fire"]
                             and pl["P1_label_changed"]
                             and pl["P2_label_trigger_would_fire_below_010_in_N4"] > 0),
               "calls_refused": sum(v["refused"] for v in res.values()),
           },
           "worlds": res}
    kept = gate_report.write_record(json.dumps(out, indent=1) + "\n", a.out)
    v = out["verdict"]
    print(f"seed {a.seed}: H1 {'PASS' if v['H1_pass'] else 'FAIL'}; "
          f"H2 {'PASS' if v['H2_pass'] else 'FAIL'}; H3 any {v['H3_any_pass']}; "
          f"plants {'OK' if v['plants_ok'] else 'NOT OK'}; refused {v['calls_refused']}; "
          f"{round(time.time() - t0, 1)} s; record {kept}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
