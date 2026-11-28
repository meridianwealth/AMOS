"""CL-473 gate — the swing-horizon families, their trend filter, their scope,
and the admission decision (F04-SHAPE-MAP-COVERAGE, session prod-c5, 2026-11-02).

THE GAP (R3). The creation loop's menu runs every family at its published anchor
speed or slower. On daily bars no cell has tested a 1-to-10-day holding horizon,
no rule carries a trend filter, and the published fast-default swing families are
absent (CL-473). This gate checks the family admitted to close that gap
(Connors & Alvarez's RSI(2)), and that every refused candidate stays out.

Invariants, each on the SHIPPED code (`scripts/run_specifications.py`,
`adaptive_apex/research/family_scope.py`, `adaptive_apex/research/theme_variants.py`,
`scripts/loop_background.py`):

  I1  CAUSAL: each new rule's position at bar i is unchanged when every bar after i
      is replaced. Checked at EVERY decision bar of four real series.
  I2  PUBLISHED FORM: each rule matches an independent reference implementation of
      the published rule on real series, bar for bar. That covers Wilder's RSI(2),
      not a simple average, and the SMA(200) filter on its own arm.
  I3  THE HORIZON: on real daily series each candidate's mean hold is 1 to 10 bars,
      the class the gap names, while every existing reversal candidate holds
      longer.
  I4  SCOPE: daily only, and an equity only. Crypto, FX and an intraday bar are
      refused with the reason.
  I5  THE PLAN: the theme plan runs both families on a daily equity cell by a dated
      admission naming what it tests, the cap stays the ruled 8, and every refused
      candidate (IBS, Turtle Soup, TD Setup 9, cumulative RSI(2), %b) is absent from
      the loop's EFFECTS.
  I6  ADMISSION (pre-registered; the admitted count amended to ONE on the same
      day by `preregistration_amendment.md`, because addendum 533 R2 refused
      Double 7s after the decision run; the I6 numbers were not the cause; `artifacts/cl473_swing_families_2026-11-02/
      preregistration.md`): the family false pass at k_new = 2 has an upper 95% bound
      <= 0.05 under the counting door (D-473). The uncounted twin's FWER is
      REPORTED beside it, never gated. Its pre-registered expectation (more than
      2 se above the counted door) held on both fixed seeds. The margin on seed 41
      was 0.0006, a fresh-seed coin. And a twin that misses two variants stays under
      0.05, so the ruled bar cannot detect it; that was found by running it.
  I7  DETERMINISM: two runs give one digest.

Plants (each must read RED):
  --plant leak      the RSI(2) rule reads the NEXT bar's close (I1)
  --plant cutler    RSI(2) on simple averages, not Wilder's smoothing (I2)
  --plant nofilter  the trend arm ignores its SMA(200) (I2)
  --plant wide      scope admits every class and interval (I4)
  --plant nodoor    the bar is a single look's one-sided 5%, no cross-rule count (I6)
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import sys
import zlib

import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

R24 = {
    "red": [
        "--plant leak: an RSI(2) rule reading the next bar moves a past position (I1)",
        "--plant cutler: RSI(2) on simple averages disagrees with Wilder's form (I2)",
        "--plant nofilter: a trend arm that ignores SMA(200) disagrees with the reference (I2)",
        "--plant wide: a scope that admits crypto, FX and intraday breaks I4",
        "--plant nodoor: a single-look 5% bar with no cross-rule count breaks the 0.05 bound (I6)",
    ],
    "green": [
        "I1-I7 the shipped rules, scope and plan on the same cached series and seeds",
    ],
    "same_path": ("each plant swaps exactly one shipped function for its defective "
                  "twin on the same series and world; everything else is shared"),
    "seeds": {"fixed": [20261102, 41], "fresh": "the run day's ordinal"},
}

OUT = os.path.join(REPO, "artifacts", "cl473_swing_families_2026-11-02")
NEW = ("rsi2_trend",)
#: Built, measured and refused: Double 7s by addendum 533 R2 (breadth +0.182
#: against the ruled 0.5); the rest by the research (R-CL473-1 / -2).
REFUSED = ("double_seven", "ibs", "turtle_soup", "td_setup", "cum_rsi2", "pct_b")
SERIES = ("SPY.US", "AAPL.US", "XOM.US", "EFA.US")
REVERSION_ANCHORS = ("rsi_reversion", "stretch_reversion", "stoch_rsi")


def _stem(sym):
    return sym.replace(".", "_")


def _series(sym, last=3000):
    from adaptive_apex.research.family_scope import read_closes
    s = read_closes(os.path.join(REPO, "data", "cache", f"{_stem(sym)}_daily.csv"))
    return s[-last:]


def _positions(fn, s, p, upto=None):
    import scripts.run_specifications as rs
    pos, out = 0, []
    for i in range(rs.WARMUP, len(s) if upto is None else upto):
        pos = fn(s, i, p, pos)
        out.append(1 if pos else 0)
    return out


# ------------------------------------------------------------- reference forms
def _ref_wilder(s, i, n, cutler=False):
    """Wilder's RSI from the FIRST bar (no truncation): the reference."""
    if i < n:
        return None
    if cutler:
        g = sum(max(s[j][1] - s[j - 1][1], 0) for j in range(i - n + 1, i + 1)) / n
        l_ = sum(max(s[j - 1][1] - s[j][1], 0) for j in range(i - n + 1, i + 1)) / n
        return 100.0 if l_ == 0 else 100 - 100 / (1 + g / l_)
    ag = sum(max(s[j][1] - s[j - 1][1], 0) for j in range(1, n + 1)) / n
    al = sum(max(s[j - 1][1] - s[j][1], 0) for j in range(1, n + 1)) / n
    for j in range(n + 1, i + 1):
        d = s[j][1] - s[j - 1][1]
        ag = (ag * (n - 1) + max(d, 0)) / n
        al = (al * (n - 1) + max(-d, 0)) / n
    return 100.0 if al == 0 else 100 - 100 / (1 + ag / al)


def _ref_positions(fam, s, p):
    """Independent reference of each published rule, run over the whole series
    once (Wilder carried forward exactly, the SMAs summed directly)."""
    import scripts.run_specifications as rs
    out, pos = [], 0
    ag = al = None
    n = 2
    for i in range(1, len(s)):
        d = s[i][1] - s[i - 1][1]
        if i == n:
            ag = sum(max(s[j][1] - s[j - 1][1], 0) for j in range(1, n + 1)) / n
            al = sum(max(s[j - 1][1] - s[j][1], 0) for j in range(1, n + 1)) / n
        elif i > n:
            ag = (ag * (n - 1) + max(d, 0)) / n
            al = (al * (n - 1) + max(-d, 0)) / n
        if i < rs.WARMUP:
            continue
        t = p.get("trend", 0)
        up = True if not t else s[i][1] > sum(v for _, v in s[i - t + 1:i + 1]) / t
        assert fam == "rsi2_trend", fam
        rsi = 100.0 if al == 0 else 100 - 100 / (1 + ag / al)
        if not pos and up and rsi < p["entry"]:
            pos = 1
        elif pos and s[i][1] > sum(v for _, v in s[i - p["exit_ma"] + 1:i + 1]) / p["exit_ma"]:
            pos = 0
        out.append(pos)
    return out


# ------------------------------------------------------------------- I1 .. I5
def i1_causal(plant):
    import scripts.run_specifications as rs
    bad = checked = 0
    fns = {f: rs.SINGLE[f] for f in NEW}
    if plant == "leak":
        orig = fns["rsi2_trend"]

        def leak(s, i, p, pos):
            if i + 1 < len(s) and s[i + 1][1] < s[i][1] * 0.99:
                return 1
            return orig(s, i, p, pos)
        fns["rsi2_trend"] = leak
    for sym in SERIES:
        s = _series(sym, 700)        # every decision bar after warmup is checked
        for fam, fn in fns.items():
            p = rs.GRIDS[fam][1]
            full = _positions(fn, s, p)
            # every decision bar: replace the future with a flat-then-crash path
            for cut in range(rs.WARMUP, len(s) - 1, 1):
                k = cut - rs.WARMUP
                fut = s[:cut + 1] + [(d, s[cut][1] * (0.5 if j % 2 else 1.5))
                                     for j, (d, _) in enumerate(s[cut + 1:], 1)]
                pos, x = 0, None
                # replay to cut only on the perturbed series
                for i in range(rs.WARMUP, cut + 1):
                    pos = fn(fut, i, p, pos)
                x = 1 if pos else 0
                checked += 1
                bad += x != full[k]
    return bad == 0, {"decision_bars_checked": checked, "moved": bad}


def i2_published(plant):
    import scripts.run_specifications as rs
    mism, n = {}, 0
    for sym in SERIES:
        s = _series(sym, 2500)
        for fam in NEW:
            for p in rs.GRIDS[fam][0]:
                fn = rs.SINGLE[fam]
                if plant == "cutler" and fam == "rsi2_trend":
                    def fn(s_, i, p_, pos):              # noqa: E306
                        r = _ref_wilder(s_, i, 2, cutler=True)
                        t = p_["trend"]
                        up = True if not t else s_[i][1] > sum(v for _, v in s_[i - t + 1:i + 1]) / t
                        if not pos and up and r is not None and r < p_["entry"]:
                            return 1
                        if pos and s_[i][1] > sum(v for _, v in s_[i - 4:i + 1]) / 5:
                            return 0
                        return pos
                if plant == "nofilter" and p.get("trend"):
                    base = rs.SINGLE[fam]

                    def fn(s_, i, p_, pos, base=base):   # noqa: E306
                        return base(s_, i, {**p_, "trend": 0}, pos)
                got = _positions(fn, s, p)
                ref = _ref_positions(fam, s, p)
                n += 1
                diff = sum(a != b for a, b in zip(got, ref))
                if diff:
                    mism[f"{sym}|{fam}|{json.dumps(p, sort_keys=True)}"] = diff
    return not mism and n > 0, {"configs_checked": n, "mismatched_bars": mism}


def i3_horizon():
    import scripts.run_specifications as rs
    holds = {}
    for sym in SERIES:
        s = _series(sym)
        for fam in NEW + REVERSION_ANCHORS:
            ps = _positions(rs.SINGLE[fam], s, rs.GRIDS[fam][1])
            trades = sum(1 for a, b in zip([0] + ps, ps) if b and not a)
            holds.setdefault(fam, []).append(sum(ps) / trades if trades else float("nan"))
    mean = {f: round(float(np.nanmean(v)), 2) for f, v in holds.items()}
    ok = (all(1.0 <= mean[f] <= 10.0 for f in NEW)
          and all(mean[a] > 10.0 for a in REVERSION_ANCHORS))
    return ok, {"mean_hold_bars": mean, "series": list(SERIES)}


def i4_scope(plant):
    from adaptive_apex.research import family_scope as fs
    ctx = fs.ScopeContext(root=REPO, pass_equities=(), aux={}, vix={})
    decide = ctx.decide
    if plant == "wide":
        def decide(f, s, iv, d):                       # noqa: E306
            return fs.Scope(True, "planted: everywhere")
    cases = {("SPY.US", "1d"): True, ("AAPL.US", "1d"): True,
             ("ISUS.LSE", "1d"): True, ("BTC-USD.CC", "1d"): False,
             ("EURUSD.FOREX", "1d"): False, ("XAUUSD.FOREX", "1d"): False,
             ("SPY.US", "1h"): False, ("AAPL.US", "15m"): False}
    got = {f"{f}|{s}|{iv}": decide(f, s, iv, "2026-11-02").applies
           for f in NEW for (s, iv) in cases}
    want = {f"{f}|{s}|{iv}": v for f in NEW for (s, iv), v in cases.items()}
    wrong = {k: got[k] for k in got if got[k] != want[k]}
    return not wrong, {"cases": len(got), "wrong": wrong}


def i5_plan():
    from adaptive_apex.research import theme_variants as tv
    import scripts.loop_background as lb
    plan = tv.load(REPO)
    fams = [f for _, f in lb.EFFECTS]
    verdicts = {f: plan.allowed(f) for f in NEW}
    ok = (plan.cap == 8 and all(v.allowed and v.admission is not None
                                and v.admission.ruled and v.admission.tests
                                for v in verdicts.values())
          and all(f in fams for f in NEW)
          and not any(f in fams for f in REFUSED))
    return ok, {"cap": plan.cap,
                "admissions": {f: (v.admission.ruling if v.admission else None)
                               for f, v in verdicts.items()},
                "refused_absent": [f for f in REFUSED if f not in fams]}


# ------------------------------------------------------------------------- I6
K_OLD, OTHERS, R, U, SHIFT = 6, 6, 6, 0.30, 2.5
RHO_OLD, RHO_NEW_OLD, RHO_NEW_NEW, RHO_OTHER = 0.45, 0.25, 0.37, 0.20


def _cov(k_new):
    k = K_OLD + k_new + OTHERS
    c = np.full((k, k), RHO_OTHER)
    t = K_OLD + k_new
    c[:K_OLD, :K_OLD] = RHO_OLD
    c[:K_OLD, K_OLD:t] = c[K_OLD:t, :K_OLD] = RHO_NEW_OLD
    c[K_OLD:t, K_OLD:t] = RHO_NEW_NEW
    np.fill_diagonal(c, 1.0)
    return np.linalg.cholesky(c)


def _door_crit(L, looked, seed, draws=400_000):
    rng = np.random.default_rng([seed, L.shape[0], len(looked)])
    z = rng.standard_normal((draws, L.shape[0])) @ L.T
    return float(np.quantile(np.maximum(z[:, looked].max(1), 0.0), 0.95))


def _run(k_new, crit, edge_in, rng, L, reps):
    t = K_OLD + k_new
    fw = pw = 0
    for _ in range(reps):
        if edge_in == "old":
            e_var = int(rng.integers(K_OLD))
        elif edge_in == "new":
            e_var = K_OLD + int(rng.integers(k_new))
        else:
            e_var = -1
        failed = np.zeros(t, dtype=bool)
        any_false = hit = False
        for _r in range(R):
            stat = (L @ rng.standard_normal(L.shape[0]))[:t]
            if e_var >= 0:
                stat[e_var] += SHIFT
            judged = rng.random(t) < U
            for v in range(t):
                if failed[v] or not judged[v]:
                    continue
                if stat[v] > crit:
                    if v == e_var:
                        hit = True
                    else:
                        any_false = True
                else:
                    failed[v] = True
        fw += any_false
        pw += hit
    return fw / reps, pw / reps


def _prereg_ok():
    with open(os.path.join(OUT, "preregistration.md"), "rb") as fh:
        got = hashlib.sha1(fh.read().replace(b"\r\n", b"\n")).hexdigest()
    with open(os.path.join(OUT, "prereg_sha1.txt"), encoding="utf-8") as fh:
        return got == fh.read().strip(), got


def i6_admission(seed, plant, reps=4000):
    ok_hash, h = _prereg_ok()
    if not ok_hash:
        return False, {"refused": f"preregistration.md hashes to {h}, not the recorded sha1"}
    rows = {}
    for k_new in (0, 1, 2):
        L = _cov(k_new)
        t = K_OLD + k_new
        looked = list(range(t)) + list(range(t, t + OTHERS))
        crit = _door_crit(L, looked, seed)
        rng = np.random.default_rng([seed, zlib.crc32(f"I6|{k_new}".encode())])
        fw, _ = _run(k_new, crit, None, rng, L, reps)
        _, p_old = _run(k_new, crit, "old", rng, L, reps)
        p_new = _run(k_new, crit, "new", rng, L, reps)[1] if k_new else None
        rows[k_new] = {"door_crit_z": round(crit, 4), "fwer_null": round(fw, 4),
                       "fwer_upper95": round(fw + 1.645 * math.sqrt(max(fw * (1 - fw), 1e-12) / reps), 4),
                       "power_old_edge": round(p_old, 4),
                       "power_new_edge": None if p_new is None else round(p_new, 4)}
    # the uncounted twin: the bar over the old theme and the others only
    L = _cov(2)
    crit_u = _door_crit(L, list(range(K_OLD)) + list(range(K_OLD + 2, K_OLD + 2 + OTHERS)), seed)
    rng = np.random.default_rng([seed, zlib.crc32(b"I6|uncounted")])
    fw_u, _ = _run(2, crit_u, None, rng, L, reps)
    se = math.sqrt(max(rows[2]["fwer_null"] * (1 - rows[2]["fwer_null"]), 1e-12) / reps)
    k_adm = len(NEW)               # the amendment: the admitted set after R2
    decision = (f"ADMIT k_new={k_adm}" if rows[k_adm]["fwer_upper95"] <= 0.05
                else "default arm: no admission")
    counted = rows[k_adm]
    if plant == "nodoor":
        rng = np.random.default_rng([seed, zlib.crc32(b"I6|nodoor")])
        fw_p, _ = _run(k_adm, 1.6449, None, rng, _cov(k_adm), reps)
        counted = {**rows[k_adm], "fwer_null": round(fw_p, 4), "fwer_upper95": round(
            fw_p + 1.645 * math.sqrt(max(fw_p * (1 - fw_p), 1e-12) / reps), 4)}
    twin_shows = fw_u > rows[2]["fwer_null"] + 2 * se
    ok = counted["fwer_upper95"] <= 0.05
    return ok, {"world": {"k_old": K_OLD, "others": OTHERS, "reasks": R, "judged_share": U,
                          "shift": SHIFT, "rho_old": RHO_OLD, "rho_new_old": RHO_NEW_OLD,
                          "rho_new_new": RHO_NEW_NEW, "rho_other": RHO_OTHER, "reps": reps},
                "by_k_new": rows, "uncounted_twin_fwer": round(fw_u, 4),
                "uncounted_twin_crit_z": round(crit_u, 4),
                "uncounted_twin_above_counted_by_2se": twin_shows,
                "read": counted if plant else None, "D-473": decision,
                "prereg_sha1": h}


# ----------------------------------------------------------------------- driver
def run(seed, plant, only=None):
    ok, res = {}, {}
    steps = {"I1": lambda: i1_causal(plant), "I2": lambda: i2_published(plant),
             "I3": i3_horizon, "I4": lambda: i4_scope(plant), "I5": i5_plan,
             "I6": lambda: i6_admission(seed, plant)}
    for k, f in steps.items():
        if only and k not in only:
            continue
        ok[k], res[k] = f()
    return ok, res


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=R24["seeds"]["fixed"][0])
    ap.add_argument("--plant", default=None,
                    choices=[None, "leak", "cutler", "nofilter", "wide", "nodoor"])
    ap.add_argument("--only", nargs="*", default=None)
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args(argv)
    ok, res = run(a.seed, a.plant, a.only)
    blob = json.dumps(res, sort_keys=True, default=str)
    if not a.only or "I7" in a.only:
        ok2, res2 = run(a.seed, a.plant, a.only)
        ok["I7"] = blob == json.dumps(res2, sort_keys=True, default=str)
    digest = hashlib.sha1(blob.encode()).hexdigest()[:12]
    for k in sorted(ok):
        print(f"  {k}: {'OK' if ok[k] else 'FAIL'}  {json.dumps(res.get(k), default=str)[:400]}")
    verdict = "GREEN" if all(ok.values()) else "RED"
    print(f"VERDICT {verdict} ({sum(ok.values())} of {len(ok)} invariants ran OK; "
          f"plant={a.plant}; seed={a.seed}; digest {digest})")
    if a.write and a.plant is None and not a.only:
        from adaptive_apex.governance import gate_report
        gate_report.write_record(json.dumps({"verdict": verdict, "ok": ok, "digest": digest,
                                             "result": res}, indent=1, sort_keys=True,
                                            default=str),
                                 os.path.join(OUT, f"result_seed{a.seed}.json"))
    return 0 if verdict == "GREEN" else 1


if __name__ == "__main__":
    sys.exit(main())
