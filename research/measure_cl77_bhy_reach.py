"""R-CL77-1 step 1, store measurement (grade D): can the ruled phase-end BHY discover anything at
the sweep's real m, and what does each option cost and break?  (F08 / CL-77, session A8, 2026-12-04)

Read-only on the live stores; writes one JSON record (argv[3]). Seeded; no clock in any figure
except the stated timings.

  M1  the sweep's SCREEN looks per phase (`phase_calendar.phase_of`, a calendar quarter), per
      calendar month and in the last 30 days, from `data/trials/kc4_pool.jsonl`; how many carry
      a measured p (`look_ledger.p_from_summary`); BHY's lone-discovery bar and the draws it needs.
  M2  the per-draw cost of `screen_core.calibrated_p` on the judged daily cells' real closes, per
      statistic, and how it splits between the resample and the statistic.
  M3  O2 (sequential stopping, Besag & Clifford 1991): draws spent per NULL look on the same real
      closes with positions independent of returns, stopping at h exceedances or the cap.
  M4  O3 (analytic p for `direction`): the spread of the Pesaran-Timmermann z under the estate's
      own block null on real closes, and the tail error it implies at BHY's bar.

Usage: py -3.14 research/measure_cl77_bhy_reach.py LIVE_ROOT WT_ROOT OUT_JSON [SEED] [CELLS] [PATHS]
"""
import csv
import json
import math
import sys
import time
from collections import Counter
from datetime import date, timedelta
from pathlib import Path

import numpy as np

live, wt, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
SEED = int(sys.argv[4]) if len(sys.argv) > 4 else 77
MAX_CELLS = int(sys.argv[5]) if len(sys.argv) > 5 else 40
PATHS = int(sys.argv[6]) if len(sys.argv) > 6 else 5
sys.path.insert(0, str(wt))
from adaptive_apex.research import look_ledger as LL  # noqa: E402
from adaptive_apex.research import screen_core as SC  # noqa: E402
from adaptive_apex.prospecting.phase_calendar import phase_of  # noqa: E402
from adaptive_apex.governance import gate_report as GR  # noqa: E402

AS_OF = "2026-12-04"
H_STOP = 10          # O2's stopping count, chosen a priori (Besag & Clifford's own examples use h of 10-20)
WARMUP = 60
rec = {"as_of": AS_OF, "seed": SEED, "h_stop": H_STOP}

# ---------------------------------------------------------------- M1
looks, with_p = {}, 0
for ln in open(live / "data/trials/kc4_pool.jsonl", encoding="utf-8"):
    if '"SCREEN-' not in ln:
        continue
    try:
        r = json.loads(ln)
    except Exception:
        continue
    tid = str(r.get("trial_id", ""))
    if not tid.startswith("SCREEN-"):
        continue
    if r.get("event") == "REGISTERED":
        looks.setdefault(tid, str(r.get("date")))
    elif r.get("event") == "RESOLVED" and LL.p_from_summary(r.get("result_summary")) is not None:
        with_p += 1
by_q = Counter(phase_of(d) for d in looks.values())
by_month = Counter(d[:7] for d in looks.values())
cut = (date.fromisoformat(AS_OF) - timedelta(days=30)).isoformat()
last30 = sum(1 for d in looks.values() if d > cut)
q_days = {"2026-Q3": 92, "2026-Q4": 92}
q4_elapsed = (date.fromisoformat(AS_OF) - date(2026, 10, 1)).days + 1
q4_full = round(by_q.get("2026-Q4", 0) * 92 / q4_elapsed)
ms = {"last 30 days": last30, "2026-Q3": by_q.get("2026-Q3", 0),
      "2026-Q4 to date": by_q.get("2026-Q4", 0), "2026-Q4 projected (pro rata)": q4_full,
      "busiest month": max(by_month.values())}
rec["M1"] = {"screen_looks_total": len(looks), "resolutions_carrying_p": with_p,
             "by_quarter": dict(sorted(by_q.items())), "by_month": dict(sorted(by_month.items())),
             "q4_days_elapsed": q4_elapsed,
             "m_and_bar": {k: {"m": v, "c_m": round(LL.harmonic(v), 3) if v else None,
                               "lone_bar": LL.bhy_power_floor(v) if v else None,
                               "draws_needed": LL.draws_needed(v) if v else None}
                           for k, v in ms.items()}}
N_CAP = LL.draws_needed(q4_full)

# ---------------------------------------------------------------- frames
rows = []
seen = set()
for ln in open(live / "data/loop_state/bg_failures.jsonl", encoding="utf-8"):
    try:
        r = json.loads(ln)
    except Exception:
        continue
    if r.get("interval") == "1d" and isinstance(r.get("sample_reading"), dict):
        s = r.get("instrument")
        if s and s not in seen:
            seen.add(s)
            rows.append(s)
rows.sort()


def closes(sym):
    p = live / "data/cache" / (sym.replace(".", "_") + "_daily.csv")
    if not p.exists():
        return None
    o = []
    with open(p, encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            try:
                v = float(row["value"])
            except Exception:
                continue
            if v > 0:
                o.append((row["date"], v))
    return o


def positions(n, rng):
    on, pm = bool(rng.random() < 0.5), []
    for _ in range(n):
        if rng.random() < 1 / 20:
            on = not on
        pm.append(1 if on else -1)
    return pm


def stat_fn(statistic, p):
    if statistic == "direction":
        return lambda rr: SC.direction_statistic(rr, p)

    def f(rr):
        o = SC.on_off(rr, p)
        if not o.sufficient:
            raise SC.ScreenRefused("a side has no sample")
        return o.difference
    return f


def sequential(stat_of, r, seed, h, cap):
    """Besag & Clifford (1991): draw until h exceedances or `cap` draws; same stream as calibrated_p."""
    obs = float(stat_of(r))
    rng = np.random.default_rng(seed)
    ex = 0
    for i in range(1, cap + 1):
        idx = SC.resample_indices(rng, len(r), model=SC.NULL_BLOCK)
        try:
            hit = float(stat_of(r[idx])) >= obs
        except SC.ScreenRefused:
            hit = True
        ex += hit
        if ex >= h:
            return i, h / i
    return cap, (ex + 1) / (cap + 1)


timing = {"direction": [0.0, 0], "on_off_calibrated": [0.0, 0]}
resample_t = [0.0, 0]
seq = {"direction": [], "on_off_calibrated": []}
zsd, asym_low = [], Counter()
refused = Counter()
cells = 0
t_all = time.perf_counter()
for ci, sym in enumerate(rows):
    if cells >= MAX_CELLS:
        break
    s = closes(sym)
    if not s or len(s) < 600:
        refused["short or no cache"] += 1
        continue
    cells += 1
    for k in range(PATHS):
        rng = np.random.default_rng(SEED * 100_003 + ci * 101 + k)
        try:
            fr = SC.dev_frame(s, lambda dev: positions(len(dev), rng), warmup=WARMUP)
        except SC.ScreenRefused as e:
            refused[type(e).__name__] += 1
            continue
        r, p = fr.returns, fr.positions
        try:
            SC.persistence_guard(r, p)
        except SC.ScreenRefused as e:
            refused[type(e).__name__] += 1
            continue
        for stat in ("direction", "on_off_calibrated"):
            f = stat_fn(stat, p)
            seed = SEED * 7919 + ci * 31 + k
            t0 = time.perf_counter()
            try:
                cal = SC.calibrated_p(f, r, seed=seed, draws=999)
            except SC.ScreenRefused as e:
                refused[stat + ": " + type(e).__name__] += 1
                continue
            timing[stat][0] += time.perf_counter() - t0
            timing[stat][1] += 999
            n_used, p_seq = sequential(f, r, seed, H_STOP, N_CAP)
            seq[stat].append((n_used, p_seq, cal.p_value))
            if stat == "direction":
                g = np.random.default_rng(seed + 1)
                zs = []
                for _ in range(999):
                    try:
                        zs.append(SC.direction_statistic(r[SC.resample_indices(g, len(r), model=SC.NULL_BLOCK)], p))
                    except SC.ScreenRefused:
                        pass
                zsd.append(float(np.std(zs)))
                a = SC.normal_upper_tail(SC.direction_statistic(r, p))
                for lv in (1e-2, 1e-3):
                    asym_low[lv] += a <= lv
        g = np.random.default_rng(seed + 2)
        t0 = time.perf_counter()
        for _ in range(999):
            SC.resample_indices(g, len(r), model=SC.NULL_BLOCK)
        resample_t[0] += time.perf_counter() - t0
        resample_t[1] += 999

us = {k: round(1e6 * t / n, 1) for k, (t, n) in timing.items() if n}
rec["M2"] = {"cells": cells, "paths_per_cell": PATHS, "refused": dict(refused),
             "microseconds_per_draw": us,
             "microseconds_per_resample_alone": round(1e6 * resample_t[0] / resample_t[1], 1)}


def summ(v):
    n = np.array([a for a, _, _ in v], dtype=float)
    ps = np.array([b for _, b, _ in v])
    pc = np.array([c for _, _, c in v])
    return {"looks": len(v), "mean_draws": round(float(n.mean()), 1),
            "median_draws": float(np.median(n)), "p90_draws": float(np.percentile(n, 90)),
            "max_draws": int(n.max()), "ran_to_cap": int((n >= N_CAP).sum()),
            "seq_p_le_0.05": int((ps <= 0.05).sum()), "fixed999_p_le_0.05": int((pc <= 0.05).sum()),
            "agree_at_0.05": int(((ps <= 0.05) == (pc <= 0.05)).sum())}


rec["M3"] = {"cap_N": N_CAP, "cap_basis": "draws_needed(2026-Q4 projected m)",
             "by_statistic": {k: summ(v) for k, v in seq.items() if v}}
zsd = np.array(zsd)
bar_q = LL.bhy_power_floor(q4_full)
# the z a lone discovery needs under the analytic normal, and the true tail there under the measured spread
from statistics import NormalDist  # noqa: E402
z_need = NormalDist().inv_cdf(1 - bar_q)
infl = [(1 - NormalDist(0, sd).cdf(z_need)) / bar_q for sd in np.percentile(zsd, [10, 50, 90])]
rec["M4"] = {"looks": int(len(zsd)), "null_z_sd_p10_p50_p90": [round(float(x), 3) for x in np.percentile(zsd, [10, 50, 90])],
             "z_needed_at_quarter_bar": round(z_need, 3), "quarter_bar": bar_q,
             "true_tail_over_nominal_at_bar_p10_p50_p90": [round(float(x), 2) for x in infl],
             "analytic_p_le_0.01": asym_low[1e-2], "analytic_p_le_0.001": asym_low[1e-3]}
rec["seconds"] = round(time.perf_counter() - t_all, 1)
GR.write_record(json.dumps(rec, indent=1), out)
print(json.dumps(rec, indent=1))
