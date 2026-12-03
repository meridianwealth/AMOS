"""mc_cl973_1_accuracy — the label-accuracy gate pre-registered for R-CL973-1 (F32 / CL-973; session A3, 2026-12-03).

The pre-registration is section 8 of `research/R-CL973-1-cross2-floor-four-steps.md`, committed at f0282f1c before
this file existed. Nothing here re-chooses a number: the 0.10 episode depth, the 0.02 calm band, the 0.50 hit share,
the bars K1..K4, the 1% agreement tolerance and the seeds are the pre-registration's.

  L   CROSS-2's top-state labels from 2012-03-19, recomputed as scripts/cross_asset_loop.py `main` fits them
      (`back_label_rows` before the sweep, `est.estimate` over the trailing WINDOW from it); they must agree with the
      call log's last CROSS-2 row per bar on at least 99% of the bars both cover.
  R   stress episodes: SPY (dividend-adjusted) drawdowns from the running max reaching 0.10, window [peak, trough];
      calm: labelled bars outside every episode with drawdown <= 0.02.
  K1  >= 0.80 of episodes hit (share of RISK_OFF_TREND or HVD bars >= 0.50)
  K2  >= 0.80 of episodes carry at least one HVD bar
  K3  calm HVD share <= 0.02
  K4  pooled episode stress share / calm stress share >= 2.0
  on ALL labelled bars and on HELD-OUT (>= 2020-05-14) alone.

Plants: SHUFFLED_LABELS (K4, every seed), ALL_RISK_OFF (K4), ALWAYS_HVD (K3), NEVER_HVD (K2),
REFERENCE_SHUFFLED (K1 or K4, every seed). R24: "R-CL973-1".

Read-only on the stores. Writes only its run record under research/cl973_1/. Exit 0 PASS, 1 RED.
    py -3.14 scripts/mc_cl973_1_accuracy.py [--live ROOT] [--fresh-seed N]
"""
from __future__ import annotations

import argparse
import csv
import importlib.util
import json
import math
import os
import random
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance import gate_report as GR  # noqa: E402
from adaptive_apex.runtime import cross_asset_panel as CP  # noqa: E402
from adaptive_apex.runtime import cross_asset_regime as C  # noqa: E402
from adaptive_apex.runtime.parameter_store import ParameterStore  # noqa: E402

R24 = "R-CL973-1"
PREREG = "f0282f1c"
FIXED_SEEDS = (973, 20261203)
FLOOR = "2012-03-19"
EPISODE_DEPTH = 0.10
SENSITIVITY_DEPTHS = (0.05, 0.15)
CALM_BAND = 0.02
HIT_SHARE = 0.50
K1_BAR = 0.80
K2_BAR = 0.80
K3_BAR = 0.02
K4_BAR = 2.0
AGREE_MIN = 0.99
HVD = "HIGH_VOLATILITY_DISLOCATION"
RISK_OFF = "RISK_OFF_TREND"
RISK_ON = "RISK_ON_TREND"
STRESS = (RISK_OFF, HVD)
F49_EVENTS = ("2011-08-08", "2015-08-24", "2018-02-05", "2018-12-24", "2020-03-09", "2024-08-05", "2025-04-04")
OUT_DIR = REPO / "research" / "cl973_1"


def loop_module():
    spec = importlib.util.spec_from_file_location("_cl973_cross_asset_loop", REPO / "scripts" / "cross_asset_loop.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def recompute_labels(L, live: Path) -> tuple:
    """CROSS-2 labels, bar -> (state, information set), exactly as `main` fits and sweeps."""
    panel = L.load_panel(live / "data" / "loop_state" / "cross_asset_panel_i2.json")
    pos_of = {r["ts"]: i for i, r in enumerate(panel)}
    cut = pos_of[CP.EFFECTIVE_FROM]
    end = CP.FIT_SPAN_END
    ps = C.fit({r["ts"]: r for r in panel[:cut]}, fit_input_span_end=end, recorded_at=end,
               effective_from=CP.EFFECTIVE_FROM, decided_by="cross-asset loop, F33 2026-10-08",
               decision_basis="R-CL973-1 accuracy gate: the fit main makes", model_version=L.ESTIMATOR_VERSION)
    store = ParameterStore()
    store.register(ps)
    est = C.CrossAssetEstimator(store)
    labels, gaps = {}, []
    for row in L.back_label_rows(panel, est, ps.parameters, recorded_at=end):
        if row["note"] == "DATA_GAP":
            gaps.append(row["as_of_bar"])
            continue
        labels[row["as_of_bar"]] = (row["declared_regime"], "SMOOTHED" if row["information_set"] == "SMOOTHED"
                                    else "HELD-OUT")
    sweep_first = None
    for j in range(cut + L.WINDOW, len(panel)):
        w = panel[j - L.WINDOW:j]
        try:
            dist, note = est.estimate(w, computed_at=w[-1]["ts"])
        except Exception:  # noqa: BLE001 - the sweep skips such a bar; so does the recompute
            continue
        if note == "DATA_GAP":
            gaps.append(w[-1]["ts"])
            continue
        sweep_first = sweep_first or w[-1]["ts"]
        labels[w[-1]["ts"]] = (max(dist, key=dist.get), "HELD-OUT")
    labels = {d: v for d, v in labels.items() if d >= FLOOR}
    return labels, gaps, sweep_first, len(panel)


def agreement(L, live: Path, labels: dict) -> dict:
    last = {}
    with open(live / "data" / "loop_state" / "cross_asset_regime_calls.jsonl", encoding="utf-8") as fh:
        for line in fh:
            try:
                r = json.loads(line)
            except ValueError:
                continue
            if not isinstance(r, dict) or not r.get("as_of_bar") or not r.get("declared_regime"):
                continue
            if L.row_version(r) != L.ESTIMATOR_VERSION or L.row_definition(r) != L.DEFINITION:
                continue
            last[r["as_of_bar"]] = r["declared_regime"]
    both = [d for d in last if d in labels]
    diff = [d for d in both if last[d] != labels[d][0]]
    share = (1 - len(diff) / len(both)) if both else None
    return {"log_bars": len(last), "both": len(both), "differ": len(diff), "first_differ": sorted(diff)[:5],
            "agree_share": share, "holds": share is not None and share >= AGREE_MIN}


def spy(live: Path) -> list:
    with open(live / "data" / "cache" / "SPY_US_daily.csv", encoding="utf-8") as fh:
        rows = [(r[0], float(r[1])) for r in csv.reader(fh) if r and r[0][:1].isdigit() and r[1]]
    rows.sort()
    return rows


def shuffled_path(rows: list, seed: int) -> list:
    closes = [c for _, c in rows]
    rets = [math.log(b / a) for a, b in zip(closes, closes[1:])]
    random.Random(seed).shuffle(rets)
    out, px = [rows[0]], closes[0]
    for (d, _), r in zip(rows[1:], rets):
        px *= math.exp(r)
        out.append((d, px))
    return out


def reference(rows: list, depth: float) -> tuple:
    """(episodes, drawdown by date). An episode: peak (a running-max bar) to the lowest close before the next new
    high, kept when the drawdown reaches `depth`."""
    dd, episodes = {}, []
    peak_d, peak_p = rows[0]
    trough_d, trough_p = rows[0]
    for d, p in rows:
        if p >= peak_p:
            if 1 - trough_p / peak_p >= depth:
                episodes.append((peak_d, trough_d, round(1 - trough_p / peak_p, 4)))
            peak_d, peak_p, trough_d, trough_p = d, p, d, p
        elif p < trough_p:
            trough_d, trough_p = d, p
        dd[d] = 1 - p / peak_p
    if 1 - trough_p / peak_p >= depth:
        episodes.append((peak_d, trough_d, round(1 - trough_p / peak_p, 4)))
    return episodes, dd


def score(labels: dict, episodes: list, dd: dict, *, keep=None) -> dict:
    """K1..K4 on the labelled bars `keep` admits (all when None)."""
    bars = sorted(d for d in labels if keep is None or keep(d))
    in_ep, per = set(), []
    for peak, trough, depth in episodes:
        days = [d for d in bars if peak <= d <= trough]
        if not days:
            continue
        in_ep.update(days)
        st = [labels[d][0] for d in days]
        stress = sum(s in STRESS for s in st) / len(days)
        first_hvd = next((i for i, s in enumerate(st) if s == HVD), None)
        first_off = next((i for i, s in enumerate(st) if s != RISK_ON), None)
        per.append({"peak": peak, "trough": trough, "depth": depth, "bars": len(days), "stress_share": round(stress, 4),
                    "hit": stress >= HIT_SHARE, "hvd_bars": st.count(HVD), "hvd_hit": HVD in st,
                    "lag_to_first_hvd": first_hvd, "lag_to_first_non_risk_on": first_off,
                    "holds_f49_event": any(peak <= e <= trough for e in F49_EVENTS)})
    calm = [d for d in bars if d not in in_ep and dd.get(d, 1.0) <= CALM_BAND]
    other = len(bars) - len(in_ep) - len(calm)
    calm_hvd = sum(labels[d][0] == HVD for d in calm) / len(calm) if calm else None
    calm_stress = sum(labels[d][0] in STRESS for d in calm) / len(calm) if calm else None
    pooled = sum(labels[d][0] in STRESS for d in in_ep) / len(in_ep) if in_ep else None
    lift = (pooled / calm_stress) if pooled is not None and calm_stress else (math.inf if pooled else None)
    n = len(per)
    k1 = sum(e["hit"] for e in per) / n if n else None
    k2 = sum(e["hvd_hit"] for e in per) / n if n else None
    clean = [e for e in per if not e["holds_f49_event"]]
    confusion = {}
    for d in bars:
        cls = "episode" if d in in_ep else ("calm" if d in calm else "other")
        confusion.setdefault(cls, {}).setdefault(labels[d][0], 0)
        confusion[cls][labels[d][0]] += 1
    out = {"labelled": len(bars), "episodes": n, "episode_bars": len(in_ep), "calm_bars": len(calm),
           "other_bars": other, "K1_hit_rate": k1, "K2_hvd_hit_rate": k2, "K3_calm_hvd": calm_hvd,
           "S4_calm_stress": calm_stress, "pooled_episode_stress": pooled,
           "K4_lift": None if lift is None else (lift if lift != math.inf else "inf"),
           "per_episode": per, "confusion": confusion,
           "no_f49_episodes": {"n": len(clean),
                               "K1": (sum(e["hit"] for e in clean) / len(clean)) if clean else None,
                               "K2": (sum(e["hvd_hit"] for e in clean) / len(clean)) if clean else None}}
    out["K1"] = k1 is not None and k1 >= K1_BAR
    out["K2"] = k2 is not None and k2 >= K2_BAR
    out["K3"] = calm_hvd is not None and calm_hvd <= K3_BAR
    out["K4"] = lift is not None and lift >= K4_BAR
    out["holds"] = out["K1"] and out["K2"] and out["K3"] and out["K4"]
    return out


def both_sets(labels, episodes, dd) -> dict:
    return {"ALL": score(labels, episodes, dd),
            "HELD-OUT": score(labels, episodes, dd, keep=lambda d: labels[d][1] == "HELD-OUT"),
            "SMOOTHED (recorded, not judged)": score(labels, episodes, dd, keep=lambda d: labels[d][1] == "SMOOTHED")}


def f49_dates(labels: dict) -> dict:
    out = {}
    days = sorted(labels)
    for e in F49_EVENTS:
        nxt = [d for d in days if d >= e][:6]
        out[e] = {"label_on_or_next": labels[nxt[0]][0] if nxt else None, "bar": nxt[0] if nxt else None,
                  "within_5_bars": [labels[d][0] for d in nxt]}
    return out


def used_seeds() -> set:
    seen = set()
    for p in OUT_DIR.glob("gate_run_*.json"):
        try:
            seen.update(json.loads(p.read_text(encoding="utf-8")).get("seeds", []))
        except (OSError, ValueError):
            continue
    return seen


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", default=r"C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod")
    ap.add_argument("--fresh-seed", type=int, default=None)
    a = ap.parse_args(argv)
    live = Path(a.live)
    used = used_seeds()
    fresh = a.fresh_seed if a.fresh_seed is not None else int.from_bytes(os.urandom(4), "big")
    if fresh in used or fresh in FIXED_SEEDS:
        print(f"RED: fresh seed {fresh} was used before")
        return 1
    seeds = list(FIXED_SEEDS) + [fresh]

    L = loop_module()
    labels, gaps, sweep_first, panel_rows = recompute_labels(L, live)
    rows = spy(live)
    episodes, dd = reference(rows, EPISODE_DEPTH)
    rec = {"r24": R24, "prereg_commit": PREREG, "live": str(live), "seeds": seeds, "panel_rows": panel_rows,
           "labelled": len(labels), "first_label": min(labels), "last_label": max(labels),
           "sweep_first_bar": sweep_first, "data_gap_bars": len(gaps),
           "info_sets": {k: sum(v[1] == k for v in labels.values()) for k in ("SMOOTHED", "HELD-OUT")},
           "spy_first": rows[0][0], "spy_last": rows[-1][0],
           "episodes_in_spy": [e for e in episodes if e[1] >= FLOOR],
           "L_agreement": agreement(L, live, labels)}
    rec["scores"] = both_sets(labels, episodes, dd)
    rec["sensitivity (recorded, not judged)"] = {
        str(dep): {k: {kk: v[kk] for kk in ("episodes", "K1_hit_rate", "K2_hvd_hit_rate", "K3_calm_hvd", "K4_lift")}
                   for k, v in both_sets(labels, *reference(rows, dep), ).items()}
        for dep in SENSITIVITY_DEPTHS}
    rec["f49_dates (recorded, not judged)"] = f49_dates(labels)

    def relabel(fn):
        return {d: (fn(d, s), i) for d, (s, i) in labels.items()}
    keys = sorted(labels)
    plants = {}
    shuf = {}
    for s in seeds:
        perm = [labels[d][0] for d in keys]
        random.Random(s).shuffle(perm)
        pl = {d: (st, labels[d][1]) for d, st in zip(keys, perm)}
        r = score(pl, episodes, dd)
        shuf[str(s)] = {"K4_lift": r["K4_lift"], "K1_hit_rate": r["K1_hit_rate"], "K4": r["K4"]}
    plants["PLANT_SHUFFLED_LABELS"] = {"by_seed": shuf, "fails_as_required": all(not v["K4"] for v in shuf.values())}
    r = score(relabel(lambda d, s: RISK_OFF), episodes, dd)
    plants["PLANT_ALL_RISK_OFF"] = {"K4_lift": r["K4_lift"], "fails_as_required": not r["K4"]}
    r = score(relabel(lambda d, s: HVD), episodes, dd)
    plants["PLANT_ALWAYS_HVD"] = {"K3_calm_hvd": r["K3_calm_hvd"], "fails_as_required": not r["K3"]}
    r = score(relabel(lambda d, s: RISK_OFF if s == HVD else s), episodes, dd)
    plants["PLANT_NEVER_HVD"] = {"K2_hvd_hit_rate": r["K2_hvd_hit_rate"], "fails_as_required": not r["K2"]}
    ref = {}
    for s in seeds:
        r = score(labels, *reference(shuffled_path(rows, s), EPISODE_DEPTH))
        ref[str(s)] = {"episodes": r["episodes"], "K1_hit_rate": r["K1_hit_rate"], "K4_lift": r["K4_lift"],
                       "K1": r["K1"], "K4": r["K4"]}
    plants["PLANT_REFERENCE_SHUFFLED"] = {"by_seed": ref,
                                         "fails_as_required": all(not (v["K1"] and v["K4"]) for v in ref.values())}
    rec["plants"] = plants
    rec["real_holds"] = (rec["L_agreement"]["holds"] and rec["scores"]["ALL"]["holds"]
                         and rec["scores"]["HELD-OUT"]["holds"])
    rec["plants_fail"] = all(p["fails_as_required"] for p in plants.values())
    rec["verdict"] = "PASS" if rec["real_holds"] and rec["plants_fail"] else "RED"
    out = GR.write_record(json.dumps(rec, indent=1, default=str) + "\n", OUT_DIR / f"gate_run_acc_{fresh}.json")
    print(json.dumps(rec, indent=1, default=str))
    print(f"{rec['verdict']}: record {out}")
    return 0 if rec["verdict"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
