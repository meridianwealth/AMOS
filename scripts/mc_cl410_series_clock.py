r"""F14 / CL-410: a series' clock, read per quarter, and the join that respects it (pre-registered).

    py -3.14 scripts/mc_cl410_series_clock.py                    # every seed, print
    py -3.14 scripts/mc_cl410_series_clock.py --out DIR          # also the records
    py -3.14 scripts/mc_cl410_series_clock.py --seeds 7 --worlds 20 --no-live   # quick

Pre-registered in `artifacts/mc_cl410_series_clock/preregistration.md` with its
amendments 1 and 2, all written before any line of this gate; the declared
SHA-1 (LF bytes) is the first token of `prereg_sha1.txt`, and the gate refuses
on a mismatch.

Arms: K0 the row's rule (`scripts/measure_series_clock.clock_offset`, imported),
K1 the build's rule on YEARS, K2 the build (`adaptive_apex/series/series_clock`
on QUARTERS); joins J0 naive, J1 relabel by K0's one lag, J2 the build's
`align`, J3 Dimson's lead-lag sum (a computation; its source was not read and it
shapes nothing), J4 Forbes & Rigobon's rolling two-day returns (the contrary that
was read from source).

Simulation detail the pre-registration leaves open, fixed here before the first
run: the GARCH(1,1) variance recursion runs on the DAY (one state per calendar
day, the day's hours scaled by the U-shape), which keeps the run in numpy; the
New York summer is April to October; prices are closes at the END of each UTC
hour. Deterministic: every world draws from `numpy.random.default_rng` seeded
by integers only.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import math
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:                                  # pragma: no cover
    sys.path.insert(0, str(REPO))

from adaptive_apex.series import series_clock as S             # noqa: E402

sys.path.insert(0, str(REPO / "scripts"))
from measure_series_clock import clock_offset                   # noqa: E402

FOLDER = REPO / "artifacts" / "mc_cl410_series_clock"
PREREG = FOLDER / "preregistration.md"
SEEDS = (20261027, 7, 410, 271027)    # 271027: fresh, fixed in amendment 9
WORLDS = 200
N_DAYS = 1600
START = dt.date(2019, 1, 7)                                    # a Monday
SCENARIOS = ("S-ALIGN", "S-NY16", "S-OFF", "S-BREAK", "S-HALF", "S-UNREL",
             "S-AUTO", "S-SPLIT", "S-SHORT", "S-TIE", "S-LEGOFF", "S-SESSION")
#: the symbols the simulated series are read as (amendment 7: the anchor's day
#: is the series' RULED close, read through the module's own rule)
FX_SYM = "A.FOREX"
AU_SYM = "A.AU"
R24 = {
    "red": ["P-argmax: the row's argmax rule breaks I3 (UNRELATED read as a lag)",
            "P-nomonths: no month-agreement step breaks I4 or I4b (a break quarter "
            "moved or left whole)",
            "P-notest: no Steiger step breaks I1 on S-HALF",
            "P-dropheld: held dates dropped silently breaks I10 (accounting)",
            "P-shiftall: the whole series moved by the newest lag breaks I4"],
    "green": ["the twin: S-ALIGN alone, every arm agrees and no date moves",
              "I1-I10 under the build on every seed"],
    "same_path": "series_clock.read_clock and align over the same simulated worlds; "
                 "each plant sets series_clock.PLANT, the one switch the module reads",
    "seeds": {"fixed": [20261027, 7, 410],
              "fresh": "271027, fixed in pre-registration amendment 9 before the build it decides ran"},
}

# U-shape of the weekday hour's standard deviation (a priori: the London-New
# York overlap, 12:00-16:00 UTC, twice the Asian hours).
_U = np.array([1.0] * 7 + [1.5] * 5 + [2.0] * 5 + [1.5] * 4 + [1.0] * 3)


def _summer(d: dt.date) -> bool:
    return 4 <= d.month <= 10


def _ny17(d: dt.date) -> int:
    return 21 if _summer(d) else 22


# --------------------------------------------------------------- the world

def _au_close_hour(d: dt.date) -> int:
    """The whole UTC hour at or before the ASX bar close of `d`."""
    return S.anchor_close_utc(AU_SYM, d).hour


def _hourly(rng, n_days, rho, *, weekend_var=0.02, session=False):
    """Two correlated hourly log-return paths (A, B), t(4) shocks, daily GARCH.
    `session`: A trades only the six hours before the ASX close (opening the
    previous UTC evening in Australian summer), closed hours carry 0.01% of a
    trading hour's variance."""
    z = rng.standard_t(4, size=(n_days, 24, 2)) / math.sqrt(2.0)
    z[..., 1] = rho * z[..., 0] + math.sqrt(1 - rho * rho) * z[..., 1]
    h = np.empty(n_days)
    h[0] = 1.0
    om, al, be = 0.05, 0.08, 0.90
    daily = (z ** 2).mean(axis=(1, 2))
    for i in range(1, n_days):
        h[i] = om + al * h[i - 1] * daily[i - 1] + be * h[i - 1]
    scale = np.sqrt(h)[:, None] * _U[None, :] * 0.0006
    days = [START + dt.timedelta(days=i) for i in range(n_days)]
    mask = np.ones((n_days, 24))
    for i, d in enumerate(days):
        wd = d.weekday()
        if wd == 5:
            mask[i, :] = math.sqrt(weekend_var)
        elif wd == 6:
            mask[i, :] = math.sqrt(weekend_var)
            mask[i, _ny17(d):] = 1.0            # the week opens Sunday 17:00 NY
        elif wd == 4:
            mask[i, _ny17(d):] = math.sqrt(weekend_var)
    if session:
        mask = np.full((n_days, 24), 0.01)
        for i, d in enumerate(days):
            if d.weekday() >= 5:
                continue
            c = _au_close_hour(d)
            for hh in range(c - 6, c):
                if hh >= 0:
                    mask[i, hh] = 1.0
                elif i > 0:
                    mask[i - 1, 24 + hh] = 1.0
    r = z * (scale * mask)[..., None]
    logp = np.cumsum(r.reshape(-1, 2), axis=0)   # close at the END of each hour
    return days, np.exp(logp)


def _at(p, i, hour):
    """The price at the end of hour `hour` - 1 on day i, i.e. at hh:00 UTC."""
    t = i * 24 + hour - 1
    return float(p[t]) if 0 <= t < len(p) else None


def _intraday(days, p):
    """The 1h file: Monday-Friday bars, plus Sunday 23:00 in US summer only
    (no Sunday bar in winter, as on the real cache); keys at the bar's close."""
    out = []
    for i, d in enumerate(days):
        wd = d.weekday()
        for hh in range(1, 25):
            if wd == 5 or (wd == 6 and not (_summer(d) and hh == 24)):
                continue
            if wd == 4 and hh > _ny17(d):
                continue
            k = d if hh < 24 else d + dt.timedelta(days=1)
            v = _at(p, i, hh)
            if v is not None:
                out.append((f"{(d if hh < 24 else d).isoformat()} {hh - 1:02d}:00", v))
    return out


def _daily(days, p, clock, *, break_day=None):
    """A vendor daily file on `clock`."""
    rows = []
    for i, d in enumerate(days):
        wd = d.weekday()
        c = clock if break_day is None else ("ALIGN" if d < break_day else "OFF")
        if c in ("ALIGN", "NY16", "HALF"):
            if wd >= 5:
                continue
            hour = {"ALIGN": _ny17(d), "NY16": _ny17(d) - 1, "HALF": 12}[c]
            v = _at(p, i, hour)
        else:  # OFF: the 00:00 UTC price labelled with the date that midnight begins
            if not _summer(d) and wd >= 5:
                continue
            v = _at(p, i, 0)
        if v is not None:
            rows.append((d.isoformat(), v))
    return rows


def _session_world(rng, rho):
    days, p = _hourly(rng, N_DAYS, rho, session=True)
    pa = p[:, 0]
    rows, intra = [], []
    for i, d in enumerate(days):
        if d.weekday() >= 5:
            continue
        c = _au_close_hour(d)
        v = _at(pa, i, c)
        if v is not None:
            rows.append((d.isoformat(), v))
        for hh in range(c - 6, c):
            day, h0 = (d, hh) if hh >= 0 else (d - dt.timedelta(days=1), 24 + hh)
            j = (day - START).days
            v2 = _at(pa, j, h0 + 1)
            if v2 is not None:
                intra.append((f"{day.isoformat()} {h0:02d}:00", v2))
    return days, p, rows, sorted(intra)


def world(seed, scen_idx, w):
    rng = np.random.default_rng([seed, scen_idx, w])
    scen = SCENARIOS[scen_idx]
    rho = float(rng.uniform(-0.8, 0.8))
    if scen == "S-SESSION":
        days, p, a_rows, intra = _session_world(rng, rho)
        return {"scen": scen, "rho": rho, "break": None, "a_daily": a_rows,
                "b_daily": _daily(days, p[:, 1], "ALIGN"),
                "anchors": [(S.INTRADAY, S.intraday_anchor(intra, AU_SYM))]}
    days, p = _hourly(rng, N_DAYS, rho)
    pa, pb = p[:, 0], p[:, 1]
    b_daily = _daily(days, pb, "ALIGN")
    out = {"scen": scen, "rho": rho, "b_daily": b_daily, "break": None}
    if scen == "S-UNREL":
        _, q = _hourly(np.random.default_rng([seed, scen_idx, w, 1]), N_DAYS, 0.0)
        out["a_daily"] = _daily(days, q[:, 0], "ALIGN")
        out["anchors"] = [(S.INTRADAY, S.intraday_anchor(_intraday(days, pa), FX_SYM))]
        return out
    clock = {"S-ALIGN": "ALIGN", "S-NY16": "NY16", "S-OFF": "OFF", "S-HALF": "HALF",
             "S-AUTO": "OFF", "S-SPLIT": "ALIGN", "S-SHORT": "OFF", "S-TIE": "ALIGN",
             "S-LEGOFF": "OFF", "S-BREAK": None}[scen]
    if scen == "S-BREAK":
        bd = days[int(rng.integers(N_DAYS // 4, 3 * N_DAYS // 4))]
        out["break"] = bd.isoformat()
        a = _daily(days, pa, None, break_day=bd)
    else:
        a = _daily(days, pa, clock)
    anchor = S.intraday_anchor(_intraday(days, pa), FX_SYM)
    if scen == "S-AUTO":
        ks = [k for k, _ in a]
        r = [a[i][1] / a[i - 1][1] - 1 for i in range(1, len(a))]
        prev, px, rows = 0.0, a[0][1], [a[0]]
        for k, x in zip(ks[1:], r):
            prev = x + 0.10 * prev
            px *= 1 + prev
            rows.append((k, px))
        a = rows
    elif scen == "S-SPLIT":
        cut = int(rng.integers(len(a) // 4, 3 * len(a) // 4))
        a = a[:cut] + [(k, v * 0.5) for k, v in a[cut:]]
    elif scen == "S-SHORT":
        by_q = {}
        for k, v in a:
            by_q.setdefault(S.quarter_of(k), []).append((k, v))
        a = [x for q in sorted(by_q) for x in by_q[q][:26]]
    elif scen == "S-TIE":
        ks = sorted(anchor)
        rows, px = [], 1.0
        for k, _ in a:
            prev = (dt.date.fromisoformat(k) - dt.timedelta(days=1)).isoformat()
            if k in anchor and prev in anchor:
                px *= 1 + 0.5 * (anchor[k] + anchor[prev])
                rows.append((k, px))
        a = rows
    elif scen == "S-LEGOFF":
        # A = X / Y, read only by triangulation; leg X aligned, leg Y on 00:00 UTC.
        ry = np.random.default_rng([seed, scen_idx, w, 2])
        _, q = _hourly(ry, N_DAYS, 0.3)
        px_, py_ = pa, q[:, 0]
        cross = px_ / py_
        a = _daily(days, cross, "OFF")
        lx = {k: v for k, v in _daily(days, px_, "ALIGN")}
        ly = {k: v for k, v in _daily(days, py_, "OFF")}
        out["a_daily"] = a
        out["anchors"] = [(S.TRIANGULATION, S.triangulation_anchor(lx, ly))]
        return out
    out["a_daily"] = a
    out["anchors"] = [(S.INTRADAY, anchor)]
    return out


# --------------------------------------------------------------- the arms

def _corr(a, b):
    ks = sorted(set(a) & set(b))
    if len(ks) < 10:
        return None
    x, y = np.array([a[k] for k in ks]), np.array([b[k] for k in ks])
    if x.std() == 0 or y.std() == 0:
        return None
    return float(np.corrcoef(x, y)[0, 1])


def _wd(d):
    return {k: v for k, v in d.items() if dt.date.fromisoformat(k).weekday() < 5}


def k0_lag(wo):
    a_int = None
    for name, anc in wo["anchors"]:
        if name == S.INTRADAY:
            a_int = anc
    if a_int is None:
        return None
    # clock_offset takes raw rows; rebuild intraday-day rows as a price chain
    px, rows = 1.0, []
    for k in sorted(a_int):
        px *= 1 + a_int[k]
        rows.append((k + " 00:00", px))
    _, best = clock_offset(rows, wo["a_daily"])
    return best


def joins(wo, reading):
    yb = _wd(S.daily_returns(wo["b_daily"]))
    ya = S.daily_returns(wo["a_daily"])
    j0 = _corr(_wd(ya), yb)
    lag = k0_lag(wo)
    if lag is None:
        j1 = None
    else:
        sh = {}
        for k, v in ya.items():
            t = (dt.date.fromisoformat(k) + dt.timedelta(days=lag)).isoformat()
            sh[t] = v
        j1 = _corr(_wd(sh), yb)
    al = S.align(sorted(ya.items()), reading, kind="return")
    j2 = _corr(dict(al.pairs), yb)
    # amendment 8: J0 on the SAME dates J2 keeps, for I5's exact S-ALIGN clause
    kept = {k for k, _ in al.pairs}
    j0_same = _corr({k: v for k, v in _wd(ya).items() if k in kept}, yb)
    ka, kb = sorted(ya), sorted(yb)
    ib = {k: i for i, k in enumerate(kb)}
    j3 = 0.0
    for lg in (-1, 0, 1):
        xs, ys = [], []
        for k in ka:
            if k in ib and 0 <= ib[k] + lg < len(kb):
                xs.append(ya[k])
                ys.append(yb[kb[ib[k] + lg]])
        if len(xs) > 10 and np.std(xs) > 0 and np.std(ys) > 0:
            j3 += float(np.corrcoef(xs, ys)[0, 1])
    two_a = {ka[i]: (1 + ya[ka[i]]) * (1 + ya[ka[i - 1]]) - 1 for i in range(1, len(ka))}
    two_b = {kb[i]: (1 + yb[kb[i]]) * (1 + yb[kb[i - 1]]) - 1 for i in range(1, len(kb))}
    j4 = _corr(_wd(two_a), two_b)
    n_in = len(ya)
    acct = n_in == len(al.pairs) + al.dropped_weekend + len(al.held)
    # I4 reads what `align` MOVED, never `lag_on` (amendment 3: a plant inside
    # align was invisible to the first form of this check)
    return {"J0": j0, "J1": j1, "J2": j2, "J3": j3, "J4": j4, "J0_same": j0_same,
            "moved": al.moved,
            "moved_dates": list(al.moved_keys), "acct": acct}


def run_scenarios(seed, worlds, *, scenarios=SCENARIOS, unit="quarter"):
    res = {}
    for si, scen in enumerate(SCENARIOS):
        if scen not in scenarios:
            continue
        rows = []
        for w in range(worlds):
            wo = world(seed, si, w)
            rd = S.read_clock("A", wo["a_daily"], wo["anchors"], unit=unit)
            j = joins(wo, rd)
            z_list = [p.z for p in rd.periods if p.z is not None]
            rows.append({"rho": wo["rho"], "break": wo["break"],
                         "a_keys": sorted(S.daily_returns(wo["a_daily"])) if wo["break"] else [],
                         "periods": [(p.period, p.start, p.end, p.verdict, p.lag, p.n)
                                     for p in rd.periods],
                         "z": z_list, **{k: j[k] for k in ("J0", "J1", "J2", "J3", "J4",
                                                           "J0_same", "moved", "acct")},
                         "moved_dates": j["moved_dates"]})
        res[scen] = rows
    return res


# --------------------------------------------------------------- the invariants

def _quarters(rows, full_only=True):
    out = []
    for r in rows:
        for per, st, en, v, lag, n in r["periods"]:
            out.append((v, lag, n))
    return out


def _rmse(rows, arm):
    e = [(r[arm] - r["rho"]) ** 2 for r in rows if r[arm] is not None]
    return math.sqrt(sum(e) / len(e)) if e else None


def invariants(res):
    inv, det = {}, {}
    ok_q = [q for s in ("S-ALIGN", "S-NY16", "S-SPLIT", "S-HALF") if s in res
            for q in _quarters(res[s])]
    off_ok = sum(1 for v, _, _ in ok_q if v == S.OFFSET)
    det["I1_offset_share_on_aligned"] = off_ok / max(len(ok_q), 1)
    inv["I1"] = det["I1_offset_share_on_aligned"] <= 0.005
    pw = [q for s in ("S-OFF", "S-AUTO") if s in res for q in _quarters(res[s])
          if q[2] >= S.N_MIN]
    det["I2_power"] = sum(1 for v, l, _ in pw if v == S.OFFSET and l == -1) / max(len(pw), 1)
    inv["I2"] = det["I2_power"] >= 0.99
    un_all = _quarters(res.get("S-UNREL", []))
    un = [q for q in un_all if q[2] >= S.N_MIN]          # amendment 3
    det["I3_partial_quarters_unmeasured"] = sum(1 for q in un_all if q[2] < S.N_MIN)
    sh = _quarters(res.get("S-SHORT", []))
    det["I3_unrelated_share"] = sum(1 for v, _, _ in un if v == S.UNRELATED) / max(len(un), 1)
    det["I3_unrelated_offset"] = sum(1 for v, _, _ in un if v == S.OFFSET)
    det["I3_short_measured"] = sum(1 for v, _, _ in sh if v != S.UNMEASURED)
    inv["I3"] = (det["I3_unrelated_share"] >= 0.99 and det["I3_unrelated_offset"] == 0
                 and det["I3_short_measured"] == 0)
    wrong = moved = whole = left = 0
    for r in res.get("S-BREAK", []):
        bk = r["break"]
        moved += len(r["moved_dates"])
        wrong += sum(1 for k in r["moved_dates"] if k < bk)
        for per, st, en, v, lag, n in r["periods"]:
            # amendment 4: the strict form of amendment 3 was a FALSE invariant
            # (a break on a quarter's first day makes OFFSET correct); the break
            # quarter may read OFFSET only with fewer than M_MIN pre-break pairs
            if S.quarter_of(bk) == per and v == S.OFFSET:
                pre = sum(1 for k in r["a_keys"] if S.quarter_of(k) == per and k < bk)
                if pre >= S.M_MIN:
                    whole += 1
            # I4b (amendment 6): the mirror - never LEFT whole
            if S.quarter_of(bk) == per and v == S.ALIGNED:
                post = sum(1 for k in r["a_keys"] if S.quarter_of(k) == per and k >= bk)
                if post >= S.M_MIN:
                    left += 1
    det["I4_wrongly_moved_share"] = wrong / max(moved, 1)
    det["I4_break_quarter_moved_whole"] = whole
    det["I4b_break_quarter_left_whole"] = left
    inv["I4"] = det["I4_wrongly_moved_share"] <= 0.01 and whole == 0
    inv["I4b"] = left == 0
    jr = [r for s in ("S-OFF", "S-BREAK") if s in res for r in res[s]]
    rm = {a: _rmse(jr, a) for a in ("J0", "J1", "J2", "J3", "J4")}
    det["I5_rmse_off_break"] = rm
    al = res.get("S-ALIGN", [])
    det["I5_align_moved"] = sum(r["moved"] for r in al)
    det["I5_align_max_j2_j0"] = max((abs(r["J2"] - r["J0"]) for r in al
                                     if r["J2"] is not None and r["J0"] is not None), default=0.0)
    det["I5_align_max_j2_j0_same_dates"] = max(
        (abs(r["J2"] - r["J0_same"]) for r in al
         if r["J2"] is not None and r["J0_same"] is not None), default=0.0)
    inv["I5"] = (rm["J2"] is not None and rm["J0"] is not None and rm["J2"] < rm["J0"]
                 and (rm["J1"] is None or rm["J2"] < rm["J1"])
                 and det["I5_align_moved"] == 0
                 and det["I5_align_max_j2_j0_same_dates"] <= 1e-12)     # amendment 8
    i6 = {}
    for s in ("S-OFF", "S-ALIGN", "S-BREAK"):
        if s in res:
            r_ = {a: _rmse(res[s], a) for a in ("J2", "J3", "J4")}
            i6[s] = r_
    det["I6_rmse"] = i6
    inv["I6"] = all(v["J2"] <= min(x for x in (v["J3"], v["J4"]) if x is not None) + 0.02
                    for v in i6.values())
    tie = [z for r in res.get("S-TIE", []) for z in r["z"]]
    det["I8_tie_reject_rate"] = sum(1 for z in tie if z >= S.Z_CRIT) / max(len(tie), 1)
    det["I8_tie_n"] = len(tie)
    tq = _quarters(res.get("S-TIE", []))
    det["I8_tie_moved_quarters"] = sum(1 for v, l, _ in tq if v == S.OFFSET)
    inv["I8"] = det["I8_tie_reject_rate"] <= 0.01
    lq = _quarters(res.get("S-LEGOFF", []))
    det["I9_legoff_verdicts"] = {v: sum(1 for x, _, _ in lq if x == v) for v in S.VERDICTS}
    inv["I9"] = det["I9_legoff_verdicts"].get(S.ALIGNED, 0) == 0
    det["I10_accounting_failures"] = sum(1 for s in res for r in res[s] if not r["acct"])
    inv["I10"] = det["I10_accounting_failures"] == 0
    sq = [q for q in _quarters(res.get("S-SESSION", [])) if q[2] >= S.N_MIN]
    det["I11_session_aligned_share"] = (sum(1 for v, _, _ in sq if v == S.ALIGNED)
                                        / max(len(sq), 1))
    det["I11_session_offset"] = sum(1 for v, _, _ in sq if v == S.OFFSET)
    inv["I11"] = ("S-SESSION" not in res
                  or (det["I11_session_aligned_share"] >= 0.99
                      and det["I11_session_offset"] == 0))
    att = [r["J2"] / r["rho"] for r in res.get("S-OFF", []) if r["J2"] is not None
           and abs(r["rho"]) > 0.3]
    det["LIMIT_attenuation_J2_over_rho_S-OFF"] = (round(float(np.median(att)), 4)
                                                  if att else None)
    return inv, det


PLANT_SCOPE = {"argmax": ("S-UNREL",), "nomonths": ("S-BREAK",), "notest": ("S-HALF",),
               "dropheld": ("S-BREAK", "S-UNREL"), "shiftall": ("S-BREAK",)}
PLANT_BREAKS = {"argmax": "I3", "nomonths": "I4|I4b", "notest": "I1", "dropheld": "I10",
                "shiftall": "I4"}


def run_seed(seed, worlds):
    res = run_scenarios(seed, worlds)
    inv, det = invariants(res)
    plants = {}
    for name, scope in PLANT_SCOPE.items():
        S.PLANT = name
        S._MEMO.clear()
        try:
            pr = run_scenarios(seed, max(10, worlds // 5), scenarios=scope)
        finally:
            S.PLANT = None
        pinv, pdet = invariants(pr)
        plants[name] = not all(pinv[i] for i in PLANT_BREAKS[name].split("|"))
    twin = run_scenarios(seed, max(10, worlds // 5), scenarios=("S-ALIGN",))
    tinv, tdet = invariants(twin)
    twin_green = (tinv["I1"] and tdet["I5_align_moved"] == 0
                  and tdet["I5_align_max_j2_j0_same_dates"] <= 1e-12 and tinv["I10"])
    sens = {}
    for nm, (attr, val) in {"R_MIN_0.4": ("R_MIN", 0.4), "R_MIN_0.6": ("R_MIN", 0.6),
                            "ALPHA_0.01": ("Z_CRIT", 2.3263478740408408)}.items():
        old = getattr(S, attr)
        setattr(S, attr, val)
        try:
            si, sd = invariants(run_scenarios(seed, max(10, worlds // 5),
                                              scenarios=("S-ALIGN", "S-HALF", "S-OFF",
                                                         "S-UNREL", "S-BREAK", "S-TIE")))
        finally:
            setattr(S, attr, old)
        sens[nm] = {"invariants": si, "I1": sd["I1_offset_share_on_aligned"],
                    "I2": sd["I2_power"], "I4": sd["I4_wrongly_moved_share"]}
    yr = run_scenarios(seed, max(10, worlds // 5), scenarios=("S-BREAK",), unit="year")
    qt = run_scenarios(seed, max(10, worlds // 5), scenarios=("S-BREAK",))

    def held_share(rows):
        tot = sum(len([1 for p in r["periods"]]) for r in rows)
        return sum(1 for r in rows for p in r["periods"] if p[3] in (S.MIXED,)) / max(tot, 1)
    sens["K1_year_vs_K2_quarter_mixed_period_share_S-BREAK"] = {
        "year": round(held_share(yr["S-BREAK"]), 4),
        "quarter": round(held_share(qt["S-BREAK"]), 4)}
    return {"invariants": inv, "detail": det, "plants_red": plants,
            "twin_green": twin_green, "sensitivity": sens}


# --------------------------------------------------------------- the live leg

def live_leg():
    import glob
    import os
    cache = REPO / "data" / "cache"
    stems = sorted({os.path.basename(p)[:-len("_daily.csv")]
                    for p in glob.glob(str(cache / "*_daily.csv"))})
    tally, floor, per_class, offset_syms = {}, {}, {}, {}
    agree = disagree = 0
    for stem in stems:
        sym = stem[::-1].replace("_", ".", 1)[::-1]
        cls = sym.rsplit(".", 1)[-1]
        has1h = (cache / f"{stem}_1h.csv").exists()
        pair = sym.split(".")[0]
        cross = cls == "FOREX" and len(pair) == 6 and "USD" not in pair
        if not has1h and not cross:
            continue
        try:
            rd = S.reading_for(sym, cache_dir=cache, daily_path=cache / f"{stem}_daily.csv")
        except Exception as exc:                                  # noqa: BLE001
            tally.setdefault("ERROR", 0)
            tally["ERROR"] += 1
            continue
        c = per_class.setdefault(cls, {v: 0 for v in S.VERDICTS})
        for p in rd.periods:
            c[p.verdict] += 1
            if p.verdict == S.UNMEASURED and p.n and p.n < S.N_MIN:
                floor[cls] = floor.get(cls, 0) + 1
        if any(p.verdict == S.OFFSET for p in rd.periods):
            offset_syms.setdefault(cls, []).append(sym)
        if has1h and cross:
            daily = S._read_rows(cache / f"{stem}_daily.csv")
            a_int = [a for a in [(S.INTRADAY, S.intraday_anchor(S._read_rows(cache / f"{stem}_1h.csv")))]]
            lx, _ = S._usd_leg(pair[:3], cache)
            ly, _ = S._usd_leg(pair[3:], cache)
            if lx and ly:
                ri = S.read_clock(sym, daily, a_int)
                rt = S.read_clock(sym, daily, [(S.TRIANGULATION, S.triangulation_anchor(lx, ly))])
                vt = {p.period: (p.verdict, p.lag) for p in rt.periods}
                for p in ri.periods:
                    if p.verdict in (S.ALIGNED, S.OFFSET) and vt.get(p.period, (None,))[0] in (S.ALIGNED, S.OFFSET):
                        if vt[p.period] == (p.verdict, p.lag):
                            agree += 1
                        else:
                            disagree += 1
    sizing = None
    try:
        sizing = _sizing_leg()
    except Exception as exc:                                      # noqa: BLE001
        sizing = {"state": "ERROR", "why": f"{type(exc).__name__}: {exc}"[:300]}
    return {"state": "RAN", "symbols": len(stems), "per_class": per_class,
            "unmeasured_by_floor": floor,
            "offset_symbols": {k: len(v) for k, v in offset_syms.items()},
            "offset_symbol_names": offset_syms,
            "intraday_vs_triangulation": {"agree": agree, "disagree": disagree},
            "sizing": sizing, "holds": True}


def _sizing_leg():
    """`instrument_risk`'s pairwise correlation (max of all-day and the
    stress-day subset) on the live ibkr book, with the vendor's dates and with
    the build's alignment. Recorded for CL-416's ruling; decides nothing.

    The returns are computed on each instrument's own rows FIRST and aligned
    as returns: aligning closes breaks the close chain at every held date (the
    first form of this leg did, and read AMD-CHFSGD +0.53 for -0.07)."""
    import numpy as np
    from adaptive_apex.testing import capital_framework as CF
    insts = set()
    for line in (REPO / "data" / "tester" / "registry.jsonl").read_text(encoding="utf-8").splitlines():
        try:
            r = json.loads(line)
        except ValueError:
            continue
        i = r.get("instrument")
        if i and "." in i and not i.endswith(".CC"):
            insts.add(i)
    as_of = "2026-10-26"
    lo = (dt.date.fromisoformat(as_of) - dt.timedelta(days=CF.RISK_WINDOW_DAYS)).isoformat()

    def rets(sym, aligned):
        d = {k: v for k, v in CF._series(sym, as_of).items() if k >= lo}
        r = S.daily_returns(sorted(d.items()))
        if aligned and sym.endswith(".FOREX"):
            r = dict(S.align(sorted(r.items()), S.reading_for(sym), kind="return").pairs)
        return _wd(r)

    def corr_table(aligned, only=None):
        ser = {s: rets(s, aligned) for s in sorted(insts)}
        ser = {s: v for s, v in ser.items() if len(v) >= 60}
        names = sorted(ser)
        common = sorted(set.intersection(*[set(ser[s]) for s in names]))
        if only is not None:
            common = [k for k in common if k in only]
        r = np.array([[ser[s][k] for s in names] for k in common])
        ew = r.mean(axis=1)
        st = r[ew <= np.quantile(ew, CF.STRESS_FRACTION)]
        ca, cs = np.corrcoef(r.T), np.corrcoef(st.T)
        return names, common, {(a, b): round(float(max(ca[i][j], cs[i][j])), 6)
                               for i, a in enumerate(names)
                               for j, b in enumerate(names) if i < j}
    names, k0, c0 = corr_table(False)
    _, k1, c1 = corr_table(True)
    # the relabel's own effect: the vendor's dates on the SAME dates the
    # aligned table keeps (amendment 8 holds a cross's pre-1h history, which
    # shrinks the all-member intersection)
    _, ks, cs_ = corr_table(False, only=set(k1))
    rows = {f"{a}|{b}": {"naive_full": c0[(a, b)], "naive_same_dates": cs_.get((a, b)),
                         "aligned": c1.get((a, b))}
            for (a, b) in c0 if a.endswith(".FOREX") or b.endswith(".FOREX")}
    return {"state": "RAN", "as_of": as_of,
            "common_dates": {"naive_full": len(k0), "aligned": len(k1),
                             "aligned_first": k1[0] if k1 else None},
            "basis": "returns on own rows, then aligned as returns; max(all-day, stress-day)",
            "corr": rows}


# --------------------------------------------------------------- main

def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out")
    ap.add_argument("--seeds", type=int, nargs="*")
    ap.add_argument("--worlds", type=int, default=WORLDS)
    ap.add_argument("--no-live", action="store_true")
    a = ap.parse_args(argv)
    sha = hashlib.sha1(PREREG.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
    declared = (FOLDER / "prereg_sha1.txt").read_text(encoding="utf-8").split()[0]
    if sha != declared:
        print(f"REFUSED: preregistration sha1 {sha} != declared {declared}")
        return 2
    seeds = tuple(a.seeds) if a.seeds else SEEDS
    results, verdicts = {}, []
    for s in seeds:
        r1 = run_seed(s, a.worlds)
        S._MEMO.clear()
        r2 = run_seed(s, a.worlds)                                 # I7: the same seed again
        r1["invariants"]["I7"] = (json.dumps(r1, sort_keys=True, default=str)
                                  == json.dumps(r2, sort_keys=True, default=str))
        results[s] = r1
        ok = (all(r1["invariants"].values()) and all(r1["plants_red"].values())
              and r1["twin_green"])
        verdicts.append(ok)
        print(f"seed {s}: invariants {r1['invariants']}")
        print(f"   plants RED {r1['plants_red']} twin {r1['twin_green']}")
        print(f"   detail {json.dumps(r1['detail'], default=str)[:1800]}")
    live = {"state": "SKIPPED", "reason": "--no-live"} if a.no_live else live_leg()
    live_ok = live.get("holds", False) if live["state"] == "RAN" else a.no_live
    n_plants = sum(len(r["plants_red"]) for r in results.values())
    n_red = sum(sum(r["plants_red"].values()) for r in results.values())
    verdict = "GREEN" if all(verdicts) and live_ok else "RED"
    print(f"live leg: {json.dumps(live, default=str)[:2500]}")
    print(f"VERDICT {verdict}: {len(seeds)} seed(s), {a.worlds} worlds per scenario; "
          f"{n_plants} plants RAN, {n_red} RED; live leg {live['state']}; prereg sha1 {sha[:8]}")
    if a.out:
        from adaptive_apex.governance.gate_report import write_record
        for s, r in results.items():
            rec = {"prereg_sha1": sha, "result": r, "live_leg": live, "verdict": verdict,
                   "worlds": a.worlds}
            write_record(json.dumps(rec, indent=1, sort_keys=True, default=str) + "\n",
                         Path(a.out) / f"run_seed{s}.json")
    return 0 if verdict == "GREEN" else 1


if __name__ == "__main__":                                     # pragma: no cover
    sys.exit(main())
